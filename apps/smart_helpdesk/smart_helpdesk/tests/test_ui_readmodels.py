"""Pure comparison regressions; no site init or database writes."""
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from smart_helpdesk.ui_readmodels import compare_estimates, estimate_lines, history_order


class TestUIReadModels(unittest.TestCase):
    def quote(self, **changes):
        return {"currency": "VND", "amount": "100000", "expires_at": "2026-12-14", "lines": [
            {"item": "G25", "quantity": "1", "rate": "100000"}], **changes}

    def test_exact_quantity_rate_total_and_expiry(self):
        new = self.quote(amount="120000", expires_at="2026-12-15", lines=[{"item": "G25", "quantity": "2", "rate": "60000"}])
        result = compare_estimates(self.quote(), new)
        self.assertEqual(result["amount_delta"], "20000")
        self.assertEqual(result["lines"][0]["new_quantity"], "2")
        self.assertEqual(result["lines"][0]["new_rate"], "60000")
        self.assertTrue(result["expiry_changed"])

    def test_no_subtraction_between_currencies(self):
        result = compare_estimates(self.quote(), self.quote(currency="USD"))
        self.assertIsNone(result["amount_delta"])
        self.assertTrue(result["currency_changed"])

    def test_added_and_removed_not_zeroed(self):
        result = compare_estimates(self.quote(), self.quote(lines=[{"item": "B", "quantity": "1", "rate": "100000"}]))
        self.assertEqual({row["change"] for row in result["lines"]}, {"added", "removed"})
        self.assertIsNone(next(row for row in result["lines"] if row["change"] == "added")["old_quantity"])

    def test_invalid_or_duplicate_lines_are_unavailable(self):
        for lines in [None, [], "broken", [{"item": "A", "quantity": "NaN", "rate": "1"}],
                      [{"item": "A", "quantity": "0", "rate": "1"}],
                      [{"item": "A", "quantity": "1", "rate": "1"}, {"item": "A", "quantity": "1", "rate": "1"}]]:
            with self.subTest(lines=lines):
                self.assertIsNone(estimate_lines(self.quote(lines=lines)))
                self.assertFalse(compare_estimates(self.quote(), self.quote(lines=lines))["available"])

    def test_decimal_delta_is_not_binary_float(self):
        self.assertEqual(compare_estimates(self.quote(amount="0.1"), self.quote(amount="0.3"))["amount_delta"], "0.2")

    def test_receipt_event_uses_own_po_not_primary(self):
        doc = SimpleNamespace(name='DEMAND', company='C', item='A')
        receipt = SimpleNamespace(company='C', custom_shd_demand='DEMAND', items=[SimpleNamespace(item_code='A', purchase_order='SUPPLEMENT')])
        with patch('smart_helpdesk.ui_readmodels.frappe') as framework:
            framework.db.exists.return_value = True
            framework.get_doc.return_value = receipt
            self.assertEqual(history_order(doc, 'SupplyReceived', {'purchase_order':'PRIMARY'}, {'last_receipt':'PR'}), 'SUPPLEMENT')
            self.assertIsNone(history_order(doc, 'SupplyReceived', {'purchase_order':'PRIMARY'}, {}))
            receipt.custom_shd_demand = 'OTHER'
            self.assertIsNone(history_order(doc, 'SupplyReceived', {'purchase_order':'PRIMARY'}, {'last_receipt':'PR'}))

    def test_same_version_is_explicitly_no_change(self):
        result = compare_estimates(self.quote(), self.quote())
        self.assertTrue(result["available"])
        self.assertEqual(result["lines"], [])
        self.assertEqual(result["amount_delta"], "0")


if __name__ == "__main__":
    unittest.main()
