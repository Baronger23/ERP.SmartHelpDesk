"""Offline provider tests; HTTP/MariaDB acceptance lives in tests/supply_queries.py."""
import importlib.util
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]


class Row(dict):
    __getattr__ = dict.get


class MaterialReadinessTests(unittest.TestCase):
    def setUp(self):
        # Load Windows tzdata before restoring the temporary module registry.
        self.zone = ZoneInfo("Asia/Ho_Chi_Minh")
        self.frappe = ModuleType("frappe")
        self.frappe.PermissionError = type("ScopeError", (Exception,), {})
        self.frappe.DoesNotExistError = type("MissingError", (Exception,), {})
        self.frappe.whitelist = lambda **kw: lambda fn: fn
        self.frappe._dict = Row
        self.frappe.session = SimpleNamespace(user="keeper")
        self.frappe.local = SimpleNamespace(form_dict={})

        def throw(message, kind=ValueError):
            raise kind(message)

        self.frappe.throw = throw
        self.wo = Row(doctype="SHD Work Order", name="WO-A", company="A", customer="Customer A",
                      site="Site A", revision=3, modified="2026-11-30 10:00:00",
                      material_requirements=[{"item": "PART", "warehouse": "Stores", "quantity": "2"}])
        self.frappe.get_doc = Mock(return_value=self.wo)
        self.actual = "3"
        self.held = "2"
        self.holds = [Row(name="H-1", revision=1, modified=None, status="Held", remaining_qty="1",
                          expires_at="2026-12-02 08:00:00")]
        self.warehouse = Row(company="A", is_group=0, disabled=0)

        def value(doctype, *args, **kwargs):
            return {"Warehouse": self.warehouse, "Bin": self.actual, "Item": "Nos"}[doctype]

        self.frappe.db = SimpleNamespace(get_value=Mock(side_effect=value),
                                         sql=Mock(side_effect=lambda *a: [(self.held,)]))
        self.frappe.get_all = Mock(side_effect=lambda *a, **k: self.holds)
        utils = ModuleType("frappe.utils")
        utils.get_system_timezone = lambda: "Asia/Ho_Chi_Minh"
        core = ModuleType("smart_helpdesk.core")
        core.data = lambda v: json.loads(v) if isinstance(v, str) else v
        core.scope = lambda v: {k: v[k] for k in ("company", "customer", "site")}
        security = ModuleType("smart_helpdesk.security")
        self.allowed_roles = {"AIS Warehouse Keeper"}
        security.roles = lambda: self.allowed_roles
        self.permits = security.permits = Mock(return_value=True)
        spec = importlib.util.spec_from_file_location(
            "provider_under_test", ROOT / "apps/smart_helpdesk/smart_helpdesk/supply_queries.py")
        self.provider = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"frappe": self.frappe, "frappe.utils": utils,
                                    "smart_helpdesk.core": core, "smart_helpdesk.security": security}):
            spec.loader.exec_module(self.provider)

    def read(self, **kwargs):
        return self.provider.get_material_readiness(**{
            "work_order_id": "WO-A", "needed_at": "2026-12-01T08:00:00+07:00", **kwargs})

    def test_shortage_counts_only_this_work_orders_usable_holds(self):
        result = self.read()
        item = result["data"]["items"][0]
        self.assertFalse(result["data"]["ready"])
        self.assertEqual(("3", "2", "1", "1", "1"), tuple(item[k] for k in (
            "actual_qty", "held_qty", "available_qty", "reserved_for_work_order_qty", "shortage_qty")))
        self.assertEqual("1.0", result["contract_version"])
        self.assertEqual("2026-11-30T10:00:00+07:00", result["data"]["work_order"]["modified"])
        self.assertEqual("WO-A", self.frappe.get_all.call_args.kwargs["filters"]["work_order"])
        self.assertNotIn("FOR UPDATE", self.frappe.db.sql.call_args.args[0])

    def test_expired_hold_remains_held_but_is_not_ready(self):
        self.holds[0].update(expires_at="2026-11-29 08:00:00", remaining_qty="2")
        item = self.read()["data"]["items"][0]
        self.assertEqual("2", item["held_qty"])
        self.assertEqual("1", item["available_qty"])
        self.assertEqual("0", item["reserved_for_work_order_qty"])
        self.assertEqual("2", item["shortage_qty"])
        self.assertFalse(item["reservations"][0]["usable_through_needed_at"])

    def test_expiry_equal_to_needed_is_not_usable(self):
        self.holds[0]["expires_at"] = "2026-12-01 08:00:00"
        self.assertFalse(self.read()["data"]["items"][0]["reservations"][0]["usable_through_needed_at"])

    def test_offsets_compare_the_same_instant(self):
        local = self.read()
        utc = self.read(needed_at="2026-12-01T01:00:00+00:00")
        self.assertEqual(local["data"]["items"], utc["data"]["items"])

    def test_closed_holds_do_not_count_even_with_future_expiry(self):
        for status in ("Released", "Transferred", "Consumed"):
            with self.subTest(status=status):
                self.holds[0].update(status=status, remaining_qty="5")
                self.assertEqual("0", self.read()["data"]["items"][0]["reserved_for_work_order_qty"])

    def test_partial_holds_and_decimal_quantities(self):
        self.wo["material_requirements"][0]["quantity"] = "0.3"
        self.holds[0].update(status="Partially consumed", remaining_qty="0.1")
        self.holds.append(Row(**{**self.holds[0], "name": "H-2", "remaining_qty": "0.2"}))
        result = self.read()["data"]
        self.assertTrue(result["ready"])
        self.assertEqual("0.3", result["items"][0]["reserved_for_work_order_qty"])
        self.assertEqual("0", result["items"][0]["shortage_qty"])

    def test_empty_requirements_ready_without_stock_queries(self):
        self.wo["material_requirements"] = "[]"
        result = self.read()["data"]
        self.assertTrue(result["ready"])
        self.assertEqual([], result["items"])
        self.frappe.db.get_value.assert_not_called()
        self.frappe.db.sql.assert_not_called()

    def test_missing_bin_is_zero(self):
        self.actual = None
        self.held = "0"
        self.assertEqual("0", self.read()["data"]["items"][0]["actual_qty"])

    def test_one_hidden_warehouse_denies_entire_read_before_stock(self):
        self.wo["material_requirements"].append({"item": "PART", "warehouse": "Secret", "quantity": "1"})
        self.permits.side_effect = lambda doc, action: doc.get("warehouse") != "Secret"
        with self.assertRaisesRegex(self.frappe.PermissionError, "RESOURCE_UNAVAILABLE"):
            self.read()
        self.frappe.get_all.assert_not_called()
        self.frappe.db.sql.assert_not_called()
        self.assertTrue(all(call.args[1] == "read" for call in self.permits.call_args_list))

    def test_unknown_work_order_and_forbidden_have_same_error(self):
        for missing in (False, True):
            with self.subTest(missing=missing):
                self.permits.return_value = False
                self.frappe.get_doc.side_effect = self.frappe.DoesNotExistError if missing else None
                with self.assertRaisesRegex(self.frappe.PermissionError, "^RESOURCE_UNAVAILABLE$"):
                    self.read()

    def test_inactive_group_or_wrong_company_warehouse_denied(self):
        for update in ({"disabled": 1}, {"is_group": 1}, {"company": "B"}):
            with self.subTest(update=update):
                self.warehouse = Row(company="A", is_group=0, disabled=0)
                self.warehouse.update(update)
                with self.assertRaises(self.frappe.PermissionError):
                    self.read()

    def test_role_and_guest_gate(self):
        self.allowed_roles = {"AIS Customer Portal"}
        with self.assertRaises(self.frappe.PermissionError):
            self.read()
        self.frappe.session.user = "Guest"
        self.allowed_roles = {"AIS Dispatcher"}
        with self.assertRaises(self.frappe.PermissionError):
            self.read()
        self.frappe.get_doc.assert_not_called()

    def test_invalid_and_naive_timestamps(self):
        for needed in (None, "", "2026-12-01", "2026-12-01T08:00:00", "bad", {}, 1,
                       "2026-W49-2T08:00:00+07:00", "2026-12-01T08+07:00"):
            with self.subTest(needed=needed), self.assertRaises(ValueError):
                self.read(needed_at=needed)

    def test_unknown_arguments_rejected_including_dispatcher_filtered_fields(self):
        with self.assertRaises(ValueError):
            self.read(customer="B")
        self.frappe.local.form_dict = {"ignore_permissions": True}
        with self.assertRaises(ValueError):
            self.read()
        self.frappe.local.form_dict = {"cmd": self.provider.METHOD}
        self.read(cmd=self.provider.METHOD)


if __name__ == "__main__":
    unittest.main()
