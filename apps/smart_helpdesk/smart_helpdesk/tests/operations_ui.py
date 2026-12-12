"""UI label security, fresh synthetic browser fixtures and read-only preservation evidence."""
import json
from pathlib import Path
from datetime import timedelta

import frappe
from frappe.utils import now_datetime, getdate
from smart_helpdesk.core import digest
from smart_helpdesk.presentation import labels, search, record_query

SITE = "shd-test.operations-ui-1211.localhost"


def preservation_diagnostics():
    if frappe.local.site != "shd.localhost":
        raise RuntimeError("Read-only main-site diagnostic only")
    before = json.loads(Path(frappe.get_site_path("private", "files", "ui_preservation_1211.json")).read_text())
    commands = frappe.get_all("SHD Command", fields=["name", "command_type", "actor", "creation"], order_by="creation desc", limit_page_length=20)
    events = frappe.get_all("SHD Event", fields=["name", "event_type", "aggregate_type", "aggregate_id", "recorded_at", "command_id"], order_by="creation desc", limit_page_length=20)
    return {"new_commands": [row for row in commands if row.name not in before["SHD Command"]],
            "new_events": [row for row in events if row.name not in before["SHD Event"]]}


def snapshot(stage="before"):
    if frappe.local.site != "shd.localhost" or stage not in ("before", "after"):
        raise RuntimeError("Preservation is read-only on the named main site")
    from smart_helpdesk.schema import SCHEMAS
    tables = sorted(set(SCHEMAS) | {"Bin", "Stock Ledger Entry", "GL Entry", "Stock Entry",
        "Stock Entry Detail", "Sales Invoice", "Sales Invoice Item", "Payment Entry", "Payment Entry Reference",
        "Purchase Order", "Purchase Order Item", "Purchase Receipt", "Purchase Receipt Item", "File"})
    ignored = {"idx", "_seen", "_liked_by", "_user_tags", "_comments", "_assign"}
    frappe.db.rollback()
    frappe.db.sql("START TRANSACTION READ ONLY")
    try:
        rows = {dt: {r.name: digest({k: v for k, v in r.items() if k not in ignored})
                     for r in frappe.get_all(dt, fields=["*"], limit_page_length=0)} for dt in tables}
    finally:
        frappe.db.rollback()
    path = Path(frappe.get_site_path("private", "files", "ui_preservation_1211.json"))
    if stage == "before":
        if path.exists():
            raise RuntimeError("Preservation baseline already exists")
        path.write_text(json.dumps(rows)); path.chmod(0o600)
        return {"stage": stage, "tables": {dt: {"count": len(value), "sha256": digest(value)} for dt, value in rows.items()}}
    before = json.loads(path.read_text())
    return {"stage": stage,
        "all_original_records_retained": all(set(old) <= set(rows[dt]) for dt, old in before.items()),
        "changed_original_counts": {dt: sum(rows[dt].get(name) != value for name, value in old.items()) for dt, old in before.items()},
        "added_counts": {dt: len(set(value)-set(before[dt])) for dt, value in rows.items()},
        "ignored_read_metadata": sorted(ignored)}


def prepare():
    if frappe.local.site != SITE:
        raise RuntimeError("New UI fixtures require their dedicated site")
    marker = Path(frappe.get_site_path("private", "files", "ui_browser.json"))
    if marker.exists():
        raise RuntimeError("Fixture exists; do not replay completed browser cases")
    from smart_helpdesk.tests.test_b03_dispatch_schedule import _setup_b03_fixtures, _call, _make_wo
    from smart_helpdesk.tests.operations_input_assist import _plan, _received
    ctx = _setup_b03_fixtures()
    plan = _plan(ctx, "ui", getdate()+timedelta(days=1))
    occurrence = _call(ctx["dispatch"], "generate_pm", plan=plan, period_key="0")["name"]
    source = frappe.db.get_value("SHD Work Source", {"pm_occurrence": occurrence})
    pm_wo = frappe.db.get_value("SHD Work Order", {"source": source})
    _call(ctx["dispatch"], "assign", work_order_id=pm_wo, technician=ctx["tech1"],
          starts_at=str(now_datetime()-timedelta(hours=3)), ends_at=str(now_datetime()-timedelta(hours=2)), required_skill="compressor")
    _call(ctx["tech1"], "start_visit", work_order_id=pm_wo, occurred_at=str(now_datetime()-timedelta(minutes=20)))
    wo, request, _ = _make_wo(ctx, ctx["customer_a"], ctx["site_a"], ctx["eq_a"], ctx["ag_a"], "UI kiểm tra tiếng rung máy nén")
    received = _received(ctx, subject="UI yêu cầu mới chờ phân loại")
    received_b = _received(ctx, ctx["customer_b"], ctx["site_b"], ctx["eq_b"], "UI yêu cầu xưởng B")
    from frappe.utils.password import update_password
    credentials = {}
    for user, full_name in ((ctx["manager"], "Quản lý thử nghiệm"), (ctx["disp_a"], "Điều phối xưởng A"), (ctx["tech1"], "Kỹ thuật viên An")):
        frappe.set_user("Administrator")
        userdoc=frappe.get_doc("User",user); userdoc.first_name=full_name; userdoc.save(ignore_permissions=True)
        password=frappe.generate_hash(length=28); update_password(user,password,logout_all_sessions=True)
        credentials[user]={"password":password}
    access=Path(frappe.get_site_path("private","files","ui_access.json"));access.write_text(json.dumps(credentials));access.chmod(0o600)
    fixture={**ctx,"plan":plan,"occurrence":occurrence,"pm_work_order":pm_wo,"work_order":wo,"request":request,
             "received":received,"received_b":received_b}
    marker.write_text(json.dumps(fixture,default=str));marker.chmod(0o600)
    frappe.db.commit()
    return {k:v for k,v in fixture.items() if isinstance(v,(str,int))}


