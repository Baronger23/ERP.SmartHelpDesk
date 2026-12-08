"""IC-04: accountant projection, keeping native invoice/payment references."""
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import frappe
from frappe.utils import get_system_timezone

from smart_helpdesk.core import scope
from smart_helpdesk.security import permits
from smart_helpdesk.supply_queries import _decimal, _source, _unavailable, native_source, read_arguments, scoped_order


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
    for name in frappe.get_all("Sales Invoice", filters={"custom_shd_work_order": wo.name}, pluck="name"):
        doc = frappe.get_doc("Sales Invoice", name)
        if doc.company != wo.company or doc.customer != wo.customer or not doc.has_permission("read"):
            _unavailable()
        payments = []
        for ref in frappe.get_all("Payment Entry Reference", filters={"reference_doctype": "Sales Invoice", "reference_name": name}, fields=["parent"]):
            payment = frappe.get_doc("Payment Entry", ref.parent)
            if payment.docstatus != 1:
                continue
            if payment.company != wo.company or payment.party != wo.customer or not payment.has_permission("read"):
                _unavailable()
            if payment.name not in [p["name"] for p in payments]:
                payments.append(native_source(payment, zone))
        invoices.append({"source": native_source(doc, zone), "docstatus": doc.docstatus, "currency": doc.currency,
            "net_total": _decimal(doc.net_total), "grand_total": _decimal(doc.grand_total),
            "outstanding_amount": _decimal(doc.outstanding_amount), "abandoned": bool(doc.get("custom_shd_abandoned")),
            "payment_sources": payments})
    return {"contract_version": "1.0", "observed_at": datetime.now(UTC).isoformat(), "timezone": timezone,
            "data": {"work_order": _source(wo, zone), "currency": frappe.db.get_value("Company", wo.company, "default_currency"),
                     "charges": charges, "invoices": invoices}}
