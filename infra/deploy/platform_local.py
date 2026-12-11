"""Operator CLI for an owned local Control Plane. Never called from HTTP."""
import argparse
import grp
import json
import os
import pwd
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "infra/provisioning-executor"))
from localio import RUN_ID, atomic_json, owned, run


def setup(run_id, domain_suffix=None, control_label="platform"):
    if os.geteuid() == 0 or not RUN_ID.fullmatch(run_id):
        raise ValueError("Run setup as the operator with a valid run ID")
    source = Path.home() / "frappe-bench"
    root = Path.home() / ".local/share/shd-platform" / run_id
    suffix = domain_suffix or f"p2-{run_id}.localhost"
    label = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    if (not re.fullmatch(rf"{label}(?:\.{label})*\.localhost", suffix)
            or len(suffix) > 190 or not re.fullmatch(label, control_label)):
        raise ValueError("Use a local .localhost suffix and a valid control label")
    if root.exists():
        root, previous = owned(root)
        if domain_suffix and (previous["domain_suffix"] != suffix or previous["control_site"] != control_label + "." + suffix):
            raise ValueError("Existing runtime domains are immutable; choose a new run ID")
        return root if previous.get("setup_complete") else finish_setup(root)
    for port in (8444, 8445, 11431, 11432, 11433, 11434):
        with socket.socket() as probe:
            if probe.connect_ex(("127.0.0.1", port)) == 0:
                raise RuntimeError("Required local P2 port is occupied")
    root.mkdir(parents=True, mode=0o700)
    marker = {"run_id": run_id, "root": str(root), "operator_home": str(Path.home()), "operator_uid": os.getuid(),
        "repo": str(REPO), "source_bench": str(source), "synthetic": True,
        "domain_suffix": suffix, "control_site": control_label + "." + suffix,
        "pool": "local-" + run_id, "control_port": 8444, "data_port": 8445}
    atomic_json(root / "owner.json", marker)
    for folder in ("operator", "broker", "broker/secrets", "broker/resources", "registry", "tls", "logs", "worker", "control", "data"):
        (root / folder).mkdir(exist_ok=True)
    credentials = {"admin": "admin@p2.example.invalid", "owner": "owner@p2.example.invalid", "other": "other@p2.example.invalid",
        "worker": "worker@p2.example.invalid", "password": secrets.token_urlsafe(28), "administrator_password": secrets.token_urlsafe(32),
        "control_ingress_secret": secrets.token_urlsafe(40), "broker_password": secrets.token_urlsafe(32),
        "data_unpublished_secret": secrets.token_urlsafe(40)}
    if domain_suffix:
        email_domain = suffix.removesuffix(".localhost") + ".example"
        for persona in ("admin", "owner", "other", "worker"):
            credentials[persona] = persona + "@" + email_domain
    atomic_json(root / "operator/demo-credentials.json", credentials)
    (root / "worker/executor.key").write_bytes(secrets.token_bytes(48))
    (root / "registry/signing.key").write_bytes(secrets.token_bytes(48))
    os.chmod(root / "worker/executor.key", 0o600)
    os.chmod(root / "registry/signing.key", 0o600)
    for plane, cache, queue in (("control", 11431, 11432), ("data", 11433, 11434)):
        bench = root / plane
        for folder in ("sites", "apps", "logs", "config"):
            (bench / folder).mkdir(exist_ok=True)
        (bench / "env").symlink_to(source / "env", target_is_directory=True)
        apps = ("frappe", "shd_platform") if plane == "control" else ("frappe", "erpnext", "smart_helpdesk")
        for app in apps:
            target = REPO / "apps" / app if app in {"shd_platform", "smart_helpdesk"} else (source / "apps" / app).resolve()
            (bench / "apps" / app).symlink_to(target, target_is_directory=True)
        (bench / "sites/apps.txt").write_text("\n".join(apps) + "\n")
        shutil.copytree(source / "sites/assets", bench / "sites/assets", symlinks=True)
        if plane == "control":
            asset = bench / "sites/assets/shd_platform"
            if not asset.exists(): asset.symlink_to(REPO / "apps/shd_platform/shd_platform/public", target_is_directory=True)
        atomic_json(bench / "sites/common_site_config.json", {"bench_id": "shd-p2-" + run_id + "-" + plane,
            "redis_cache": f"redis://127.0.0.1:{cache}", "redis_queue": f"redis://127.0.0.1:{queue}",
            "redis_socketio": f"redis://127.0.0.1:{queue}", "socketio_uds": str(bench / "realtime.sock"),
            "dns_multitenant": True, "server_script_enabled": False, "developer_mode": 0})
        if plane == "data":
            path = bench / "sites/common_site_config.json"
            settings = json.loads(path.read_text())
            settings.update(shd_tenant_paused=True, shd_disable_ai=True, pause_scheduler=True,
                enable_scheduler=0, mute_emails=True, shd_trusted_ingress_secret=credentials["data_unpublished_secret"])
            atomic_json(path, settings)
    return finish_setup(root)


