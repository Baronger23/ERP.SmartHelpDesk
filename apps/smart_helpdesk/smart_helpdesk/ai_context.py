"""Permission-aware ERP context for the read-only US-42 assistant."""
from datetime import UTC, datetime

import frappe
from frappe.utils import now_datetime, strip_html
from pypika import Criterion

from smart_helpdesk.core import scope
from smart_helpdesk.security import roles

LIMIT = 5
KNOWLEDGE_TEXT_LIMIT = 8000
ORIGINS = (
    ("SHD Incident", "incident"),
    ("SHD Request", "request"),
    ("SHD PM Occurrence", "pm_occurrence"),
)


def _query(doctype, fields, filters, *, order_by=None, limit=None):
    return frappe.qb.get_query(
        doctype, fields=fields, filters=filters, order_by=order_by, limit=limit,
        ignore_permissions=False,
    )


def _recent(query, doctype):
    rows = query.run(as_dict=True)
    entries = [{"doctype": doctype, **row} for row in rows[:LIMIT]]
    return {"items": entries, "has_more": len(rows) > LIMIT}


def _history(equipment, *, pm_occurrence_id=None):
    equipment_scope = scope(equipment)
    origin_filters = {**equipment_scope, "equipment": equipment.name}
    source = frappe.qb.DocType("SHD Work Source")
    order = frappe.qb.DocType("SHD Work Order")
    fields = ["name", "revision", "status", "scope", "restored_at", "accepted_at"]
    sources = _query("SHD Work Source", ["name"], equipment_scope)
    repairs = []
    finding_filters = origin_filters.copy()
    if pm_occurrence_id:
        occurrence = _query("SHD PM Occurrence", ["name"], {**origin_filters, "name": pm_occurrence_id})
        sources = sources.where(source.pm_occurrence.isin(occurrence))
        finding_filters["pm_occurrence"] = pm_occurrence_id
    else:
        origins = {field: _query(doctype, ["name"], origin_filters) for doctype, field in ORIGINS}
        sources = sources.where(Criterion.any(source[field].isin(origin) for field, origin in origins.items()))
        repair_requests = _query("SHD Request", ["name"], {**origin_filters, "service_type": "Repair"})
        repair_sources = _query("SHD Work Source", ["name"], equipment_scope).where(
            source.incident.isin(origins["incident"]) | source.request.isin(repair_requests)
        )
        # Reserve a place for the most recent evidenced restoration in the equipment history.
        repairs = _query("SHD Work Order", fields, equipment_scope,
                         order_by="restored_at desc, name desc", limit=LIMIT + 1).where(
            order.source.isin(repair_sources) & order.restored_at.notnull()
        ).run(as_dict=True)
    recent = _recent(_query("SHD Work Order", fields, equipment_scope,
                            order_by="creation desc, name desc", limit=LIMIT + 1)
                     .where(order.source.isin(sources)), "SHD Work Order")
    first_repair = [{"doctype": "SHD Work Order", **repairs[0]}] if repairs else []
    by_name = {row["name"]: row for row in first_repair + recent["items"]}
    repair_ids = {row["name"] for row in repairs}
    history = {"items": list(by_name.values())[:LIMIT],
               "has_more": recent["has_more"] or len(by_name) > LIMIT or len(repairs) > LIMIT}
    for entry in history["items"]:
        entry["restored_repair"] = entry["name"] in repair_ids
        visits = _query(
            "SHD Visit", ["name", "revision", "status", "started_at", "ended_at", "outcome"],
            {**equipment_scope, "work_order": entry["name"]},
            order_by="ended_at desc, started_at desc, name desc" if entry["restored_repair"]
            else "started_at desc, name desc", limit=LIMIT + 1,
        )
        entry["visits"] = _recent(visits, "SHD Visit")

    findings = _query(
        "SHD Finding", ["name", "revision", "status", "description", "severity"],
        finding_filters,
        order_by="creation desc, name desc", limit=LIMIT + 1,
    )
    return {"work_orders": history, "findings": _recent(findings, "SHD Finding")}


def _knowledge(equipment):
    now = now_datetime()
    knowledge = frappe.qb.DocType("SHD Knowledge")
    published = _query(
        "SHD Knowledge",
        ["name", "revision", "title", "model", "document_version", "source_reference",
         "effective_from", "effective_until", "content"],
        {"company": equipment.company, "customer": equipment.customer, "model": equipment.model,
         "status": "Published", "effective_from": ["<=", now], "effective_until": [">", now]},
        order_by="effective_from desc, name desc", limit=LIMIT + 1,
    ).where(knowledge.site.isnull() | (knowledge.site == "") | (knowledge.site == equipment.site))
    catalog = _recent(published, "SHD Knowledge")
    for item in catalog["items"]:
        content = strip_html(item.pop("content") or "").strip()
        item["content_text"] = content[:KNOWLEDGE_TEXT_LIMIT]
        item["content_truncated"] = len(content) > KNOWLEDGE_TEXT_LIMIT
    return catalog


@frappe.whitelist(methods=["POST"])
def get_context(equipment_code: str, question: str):
    """Return a bounded evidence set for the signed-in field technician."""
    if frappe.session.user == "Administrator" or "AIS Field Technician" not in roles():
        frappe.throw("Field technician role required", frappe.PermissionError)
    if not isinstance(equipment_code, str) or not 1 <= len(equipment_code.strip()) <= 140:
        frappe.throw("Equipment code must contain 1–140 characters")
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 1000:
        frappe.throw("Question must contain 1–1000 characters")

    observed_at = datetime.now(UTC).isoformat()
    equipment_rows = _query(
        "SHD Equipment", ["name", "revision", "company", "customer", "site",
                          "equipment_code", "model", "serial_number"],
        {"equipment_code": equipment_code.strip(), "status": "Active"}, limit=1,
    ).run(as_dict=True)
    if not equipment_rows or not all(scope(equipment_rows[0]).values()):
        frappe.throw("Resource unavailable or outside your operational scope", frappe.PermissionError)
    equipment = equipment_rows[0]
    return {
        "contract_version": "1.0",
        "observed_at": observed_at,
        "question": question.strip(),
        "equipment": {"doctype": "SHD Equipment", **equipment},
        "history": _history(equipment),
        "knowledge": _knowledge(equipment),
    }
