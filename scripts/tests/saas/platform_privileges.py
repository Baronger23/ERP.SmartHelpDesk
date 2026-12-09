"""Run as the local root operator; probe actual per-UID denial without mutation."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "infra/provisioning-executor"))
from localio import owned

parser = argparse.ArgumentParser()
parser.add_argument("--runtime", required=True)
parser.add_argument("--evidence", type=Path, required=True)
parser.add_argument("--reference-pool", type=Path)
parser.add_argument("--reference-evidence", type=Path)
args = parser.parse_args()
root, marker = owned(args.runtime)
if os.geteuid() != 0 or not marker.get("identities"): raise RuntimeError("Hardened synthetic runtime and root operator required")
args.evidence.mkdir(parents=True, exist_ok=False)
results = []

def check(name, condition, expected, actual):
    results.append({"test_id": name, "status": "PASS" if condition else "FAIL", "expected": expected, "actual": actual})

def access(role, path, write=False):
    code = "import os,sys; p=sys.argv[1]; fd=os.open(p,os.O_WRONLY|os.O_APPEND) if sys.argv[2]=='write' else os.open(p,os.O_RDONLY);os.close(fd)"
    child = subprocess.run(["runuser", "-u", marker["identities"][role], "--", "/usr/bin/python3", "-c", code, str(path), "write" if write else "read"], capture_output=True)
    return child.returncode == 0

cp = root / "control/sites" / marker["control_site"] / "site_config.json"
sites = sorted((root / "data/sites").glob("*.localhost/site_config.json"))
if not sites: raise RuntimeError("At least one actually provisioned tenant required")
for role in ("control", "worker", "data"):
    for label, path in (("operator-login", root / "operator/demo-credentials.json"),
            ("db-broker", root / "broker/db-broker.json"), ("signing-key", root / "registry/signing.key")):
        permitted = access(role, path)
        check(f"P2-uid-{role}-{label}-deny", not permitted, "Private credential unreadable", {"readable": permitted})
    permitted = access(role, cp)
    check(f"P2-uid-{role}-control-config", permitted == (role in {"control", "worker"}), "Only Control realm can read Control DB credentials", {"readable": permitted})
    permitted = access(role, root / "worker/executor.key")
    check(f"P2-uid-{role}-executor-key", permitted == (role == "worker"), "Only provisioning worker receives executor capability", {"readable": permitted})
    for index, path in enumerate(sites):
        permitted = access(role, path)
        check(f"P2-uid-{role}-data-{index}-read", permitted == (role == "data"), "Only Data realm reads Data DB credentials", {"readable": permitted})
        permitted = access(role, path, True)
        check(f"P2-uid-{role}-data-{index}-policy-write-deny", not permitted, "Only executor can publish activation policy", {"writable": permitted})
    permitted = access(role, cp, True)
    check(f"P2-uid-{role}-control-policy-write-deny", not permitted, "Control backend cannot replace runtime config", {"writable": permitted})

for name, identity in marker["identities"].items():
    pidfile = root / {"control": "control-web.pid", "data": "data-web.pid", "worker": "provisioning-worker.pid", "executor": "executor.pid"}[name]
    pid = pidfile.read_text().strip()
    import pwd
    expected = pwd.getpwnam(identity).pw_uid
    observed = next(line for line in Path(f"/proc/{pid}/status").read_text().splitlines() if line.startswith("Uid:")).split()[1:]
    check("P2-process-uid-" + name, observed == [str(expected)] * 4 and expected != 0, "Actual live process drops root/operator identity", {"uid": observed, "expected_uid": expected})

import pymysql
import secrets
broker = json.loads((root / "broker/db-broker.json").read_text())
connection = pymysql.connect(user=broker["username"], password=broker["password"], unix_socket="/run/mysqld/mysqld.sock", autocommit=True)
with connection.cursor() as cursor:
    cursor.execute("SHOW GRANTS")
    grants = [row[0].split(" IDENTIFIED")[0] for row in cursor.fetchall()]
    bounded = any("EXECUTE ON PROCEDURE" in grant for grant in grants) and not any(
        word in grant for grant in grants for word in ("CREATE USER", "GRANT OPTION", "ALL PRIVILEGES"))
    check("P2-broker-execute-only", bounded, "Broker can execute only its pool allocator, not manage arbitrary users/DBs", grants)
    try:
        cursor.execute("SELECT User FROM mysql.user LIMIT 1")
        denied = False
    except pymysql.MySQLError as error: denied = error.args[0] in {1044, 1142}
    check("P2-broker-system-tables-denied", denied, "No read access to MariaDB accounts", {"denied": denied})
    binding_path = next(path for path in (root / "broker/resources").glob("*.json")
        if json.loads(path.read_text()).get("binding_id"))
    binding = json.loads(binding_path.read_text())
    try:
        cursor.callproc(broker["allocator_database"] + "." + broker["procedure"], ["x" * 36, binding["tenant_id"], secrets.token_urlsafe(32)])
        denied = False
    except pymysql.MySQLError as error: denied = error.args[0] == 1644
    check("P2-broker-input-allowlist", denied, "Invalid identifiers rejected inside definer boundary", {"denied": denied})
    try:
        cursor.callproc(broker["allocator_database"] + "." + broker["procedure"], [binding["binding_id"], "00000000-0000-0000-0000-000000000000", secrets.token_urlsafe(32)])
        denied = False
    except pymysql.MySQLError as error: denied = error.args[0] == 1644
    check("P2-broker-allocation-owner-mismatch", denied, "Existing allocation cannot be reassigned by an executor credential", {"denied": denied})
connection.close()
configs = [(path, json.loads(path.read_text())) for path in sites]
reference_databases = [("control", json.loads(cp.read_text())["db_name"], "tabUser")]
if args.reference_pool:
    if not args.reference_evidence or not args.reference_evidence.resolve().is_relative_to(REPO / "docs/evidence/runs"):
        raise RuntimeError("A historical owned-pool baseline is required")
    historical = json.loads(args.reference_evidence.read_text(encoding="utf-8"))
    reference_root = args.reference_pool.resolve()
    reference_marker = json.loads((reference_root / "owner.json").read_text())
    if (reference_root.parent != Path(marker["operator_home"]) / ".local/share/shd-saas"
            or reference_marker["root"] != str(reference_root) or reference_marker["run_id"] != reference_root.name):
        raise RuntimeError("OWNERSHIP_MISMATCH")
    import re
    for index, site in enumerate(reference_marker["sites"]):
        if not re.fullmatch(r"shd-test\.p1-" + re.escape(reference_root.name) + r"-(ais|bms)\.localhost", site):
            raise RuntimeError("OWNERSHIP_MISMATCH")
        config = json.loads((reference_root / "sites" / site / "site_config.json").read_text())
        connection = pymysql.connect(user=config.get("db_user") or config["db_name"], password=config["db_password"],
            database=config["db_name"], unix_socket="/run/mysqld/mysqld.sock", autocommit=True)
        with connection.cursor() as cursor:
            cursor.execute("SELECT name FROM tabCompany ORDER BY name"); companies = [row[0] for row in cursor.fetchall()]
        connection.close()
        label = "AIS" if site.endswith("-ais.localhost") else "BMS"
        expected = next(row["actual"] for row in historical["results"] if row["test_id"] == "P1-T2-" + label + "-native-company")
        check("P2-reference-p1-positive-" + str(index), sorted(companies) == sorted(expected),
            "Existing AIS/BMS companies match the historical P1 baseline", {"site": site, "company_count": len(companies), "baseline_matches": companies == sorted(expected)})
        probe = subprocess.run(["curl", "--silent", "--max-time", "15", "--cacert", str(reference_root / "tls/ca.crt"),
            "--resolve", site + ":8443:127.0.0.1", "--output", "/dev/null", "--write-out", "%{http_code}",
            "https://" + site + ":8443/login"], capture_output=True, text=True)
        check("P2-protected-p1-http-positive-" + str(index), probe.returncode == 0 and probe.stdout == "200",
            "Protected demo AIS/BMS ingress remains online", {"http": probe.stdout})
        reference_databases.append(("p1-" + str(index), config["db_name"], "tabCompany"))
identities = []
for index, (path, config) in enumerate(configs):
    connection = pymysql.connect(user=config.get("db_user") or config["db_name"], password=config["db_password"],
        database=config["db_name"], unix_socket="/run/mysqld/mysqld.sock", autocommit=True)
    with connection.cursor() as cursor:
        cursor.execute("SELECT DATABASE(),CURRENT_USER()")
        identity = cursor.fetchone()
        identities.append(identity)
        check("P2-db-own-positive-" + str(index), identity[0] == config["db_name"], "Tenant DB credential serves its own database", {"db_identity": identity})
        cursor.execute("SELECT COUNT(*) FROM tabUser WHERE name=%s", ("admin@p2.example.invalid",))
        present = cursor.fetchone()[0]
        check("P2-no-implicit-platform-erp-admin-" + str(index), present == 0, "Platform Admin has no default ERP account", {"present": bool(present)})
        for label, database, table in reference_databases:
            if not __import__("re").fullmatch(r"[A-Za-z0-9_]{1,64}", database): raise RuntimeError("Invalid owned DB name")
            try:
                cursor.execute("SELECT name FROM `" + database + "`." + table + " LIMIT 1")
                denied = False
            except pymysql.MySQLError as error: denied = error.args[0] in {1044, 1142}
            check(f"P2-db-{index}-reference-{label}-denied", denied, "Tenant principal cannot read CP or existing AIS/BMS DB", {"denied": denied})
        for other_index, (_, other) in enumerate(configs):
            if other_index == index: continue
            try:
                cursor.execute("SELECT name FROM `" + other["db_name"] + "`.tabCompany LIMIT 1")
                denied = False
            except pymysql.MySQLError as error: denied = error.args[0] in {1044, 1142}
            check(f"P2-db-cross-{index}-{other_index}-denied", denied, "Tenant principal cannot read another tenant database", {"denied": denied})
    connection.close()
check("P2-distinct-native-db-principals", len(set(identities)) == len(configs), "Every provisioned tenant has a distinct DB/principal", {"count": len(identities)})

report = {"run_id": args.evidence.name, "task_ids": ["P2"], "layer": "os/native-permissions",
    "environment": {"control_site": marker["control_site"]},
    "commands": [{"command": "platform_privileges.py", "exit_code": int(any(x["status"] == "FAIL" for x in results))}],
    "results": results, "limitations": ["Local POSIX UID boundary; production container/network hardening remains P7."],
    "overall_status": "FAIL" if any(x["status"] == "FAIL" for x in results) else "PASS"}
(args.evidence / "result.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps({"status": report["overall_status"], "tests": len(results)}))
raise SystemExit(report["commands"][0]["exit_code"])
