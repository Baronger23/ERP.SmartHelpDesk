"""Prepare only the server-side steps around manual portal browser checks."""
from datetime import timedelta

import frappe
from frappe.utils import now_datetime

from smart_helpdesk.tests import acceptance as acc


def prepare_estimate(request):
    if not frappe.local.site.startswith("shd-test."):
        raise RuntimeError("Dedicated test site required")
    acc.SITE_A = frappe.db.get_value("SHD Request", request, "site")
    acc.EQUIPMENT_A = frappe.db.get_value("SHD Request", request, "equipment")
    acc.call_as(acc.DISPATCH, "triage", request=request, priority="High", reason="Browser acceptance",
                owner=acc.DISPATCH, agreement=acc._agreement_id())
    incident = frappe.db.get_value("SHD Request", request, "incident")
    wo = acc.call_as(acc.DISPATCH, "create_work_order", origin_kind="INCIDENT", origin=incident,
                     scope_text="Browser portal repair")
    estimate = acc.call_as(acc.ACCOUNTING, "propose_estimate", work_order_id=wo["name"],
        lines=[{"item": acc.PART, "quantity": "1", "rate": "120"}], currency="VND",
        expires_at=str(now_datetime() + timedelta(days=1)))
    frappe.db.commit()
    return {"work_order": wo["name"], "estimate": estimate["name"]}


def restore(work_order):
    if not frappe.local.site.startswith("shd-test."):
        raise RuntimeError("Dedicated test site required")
    start, end = acc._window(now_datetime())
    acc.call_as(acc.DISPATCH, "assign", work_order_id=work_order, technician=acc.TECH,
                starts_at=str(start), ends_at=str(end), required_skill="compressor")
    visit = acc.call_as(acc.TECH, "start_visit", work_order_id=work_order, occurred_at=str(now_datetime()))
    acc.call_as(acc.TECH, "finish_visit", visit=visit["name"], outcome="Browser technical restoration",
                evidence={"note": "Synthetic demonstration"}, occurred_at=str(now_datetime()))
    result = acc.call_as(acc.TECH, "restore", work_order_id=work_order,
        criteria="Synthetic stability check", measurements={"pressure": "8 bar"}, occurred_at=str(now_datetime()))
    frappe.db.commit()
    return result
