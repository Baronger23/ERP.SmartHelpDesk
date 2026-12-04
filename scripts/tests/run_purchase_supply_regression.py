"""Run B02 and the keeper regression on the existing separate verify site."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import unittest

import frappe


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--site',required=True)
    p.add_argument('--output',type=Path,required=True)
    args = p.parse_args()
    if args.site != 'shd-test.verify.localhost' or args.output.exists():
        p.error('Existing separate verify site and new output required')
    args.output.mkdir(parents=True)
    started = datetime.now(timezone.utc).isoformat()
    frappe.init(site=args.site,sites_path='.')
    frappe.connect()
    try:
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from evidence import code_reference
        from smart_helpdesk.tests.purchase_supply_permissions import PurchaseSupplyPermissions
        from smart_helpdesk.tests.receipt_permissions import ReceiptPermissions
        names = [n for n in vars(PurchaseSupplyPermissions) if n.startswith('test_')]
        suite = unittest.TestSuite(PurchaseSupplyPermissions(n) for n in names)
        suite.addTest(ReceiptPermissions('test_minimal_keeper_receipt_replay_and_replacement'))
        with (args.output/'tests.txt').open('w') as stream:
            outcome = unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
        report = {'run_id':args.output.name,'started_at':started,'finished_at':datetime.now(timezone.utc).isoformat(),
            'task_ids':['C03','C05','B02','T23','T24','T25','T41'],
            'layer':'native','environment':{'site':args.site,'frappe':frappe.__version__,'erpnext':__import__('erpnext').__version__},
            'code_ref':code_reference(Path(__file__).resolve().parents[2]/'apps/smart_helpdesk'),
            'commands':[{'command':'PurchaseSupplyPermissions plus keeper replacement regression','log':'tests.txt','exit_code':0 if outcome.wasSuccessful() else 1}],
            'results':{'tests':outcome.testsRun,'failures':len(outcome.failures),'errors':len(outcome.errors)},
            'limitations':['Verify site only, test case writes rolled back. No final MC06 write. Browser after fix pending Muse.'],
            'overall_status':'PASS' if outcome.wasSuccessful() else 'FAIL'}
        (args.output/'result.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(json.dumps({'status':report['overall_status'],**report['results']}))
        return 0 if outcome.wasSuccessful() else 1
    finally:
        frappe.db.rollback()
        frappe.destroy()


if __name__=='__main__':
    raise SystemExit(main())
