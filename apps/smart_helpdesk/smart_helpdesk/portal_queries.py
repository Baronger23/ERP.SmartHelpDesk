"""IC-01 customer reads. Writes use the existing business command boundary."""
from decimal import Decimal

import frappe
from frappe.utils import get_datetime, now_datetime

from smart_helpdesk.core import data, read
from smart_helpdesk.query_contract import envelope, source, timestamp
from smart_helpdesk.security import permits, roles


def _customer(allowed_fields):
    if "AIS Customer Portal" not in roles():
        frappe.throw("Customer role required", frappe.PermissionError)
    if frappe.request and set(frappe.form_dict) - set(allowed_fields) - {"cmd", "_"}:
        frappe.throw("Unexpected query arguments")


def _has_authority(doc, kind, amount=0):
    now = now_datetime()
    rows = frappe.get_all("SHD Contact Authority", filters={"user": frappe.session.user,
        "company": doc.company, "customer": doc.customer, "site": doc.site,
        "authority": kind, "status": "Active"}, fields=["valid_from", "valid_until", "amount_limit"])
    return any(get_datetime(row.valid_from) <= now < get_datetime(row.valid_until)
               and (kind != "Approve Cost" or Decimal(str(row.amount_limit)) >= Decimal(str(amount)))
               for row in rows)


@frappe.whitelist(methods=["POST"])
def list_requests(offset: int = 0, limit: int = 20):
    _customer({"offset", "limit"})
    if not 0 <= offset or not 1 <= limit <= 100:
        frappe.throw("Invalid page range")
    rows = frappe.get_list("SHD Request", fields=["name", "status", "subject", "received_at"],
                           order_by="received_at desc, name desc", limit_start=offset, limit_page_length=limit + 1)
    return envelope({"items": [{**row, "received_at": timestamp(row.received_at)} for row in rows[:limit]]},
                    {"offset": offset, "limit": limit, "has_more": len(rows) > limit})


@frappe.whitelist(methods=["POST"])
def intake_catalog():
    _customer(set())
    sites = frappe.get_list("SHD Site", filters={"status": "Active"},
                            fields=["name", "title", "company", "customer"], limit_page_length=0)
    equipment = frappe.get_list("SHD Equipment", filters={"status": "Active"},
                                fields=["name", "site", "equipment_code", "model"], limit_page_length=0)
    return envelope({"sites": sites, "equipment": equipment})


@frappe.whitelist(methods=["POST"])
def get_request(request: str):
    _customer({"request"})
    if not 1 <= len(request) <= 140:
        frappe.throw("Request ID must contain 1–140 characters")
    # Match nonexistent and out-of-scope IDs at the public boundary.
    names = frappe.get_list("SHD Request", filters={"name": request}, pluck="name", limit_page_length=1)
    if not names:
        frappe.throw("Resource unavailable or outside your operational scope", frappe.PermissionError)
    doc = read("SHD Request", names[0])
    origin = {"incident": doc.incident} if doc.incident else {"request": doc.name}
    sources = frappe.get_list("SHD Work Source", filters=origin, pluck="name", limit_page_length=0)
    orders = frappe.get_list("SHD Work Order", filters={"source": ["in", sources]},
                             pluck="name", limit_page_length=0) if sources else []
    work_orders = []
    current_estimates = []
    for name in orders:
        wo = read("SHD Work Order", name)
        can_accept = wo.status == "Technically complete" and _has_authority(wo, "Accept") and permits(wo, "operate")
        work_orders.append({"source": source(wo), "status": wo.status, "scope": wo.scope,
                            "can_accept": can_accept})
        if wo.estimate:
            estimate = frappe.get_doc("SHD Estimate", wo.estimate)
            if permits(estimate):
                active = (estimate.status == "Awaiting approval"
                          and get_datetime(estimate.expires_at) > now_datetime()
                          and _has_authority(estimate, "Approve Cost", estimate.amount)
                          and permits(estimate, "operate") and permits(wo, "operate"))
                current_estimates.append({"source": source(estimate), "status": estimate.status,
                    "work_order": wo.name, "binding_hash": estimate.binding_hash,
                    "expires_at": timestamp(estimate.expires_at), "currency": estimate.currency,
                    "amount": str(estimate.amount), "lines": data(estimate.lines), "can_decide": active})
    waits = frappe.get_list("SHD Wait Interval", filters={"request": doc.name, "status": "Waiting"},
                            pluck="name", limit_page_length=0)
    active_waits = []
    for name in waits:
        interval = read("SHD Wait Interval", name)
        active_waits.append({"source": source(interval), "reason": interval.reason,
            "owner": interval.service_owner, "eta": timestamp(interval.eta), "started_at": timestamp(interval.started_at)})
    equipment_ref = None
    if doc.equipment:
        equipment = frappe.get_doc("SHD Equipment", doc.equipment)
        if permits(equipment):
            equipment_ref = source(equipment)
    request_data = {"source": source(doc), "status": doc.status, "subject": doc.subject,
                    "equipment": equipment_ref}
    for field in ("response_due", "restoration_due", "restored_at", "accepted_at"):
        request_data[field] = timestamp(doc.get(field))
    # An incident can contain several work packages and current estimates.
    return envelope({"request": request_data, "work_orders": work_orders, "active_waits": active_waits,
        "estimate": current_estimates[0] if len(current_estimates) == 1 else None,
        "estimates": current_estimates, "actions": {
            "approve_estimate": any(e["can_decide"] for e in current_estimates),
            "reject_estimate": any(e["can_decide"] for e in current_estimates),
            "accept_work": any(o["can_accept"] for o in work_orders)}})
