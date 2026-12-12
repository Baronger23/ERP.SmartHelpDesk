"""Assigned work and field-safe source views for the technician workspace."""
import frappe
from frappe.utils import get_datetime, now_datetime

from smart_helpdesk.security import permits
from smart_helpdesk.workspaces import require

SOURCES = {"SHD Work Order", "SHD Work Source", "SHD Request", "SHD Incident", "SHD Site", "SHD Equipment",
           "SHD Agreement", "SHD Entitlement", "SHD Visit", "SHD Time Log", "SHD Acceptance", "SHD Wait Interval",
           "SHD PM Plan", "SHD PM Occurrence", "SHD Finding", "SHD Material Plan Line", "SHD Reservation",
           "SHD Material Use", "SHD Material Return", "SHD Knowledge"}


@frappe.whitelist(methods=["POST"])
def source(doctype: str, name: str):
    require("tech")
    if doctype not in SOURCES:
        frappe.throw("Hồ sơ ngoài quyền kỹ thuật.", frappe.PermissionError)
    from smart_helpdesk.workspace_api import source_record
    try:
        return source_record(doctype, name)
    except frappe.DoesNotExistError:
        frappe.clear_messages()
        frappe.throw("Hồ sơ ngoài quyền kỹ thuật.", frappe.PermissionError)


def actions(order, visits, reservations):
    if not permits(order, "operate") or order.status not in {"Assigned", "In progress"}:
        return []
    from smart_helpdesk.api import handlers
    available = {name for name, handler in handlers().items() if handler.allowed_roles.intersection(frappe.get_roles())}
    started = [v for v in visits if v.status == "Started"]
    own_started = [v for v in started if v.technician == frappe.session.user]
    ended = [v for v in visits if v.status in {"Completed", "Incomplete"} and v.technician == frappe.session.user]
    allowed = []
    if not started:
        allowed.append("start_visit")
    if own_started:
        allowed.append("finish_visit")
    if ended:
        allowed.append("log_time")
    if own_started and any(r.remaining_qty > 0 and get_datetime(r.expires_at) > now_datetime() and permits(r, "operate") for r in reservations):
        allowed.append("consume")
    if order.status == "In progress" and not started and any(v.status == "Completed" for v in visits):
        allowed.append("restore")
    return [name for name in allowed if name in available]


@frappe.whitelist(methods=["POST"])
def work_detail(work_order_id: str):
    require("tech")
    if "AIS Field Technician" not in frappe.get_roles():
        frappe.throw("Cần tài khoản kỹ thuật viên được giao việc.", frappe.PermissionError)
    try:
        order = frappe.get_doc("SHD Work Order", work_order_id)
    except frappe.DoesNotExistError:
        frappe.clear_messages()
        frappe.throw("Công việc ngoài phạm vi được phân công.", frappe.PermissionError)
    order.check_permission("read")
    if order.technician != frappe.session.user:
        frappe.throw("Công việc ngoài phạm vi được phân công.", frappe.PermissionError)
    pm = None
    source = frappe.get_doc("SHD Work Source", order.source)
    if source.origin_kind == "PM_OCCURRENCE":
        from smart_helpdesk.core import data
        period = frappe.get_doc("SHD PM Occurrence", source.pm_occurrence)
        period.check_permission("read")
        pm = {"name": period.name, "status": period.status, "checklist": data(period.checklist),
              "observations": data(period.observations) or [],
              "service_owner": frappe.db.get_value("SHD PM Plan", period.plan, "service_owner")}
    visits = frappe.get_list("SHD Visit", filters={"work_order": order.name},
        fields=["name", "status", "technician", "started_at", "ended_at", "outcome"], order_by="started_at desc", limit_page_length=101)
    holds = frappe.get_list("SHD Reservation", filters={"work_order": order.name},
        fields=["name", "status", "item", "warehouse", "quantity", "remaining_qty", "expires_at"], order_by="creation desc", limit_page_length=101)
    uses = frappe.get_list("SHD Material Use", filters={"work_order": order.name},
        fields=["name", "item", "warehouse", "quantity", "visit", "creation"], order_by="creation desc", limit_page_length=101)
    for hold in holds:
        hold.expired = get_datetime(hold.expires_at) <= now_datetime()
        proxy = frappe._dict(doctype="SHD Reservation", company=order.company, customer=order.customer,
            site=order.site, work_order=order.name, warehouse=hold.warehouse)
        hold.can_consume = hold.status in {"Held", "Partially consumed"} and not hold.expired and hold.remaining_qty > 0 and permits(proxy, "operate")
    codes = sorted({r.item for r in holds[:100] + uses[:100]})
    labels = {}
    for code in codes:
        labels[code] = frappe.db.get_value("Item", code, ["item_name", "stock_uom"], as_dict=True) or {}
    for row in holds + uses:
        row.item_name = labels.get(row.item, {}).get("item_name") or row.item
        row.uom = labels.get(row.item, {}).get("stock_uom")
    open_holds = [r for r in holds if r.can_consume]
    action_holds = [frappe._dict(doctype="SHD Reservation", company=order.company, customer=order.customer,
        site=order.site, work_order=order.name, **r) for r in open_holds]
    allowed = actions(order, visits, action_holds)
    if pm and pm["status"] == "Scheduled" and order.status in {"In progress", "Technically complete", "Customer accepted"} and permits(order, "operate"):
        allowed.append("complete_pm")
    return {"order": {key: order.get(key) for key in ("name", "scope", "status", "company", "customer", "site", "technician", "scheduled_start", "scheduled_end")},
            "visits": visits[:100], "reservations": holds[:100], "uses": uses[:100],
            "pm": pm, "allowed_actions": allowed,
            "has_more": len(visits) > 100 or len(holds) > 100 or len(uses) > 100}
