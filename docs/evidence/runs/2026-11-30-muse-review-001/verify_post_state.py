"""Read-only controller checks of the exact documents returned by Muse."""
import json
from pathlib import Path
from datetime import datetime, timezone

import frappe


def main():
    site = "shd-test.final.localhost"
    frappe.init(site=site, sites_path=".")
    frappe.connect()
    frappe.set_user("Administrator")
    checks = []
    try:
        ret = frappe.get_doc("SHD Material Return", "8896ikrq62")
        stock = frappe.get_doc("Stock Entry", ret.stock_entry)
        checks.append({"id": "return", "success": ret.quantity == 1 and stock.docstatus == 1 and stock.purpose == "Material Transfer",
                       "source": [ret.name, stock.name]})
        review = frappe.get_doc("SHD Stock Review", "t6dr5oi04g")
        count = frappe.get_doc("Stock Reconciliation", "MAT-RECO-2026-00001")
        hold = frappe.get_doc("SHD Reservation", "la142fqb7t")
        actual = frappe.db.get_value("Bin", {"item_code": hold.item, "warehouse": hold.warehouse}, "actual_qty")
        checks.append({"id": "count_final", "success": review.status == "Resolved" and count.docstatus == 1 and hold.remaining_qty == 0 and actual == 1,
                       "actual": {"review": review.status, "docstatus": count.docstatus, "held": hold.remaining_qty, "stock": actual}})
        demand = frappe.get_doc("SHD Demand", "la23qerp63")
        from smart_helpdesk.procurement import allocated_quantity
        covered = allocated_quantity(demand)
        checks.append({"id": "supply_final", "success": demand.status == "Fulfilled" and covered == 5 and
                       frappe.db.get_value("Purchase Order", demand.purchase_order, "status") == "Closed",
                       "actual": {"status": demand.status, "allocated": str(covered), "original_po": demand.purchase_order}})
        old = frappe.get_doc("Sales Invoice", "ACC-SINV-2026-00003")
        invoice = frappe.get_doc("Sales Invoice", "ACC-SINV-2026-00004")
        checks.append({"id": "invoice_final", "success": old.docstatus == 0 and bool(old.custom_shd_abandoned) and
                       invoice.docstatus == 1 and invoice.outstanding_amount == 0 and not invoice.update_stock})
        payments = frappe.db.sql("""SELECT p.name,p.paid_amount,r.allocated_amount FROM `tabPayment Entry` p
            JOIN `tabPayment Entry Reference` r ON r.parent=p.name
            WHERE p.docstatus=1 AND r.reference_doctype='Sales Invoice' AND r.reference_name=%s""", invoice.name, as_dict=True)
        checks.append({"id": "payment_allocations", "success": sorted(float(r.allocated_amount) for r in payments) == [50, 70],
                       "actual": [{"name": r.name, "allocated": r.allocated_amount} for r in payments]})
        revenue = frappe.db.sql("""SELECT COALESCE(SUM(g.credit-g.debit),0) FROM `tabGL Entry` g
            JOIN `tabAccount` a ON a.name=g.account WHERE g.voucher_type='Sales Invoice' AND g.voucher_no=%s
            AND g.is_cancelled=0 AND a.root_type='Income'""", invoice.name)[0][0]
        sle = frappe.db.count("Stock Ledger Entry", {"voucher_type": "Sales Invoice", "voucher_no": invoice.name})
        checks.append({"id": "invoice_ledger", "success": float(revenue) == 120 and sle == 0,
                       "actual": {"revenue": str(revenue), "stock_ledger_rows": sle}})
        lesson = frappe.get_doc("SHD Knowledge", "lakcrb0vkb")
        checks.append({"id": "revocation_final", "success": lesson.status == "Revoked" and lesson.reviewed_by == "acc.manager@example.invalid"})
    finally:
        frappe.destroy()
    result = {"observed_at": datetime.now(timezone.utc).isoformat(), "site": site, "checks": checks,
              "success": all(c["success"] for c in checks),
              "limitations": ["Final persisted state only. Does not recreate skipped browser rejection, dual-role, lesson or lost-response cases."]}
    Path(__file__).with_name("native-post-state.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result))
    if not result["success"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
