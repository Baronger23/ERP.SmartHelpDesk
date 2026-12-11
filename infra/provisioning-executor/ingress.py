"""Versioned, serialized local ingress publication with validation and rollback."""
import fcntl
import hashlib
import hmac
import json
import os
import re
import signal
import subprocess
import time
from pathlib import Path

from localio import REPO, atomic_json, owned, run


def body_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def signed(root, body):
    key = (root / "registry/signing.key").read_bytes()
    return {"body": body, "signature": hmac.new(key, body_hash(body).encode(), hashlib.sha256).hexdigest()}


def current(root):
    path = root / "registry/active/manifest.json"
    value = json.loads((path if path.exists() else root / "registry/current.json").read_text())
    if "body" not in value:
        if value.get("generation") != 0 or value.get("tenants"):
            raise RuntimeError("STALE_REGISTRY")
        return value
    if not hmac.compare_digest(signed(root, value["body"])["signature"], value.get("signature", "")):
        raise RuntimeError("MANIFEST_MISMATCH")
    return value["body"]


def template(root, site, token, plane, port):
    text = (REPO / "infra/ingress/p1-nginx.conf.template").read_text()
    if plane == "data":
        file_gate = '\n        auth_request /_shd_policy;\n        add_header Cache-Control "private, no-store" always;\n        add_header X-Content-Type-Options "nosniff" always;'
        text = text.replace("location /files/ {", "location /files/ {" + file_gate)
        text = text.replace("location /protected/ {", "location /protected/ {" + file_gate)
        gate = f'''    location = /_shd_policy {{
        internal;
        proxy_pass http://unix:{root}/data/run/web.sock:/api/method/smart_helpdesk.platform_bridge.admission.check;
        proxy_pass_request_body off;
        proxy_set_header Content-Length "";
        proxy_set_header Cookie "";
        proxy_set_header Authorization "";
        proxy_set_header Host {site}:{port};
        proxy_set_header X-Frappe-Site-Name {site};
        proxy_set_header X-SHD-Ingress-Token {token};
        proxy_set_header X-Forwarded-Proto https;
    }}
'''
        text = text.replace("    location / {", gate + "    location / {")
    return text.replace("@ROOT@", str(root / plane)).replace("@ASSETS@", str(root / plane / "sites/assets")).replace("@SITE@", site).replace("@TOKEN@", token).replace(":8443", ":" + str(port)).replace(str(root / plane / "tls"), str(root / "tls")).replace(str(root / plane / "web.sock"), str(root / plane / "run/web.sock")).replace(str(root / plane / "realtime.sock"), str(root / plane / "run/realtime.sock"))


def full_config(root, marker, route_path, origin_path=None):
    cp = marker["control_site"]
    config = json.loads((root / "control/sites" / cp / "site_config.json").read_text())
    control = template(root, cp, config["shd_trusted_ingress_secret"], "control", marker["control_port"])
    origin_path = origin_path or root / "registry/active/origins.conf"
    cert = root / "tls/site.crt"
    key = root / "tls/site.key"
    return f'''pid {root}/registry/nginx-master.pid;
error_log {root}/logs/nginx-error-private.txt;
events {{ worker_connections 512; }}
http {{
map_hash_bucket_size 256;
client_body_temp_path {root}/registry/nginx-temp/client;
proxy_temp_path {root}/registry/nginx-temp/proxy;
include /etc/nginx/mime.types;
access_log off;
map $http_upgrade $connection_upgrade {{ default upgrade; '' close; }}
map "$host|$http_origin" $shd_bad_socket_origin {{ default 1; "{cp}|" 0; "{cp}|https://{cp}:{marker['control_port']}" 0; include {origin_path}; }}
server {{ listen 127.0.0.1:{marker['control_port']} ssl default_server; server_name _; ssl_certificate {cert}; ssl_certificate_key {key}; return 421; }}
server {{ listen 127.0.0.1:{marker['data_port']} ssl default_server; server_name _; ssl_certificate {cert}; ssl_certificate_key {key}; return 421; }}
{control}
include {route_path};
}}
'''


