"""Customer projections adapted from saas/P3 to the single ERP app.

Only customer-facing submitted service invoice facts are exposed after Service
AND Finance scope checks. No native accounting permission or role is expanded.
"""
from decimal import Decimal

import frappe
from frappe.utils import getdate, now_datetime, today

from smart_helpdesk.core import data, read
from smart_helpdesk.portal_queries import _customer
from smart_helpdesk.query_contract import envelope, source, timestamp
from smart_helpdesk.security import permits, query_conditions


def _page(offset, limit):
    if type(offset) is not int or type(limit) is not int or not 0 <= offset <= 100000 or not 1 <= limit <= 50:
        frappe.throw("Invalid page range")


def _visible(doctype, name):
    if not isinstance(name, str) or not 1 <= len(name) <= 140:
        frappe.throw("Invalid resource ID")
    if not frappe.get_list(doctype, filters={"name": name}, pluck="name", limit_page_length=1):
        frappe.throw("Resource unavailable or outside your operational scope", frappe.PermissionError)
    return read(doctype, name)


def _list(doctype, fields, filters, offset, limit, order_by):
    _page(offset, limit)
    rows = frappe.get_list(doctype, fields=fields, filters=filters, order_by=order_by,
                           limit_start=offset, limit_page_length=limit + 1)
    return rows[:limit], {"offset": offset, "limit": limit, "has_more": len(rows) > limit}


def _site_titles(rows):
    names = {row.site for row in rows if row.get("site")}
    titles = {row.name: row.title for row in frappe.get_list("SHD Site", filters={"name": ["in", sorted(names)]},
              fields=["name", "title"], limit_page_length=len(names))} if names else {}
    for row in rows:
        row["site_title"] = titles.get(row.get("site"), "")
    return rows


@frappe.whitelist(methods=["POST"])
def profile():
    _customer(set())
    return envelope({"full_name": frappe.db.get_value("User", frappe.session.user, "full_name"),
        "subject_max_length": int(frappe.get_meta("SHD Request").get_field("subject").length or frappe.db.VARCHAR_LEN)})


@frappe.whitelist(methods=["POST"])
def requests(offset: int = 0, limit: int = 20, search: str = "", equipment: str = ""):
    _customer({"offset", "limit", "search", "equipment"})
    if len(search) > 140:
        frappe.throw("Search is too long")
    filters = {}
    if search.strip():
        filters["subject"] = ["like", "%" + search.strip() + "%"]
    if equipment:
        _visible("SHD Equipment", equipment)
        filters["equipment"] = equipment
    rows, page = _list("SHD Request", ["name", "subject", "status", "received_at", "site", "equipment"],
                       filters, offset, limit, "received_at desc, name desc")
    for row in rows:
        row.received_at = timestamp(row.received_at)
    return envelope({"items": _site_titles(rows)}, page)


@frappe.whitelist(methods=["POST"])
def agreements(offset: int = 0, limit: int = 20):
    _customer({"offset", "limit"})
    rows, page = _list("SHD Agreement", ["name", "title", "status", "valid_from", "valid_until", "service_type", "site"],
                       {"status": ["in", ["Active", "Revoked"]]}, offset, limit, "valid_until desc, name desc")
    for row in rows:
        row.effective = row.status == "Active" and row.valid_from <= now_datetime() < row.valid_until
        row.valid_from, row.valid_until = timestamp(row.valid_from), timestamp(row.valid_until)
    return envelope({"items": _site_titles(rows)}, page)


@frappe.whitelist(methods=["POST"])
def agreement_detail(agreement: str):
    _customer({"agreement"})
    doc = _visible("SHD Agreement", agreement)
    if doc.status not in ("Active", "Revoked"):
        frappe.throw("Resource unavailable or outside your operational scope", frappe.PermissionError)
    policy = data(doc.policy) or {}
    equipment = None
    if doc.equipment:
        candidate = frappe.get_doc("SHD Equipment", doc.equipment)
        if permits(candidate):
            equipment = {"name": candidate.name, "equipment_code": candidate.equipment_code}
    return envelope({"source": source(doc), "title": doc.title, "status": doc.status,
        "valid_from": timestamp(doc.valid_from), "valid_until": timestamp(doc.valid_until),
        "service_type": doc.service_type, "equipment": equipment,
        "site_title": _visible("SHD Site", doc.site).title if doc.site else "",
        "policy": {key: policy.get(key) for key in ("response_minutes", "restoration_minutes", "timezone", "calendar", "pause_policy")}})


@frappe.whitelist(methods=["POST"])
def equipment_list(offset: int = 0, limit: int = 20):
    _customer({"offset", "limit"})
    rows, page = _list("SHD Equipment", ["name", "equipment_code", "model", "serial_number", "criticality", "status", "site"],
                       {}, offset, limit, "equipment_code asc, name asc")
    return envelope({"items": _site_titles(rows)}, page)


@frappe.whitelist(methods=["POST"])
def equipment_detail(equipment: str):
    _customer({"equipment"})
    doc = _visible("SHD Equipment", equipment)
    return envelope({"source": source(doc), "equipment_code": doc.equipment_code, "model": doc.model,
        "serial_number": doc.serial_number, "criticality": doc.criticality, "status": doc.status,
        "site_title": _visible("SHD Site", doc.site).title})


