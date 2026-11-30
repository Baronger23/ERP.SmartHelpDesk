"""Bounded, permission-aware catalog for authors, reviewers and technicians."""
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import frappe
from frappe.utils import get_system_timezone, now_datetime

from smart_helpdesk.security import roles
from smart_helpdesk.supply_queries import _source, _timestamp, _unavailable, read_arguments


@frappe.whitelist(methods=["POST"])
def get_catalog(model=None, query="", status="Published", effective="current", offset=0, limit=20, **unexpected):
    read_arguments("smart_helpdesk.knowledge_queries.get_catalog", unexpected,
                   {"model", "query", "status", "effective", "offset", "limit"})
    user_roles = roles()
    if frappe.session.user != "Administrator" and not user_roles.intersection(
        {"AIS Knowledge Reviewer", "AIS Service Manager", "AIS Field Technician", "AIS Dispatcher"}
    ):
        _unavailable()
    reviewer = frappe.session.user == "Administrator" or bool(user_roles.intersection({"AIS Knowledge Reviewer", "AIS Service Manager"}))
    if status not in ("Published", "Draft", "Revoked") or effective not in ("current", "expired", "future", "all"):
        frappe.throw("Unsupported catalog filter")
    if not reviewer and (status != "Published" or effective != "current"):
        _unavailable()
    if model is not None and (not isinstance(model, str) or len(model) > 140):
        frappe.throw("Model must be a string up to 140 characters")
    if not isinstance(query, str) or len(query) > 200:
        frappe.throw("Catalog query must be at most 200 characters")
    if isinstance(offset, bool) or isinstance(limit, bool) or not str(offset).isdigit() or not str(limit).isdigit():
        frappe.throw("Valid offset and limit required")
    offset, limit = int(offset), int(limit)
    if not 1 <= limit <= 100:
        frappe.throw("Limit must be from 1 to 100")
    filters = {"status": status}
    if model:
        filters["model"] = model
    if query:
        filters["title"] = ["like", "%" + query + "%"]
    now = now_datetime()
    if effective == "current":
        filters.update(effective_from=["<=", now], effective_until=[">", now])
    elif effective == "expired":
        filters["effective_until"] = ["<=", now]
    elif effective == "future":
        filters["effective_from"] = [">", now]
    rows = frappe.get_list("SHD Knowledge", filters=filters, fields=["name", "revision", "modified", "title", "model",
        "document_version", "status", "effective_from", "effective_until", "source_reference", "reviewed_by", "lesson_work_order", "owner"],
        order_by="effective_from desc, name desc", start=offset, page_length=limit + 1)
    timezone = get_system_timezone()
    zone = ZoneInfo(timezone)
    items = [{"source": _source(frappe._dict(doctype="SHD Knowledge", **r), zone), "title": r.title,
        "model": r.model, "document_version": r.document_version, "status": r.status,
        "effective_from": _timestamp(r.effective_from, zone).isoformat(),
        "effective_until": _timestamp(r.effective_until, zone).isoformat(), "source_reference": r.source_reference,
        "reviewed_by": r.reviewed_by, "author": r.owner, "lesson_work_order": r.lesson_work_order} for r in rows[:limit]]
    return {"contract_version": "1.0", "observed_at": datetime.now(UTC).isoformat(), "timezone": timezone,
            "data": {"items": items}, "page": {"offset": offset, "limit": limit, "has_more": len(rows) > limit}}
