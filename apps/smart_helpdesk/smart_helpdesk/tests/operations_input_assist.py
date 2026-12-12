"""Focused native checks and separate browser fixtures; never run on an existing dev site."""
import json
from datetime import timedelta
from pathlib import Path

import frappe
from frappe.utils import getdate, now_datetime

from smart_helpdesk.api import execute
from smart_helpdesk.core import digest
from smart_helpdesk.service_queries import get_kpi_dashboard, get_pm_workspace
from smart_helpdesk.tasks import build_daily_reports, generate_due_pm, pm_periods
from smart_helpdesk.tests.test_b03_dispatch_schedule import _call, _make_wo, _setup_b03_fixtures
from smart_helpdesk.workflow_assist import dispatch_suggestions, equipment_query, triage_suggestions


def _guard():
    if frappe.local.site != "shd-test.operations-1211.localhost":
        raise RuntimeError("Input-assist checks require their dedicated new site")


def _deny(fn):
    try:
        fn()
    except (frappe.PermissionError, frappe.ValidationError):
        return True
    return False


def _plan(ctx, suffix, first_due):
    plan = _call(ctx["dispatch"], "register", record_type="SHD PM Plan", values={
        "company": ctx["company"], "customer": ctx["customer_a"], "site": ctx["site_a"],
        "equipment": ctx["eq_a"], "first_due": str(first_due), "interval_days": 7,
        "service_owner": ctx["dispatch"], "checklist": [
            {"key": "pressure-" + suffix, "label": "Áp suất đầu nén", "unit": "bar", "min": 0, "max": 0.2},
            {"key": "vibration-" + suffix, "label": "Độ rung vòng bi", "unit": "mm/s", "min": 0, "max": 1.5},
        ]})["name"]
    _call(ctx["manager"], "activate", record_type="SHD PM Plan", name=plan)
    return plan


def _received(ctx, customer=None, site=None, equipment=None, subject="OI yêu cầu chờ phân loại"):
    at = now_datetime() - timedelta(minutes=30)
    return _call(ctx["dispatch"], "receive_request", company=ctx["company"],
        customer=customer or ctx["customer_a"], site=site or ctx["site_a"], equipment=equipment or ctx["eq_a"],
        subject=subject, reported_at=str(at), received_at=str(at + timedelta(minutes=1)))["name"]


