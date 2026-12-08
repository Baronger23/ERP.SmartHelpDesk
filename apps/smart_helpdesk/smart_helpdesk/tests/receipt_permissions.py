"""Native service receipt regressions with a keeper who cannot read Account."""
import unittest
from decimal import Decimal
from unittest.mock import patch

import frappe

from smart_helpdesk.api import execute
from smart_helpdesk.tests.integration import BusinessIntegration, call


class ReceiptPermissions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        BusinessIntegration.setUpClass()

    def setUp(self):
        self.case = BusinessIntegration()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.addCleanup(frappe.set_user, "Administrator")
        case = self.case
        self.wo = case.work()
        self.keeper = "receipt-" + frappe.generate_hash(length=10) + "@example.invalid"
        frappe.get_doc({"doctype": "User", "email": self.keeper, "first_name": "Receipt keeper",
            "send_welcome_email": 0, "roles": [{"role": "AIS Warehouse Keeper"}, {"role": "Stock User"}]}).insert()
        for resource in ("Service", "Inventory"):
            call("register", record_type="SHD Access Grant", values={**case.scoped,
                "user": self.keeper, "resource_type": resource, "actions": "read,operate",
                "valid_until": str(case.future)})
        self.supplier = frappe.get_doc({"doctype": "Supplier", "supplier_name": "Receipt " + frappe.generate_hash(length=8),
            "supplier_group": "All Supplier Groups", "supplier_type": "Company"}).insert().name
        self.reject = frappe.get_doc({"doctype": "Warehouse", "warehouse_name": "Reject " + frappe.generate_hash(length=8),
            "company": case.company, "is_rejected_warehouse": 1}).insert().name
        # New savepoint-scoped fixture: opening usable 2, demand 6 => primary PO 4.
        self.demand = call("create_demand", work_order_id=self.wo.name, item=case.part,
            warehouse=case.warehouse, quantity="6", needed_at=str(case.future.date()))["name"]
        call("requisition", demand=self.demand)
        self.po = call("prepare_purchase_order", demand=self.demand, supplier=self.supplier,
            rate="100", delivery_date=str(case.future.date()))
        call("approve_purchase_order", demand=self.demand, binding_hash=self.po["binding_hash"], reason="Regression prerequisite")
        self.payload = dict(demand=self.demand, accepted_quantity="3", rejected_quantity="1", rejected_warehouse=self.reject)
        frappe.set_user(self.keeper)

    def test_minimal_keeper_receipt_replay_and_replacement(self):
        from erpnext.accounts.party import get_party_account
        from smart_helpdesk.procurement import allocated_quantity
        frappe.set_user("Administrator")
        account = get_party_account("Supplier", self.supplier, self.case.company)
        frappe.set_user(self.keeper)
        self.assertFalse(frappe.has_permission("Account", "read", account))
        self.assertFalse(frappe.has_permission("Account", "select", account))
        session = frappe.local.session
        session.sid = "regression-session-preserved"
        form = frappe.local.form_dict
        form.receipt_regression_marker = "preserve"
        key = frappe.generate_hash(length=24)
        received = execute("receive_purchase", self.payload, key)
        self.assertEqual(received, execute("receive_purchase", self.payload, key))
        self.assertIs(session, frappe.local.session)
        self.assertEqual("regression-session-preserved", session.sid)
        self.assertIs(form, frappe.local.form_dict)
        self.assertEqual("preserve", form.receipt_regression_marker)
        self.assertEqual(self.keeper, frappe.session.user)
        self.assertFalse(frappe.has_permission("Account", "read", account))
        pr = frappe.get_doc("Purchase Receipt", received["purchase_receipt"])
        self.assertEqual((1, "Administrator", "Administrator"), (pr.docstatus, pr.owner, pr.modified_by))
        self.assertEqual((3, 1), (pr.items[0].qty, pr.items[0].rejected_qty))
        self.assertEqual(1, frappe.db.count("Purchase Receipt", {"custom_shd_demand": self.demand}))
        self.assertEqual(Decimal(5), allocated_quantity(frappe.get_doc("SHD Demand", self.demand)))
        command = frappe.db.get_value("SHD Command", {"actor": self.keeper, "command_type": "receive_purchase"}, "actor")
        self.assertEqual(self.keeper, command)
        self.assertEqual(self.keeper, frappe.db.get_value("SHD Event", {
            "aggregate_id": self.demand, "event_type": "SupplyReceived"}, "actor"))
        ret = call("return_rejected_purchase", purchase_receipt=pr.name, quantity="1", reason="Rejected replacement regression")
        self.assertEqual(1, frappe.db.get_value("Purchase Receipt", ret["purchase_return"], "docstatus"))
        self.assertEqual(Decimal(5), allocated_quantity(frappe.get_doc("SHD Demand", self.demand)))
        frappe.set_user("Administrator")
        doc = frappe.get_doc("SHD Demand", self.demand)
        call("close_purchase_supply", demand=doc.name, expected_revision=doc.revision,
            purchase_order=self.po["purchase_order"], reason="No replacement on primary PO")
        doc.reload()
        extra = call("prepare_supplementary_purchase", demand=doc.name, expected_revision=doc.revision,
            supplier=self.supplier, rate="100", delivery_date=str(self.case.future.date()), reason="Replace one rejected")
        approved = call("approve_supplementary_purchase", supply=extra["name"], expected_revision=extra["revision"],
            binding_hash=extra["binding_hash"], reason="Independent native regression prerequisite")
        frappe.set_user(self.keeper)
        final = call("receive_purchase", demand=self.demand, purchase_order=approved["purchase_order"], accepted_quantity="1")
        self.assertEqual("Fulfilled", final["status"])
        self.assertEqual(Decimal(6), allocated_quantity(frappe.get_doc("SHD Demand", self.demand)))
        self.assertEqual(self.keeper, frappe.session.user)

    def test_role_scope_quarantine_and_po_binding_fail_closed(self):
        with self.assertRaisesRegex(frappe.ValidationError, "separate quarantine"):
            call("receive_purchase", **{**self.payload, "rejected_warehouse": self.case.warehouse})
        with patch("smart_helpdesk.inventory._post_checked_purchase_receipt") as mapper:
            frappe.db.set_value("Purchase Order Item", {"parent": self.po["purchase_order"]}, "warehouse", self.reject)
            with self.assertRaisesRegex(frappe.ValidationError, "match the demand"):
                call("receive_purchase", **self.payload)
            mapper.assert_not_called()
        frappe.set_user("Administrator")
        grants = frappe.get_all("SHD Access Grant", filters={"user": self.keeper}, pluck="name")
        for name in grants:
            frappe.db.set_value("SHD Access Grant", name, "status", "Revoked")
        frappe.set_user(self.keeper)
        with self.assertRaises(frappe.PermissionError):
            call("receive_purchase", **self.payload)
        frappe.set_user(self.case.tech)
        with self.assertRaisesRegex(frappe.PermissionError, "Role does not permit"):
            call("receive_purchase", **self.payload)
        self.assertEqual(0, frappe.db.count("Purchase Receipt", {"custom_shd_demand": self.demand}))

    def test_mapping_exception_restores_request_and_rolls_back_command(self):
        session, form = frappe.local.session, frappe.local.form_dict
        with patch("erpnext.buying.doctype.purchase_order.purchase_order.make_purchase_receipt", side_effect=RuntimeError("mapping failed")):
            with self.assertRaisesRegex(RuntimeError, "mapping failed"):
                call("receive_purchase", **self.payload)
        self.assertIs(session, frappe.local.session)
        self.assertIs(form, frappe.local.form_dict)
        self.assertEqual(self.keeper, frappe.session.user)
        self.assertEqual(0, frappe.db.count("Purchase Receipt", {"custom_shd_demand": self.demand}))
        self.assertEqual(0, frappe.db.count("SHD Command", {"actor": self.keeper, "command_type": "receive_purchase"}))