def finish_setup(root):
    root, marker = owned(root)
    source = Path(marker["source_bench"])
    credentials = json.loads((root / "operator/demo-credentials.json").read_text())
    start_redis(root)
    run([source / "env/bin/pip", "install", "--no-deps", "-e", REPO / "apps/shd_platform"], REPO, root / "logs/platform-install-private.txt")
    data = {"site": marker["control_site"], "root_password": (Path.home() / ".dbpass").read_text().strip(),
        "administrator_password": credentials["administrator_password"], "runtime": str(root)}
    run([source / "env/bin/python", REPO / "infra/provisioning-executor/control_setup.py"], root / "control/sites",
        root / "logs/control-setup-private.txt", input_json=data)
    if not (root / "tls/site.crt").exists(): make_tls(root, marker)
    if not (root / "registry/current.json").exists():
        atomic_json(root / "registry/current.json", {"generation": 0, "pool": marker["pool"], "tenants": []})
        (root / "registry/routes.conf").write_text("")
    # Broker-only DB administration is restricted to the generated P2 database
    # prefix. No web/data/RQ worker receives this credential.
    run([source / "env/bin/python", REPO / "infra/provisioning-executor/broker_setup.py"], root,
        root / "logs/broker-setup-private.txt", input_json={"runtime": str(root), "root_password": data["root_password"]})
    marker["setup_complete"] = True
    atomic_json(root / "owner.json", marker)
    return root


def start_redis(root):
    _, marker = owned(root)
    for plane, cache, queue in (("control", 11431, 11432), ("data", 11433, 11434)):
        for kind, port in (("cache", cache), ("queue", queue)):
            config = root / plane / "config" / ("redis-" + kind + ".conf")
            if marker.get("identities"):
                spawn(root, plane + "-" + kind, ["redis-server", config], cwd=root / plane / "redis",
                    identity=marker["identities"][plane])
            else:
                spawn(root, plane + "-" + kind, ["redis-server", "--bind", "127.0.0.1", "--port", port,
                    "--dir", root / plane, "--dbfilename", kind + ".rdb"], cwd=root / plane)
    time.sleep(1)


def make_tls(root, marker):
    source = Path(marker["operator_home"]) / ".local/share/shd-saas/dec09a/tls"
    shutil.copyfile(source / "ca.crt", root / "tls/ca.crt")
    args = ["openssl", "req", "-newkey", "rsa:2048", "-nodes", "-subj", "/CN=" + marker["control_site"],
            "-keyout", root / "tls/site.key", "-out", root / "tls/site.csr"]
    run(args, root, root / "logs/tls-private.txt")
    (root / "tls/ext.cnf").write_text("subjectAltName=DNS:" + marker["control_site"] + ",DNS:*." + marker["domain_suffix"] +
        "\nbasicConstraints=CA:FALSE\nkeyUsage=digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth\n")
    run(["openssl", "x509", "-req", "-in", root / "tls/site.csr", "-CA", source / "ca.crt", "-CAkey", source / "ca.key",
        "-CAcreateserial", "-days", "30", "-extfile", root / "tls/ext.cnf", "-out", root / "tls/site.crt"], root, root / "logs/tls-private.txt")


