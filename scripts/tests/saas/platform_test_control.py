"""Explicit synthetic-only fault/inspection harness. Not installed or whitelisted."""
import argparse
import json
import os
import signal
import re
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "infra/provisioning-executor"))
from localio import atomic_json, owned

parser = argparse.ArgumentParser()
parser.add_argument("action", choices=("fault", "lease", "stop-service", "customer", "registry", "summary", "redis-loss", "file-probe", "site-state", "queue", "queue-state", "repair-setup", "empty-owner", "private-file", "scheduler-state", "rotate-demo-password"))
parser.add_argument("--runtime", required=True)
parser.add_argument("--value")
args = parser.parse_args()
root, marker = owned(args.runtime)
if os.geteuid() != 0 or not marker.get("synthetic") or not marker["domain_suffix"].endswith(".localhost"):
    raise RuntimeError("Synthetic root operator required")
value = json.loads(args.value if args.value is not None else (sys.stdin.read() or "{}"))
if args.action == "fault":
    if set(value) - {"fail_before", "crash_worker_after", "crash_worker_after_steps", "ingress_invalid_once", "ingress_health_once"}:
        raise RuntimeError("Fault not allowlisted")
    atomic_json(root / "broker/faults.json", value)
    if marker.get("identities"):
        import pwd
        os.chown(root / "broker/faults.json", pwd.getpwnam(marker["identities"]["executor"]).pw_uid, -1)
elif args.action == "redis-loss":
    import redis
    config = json.loads((root / "control/sites/common_site_config.json").read_text())
    for kind in ("cache", "queue"):
        endpoint = config["redis_" + kind]
        from urllib.parse import urlparse
        if urlparse(endpoint).hostname != "127.0.0.1" or urlparse(endpoint).port not in {11431, 11432}:
            raise RuntimeError("OWNERSHIP_MISMATCH")
        redis.Redis.from_url(endpoint).flushdb()
    print(json.dumps({"control_redis_lost": True, "data_redis_untouched": True}))
elif args.action == "stop-service":
    name = value["name"]
    if name not in {"provisioning-worker", "executor", "control-web", "control-cache", "control-queue", "data-worker", "data-scheduler"}:
        raise RuntimeError("Service not allowlisted")
    path = root / (name + ".pid")
    pid = int(path.read_text())
    process = Path(f"/proc/{pid}/cwd")
    if process.exists():
        if not process.resolve().is_relative_to(root): raise RuntimeError("OWNERSHIP_MISMATCH")
        os.killpg(pid, signal.SIGTERM)
        for _ in range(100):
            if not process.exists(): break
            time.sleep(.1)
        else: raise RuntimeError("Owned service did not stop")
    path.unlink(missing_ok=True)
elif args.action == "scheduler-state":
    import subprocess
    script = "import frappe;frappe.init('',sites_path='.');from frappe.utils.scheduler import is_schduler_process_running;import json;print(json.dumps({'native_running':is_schduler_process_running()}))"
    p = subprocess.run(["/usr/sbin/runuser", "-u", marker["identities"]["data"], "--", str(root / "data/env/bin/python"), "-c", script],
        cwd=root / "data/sites", env={"PATH": "/usr/bin:/bin", "FRAPPE_BENCH_ROOT": str(root / "data")}, capture_output=True, text=True)
    if p.returncode:
        (root / "logs/scheduler-probe-private.txt").write_text(p.stderr)
        raise RuntimeError("NATIVE_SCHEDULER_PROBE_FAILED")
    state = json.loads((root / "data/run/scheduler-state.json").read_text())
    state.update(json.loads(p.stdout))
    print(json.dumps(state))
elif args.action == "registry":
    from ingress import current, switch
    if value["kind"] == "save":
        atomic_json(root / "broker/saved-registry.json", {"directory": str((root / "registry/active").resolve())})
    elif value["kind"] == "restore":
        directory = Path(json.loads((root / "broker/saved-registry.json").read_text())["directory"])
        if directory.parent != root / "registry": raise RuntimeError("OWNERSHIP_MISMATCH")
        switch(root, directory)
    elif value["kind"] == "stale":
        switch(root, root / "registry/bootstrap")
    elif value["kind"] == "forged":
        import shutil
        directory = root / "registry/synthetic-forged"
        directory.mkdir(exist_ok=True)
        envelope = json.loads((root / "registry/active/manifest.json").read_text())
        envelope["body"]["generation"] += 1000
        atomic_json(directory / "manifest.json", envelope)
        for name in ("routes.conf", "origins.conf"):
            shutil.copyfile(root / "registry/active" / name, directory / name)
        import pwd
        executor_uid = pwd.getpwnam(marker["identities"]["executor"]).pw_uid
        os.chown(directory, executor_uid, -1)
        for item in directory.iterdir(): os.chown(item, executor_uid, -1)
        switch(root, directory)
    elif value["kind"] == "status":
        try:
            body = current(root)
            print(json.dumps({"generation": body["generation"], "hosts": len(body["tenants"]), "error": None}))
        except RuntimeError as error:
            print(json.dumps({"error": str(error)}))
    else: raise RuntimeError("Invalid registry test operation")
