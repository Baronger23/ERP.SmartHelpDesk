"""Read-only fingerprints for the existing local site; no business payloads."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import frappe

parser = argparse.ArgumentParser()
parser.add_argument('--output', required=True)
parser.add_argument('--before')
args = parser.parse_args()
frappe.init(site='shd.localhost', sites_path='.')
frappe.connect()
try:
    tables = [r[0] for r in frappe.db.sql('SHOW TABLES')]
    selected = sorted(t for t in tables if t.startswith('tabSHD '))
    selected += [t for t in ['tabBin', 'tabStock Ledger Entry', 'tabGL Entry',
        'tabStock Entry', 'tabStock Entry Detail', 'tabPurchase Order',
        'tabPurchase Order Item', 'tabPurchase Receipt', 'tabPurchase Receipt Item',
        'tabSales Invoice', 'tabSales Invoice Item', 'tabPayment Entry',
        'tabPayment Entry Reference', 'tabHas Role', '__Auth'] if t in tables]
    state = {}
    for table in selected:
        rows = frappe.db.sql('SELECT * FROM `' + table.replace('`', '``') + '`', as_dict=True)
        serialized = sorted(json.dumps(dict(r), sort_keys=True, default=str, separators=(',', ':')) for r in rows)
        state[table] = {'count': len(rows), 'sha256': hashlib.sha256('\n'.join(serialized).encode()).hexdigest()}
    users = frappe.db.sql('SELECT name,enabled,user_type FROM `tabUser` ORDER BY name', as_dict=True)
    state['user_identity'] = {'count': len(users), 'sha256': hashlib.sha256(json.dumps(users, sort_keys=True, default=str).encode()).hexdigest()}
    report = {'site': frappe.local.site, 'observed_at': datetime.now(timezone.utc).isoformat(), 'tables': state}
    if args.before:
        before = json.loads(Path(args.before).read_text())
        report['changed'] = [t for t in before['tables'] if state.get(t) != before['tables'][t]]
        report['unchanged_count'] = len(before['tables']) - len(report['changed'])
        report['all_unchanged'] = not report['changed']
    Path(args.output).write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k != 'tables'} | {'table_count': len(state)}))
finally:
    frappe.db.rollback()
    frappe.destroy()
