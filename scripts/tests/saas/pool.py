"""Owned local P1 pool. Run with the existing Bench Python on WSL."""
import argparse
import json
import os
import secrets
import re
import shutil
import socket
import subprocess
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SOURCE = Path.home() / "frappe-bench"
RUN_ROOT = Path.home() / ".local/share/shd-saas"


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(data, indent=2, default=str) + "\n")
    temporary.replace(path)


def command(args, cwd, log):
    proc = subprocess.run([str(a) for a in args], cwd=cwd, capture_output=True, text=True)
    # Keep command output private. Bench traceback may contain DB credentials.
    log.write_text(proc.stdout + proc.stderr)
    if proc.returncode:
        raise RuntimeError(f"Command failed ({proc.returncode}); private log {log}")
    return proc.stdout


def setup(run_id):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,23}", run_id):
        raise ValueError("Invalid run ID")
    import smart_helpdesk
    if Path(smart_helpdesk.__file__).resolve().parent.parent != REPO / "apps/smart_helpdesk":
        raise RuntimeError("Bench environment imports another app checkout")
    root = RUN_ROOT / run_id
    if root.exists():
        owned(run_id)
    for port in (() if root.exists() else (8443, 11411, 11412)):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                raise RuntimeError(f"Port {port} occupied")
    root.mkdir(parents=True, mode=0o700, exist_ok=True)
    os.chmod(root, 0o700)
    for folder in ("sites", "apps", "logs", "config", "config/pids"):
        (root / folder).mkdir(exist_ok=True)
    if not (root / "env").exists():
        (root / "env").symlink_to(SOURCE / "env", target_is_directory=True)
    for app in ("frappe", "erpnext", "smart_helpdesk"):
        if not (root / "apps" / app).exists():
            (root / "apps" / app).symlink_to((SOURCE / "apps" / app).resolve(), target_is_directory=True)
    (root / "sites/apps.txt").write_text("frappe\nerpnext\nsmart_helpdesk\n")
    if not (root / "sites/assets").exists():
        shutil.copytree(SOURCE / "sites/assets", root / "sites/assets", symlinks=True)
    config = {"bench_id": "shd-p1-" + run_id,
              "redis_cache": "redis://127.0.0.1:11411", "redis_queue": "redis://127.0.0.1:11412",
              "redis_socketio": "redis://127.0.0.1:11412", "socketio_uds": str(root / "realtime.sock"),
              "dns_multitenant": True, "developer_mode": 0}
    write(root / "sites/common_site_config.json", config)
    password = secrets.token_urlsafe(24)
    ingress_secret = secrets.token_urlsafe(40)
    meta = {"run_id": run_id, "root": str(root), "owner_uid": os.getuid(),
            "base_sha": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip(),
            "sites": [f"shd-test.p1-{run_id}-ais.localhost", f"shd-test.p1-{run_id}-bms.localhost"],
            "password": password, "ingress_secret": ingress_secret}
    if (root / "owner.json").exists():
        meta = json.loads((root / "owner.json").read_text())
        password, ingress_secret = meta["password"], meta["ingress_secret"]
    write(root / "owner.json", meta)
    start_redis(root)
    db_password = (Path.home() / ".dbpass").read_text().strip()
    bench = shutil.which("bench")
    for site, label in zip(meta["sites"], ("AIS", "BMS")):
        if not (root / "sites" / site).exists():
            command([bench, "new-site", site, "--db-root-username", "root",
                     "--db-root-password", db_password, "--admin-password", password,
                     "--install-app", "erpnext"], root, root / f"logs/{label}-new-site.txt")
        command([bench, "--site", site, "install-app", "smart_helpdesk"], root, root / f"logs/{label}-install.txt")
        path = root / "sites" / site / "site_config.json"
        config = json.loads(path.read_text())
        config.update(allow_tests=True, shd_p1_run=run_id, shd_disable_ai=True,
                      shd_trusted_ingress_secret=ingress_secret, pause_scheduler=True,
                      enable_scheduler=0, mute_emails=True)
        write(path, config)
        for attempt in (1, 2):
            command([bench, "--site", site, "migrate"], root, root / f"logs/{label}-migrate-{attempt}.txt")
        if (root / f"{label}-fixture.json").exists():
            continue
        env = {**os.environ, "PYTHONPATH": str(Path(__file__).parent)}
        code = ("import frappe,json,saas_runtime;frappe.init(site=" + repr(site) +
                ");frappe.connect();r=saas_runtime.seed(" + repr(label) + "," + repr(password) +
                ");print(json.dumps(r,default=str));frappe.destroy()")
        proc = subprocess.run([root / "env/bin/python", "-c", code], cwd=root / "sites",
                              env=env, capture_output=True, text=True)
        (root / f"logs/{label}-seed.txt").write_text(proc.stdout + proc.stderr)
        if proc.returncode:
            raise RuntimeError(f"{label} seed failed; see private log")
        fixture = json.loads(next(line for line in reversed(proc.stdout.splitlines()) if line.startswith("{")))
        write(root / f"{label}-fixture.json", fixture)
    if not (root / "nginx.conf").exists():
        create_ingress(root, meta)
    write(root / "registry.json", {"schema_version": 1, "run_id": run_id, "tenants": [
        {"key": label, "host": site, "site": site, "state": "active", "generation": 1}
        for label, site in zip(("AIS", "BMS"), meta["sites"])]})
    start(root)
    print(json.dumps({"root": str(root), "sites": meta["sites"]}))


