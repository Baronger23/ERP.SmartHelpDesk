"""Read-only verification after the learner completed the synthetic repair flow."""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import frappe

out = Path(__file__).resolve().parent
root = out.parents[3]
sys.path.insert(0, str(root / 'scripts/tests'))
from evidence import code_reference

started = datetime.now(timezone.utc).isoformat()
frappe.init(site='shd-test.final.localhost', sites_path='.')
frappe.connect()
try:
    req = frappe.get_doc('SHD Request', 'lrm5vku72r')
    wo = frappe.get_doc('SHD Work Order', 'q5segem5qj')
    invoice = frappe.get_doc('Sales Invoice', 'ACC-SINV-2026-00005')
    payments = frappe.db.sql('''SELECT p.name,r.allocated_amount FROM `tabPayment Entry` p
        JOIN `tabPayment Entry Reference` r ON p.name=r.parent WHERE p.docstatus=1
        AND r.reference_doctype=%s AND r.reference_name=%s ORDER BY p.creation''',
        ('Sales Invoice', invoice.name), as_dict=True)
    revenue = frappe.db.sql('''SELECT COALESCE(SUM(g.credit-g.debit),0) FROM `tabGL Entry` g
        JOIN `tabAccount` a ON a.name=g.account WHERE g.voucher_type=%s AND g.voucher_no=%s
        AND g.is_cancelled=0 AND a.root_type=%s''', ('Sales Invoice', invoice.name, 'Income'))[0][0]
    hold = frappe.get_doc('SHD Reservation', '37c8sc2vnn')
    uses = frappe.get_all('SHD Material Use', filters={'work_order': wo.name}, fields=['name', 'quantity', 'stock_entry'])
    charges = frappe.get_all('SHD Charge', filters={'work_order': wo.name}, fields=['name', 'status', 'sales_invoice', 'quantity', 'rate'])
    bin_qty = frappe.db.get_value('Bin', {'item_code': 'ACC-PART', 'warehouse': 'Learn c9dc1b Stores - SAC'}, 'actual_qty')
    sle_count = frappe.db.count('Stock Ledger Entry', {'voucher_type': 'Sales Invoice', 'voucher_no': invoice.name})
    rows = [
        ('request_closed', req.status == 'Closed', {'name': req.name, 'closed_at': str(req.closed_at)}),
        ('sla_response', req.acknowledged_at <= req.response_due, {'received': str(req.received_at), 'response': str(req.acknowledged_at), 'due': str(req.response_due)}),
        ('sla_restoration', wo.restored_at <= req.restoration_due, {'restored': str(wo.restored_at), 'due': str(req.restoration_due)}),
        ('customer_acceptance', wo.status == 'Customer accepted' and wo.accepted_at >= wo.restored_at, {'work_order': wo.name, 'accepted_at': str(wo.accepted_at)}),
        ('material_once', len(uses) == 1 and float(uses[0].quantity) == 1 and hold.status == 'Consumed' and not hold.remaining_qty and float(bin_qty) == 0, {'uses': uses, 'remaining_hold': hold.remaining_qty, 'bin_actual_qty': bin_qty}),
        ('charge_allocated', len(charges) == 1 and charges[0].status == 'Allocated' and charges[0].sales_invoice == invoice.name, charges),
        ('invoice_paid', invoice.docstatus == 1 and invoice.status == 'Paid' and invoice.currency == 'VND' and invoice.grand_total == 120 and not invoice.outstanding_amount, {'invoice': invoice.name, 'total': invoice.grand_total, 'outstanding': invoice.outstanding_amount}),
        ('two_payments', sorted(float(p.allocated_amount) for p in payments) == [50, 70], payments),
        ('invoice_ledger', float(revenue) == 120 and sle_count == 0 and not invoice.update_stock, {'net_income': str(revenue), 'invoice_stock_ledger_rows': sle_count}),
    ]
    result = {'run_id': out.name, 'started_at': started, 'finished_at': datetime.now(timezone.utc).isoformat(),
              'task_ids': ['guided-repair-happy-path'], 'code_ref': code_reference(root / 'apps/smart_helpdesk'),
              'layer': 'native', 'environment': {'site': 'shd-test.final.localhost'},
              'commands': [{'command': 'Bench Python: docs/evidence/runs/2026-12-01-walkthrough-001/verify.py (read-only)', 'exit_code': 0 if all(x[1] for x in rows) else 1}],
              'browser_provenance': 'The user performed Desk steps and supplied screenshots/text in this conversation. This script did not perform or replay those actions.',
              'setup_run': '2026-12-01-walkthrough-prep-001', 'related_fix_run': '2026-12-01-restore-gate-001',
              'results': [{'id': name, 'status': 'PASS' if ok else 'FAIL', 'actual': actual} for name, ok, actual in rows],
              'limitations': ['One synthetic happy path with stock available, no billable labor, and an untaxed VND demo invoice.',
                              'User screenshots were reviewed in conversation, not copied wholesale with unrelated browser tabs into Git.',
                              'Does not complete missing Muse negative, dual-role, lost-response, lesson, model/domain or production checks.',
                              'UX observations remain: raw IDs/JSON, unfiltered user picker, currency symbol mismatch, confusing navigation.',
                              'Local restore patch changed source during the guided run; final source manifest is recorded here.'],
              'overall_status': 'PASS' if all(x[1] for x in rows) else 'FAIL'}
    (out / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str) + '\n', encoding='utf-8')
    print(json.dumps({'success': result['overall_status'] == 'PASS', 'checks': len(rows), 'artifact': str(out / 'result.json')}))
finally:
    frappe.destroy()