def _invoice_scope():
    # Reuse grant predicates, including expiry and company/customer/site. The
    # Estimate resource is customer-readable Finance; Charge contains cost.
    service = query_conditions("SHD Work Order").replace("`tabSHD Work Order`", "w") or "1=1"
    finance = query_conditions("SHD Estimate").replace("`tabSHD Estimate`", "w") or "1=1"
    return ("i.docstatus=1 AND i.is_return=0 AND i.company=w.company AND i.customer=w.customer "
            f"AND ({service}) AND ({finance})")


INVOICE_FIELDS = "i.name,i.posting_date,i.due_date,i.currency,i.grand_total,i.rounded_total,i.disable_rounded_total,i.outstanding_amount,i.custom_shd_work_order,w.site"
INVOICE_FROM = "`tabSales Invoice` i JOIN `tabSHD Work Order` w ON w.name=i.custom_shd_work_order"


def _invoice_row(row):
    total = Decimal(str(row.grand_total if row.disable_rounded_total or not row.rounded_total else row.rounded_total))
    outstanding = Decimal(str(row.outstanding_amount))
    row["total"], row["outstanding_amount"] = str(total), str(outstanding)
    row["settled_amount"] = str(total - outstanding)
    row["payment_status"] = "Paid" if outstanding <= 0 else "Overdue" if row.due_date and getdate(row.due_date) < getdate(today()) else "Unpaid"
    if row.payment_status == "Unpaid" and outstanding < total:
        row["payment_status"] = "Partly paid"
    row["posting_date"], row["due_date"] = str(row.posting_date), str(row.due_date) if row.due_date else None
    for key in ("grand_total", "rounded_total", "disable_rounded_total"):
        row.pop(key, None)
    return row


def _balances():
    rows = frappe.db.sql(f"""SELECT i.currency,SUM(i.outstanding_amount) AS outstanding,
        SUM(CASE WHEN i.outstanding_amount>0 AND i.due_date<%s THEN i.outstanding_amount ELSE 0 END) AS overdue
        FROM {INVOICE_FROM} WHERE {_invoice_scope()} GROUP BY i.currency ORDER BY i.currency""", today(), as_dict=True)
    return [{"currency": r.currency, "outstanding": str(r.outstanding), "overdue": str(r.overdue)} for r in rows]


@frappe.whitelist(methods=["POST"])
def invoices(offset: int = 0, limit: int = 20):
    _customer({"offset", "limit"})
    _page(offset, limit)
    rows = frappe.db.sql(f"SELECT {INVOICE_FIELDS} FROM {INVOICE_FROM} WHERE {_invoice_scope()} "
        "ORDER BY i.posting_date DESC,i.name DESC LIMIT %s OFFSET %s", (limit + 1, offset), as_dict=True)
    return envelope({"items": _site_titles([_invoice_row(row) for row in rows[:limit]]), "balances": _balances()},
        {"offset": offset, "limit": limit, "has_more": len(rows) > limit})


@frappe.whitelist(methods=["POST"])
def invoice_detail(invoice: str):
    _customer({"invoice"})
    if not isinstance(invoice, str) or not 1 <= len(invoice) <= 140:
        frappe.throw("Invalid resource ID")
    rows = frappe.db.sql(f"SELECT {INVOICE_FIELDS} FROM {INVOICE_FROM} WHERE {_invoice_scope()} AND i.name=%s", invoice, as_dict=True)
    if not rows:
        frappe.throw("Resource unavailable or outside your operational scope", frappe.PermissionError)
    row = _site_titles([_invoice_row(rows[0])])[0]
    row["lines"] = frappe.get_all("Sales Invoice Item", filters={"parent": invoice, "parenttype": "Sales Invoice"},
        fields=["item_code", "item_name", "qty", "uom", "rate", "amount"], order_by="idx asc", limit_page_length=0)
    for line in row.lines:
        for key in ("qty", "rate", "amount"):
            line[key] = str(line[key])
    return envelope(row)


@frappe.whitelist(methods=["POST"])
def dashboard():
    _customer(set())
    counts = frappe.get_list("SHD Request", fields=["status", {"COUNT": "name", "as": "total"}], group_by="status", limit_page_length=50)
    equipment = frappe.get_list("SHD Equipment", fields=[{"COUNT": "name", "as": "total"}], limit_page_length=1)
    agreements = frappe.get_list("SHD Agreement", filters={"status": "Active", "valid_from": ["<=", now_datetime()],
        "valid_until": [">", now_datetime()]}, fields=[{"COUNT": "name", "as": "total"}], limit_page_length=1)
    recent = frappe.get_list("SHD Request", fields=["name", "subject", "status", "site", "received_at"],
                            order_by="received_at desc,name desc", limit_page_length=5)
    for row in recent:
        row.received_at = timestamp(row.received_at)
    return envelope({"counts": counts, "equipment": equipment[0].total if equipment else 0,
        "agreements": agreements[0].total if agreements else 0, "recent": _site_titles(recent), "balances": _balances()})
