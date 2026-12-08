"""Validate a prepared Muse dataset before browser execution; no UI PASS claims."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

import frappe
from frappe.utils import get_datetime, now_datetime, get_system_timezone
from zoneinfo import ZoneInfo

from evidence import code_reference


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    args = parser.parse_args()
    data = json.loads(args.inputs.read_text(encoding="utf-8"))
    if not data["site"].startswith("shd-test."):
        parser.error("Dedicated test site required")
    started = datetime.now(timezone.utc).isoformat()
    frappe.init(site=data["site"], sites_path=".")
    frappe.connect()
    checks = []
    try:
        from smart_helpdesk.supply_queries import get_material_readiness_v2, get_supply_status
        from smart_helpdesk.finance_queries import get_work_order_finance
        from smart_helpdesk.knowledge_queries import get_catalog
        frappe.set_user(data["users"]["tech_a"])
        needed = now_datetime().replace(tzinfo=ZoneInfo(get_system_timezone())).isoformat()
        material = get_material_readiness_v2(data["materials"]["work_order"], needed)
        checks.append({"id": "materials_initial", "success": material["data"]["ready"] and
            material["data"]["items"][0]["planned_qty"] == "2.0"})
        for actor, label in (("tech_a", "published_a"), ("tech_b", "published_b")):
            frappe.set_user(data["users"][actor])
            catalog = get_catalog(model=data["model"], query=data["catalog_title_filter"])
            ids = [r["source"]["name"] for r in catalog["data"]["items"]]
            checks.append({"id": "catalog_" + actor, "success": ids == [data["knowledge"][label]], "visible_ids": ids})
            file = frappe.get_doc("File", data["private_file"]["name"])
            checks.append({"id": "private_file_" + actor, "success": bool(file.has_permission("read")) == (actor == "tech_a")})
        frappe.set_user(data["users"]["purchasing"])
        demand = get_supply_status(data["purchasing"]["work_order"])["data"]["demands"][0]
        checks.append({"id": "purchase_initial", "success": float(demand["usable_allocated_qty"]) == 4 and float(demand["remaining_to_fulfil_qty"]) == 1})
        frappe.set_user(data["users"]["accounting"])
        finance = get_work_order_finance(data["finance"]["work_order"])["data"]["invoices"]
        checks.append({"id": "finance_draft", "success": len(finance) == 1 and finance[0]["docstatus"] == 0 and float(finance[0]["grand_total"]) == 120})
        checks.append({"id": "not_expired", "success": now_datetime() < get_datetime(data["valid_until"])})
    finally:
        frappe.destroy()
    success = all(c["success"] for c in checks)
    report = {"run_id": args.inputs.parent.name, "started_at": started, "finished_at": datetime.now(timezone.utc).isoformat(),
        "task_ids": ["C01", "C02", "C03", "C04", "C05", "C06"], "code_ref": code_reference(Path(__file__).resolve().parents[2] / "apps/smart_helpdesk"),
        "layer": "native", "environment": {"site": data["site"], "fixture_key": data["fixture_key"]},
        "commands": [{"command": "check_muse_qa.py scenario-inputs.json", "exit_code": 0 if success else 1}],
        "results": checks, "limitations": ["Dataset preconditions only; Muse has not been dispatched and no browser acceptance is claimed."],
        "overall_status": "PASS" if success else "FAIL"}
    (args.inputs.parent / "result.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"scope": "muse_qa_preconditions", "success": success, "checks": checks}))
    if not success:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