def health(root, marker, host, port, expected, path="/login"):
    if path not in {"/login", "/portal/requests", "/ops/service", "/tech/schedule"}:
        raise RuntimeError("INVALID_HEALTH_PATH")
    command = ["curl", "--silent", "--show-error", "--max-time", "15", "--resolve", f"{host}:{port}:127.0.0.1",
        "--cacert", str(root / "tls/ca.crt"), "--output", "/dev/null", "--write-out", "%{http_code}", f"https://{host}:{port}{path}"]
    for _ in range(30):
        p = subprocess.run(command, capture_output=True, text=True)
        if p.returncode == 0 and p.stdout.strip() == str(expected): return
        time.sleep(.2)
    raise RuntimeError("INGRESS_HEALTH_FAILED")


def initialize(root):
    root, marker = owned(root)
    # Nginx runs as the pool executor, which cannot write distro-wide temp
    # directories. Request/response buffers may contain tenant data.
    temporary = root / "registry/nginx-temp"
    for path in (temporary, temporary / "client", temporary / "proxy"):
        if path.is_symlink():
            raise RuntimeError("OWNERSHIP_MISMATCH")
        path.mkdir(mode=0o700, exist_ok=True)
        path.chmod(0o700)
    active = root / "registry/active"
    if not active.exists():
        generation = root / "registry/bootstrap"
        generation.mkdir(exist_ok=True)
        atomic_json(generation / "manifest.json", signed(root, current(root)))
        for name in ("routes.conf", "origins.conf"):
            previous = root / "registry" / name
            (generation / name).write_text(previous.read_text() if previous.exists() else "")
        active.symlink_to(generation, target_is_directory=True)
    config = root / "registry/nginx.conf"
    config.write_text(full_config(root, marker, active / "routes.conf"))
    run(["nginx", "-t", "-c", config], root, root / "logs/nginx-validation-private.txt")
    mirror_scheduler(root, marker, current(root))


def mirror_scheduler(root, marker, manifest):
    # Data workers get a read-only projection, never the HMAC signing key.
    path = root / "data/config/platform-registry.json"
    atomic_json(path, manifest, 0o640)
    if marker.get("groups"):
        import grp
        os.chown(path, -1, grp.getgrnam(marker["groups"]["data"]).gr_gid)


def switch(root, directory):
    pointer = root / "registry/active.next"
    pointer.unlink(missing_ok=True)
    pointer.symlink_to(directory, target_is_directory=True)
    pointer.replace(root / "registry/active")
    descriptor = os.open(root / "registry", os.O_RDONLY | os.O_DIRECTORY)
    try: os.fsync(descriptor)
    finally: os.close(descriptor)


def reload(root):
    pid = int((root / "registry/nginx-master.pid").read_text())
    if Path(f"/proc/{pid}/cwd").resolve() != root: raise RuntimeError("OWNERSHIP_MISMATCH")
    os.kill(pid, signal.SIGHUP)


