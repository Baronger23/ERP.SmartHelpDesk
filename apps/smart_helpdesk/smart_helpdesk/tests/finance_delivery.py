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
            with self.assertRaises(frappe.PermissionError):
                get("SHD Estimate", frappe.db.get_value("SHD Work Order", wo.name, "estimate"))
            call("finish_visit", visit=visit, outcome="Synthetic repair complete", evidence={"test": "passed"},
                 occurred_at=str(case.now - timedelta(hours=1)))
            from smart_helpdesk.commercial import valid_approval
            with self.assertRaises(frappe.PermissionError):
                valid_approval(wo, operational=True)  # No command context may acquire the private gate.
            estimate_name = frappe.db.get_value("SHD Work Order", wo.name, "estimate")
            frappe.set_user("Administrator")
            frappe.db.set_value("SHD Estimate", estimate_name, "status", "Superseded")
            frappe.set_user(case.tech)
            with self.assertRaisesRegex(frappe.ValidationError, "STALE_APPROVAL"):
                call("restore", work_order_id=wo.name, criteria="Synthetic stale decision",
                     measurements=[{"metric": "training_check", "value": 1, "unit": "pass"}],
                     occurred_at=str(case.now - timedelta(minutes=50)))
            self.assertEqual("In progress", frappe.db.get_value("SHD Work Order", wo.name, "status"))
            frappe.set_user("Administrator")
            frappe.db.set_value("SHD Estimate", estimate_name, "status", "Approved")
            frappe.set_user(case.tech)
            call("restore", work_order_id=wo.name, criteria="Synthetic stable operation",
                 measurements=[{"metric": "training_check", "value": 1, "unit": "pass"}],
                 occurred_at=str(case.now - timedelta(minutes=50)))
            self.assertEqual("Technically complete", frappe.db.get_value("SHD Work Order", wo.name, "status"))
            with self.assertRaises(frappe.PermissionError):
                get_work_order_finance(wo.name)
        finally:
            frappe.set_user("Administrator")

    def linked_payment(self, invoice, *, submitted=True):
        from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry
        payment = get_payment_entry("Sales Invoice", invoice.name)
        payment.paid_amount = payment.received_amount = 50
        payment.paid_to = frappe.db.get_value("Account", {
            "company": self.case.company, "account_type": "Cash", "is_group": 0})
        for reference in payment.references:
            reference.allocated_amount = 50
        payment.reference_no = "SYNTHETIC-CANCEL-DEPENDENCY"
        payment.reference_date = self.case.now.date()
        payment.insert()
        if submitted:
            payment.submit()
        return payment

    def assert_payment_blocks_cancel(self, *, native_unlink, submitted=True):
        frappe.db.set_single_value("Accounts Settings", "unlink_payment_on_cancellation_of_invoice", native_unlink)
        _, invoice, charge = self.invoice()
        invoice.submit()
        payment = self.linked_payment(invoice, submitted=submitted)
        ledger_before = frappe.get_all("GL Entry", filters={"voucher_no": invoice.name},
            fields=["name", "is_cancelled", "debit", "credit"], order_by="name")
        with self.assertRaisesRegex(frappe.ValidationError, "PAYMENT_DEPENDENCY"):
            call("cancel_service_invoice", invoice=invoice.name, reason="Synthetic dependency denial")
        invoice.reload()
        payment.reload()
        self.assertEqual(1, invoice.docstatus)
        self.assertEqual(1 if submitted else 0, payment.docstatus)
        self.assertEqual(invoice.name, payment.references[0].reference_name)
        self.assertEqual(50, payment.references[0].allocated_amount)
        self.assertEqual("Allocated", frappe.db.get_value("SHD Charge", charge, "status"))
        self.assertEqual(invoice.name, frappe.db.get_value("SHD Charge", charge, "sales_invoice"))
        self.assertEqual(ledger_before, frappe.get_all("GL Entry", filters={"voucher_no": invoice.name},
            fields=["name", "is_cancelled", "debit", "credit"], order_by="name"))

    def test_cancel_blocks_payment_even_when_native_unlink_enabled(self):
        self.assert_payment_blocks_cancel(native_unlink=1)

    def test_cancel_blocks_payment_when_native_unlink_disabled(self):
        self.assert_payment_blocks_cancel(native_unlink=0)

    def test_cancel_blocks_linked_draft_payment(self):
        self.assert_payment_blocks_cancel(native_unlink=1, submitted=False)

    def test_cancel_without_payment_preserves_native_reversal_and_reopens_charge(self):
        _, invoice, charge = self.invoice()
        invoice.submit()
        key = "cancel-unpaid-" + frappe.generate_hash(length=16)
        response = call("cancel_service_invoice", key=key, invoice=invoice.name,
                        reason="Synthetic valid cancellation without payment")
        self.assertEqual(response, call("cancel_service_invoice", key=key, invoice=invoice.name,
                                      reason="Synthetic valid cancellation without payment"))
        invoice.reload()
        self.assertEqual(2, invoice.docstatus)
        self.assertEqual("Reconciled", frappe.db.get_value("SHD Charge", charge, "status"))
        self.assertFalse(frappe.db.get_value("SHD Charge", charge, "sales_invoice"))
        self.assertTrue(frappe.db.exists("GL Entry", {"voucher_no": invoice.name, "is_cancelled": 1}))
        self.assertFalse(frappe.db.exists("Stock Ledger Entry", {"voucher_no": invoice.name}))

    def test_cancel_blocks_linked_journal_entry(self):
        frappe.db.set_single_value("Accounts Settings", "unlink_payment_on_cancellation_of_invoice", 1)
        _, invoice, charge = self.invoice()
        invoice.submit()
        cash = frappe.db.get_value("Account", {
            "company": self.case.company, "account_type": "Cash", "is_group": 0})
        journal = frappe.get_doc({"doctype": "Journal Entry", "company": self.case.company,
            "posting_date": self.case.now.date(), "accounts": [
                {"account": cash, "debit_in_account_currency": 10},
                {"account": invoice.debit_to, "party_type": "Customer", "party": invoice.customer,
                 "credit_in_account_currency": 10, "reference_type": "Sales Invoice", "reference_name": invoice.name}]}).insert()
        with self.assertRaisesRegex(frappe.ValidationError, "PAYMENT_DEPENDENCY"):
            call("cancel_service_invoice", invoice=invoice.name, reason="Synthetic journal dependency")
        self.assertEqual(1, frappe.db.get_value("Sales Invoice", invoice.name, "docstatus"))
        self.assertTrue(frappe.db.exists("Journal Entry Account", {
            "parent": journal.name, "reference_type": "Sales Invoice", "reference_name": invoice.name}))
        self.assertEqual("Allocated", frappe.db.get_value("SHD Charge", charge, "status"))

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
