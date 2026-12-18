import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import sys
import os
import frappe

root = Path('/mnt/e/DUT.K1N4/HTTT/Project_SmartHelpDesk_Mainternance/docs/evidence/runs/2026-12-12-chat-stock-action-001')
os.chdir('/home/frappe/frappe-bench/sites')
frappe.init(site='shd-test.full-dev.localhost', sites_path='/home/frappe/frappe-bench/sites')
frappe.connect()
try:
    frappe.db.sql('SET TRANSACTION READ ONLY')
    snapshot = {}
    for doctype in ('Stock Entry', 'Stock Ledger Entry', 'SHD Command', 'SHD Reservation', 'SHD Material Use', 'SHD Agent Proposal', 'SHD Agent Run'):
        rows = frappe.get_all(doctype, fields=['name', 'modified'], order_by='name', limit_page_length=0)
        snapshot[doctype] = {'count': len(rows), 'sha256': hashlib.sha256(json.dumps(rows, default=str, sort_keys=True).encode()).hexdigest()}
    target = root / ('native-' + sys.argv[1] + '.json')
    target.write_text(json.dumps({'at': datetime.now(timezone.utc).isoformat(), 'snapshot': snapshot}, indent=2), encoding='utf-8')
    print('Read-only business snapshot saved: ' + target.name)
finally:
    frappe.db.rollback()
    frappe.destroy()