def run():
    _guard()
    ctx = _setup_b03_fixtures()
    checks = {}
    today = getdate()
    checks["pm_cutover_skips_history"] = list(pm_periods(today-timedelta(days=30), 7, today, today, 7)) == [5]
    checks["pm_future_activation_has_no_writes"] = not list(pm_periods(today, 7, today, today+timedelta(days=1), 7))
    checks["legacy_pm_catchup_compatible"] = list(pm_periods(today-timedelta(days=14), 7, today)) == [0, 1, 2]
    req = _received(ctx)
    req_b = _received(ctx, ctx["customer_b"], ctx["site_b"], ctx["eq_b"])
    frappe.set_user(ctx["disp_a"])
    hints = triage_suggestions(req)
    checks["unique_eligible_agreement"] = hints["suggested_agreement"] == ctx["ag_a"]
    checks["triage_outside_scope_denied"] = _deny(lambda: triage_suggestions(req_b))
    checks["equipment_search_scoped"] = not equipment_query("SHD Equipment", "ACC-EQ-B01", "name", 0, 20, {})
    checks["equipment_search_readable_labels"] = any(r[0] == ctx["eq_a"] for r in equipment_query("SHD Equipment", "ACC-EQ-001", "name", 0, 20, {}))
    checks["equipment_native_link_validation_by_id"] = any(r[0] == ctx["eq_a"] for r in equipment_query("SHD Equipment", ctx["eq_a"], "name", 0, 20, {}))
    wo, _, _ = _make_wo(ctx, ctx["customer_a"], ctx["site_a"], ctx["eq_a"], ctx["ag_a"], "OI native slot")
    wo2, _, _ = _make_wo(ctx, ctx["customer_a"], ctx["site_a"], ctx["eq_a"], ctx["ag_a"], "OI native conflict")
    frappe.set_user(ctx["dispatch"])
    before = {dt: frappe.db.count(dt) for dt in ("SHD Work Order", "SHD Command", "SHD Event")}
    suggestions = dispatch_suggestions(wo, "compressor")["suggestions"]
    checks["slot_suggestions_read_only"] = before == {dt: frappe.db.count(dt) for dt in before}
    checks["slot_skill_filter"] = bool(suggestions) and all(s["technician"] != ctx["tech_elec"] for s in suggestions)
    chosen = suggestions[0]
    _call(ctx["dispatch"], "assign", work_order_id=wo2, technician=chosen["technician"],
          starts_at=chosen["starts_at"], ends_at=chosen["ends_at"], required_skill="compressor")
    again = dispatch_suggestions(wo, "compressor")["suggestions"]
    checks["slot_conflict_excluded"] = all(s["technician"] != chosen["technician"] or s["starts_at"] >= chosen["ends_at"] for s in again)
    checks["slot_unknown_skill_empty"] = not dispatch_suggestions(wo, "nonexistent-skill")["suggestions"]
    _call(ctx["dispatch"], "declare_materials", work_order_id=wo, requirements=[{
        "item":ctx["part"], "warehouse":ctx["warehouse"], "quantity":1}])
    checks["slot_material_shortage_excluded"] = not dispatch_suggestions(wo, "compressor")["suggestions"]
    frappe.set_user(ctx["tech1"])
    checks["technician_cannot_get_dispatch_suggestions"] = _deny(lambda: dispatch_suggestions(wo, "compressor"))
    plan = _plan(ctx, "native", today-timedelta(days=30))
    occurrence = _call(ctx["dispatch"], "generate_pm", plan=plan, period_key="0")["name"]
    replay = _call(ctx["dispatch"], "generate_pm", plan=plan, period_key="0")["name"]
    source = frappe.db.get_value("SHD Work Source", {"pm_occurrence":occurrence})
    pm_wo = frappe.db.get_value("SHD Work Order", {"source":source})
    checks["manual_pm_generation_idempotent"] = occurrence == replay and frappe.db.count("SHD Work Order", {"source":source}) == 1
    _call(ctx["dispatch"], "assign", work_order_id=pm_wo, technician=ctx["tech1"],
        starts_at=str(now_datetime()-timedelta(hours=5)), ends_at=str(now_datetime()-timedelta(hours=3)), required_skill="compressor")
    _call(ctx["tech1"], "start_visit", work_order_id=pm_wo, occurred_at=str(now_datetime()-timedelta(minutes=20)))
    observations = [{"key":"pressure-native","unit":"bar","value":0,"result":"Passed"},
                    {"key":"vibration-native","unit":"mm/s","value":2,"result":"Abnormal"}]
    payload = {"occurrence":occurrence,"observations":observations,"findings":[],"occurred_at":str(now_datetime()-timedelta(minutes=5))}
    checks["abnormal_requires_finding"] = _deny(lambda: _call(ctx["tech1"], "complete_pm", **payload))
    bad = [dict(o) for o in observations]; bad[0]["result"] = ""
    checks["unassessed_result_rejected"] = _deny(lambda: _call(ctx["tech1"], "complete_pm", **{**payload,"observations":bad}))
    bad = [dict(o) for o in observations]; bad[0]["unit"] = "wrong"
    checks["wrong_template_unit_rejected"] = _deny(lambda: _call(ctx["tech1"], "complete_pm", **{**payload,"observations":bad}))
    payload["findings"] = [{"description":"OI rung cao","severity":"High","service_owner":ctx["dispatch"],"due_at":str(now_datetime()+timedelta(days=1))}]
    _call(ctx["tech1"], "complete_pm", **payload)
    checks["zero_and_abnormal_complete_with_evidence"] = frappe.db.get_value("SHD PM Occurrence", occurrence, "status") == "Completed"
    frappe.set_user("Administrator")
    workspace = get_pm_workspace(occurrence_id=occurrence)["data"]
    checks["next_pm_has_readable_label_and_due"] = all(p.get("equipment_label") and p.get("next_due") for p in workspace["plans"])
    from smart_helpdesk.workflow_automation import configure
    counts = {dt:frappe.db.count(dt) for dt in ("SHD PM Occurrence","SHD KPI Snapshot","User","SHD Access Grant")}
    configure(dry_run=True)
    checks["provision_preview_read_only"] = counts == {dt:frappe.db.count(dt) for dt in counts}
    configure(dry_run=False)
    checks["activation_no_historical_generation"] = generate_due_pm()["created"] == 0 and build_daily_reports()["snapshots"] == 0
    frappe.conf.shd_pm_start_date = str(today)
    before_pm = frappe.db.count("SHD PM Occurrence")
    preview = generate_due_pm(dry_run=True)
    checks["job_preview_read_only"] = preview["created"] == 0 and frappe.db.count("SHD PM Occurrence") == before_pm
    first = generate_due_pm(); second = generate_due_pm()
    checks["forward_job_no_duplicates"] = first["created"] >= 1 and second["created"] == 0
    frappe.conf.shd_report_start_date = str(today-timedelta(days=1))
    reports = build_daily_reports(); report_count = frappe.db.count("SHD KPI Snapshot")
    build_daily_reports()
    checks["daily_report_idempotent"] = reports["snapshots"] >= 1 and frappe.db.count("SHD KPI Snapshot") == report_count
    snapshot = frappe.get_last_doc("SHD KPI Snapshot")
    saved = digest(snapshot.as_dict())
    get_kpi_dashboard(snapshot_id=snapshot.name)
    live = get_kpi_dashboard(live_only=True)["data"]
    checks["live_read_preserves_snapshot"] = live["mode"] == "LIVE_OPERATIONAL" and saved == digest(frappe.get_doc(snapshot.doctype,snapshot.name).as_dict())
    frappe.db.commit()
    result = {"scope":"operations_input_assist","success":all(checks.values()),"checks":checks}
    Path(frappe.get_site_path("private","files","oi_native.json")).write_text(json.dumps(result))
    print(json.dumps(result))
    return result