def spawn(root, name, args, cwd=None, env=None):
    pid_file = root / (name + ".pid")
    if pid_file.exists():
        try:
            pid = int(pid_file.read_text())
            os.kill(pid, 0)
            if Path(f"/proc/{pid}/cwd").exists():
                if Path(f"/proc/{pid}/cwd").resolve() not in (root, root / "sites"):
                    raise RuntimeError("PID ownership changed")
                return
        except ProcessLookupError:
            pass
    if name in ("web", "realtime"):
        sock = root / (name + ".sock")
        if sock.exists():
            with socket.socket(socket.AF_UNIX) as probe:
                try:
                    probe.connect(str(sock))
                except (ConnectionRefusedError, FileNotFoundError):
                    sock.unlink(missing_ok=True)
                else:
                    raise RuntimeError("Unregistered live Unix listener")
    with (root / f"logs/{name}.txt").open("a") as log:
        process = subprocess.Popen([str(a) for a in args], cwd=cwd or root, env=env,
                                   stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)
    pid_file.write_text(str(process.pid))


def start_redis(root):
    for name, port in (("cache", 11411), ("queue", 11412)):
        spawn(root, name, ["redis-server", "--bind", "127.0.0.1", "--port", port,
                           "--dir", root, "--dbfilename", name + ".rdb", "--appendonly", "no"])
    time.sleep(1)


def create_ingress(root, meta):
    cert = root / "tls"
    cert.mkdir(exist_ok=True)
    command(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "30",
             "-subj", "/CN=SHD P1 Local Test CA", "-keyout", cert / "ca.key", "-out", cert / "ca.crt",
             "-addext", "basicConstraints=critical,CA:TRUE",
             "-addext", "keyUsage=critical,keyCertSign,cRLSign"], root, root / "logs/ca.txt")
    command(["openssl", "req", "-newkey", "rsa:2048", "-nodes", "-subj", "/CN=" + meta["sites"][0],
             "-keyout", cert / "site.key", "-out", cert / "site.csr"], root, root / "logs/csr.txt")
    (cert / "ext.cnf").write_text("subjectAltName=" + ",".join("DNS:" + s for s in meta["sites"]) +
                                "\nbasicConstraints=CA:FALSE\nkeyUsage=digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth\n")
    command(["openssl", "x509", "-req", "-in", cert / "site.csr", "-CA", cert / "ca.crt",
             "-CAkey", cert / "ca.key", "-CAcreateserial", "-days", "30", "-extfile", cert / "ext.cnf",
             "-out", cert / "site.crt"], root, root / "logs/cert.txt")
    template = (REPO / "infra/ingress/p1-nginx.conf.template").read_text()
    servers = []
    for site in meta["sites"]:
        servers.append(template.replace("@ROOT@", str(root)).replace("@SITE@", site)
                       .replace("@TOKEN@", meta["ingress_secret"]).replace("@ASSETS@", str(root / "sites/assets")))
    origin_entries = "\n".join(f'"{s}|" 0; "{s}|https://{s}:8443" 0;' for s in meta["sites"])
    conf = f"""pid {root}/nginx.pid;
error_log {root}/logs/nginx-error.txt;
events {{ worker_connections 256; }}
http {{
map_hash_bucket_size 256;
include /etc/nginx/mime.types;
access_log off;
map $http_upgrade $connection_upgrade {{ default upgrade; '' close; }}
map "$host|$http_origin" $shd_bad_socket_origin {{ default 1; {origin_entries} }}
server {{ listen 127.0.0.1:8443 ssl default_server; server_name _;
ssl_certificate {cert}/site.crt; ssl_certificate_key {cert}/site.key; return 421; }}
""" + "\n".join(servers) + "\n}\n"
    (root / "nginx.conf").write_text(conf)
    command(["nginx", "-t", "-c", root / "nginx.conf"], root, root / "logs/nginx-config-test.txt")


def owned(run_id):
    root = (RUN_ROOT / run_id).resolve()
    if root.parent != RUN_ROOT.resolve():
        raise ValueError("Run path escapes owned root")
    meta = json.loads((root / "owner.json").read_text())
    if meta["root"] != str(root) or meta["run_id"] != run_id or meta["owner_uid"] != os.getuid():
        raise ValueError("Ownership mismatch")
    return root


def start(root):
    start_redis(root)
    env = {**os.environ, "PYTHONPATH": str(Path(__file__).parent), "FRAPPE_BENCH_ROOT": str(root),
           "NODE_EXTRA_CA_CERTS": str(root / "tls/ca.crt"), "AWS_EC2_METADATA_DISABLED": "true"}
    spawn(root, "web", [root / "env/bin/gunicorn", "-w", "2", "--bind", "unix:" + str(root / "web.sock"),
                        "--timeout", "120", "frappe.app:application"], cwd=root / "sites", env=env)
    spawn(root, "realtime", ["node", root / "apps/frappe/socketio.js"], env=env)
    spawn(root, "worker", [root / "env/bin/python", Path(__file__).parent / "worker.py"], cwd=root / "sites", env=env)
    if (root / "registry.json").is_file():
        spawn(root, "scheduler", [root / "env/bin/python", Path(__file__).parent / "scheduler.py"], cwd=root / "sites", env=env)
    spawn(root, "nginx", ["nginx", "-c", root / "nginx.conf", "-g", "daemon off;"], env=env)


def stop(root):
    import signal
    for name in ("nginx", "scheduler", "worker", "web", "realtime", "cache", "queue"):
        p = root / (name + ".pid")
        if p.exists():
            pid = int(p.read_text())
            try:
                # Verify this is the process created in this run before signaling.
                cwd = Path(f"/proc/{pid}/cwd").resolve()
                if cwd not in (root, root / "sites"):
                    raise RuntimeError("PID ownership changed")
                os.killpg(pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            p.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("setup", "start", "stop"))
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    if args.action == "setup":
        setup(args.run_id)
    else:
        root = owned(args.run_id)
        (start if args.action == "start" else stop)(root)
