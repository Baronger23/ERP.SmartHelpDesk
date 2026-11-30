"""Real invoice recovery, operational approval gate and payment regressions."""
from datetime import timedelta
from decimal import Decimal
import json
import unittest

import frappe

from smart_helpdesk.tests.integration import BusinessIntegration, call

EXAMPLES = {}


class FinanceDelivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        BusinessIntegration.setUpClass()

    def setUp(self):
        self.case = BusinessIntegration()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)

    def estimate(self, wo):
        case = self.case
        estimate = call("propose_estimate", work_order_id=wo.name, currency="VND", expires_at=str(case.future),
            lines=[{"item": case.part, "quantity": "1", "rate": "120"}])
        doc = frappe.get_doc("SHD Estimate", estimate["name"])
        call("decide_estimate", estimate=doc.name, binding_hash=doc.binding_hash, approve=True, reason="Synthetic customer authority")

    def invoice(self):
        case = self.case
        wo = case.work()
        self.estimate(wo)
        visit = case.visit(wo)
        reservation = call("reserve", work_order_id=wo.name, item=case.part, warehouse=case.warehouse,
                           quantity="1", expires_at=str(case.future))["name"]
        used = call("consume", reservation=reservation, visit=visit, quantity="1")
        charge = call("reconcile_charge", source_type="Material", source_name=used["name"], item=case.part,
                      rate="120", billing_policy="Billable")
        call("finish_visit", visit=visit, outcome="Synthetic repair complete", evidence={"pressure": "8 bar"},
             occurred_at=str(case.now - timedelta(hours=1)))
        call("restore", work_order_id=wo.name, criteria="Stable", measurements={"pressure": "8 bar"},
             occurred_at=str(case.now - timedelta(minutes=50)))
        call("accept_work", work_order_id=wo.name, evidence="Customer witnessed", occurred_at=str(case.now - timedelta(minutes=40)))
        prepared = call("prepare_invoice", work_order_id=wo.name, selling_price_list="SHD Selling VND")
        return wo, frappe.get_doc("Sales Invoice", prepared["name"]), charge["name"]

    def test_abandon_then_reinvoice_and_replay_does_not_reopen_new_allocation(self):
        wo, invoice, charge = self.invoice()
        payload = dict(invoice=invoice.name, expected_modified=str(invoice.modified), reason="Recreate reviewed draft")
        first = call("abandon_draft_invoice", key="finance-abandon-one", **payload)
        next_invoice = call("prepare_invoice", work_order_id=wo.name, selling_price_list="SHD Selling VND")
        self.assertEqual(first, call("abandon_draft_invoice", key="finance-abandon-one", **payload))
        self.assertEqual(next_invoice["name"], frappe.db.get_value("SHD Charge", charge, "sales_invoice"))
        invoice.reload()
        self.assertTrue(invoice.custom_shd_abandoned)
        with self.assertRaisesRegex(frappe.ValidationError, "ABANDONED_DRAFT"):
            invoice.submit()
        with self.assertRaises(frappe.ValidationError):
            frappe.delete_doc("Sales Invoice", invoice.name)
        self.assertEqual(0, frappe.db.get_value("Sales Invoice", invoice.name, "docstatus"))

    def test_changed_draft_is_not_submitted_or_silently_reconciled(self):
        _, invoice, _ = self.invoice()
        invoice.items[0].rate = 121
        with self.assertRaises(frappe.ValidationError):
            invoice.save()
        invoice.reload()
        self.assertEqual(120, invoice.items[0].rate)

    def test_partial_then_full_native_payment_does_not_issue_stock_again(self):
        wo, invoice, _ = self.invoice()
        before = frappe.db.get_value("Bin", {"item_code": self.case.part, "warehouse": self.case.warehouse}, "actual_qty")
        invoice.submit()
        from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry
        for amount, outstanding in ((50, 70), (70, 0)):
            payment = get_payment_entry("Sales Invoice", invoice.name)
            payment.paid_amount = amount
            payment.received_amount = amount
            cash = frappe.db.get_value("Account", {"company": self.case.company, "account_type": "Cash", "is_group": 0})
            if cash:
                payment.paid_to = cash
            for ref in payment.references:
                ref.allocated_amount = amount
            payment.reference_no = "SHD-DELIVERY-PAYMENT"
            payment.reference_date = self.case.now.date()
            payment.insert()
            payment.submit()
            invoice.reload()
            self.assertEqual(Decimal(outstanding), Decimal(str(invoice.outstanding_amount)))
        self.assertEqual(before, frappe.db.get_value("Bin", {"item_code": self.case.part, "warehouse": self.case.warehouse}, "actual_qty"))
        from smart_helpdesk.finance_queries import get_work_order_finance
        EXAMPLES["finance"] = get_work_order_finance(wo.name)
        projection = EXAMPLES["finance"]["data"]
        self.assertEqual(2, len(projection["invoices"][0]["payment_sources"]))

    def test_technician_consumes_with_service_inventory_and_no_finance_grant(self):
        case = self.case
        wo = case.work()
        self.estimate(wo)
        visit = case.visit(wo)
        reservation = call("reserve", work_order_id=wo.name, item=case.part, warehouse=case.warehouse,
                           quantity="1", expires_at=str(case.future))["name"]
        user = frappe.get_doc("User", case.tech)
        user.add_roles("Stock User")
        for resource in ("Service", "Inventory"):
            values = {**case.scoped, "user": case.tech, "resource_type": resource, "actions": "read,operate"}
            if resource == "Inventory":
                values["warehouse"] = case.warehouse
            call("register", record_type="SHD Access Grant", values=values)
        frappe.set_user(case.tech)
        try:
            used = call("consume", reservation=reservation, visit=visit, quantity="1")
            from frappe.client import get
            self.assertIn(get("SHD Material Use", used["name"]).get("unit_cost"), (None, 0))
            with self.assertRaises(frappe.PermissionError):
                get("Stock Entry", used["stock_entry"])
            from smart_helpdesk.finance_queries import get_work_order_finance
            with self.assertRaises(frappe.PermissionError):
                get_work_order_finance(wo.name)
        finally:
            frappe.set_user("Administrator")

    def test_fractional_vnd_estimate_uses_bound_rounding_and_rejects_changed_profile(self):
        case = self.case
        wo = case.work()
        estimate = call("propose_estimate", work_order_id=wo.name, currency="VND", expires_at=str(case.future),
            lines=[{"item": case.part, "quantity": "1.5", "rate": "81"}])
        doc = frappe.get_doc("SHD Estimate", estimate["name"])
        self.assertEqual(122, doc.amount)  # 121.5 rounds to the even integer.
        call("decide_estimate", estimate=doc.name, binding_hash=doc.binding_hash, approve=True, reason="Synthetic fractional approval")
        wo.reload()
        from smart_helpdesk.commercial import valid_approval
        valid_approval(wo)
        frappe.db.set_single_value("System Settings", "rounding_method", "Commercial Rounding")
        with self.assertRaisesRegex(frappe.ValidationError, "MONEY_PROFILE_UNAVAILABLE|STALE_APPROVAL"):
            valid_approval(wo)

    def test_fractional_labor_native_invoice_matches_approved_vnd_total(self):
        case = self.case
        labor = "SHD-TEST-LABOR"
        frappe.db.set_value("Item", labor, "stock_uom", "Hour")
        wo = case.work()
        estimate = call("propose_estimate", work_order_id=wo.name, currency="VND", expires_at=str(case.future),
            lines=[{"item": labor, "quantity": "1.5", "rate": "81"}])
        doc = frappe.get_doc("SHD Estimate", estimate["name"])
        call("decide_estimate", estimate=doc.name, binding_hash=doc.binding_hash, approve=True, reason="Synthetic labor approval")
        visit = case.visit(wo)
        call("finish_visit", visit=visit, outcome="Synthetic labor done", evidence={"note": "test"}, occurred_at=str(case.now - timedelta(minutes=30)))
        time = call("log_time", visit=visit, hours="3", billable_hours="1.5", work_kind="Labor")
        call("reconcile_charge", source_type="Time", source_name=time["name"], item=labor, rate="81", billing_policy="Billable",
             labor_cost_rate="50", reason="Synthetic actual labor cost")
        call("restore", work_order_id=wo.name, criteria="Synthetic stable", measurements={"test": "passed"},
             occurred_at=str(case.now - timedelta(minutes=20)))
        call("accept_work", work_order_id=wo.name, evidence="Synthetic witnessed", occurred_at=str(case.now - timedelta(minutes=10)))
        invoice = call("prepare_invoice", work_order_id=wo.name, selling_price_list="SHD Selling VND")
        native = frappe.get_doc("Sales Invoice", invoice["name"])
        self.assertEqual(Decimal("1.5"), Decimal(str(native.items[0].qty)))
        self.assertEqual(122, native.grand_total)
        self.assertEqual(doc.amount, native.grand_total)
        charge = frappe.get_doc("SHD Charge", {"work_order": wo.name})
        self.assertEqual(150, charge.cost)  # Actual 3 hours, distinct from 1.5 billed.


def run():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(FinanceDelivery)
    outcome = unittest.TextTestRunner(verbosity=2).run(suite)
    frappe.db.rollback()
    report = {"scope": "finance_delivery", "tests": outcome.testsRun, "success": outcome.wasSuccessful(),
              "failures": len(outcome.failures), "errors": len(outcome.errors), "contract_examples": EXAMPLES}
    print(json.dumps(report))
    if not outcome.wasSuccessful():
        raise RuntimeError("Finance delivery tests failed")
    return report