def prepare_browser():
    _guard()
    ctx = _setup_b03_fixtures()
    plan = _plan(ctx, "browser", getdate()+timedelta(days=1))
    occurrence = _call(ctx["dispatch"], "generate_pm", plan=plan, period_key="0")["name"]
    source = frappe.db.get_value("SHD Work Source", {"pm_occurrence":occurrence})
    pm_wo = frappe.db.get_value("SHD Work Order", {"source":source})
    _call(ctx["dispatch"], "assign", work_order_id=pm_wo, technician=ctx["tech1"],
        starts_at=str(now_datetime()-timedelta(hours=2)), ends_at=str(now_datetime()-timedelta(hours=1)), required_skill="compressor")
    _call(ctx["tech1"], "start_visit", work_order_id=pm_wo, occurred_at=str(now_datetime()-timedelta(minutes=15)))
    wo, request, _ = _make_wo(ctx,ctx["customer_a"],ctx["site_a"],ctx["eq_a"],ctx["ag_a"],"OI browser công việc cần phân công")
    from frappe.utils.password import update_password
    users = {}
    for user in (ctx["manager"], ctx["disp_a"], ctx["tech1"]):
        password = frappe.generate_hash(length=28)
        update_password(user,password,logout_all_sessions=True)
        users[user] = {"password":password}
    access = Path(frappe.get_site_path("private","files","oi_access.json"))
    access.write_text(json.dumps({"users":users})); access.chmod(0o600)
    fixture = {"plan":plan,"occurrence":occurrence,"pm_work_order":pm_wo,"work_order":wo,"request":request,
        "equipment":ctx["eq_a"],"equipment_b":ctx["eq_b"],"site":ctx["site_a"],
        "manager":ctx["manager"],"dispatcher":ctx["disp_a"],"technician":ctx["tech1"]}
    Path(frappe.get_site_path("private","files","oi_browser.json")).write_text(json.dumps(fixture))
    frappe.db.commit()
    print(json.dumps(fixture))
    return fixture


