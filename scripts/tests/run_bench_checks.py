"""One-command bench verification for Smart HelpDesk.

Builds the dedicated test site from blank on a native Frappe bench,
seeds the pre-web fixtures (buying price / currency) and the HTTP token,
starts the web server, then runs every suite — SLA calendar, live
ERPNext/MariaDB integration, stock-reservation concurrency, the
authenticated HTTP boundary and the Desk role acceptance (three
business flows executed as the AIS role holders on their own dataset,
plus cross-customer and expired-approval denial cases), and the AI-1
read-only ERP context boundary — writes
data/business_validation.json and exits non-zero if anything fails,
so CI can gate on it.

Prerequisites: a bench with frappe + erpnext apps (see README), MariaDB
and Redis reachable, and the MariaDB root password available via
--db-root-password, $SHD_DB_ROOT_PASSWORD or a password file
(default ~/.dbpass when present).

Usage:
    python scripts/tests/run_bench_checks.py [--bench ~/frappe-bench]
        [--site shd-test.localhost] [--keep-site]
"""
import argparse
import json
import os
import shutil
import socket
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from evidence import code_reference

ROOT = Path(__file__).resolve().parents[2]
APP_DIR = ROOT / "apps" / "smart_helpdesk"
RUN_STARTED = datetime.now(UTC).isoformat()
COMMANDS = []
SUITES = ("smart_helpdesk.tests.integration.run",
          "smart_helpdesk.tests.integration.run_concurrency",
          "smart_helpdesk.tests.http_smoke.run",
          "smart_helpdesk.tests.acceptance.run",
          "smart_helpdesk.tests.ai_context.run",
          "smart_helpdesk.tests.owner_tasks.run",
          "smart_helpdesk.tests.agent_protocol.run")
DELIVERY_SUITES = ("smart_helpdesk.tests.supply_queries.run",
                   "smart_helpdesk.tests.inventory_delivery.run",
                   "smart_helpdesk.tests.finance_delivery.run",
                   "smart_helpdesk.tests.review_delivery.run")
DELIVERY_SUITES += ("smart_helpdesk.tests.concurrency_delivery.run",)
DELIVERY_SUITES += ("smart_helpdesk.tests.native_access.run",)
SERVICE_SUITES = tuple(f"smart_helpdesk.tests.test_{suite}.run" for suite in (
    "b02_sla_queue", "b03_dispatch_schedule", "b04_technician_flow",
    "b05_equipment_pm", "b06_kpi_dashboard", "b07_alerts_notifications",
))


def fail(message, process=None):
    print("ERROR:", message)
    if process is not None:
        print(((process.stdout or "") + (process.stderr or ""))[-8000:])
    raise SystemExit(1)


def run(arguments, cwd, check=True, env=None):
    shown = [str(a) for a in arguments]
    for index, value in enumerate(shown[:-1]):
        if value in ("--db-root-password", "--admin-password"):
            shown[index + 1] = "********"
    print("+", " ".join(shown), flush=True)
    process = subprocess.run([str(a) for a in arguments], check=False, cwd=cwd, env=env,
                             stdin=subprocess.DEVNULL,
                             capture_output=True, text=True, encoding="utf-8",
                             errors="replace")
    COMMANDS.append({"command": " ".join(shown), "exit_code": process.returncode})
    if check and process.returncode:
        fail(f"command failed ({process.returncode})", process)
    return process


def bench_execute(bench, bench_dir, site, method, evidence_dir=None):
    process = run([bench, "--site", site, "execute", method], cwd=bench_dir,
                  check=False)
    if evidence_dir:
        (evidence_dir / (method.replace(".", "_") + ".txt")).write_text(
            process.stdout + process.stderr, encoding="utf-8")
    if process.returncode:
        print(((process.stdout or "") + (process.stderr or ""))[-8000:])
        return {"scope": method, "success": False,
                "error": f"exit {process.returncode}"}
    for line in reversed(process.stdout.splitlines()):
        if line.startswith("{"):
            report = json.loads(line)
            report.setdefault("scope", method)
            return report
    return {"scope": method, "success": False, "error": "no JSON report"}


def tcp_open(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=2):
            return True
    except OSError:
        return False


def ensure_redis(bench_dir):
    """Frappe expects the bench Redis instances (cache/queue/socketio) to
    answer on the ports in common_site_config.json; a bare CI bench has
    none running and the ERPNext install dies on the first cache write.
    Spawn a plain redis-server for every configured port that is closed
    and return the processes so the caller can stop them afterwards."""
    config = {}
    config_path = bench_dir / "sites" / "common_site_config.json"
    if config_path.is_file():
        config = json.loads(config_path.read_text(encoding="utf-8"))
    spawned = []
    for key, default in (("redis_cache", 11000), ("redis_queue", 12000),
                         ("redis_socketio", 13000)):
        port = urlparse(config.get(key, "")).port or default
        if tcp_open(port):
            continue
        if not shutil.which("redis-server"):
            fail(f"port {port} ({key}) is closed and redis-server is not on PATH")
        print(f"Starting redis-server on :{port} ({key})")
        spawned.append(subprocess.Popen(
            ["redis-server", "--bind", "127.0.0.1", "--port", str(port), "--save", "",
             "--appendonly", "no"],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL))
        for _ in range(25):
            if tcp_open(port):
                break
            time.sleep(0.2)
    return spawned


