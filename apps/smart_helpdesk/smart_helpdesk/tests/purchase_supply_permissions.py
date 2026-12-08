"""Real native regressions for the service-manager PO closure boundary."""
from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

import frappe

from smart_helpdesk.core import data
from smart_helpdesk.tests.integration import call
from smart_helpdesk.tests.receipt_permissions import ReceiptPermissions


class PurchaseSupplyPermissions(ReceiptPermissions):
    def persona(self, label, roles):
        frappe.set_user("Administrator")
        user = "closure-" + label + "-" + frappe.generate_hash(length=10) + "@example.invalid"
        frappe.get_doc({"doctype":"User", "email":user, "first_name":label,
            "send_welcome_email":0, "roles":[{"role":r} for r in roles]}).insert()
        for resource in ("Service", "Inventory"):
            call("register", record_type="SHD Access Grant", values={**self.case.scoped,
                "user":user, "resource_type":resource, "actions":"read,operate",
                "valid_until":str(self.case.future)})
        return user

    def payload(self):
        return dict(demand=self.demand, expected_revision=frappe.db.get_value("SHD Demand",self.demand,"revision"),
            purchase_order=self.po["purchase_order"], reason="Supplier will not replace rejected stock")

    def assert_no_native_po_access(self, user):
        self.assertEqual(user, frappe.session.user)
        po = frappe.get_doc("Purchase Order", self.po["purchase_order"])
        for permission in ("read","select","write","submit"):
            self.assertFalse(po.has_permission(permission), permission)

    def test_manager_profile_completes_replacement_without_native_po_rights(self):
        from smart_helpdesk.procurement import allocated_quantity, open_supply
        received = call("receive_purchase", **self.payload_for_receipt)
        call("return_rejected_purchase", purchase_receipt=received["purchase_receipt"],
            quantity="1",reason="Return rejected replacement")
        manager = self.persona("manager", ["AIS Service Manager","Stock Manager","Accounts User"])
        purchaser = self.persona("purchaser", ["AIS Purchasing","Purchase Manager","Stock User","Accounts User"])
        frappe.set_user(manager)
        self.assert_no_native_po_access(manager)
        payload = self.payload()
        session = frappe.local.session
        key = frappe.generate_hash(length=24)
        closed = call("close_purchase_supply", key=key, **payload)
        self.assertEqual(closed, call("close_purchase_supply",key=key,**payload))
        self.assertIs(session, frappe.local.session)
        self.assert_no_native_po_access(manager)
        self.assertEqual("Closed",frappe.db.get_value("Purchase Order",self.po["purchase_order"],"status"))
        self.assertEqual(0,open_supply(frappe.get_doc("SHD Demand",self.demand)))
        self.assertEqual(manager,data(frappe.db.get_value("SHD Demand",self.demand,"details"))["purchase_closed_by"])
        events = frappe.get_all("SHD Event",filters={"aggregate_id":self.demand,"event_type":"RemainingPurchaseClosed"},fields=["actor"])
        self.assertEqual([manager],[e.actor for e in events])
        self.assertEqual(1,frappe.db.count("SHD Command",{"actor":manager,"command_type":"close_purchase_supply"}))
        frappe.set_user(purchaser)
        demand = frappe.get_doc("SHD Demand",self.demand)
        extra = call("prepare_supplementary_purchase",demand=self.demand,expected_revision=demand.revision,
            supplier=self.supplier,rate="100",delivery_date=str(self.case.future.date()),reason="One replacement")
        self.assertEqual(1,frappe.db.get_value("Purchase Order Item",{"parent":extra["purchase_order"]},"qty"))
        with self.assertRaises(frappe.PermissionError):
            call("approve_supplementary_purchase",supply=extra["name"],expected_revision=extra["revision"],
                binding_hash=extra["binding_hash"],reason="Maker must not approve")
        frappe.set_user(manager)
        approved = call("approve_supplementary_purchase",supply=extra["name"],expected_revision=extra["revision"],
            binding_hash=extra["binding_hash"],reason="Independent service manager approval")
        self.assertEqual(manager,frappe.db.get_value("SHD Demand Supply",extra["name"],"approved_by"))
        frappe.set_user(self.keeper)
        done = call("receive_purchase",demand=self.demand,purchase_order=approved["purchase_order"],accepted_quantity="1")
        self.assertEqual("Fulfilled",done["status"])
        self.assertEqual(Decimal(6),allocated_quantity(frappe.get_doc("SHD Demand",self.demand)))

    def setUp(self):
        super().setUp()
        # The base fixture stores receive arguments as self.payload; reserve the
        # name for the closure payload helper instead.
        self.payload_for_receipt = self.__dict__.pop("payload")

    def test_only_service_manager_role_can_close_with_shd_scope(self):
        manager = self.persona("minimal",["AIS Service Manager"])
        frappe.set_user(manager)
        self.assertFalse(set(frappe.get_roles()) & {"Stock User","Stock Manager","Purchase User","Purchase Manager","Accounts User"})
        self.assert_no_native_po_access(manager)
        result = call("close_purchase_supply",**self.payload())
        self.assertEqual("Closed",result["purchase_status"])
        self.assert_no_native_po_access(manager)
        self.assertEqual(manager,frappe.db.get_value("SHD Event",{"aggregate_id":self.demand,"event_type":"RemainingPurchaseClosed"},"actor"))

    def test_scope_actor_state_and_binding_fail_closed(self):
        manager = self.persona("negative",["AIS Service Manager"])
        frappe.set_user(manager)
        payload = self.payload()
        with self.assertRaisesRegex(frappe.ValidationError,"STALE_VERSION"):
            call("close_purchase_supply",**{**payload,"expected_revision":payload["expected_revision"]-1})
        with self.assertRaisesRegex(frappe.ValidationError,"justification"):
            call("close_purchase_supply",**{**payload,"reason":"  "})
        grants = frappe.get_all("SHD Access Grant",filters={"user":manager},fields=["name","resource_type"])
        for grant in grants:
            with self.subTest(revoked=grant.resource_type):
                frappe.db.set_value("SHD Access Grant",grant.name,"status","Revoked")
                try:
                    with self.assertRaises(frappe.PermissionError):
                        call("close_purchase_supply",**payload)
                finally:
                    frappe.db.set_value("SHD Access Grant",grant.name,"status","Active")
        inventory = next(g.name for g in grants if g.resource_type=="Inventory")
        for field,value in (("warehouse",self.reject),("valid_until",str(self.case.past)),("customer","Unrelated synthetic customer")):
            before = frappe.db.get_value("SHD Access Grant",inventory,field)
            frappe.db.set_value("SHD Access Grant",inventory,field,value)
            try:
                with self.subTest(grant=field),self.assertRaises(frappe.PermissionError):
                    call("close_purchase_supply",**payload)
            finally:
                frappe.db.set_value("SHD Access Grant",inventory,field,before)
        po = self.po["purchase_order"]
        for field,value in (("docstatus",0),("status","Closed"),("company","Unrelated synthetic company"),("custom_shd_demand","another-demand")):
            before = frappe.db.get_value("Purchase Order",po,field)
            frappe.db.set_value("Purchase Order",po,field,value)
            try:
                with self.subTest(po=field),self.assertRaisesRegex(frappe.ValidationError,"Open submitted purchase"):
                    call("close_purchase_supply",**payload)
            finally:
                frappe.db.set_value("Purchase Order",po,field,before)
        row = frappe.db.get_value("Purchase Order Item",{"parent":po},"name")
        for field,value in (("warehouse",self.reject),("item_code","another-item")):
            before = frappe.db.get_value("Purchase Order Item",row,field)
            frappe.db.set_value("Purchase Order Item",row,field,value)
            try:
                with self.subTest(row=field),self.assertRaisesRegex(frappe.ValidationError,"match the demand"):
                    call("close_purchase_supply",**payload)
            finally:
                frappe.db.set_value("Purchase Order Item",row,field,before)
        purchaser = self.persona("wrongrole",["AIS Purchasing","Purchase Manager"])
        frappe.set_user(purchaser)
        with self.assertRaisesRegex(frappe.PermissionError,"Role does not permit"):
            call("close_purchase_supply",**payload)
        self.assertNotEqual("Closed",frappe.db.get_value("Purchase Order",po,"status"))
        self.assertEqual(0,frappe.db.count("SHD Event",{"aggregate_id":self.demand,"event_type":"RemainingPurchaseClosed"}))

    def test_native_status_and_domain_audit_rollback_together(self):
        manager = self.persona("rollback",["AIS Service Manager"])
        frappe.set_user(manager)
        before = frappe.db.get_value("Purchase Order",self.po["purchase_order"],"status")
        payload = self.payload()
        with patch("smart_helpdesk.procurement.change",side_effect=RuntimeError("after native update")):
            with self.assertRaisesRegex(RuntimeError,"after native update"):
                call("close_purchase_supply",**payload)
        self.assertEqual(manager,frappe.session.user)
        self.assertEqual(before,frappe.db.get_value("Purchase Order",self.po["purchase_order"],"status"))
        self.assertEqual(payload["expected_revision"],frappe.db.get_value("SHD Demand",self.demand,"revision"))
        self.assertEqual(0,frappe.db.count("SHD Command",{"actor":manager,"command_type":"close_purchase_supply"}))
