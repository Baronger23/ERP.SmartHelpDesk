"""Provision isolated teaching masters and users; leave the entire repair flow to the learner."""
import argparse
from datetime import timedelta, datetime, timezone
import json
from pathlib import Path
import secrets
import sys

import frappe
from frappe.utils import now_datetime
from frappe.utils.password import update_password


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if not args.site.startswith('shd-test.'):
        parser.error('Dedicated test site required')
    if (args.output / 'scenario-inputs.json').exists():
        parser.error('Choose a new output directory; preserve existing learner progress')
    args.output.mkdir(parents=True, exist_ok=True)
    started = datetime.now(timezone.utc).isoformat()
    frappe.init(site=args.site, sites_path='.')
    frappe.connect()
    frappe.set_user('Administrator')
    try:
        from smart_helpdesk.api import execute
        from smart_helpdesk.security import permits
        from smart_helpdesk.tests.acceptance import NATIVE_ROLES, ROLE_OF
        key = frappe.generate_hash(length=6)
        now, company, customer = now_datetime(), 'SHD Acceptance', 'ACC Customer A'
        future = now + timedelta(days=7)
        for doctype, name in [('Company', company), ('Customer', customer), ('Item', 'ACC-PART')]:
            if not frappe.db.exists(doctype, name):
                raise RuntimeError('Missing test master: ' + doctype)
        def call(command, **payload):
            return execute(command, payload, 'learn-' + key + '-' + frappe.generate_hash(length=16))
        def register(kind, **values):
            return call('register', record_type=kind, values=values)['name']
        password_file = Path('/home/shd/.shd-walkthrough-' + key + '-password')
        password = secrets.token_urlsafe(24)
        password_file.write_text(password, encoding='utf-8')
        password_file.chmod(0o600)
        # Desk-only permissionless helper role enables the synthetic customer to
        # exercise command dialogs; this is not proof of a production customer portal.
        desk_role = 'SHD Training Desk'
        if not frappe.db.exists('Role', desk_role):
            frappe.get_doc({'doctype': 'Role', 'role_name': desk_role, 'desk_access': 1}).insert()
        price_role = 'SHD Training Price List Reader'
        if not frappe.db.exists('Role', price_role):
            frappe.get_doc({'doctype': 'Role', 'role_name': price_role, 'desk_access': 1}).insert()
        from frappe.permissions import add_permission
        if not frappe.db.exists('Custom DocPerm', {'parent': 'Price List', 'role': price_role, 'permlevel': 0}):
            permission = frappe.get_doc('Custom DocPerm', add_permission('Price List', price_role))
            permission.update({'read': 1, 'select': 1})
            permission.save()
        frappe.clear_cache()
        labels = {'dispatcher': 'acc.dispatch@example.invalid', 'technician': 'acc.tech@example.invalid',
                  'keeper': 'acc.keeper@example.invalid', 'purchasing': 'acc.purchasing@example.invalid',
                  'accounting': 'acc.accounting@example.invalid', 'manager': 'acc.manager@example.invalid',
                  'customer': 'acc.customer.a@example.invalid'}
        users = {}
        for label, template in labels.items():
            user = 'learn-' + label + '-' + key + '@example.invalid'
            roles = [ROLE_OF[template], *NATIVE_ROLES.get(template, [])]
            if label == 'dispatcher':
                roles.append('Sales User')  # Native Customer/Company Link selection in Desk.
            if label == 'accounting':
                roles.append(price_role)
            if label == 'customer':
                roles.append(desk_role)
            frappe.get_doc({'doctype': 'User', 'email': user, 'first_name': 'Học test ' + label,
                           'send_welcome_email': 0, 'user_type': 'System User',
                           'roles': [{'role': r} for r in roles]}).insert()
            update_password(user, password, logout_all_sessions=False)
            users[label] = user
        scoped = {'company': company, 'customer': customer}
        site = register('SHD Site', **scoped, title='Học test P-01 / ' + key, address='Synthetic training site')
        scoped['site'] = site
        resources = {'dispatcher': ['Service', 'Inventory', 'Finance'],
                     'technician': ['Service', 'Inventory', 'Knowledge'], 'keeper': ['Service', 'Inventory'],
                     'purchasing': ['Service', 'Inventory'], 'accounting': ['Service', 'Inventory', 'Finance'],
                     'manager': ['All'], 'customer': ['Service', 'Finance']}
        for label, kinds in resources.items():
            for kind in kinds:
                register('SHD Access Grant', **scoped, user=users[label], resource_type=kind,
                         actions='read,operate', valid_until=str(future))
        equipment_code = 'LEARN-P01-' + key.upper()
        equipment = register('SHD Equipment', **scoped, equipment_code=equipment_code,
                             model='LEARN-PUMP', serial_number='TRAINING-' + key, criticality='Medium')
        technician_profile = register('SHD Technician', **scoped, user=users['technician'], skills=['pump'],
                                      available_from=str(now - timedelta(days=1)), available_until=str(future))
        warehouse = frappe.get_doc({'doctype': 'Warehouse', 'company': company,
                                   'warehouse_name': 'Learn ' + key + ' Stores'}).insert().name
        register('SHD Compatibility', **scoped, model='LEARN-PUMP', item='ACC-PART',
                 evidence='Synthetic training compatibility, not a real pump specification')
        opening = frappe.get_doc({'doctype': 'Stock Entry', 'company': company,
                                 'stock_entry_type': 'Material Receipt',
                                 'items': [{'item_code': 'ACC-PART', 'qty': 1,
                                            't_warehouse': warehouse, 'basic_rate': 100}]}).insert()
        opening.submit()
        policy = {'anchor': 'received_at', 'timezone': 'Asia/Ho_Chi_Minh', 'calendar': '24x7',
                  'response_minutes': 30, 'restoration_minutes': 240, 'pause_policy': 'No pause',
                  'callback_window_hours': 24}
        agreement = register('SHD Agreement', **scoped, title='Hợp đồng học test ' + key,
                             valid_from=str(now - timedelta(days=1)), valid_until=str(future),
                             equipment=equipment, service_type='Repair', policy=policy)
        call('activate', record_type='SHD Agreement', name=agreement)
        for kind in ['Accept', 'Approve Cost']:
            register('SHD Contact Authority', **scoped, user=users['customer'], authority=kind,
                     amount_limit=1000000, valid_from=str(now - timedelta(days=1)), valid_until=str(future))
        checks = []
        for label in users:
            checks.append({'id': label + '_site_access', 'success': bool(permits(
                frappe.get_doc('SHD Site', site), 'operate', users[label]))})
        checks.append({'id': 'opening_stock', 'success': float(frappe.db.get_value(
            'Bin', {'item_code': 'ACC-PART', 'warehouse': warehouse}, 'actual_qty')) == 1})
        checks.append({'id': 'dispatcher_can_read_technician_profile', 'success': bool(permits(
            frappe.get_doc('SHD Technician', technician_profile), 'operate', users['dispatcher']))})
        checks.append({'id': 'accounting_can_select_native_price_list', 'success': bool(
            frappe.has_permission('Price List', ptype='select', user=users['accounting']))})
        for doctype in ['SHD Request', 'SHD Work Order', 'SHD Charge']:
            checks.append({'id': 'no_' + doctype, 'success': not bool(frappe.db.count(doctype, {'site': site}))})
        if not all(c['success'] for c in checks):
            raise RuntimeError('Teaching preconditions failed')
        inputs = {'frappe_site': args.site, 'created_at_site_time': str(now), 'valid_until': str(future),
                  'fixture_key': key, **scoped, 'equipment': equipment, 'equipment_code': equipment_code,
                  'warehouse': warehouse, 'item': 'ACC-PART', 'opening_stock_entry': opening.name,
                  'agreement': agreement, 'policy': policy, 'users': users, 'password_file': str(password_file),
                  'subject': 'Học kiểm thử ' + key + ': Máy bơm P-01 rung bất thường',
                  'stage': 'Masters ready; learner has not created a Request',
                  'limits': ['Synthetic customer has training Desk access only; production portal not verified.',
                             'Training dispatcher also has native Sales User for Customer/Company selection; this is not a minimum-role certification.',
                             'Do not call this setup a repair workflow PASS. No Request/WO/charge/invoice created.']}
        frappe.db.commit()
        (args.output / 'scenario-inputs.json').write_text(json.dumps(inputs, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from evidence import code_reference
        report = {'run_id': args.output.name, 'started_at': started,
                  'finished_at': datetime.now(timezone.utc).isoformat(), 'task_ids': ['learner-walkthrough-setup'],
                  'code_ref': code_reference(Path(__file__).resolve().parents[2] / 'apps/smart_helpdesk'),
                  'layer': 'native', 'environment': {'site': args.site},
                  'commands': [{'command': 'prepare_walkthrough.py', 'exit_code': 0}],
                  'results': checks, 'limitations': inputs['limits'], 'overall_status': 'PASS'}
        (args.output / 'result.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'success': True, 'inputs': str(args.output / 'scenario-inputs.json'),
                          'dispatcher': users['dispatcher'], 'site_id': site, 'equipment_id': equipment,
                          'company': company, 'customer': customer, 'subject': inputs['subject'],
                          'password_file': str(password_file), 'workflow_executed': False}, ensure_ascii=True))
    except Exception:
        frappe.db.rollback()
        raise
    finally:
        frappe.destroy()


if __name__ == '__main__':
    main()
