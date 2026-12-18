"""Permission-scoped, read-only suggestions. Existing commands remain the write boundary."""
from datetime import timedelta

import frappe
from frappe.utils import cint, get_datetime, now_datetime

from smart_helpdesk.core import data, read
from smart_helpdesk.security import permits, roles


def _dispatcher():
    if frappe.session.user != "Administrator" and not roles() & {"AIS Dispatcher", "AIS Service Manager"}:
        frappe.throw("Dispatcher access required", frappe.PermissionError)


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def equipment_query(doctype, txt, searchfield, start, page_len, filters=None):
    _dispatcher()
    filters = data(filters) or {}
    conditions = {"status": "Active"}
    if filters.get("site"):
        read("SHD Site", filters["site"])
        conditions["site"] = filters["site"]
    return frappe.get_list("SHD Equipment", filters=conditions,
        or_filters={key: ["like", "%" + txt + "%"] for key in ("name", "equipment_code", "model", "serial_number")},
        fields=["name", "equipment_code", "model", "serial_number"], order_by="equipment_code asc",
        start=max(cint(start), 0), page_length=min(max(cint(page_len), 1), 50), as_list=True)


def _service_owners(doc):
    candidates = set(frappe.get_all("Has Role", filters={"parenttype": "User",
        "role": ["in", ["AIS Dispatcher", "AIS Service Manager"]]}, pluck="parent"))
    candidates.difference_update(frappe.conf.get(key) for key in (
        "shd_scheduler_user", "shd_report_user", "shd_notification_user"))
    owners = []
    for user in frappe.get_all("User", filters={"enabled": 1, "name": ["in", sorted(candidates)]},
                              fields=["name", "full_name"], order_by="full_name asc") if candidates else []:
        if permits(doc, "operate", user=user.name):
            owners.append({"name": user.name, "label": user.full_name or user.name})
    if frappe.session.user == "Administrator":
        owners.insert(0, {"name": "Administrator", "label": "Administrator"})
    return owners


@frappe.whitelist(methods=["POST"])
def master_context(record_type: str, source: str):
    """Inherit operational scope without granting access to native ERP catalogs."""
    _dispatcher()
    source_type = {"SHD Equipment": "SHD Site", "SHD PM Plan": "SHD Equipment"}.get(record_type)
    if not source_type or not isinstance(source, str) or not source or len(source) > 140:
        frappe.throw("A supported operational master and source are required")
    doc = read(source_type, source, "operate")
    doc.check_permission("read")
    site = doc if source_type == "SHD Site" else read("SHD Site", doc.site, "operate")
    site.check_permission("read")
    if not site.company or not site.customer or (doc.company, doc.customer) != (site.company, site.customer):
        frappe.throw("Source does not belong to customer/company")
    owners = _service_owners(doc) if record_type == "SHD PM Plan" else []
    return {"source": {"doctype": source_type, "name": doc.name},
            "scope": {"company": site.company, "customer": site.customer, "site": site.name},
            "site_title": site.title or site.name, "owners": owners,
            "suggested_owner": next((o["name"] for o in owners if o["name"] == frappe.session.user),
                                    owners[0]["name"] if len(owners) == 1 else None)}


@frappe.whitelist(methods=["POST"])
def triage_suggestions(request):
    _dispatcher()
    doc = read("SHD Request", request, "operate")
    agreements = []
    rows = frappe.get_list("SHD Agreement", filters={"status": "Active", "company": doc.company,
        "customer": doc.customer, "site": doc.site, "service_type": doc.service_type},
        fields=["name", "title", "equipment", "valid_from", "valid_until", "policy"], limit_page_length=0)
    for row in rows:
        policy = data(row.policy) or {}
        anchor = doc.get(policy.get("anchor", ""))
        if anchor and (not row.equipment or row.equipment == doc.equipment) and \
                get_datetime(row.valid_from) <= get_datetime(anchor) < get_datetime(row.valid_until):
            agreements.append({"name": row.name, "label": row.title or row.name})
    owners = _service_owners(doc)
    return {"agreements": agreements, "owners": owners,
            "suggested_agreement": agreements[0]["name"] if len(agreements) == 1 else None,
            "suggested_owner": next((o["name"] for o in owners if o["name"] == frappe.session.user),
                                    owners[0]["name"] if len(owners) == 1 else None)}


@frappe.whitelist(methods=["POST"])
def dispatch_suggestions(work_order_id, required_skill=None, starts_at=None, duration_minutes=120):
    _dispatcher()
    from smart_helpdesk.service_queries import (
        _fetch_technician_rosters, _parse_local_datetime, check_dispatch_candidates,
    )
    from smart_helpdesk.sla import site_timezone
    wo = read("SHD Work Order", work_order_id)
    skill = (required_skill or wo.required_skill or "").strip()
    duration = cint(duration_minutes)
    if not 15 <= duration <= 480:
        frappe.throw("Duration must be between 15 and 480 minutes")
    now = now_datetime().replace(microsecond=0)
    earliest = max(now, _parse_local_datetime(starts_at, site_timezone()) if starts_at else now)
    rounding = (-earliest.minute) % 15
    if earliest.second and not rounding:
        rounding = 15
    earliest = earliest.replace(second=0) + timedelta(minutes=rounding)
    horizon = earliest + timedelta(days=7)
    rosters = _fetch_technician_rosters(company=wo.company, tz_name=site_timezone())
    names = [t["user"] for t in rosters]
    bookings = frappe.get_list("SHD Work Order", filters={"technician": ["in", names],
        "status": ["not in", ["Closed", "Cancelled"]], "name": ["!=", wo.name],
        "scheduled_start": ["<", horizon], "scheduled_end": [">", earliest]},
        fields=["technician", "scheduled_start", "scheduled_end"], order_by="scheduled_start asc",
        limit_page_length=0) if names else []
    suggestions = []
    checked = {}
    for tech in rosters:
        if not tech["enabled"] or not skill or skill not in tech["skills"]:
            continue
        start = max(earliest, tech["_from_dt"])
        for booking in bookings:
            if booking.technician != tech["user"] or get_datetime(booking.scheduled_end) <= start:
                continue
            if get_datetime(booking.scheduled_start) >= start + timedelta(minutes=duration):
                break
            start = get_datetime(booking.scheduled_end)
        end = start + timedelta(minutes=duration)
        if start >= horizon or end > tech["_until_dt"]:
            continue
        cache_key = (str(start), str(end))
        if cache_key not in checked:
            checked[cache_key] = check_dispatch_candidates(wo.name, str(start), str(end), skill)["data"]
        candidate = next((c for c in checked[cache_key]["candidates"] if c["technician"] == tech["user"]), None)
        if candidate and candidate["eligible"]:
            suggestions.append({"technician": tech["user"], "label": tech["full_name"],
                                "starts_at": str(start), "ends_at": str(end), "required_skill": skill})
    suggestions.sort(key=lambda s: (s["starts_at"], s["label"]))
    return {"suggestions": suggestions[:6], "work_order_revision": wo.revision,
            "note": "Advisory only; confirm assignment to recheck current conditions."}
