"""Owned P6 fixtures; new sites via P5, named actors, reviewed real HTTP-stub RAG.

Stable IDs are fixture controls only, never a client option or provider mock.
Credentials and provider payload logs stay in the private owned runtime.
"""
import argparse
import grp
import json
import os
import pwd
import secrets
import subprocess
import sys
import time
import uuid
from contextlib import contextmanager
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "infra/provisioning-executor"))
from localio import atomic_json, owned
from permissions import site_permissions, tree
from platform_client import PlatformClient
from workspace_common import Evidence

OWNER = "P6-ai-governance"


def load(runtime):
    root, marker = owned(runtime)
    if os.geteuid() != 0 or not marker.get("synthetic"):
        raise RuntimeError("Owned synthetic root required")
    path = root / "operator/p6-fixtures.json"
    state = json.loads(path.read_text()) if path.exists() else {"owner": OWNER, "tenants": []}
    if state.get("owner") != OWNER:
        raise RuntimeError("P6 ownership mismatch")
    return root, marker, path, state


@contextmanager
def site(root, marker, tenant):
    import frappe
    config = json.loads((root / "data/sites" / tenant["site_key"] / "site_config.json").read_text())
    if config.get("shd_platform_tenant") != tenant["tenant_id"]:
        raise RuntimeError("P6 binding mismatch")
    os.environ["FRAPPE_BENCH_ROOT"] = str(root / "data")
    previous = Path.cwd()
    os.chdir(root / "data/sites")
    frappe.cache = frappe.client_cache = None
    frappe.init(tenant["site_key"], sites_path=".")
    frappe.connect()
    frappe.set_user("Administrator")
    try:
        yield frappe
    finally:
        frappe.destroy()
        os.chdir(previous)
        site_permissions(root, tenant["site_key"])
        tree(root / "data/logs", pwd.getpwnam(marker["identities"]["data"]).pw_uid,
            grp.getgrnam(marker["groups"]["data"]).gr_gid, 0o2770, 0o660)


def configure(root, tenant, values):
    path = root / "data/sites" / tenant["site_key"] / "site_config.json"
    conf = json.loads(path.read_text())
    if conf.get("shd_platform_tenant") != tenant["tenant_id"]:
        raise RuntimeError("P6 binding mismatch")
    atomic_json(path, {**conf, **values})
    site_permissions(root, tenant["site_key"])


def provision(runtime, evidence):
    root, marker, path, state = load(runtime)
    c = PlatformClient(root)
    e = Evidence(evidence, ["P6-prerequisites", "P6-provision"], "http/native", {"runtime": str(root)})
    error = None
    try:
        old = json.loads((root / "operator/p5-fixtures.json").read_text())
        account = old["accounts"]["outsider"]
        owner, admin = c.session(account["email"], password=account["password"]), c.session("admin")
        for key in ("alpha", "beta"):
            tenant = next((t for t in state["tenants"] if t["key"] == key), None)
            if tenant is None:
                slug = "p6-" + key + "-" + secrets.token_hex(3)
                payload = {"slug": slug, "display_name": "P6 " + key.title() + " Synthetic",
                    "region": "local", "profile": "vn-vnd-1", "activation_policy": "Approval",
                    "admin_email": account["email"], "contact_name": "P6 Synthetic Applicant"}
                code, result, _ = c.rpc(owner, "request_tenant", {"payload": payload, "idempotency_key": str(uuid.uuid4())}, True)
                e.check(key + "-registration", code == 201, "P5 real authenticated application", {"http": code})
                dto = result["tenant"]
                tenant = {"key": key, "tenant_id": dto["tenant_id"], "company": dto["display_name"],
                    "site_key": slug + "." + marker["domain_suffix"],
                    "url": "https://" + slug + "." + marker["domain_suffix"] + ":" + str(marker["data_port"])}
                state["tenants"].append(tenant)
                atomic_json(path, state)
            dto = c.tenant(admin, tenant["tenant_id"])
            if dto["onboarding"]["status"] == "Requested":
                code, result, _ = c.action(admin, tenant["tenant_id"], "confirm")
                e.check(key + "-approval", code == 202, "Admin approval, no payment/manual activate", {"http": code})
            deadline = time.monotonic() + 1200
            while time.monotonic() < deadline:
                dto = c.tenant(admin, tenant["tenant_id"])
                if dto["lifecycle"] == "Active":
                    break
                if dto["lifecycle"] == "Failed":
                    raise RuntimeError("P6_PROVISION_FAILED")
                time.sleep(2)
            e.check(key + "-active", dto["lifecycle"] == "Active" and dto["valid_until"] is None,
                "New real site/database, open-ended activation", {"tenant_id": tenant["tenant_id"], "lifecycle": dto["lifecycle"]})
    except Exception as ex:
        error = ex
        (root / "operator/p6-provision-failure-private.txt").write_text(__import__("traceback").format_exc())
    finally:
        e.finish("ai_fixtures.py provision", error, ["P6-only new sites. Existing P1-P5 sites/records were not reset."])
        c.close()
    if error:
        raise RuntimeError("P6 provision failed; private diagnostic retained")


