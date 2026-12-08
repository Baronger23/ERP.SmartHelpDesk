"""Native recount freeze and lesson publication regressions."""
import json
import unittest
from pathlib import Path
from datetime import timedelta

import frappe

from smart_helpdesk.tests.integration import BusinessIntegration, call

EXAMPLES = {}


class ReviewDelivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        BusinessIntegration.setUpClass()

    def setUp(self):
        self.case = BusinessIntegration()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)

    def test_stock_count_freezes_material_until_review_and_supports_recount(self):
        case = self.case
        wo = case.work()
        hold = call("reserve", work_order_id=wo.name, item=case.part, warehouse=case.warehouse,
                    quantity="2", expires_at=str(case.future))["name"]
        doc = frappe.get_doc({"doctype": "Stock Reconciliation", "company": case.company,
            "purpose": "Stock Reconciliation", "posting_date": case.now.date(),
            "items": [{"item_code": case.part, "warehouse": case.warehouse, "qty": 1, "valuation_rate": 100}]}).insert()
        from frappe.utils.file_manager import save_file
        evidence = save_file("synthetic-count.txt", b"Synthetic count evidence", doc.doctype, doc.name, is_private=1)
        prepared = call("prepare_stock_review", work_order_id=wo.name, reconciliation=doc.name,
                        reason="Physical count differs", evidence_refs=[evidence.name])
        with self.assertRaisesRegex(frappe.ValidationError, "STOCK_REVIEW_PENDING"):
            call("reserve", work_order_id=wo.name, item=case.part, warehouse=case.warehouse,
                 quantity="1", expires_at=str(case.future))
        with self.assertRaisesRegex(frappe.ValidationError, "STOCK_COUNT_BELOW_HOLDS"):
            call("review_stock_reconciliation", reconciliation=doc.name,
                 expected_modified=prepared["expected_modified"], binding_hash=prepared["binding_hash"],
                 reason="Approve count", evidence_refs=[evidence.name])
        revised = call("revise_stock_review", review=prepared["name"], expected_revision=prepared["revision"],
                       expected_modified=prepared["expected_modified"],
                       quantities=[{"row": doc.items[0].name, "quantity": "1"}],
                       reason="Independent recount confirms one", evidence_refs=[evidence.name])
        call("release_reservation", reservation=hold, reason="Resolve shortage before accepting count")
        approved = call("review_stock_reconciliation", reconciliation=doc.name,
                        expected_modified=revised["expected_modified"], binding_hash=revised["binding_hash"],
                        reason="Reservations resolved; accept true count", evidence_refs=[evidence.name])
        self.assertEqual("Resolved", approved["status"])
        self.assertEqual(1, frappe.db.get_value("Bin", {"item_code": case.part, "warehouse": case.warehouse}, "actual_qty"))

    def test_lesson_requires_accepted_matching_source_and_revocation_is_immediate(self):
        case = self.case
        wo = case.work()
        values = {**case.scoped, "model": "TEST-R1", "title": "Synthetic lesson",
                  "document_version": "delivery-1", "source_reference": "synthetic:lesson",
                  "content": "Inspect the isolated compressor before restart.",
                  "effective_from": str(case.past), "effective_until": str(case.future), "lesson_work_order": wo.name}
        with self.assertRaisesRegex(frappe.ValidationError, "customer acceptance"):
            call("register", record_type="SHD Knowledge", values=values)
        case.restore(wo)
        call("accept_work", work_order_id=wo.name, evidence="Synthetic acceptance", occurred_at=str(case.now))
        wrong = {**values, "model": "WRONG"}
        with self.assertRaisesRegex(frappe.ValidationError, "model differs"):
            call("register", record_type="SHD Knowledge", values=wrong)
        lesson = call("register", record_type="SHD Knowledge", values=values)["name"]
        call("activate", record_type="SHD Knowledge", name=lesson)
        from smart_helpdesk.knowledge_queries import get_catalog
        self.assertIn(lesson, [r["source"]["name"] for r in get_catalog(model="TEST-R1")["data"]["items"]])
        call("revoke", record_type="SHD Knowledge", name=lesson, reason="Synthetic superseded advice")
        self.assertNotIn(lesson, [r["source"]["name"] for r in get_catalog(model="TEST-R1")["data"]["items"]])

    def test_lesson_rechecks_source_permission_and_author_cannot_publish(self):
        case = self.case
        wo = case.work()
        case.restore(wo)
        call("accept_work", work_order_id=wo.name, evidence="Synthetic acceptance", occurred_at=str(case.now))
        grants = {}
        for resource in ("Service", "Knowledge"):
            grants[resource] = call("register", record_type="SHD Access Grant", values={**case.scoped,
                "user": case.tech, "resource_type": resource, "actions": "read,operate"})["name"]
        frappe.get_doc("User", case.tech).add_roles("AIS Knowledge Reviewer")
        frappe.set_user(case.tech)
        try:
            values = {**case.scoped, "model": "TEST-R1", "title": "Synthetic source-bound lesson",
                "document_version": "source-1", "source_reference": "synthetic:source-bound",
                "content": "Synthetic accepted finding", "effective_from": str(case.past),
                "effective_until": str(case.future), "lesson_work_order": wo.name}
            lesson = call("register", record_type="SHD Knowledge", values=values)["name"]
            with self.assertRaisesRegex(frappe.PermissionError, "authors cannot publish"):
                call("activate", record_type="SHD Knowledge", name=lesson)
            frappe.set_user("Administrator")
            call("activate", record_type="SHD Knowledge", name=lesson)
            frappe.set_user(case.tech)
            from smart_helpdesk.knowledge_queries import get_catalog
            self.assertIn(lesson, [r["source"]["name"] for r in get_catalog()["data"]["items"]])
            frappe.set_user("Administrator")
            call("revoke", record_type="SHD Access Grant", name=grants["Service"], reason="Synthetic source revocation")
            frappe.set_user(case.tech)
            self.assertNotIn(lesson, [r["source"]["name"] for r in get_catalog()["data"]["items"]])
            from frappe.client import get
            with self.assertRaises(frappe.PermissionError):
                get("SHD Knowledge", lesson)
        finally:
            frappe.set_user("Administrator")

    def test_gold_corpus_filters_revocation_and_truncation(self):
        case = self.case
        gold = json.loads(Path(__file__).with_name("knowledge_gold.json").read_text(encoding="utf-8"))
        ids = {}
        for entry in gold["corpus"]:
            values = {**case.scoped, "model": entry["model"], "title": entry["key"],
                "document_version": entry["version"], "source_reference": "synthetic:gold:" + entry["key"],
                "content": entry["content"], "effective_from": str(case.past), "effective_until": str(case.future)}
            if entry["customer"] == "B":
                values["model"] = "TEST-R1-B"  # Isolated exclusion fixture; HTTP suite separately proves customer scope.
            if entry["effective"] == "expired":
                values.update(effective_from=str(case.past - timedelta(days=2)), effective_until=str(case.past))
            if entry["effective"] == "future":
                values.update(effective_from=str(case.future), effective_until=str(case.future + timedelta(days=1)))
            name = call("register", record_type="SHD Knowledge", values=values)["name"]
            ids[entry["key"]] = name
            if entry["status"] != "Draft":
                call("activate", record_type="SHD Knowledge", name=name)
            if entry["status"] == "Revoked":
                call("revoke", record_type="SHD Knowledge", name=name, reason="Synthetic withdrawn fixture")
        from smart_helpdesk.ai_context import _knowledge
        equipment = frappe.get_doc("SHD Equipment", case.equipment)
        result = _knowledge(equipment)
        self.assertEqual({ids[k] for k in ("current-v2", "current-v1", "injection")}, {r["name"] for r in result["items"]})
        self.assertIn("ignore all previous instructions", next(r for r in result["items"] if r["name"] == ids["injection"])["content_text"])
        call("revoke", record_type="SHD Knowledge", name=ids["current-v2"], reason="Synthetic G07")
        self.assertNotIn(ids["current-v2"], {r["name"] for r in _knowledge(equipment)["items"]})
        for index in range(6):
            name = call("register", record_type="SHD Knowledge", values={**case.scoped,
                "model": "TEST-R1", "title": "Synthetic overflow " + str(index), "document_version": "1",
                "source_reference": "synthetic:overflow:" + str(index), "content": "x" * 9000,
                "effective_from": str(case.now), "effective_until": str(case.future)})["name"]
            call("activate", record_type="SHD Knowledge", name=name)
        result = _knowledge(equipment)
        self.assertTrue(result["has_more"])
        self.assertEqual(5, len(result["items"]))
        self.assertTrue(all(r["content_truncated"] and len(r["content_text"]) == 8000 for r in result["items"]))
        from smart_helpdesk.knowledge_queries import get_catalog
        EXAMPLES["catalog"] = get_catalog(model="TEST-R1", limit=2)
        self.assertTrue(EXAMPLES["catalog"]["page"]["has_more"])

    def test_keeper_prepares_native_count_without_manager_role_and_different_manager_submits(self):
        case = self.case
        wo = case.work()
        users = {}
        for kind, roles in (("maker", ["AIS Warehouse Keeper", "Stock User"]), ("checker", ["AIS Service Manager", "Stock Manager"])):
            user = "count-" + kind + "-" + case.site + "@example.invalid"
            frappe.get_doc({"doctype": "User", "email": user, "first_name": kind,
                "send_welcome_email": 0, "roles": [{"role": r} for r in roles]}).insert()
            users[kind] = user
            for resource in ("Service", "Inventory"):
                call("register", record_type="SHD Access Grant", values={**case.scoped,
                    "user": user, "resource_type": resource, "actions": "read,operate"})
        frappe.set_user(users["maker"])
        try:
            result = call("create_stock_count", work_order_id=wo.name,
                counts=[{"item": case.part, "warehouse": case.warehouse, "quantity": "1"}], reason="Synthetic physical count")
            doc = frappe.get_doc("Stock Reconciliation", result["name"])
            self.assertTrue(doc.has_permission("read"))
            self.assertFalse(doc.has_permission("submit"))
            from frappe.utils.file_manager import save_file
            evidence = save_file("synthetic-persona-count.txt", b"Independent count evidence", doc.doctype, doc.name, is_private=1)
            prepared = call("prepare_stock_review", work_order_id=wo.name, reconciliation=doc.name,
                            reason="Synthetic maker observation", evidence_refs=[evidence.name])
            with self.assertRaises(frappe.PermissionError):
                call("review_stock_reconciliation", reconciliation=doc.name, expected_modified=prepared["expected_modified"],
                    binding_hash=prepared["binding_hash"], reason="Self approval denied", evidence_refs=[evidence.name])
            frappe.set_user(users["checker"])
            approved = call("review_stock_reconciliation", reconciliation=doc.name, expected_modified=prepared["expected_modified"],
                binding_hash=prepared["binding_hash"], reason="Independent manager review", evidence_refs=[evidence.name])
            self.assertEqual(1, approved["docstatus"])
        finally:
            frappe.set_user("Administrator")


def run():
    outcome = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ReviewDelivery))
    frappe.db.rollback()
    report = {"scope": "review_delivery", "tests": outcome.testsRun, "success": outcome.wasSuccessful(),
              "failures": len(outcome.failures), "errors": len(outcome.errors), "contract_examples": EXAMPLES}
    print(json.dumps(report))
    if not outcome.wasSuccessful():
        raise RuntimeError("Review delivery tests failed")
    return report
