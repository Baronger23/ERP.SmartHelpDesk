"""Independent read-only native ledger oracle after a browser workflow."""
import argparse
import json
from decimal import Decimal, ROUND_HALF_EVEN
from pathlib import Path
from workspace_common import WorkspaceClient, Evidence
p = argparse.ArgumentParser()
p.add_argument("--runtime", required=True)
p.add_argument("--evidence", required=True, type=Path)
p.add_argument("--tenant", required=True, choices=("alpha", "beta"))
p.add_argument("--work-order", required=True)
p.add_argument("--item", default="P4-PART")
p.add_argument("--quantity", default="3")
p.add_argument("--total", default="375000")
args = p.parse_args()
c = WorkspaceClient(args.runtime)
t = next(t for t in c.fixtures()["tenants"] if t["key"] == args.tenant)
e = Evidence(args.evidence, ["P4-native-ledger", "P4-T2", "M05", "M07"], "native-read-only",
             {"runtime": str(c.root), "tenant": t["site_key"], "work_order": args.work_order})
error = None
D = lambda value: Decimal(str(value or 0))
try:
    ledger = c.operator("ledgers", {"tenant": args.tenant, "work_order": args.work_order})
    def inspect(dt, fields, filters):
        return c.operator("inspect", {"tenant": args.tenant, "doctype": dt, "fields": fields, "filters": filters})
    uses = inspect("SHD Material Use", ["name", "work_order", "item", "quantity", "unit_cost", "stock_entry"],
                   {"work_order": args.work_order})
    charges = inspect("SHD Charge", ["name", "source_name", "source_type", "quantity", "rate", "cost", "status", "sales_invoice"],
                      {"work_order": args.work_order})
    invoices = inspect("Sales Invoice", ["name", "docstatus", "customer", "custom_shd_work_order", "grand_total",
                                        "outstanding_amount", "update_stock"], {"custom_shd_work_order": args.work_order})
    (args.evidence / "native-ledgers.json").write_text(json.dumps(
        {"ledger": ledger, "material_uses": uses, "charges": charges, "invoices": invoices},
        ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    e.check("consumed-quantity", sum(D(x["quantity"]) for x in uses if x["item"] == args.item) == D(args.quantity),
            "Exact consumed quantity from independent native rows", {"quantity": str(sum(D(x["quantity"]) for x in uses))})
    e.check("issue-source-uniqueness", len({x["stock_entry"] for x in uses}) == len(uses) and
            {x["stock_entry"] for x in uses} == set(ledger["stock_entries"]),
            "One native issue for each actual Material Use", {"material_uses": len(uses), "stock_entries": ledger["stock_entries"]})
    issues = ledger["stock_ledger"]
    e.check("native-stock-quantity", sum(D(x["actual_qty"]) for x in issues if x["item_code"] == args.item) == -D(args.quantity),
            "Native SLE accounts for exactly the consumed quantity", {"net_issue": str(sum(D(x["actual_qty"]) for x in issues))})
    by_voucher = {}
    for row in ledger["general_ledger"]:
        if row["is_cancelled"]:
            continue
        totals = by_voucher.setdefault(row["voucher_no"], [Decimal(0), Decimal(0)])
        totals[0] += D(row["debit"])
        totals[1] += D(row["credit"])
    e.check("native-vouchers-balanced", bool(by_voucher) and all(debit == credit for debit, credit in by_voucher.values()),
            "Every posted native voucher balances exactly", {k: [str(x) for x in v] for k, v in by_voucher.items()})
    e.check("invoice-submitted-no-second-stock-issue", len(invoices) == 1 and invoices[0]["docstatus"] == 1 and
            invoices[0]["update_stock"] == 0 and D(invoices[0]["grand_total"]) == D(args.total),
            "One submitted invoice for the expected total with update_stock=0", invoices)
    invoice = invoices[0]["name"]
    invoice_sle = inspect("Stock Ledger Entry", ["name", "voucher_no"], {"voucher_no": invoice})
    e.check("invoice-has-no-sle", not invoice_sle, "Invoice did not post a second stock movement", {"count": len(invoice_sle)})
    e.check("charges-linked-once", {x["source_name"] for x in charges if x["source_type"] == "Material"} ==
            {x["name"] for x in uses} and all(x["sales_invoice"] == invoice and x["status"] == "Allocated" for x in charges),
            "Each consumed source allocated to the single invoice exactly once", {"charges": len(charges), "invoice": invoice})
    e.check("payment-allocation-native", len(set(ledger["payments"])) == 1 and D(invoices[0]["outstanding_amount"]) == 0,
            "Submitted native Payment Entry settles the invoice", {"payments": ledger["payments"], "outstanding": invoices[0]["outstanding_amount"]})
    s = c.tenant_session(t, "accountant")
    response = s.post(t["url"]+"/api/method/smart_helpdesk.finance_queries.get_work_order_finance",
                      json={"work_order_id": args.work_order}, timeout=30)
    dto = response.json().get("message", {})
    (args.evidence / "finance-dto.json").write_text(json.dumps(dto, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    e.check("react-finance-native-parity", response.status_code == 200 and len(dto["data"]["invoices"]) == 1 and
            D(dto["data"]["invoices"][0]["paid_amount"]) == D(args.total) and
            D(dto["data"]["invoices"][0]["outstanding_amount"]) == 0,
            "IC-04 reports the same submitted invoice, payment and outstanding", dto)
    cost = sum(D(x["unit_cost"])*D(x["quantity"]) for x in uses)
    stock_value = -sum(D(x["stock_value_difference"]) for x in issues)
    # Monetary policy is the existing VND amount precision 0, Banker's rounding.
    e.check("material-cost-native-parity", cost.quantize(Decimal(1), rounding=ROUND_HALF_EVEN) ==
            stock_value.quantize(Decimal(1), rounding=ROUND_HALF_EVEN),
            "Source unit-cost quantities agree with native SLE at the selected VND amount precision",
            {"source_cost": str(cost), "native_stock_value": str(stock_value), "amount_precision": 0})
except Exception as exc:
    error = exc
finally:
    e.finish("workspace_ledger.py --tenant "+args.tenant+" --work-order "+args.work_order, error,
             ["Read-only verification after synthetic browser writes. Native payment is a local accounting entry, not a bank transfer or gateway charge. Cost comparison explicitly uses the pre-existing VND amount precision."])
print("DONE", e.data["overall_status"], flush=True)
raise SystemExit(int(error is not None))