def wait_for_web(site, port, timeout=120):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            request = Request(f"http://127.0.0.1:{port}/",
                              headers={"Host": site})
            with urlopen(request, timeout=5) as response:
                if response.status in (200, 302):
                    return True
        except (URLError, TimeoutError):
            pass
        time.sleep(2)
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bench", type=Path, default=None,
                        help="bench directory (default: $BENCH_DIR, ~/frappe-bench, or cwd)")
    parser.add_argument("--site", default="shd-test.localhost")
    parser.add_argument("--admin-password", default="admin")
    parser.add_argument("--db-root-password", default=os.environ.get("SHD_DB_ROOT_PASSWORD"))
    parser.add_argument("--db-root-username", default="root")
    parser.add_argument("--app-path", type=Path, default=APP_DIR,
                        help="explicit app source to verify; defaults to this repository")
    parser.add_argument("--output", type=Path, default=None,
                        help="report path; default is a new evidence run directory")
    parser.add_argument("--db-root-password-file", type=Path, default=None)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--delivery", action="store_true", help="include C01–C06 delivery suites")
    parser.add_argument("--suite", action="append", choices=SUITES + DELIVERY_SUITES + SERVICE_SUITES,
                        help="run selected suites; repeat for targeted reruns on a disposable site")
    parser.add_argument("--keep-site", action="store_true",
                        help="do not drop an existing test site first (still rebuilds nothing)")
    args = parser.parse_args()

    bench_dir = args.bench or (Path(os.environ["BENCH_DIR"]) if os.environ.get("BENCH_DIR")
                               else Path.home() / "frappe-bench")
    if not (bench_dir / "sites").is_dir():
        if (Path.cwd() / "sites").is_dir():
            bench_dir = Path.cwd()
        else:
            fail(f"bench directory not found: {bench_dir}")
    bench = shutil.which("bench") or str(bench_dir / "env" / "bin" / "bench")
    password = args.db_root_password
    if not password:
        password_file = args.db_root_password_file or Path.home() / ".dbpass"
        if password_file.is_file():
            password = password_file.read_text(encoding="utf-8").strip()
    if not password:
        fail("MariaDB root password required (--db-root-password, "
             "$SHD_DB_ROOT_PASSWORD or --db-root-password-file)")

    # 1. Make sure THIS repo's app is the one the bench runs.
    bench_app = bench_dir / "apps" / "smart_helpdesk"
    app_dir = args.app_path.resolve()
    if not bench_app.exists():
        print(f"Linking {bench_app} -> {app_dir}")
        os.symlink(app_dir, bench_app)
        run([bench_dir / "env" / "bin" / "pip", "install", "-e", "apps/smart_helpdesk"],
            cwd=bench_dir)
    elif Path(os.path.realpath(bench_app)) != app_dir:
        fail(f"bench app points to {os.path.realpath(bench_app)}, not requested source {app_dir}; resolve the app link before testing")
    imported = run([bench_dir / "env" / "bin" / "python", "-c",
                    "import smart_helpdesk; print(smart_helpdesk.__file__)"], cwd=bench_dir)
    imported_app = Path(imported.stdout.strip().splitlines()[-1]).resolve().parent.parent
    if imported_app != app_dir:
        fail(f"Python imports {imported_app}, not requested source {app_dir}; reinstall the editable app before testing")
    apps_txt = bench_dir / "sites" / "apps.txt"
    names = apps_txt.read_text(encoding="utf-8").split() if apps_txt.exists() else []
    if "smart_helpdesk" not in names:
        apps_txt.write_text("\n".join([*names, "smart_helpdesk"]) + "\n",
                            encoding="utf-8")

    site = args.site
    if not site.startswith("shd-test.") or "/" in site or "\\" in site or ".." in site:
        fail("test site name must start with shd-test. (suite guard)")
    if (bench_dir / "sites" / site).resolve().parent != (bench_dir / "sites").resolve():
        fail("Test site must stay directly inside this Bench's sites directory")
    if tcp_open(args.port):
        fail(f"Web port {args.port} is already in use; stop the test web process or select another port")
    os.environ["SHD_TEST_PORT"] = str(args.port)
    os.environ["SHD_TEST_HTTP_PORT"] = str(args.port)

    # 1b. The bench Redis instances must answer before any site work:
    #     the ERPNext install writes through the cache layer and dies
    #     with ConnectionError on port 11000 when redis_cache is down.
    redis_procs = ensure_redis(bench_dir)
    try:
        _run_all(args, bench, bench_dir, site, password, redis_procs)
    finally:
        for proc in redis_procs:
            proc.terminate()


