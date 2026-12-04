"""Provision only isolated R01 stock-count inputs; never reset shared QA users/site."""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import secrets

import frappe
from frappe.utils import now_datetime
from frappe.utils.password import update_password


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if not args.site.startswith('shd-test.') or args.output.exists():
        parser.error('Dedicated test site and a new output directory required')
    frappe.init(site=args.site, sites_path='.')
    frappe.connect()
    frappe.set_user('Administrator')
    try:
        from smart_helpdesk.api import execute
        from smart_helpdesk.inventory import held
        from smart_helpdesk.tests.acceptance import ROLE_OF, NATIVE_ROLES
        now = now_datetime()
        expiry = now + timedelta(days=2)
        key = frappe.generate_hash(length=8)
        company, customer = 'SHD Acceptance', 'ACC Customer A'
        users = {}
        password = secrets.token_urlsafe(24)
        password_file = Path('/home/shd/.shd-r01-' + key + '-password')
        def call(actor, command, **payload):
            frappe.set_user(actor)
            try:
                return execute(command, payload, 'r01-' + key + '-' + frappe.generate_hash(length=16))
            finally:
                frappe.set_user('Administrator')
        def register(kind, **values):
            return call('Administrator', 'register', record_type=kind, values=values)['name']
        for label in ('keeper', 'manager', 'dispatch'):
            template = 'acc.' + label + '@example.invalid'
            user = 'r01-' + label + '-' + key + '@example.invalid'
            roles = [ROLE_OF[template], *NATIVE_ROLES.get(template, [])]
            frappe.get_doc({'doctype': 'User', 'email': user, 'first_name': 'R01 ' + label,
                'send_welcome_email': 0, 'user_type': 'System User',
                'roles': [{'role': r} for r in roles]}).insert()
            update_password(user, password, logout_all_sessions=False)
            users[label] = user
        scoped = {'company': company, 'customer': customer}
        site = register('SHD Site', **scoped, title='Browser R01 ' + key, address='Synthetic stock-count test')
        scoped['site'] = site
        warehouse = frappe.get_doc({'doctype': 'Warehouse', 'company': company,
            'warehouse_name': 'R01 ' + key + ' Count'}).insert().name
        item = 'R01-PART-' + key.upper()
        item_doc = frappe.copy_doc(frappe.get_doc('Item', 'ACC-PART'))
        item_doc.item_code = item
        item_doc.item_name = 'Synthetic R01 stock-count part ' + key
        item_doc.insert()
        for label, resources in {'keeper': ['Service', 'Inventory'], 'manager': ['Service', 'Inventory'],
                                 'dispatch': ['Service', 'Inventory']}.items():
            for resource in resources:
                register('SHD Access Grant', **scoped, user=users[label], resource_type=resource,
                         actions='read,operate', valid_until=str(expiry))
        equipment = register('SHD Equipment', **scoped, equipment_code='R01-EQ-' + key.upper(),
                             model='R01-TEST', serial_number='SYNTHETIC-' + key, criticality='Medium')
        register('SHD Compatibility', **scoped, model='R01-TEST', item=item,
                 evidence='Synthetic R01 test compatibility; not a real equipment specification')
        agreement = register('SHD Agreement', **scoped, title='R01 synthetic agreement ' + key,
            valid_from=str(now - timedelta(days=1)), valid_until=str(expiry), equipment=equipment,
            service_type='Repair', policy={'anchor': 'received_at', 'timezone': 'Asia/Ho_Chi_Minh',
            'calendar': '24x7', 'response_minutes': 30, 'restoration_minutes': 240,
            'pause_policy': 'No pause', 'callback_window_hours': 24})
        call('Administrator', 'activate', record_type='SHD Agreement', name=agreement)
        req = call(users['dispatch'], 'receive_request', **scoped, equipment=equipment,
            subject='R01 stock discrepancy ' + key, reported_at=str(now), received_at=str(now))['name']
        call(users['dispatch'], 'triage', request=req, priority='Medium', reason='Synthetic R01 setup',
             owner=users['dispatch'], agreement=agreement)
        incident = frappe.db.get_value('SHD Request', req, 'incident')
        wo = call(users['dispatch'], 'create_work_order', origin_kind='INCIDENT', origin=incident,
                  scope_text='R01 stock count below open holds')['name']
        opening = frappe.get_doc({'doctype': 'Stock Entry', 'company': company,
            'stock_entry_type': 'Material Receipt', 'items': [{'item_code': item,
            't_warehouse': warehouse, 'qty': 2, 'basic_rate': 100}]}).insert()
        opening.submit()
        call(users['dispatch'], 'declare_materials', work_order_id=wo,
             requirements=[{'item': item, 'warehouse': warehouse, 'quantity': '2'}])
        reservation = call(users['keeper'], 'reserve', work_order_id=wo, item=item,
                           warehouse=warehouse, quantity='2', expires_at=str(expiry))['name']
        actual = frappe.db.get_value('Bin', {'item_code': item, 'warehouse': warehouse}, 'actual_qty')
        assert actual == 2 and held(item, warehouse) == 2
        assert not frappe.db.exists('SHD Stock Review', {'work_order': wo})
        assert not frappe.db.exists('Stock Reconciliation', {'custom_shd_work_order': wo})
        args.output.mkdir(parents=True)
        password_file.write_text(password, encoding='utf-8')
        password_file.chmod(0o600)
        result = {'case_id': 'R01', 'site': args.site, 'prepared_at': datetime.now(timezone.utc).isoformat(),
            'users': users, 'roles': {label: frappe.get_roles(user) for label, user in users.items()},
            'password_file': str(password_file), 'company': company, 'customer': customer,
            'service_site': site, 'request': req, 'work_order': wo, 'item': item, 'warehouse': warehouse,
            'reservation': reservation, 'opening_stock_entry': opening.name, 'expires_at': str(expiry),
            'preflight': {'actual_qty': float(actual), 'held_qty': 2, 'available_qty': 0,
                          'count_exists': False, 'review_exists': False},
            'limitations': ['Synthetic test fixture; scoped SHD grants do not prove minimal native production permissions.']}
        (args.output / 'scenario-inputs.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
        (args.output / 'count-evidence.txt').write_text('Synthetic R01 count: counted 1 versus book 2 and held 2. '
            'Not a physical count of real inventory. Fixture ' + key, encoding='utf-8')
        frappe.db.commit()
        print(json.dumps({k: result[k] for k in ('case_id', 'work_order', 'item', 'warehouse', 'reservation', 'preflight')}))
    except Exception as error:
        frappe.db.rollback()
        print(json.dumps({'status': 'FAILED', 'type': type(error).__name__, 'message': str(error)[:400]}))
        raise SystemExit(1) from None
    finally:
        frappe.destroy()


if __name__ == '__main__':
    main()
