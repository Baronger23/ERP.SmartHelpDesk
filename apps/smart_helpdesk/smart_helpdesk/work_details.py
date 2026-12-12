"""Read projections for contextual work details; no workflow or ledger writes."""
import frappe
from smart_helpdesk.core import read, data
from smart_helpdesk.security import permits, roles
from smart_helpdesk.sla import site_timezone, iso_timestamp

WORK_GROUPS = {
    "active": ("Planned", "Assigned", "In progress"),
    "acceptance": ("Technically complete",),
    "history": ("Customer accepted", "Closed", "Cancelled"),
}


def batch_history(orders, timezone):
    """Read visible visits once per page, after the WO page was permission filtered."""
    if not orders:
        return {}
    rows = frappe.qb.get_query("SHD Visit", fields=["name", "work_order", "status", "ended_at", "outcome"],
        filters={"work_order": ["in", [w.name for w in orders]]},
        order_by="ended_at desc, name desc", ignore_permissions=False).run(as_dict=True)
    grouped = {}
    for row in rows:
        group = grouped.setdefault(row.work_order, [])
        group.append(row)
    result = {}
    for order in orders:
        visits = grouped.get(order.name, [])
        latest = next((v for v in visits if v.ended_at), None)
        at, label = next(((value, label) for value, label in (
            (order.accepted_at, "Nghiệm thu"), (order.restored_at, "Khôi phục"),
            (latest.ended_at if latest else None, "Thực hiện"), (order.scheduled_start, "Dự kiến")) if value), (None, "Chưa có thời điểm thực hiện"))
        result[order.name] = {"visit_count": len(visits), "latest_outcome": latest.outcome or "" if latest else "",
            "business_date": iso_timestamp(at, timezone) if at else None, "business_date_label": label}
    return result


def next_action(detail, can_assign=False, can_accept=False):
    state = detail["workflow_state"]
    status = detail["work_order"]["status"]
    if status in WORK_GROUPS["history"] or status=="Technically complete" and not can_accept:
        return {"key": "time", "label": "Bổ sung giờ công", "optional": True} if state["can_log_time"] else None
    for allowed, key, label in (
        (state["can_finish_visit"], "finish", "Tiếp tục lượt đang làm"),
        (state["can_start_visit"], "start", "Bắt đầu lượt"),
        (can_accept, "accept", "Xác nhận nghiệm thu"),
        (state["can_log_time"], "time", "Ghi giờ công"),
        (state["can_restore"], "restore", "Ghi kết quả thử máy"),
        (can_assign, "assign", "Phân công" if status == "Planned" else "Đổi lịch / kỹ thuật viên"),
    ):
        if allowed:
            return {"key": key, "label": label, "optional": False}
    return None


@frappe.whitelist(methods=["POST"])
def get_work_order_detail(work_order_id):
    """One authorized parent, its visible history and currently available actions."""
    from smart_helpdesk.service_queries import (
        _batch_work_order_context, _batch_callback_and_visit_counts,
        _serialize_work_order_card, _build_wo_execution_detail, WO_ASSIGNABLE_STATUSES,
    )
    from smart_helpdesk.api import work_acceptance_availability
    if not frappe.session.user or frappe.session.user == "Guest":
        frappe.throw("Authentication required", frappe.PermissionError)
    order = read("SHD Work Order", work_order_id, "read")
    user, user_roles, timezone = frappe.session.user, set(roles()), site_timezone()
    context = _batch_work_order_context([order])
    card = _serialize_work_order_card(order, context, {}, timezone)
    card.update(restored_at=iso_timestamp(order.restored_at, timezone), accepted_at=iso_timestamp(order.accepted_at, timezone),
        restoration_evidence=data(order.restoration_evidence) if order.restoration_evidence else None,
        callback_context=_batch_callback_and_visit_counts([order], context).get(order.name, {}))
    detail = _build_wo_execution_detail(order, card, user, user_roles, timezone)
    if user!="Administrator" and not user_roles & {"AIS Dispatcher","AIS Service Manager","AIS Field Technician"}:
        # Match the existing staff evidence API boundary, even for a visible parent.
        detail["wo_attachments"]=[]
        for visit in detail["visits"]:
            visit["attachments"]=[]
    uses=[row for visit in detail["visits"] for row in visit["material_uses"]]
    item_ids=list({row["item"] for row in uses})
    item_names={r.name:r.item_name for r in frappe.get_all("Item",filters={"name":["in",item_ids]},fields=["name","item_name"])} if item_ids else {}
    for row in uses:
        row["item_name"]=item_names.get(row["item"]) or row["item"]
    availability = work_acceptance_availability(order.name)
    assign = bool((user == "Administrator" or user_roles & {"AIS Dispatcher", "AIS Service Manager"})
        and order.status in WO_ASSIGNABLE_STATUSES and permits(order, "operate"))
    detail["actions"] = {"can_assign": assign, "can_accept": bool(availability.get("allowed")),
        "acceptance_reason": availability.get("reason", "") if order.status == "Technically complete" else ""}
    detail["next_action"] = next_action(detail, assign, availability.get("allowed", False))
    detail["acceptances"] = frappe.qb.get_query("SHD Acceptance",
        fields=["name", "accepted_by", "accepted_at", "evidence"], filters={"work_order": order.name},
        order_by="accepted_at desc, name desc", ignore_permissions=False).run(as_dict=True)
    people={v["technician"] for v in detail["visits"] if v.get("technician")}
    people.update(a.accepted_by for a in detail["acceptances"] if a.accepted_by)
    if order.technician:
        people.add(order.technician)
    # Names are bound to the already authorized parent; no general User search.
    detail["people"]={p.name:p.full_name for p in frappe.get_all("User",filters={"name":["in",list(people)]},fields=["name","full_name"])} if people else {}
    return {"contract_version": "1.1", "data": detail, "timezone": timezone}