def publish(root, marker, entries, operation_id, fence):
    import frappe
    from shd_platform.security import command_mode
    from shd_platform.service import audit, insert
    with (root / "registry/publish.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        frappe.db.rollback()  # Compile desired routes from a fresh locked view.
        entries = entries() if callable(entries) else entries
        previous = current(root)
        latest = frappe.db.sql("SELECT COALESCE(MAX(generation),0) FROM `tabPlatform Registry Publication` WHERE status='Published'")[0][0]
        if previous["generation"] < latest:
            raise RuntimeError("STALE_REGISTRY")
        # Reconcile an acknowledged filesystem effect after a process crash
        # before the Control DB receipt was committed.
        if previous["generation"] > latest:
            with command_mode():
                insert("Platform Registry Publication", {"pool": marker["pool"], "generation": previous["generation"],
                    "status": "Published", "desired_hash": body_hash(previous), "manifest": previous,
                    "details": {"recovered": True}})
                audit("registry_recovered", operation=operation_id)
                frappe.db.commit()
        if previous.get("operation_id") == operation_id and previous.get("tenants") == entries:
            health(root, marker, marker["control_site"], marker["control_port"], 200)
            mirror_scheduler(root, marker, previous)
            return {"registry_generation": previous["generation"], "manifest_hash": body_hash(previous), "hosts": len(entries), "reconciled": True}
        generation = frappe.db.sql("SELECT COALESCE(MAX(generation),0)+1 FROM `tabPlatform Registry Publication`")[0][0]
        candidate = {"generation": generation, "pool": marker["pool"], "tenants": entries,
                     "operation_id": operation_id, "fence": fence}
        routes, origins = [], []
        for entry in entries:
            site = entry["site_key"]
            if not re.fullmatch(r"[a-z][a-z0-9-]{2,39}\." + re.escape(marker["domain_suffix"]), site): raise RuntimeError("OWNERSHIP_MISMATCH")
            cfg = json.loads((root / "data/sites" / site / "site_config.json").read_text())
            if cfg.get("shd_platform_tenant") != entry["tenant_id"] or cfg.get("shd_platform_generation") != entry["generation"]:
                raise RuntimeError("OWNERSHIP_MISMATCH")
            if entry["enabled"]:
                routes.append(template(root, site, cfg["shd_trusted_ingress_secret"], "data", marker["data_port"]))
                origins.append(f'"{site}|" 0; "{site}|https://{site}:{marker["data_port"]}" 0;')
            else:
                routes.append(f'server {{ listen 127.0.0.1:{marker["data_port"]} ssl; server_name {site}; ssl_certificate {root}/tls/site.crt; ssl_certificate_key {root}/tls/site.key; return 403; }}')
        directory = root / "registry" / ("generation-" + str(generation))
        if directory.exists():
            # A rejected validation can be retried with a fresh immutable path.
            import secrets
            directory = directory.with_name(directory.name + "-" + secrets.token_hex(4))
        directory.mkdir(mode=0o700)
        candidate_routes = directory / "routes.conf"
        candidate_routes.write_text("\n".join(routes))
        (directory / "origins.conf").write_text("\n".join(origins))
        atomic_json(directory / "manifest.json", signed(root, candidate))
        validation = directory / "nginx.conf"
        validation.write_text(full_config(root, marker, candidate_routes, directory / "origins.conf"))
        private_faults = root / "broker/faults.json"
        faults = json.loads(private_faults.read_text()) if private_faults.exists() and marker["synthetic"] else {}
        if faults.get("ingress_invalid_once"):
            validation.write_text(validation.read_text() + "\ninvalid_synthetic_directive;\n")
            faults.pop("ingress_invalid_once"); atomic_json(private_faults, faults)
        try:
            run(["nginx", "-t", "-c", validation], root, root / "logs/nginx-validation-private.txt")
        except Exception:
            raise RuntimeError("INGRESS_VALIDATION_FAILED")
        old_directory = (root / "registry/active").resolve()
        with command_mode():
            publication = insert("Platform Registry Publication", {"pool": marker["pool"], "generation": generation,
                "status": "Prepared", "desired_hash": body_hash(candidate), "manifest": candidate})
            frappe.db.commit()
        try:
            switch(root, directory)
            atomic_json(root / "registry/current.json", signed(root, candidate))
            reload(root)
            health(root, marker, marker["control_site"], marker["control_port"], 200)
            if faults.get("ingress_health_once"):
                faults.pop("ingress_health_once"); atomic_json(private_faults, faults)
                raise RuntimeError("INGRESS_HEALTH_FAILED")
            for entry in entries:
                config = json.loads((root / "data/sites" / entry["site_key"] / "site_config.json").read_text())
                expect = 200 if entry["enabled"] and not config.get("shd_tenant_paused") else 403
                health(root, marker, entry["site_key"], marker["data_port"], expect)
        except Exception:
            switch(root, old_directory)
            atomic_json(root / "registry/current.json", signed(root, previous))
            reload(root)
            mirror_scheduler(root, marker, previous)
            with command_mode():
                publication.status = "RolledBack"; publication.save(ignore_permissions=True)
                audit("registry_rollback", operation=operation_id, outcome="RolledBack")
                frappe.db.commit()
            raise RuntimeError("INGRESS_HEALTH_FAILED")
        with command_mode():
            publication.status = "Published"; publication.save(ignore_permissions=True)
            audit("registry_publish", operation=operation_id, details={"generation": generation, "manifest_hash": body_hash(candidate)})
            frappe.db.commit()
        mirror_scheduler(root, marker, candidate)
        return {"registry_generation": generation, "manifest_hash": body_hash(candidate), "hosts": len(entries)}