else:
    import frappe
    os.chdir(root / "control/sites")
    frappe.init(marker["control_site"], sites_path="."); frappe.connect(); frappe.set_user("Administrator")
    if args.action == "empty-owner":
        from frappe.utils.password import update_password
        from shd_platform.security import command_mode
        from shd_platform.service import audit
        email = "empty-" + marker["run_id"] + "@p2.example.invalid"
        if not frappe.db.exists("User", email):
            frappe.get_doc({"doctype": "User", "email": email, "first_name": "Synthetic Empty Owner",
                "user_type": "Website User", "send_welcome_email": 0,
                "roles": [{"role": "SHD Tenant Owner"}]}).insert()
        credentials = json.loads((root / "operator/demo-credentials.json").read_text())
        update_password(email, credentials["password"])
        with command_mode(): audit("synthetic_empty_owner_prepared", reason="Real browser empty-list acceptance")
        frappe.db.commit()
        credentials["empty"] = email
        atomic_json(root / "operator/demo-credentials.json", credentials)
        os.chown(root / "operator/demo-credentials.json", marker["operator_uid"], marker["operator_uid"])
        print(json.dumps({"email": email, "membership_count": frappe.db.count("Platform Membership", {"principal": email})}))
    elif args.action == "lease":
        from shd_platform.security import command_mode
        from shd_platform.service import audit
        job = frappe.get_doc("Platform Provisioning Job", value["operation_id"])
        if job.status != "Running": raise RuntimeError("Only simulate an existing running lease")
        with command_mode():
            frappe.db.sql("UPDATE `tabPlatform Provisioning Job` SET lease_until=UTC_TIMESTAMP(6)-INTERVAL 1 SECOND WHERE name=%s", job.name)
            audit("synthetic_lease_expiry", job.tenant, job.name, reason="Controlled crash recovery acceptance")
            frappe.db.commit()
    elif args.action == "summary":
        jobs = frappe.get_all("Platform Provisioning Job", fields=["name", "tenant", "kind", "status", "attempts", "fence", "step", "error_code"])
        publications = frappe.get_all("Platform Registry Publication", fields=["generation", "status", "desired_hash"])
        attempts = frappe.get_all("Platform Operation Attempt", fields=["operation", "attempt", "fence", "status", "error_code"])
        print(json.dumps({"jobs": jobs, "publications": publications, "attempts": attempts}, default=str))
    else:
        tenant = frappe.get_doc("Platform Tenant", value["tenant_id"])
        binding = frappe.get_doc("Platform Site Binding", tenant.binding)
        if binding.pool != marker["pool"]: raise RuntimeError("OWNERSHIP_MISMATCH")
        resource = json.loads((root / "broker/resources" / (binding.name + ".json")).read_text())
        if resource["tenant_id"] != tenant.name or resource["site_key"] != binding.site_key:
            raise RuntimeError("OWNERSHIP_MISMATCH")
        frappe.destroy()
        # These planes deliberately use different Redis endpoints. Frappe's
        # process-global clients survive destroy(); a test operator switching
        # planes must reconnect, like the product's separate subprocesses.
        frappe.cache = None
        frappe.client_cache = None
        os.chdir(root / "data/sites")
        frappe.init(binding.site_key, sites_path="."); frappe.connect(); frappe.set_user("Administrator")
        if args.action == "rotate-demo-password":
            import secrets, subprocess
            from frappe.utils.password import update_password
            from frappe.sessions import clear_sessions
            secret_path = root / "broker/secrets" / (resource["binding_id"] + ".json")
            previous = secret_path.stat()
            secret = json.loads(secret_path.read_text())
            retired = secret["tenant_password"].encode()
            secret["tenant_password"] = secrets.token_urlsafe(28)
            users = [resource["owner_email"], "service-" + resource["tenant_id"][:8] + "@platform.invalid"]
            for user in users:
                if not frappe.db.exists("User", user): raise RuntimeError("OWNERSHIP_MISMATCH")
                update_password(user, secret["tenant_password"])
                clear_sessions(user=user)
            frappe.db.commit()
            atomic_json(secret_path, secret)
            os.chown(secret_path, previous.st_uid, previous.st_gid)
            paths = subprocess.run(["git", "-c", "safe.directory=" + str(REPO), "ls-files", "--cached", "--others", "--exclude-standard", "-z"], cwd=REPO, capture_output=True, check=True).stdout.decode().split("\0")
            matches = [name for name in paths if name and (REPO / name).is_file()
                and (REPO / name).suffix.lower() in {".py", ".json", ".md", ".txt", ".js", ".ts", ".tsx", ".html", ".yml", ".yaml", ".cjs", ".mjs", ".css", ".toml", ".svg", ".sh", ".ps1"}
                and retired in (REPO / name).read_bytes()]
            frappe.destroy(); frappe.cache = None; frappe.client_cache = None
            os.chdir(root / "control/sites")
            frappe.init(marker["control_site"], sites_path="."); frappe.connect(); frappe.set_user("Administrator")
            from shd_platform.security import command_mode
            from shd_platform.service import audit
            with command_mode(): audit("synthetic_credential_rotation", resource["tenant_id"], reason="Diagnostic emitted synthetic credential; rotated both users and revoked sessions")
            frappe.db.commit(); frappe.destroy()
            print(json.dumps({"rotated_users": len(users), "sessions_revoked": True,
                "retired_credential_matched_paths": matches, "tenant_id": resource["tenant_id"]}))
            raise SystemExit(int(bool(matches)))
        if args.action == "private-file":
            name = "p2-private-" + tenant.name[:8] + ".txt"
            existing = frappe.db.get_value("File", {"file_name": name}, "file_url")
            if not existing:
                from frappe.utils.file_manager import save_file
                item = save_file(name, b"Synthetic private P2 evidence\n", "Company", resource["company"], is_private=1)
                frappe.db.commit()
                existing = item.file_url
            # Use the same private path and native File permission as production.
            print(json.dumps({"url": existing}))
            frappe.destroy()
            raise SystemExit(0)
        if args.action == "repair-setup":
            if not frappe.db.get_default("shd_platform_bootstrap_hash") or not frappe.is_setup_complete():
                raise RuntimeError("Verified bootstrap required")
            before = {name: frappe.db.count(name) for name in ("Customer", "SHD Equipment", "SHD Request")}
            home = frappe.db.get_default("desktop:home_page")
            if home == "setup-wizard":
                from frappe.desk.page.setup_wizard.setup_wizard import disable_future_access
                disable_future_access()
                frappe.clear_cache(); frappe.db.commit()
            after = {name: frappe.db.count(name) for name in before}
            print(json.dumps({"before_home": home, "after_home": frappe.db.get_default("desktop:home_page"),
                "business_counts_preserved": before == after, "setup_complete": frappe.is_setup_complete()}))
            frappe.destroy()
            raise SystemExit(0)
        if args.action in {"queue", "queue-state"}:
            from frappe.utils.background_jobs import get_queue
            from rq.job import Job
            if args.action == "queue":
                if not re.fullmatch(r"p2-probe-[a-f0-9]{16}", value["key"]): raise RuntimeError("Invalid probe key")
                frappe.set_user(resource["owner_email"])
                from admission_probe import run as probe
                job = frappe.enqueue(probe, queue="short", key=value["key"], hold=value.get("hold", 0), timeout=30)
                print(json.dumps({"job_id": job.id}))
            else:
                job = Job.fetch(value["job_id"], connection=get_queue("short").connection)
                method = job.kwargs.get("method")
                expected = job.kwargs.get("site") == binding.site_key and callable(method) and method.__module__ == "admission_probe" and method.__name__ == "run"
                if not expected: raise RuntimeError("OWNERSHIP_MISMATCH")
                print(json.dumps({"status": job.get_status().value,
                    "stage": frappe.cache.get_value(value["key"] + ":stage"),
                    "site": binding.site_key, "result": job.result if job.is_finished else None}))
            frappe.destroy()
            raise SystemExit(0)
        if args.action in {"file-probe", "site-state"}:
            if args.action == "file-probe":
                name = "p2-admission-" + tenant.name[:8] + ".txt"
                path = root / "data/sites" / binding.site_key / "public/files" / name
                path.write_text("Synthetic P2 admission probe\n")
                import pwd, grp
                os.chown(path, pwd.getpwnam(marker["identities"]["data"]).pw_uid, grp.getgrnam(marker["groups"]["data"]).gr_gid)
                path.chmod(0o640)
                print(json.dumps({"path": "/files/" + name}))
            else:
                cfg = json.loads((root / "data/sites" / binding.site_key / "site_config.json").read_text())
                print(json.dumps({"site": binding.site_key, "paused": cfg.get("shd_tenant_paused"),
                    "license": cfg.get("shd_platform_license_state"), "sessions": frappe.db.count("Sessions"),
                    "customer_count": frappe.db.count("Customer"), "db_exists": True,
                    "home": frappe.db.get_default("desktop:home_page"), "setup_complete": frappe.is_setup_complete(),
                    "company_exists": bool(frappe.db.exists("Company", resource["company"])),
                    "owner_enabled": bool(frappe.db.exists("User", {"name": resource["owner_email"], "enabled": 1})),
                    "bootstrap": bool(frappe.db.get_default("shd_platform_bootstrap_hash")), "ai_disabled": bool(cfg.get("shd_disable_ai"))}))
            frappe.destroy()
            raise SystemExit(0)
        name = "Synthetic Existing Data - " + tenant.name[:8]
        suffix = value.get("suffix", "")
        if not re.fullmatch(r"[a-z0-9]{0,8}", suffix): raise RuntimeError("Invalid synthetic label")
        name += suffix
        if not frappe.db.exists("Customer", name):
            frappe.get_doc({"doctype": "Customer", "customer_name": name, "customer_type": "Company",
                "customer_group": "Commercial", "territory": "All Territories"}).insert()
            frappe.db.commit()
        print(json.dumps({"customer": name, "count": frappe.db.count("Customer")}))
    frappe.destroy()