def preservation_snapshot(stage="before"):
    """Hash original rows only; private baseline never stores source values or credentials."""
    if frappe.local.site != "shd.localhost" or stage not in ("before", "after"):
        raise RuntimeError("Read-only preservation audit is scoped to shd.localhost")
    from smart_helpdesk.schema import SCHEMAS
    tables = sorted(set(SCHEMAS) | {"Bin","Stock Ledger Entry","GL Entry","Stock Entry",
        "Stock Entry Detail","Purchase Order","Purchase Order Item","Purchase Receipt",
        "Purchase Receipt Item","Sales Invoice","Sales Invoice Item","Payment Entry",
        "Payment Entry Reference","File"})
    frappe.db.rollback()
    frappe.db.sql("START TRANSACTION READ ONLY")
    try:
        current = {dt:{r.name:digest(r) for r in frappe.get_all(dt,fields=["*"],limit_page_length=0)} for dt in tables}
    finally:
        frappe.db.rollback()
    baseline = Path(frappe.get_site_path("private","files","oi_preservation.json"))
    if stage == "before":
        if baseline.exists():
            raise RuntimeError("Preservation baseline already exists; do not overwrite historical evidence")
        baseline.write_text(json.dumps(current)); baseline.chmod(0o600)
        return {"stage":stage,"tables":{dt:{"count":len(rows),"sha256":digest(rows)} for dt,rows in current.items()}}
    original = json.loads(baseline.read_text())
    changed = {dt:sum(current[dt].get(name) != value for name,value in rows.items()) for dt,rows in original.items()}
    additions = {dt:len(set(rows)-set(original[dt])) for dt,rows in current.items()}
    metadata_changes = []
    for dt, rows in original.items():
        for name, expected in rows.items():
            if current[dt].get(name) == expected:
                continue
            found = frappe.get_all(dt,filters={"name":name},fields=["*"],limit_page_length=1)
            record = found[0] if found else {}
            match = None
            for field in ("_seen","_liked_by","_user_tags","_comments","_assign","idx"):
                possible = [None, "", "[]"]
                if field == "idx":
                    possible = [0,1,2]
                if field == "_seen":
                    from itertools import combinations
                    try:
                        seen = json.loads(record.get(field) or "[]")
                    except (ValueError,TypeError):
                        seen = []
                    if isinstance(seen,list) and len(seen) <= 8:
                        for length in range(len(seen)+1):
                            for subset in combinations(seen,length):
                                possible.extend((json.dumps(subset),json.dumps(subset,separators=(",",":"))))
                for old in possible:
                    candidate = dict(record); candidate[field] = old
                    if digest(candidate) == expected:
                        match = field
                        break
                if match:
                    break
            metadata_changes.append({"doctype":dt,"name":name,"only_read_metadata_changed":bool(match),"field":match})
    allowed = {"SHD Access Grant","SHD Command","SHD Event"}
    return {"stage":stage,"original_rows_unchanged":not any(changed.values()),"changed_original_counts":changed,
            "all_original_records_retained":all(set(rows) <= set(current[dt]) for dt,rows in original.items()),
            "original_business_fields_unchanged":all(c["only_read_metadata_changed"] for c in metadata_changes),
            "metadata_changes":metadata_changes,
            "added_counts":additions,"only_automation_audit_additions":all(not count or dt in allowed for dt,count in additions.items()),
            "original_sha256":digest(original),"original_subset_after_sha256":digest({dt:{name:current[dt].get(name) for name in rows} for dt,rows in original.items()})}


def prepare_desk_environment():
    _guard()
    frappe.set_user("Administrator")
    frappe.db.set_single_value("System Settings", "setup_complete", 1)
    for app in ("frappe", "erpnext"):
        frappe.db.set_value("Installed Application", {"app_name":app}, "is_setup_complete", 1)
    if not frappe.db.exists("File", {"file_url":"/private/files/oi_access.json"}):
        frappe.get_doc({"doctype":"File","file_name":"oi_access.json","is_private":1,
            "file_url":"/private/files/oi_access.json","attached_to_doctype":"User",
            "attached_to_name":"Administrator"}).insert(ignore_permissions=True)
    frappe.db.commit()
    frappe.clear_cache()
    return {"desk_setup_complete":True,"credentials":"Private file accessible only in Administrator setup session"}