def spawn(root, name, args, cwd, env=None, identity=None):
    pid_path = root / (name + ".pid")
    if pid_path.exists():
        text = pid_path.read_text().strip()
        if text:
            pid = int(text)
            proc = Path(f"/proc/{pid}/cwd")
            if proc.exists():
                if not proc.resolve().is_relative_to(root): raise RuntimeError("PID ownership changed")
                return
    if name in {"control-web", "data-web", "data-realtime"}:
        plane = "control" if name.startswith("control") else "data"
        path = root / plane / "run" / ("realtime.sock" if name.endswith("realtime") else "web.sock")
        if path.exists():
            if not path.is_socket(): raise RuntimeError("Unexpected socket path")
            with socket.socket(socket.AF_UNIX) as probe:
                if probe.connect_ex(str(path)) == 0: raise RuntimeError("Unregistered live Unix listener")
            path.unlink()
    def demote():
        account = pwd.getpwnam(identity)
        os.initgroups(identity, account.pw_gid)
        os.setgid(account.pw_gid)
        os.setuid(account.pw_uid)
        os.umask(0o007)
    with (root / "logs" / (name + "-private.txt")).open("a") as log:
        child = subprocess.Popen([str(v) for v in args], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
            stdout=log, stderr=log, start_new_session=True, preexec_fn=demote if identity else None)
    pid_path.write_text(str(child.pid))


def start(root):
    root, marker = owned(root)
    if marker.get("identities") and os.geteuid() != 0:
        raise RuntimeError("Start the hardened owned runtime as the root operator")
    start_redis(root)
    env = {"PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin", "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1",
        "AWS_EC2_METADATA_DISABLED": "true", "NODE_EXTRA_CA_CERTS": str(root / "tls/ca.crt")}
    identities = marker.get("identities", {})
    for plane in ("control", "data"):
        (root / plane / "run").mkdir(exist_ok=True)
        if identities:
            # Native health probes need this one lock, never config-directory
            # write permission or access to credential/config publication.
            lock = root / plane / "config/scheduler_process"
            if lock.is_symlink(): raise RuntimeError("OWNERSHIP_MISMATCH")
            lock.touch(exist_ok=True)
            account = pwd.getpwnam(identities[plane])
            os.chown(lock, account.pw_uid, account.pw_gid)
            lock.chmod(0o660)
    if identities:
        def executor_identity():
            account = pwd.getpwnam(identities["executor"])
            os.initgroups(account.pw_name, account.pw_gid); os.setgid(account.pw_gid); os.setuid(account.pw_uid)
        run([root / "control/env/bin/python", "-c", "import sys;sys.path.insert(0,sys.argv[1]);from ingress import initialize;initialize(sys.argv[2])",
            REPO / "infra/provisioning-executor", root], root, root / "logs/nginx-initialize-private.txt", env=env, preexec_fn=executor_identity)
    else:
        from ingress import initialize
        initialize(root)
    for plane in ("control", "data"):
        bench = root / plane
        task_env = {**env, "HOME": str(root / "homes" / plane), "FRAPPE_BENCH_ROOT": str(bench)}
        spawn(root, plane + "-web", [bench / "env/bin/gunicorn", "-w", "2" if plane == "control" else "1", "--bind", "unix:" + str(bench / "run/web.sock"),
            "--timeout", "120", "frappe.app:application"], cwd=bench / "sites", env=task_env, identity=identities.get(plane))
        if plane == "data":
            spawn(root, "data-realtime", ["node", "--require", REPO / "infra/provisioning-executor/local_dns.cjs", bench / "apps/frappe/socketio.js"],
                cwd=bench, env={**task_env, "SHD_LOCAL_RUNTIME": str(root)}, identity=identities.get(plane))
    spawn(root, "executor", [root / "control/env/bin/python", REPO / "infra/provisioning-executor/server.py", "--runtime", root],
        cwd=root / "control/sites", env={**env, "HOME": str(root / "homes/executor"), "FRAPPE_BENCH_ROOT": str(root / "control")}, identity=identities.get("executor"))
    spawn(root, "provisioning-worker", [root / "control/env/bin/python", REPO / "infra/provisioning-executor/worker.py", "--runtime", root],
        cwd=root / "control/sites", env={**env, "HOME": str(root / "homes/worker"), "FRAPPE_BENCH_ROOT": str(root / "control")}, identity=identities.get("worker"))
    for task in ("data-worker", "data-scheduler"):
        spawn(root, task, [root / "data/env/bin/python", REPO / "infra/provisioning-executor/data_runtime.py", task, "--runtime", root],
            cwd=root / "data/sites", env={**env, "HOME": str(root / "homes/data"), "FRAPPE_BENCH_ROOT": str(root / "data")}, identity=identities.get("data"))
    if (root / "registry/nginx.conf").exists():
        spawn(root, "nginx", ["nginx", "-c", root / "registry/nginx.conf", "-g", "daemon off;"], cwd=root, env=env, identity=identities.get("executor"))


