"""Native inventory delivery regressions on an isolated site."""
import json
import unittest
from decimal import Decimal

import frappe

from smart_helpdesk.tests.integration import BusinessIntegration, call

EXAMPLES = {}


class InventoryDelivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        BusinessIntegration.setUpClass()

    def setUp(self):
        self.case = BusinessIntegration()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)

    def quarantine(self):
        return frappe.get_doc({"doctype": "Warehouse", "warehouse_name": "Delivery Reject",
                               "company": self.case.company, "is_rejected_warehouse": 1}).insert().name

    def test_quarantine_cannot_be_reserved_or_declared_even_by_administrator(self):
        wo = self.case.work()
        quarantine = self.quarantine()
        for command, payload in (
            ("reserve", {"item": self.case.part, "warehouse": quarantine, "quantity": "1",
                         "expires_at": str(self.case.future)}),
            ("declare_materials", {"requirements": [{"item": self.case.part, "warehouse": quarantine,
                                                      "quantity": "1"}]}),
        ):
            with self.subTest(command=command), self.assertRaisesRegex(frappe.ValidationError, "QUARANTINED_STOCK"):
                call(command, work_order_id=wo.name, **payload)
        self.assertFalse(frappe.db.exists("SHD Reservation", {"work_order": wo.name}))

    def test_reserved_transfer_cannot_create_hold_in_quarantine(self):
        wo = self.case.work()
        hold = call("reserve", work_order_id=wo.name, item=self.case.part, warehouse=self.case.warehouse,
                    quantity="1", expires_at=str(self.case.future))["name"]
        with self.assertRaisesRegex(frappe.ValidationError, "QUARANTINED_STOCK"):
            call("transfer_reserved", reservation=hold, target_warehouse=self.quarantine(), quantity="1")
        self.assertEqual(1, frappe.db.get_value("SHD Reservation", hold, "remaining_qty"))

    def test_native_issue_cannot_turn_rejected_stock_into_consumption(self):
        quarantine = self.quarantine()
        receipt = frappe.get_doc({"doctype": "Stock Entry", "stock_entry_type": "Material Receipt",
            "company": self.case.company, "items": [{"item_code": self.case.part, "qty": 1,
            "t_warehouse": quarantine, "basic_rate": 100}]}).insert()
        receipt.submit()
        issue = frappe.get_doc({"doctype": "Stock Entry", "stock_entry_type": "Material Issue",
            "company": self.case.company, "items": [{"item_code": self.case.part, "qty": 1,
            "s_warehouse": quarantine}]}).insert()
        with self.assertRaisesRegex(frappe.ValidationError, "QUARANTINED_STOCK"):
            issue.submit()
        self.assertEqual(1, frappe.db.get_value("Bin", {"item_code": self.case.part,
                                                     "warehouse": quarantine}, "actual_qty"))

    def test_elapsed_hold_stays_held_until_explicit_release_and_retry(self):
        wo = self.case.work()
        hold = call("reserve", work_order_id=wo.name, item=self.case.part, warehouse=self.case.warehouse,
                    quantity="1", expires_at=str(self.case.future))["name"]
        frappe.db.set_value("SHD Reservation", hold, "expires_at", self.case.past)
        values = dict(work_order_id=wo.name, item=self.case.part, warehouse=self.case.warehouse)
        before = call("available_stock", **values)
        self.assertEqual("1.0", before["held_qty"])
        first = call("release_reservation", key="delivery-expired-release", reservation=hold, reason="Expired, no longer needed")
        self.assertEqual(first, call("release_reservation", key="delivery-expired-release", reservation=hold,
                                     reason="Expired, no longer needed"))
        after = call("available_stock", **values)
        self.assertEqual(before["actual_qty"], after["actual_qty"])
        self.assertEqual("0", after["held_qty"])

    def test_custody_two_visits_unused_return_and_expired_hold(self):
        from datetime import timedelta
        from smart_helpdesk.materials import state
        case = self.case
        wo = case.work()
        call("declare_materials", work_order_id=wo.name,
             requirements=[{"item": case.part, "warehouse": case.warehouse, "quantity": "2"}])
        root = call("reserve", work_order_id=wo.name, item=case.part, warehouse=case.warehouse,
                    quantity="2", expires_at=str(case.future))["name"]
        van = frappe.get_doc({"doctype": "Warehouse", "warehouse_name": "Delivery Van", "company": case.company}).insert().name
        moved = call("transfer_reserved", reservation=root, target_warehouse=van, quantity="2")
        first = case.visit(wo)
        call("consume", reservation=moved["name"], visit=first, quantity="1")
        call("finish_visit", visit=first, outcome="Follow-up test needed", evidence={"note": "synthetic"},
             occurred_at=str(case.now - timedelta(hours=2)), completed=False)
        wo.reload()
        material = state(wo, case.now)[0]
        self.assertEqual((Decimal(1), Decimal(1), Decimal(0)),
                         (material["consumed_qty"], material["remaining_required_qty"], material["shortage_qty"]))
        second = call("start_visit", work_order_id=wo.name, occurred_at=str(case.now - timedelta(hours=1)))["name"]
        call("finish_visit", visit=second, outcome="Test passed", evidence={"note": "synthetic"},
             occurred_at=str(case.now - timedelta(minutes=20)))
        call("restore", work_order_id=wo.name, criteria="Test passed", measurements={"pressure": "8"},
             occurred_at=str(case.now - timedelta(minutes=10)))
        frappe.db.set_value("SHD Reservation", moved["name"], "expires_at", case.past)
        hold = frappe.get_doc("SHD Reservation", moved["name"])
        payload = dict(reservation=hold.name, expected_revision=hold.revision, target_warehouse=case.warehouse,
                       quantity="1", reason="Unused service material returned")
        returned = call("return_unused_material", key="delivery-return-one", **payload)
        self.assertEqual(returned, call("return_unused_material", key="delivery-return-one", **payload))
        self.assertEqual(1, frappe.db.get_value("Bin", {"item_code": case.part, "warehouse": case.warehouse}, "actual_qty"))
        self.assertEqual(0, frappe.db.get_value("Bin", {"item_code": case.part, "warehouse": van}, "actual_qty"))
        self.assertEqual(1, frappe.db.count("SHD Material Use", {"work_order": wo.name}))
        self.assertEqual(1, frappe.db.count("SHD Material Return", {"work_order": wo.name}))

    def test_rejected_purchase_keeps_shortage_and_supplement_closes_it(self):
        case = self.case
        issue = frappe.get_doc({"doctype": "Stock Entry", "stock_entry_type": "Material Issue",
            "company": case.company, "items": [{"item_code": case.part, "qty": 1, "s_warehouse": case.warehouse}]}).insert()
        issue.submit()
        wo = case.work()
        demand = call("create_demand", work_order_id=wo.name, item=case.part, warehouse=case.warehouse,
                      quantity="5", needed_at=str(case.future.date()))["name"]
        mr = call("requisition", demand=demand)
        self.assertEqual(4, frappe.db.get_value("Material Request Item", {"parent": mr["material_request"]}, "qty"))
        supplier = frappe.get_doc({"doctype": "Supplier", "supplier_name": "Delivery Supplier",
            "supplier_group": "All Supplier Groups", "supplier_type": "Company"}).insert().name
        po = call("prepare_purchase_order", demand=demand, supplier=supplier, rate="100", delivery_date=str(case.future.date()))
        call("approve_purchase_order", demand=demand, binding_hash=po["binding_hash"], reason="Synthetic manager approval")
        receipt = call("receive_purchase", demand=demand, accepted_quantity="3", rejected_quantity="1", rejected_warehouse=self.quarantine())
        from smart_helpdesk.procurement import allocated_quantity
        doc = frappe.get_doc("SHD Demand", demand)
        self.assertEqual(Decimal(4), allocated_quantity(doc))
        self.assertEqual("Partially fulfilled", receipt["status"])
        source_receipt = frappe.get_doc("Purchase Receipt", receipt["purchase_receipt"])
        returned = call("return_rejected_purchase", key="delivery-return-rejected-one",
            purchase_receipt=source_receipt.name, quantity="1", reason="Synthetic rejected unit returned")
        self.assertEqual(returned, call("return_rejected_purchase", key="delivery-return-rejected-one",
            purchase_receipt=source_receipt.name, quantity="1", reason="Synthetic rejected unit returned"))
        self.assertEqual(0, frappe.db.get_value("Bin", {"item_code": case.part,
            "warehouse": source_receipt.items[0].rejected_warehouse}, "actual_qty"))
        self.assertEqual(Decimal(4), allocated_quantity(doc))
        doc.reload()
        call("close_purchase_supply", demand=demand, expected_revision=doc.revision, purchase_order=po["purchase_order"],
             reason="Supplier cannot replace the returned rejected unit; buy replacement separately")
        doc.reload()
        extra = call("prepare_supplementary_purchase", demand=demand, expected_revision=doc.revision,
                     supplier=supplier, rate="100", delivery_date=str(case.future.date()), reason="One rejected unit")
        approved = call("approve_supplementary_purchase", supply=extra["name"], expected_revision=extra["revision"],
                        binding_hash=extra["binding_hash"], reason="Approved supplementary unit")
        received = call("receive_purchase", demand=demand, purchase_order=approved["purchase_order"], accepted_quantity="1")
        self.assertEqual("Fulfilled", received["status"])
        self.assertEqual(Decimal(5), allocated_quantity(frappe.get_doc("SHD Demand", demand)))
        self.assertEqual(po["purchase_order"], frappe.db.get_value("SHD Demand", demand, "purchase_order"))
        from smart_helpdesk.supply_queries import get_supply_status
        EXAMPLES["supply"] = get_supply_status(wo.name)

    def test_eta_stale_revision_and_unknown_history(self):
        case = self.case
        wo = case.work()
        created = call("create_demand", work_order_id=wo.name, item=case.part, warehouse=case.warehouse,
                       quantity="5", needed_at=str(case.future.date()))
        payload = dict(demand=created["name"], expected_revision=created["revision"], eta=str(case.future.date()), reason="Supplier update")
        changed = call("update_demand_eta", key="delivery-eta-one", **payload)
        self.assertEqual(changed, call("update_demand_eta", key="delivery-eta-one", **payload))
        with self.assertRaisesRegex(frappe.ValidationError, "STALE_VERSION"):
            call("update_demand_eta", **payload)
        from smart_helpdesk.procurement import allocated_quantity
        self.assertIsNone(allocated_quantity(frappe.get_doc("SHD Demand", created["name"])))


def run():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(InventoryDelivery)
    outcome = unittest.TextTestRunner(verbosity=2).run(suite)
    frappe.db.rollback()
    report = {"scope": "inventory_delivery", "tests": outcome.testsRun, "success": outcome.wasSuccessful(),
              "failures": len(outcome.failures), "errors": len(outcome.errors), "contract_examples": EXAMPLES}
    print(json.dumps(report))
    if not outcome.wasSuccessful():
        raise RuntimeError("Inventory delivery tests failed")
    return report
