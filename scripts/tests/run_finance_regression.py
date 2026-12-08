"""Run FinanceDelivery on the isolated verify site, without site recreation."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import unittest

import frappe


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--site', required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--cancel-only', action='store_true')
    args = p.parse_args()
    if args.site != 'shd-test.verify.localhost' or args.output.exists():
        p.error('Only the separate verify site and a new evidence directory are allowed')
    args.output.mkdir(parents=True)
    started = datetime.now(timezone.utc).isoformat()
    frappe.init(site=args.site, sites_path='.')
    frappe.connect()
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from evidence import code_reference
        code = code_reference(Path(__file__).resolve().parents[2] / 'apps/smart_helpdesk')
        from smart_helpdesk.tests.finance_delivery import FinanceDelivery
        names = unittest.defaultTestLoader.getTestCaseNames(FinanceDelivery)
        if args.cancel_only:
            names = [name for name in names if name.startswith('test_cancel_')]
        suite = unittest.TestSuite(FinanceDelivery(name) for name in names)
        with (args.output / 'finance.txt').open('w') as log:
            outcome = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
        frappe.db.rollback()
        report = {'run_id': args.output.name, 'started_at': started,
            'finished_at': datetime.now(timezone.utc).isoformat(), 'task_ids': ['C04','C05','R05','C-BR-001'],
            'code_ref': code, 'layer': 'native', 'environment': {'site': args.site,
                'frappe': frappe.__version__, 'erpnext': __import__('erpnext').__version__},
            'commands': [{'command': 'FinanceDelivery cancellation cases' if args.cancel_only else 'FinanceDelivery full scoped suite',
                          'exit_code': 0 if outcome.wasSuccessful() else 1, 'log':'finance.txt'}],
            'results': [{'id':'finance-regression','status':'PASS' if outcome.wasSuccessful() else 'FAIL',
                         'tests':outcome.testsRun,'failures':len(outcome.failures),'errors':len(outcome.errors)}],
            'limitations':['Native regression on separate verify site only; browser acceptance is separate. No site recreated.'],
            'overall_status':'PASS' if outcome.wasSuccessful() else 'FAIL'}
        (args.output/'result.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(json.dumps(report['results'][0]))
        return 0 if outcome.wasSuccessful() else 1
    finally:
        frappe.db.rollback()
        frappe.destroy()


if __name__ == '__main__':
    raise SystemExit(main())
