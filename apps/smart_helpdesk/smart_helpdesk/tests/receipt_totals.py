"""Pure quantity regressions. No site initialization or business writes."""
import unittest
from decimal import Decimal

import frappe

from smart_helpdesk.supply_queries import _received_totals


class ReceiptTotals(unittest.TestCase):
    def totals(self, entries):
        receipts, rows = [], []
        for index, (is_return, qty, rejected, rejected_only) in enumerate(entries):
            name = str(index)
            receipts.append(frappe._dict(name=name,is_return=is_return))
            rows.append(frappe._dict(parent=name,qty=qty,rejected_qty=rejected,
                return_qty_from_rejected_warehouse=rejected_only))
        return _received_totals(receipts, rows)

    def test_rejected_return_and_replacement_keep_good_receipts(self):
        self.assertEqual((Decimal(4),Decimal(0)),self.totals([
            (0,3,1,0),(1,-1,0,1),(0,1,0,0)]))

    def test_partial_rejected_return_uses_decimal_quantity(self):
        self.assertEqual((Decimal(3),Decimal("0.5")),self.totals([
            (0,3,"0.75",0),(1,"-0.25",0,1)]))

    def test_ordinary_accepted_return_reduces_good_quantity(self):
        self.assertEqual((Decimal(2),Decimal(1)),self.totals([
            (0,3,1,0),(1,-1,0,0)]))

    def test_mixed_native_return_reduces_both_original_quantities(self):
        self.assertEqual((Decimal(2),Decimal("0.5")),self.totals([
            (0,3,1,0),(1,-1,"-0.5",0)]))

    def test_flag_on_non_return_does_not_reclassify_receipt(self):
        self.assertEqual((Decimal(3),Decimal(1)),self.totals([(0,3,1,1)]))

    def test_empty_history(self):
        self.assertEqual((Decimal(0),Decimal(0)),self.totals([]))