def stop(root):
    root, _ = owned(root)
    for name in ("nginx", "provisioning-worker", "executor", "data-worker", "data-scheduler", "data-realtime", "data-web", "control-web",
                 "control-cache", "control-queue", "data-cache", "data-queue"):
        path = root / (name + ".pid")
        if not path.exists(): continue
        text = path.read_text().strip()
        if text and Path(f"/proc/{text}/cwd").exists():
            if not Path(f"/proc/{text}/cwd").resolve().is_relative_to(root): raise RuntimeError("PID ownership changed")
            os.killpg(int(text), signal.SIGTERM)
            # RQ's blocking dequeue may take 45s to return after warm shutdown;
            # gunicorn also drains in-flight requests. Keep data/receipts intact.
            for _ in range(550 if name == "data-worker" else 350):
                if not Path(f"/proc/{text}/cwd").exists(): break
                time.sleep(.1)
            else: raise RuntimeError("Owned process did not stop")
        path.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("setup", "start", "stop", "harden", "credentials"))
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--runtime", type=Path)
    parser.add_argument("--domain-suffix", help="New local runtimes only, e.g. smarthelpdesk.localhost")
    parser.add_argument("--control-label", default="platform")
    args = parser.parse_args()
    root = args.runtime or Path.home() / ".local/share/shd-platform" / args.run_id
    if args.action == "setup": root = setup(args.run_id, args.domain_suffix, args.control_label)
    elif args.action == "start": start(root)
    elif args.action == "stop": stop(root)
    elif args.action == "harden":
        from permissions import harden
        _, marker = owned(root)
        # Password files are never command arguments or inherited environment.
        for plane, cache, queue in (("control", 11431, 11432), ("data", 11433, 11434)):
            bench = root / plane
            auth = bench / "config/redis-auth.json"
            if not auth.exists(): atomic_json(auth, {"password": secrets.token_urlsafe(40)})
            password = json.loads(auth.read_text())["password"]
            path = bench / "sites/common_site_config.json"
            config = json.loads(path.read_text())
            config.update(redis_cache=f"redis://:{password}@127.0.0.1:{cache}", redis_queue=f"redis://:{password}@127.0.0.1:{queue}",
                redis_socketio=f"redis://:{password}@127.0.0.1:{queue}", socketio_uds=str(bench / "run/realtime.sock"))
            atomic_json(path, config)
            for kind, port in (("cache", cache), ("queue", queue)):
                (bench / "config" / ("redis-" + kind + ".conf")).write_text(
                    f"bind 127.0.0.1\nport {port}\nprotected-mode yes\nrequirepass {password}\ndir {bench}/redis\ndbfilename {kind}.rdb\n")
                previous = bench / (kind + ".rdb")
                (bench / "redis").mkdir(exist_ok=True)
                if previous.exists() and not (bench / "redis" / previous.name).exists(): shutil.copyfile(previous, bench / "redis" / previous.name)
        harden(root)
    else:
        root, marker = owned(root)
        if os.geteuid() != 0: raise RuntimeError("Root operator required to export synthetic login credentials")
        rows = []
        for path in (root / "broker/resources").glob("*.json"):
            item = json.loads(path.read_text())
            if not item.get("binding_id"): continue
            secret = json.loads((root / "broker/secrets" / (item["binding_id"] + ".json")).read_text())
            rows.append({"tenant_id": item["tenant_id"], "site_key": item["site_key"], "email": item["owner_email"], "password": secret["tenant_password"]})
        path = root / "operator/tenant-credentials.json"
        atomic_json(path, rows)
        os.chown(path, marker["operator_uid"], marker["operator_uid"])
        print("Synthetic login credentials exported to operator/tenant-credentials.json")
