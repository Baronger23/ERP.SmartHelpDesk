"""FP01 native regressions; unique synthetic fixtures, transaction rollback only."""
from datetime import timedelta
import unittest

import frappe
from frappe.utils import now_datetime

from smart_helpdesk.api import execute
from smart_helpdesk.core import command_context, create
from smart_helpdesk import security
from smart_helpdesk.customer_access import PORTAL, INTERNAL, validate_user


class CustomerAccessGrants(unittest.TestCase):
    def setUp(self):
        if not frappe.local.site.startswith("shd-test."):
            raise RuntimeError("Dedicated synthetic test site required")
        frappe.set_user("Administrator")
        self.addCleanup(self.cleanup)
        self.key = "fp01-" + frappe.generate_hash(length=12)
        self.users = []
        companies = frappe.get_all("Company", pluck="name", limit_page_length=2)
        if len(companies) < 2:
            raise RuntimeError("Two existing synthetic companies required; no bootstrap or migration")
        self.company, self.other_company = companies
        self.scopes = []
        for suffix in ("a", "b"):
            party = frappe.get_doc({"doctype": "Customer", "customer_name": self.key+suffix,
                "customer_type": "Company", "customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}),
                "territory": "All Territories"}).insert().name
            site = self.command("register", record_type="SHD Site", values={
                "company": self.company, "customer": party, "title": self.key+suffix})["name"]
            self.scopes.append(dict(company=self.company, customer=party, site=site))
        self.portal = self.user(PORTAL)
        self.staff = self.user("AIS Service Manager")
        self.requests = []
        with command_context(self.key):
            for scope in self.scopes:
                self.requests.append(create("SHD Request", {**scope, "subject": self.key,
                    "service_type": "Repair", "reported_at": now_datetime(),
                    "received_at": now_datetime()}, "Received"))

    def cleanup(self):
        frappe.set_user("Administrator")
        frappe.db.rollback()
        for user in self.users:
            frappe.clear_cache(user=user)

    def user(self, *roles):
        name = self.key + str(len(self.users)) + "@example.invalid"
        frappe.get_doc({"doctype": "User", "email": name, "first_name": "FP01 synthetic",
            "send_welcome_email": 0, "roles": [{"role": role} for role in roles]}).insert()
        self.users.append(name)
        return name

    def command(self, command, **payload):
        return execute(command, payload, frappe.generate_hash(length=24))

    def grant(self, user=None, **changes):
        values = dict(company=self.company, user=user or self.portal,
                      resource_type="All", actions="read,operate")
        values.update(changes)
        return self.command("register", record_type="SHD Access Grant", values=values)["name"]

    def legacy(self, user=None, **changes):
        # Simulate a historical invalid row without changing another user's grants.
        values = dict(name=frappe.generate_hash(length=20), company=self.company,
            user=user or self.portal, resource_type="All", actions="read,operate", status="Active")
        values.update(changes)
        columns = ",".join("`"+key+"`" for key in values)
        frappe.db.sql("INSERT INTO `tabSHD Access Grant` ("+columns+") VALUES ("+
                      ",".join(["%s"]*len(values))+")", tuple(values.values()))
        return values["name"]

    def visible(self, user):
        frappe.set_user(user)
        return set(frappe.get_list("SHD Request", filters={"name": ["in", [r.name for r in self.requests]]},
                                   pluck="name", limit_page_length=0))

    def test_register_rejects_customer_wildcard(self):
        with self.assertRaisesRegex(frappe.ValidationError, "CUSTOMER_GRANT_REQUIRES_CUSTOMER"):
            self.grant()
        self.assertFalse(frappe.db.exists("SHD Access Grant", {"user": self.portal}))

    def test_native_validation_covers_ignore_permissions_and_install(self):
        for flag in ("shd_command", "shd_install"):
            old = frappe.flags.get(flag)
            frappe.flags[flag] = self.key
            try:
                with self.assertRaisesRegex(frappe.ValidationError, "CUSTOMER_GRANT_REQUIRES_CUSTOMER"):
                    frappe.get_doc(dict(doctype="SHD Access Grant", company=self.company,
                        user=self.portal, resource_type="All", actions="read", status="Active")).insert(ignore_permissions=True)
            finally:
                frappe.flags[flag] = old

    def test_wrong_company_customer_relationship_rejected(self):
        with self.assertRaisesRegex(frappe.ValidationError, "CUSTOMER_GRANT_SCOPE_MISMATCH"):
            self.grant(company=self.other_company, customer=self.scopes[0]["customer"])

    def test_site_customer_mismatch_rejected(self):
        with self.assertRaises(frappe.ValidationError):
            self.grant(customer=self.scopes[0]["customer"], site=self.scopes[1]["site"])

    def test_foreign_warehouse_rejected(self):
        warehouse = frappe.db.get_value("Warehouse", {"company": self.other_company, "is_group": 0})
        self.assertTrue(warehouse)
        with self.assertRaisesRegex(frappe.ValidationError, "CUSTOMER_GRANT_SCOPE_MISMATCH"):
            self.grant(customer=self.scopes[0]["customer"], warehouse=warehouse)

    def test_valid_customer_grant_list_document_and_legacy_portal(self):
        self.grant(**self.scopes[0])
        self.assertEqual(self.visible(self.portal), {self.requests[0].name})
        self.assertTrue(frappe.has_permission("SHD Request", "read", self.requests[0]))
        self.assertFalse(frappe.has_permission("SHD Request", "read", self.requests[1]))
        from smart_helpdesk.portal_queries import list_requests, intake_catalog, get_request
        self.assertIn(self.requests[0].name, {r["name"] for r in list_requests()["data"]["items"]})
        self.assertEqual({s["name"] for s in intake_catalog()["data"]["sites"]}, {self.scopes[0]["site"]})
        with self.assertRaises(frappe.PermissionError):
            get_request(self.requests[1].name)

    def test_customer_without_site_stays_customer_scoped(self):
        self.grant(customer=self.scopes[0]["customer"])
        self.assertEqual(self.visible(self.portal), {self.requests[0].name})

    def test_legacy_wildcard_denied_by_list_doc_native_and_ai(self):
        self.legacy()
        self.assertEqual(self.visible(self.portal), set())
        self.assertFalse(security.permits(self.requests[1]))
        self.assertFalse(frappe.has_permission("SHD Request", "read", self.requests[1]))
        from smart_helpdesk.agent_tools import Context
        with self.assertRaises(frappe.PermissionError):
            Context({}).read("SHD Request", self.requests[1].name)
        from smart_helpdesk.native_security import _grant_sql
        self.assertEqual(_grant_sql("Service", "w", self.portal), "1=0")

    def test_react_customer_projection_uses_same_policy(self):
        from smart_helpdesk.portal_workspace import requests
        previous = frappe.conf.get("shd_react_portal")
        frappe.conf.shd_react_portal = True
        self.addCleanup(frappe.conf.update, {"shd_react_portal": previous})
        self.legacy()
        frappe.set_user(self.portal)
        self.assertEqual(requests()["data"]["items"], [])
        frappe.set_user("Administrator")
        self.grant(**self.scopes[0])
        frappe.set_user(self.portal)
        self.assertEqual({r["name"] for r in requests()["data"]["items"]}, {self.requests[0].name})

    def test_legacy_mismatched_site_and_customer_denied(self):
        self.legacy(customer=self.scopes[0]["customer"], site=self.scopes[1]["site"])
        self.assertEqual(self.visible(self.portal), set())

    def test_invalid_legacy_row_does_not_hide_valid_grant(self):
        self.legacy()
        self.grant(**self.scopes[0])
        self.assertEqual(self.visible(self.portal), {self.requests[0].name})

    def test_staff_company_wide_rights_preserved(self):
        self.grant(user=self.staff)
        self.assertEqual(self.visible(self.staff), {r.name for r in self.requests})
        self.assertTrue(all(security.permits(r, "operate") for r in self.requests))
        self.assertFalse(security.permits(frappe._dict(doctype="SHD Request", company=self.other_company)))
        from smart_helpdesk.native_security import _grant_sql
        self.assertNotEqual(_grant_sql("Finance", "w", self.staff), "1=0")

    def test_internal_role_combinations_remain_supported(self):
        user = self.user("AIS Dispatcher", "AIS Warehouse Keeper", "Stock User")
        self.grant(user=user)
        self.assertEqual(self.visible(user), {r.name for r in self.requests})

    def test_manager_can_issue_scoped_grants_dispatcher_cannot(self):
        self.grant(user=self.staff)
        dispatcher = self.user("AIS Dispatcher")
        self.grant(user=dispatcher)
        frappe.set_user(dispatcher)
        with self.assertRaises(frappe.PermissionError):
            self.grant(**self.scopes[0])
        frappe.set_user(self.staff)
        self.assertTrue(self.grant(**self.scopes[0]))

    def test_native_service_invoice_scope_and_native_roles_both_apply(self):
        from smart_helpdesk.native_security import has_permission
        with command_context(self.key):
            origin = create("SHD Work Source", {**self.scopes[0], "origin_kind": "SERVICE_REQUEST",
                "request": self.requests[0].name}, "Active")
            wo = create("SHD Work Order", {**self.scopes[0], "source": origin.name,
                "package_key": "MAIN", "scope": "FP01 synthetic"}, "Draft")
        invoice = frappe.get_doc(dict(doctype="Sales Invoice", company=self.company,
            customer=self.scopes[0]["customer"], custom_shd_work_order=wo.name))
        self.legacy()
        self.assertFalse(has_permission(invoice, user=self.portal, permission_type="read"))
        self.grant(**self.scopes[0])
        # Finance still requires an internal manager/accountant role.
        self.assertFalse(has_permission(invoice, user=self.portal, permission_type="read"))
        accountant = self.user("AIS Billing Accountant", "Accounts User")
        self.grant(user=accountant)
        self.assertTrue(has_permission(invoice, user=accountant, permission_type="read"))
        self.assertTrue(frappe.has_permission("Sales Invoice", "read", invoice, user=accountant))
        invoice.company = self.other_company
        self.assertFalse(frappe.has_permission("Sales Invoice", "read", invoice, user=accountant))

    def test_readonly_and_resource_limits_not_broadened(self):
        self.grant(**self.scopes[0], resource_type="Service", actions="read")
        frappe.set_user(self.portal)
        self.assertTrue(security.permits(self.requests[0]))
        self.assertFalse(security.permits(self.requests[0], "operate"))
        self.assertFalse(security.permits(frappe._dict(doctype="SHD Material Use", **self.scopes[0])))

    def test_private_file_parent_acl_tracks_customer_scope(self):
        from frappe.core.doctype.file.file import has_permission
        self.legacy()
        file = frappe.get_doc(dict(doctype="File", is_private=1, owner="Administrator",
            file_url="/private/files/"+self.key+".txt", attached_to_doctype="SHD Request",
            attached_to_name=self.requests[1].name))
        self.assertFalse(has_permission(file, user=self.portal, ptype="read"))
        self.grant(**self.scopes[0])
        file.attached_to_name = self.requests[0].name
        self.assertTrue(has_permission(file, user=self.portal, ptype="read"))

    def test_technician_assignment_still_enforced(self):
        tech = self.user("AIS Field Technician")
        self.grant(user=tech)
        frappe.set_user(tech)
        wo = frappe._dict(doctype="SHD Work Order", name="fp01-unassigned", **self.scopes[0])
        self.assertFalse(security.permits(wo))
        self.assertIn(".technician=", security.query_conditions("SHD Work Order"))

    def test_role_transition_invalidates_existing_wildcard(self):
        user = self.user("Stock User")
        self.grant(user=user)
        doc = frappe.get_doc("User", user)
        doc.append("roles", {"role": PORTAL})
        doc.save()
        frappe.clear_cache(user=user)
        self.assertEqual(self.visible(user), set())

    def test_conflicting_roles_rejected_and_legacy_conflict_denied(self):
        with self.assertRaisesRegex(frappe.ValidationError, "CUSTOMER_STAFF_ROLE_CONFLICT"):
            validate_user(frappe._dict(roles=[frappe._dict(role=r) for r in (PORTAL, *INTERNAL)]))
        self.grant(**self.scopes[0])
        # Corrupt only the new synthetic fixture to model a legacy role combination.
        frappe.get_doc({"doctype": "Has Role", "parent": self.portal, "parenttype": "User",
            "parentfield": "roles", "role": "AIS Service Manager"}).db_insert()
        frappe.clear_cache(user=self.portal)
        self.assertEqual(self.visible(self.portal), set())

    def test_revoked_and_expired_grants_denied(self):
        self.legacy(**self.scopes[0], valid_until=now_datetime()-timedelta(seconds=1))
        self.legacy(**self.scopes[0], status="Revoked")
        self.assertEqual(self.visible(self.portal), set())

    def test_invalid_legacy_grant_can_be_revoked(self):
        name = self.legacy()
        self.command("revoke", record_type="SHD Access Grant", name=name, reason="FP01 synthetic revocation")
        self.assertEqual(frappe.db.get_value("SHD Access Grant", name, "status"), "Revoked")

    def test_invalid_legacy_reactivation_rejected(self):
        name = self.legacy(status="Revoked")
        doc = frappe.get_doc("SHD Access Grant", name)
        doc.status = "Active"
        with command_context(self.key), self.assertRaisesRegex(frappe.ValidationError, "CUSTOMER_GRANT_REQUIRES_CUSTOMER"):
            doc.save(ignore_permissions=True)

    def test_audit_is_readonly_and_restricted_to_administrator(self):
        from smart_helpdesk.customer_access import audit
        name = self.legacy()
        before = frappe.db.get_value("SHD Access Grant", name, ["status", "customer", "modified"])
        report = audit()
        self.assertTrue(report["read_only"])
        self.assertTrue(any(r["grant"] == name and r["issue"] == "CUSTOMER_GRANT_REQUIRES_CUSTOMER"
                            for r in report["incompatible_grants"]))
        self.assertEqual(before, frappe.db.get_value("SHD Access Grant", name, ["status", "customer", "modified"]))
        frappe.set_user(self.portal)
        with self.assertRaises(frappe.PermissionError):
            audit()

    def test_customer_cannot_issue_grants_or_write_generic_records(self):
        self.grant(**self.scopes[0])
        frappe.set_user(self.portal)
        with self.assertRaises(frappe.PermissionError):
            self.grant(user=self.portal, **self.scopes[1])
        with self.assertRaises(frappe.PermissionError):
            frappe.get_doc(dict(doctype="SHD Access Grant", user=self.portal, resource_type="All",
                actions="read", status="Active", **self.scopes[0])).insert()