def run():
    if frappe.local.site != SITE:
        raise RuntimeError("UI security checks require dedicated test site")
    fixture=json.loads(Path(frappe.get_site_path("private","files","ui_browser.json")).read_text())
    checks={}
    frappe.set_user(fixture["disp_a"])
    own={"doctype":"SHD Request","name":fixture["received"]}
    other={"doctype":"SHD Request","name":fixture["received_b"]}
    result=labels([own,other])
    checks["own_request_title"]=result["records"][f"SHD Request:{own['name']}"]["title"]=="UI yêu cầu mới chờ phân loại"
    checks["outside_scope_has_no_label"]=result["records"][f"SHD Request:{other['name']}"] is None
    checks["unknown_type_does_not_expose_user"]=labels([{"doctype":"User","name":fixture["manager"]}])["records"][f"User:{fixture['manager']}"] is None
    rows=search("SHD Request","UI yêu cầu mới")
    checks["search_returns_title_and_original_id"]=any(row["value"]==own["name"] and row["label"]=="UI yêu cầu mới chờ phân loại" for row in rows)
    checks["search_never_returns_outside_scope"]=not search("SHD Request",other["name"])
    checks["link_validation_keeps_original_id"]=any(row[0]==own["name"] for row in record_query("SHD Request",own["name"],"name",0,10,{}))
    pm=labels([{"doctype":"SHD PM Occurrence","name":fixture["occurrence"]}])["records"]
    title=pm[f"SHD PM Occurrence:{fixture['occurrence']}"]["title"]
    checks["pm_title_uses_machine_due_date"]=fixture["occurrence"] not in title and "hạn gốc" in title
    frappe.set_user(fixture["tech1"])
    checks["technician_sees_assigned_pm"]=labels([{"doctype":"SHD Work Order","name":fixture["pm_work_order"]}])["records"][f"SHD Work Order:{fixture['pm_work_order']}"] is not None
    # The browser intentionally assigned fixture.work_order. Pick an unchanged,
    # still-unassigned same-site record for this read-only authorization probe.
    frappe.set_user("Administrator")
    unassigned=frappe.get_all("SHD Work Order",filters={"site":fixture["site_a"],"status":"Planned",
        "technician":["is","not set"]},pluck="name",limit_page_length=1)
    frappe.set_user(fixture["tech1"])
    checks["technician_cannot_name_unassigned_work"]=bool(unassigned) and labels([
        {"doctype":"SHD Work Order","name":unassigned[0]}])["records"][f"SHD Work Order:{unassigned[0]}"] is None
    frappe.set_user("Administrator")
    return {"success":all(checks.values()),"checks":checks}


def desk():
    if frappe.local.site != SITE:
        raise RuntimeError("Desk setup only on the dedicated UI site")
    frappe.set_user("Administrator")
    frappe.db.set_single_value("System Settings", "setup_complete", 1)
    for app in ("frappe", "erpnext"):
        frappe.db.set_value("Installed Application", {"app_name":app}, "is_setup_complete", 1)
    frappe.db.commit()
    frappe.clear_cache()
    return {"desk_setup_complete":True}


def inspect():
    if frappe.local.site != SITE:
        raise RuntimeError("Only inspect the dedicated synthetic UI dataset")
    fixture=json.loads(Path(frappe.get_site_path("private","files","ui_browser.json")).read_text())
    frappe.set_user("Administrator")
    return {"work_order":frappe.db.get_value("SHD Work Order",fixture["work_order"],
                ["name","status","technician","revision","scheduled_start","scheduled_end"],as_dict=True),
            "pm_work_order":frappe.db.get_value("SHD Work Order",fixture["pm_work_order"],
                ["name","status","technician","revision","restored_at","accepted_at"],as_dict=True),
            "occurrence":frappe.db.get_value("SHD PM Occurrence",fixture["occurrence"],
                ["name","status","due_original","due_adjusted","observations"],as_dict=True),
            "findings":frappe.get_all("SHD Finding",filters={"pm_occurrence":fixture["occurrence"]},
                fields=["name","description","status","service_owner","due_at"])}