def equipment_validation_regression():
    _guard()
    fixture = json.loads(Path(frappe.get_site_path("private","files","oi_browser.json")).read_text())
    frappe.set_user(fixture["dispatcher"])
    found = equipment_query("SHD Equipment",fixture["equipment"],"name",0,20,{})
    checks = {"native_id_validation":any(row[0] == fixture["equipment"] for row in found),
        "serial_search":bool(equipment_query("SHD Equipment","ACC-SERIAL-001","name",0,20,{})),
        "outside_scope_stays_hidden":not equipment_query("SHD Equipment",fixture["equipment_b"],"name",0,20,{})}
    service_user = frappe.conf.get("shd_scheduler_user")
    hints = triage_suggestions(fixture["request"])
    checks["automation_not_human_triage_owner"] = all(o["name"] != service_user for o in hints["owners"])
    frappe.set_user(fixture["manager"])
    workspace = get_pm_workspace(occurrence_id=fixture["occurrence"])["data"]
    checks["automation_not_finding_owner"] = all(o["user"] != service_user for o in workspace["owner_options"])
    return {"scope":"equipment_link_regression","success":all(checks.values()),"checks":checks}


def main_change_diagnostics():
    if frappe.local.site != "shd.localhost":
        raise RuntimeError("Main read-only diagnostic only")
    from smart_helpdesk.core import data
    result = []
    for dt,name in (("SHD Equipment","i742692m09"),("SHD Work Order","01tqr5nvh6")):
        record = frappe.get_all(dt,filters={"name":name},fields=["*"],limit_page_length=1)[0]
        event = frappe.get_all("SHD Event",filters={"aggregate_type":dt,"aggregate_id":name},
            fields=["payload","aggregate_version","recorded_at","event_type","command_id","actor"],order_by="aggregate_version desc",limit_page_length=1)[0]
        payload = data(event.payload)
        differences = [key for key in payload if key in record and digest(payload[key]) != digest(record[key])]
        result.append({"doctype":dt,"name":name,"revision":record.revision,"event_revision":event.aggregate_version,
            "event_recorded_at":str(event.recorded_at),"modified":str(record.modified),"differing_fields":differences,
            "event_type":event.event_type,"command_type":frappe.db.get_value("SHD Command",event.command_id,"command_type"),
            "actor_class":"automation" if event.actor in (frappe.conf.get("shd_scheduler_user"),frappe.conf.get("shd_report_user")) else "interactive",
            "volatile_types":{key:type(record.get(key)).__name__ for key in ("_seen","_liked_by","_assign")}})
    return result


def write_main_evidence():
    if frappe.local.site != "shd.localhost":
        raise RuntimeError("Main evidence only")
    from smart_helpdesk.workflow_automation import runtime_status
    directory = Path(frappe.get_app_path("smart_helpdesk")).resolve().parents[2] / "docs/evidence/runs/2026-12-11-input-assist-browser-001"
    baseline = json.loads(Path(frappe.get_site_path("private","files","oi_preservation.json")).read_text())
    before = {dt:{"count":len(rows),"sha256":digest(rows)} for dt,rows in baseline.items()}
    after = preservation_snapshot("after")
    for filename, value in (("preservation-before.json",before),("preservation-after.json",after),
        ("main-change-diagnostics.json",main_change_diagnostics()),("automation-status.json",runtime_status())):
        (directory/filename).write_text(json.dumps(value,default=str,ensure_ascii=False,indent=2)+"\n")
    return {"all_original_records_retained":after["all_original_records_retained"],
        "stock_accounting_and_snapshots_unchanged":all(after["changed_original_counts"][dt] == 0 and after["added_counts"][dt] == 0
            for dt in ("Bin","Stock Ledger Entry","GL Entry","Sales Invoice","Payment Entry","SHD KPI Snapshot","SHD PM Occurrence")),
        "concurrent_interactive_changes_present":not after["original_rows_unchanged"],"artifacts_written":4}


