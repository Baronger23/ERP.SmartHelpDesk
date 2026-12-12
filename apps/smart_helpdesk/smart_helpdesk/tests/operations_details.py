"""Read projection/security regression on the dedicated cloned UI site."""
import json
from pathlib import Path
import frappe
from frappe.utils import get_datetime
from smart_helpdesk.core import digest
from smart_helpdesk.work_details import get_work_order_detail, next_action
from smart_helpdesk.service_queries import get_equipment_profile


def run():
    if frappe.local.site != "shd-test.details-1212.localhost":
        raise RuntimeError("Dedicated detail acceptance site only")
    report=json.loads(Path(frappe.get_site_path("private","files","operations_demo_v2.json")).read_text())
    cases=report["examples"];checks={}
    def rejected(actor, work):
        frappe.set_user(actor)
        try:
            get_work_order_detail(work)
        except frappe.PermissionError:
            return True
        return False
    def clean(value):
        if isinstance(value,dict):
            return not ({"cost_rate","unit_cost","password","api_secret"}&set(value)) and all(clean(v) for v in value.values())
        return all(clean(v) for v in value) if isinstance(value,(list,tuple)) else True
    frappe.set_user("Administrator")
    from smart_helpdesk.schema import SCHEMAS
    def facts():
        return {dt:digest(frappe.get_all(dt,fields=["*"],order_by="name",limit_page_length=0)) for dt in list(SCHEMAS)+["Stock Ledger Entry","GL Entry","Bin","Sales Invoice","Payment Entry"]}
    before=facts()
    equipment=frappe.db.get_value("SHD Equipment",{"equipment_code":"BOM-02-01"},"name")
    frappe.set_user("demo.ops.manager@example.invalid")
    profile=get_equipment_profile(equipment,wo_limit=100)["data"]
    statuses=[w["status"] for w in profile["work_orders"]["items"]];summary=profile["summary"]
    checks["backward_open_count_preserved"]=summary["open_work_orders"]==sum(s not in ("Closed","Cancelled") for s in statuses)
    checks["accepted_not_counted_as_active"]=summary["active_work_orders"]==sum(s in ("Planned","Assigned","In progress") for s in statuses) and summary["active_work_orders"]<summary["open_work_orders"]
    checks["group_counts_reconcile"]=summary["active_work_orders"]+summary["awaiting_acceptance"]+summary["historical_work_orders"]==len(statuses)
    history=get_equipment_profile(equipment,wo_group="history",wo_limit=100)["data"]["work_orders"]["items"]
    checks["history_filter_excludes_live_work"]=all(w["status"] in ("Customer accepted","Closed","Cancelled") for w in history)
    dates=[get_datetime(w["business_date"]) for w in history if w["business_date"]]
    checks["history_order_uses_business_dates"]=dates==sorted(dates,reverse=True)
    checks["history_has_sourced_outcome_and_visit_count"]=all(w["visit_count"]>0 and w["latest_outcome"] and w["business_date_label"]=="Nghiệm thu" for w in history)
    checks["group_search_and_paging"]=len(get_equipment_profile(equipment,wo_group="history",wo_limit=1)["data"]["work_orders"]["items"])==1 and not get_equipment_profile(equipment,wo_search="NO-MATCH-DETAIL-TEST")["data"]["work_orders"]["items"]
    detail=get_work_order_detail(cases["in_progress"]["work_order"])["data"]
    checks["active_visit_has_priority_over_old_time_forms"]=detail["next_action"]["key"]=="finish"
    checks["read_projection_has_no_costs_or_credentials"]=clean(detail)
    optional=get_work_order_detail("caso3uksgl")["data"]
    checks["accepted_retains_optional_time_entry"]=optional["next_action"]=={"key":"time","label":"Bổ sung giờ công","optional":True} and not optional["actions"]["can_assign"]
    checks["read_detail_retains_acceptance_and_measurements"]=bool(optional["acceptances"] and optional["work_order"]["restoration_evidence"]["measurements"])
    frappe.set_user("demo.ops.dispatch.1@example.invalid")
    disp=get_work_order_detail(cases["planned"]["work_order"])["data"]
    checks["dispatcher_can_assign_but_not_execute"]=disp["actions"]["can_assign"] and not any(disp["workflow_state"][k] for k in ("can_start_visit","can_finish_visit","can_log_time","can_restore","can_upload_evidence"))
    tech=detail["work_order"]["technician"]
    frappe.set_user(tech)
    own=get_work_order_detail(cases["in_progress"]["work_order"])["data"]
    checks["assigned_technician_can_continue_own_visit"]=own["workflow_state"]["can_finish_visit"] and not own["actions"]["can_assign"]
    frappe.set_user("Administrator")
    other=frappe.db.get_value("SHD Work Order",{"technician":["!=",tech],"company":report["company"],"status":"Assigned"},"name")
    checks["technician_cannot_read_other_assignment"]=bool(other) and rejected(tech,other)
    own_customer=profile["equipment"]["customer"]
    other_customer=frappe.db.get_value("SHD Work Order",{"customer":["!=",own_customer],"company":report["company"]},"name")
    contact=frappe.db.get_value("SHD Contact Authority",{"site":profile["equipment"]["site"],"authority":"Accept"},"user")
    checks["customer_cross_scope_detail_denied"]=rejected(contact,other_customer)
    checks["guest_detail_denied"]=rejected("Guest",cases["planned"]["work_order"])
    frappe.set_user("Administrator")
    checks["read_calls_preserve_all_business_and_ledgers"]=before==facts()
    return {"success":all(checks.values()),"checks":checks,"site":frappe.local.site,"profile_sample":summary}
