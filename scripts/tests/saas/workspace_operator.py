"""Allowlisted local synthetic P4 operator; never a product endpoint."""
import argparse
import json
import os
import signal
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "infra/provisioning-executor"))
from localio import owned

p = argparse.ArgumentParser()
p.add_argument("action", choices=("reload", "inspect", "session", "role", "flag", "brand", "ledgers"))
p.add_argument("--runtime", required=True)
args = p.parse_args()
root, marker = owned(args.runtime)
state = json.loads((root / "operator/p4-fixtures.json").read_text())
value = json.loads(sys.stdin.read() or "{}")
if os.geteuid() != 0 or not marker.get("synthetic") or state.get("owner") != "P4-operations-technician" or not state.get("seeded"):
    raise RuntimeError("Owned seeded P4 required")


def reload():
    import frappe
    for t in state["tenants"]:
        os.chdir(root / "data/sites")
        frappe.cache = None
        frappe.client_cache = None
        frappe.init(t["site_key"], sites_path=".")
        frappe.connect()
        frappe.client_cache.delete_value("app_hooks")
        frappe.clear_cache()
        # Frappe client-cache fallback can rehydrate the old request-local
        # hook value while clearing. Publish only the current compiled hooks
        # for these owned sites, then clear native website routing caches.
        frappe.local.cache = {}
        frappe.client_cache.set_value("app_hooks", frappe._load_app_hooks())
        from frappe.website.utils import clear_cache as clear_website_cache
        clear_website_cache()
        frappe.destroy()
        frappe.cache = None
        frappe.client_cache = None
    pid = int((root / "data-web.pid").read_text())
    if Path(f"/proc/{pid}/cwd").resolve() != root / "data/sites":
        raise RuntimeError("Owned PID mismatch")
    os.kill(pid, signal.SIGHUP)


if args.action == "reload":
    reload()
    print(json.dumps({"owned_graceful_reload": True}))
    raise SystemExit()

t = next(t for t in state["tenants"] if t["key"] == value["tenant"])
cfgpath = root / "data/sites" / t["site_key"] / "site_config.json"
cfg = json.loads(cfgpath.read_text())
if cfg.get("shd_platform_tenant") != t["tenant_id"]:
    raise RuntimeError("Tenant binding mismatch")
if args.action in ("flag", "brand"):
    if args.action == "brand":
        label = value.get("display_name")
        if not isinstance(label, str) or not 1 <= len(label.strip()) <= 140:
            raise RuntimeError("Public display name required")
        cfg["shd_tenant_display_name"] = label.strip()
        out = {"public_display_name": label.strip()}
    else:
        if value.get("surface") not in ("operations", "technician", "portal") or not isinstance(value.get("enabled"), bool):
            raise RuntimeError("Invalid rollout flag")
        cfg["shd_react_" + value["surface"]] = int(value["enabled"])
        out = {"surface": value["surface"], "enabled": value["enabled"]}
    cfgpath.write_text(json.dumps(cfg, indent=2)+"\n")
    reload()
    print(json.dumps(out))
    raise SystemExit()

import frappe
from smart_helpdesk.schema import SCHEMAS
os.chdir(root / "data/sites")
frappe.init(t["site_key"], sites_path=".")
frappe.connect()
frappe.set_user("Administrator")
try:
    if args.action == "inspect":
        allowed = set(SCHEMAS) - {"SHD AI Run"} | {
            "Stock Entry", "Stock Entry Detail", "Purchase Order", "Purchase Order Item",
            "Purchase Receipt", "Purchase Receipt Item", "Material Request", "Sales Invoice",
            "Sales Invoice Item", "Payment Entry", "Bin", "GL Entry", "Stock Ledger Entry",
            "Customer", "Item", "Warehouse", "Company", "Account", "File",
        }
        dt, fields = value["doctype"], value["fields"]
        if dt not in allowed or not isinstance(fields, list) or not fields or len(fields) > 30:
            raise RuntimeError("Unsupported inspection")
        protected = {"password", "token", "api_key", "api_secret", "content", "details", "error", "traceback", "result", "payload"}
        if any(not isinstance(f, str) or not f.replace("_", "").isalnum() or f in protected for f in fields):
            raise RuntimeError("Protected inspection field")
        rows = frappe.get_all(dt, fields=fields, filters=value.get("filters", {}), limit_page_length=500, order_by="creation asc")
        print(json.dumps(rows, default=str, ensure_ascii=False))
    elif args.action in ("session", "role"):
        persona = value.get("persona")
        if persona != "revokable" and not (isinstance(persona, str) and persona.startswith("security-") and persona in t["accounts"]):
            raise RuntimeError("Dedicated revokable account only")
        user = t["accounts"][persona]["email"]
        if args.action == "session":
            from frappe.sessions import clear_sessions
            clear_sessions(user=user)
            print(json.dumps({"session_revoked": True}))
        else:
            if not isinstance(value.get("enabled"), bool):
                raise RuntimeError("Boolean required")
            doc = frappe.get_doc("User", user)
            (doc.add_roles if value["enabled"] else doc.remove_roles)("AIS Dispatcher")
            print(json.dumps({"dispatcher_role": value["enabled"]}))
    elif args.action == "ledgers":
        wo = frappe.get_doc("SHD Work Order", value["work_order"])
        if wo.company != t["company"]:
            raise RuntimeError("Owned work order required")
        entries = frappe.get_all("Stock Entry", filters={"custom_shd_work_order": wo.name}, pluck="name")
        invoices = frappe.get_all("Sales Invoice", filters={"custom_shd_work_order": wo.name}, pluck="name")
        payments = frappe.get_all("Payment Entry Reference", filters={"reference_doctype": "Sales Invoice", "reference_name": ["in", invoices]}, pluck="parent") if invoices else []
        vouchers = entries + invoices + payments
        out = {"work_order": wo.name, "stock_entries": entries, "invoices": invoices, "payments": payments,
               "stock_ledger": [], "general_ledger": []}
        if entries:
            out["stock_ledger"] = frappe.get_all("Stock Ledger Entry", filters={"voucher_no": ["in", entries]},
                fields=["name", "voucher_no", "item_code", "warehouse", "actual_qty", "qty_after_transaction", "stock_value_difference"], limit_page_length=500)
        if vouchers:
            out["general_ledger"] = frappe.get_all("GL Entry", filters={"voucher_no": ["in", vouchers]},
                fields=["name", "voucher_type", "voucher_no", "account", "debit", "credit", "is_cancelled"], limit_page_length=500)
        print(json.dumps(out, default=str, ensure_ascii=False))
    frappe.db.commit()
except Exception:
    frappe.db.rollback()
    raise
finally:
    frappe.destroy()
