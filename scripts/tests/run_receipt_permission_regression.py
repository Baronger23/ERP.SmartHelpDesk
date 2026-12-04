"""Run receipt permission tests only on the separate verify site; never recreate it."""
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
    p.add_argument('--output', required=True, type=Path)
    args = p.parse_args()
    if args.site != 'shd-test.verify.localhost' or args.output.exists():
        p.error('Separate verify site and new output required')
    args.output.mkdir(parents=True)
    started = datetime.now(timezone.utc).isoformat()
    frappe.init(site=args.site, sites_path='.')
    frappe.connect()
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from evidence import code_reference
        from smart_helpdesk.tests.receipt_permissions import ReceiptPermissions
        from smart_helpdesk.tests.inventory_delivery import InventoryDelivery
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(ReceiptPermissions)
        suite.addTest(InventoryDelivery('test_rejected_purchase_keeps_shortage_and_supplement_closes_it'))
        with (args.output/'tests.txt').open('w') as stream:
            outcome = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        report = {'run_id':args.output.name, 'started_at':started,
            'finished_at':datetime.now(timezone.utc).isoformat(), 'task_ids':['C03','C05','B01','T22','T23'],
            'code_ref':code_reference(Path(__file__).resolve().parents[2]/'apps/smart_helpdesk'),
            'layer':'native', 'environment':{'site':args.site,'frappe':frappe.__version__, 'erpnext':__import__('erpnext').__version__},
            'commands':[{'command':'ReceiptPermissions native regression', 'log':'tests.txt','exit_code':0 if outcome.wasSuccessful() else 1}],
            'results':{'tests':outcome.testsRun,'failures':len(outcome.failures),'errors':len(outcome.errors)},
            'limitations':['Separate verify site; browser acceptance pending Muse. Synthetic test cases rolled back; no old case replay.'],
            'overall_status':'PASS' if outcome.wasSuccessful() else 'FAIL'}
        (args.output/'result.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(json.dumps({'overall_status':report['overall_status'],**report['results']}))
        return 0 if outcome.wasSuccessful() else 1
    finally:
        frappe.db.rollback()
        frappe.destroy()


if __name__ == '__main__':
    raise SystemExit(main())
