"""Read-only display labels. Identifiers and business commands remain unchanged."""
import frappe
from frappe.utils import cint, getdate, add_days

from smart_helpdesk.security import permits


FIELDS = {
    "SHD Request": "subject", "SHD Incident": "subject", "SHD Work Order": "scope",
    "SHD Site": "title", "SHD Equipment": "equipment_code", "SHD Finding": "description",
    "SHD Agreement": "title", "SHD PM Plan": "equipment", "SHD PM Occurrence": "equipment",
    "SHD Visit": "sequence", "SHD KPI Snapshot": "period_start", "SHD Event": "event_type",
    "SHD Wait Interval": "reason",
}


def _read(doctype, name):
    if doctype not in FIELDS or not name:
        return None
    try:
        doc = frappe.get_doc(doctype, name)
        return doc if permits(doc, "read") else None
    except frappe.DoesNotExistError:
        return None


def _date(value):
    return getdate(value).strftime("%d/%m/%Y") if value else ""


def _label(doc):
    title = str(doc.get(FIELDS[doc.doctype]) or "")
    if doc.doctype == "SHD Equipment":
        title = " · ".join(filter(None, [doc.get("model"), doc.get("equipment_code")]))
    if doc.doctype in ("SHD PM Plan", "SHD PM Occurrence"):
        eq = _read("SHD Equipment", doc.get("equipment"))
        machine = (eq.equipment_code or eq.model) if eq else "thiết bị"
        title = (f"Bảo trì {machine} · {doc.interval_days} ngày/lần" if doc.doctype == "SHD PM Plan"
                 else f"Bảo trì {machine} · hạn gốc {_date(doc.due_original)}")
    if doc.doctype == "SHD Visit":
        title = f"Lượt {doc.get('sequence') or ''} · {_date(doc.get('started_at'))}"
    if doc.doctype == "SHD Work Order" and title.startswith("PM checklist "):
        title = "Bảo trì định kỳ"
        source = _read("SHD PM Occurrence", doc.get("origin"))
        if not source and doc.get("source"):
            # The work-source is only read after the parent work order is authorized.
            src = frappe.get_doc("SHD Work Source", doc.source)
            source = _read("SHD PM Occurrence", src.get("pm_occurrence")) if permits(src) else None
        if source:
            title = _label(source)
    if doc.doctype == "SHD KPI Snapshot":
        title = f"Báo cáo {_date(doc.period_start)}–{_date(add_days(doc.period_end, -1))}"
    return title or "Hồ sơ nguồn"


@frappe.whitelist(methods=["POST"])
def labels(records):
    """Only resolve requested, readable parents; names of their responsible people are contextual."""
    if frappe.session.user == "Guest":
        frappe.throw("Authentication required", frappe.PermissionError)
    records = frappe.parse_json(records) if isinstance(records, str) else records
    if not isinstance(records, list) or len(records) > 150:
        frappe.throw("At most 150 record references are allowed")
    result, people = {}, {}
    for ref in records:
        if not isinstance(ref, dict):
            frappe.throw("Invalid record reference")
        doctype, name = ref.get("doctype"), ref.get("name")
        if not isinstance(doctype, str) or not isinstance(name, str) or len(name) > 140:
            frappe.throw("Invalid record reference")
        doc = _read(doctype, name)
        key = f"{doctype}:{name}"
        if not doc:
            result[key] = None
            continue
        context = []
        for field, linked_type, label_field in (("equipment", "SHD Equipment", "equipment_code"),
                                                ("site", "SHD Site", "title")):
            linked = _read(linked_type, doc.get(field))
            if linked:
                context.append(linked.get(label_field) or "")
        result[key] = {"title": _label(doc), "context": " · ".join(filter(None, context))}
        # No arbitrary User lookup: full names only for people referenced by readable records.
        for field in ("technician", "service_owner", "approved_by", "actor"):
            user = doc.get(field)
            if user:
                people[user] = frappe.db.get_value("User", user, "full_name") or user
        if doc.doctype == "SHD Request" and doc.get("details"):
            details = frappe.parse_json(doc.details)
            closed_by = details.get("closed_by") if isinstance(details, dict) else None
            if closed_by:
                people[closed_by] = frappe.db.get_value("User", closed_by, "full_name") or closed_by
    return {"records": result, "people": people}


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def record_query(doctype, txt, searchfield, start, page_len, filters=None):
    """Frappe Link contract; search by a human field or the original exact identifier."""
    if doctype not in FIELDS:
        frappe.throw("Unsupported label type", frappe.PermissionError)
    filters = frappe.parse_json(filters) if isinstance(filters, str) else (filters or {})
    if not isinstance(filters, dict) or set(filters) - {"company", "customer", "site", "equipment", "status", "work_order"}:
        frappe.throw("Unsupported label filters")
    field = FIELDS[doctype]
    search_fields = ["name", field]
    if doctype == "SHD Equipment":
        search_fields += ["model", "serial_number"]
    rows = frappe.get_list(doctype, fields=["name"], filters=filters,
                           or_filters=[[f, "like", f"%{txt}%"] for f in search_fields],
                           limit_start=max(0, cint(start)), limit_page_length=min(30, max(1, cint(page_len))),
                           order_by="modified desc")
    result = []
    for row in rows:
        doc = _read(doctype, row.name)
        if doc:
            result.append([doc.name, _label(doc), doc.get("customer") or ""])
    return result


@frappe.whitelist(methods=["POST"])
def search(doctype, txt="", filters=None):
    return [{"value": row[0], "label": row[1], "description": row[2]}
            for row in record_query(doctype, txt, "name", 0, 30, filters)]