def _run_all(args, bench, bench_dir, site, password, redis_procs):
    if tcp_open(args.port):
        fail(f"port {args.port} is already in use; refusing to test against an unrelated web process")
    # 2. Blank test site: drop any previous one, create fresh, install apps.
    if not args.keep_site and (bench_dir / "sites" / site).exists():
        run([bench, "drop-site", site, "--force", "--no-backup",
             "--db-root-username", args.db_root_username, "--db-root-password", password],
            cwd=bench_dir)
    if not (bench_dir / "sites" / site).exists():
        # --db-root-username must be explicit: without it frappe prompts
        # "Enter mysql super user [root]:" and blocks forever on a TTY.
        run([bench, "new-site", site, "--db-root-username", args.db_root_username,
             "--db-root-password", password,
             "--admin-password", args.admin_password, "--install-app", "erpnext"],
            cwd=bench_dir)
    run([bench, "--site", site, "install-app", "smart_helpdesk"], cwd=bench_dir)
    run([bench, "--site", site, "migrate"], cwd=bench_dir)
    run([bench, "build", "--app", "smart_helpdesk"], cwd=bench_dir)
    run([bench, "--site", site, "set-config", "allow_tests", "true"], cwd=bench_dir)

    checks = []
    web = None
    output = args.output or ROOT / "docs" / "evidence" / "runs" / (
        datetime.now(UTC).strftime("%Y-%m-%d-bench-%H%M%S-%f")
    ) / "business_validation.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    log_path = output.parent / "web.txt"
    try:
        # 3. Fixtures (buying price / currency / master data) and the HTTP
        #    token are prepared BEFORE the web server starts.
        checks.append(bench_execute(bench, bench_dir, site,
                                    "smart_helpdesk.tests.fixtures.seed"))
        checks.append(bench_execute(bench, bench_dir, site,
                                    "smart_helpdesk.tests.fixtures.prepare_http_token"))

        # 4. Web up, then the live suites.
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with open(log_path, "w", encoding="utf-8") as log:
            web = subprocess.Popen([bench, "--site", site, "serve",
                                    "--port", str(args.port), "--noreload"],
                                   cwd=bench_dir, stdin=subprocess.DEVNULL,
                                   env={**os.environ, "CI": "1"},
                                   stdout=log, stderr=log)
        if not wait_for_web(site, args.port):
            fail(f"web server did not answer on port {args.port}; see {log_path}")
        print(f"Web serving {site} on :{args.port}")
        for method in args.suite or SUITES + (DELIVERY_SUITES + SERVICE_SUITES if args.delivery else ()):
            checks.append(bench_execute(bench, bench_dir, site, method, output.parent))
    finally:
        if web is not None:
            web.terminate()
            try:
                web.wait(timeout=15)
            except subprocess.TimeoutExpired:
                web.kill()

    # 5. Deterministic SLA calendar suite (pure Python, no site needed).
    calendar = run([bench_dir / "env" / "bin" / "python", "-m", "unittest",
                    "smart_helpdesk.tests.test_calendar", "-v"],
                   cwd=bench_dir, check=False)
    print(calendar.stderr)
    checks.append({"scope": "deterministic_sla_calendar", "tests": 5,
                   "success": calendar.returncode == 0})
    bedrock = run([bench_dir / "env" / "bin" / "python", "-m", "unittest",
                   "smart_helpdesk.tests.test_bedrock", "-v"], cwd=bench_dir, check=False)
    print(bedrock.stderr)
    checks.append({"scope": "bedrock_converse_adapter", "tests": 15,
                   "live_aws": False, "success": bedrock.returncode == 0})

    success = all(c.get("success") for c in checks)
    versions = bench_execute(bench, bench_dir, site, "smart_helpdesk.runtime_versions.get_versions")
    output.write_text(json.dumps({
        "checked_at": datetime.now(UTC).isoformat(),
        "environment": {"runner": "bench", "site": site, **versions},
        "ai_runtime_included": True, "live_model_included": False,
        "success": success, "results": checks},
        indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (output.parent / "result.json").write_text(json.dumps({
        "run_id": output.parent.name, "started_at": RUN_STARTED,
        "finished_at": datetime.now(UTC).isoformat(),
        "task_ids": ["C01", "C02", "C03", "C04", "C05", "C06"] if args.delivery else ["S00"],
        "code_ref": code_reference(args.app_path),
        "layer": "native", "environment": {"site": site, "port": args.port, **versions},
        "commands": COMMANDS, "results": [{"test_id": c.get("scope"),
            "status": "PASS" if c.get("success") else "FAIL", "artifact": output.name} for c in checks],
        "limitations": ["Synthetic dataset; does not prove browser acceptance, migration/restore or human domain review."],
        "overall_status": "PASS" if success else "FAIL"}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for check in checks:
        print(("PASS " if check.get("success") else "FAIL "), check.get("scope"))
    print("Evidence:", output)
    raise SystemExit(0 if success else 1)


if __name__ == "__main__":
    main()
