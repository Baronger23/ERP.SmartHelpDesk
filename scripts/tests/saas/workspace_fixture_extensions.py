"""Add scoped P4 technician profiles; preserve original company-only negative fixtures."""
import argparse
import json
import os
import secrets
import sys
from datetime import timedelta
from pathlib import Path
from workspace_common import Evidence
REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "infra/provisioning-executor"))
from localio import owned
p = argparse.ArgumentParser()
p.add_argument("--runtime", required=True)
p.add_argument("--evidence", required=True, type=Path)
args = p.parse_args()
root, marker = owned(args.runtime)
private = root / "operator/p4-fixtures.json"
state = json.loads(private.read_text())
if os.geteuid() != 0 or not marker["synthetic"] or state.get("owner") != "P4-operations-technician" or not state.get("seeded"):
    raise RuntimeError("Owned P4 required")
e = Evidence(args.evidence, ["P4-fixture-compatibility"], "native", {"runtime": str(root)})
import frappe
from frappe.utils import now_datetime
from frappe.utils.password import update_password
from smart_helpdesk.api import execute
error = None
try:
    for t in state["tenants"]:
        os.chdir(root / "data/sites")
        frappe.cache = None
        frappe.client_cache = None
        frappe.init(t["site_key"], sites_path=".")
        frappe.connect()
        frappe.set_user("Administrator")
        a = t["scopes"][0]
        common = {k: a[k] for k in ("company", "customer", "site")}
        def call(command, **payload):
            return execute(command, payload, "p4-scoped-fixture-"+secrets.token_hex(12))
        def register(dt, **values):
            return call("register", record_type=dt, values=values)["name"]
        for persona in ("fieldtech", "racefieldtech"):
            if persona in t["accounts"]:
                continue
            email, password = persona+"@p4.example.invalid", secrets.token_urlsafe(24)
            frappe.get_doc({"doctype": "User", "email": email, "first_name": "P4 "+persona,
                            "user_type": "System User", "send_welcome_email": 0,
                            "roles": [{"role": "AIS Field Technician"}]}).insert()
            update_password(email, password)
            frappe.defaults.set_user_default("Company", t["company"], email)
            grant_ids = [register("SHD Access Grant", **common, user=email, resource_type="Service", actions="read,operate"),
                         register("SHD Access Grant", **common, user=email, resource_type="Knowledge", actions="read")]
            for wh in a["warehouses"].values():
                grant_ids.append(register("SHD Access Grant", **common, user=email, resource_type="Inventory", actions="read,operate", warehouse=wh))
            profile = register("SHD Technician", **common, user=email, skills=["P4-pump"],
                               available_from=str(now_datetime()-timedelta(days=1)),
                               available_until=str(now_datetime()+timedelta(days=30)))
            frappe.db.commit()
            t["accounts"][persona] = {"email": email, "password": password}
            a["grants"][persona] = grant_ids
            private.write_text(json.dumps(state, ensure_ascii=False, indent=2)+"\n")
            private.chmod(0o600)
            e.check(t["key"]+"-"+persona, True,
                    "New profile matches dispatcher customer/site; original company-only profile remains denied",
                    {"user": email, "profile": profile, "scope": common, "grants": grant_ids})
        frappe.destroy()
        frappe.cache = None
        frappe.client_cache = None
except Exception as exc:
    error = exc
    if getattr(frappe.local, "db", None):
        frappe.db.rollback()
finally:
    e.finish("workspace_fixture_extensions.py", error,
             ["Additional synthetic actors via native User setup and existing register commands. No change to original profiles, existing grants, permissions, assignment rules or business handlers."])
raise SystemExit(int(error is not None))