def reconcile_browser():
    _guard()
    directory = Path(frappe.get_app_path("smart_helpdesk")).resolve().parents[2] / "docs/evidence/runs/2026-12-11-input-assist-browser-001"
    ref = json.loads((directory/"native-reference.json").read_text())
    from smart_helpdesk.core import data
    request = frappe.get_doc("SHD Request",ref["request"])
    wo = frappe.get_doc("SHD Work Order",ref["work_order"])
    source = frappe.get_doc("SHD Work Source",wo.source)
    visit = frappe.get_doc("SHD Visit",ref["visit"])
    logs = frappe.get_all("SHD Time Log",filters={"visit":visit.name},fields=["hours","billable_hours","technician"])
    occurrence = frappe.get_doc("SHD PM Occurrence",ref["occurrence"])
    observations = data(occurrence.observations)
    snapshot = frappe.get_doc("SHD KPI Snapshot",ref["snapshot"])
    generated = frappe.get_doc("SHD PM Occurrence",ref["generated_occurrence"]) if ref.get("generated_occurrence") else None
    generated_source = frappe.db.get_value("SHD Work Source",{"pm_occurrence":generated.name}) if generated else None
    new_snapshot = frappe.get_doc("SHD KPI Snapshot",ref["new_snapshot"]) if ref.get("new_snapshot") else None
    checks = {
        "one_request":frappe.db.count("SHD Request",{"subject":request.subject}) == 1,
        "request_equipment_scope":request.site == visit.site == occurrence.site and request.equipment == occurrence.equipment,
        "source_inherited":source.incident == request.incident,
        "one_package":frappe.db.count("SHD Work Order",{"source":source.name,"package_key":"MAIN"}) == 1,
        "assigned_actor_and_skill":wo.technician == visit.technician == "b03.tech1@example.invalid" and wo.required_skill == "compressor",
        "one_visit":frappe.db.count("SHD Visit",{"work_order":wo.name}) == 1,
        "timestamps_in_order":visit.status == "Completed" and visit.ended_at > visit.started_at,
        "one_time_log":len(logs) == 1,
        "hours_within_visit":len(logs) == 1 and float(logs[0].hours) <= (visit.ended_at-visit.started_at).total_seconds()/3600,
        "billable_separate":len(logs) == 1 and logs[0].billable_hours == 0,
        "pm_completed_zero_retained":occurrence.status == "Completed" and observations[0]["value"] == 0,
        "pm_abnormal_retained":observations[1]["result"] == "Abnormal" and observations[1]["value"] == 2,
        "one_open_finding":frappe.db.count("SHD Finding",{"pm_occurrence":occurrence.name,"status":"Open"}) == 1,
        "snapshot_not_rewritten":str(snapshot.modified) == ref["snapshot_modified"],
        "next_occurrence_date":bool(generated and str(generated.due_original) == "2026-12-19"),
        "one_generated_pm_main":bool(generated_source and frappe.db.count("SHD Work Order",{"source":generated_source,"package_key":"PM_MAIN"}) == 1),
        "new_snapshot_separate":bool(new_snapshot and new_snapshot.name != snapshot.name and new_snapshot.company == "SHD Acceptance"),
        "snapshot_picker_window":bool(new_snapshot and str(new_snapshot.period_start) == "2026-12-11 00:00:00" and str(new_snapshot.period_end) == "2026-12-12 00:00:00"),
    }
    native = json.loads(Path(frappe.get_site_path("private","files","oi_native.json")).read_text())
    (directory/"focused-native.json").write_text(json.dumps(native,indent=2)+"\n")
    regression = equipment_validation_regression()
    (directory/"link-regression.json").write_text(json.dumps(regression,indent=2)+"\n")
    result = {"scope":"input_assist_browser_reconciliation","success":all(checks.values()),"checks":checks,"source_ids":ref}
    (directory/"reconciliation.json").write_text(json.dumps(result,indent=2)+"\n")
    return result
