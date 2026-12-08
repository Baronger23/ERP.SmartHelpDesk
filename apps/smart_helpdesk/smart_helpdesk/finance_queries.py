"""IC-04: accountant projection, keeping native invoice/payment references."""
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from decimal import Decimal

import frappe
from frappe.utils import get_system_timezone

from smart_helpdesk.core import scope
from smart_helpdesk.security import permits
from smart_helpdesk.supply_queries import _decimal, _source, _unavailable, native_source, read_arguments, scoped_order


def payment_allocations(invoices):
    """Return submitted allocations for invoices already authorized by the caller."""
    if not invoices:
        return {}, set()
    by_name = {invoice.name: invoice for invoice in invoices}
    payments_by_invoice = {name: [] for name in by_name}
    restricted = set()
    refs = frappe.qb.get_query(
        "Payment Entry Reference", fields=["parent", "reference_name", "allocated_amount"],
        filters={"reference_doctype": "Sales Invoice", "reference_name": ["in", list(by_name)]},
        ignore_permissions=True,
    ).run(as_dict=True)
    if not refs:
        return payments_by_invoice, restricted
    submitted = set(frappe.get_all("Payment Entry", filters={
        "name": ["in", list({ref.parent for ref in refs})], "docstatus": 1,
    }, pluck="name"))
    if not submitted:
        return payments_by_invoice, restricted
    try:
        visible = {row.name: row for row in frappe.get_list("Payment Entry", filters={
            "name": ["in", list(submitted)],
        }, fields=["name", "company", "party", "modified"], limit_page_length=0)}
    except frappe.PermissionError:
        visible = {}
    for ref in refs:
        if ref.parent not in submitted:
            continue
        invoice = by_name[ref.reference_name]
        payment = visible.get(ref.parent)
        if not payment or payment.company != invoice.company or payment.party != invoice.customer:
            restricted.add(invoice.name)
            continue
        payments_by_invoice[invoice.name].append((payment, ref.allocated_amount))
    return payments_by_invoice, restricted


@frappe.whitelist(methods=["POST"])
def get_work_order_finance(work_order_id=None, **unexpected):
    read_arguments("smart_helpdesk.finance_queries.get_work_order_finance", unexpected, {"work_order_id"})
    wo = scoped_order(work_order_id, {"AIS Service Manager", "AIS Billing Accountant"})
    if not permits(frappe._dict(doctype="SHD Charge", **scope(wo), work_order=wo.name), "read"):
        _unavailable()
    timezone = get_system_timezone()
    zone = ZoneInfo(timezone)
    invoices, charges = [], []
    for row in frappe.get_list("SHD Charge", filters={"work_order": wo.name}, fields=["name"], limit_page_length=0):
        charge = frappe.get_doc("SHD Charge", row.name)
        invoice = None
        if charge.sales_invoice:
            native = frappe.get_doc("Sales Invoice", charge.sales_invoice)
            if native.company != wo.company or native.customer != wo.customer or native.custom_shd_work_order != wo.name or not native.has_permission("read"):
                _unavailable()
            invoice = native_source(native, zone)
        charges.append({"source": _source(charge, zone), "status": charge.status, "source_type": charge.source_type,
            "source_name": charge.source_name, "billing_policy": charge.billing_policy, "quantity": _decimal(charge.quantity),
            "rate": _decimal(charge.rate), "cost": _decimal(charge.cost) if charge.cost is not None else None,
            "invoice": invoice})
    native_invoices = [
        frappe.get_doc("Sales Invoice", name)
        for name in frappe.get_all("Sales Invoice", filters={"custom_shd_work_order": wo.name}, pluck="name")
    ]
    for doc in native_invoices:
        if doc.company != wo.company or doc.customer != wo.customer or not doc.has_permission("read"):
            _unavailable()
    allocations, restricted = payment_allocations(native_invoices)
    if restricted:
        _unavailable()
    for doc in native_invoices:
        payments = {payment.name: payment for payment, _ in allocations[doc.name]}
        paid = sum((Decimal(str(amount or 0)) for _, amount in allocations[doc.name]), Decimal(0))
        invoices.append({"source": native_source(doc, zone), "docstatus": doc.docstatus, "currency": doc.currency,
            "net_total": _decimal(doc.net_total), "grand_total": _decimal(doc.grand_total),
            "outstanding_amount": _decimal(doc.outstanding_amount), "abandoned": bool(doc.get("custom_shd_abandoned")),
            "payment_sources": [native_source(frappe.get_doc("Payment Entry", name), zone) for name in payments],
            "paid_amount": _decimal(paid)})
    return {"contract_version": "1.0", "observed_at": datetime.now(UTC).isoformat(), "timezone": timezone,
            "data": {"work_order": _source(wo, zone), "currency": frappe.db.get_value("Company", wo.company, "default_currency"),
                     "charges": charges, "invoices": invoices}}
