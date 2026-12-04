"""Read only the named R01 fixture and record source metadata; no business writes."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

import frappe


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    inp = json.loads(args.inputs.read_text(encoding='utf-8'))
    if inp['case_id'] != 'R01' or not inp['site'].startswith('shd-test.') or args.output.exists():
        parser.error('Named R01 test fixture and new artifact path required')
    repo = Path(__file__).resolve().parents[2]
    frappe.init(site=inp['site'], sites_path='.')
    frappe.connect()
    frappe.set_user('Administrator')
    try:
        reviews = frappe.get_all('SHD Stock Review', filters={'work_order': inp['work_order']},
            fields=['name', 'status', 'revision', 'reconciliation', 'owner', 'modified', 'binding_hash'])
        counts = frappe.get_all('Stock Reconciliation', filters={'custom_shd_work_order': inp['work_order']},
            fields=['name', 'docstatus', 'owner', 'modified'])
        sle = frappe.get_all('Stock Ledger Entry', filters={'item_code': inp['item'], 'warehouse': inp['warehouse']},
            fields=['name', 'voucher_type', 'voucher_no', 'actual_qty', 'qty_after_transaction', 'is_cancelled'])
        hold = frappe.db.get_value('SHD Reservation', inp['reservation'],
            ['name', 'status', 'remaining_qty', 'expires_at', 'work_order'], as_dict=True)
        actual = float(frappe.db.get_value('Bin', {'item_code': inp['item'], 'warehouse': inp['warehouse']}, 'actual_qty'))
        manifest = {str(p.relative_to(repo / 'apps/smart_helpdesk')): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((repo / 'apps/smart_helpdesk').rglob('*'))
            if p.is_file() and '__pycache__' not in p.parts and p.suffix in {'.py', '.js', '.json', '.toml', '.txt'}}
        def git(*cmd):
            return subprocess.check_output(['git', '-c', 'safe.directory=' + str(repo), '-C', str(repo), *cmd], stderr=subprocess.DEVNULL).decode().strip()
        result = {'observed_at': datetime.now(timezone.utc).isoformat(), 'site': inp['site'],
            'fixture': {k: inp[k] for k in ('work_order', 'item', 'warehouse', 'reservation')},
            'actual_qty': actual, 'reservation': hold, 'counts': counts, 'reviews': reviews, 'stock_ledger': sle,
            'code_ref': {'base_sha': git('rev-parse', 'HEAD'), 'branch': git('branch', '--show-current'),
                'dirty': bool(git('status', '--porcelain')), 'diff_sha256': hashlib.sha256(git('diff', '--binary', 'HEAD').encode()).hexdigest(),
                'app_file_sha256': manifest, 'app_source_sha256': hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()},
            'environment': {'frappe': frappe.__version__, 'erpnext': __import__('erpnext').__version__}}
        args.output.write_text(json.dumps(result, indent=2, default=str), encoding='utf-8')
        print(json.dumps({k: result[k] for k in ('observed_at', 'actual_qty', 'reservation', 'counts', 'reviews')}, default=str))
    finally:
        frappe.db.rollback()
        frappe.destroy()


if __name__ == '__main__':
    main()