def seed(runtime, evidence, port):
    root, marker, path, state = load(runtime)
    provider = root / "operator/p6-provider.json"
    if not provider.exists():
        atomic_json(provider, {"owner": OWNER, "tokens": {}, "faults": {},
            "events_path": str(root / "operator/p6-provider-events.jsonl")})
    pidfile = root / "operator/p6-provider.pid"
    if pidfile.exists() and (Path("/proc") / pidfile.read_text().strip() / "cwd").exists():
        raise RuntimeError("Existing provider process: inspect before restarting")
    with (root / "operator/p6-provider-private.log").open("a") as log:
        proc = subprocess.Popen([sys.executable, str(ROOT / "scripts/tests/saas/ai_provider_stub.py"),
            "--state", str(provider), "--port", str(port)], stdout=log, stderr=log, start_new_session=True)
    pidfile.write_text(str(proc.pid))
    e = Evidence(evidence, ["P6-fixtures", "P6-namespaces"], "native/http-stub", {"runtime": str(root)})
    error = None
    try:
        from smart_helpdesk import ai_governance, rag
        from smart_helpdesk.agent_storage import insert
        from smart_helpdesk.core import command_context
        from smart_helpdesk.api import execute
        from frappe.utils import now_datetime
        from frappe.utils.password import update_password
        for tenant in state["tenants"]:
            if tenant.get("scopes"):
                raise RuntimeError("P6 seed exists; preserve and inspect instead of replay")
            with site(root, marker, tenant) as frappe:
                e.check(tenant["key"] + "-clean", not frappe.db.count("SHD Equipment") and frappe.db.table_exists("SHD AI Usage"),
                    "Fresh schema includes usage journal, no demo equipment", {"usage_table": frappe.db.table_exists("SHD AI Usage")})
                ns = ai_governance.namespace()
                provider_state = json.loads(provider.read_text())
                secret = secrets.token_urlsafe(32)
                provider_state["tokens"][ns] = secret
                atomic_json(provider, provider_state)
                configure(root, tenant, {"shd_disable_ai": 0, "shd_ai_provider": "local_stub", "shd_ai_stub_enabled": 1,
                    "shd_ai_stub_url": "http://127.0.0.1:" + str(port), "shd_ai_stub_secret": secret,
                    "shd_ai_model": "shd-local-fixture-v1", "shd_embedding_model": "shd-local-embed-v1",
                    "shd_ai_limits": {"requests_per_minute": 600, "requests_per_day": 5000, "tokens_per_day": 5000000}})
                frappe.conf.update(json.loads((root / "data/sites" / tenant["site_key"] / "site_config.json").read_text()))
                accounts = {}
                for who, role in (("manager", "AIS Service Manager"), ("dispatcher", "AIS Dispatcher"),
                        ("technician", "AIS Field Technician"), ("other", "AIS Field Technician"), ("customer", "AIS Customer Portal")):
                    email, password = who + "@p6.example.invalid", secrets.token_urlsafe(30)
                    frappe.get_doc({"doctype": "User", "email": email, "first_name": "P6 " + who,
                        "user_type": "Website User" if who == "customer" else "System User",
                        "send_welcome_email": 0, "roles": [{"role": role}]}).insert(ignore_permissions=True)
                    update_password(email, password)
                    accounts[who] = {"email": email, "password": password}
                def master(dt, **values):
                    return execute("register", {"record_type": dt, "values": values}, "p6-fixture-" + secrets.token_hex(12))["name"]
                master("SHD Access Grant", company=tenant["company"], user=accounts["manager"]["email"], resource_type="All", actions="read,operate")
                scopes = []
                for label in ("A", "B"):
                    customer = frappe.get_doc({"doctype": "Customer", "customer_name": "P6 Customer " + label,
                        "customer_type": "Company", "customer_group": "Commercial", "territory": "All Territories"}).insert().name
                    values = {"company": tenant["company"], "customer": customer}
                    values["site"] = master("SHD Site", **values, title="P6 Plant " + label, address="Synthetic scope " + label)
                    equipment = master("SHD Equipment", **values, equipment_code="P6-COMP-" + label,
                        model="P6-COMPRESSOR", serial_number="P6-" + label)
                    for who in (("technician", "dispatcher", "customer") if label == "A" else ("other",)):
                        master("SHD Access Grant", **values, user=accounts[who]["email"], resource_type="All", actions="read,operate")
                    canary = "CANARY_P6_" + tenant["key"].upper() + "_" + label
                    content = canary + "\nSynthetic pressure reference: 8 bar. Verify the live gauge before proposing maintenance."
                    now = now_datetime()
                    with command_context("p6-source-fixture"):
                        doc = frappe.get_doc({"doctype": "SHD Knowledge", **values, "title": "P6 Manual " + label,
                            "model": "P6-COMPRESSOR", "document_version": "1", "content": content, "status": "Draft", "revision": 1,
                            "effective_from": now - timedelta(days=1), "effective_until": now + timedelta(days=30),
                            "source_reference": "Synthetic controlled P6 source", "facts": []}).insert(ignore_permissions=True, set_name="P6-SOP-" + label)
                    file = frappe.get_doc({"doctype": "File", "file_name": "p6-manual-" + label.lower() + ".txt",
                        "is_private": 1, "attached_to_doctype": "SHD Knowledge", "attached_to_name": doc.name,
                        "content": content.encode()}).insert(ignore_permissions=True)
                    scopes.append({**values, "equipment": equipment, "equipment_code": "P6-COMP-" + label,
                        "knowledge": doc.name, "generation": "P6-GEN-" + label, "file": file.name, "file_url": file.file_url, "canary": canary})
                tenant.update(accounts=accounts, scopes=scopes, namespace=ns)
                frappe.db.commit()
                atomic_json(path, state)
                def stable_ids(dt, scope_values, values):
                    if dt == "SHD Knowledge Generation":
                        with command_context("p6-generation-identity"):
                            return frappe.get_doc({"doctype": dt, **scope_values, "revision": 1, **values}).insert(ignore_permissions=True,
                                set_name="P6-GEN-" + values["knowledge"].rsplit("-", 1)[-1])
                    return insert(dt, scope_values, values)
                frappe.set_user(accounts["manager"]["email"])
                for scoped in scopes:
                    with patch.object(rag, "insert", side_effect=stable_ids):
                        result = rag.ingest(scoped["knowledge"], scoped["file"])
                    e.check(tenant["key"] + "-ingest-" + scoped["knowledge"], result["generation"] == scoped["generation"],
                        "Native ingestion and native RQ enqueue, controlled duplicate generation IDs across databases", result)
    except Exception as ex:
        error = ex
        (root / "operator/p6-seed-failure-private.txt").write_text(__import__("traceback").format_exc())
    finally:
        e.finish("ai_fixtures.py seed", error, ["Initial records use native fixture insertion for identical document IDs; provider and indexing are not mocked. Raw payloads are synthetic and private."])
    if error:
        raise RuntimeError("P6 seed failed; private diagnostic retained")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("provision", "seed"))
    parser.add_argument("--runtime", required=True)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--port", type=int, default=18772)
    args = parser.parse_args()
    if args.action == "provision":
        provision(args.runtime, args.evidence)
    else:
        seed(args.runtime, args.evidence, args.port)
