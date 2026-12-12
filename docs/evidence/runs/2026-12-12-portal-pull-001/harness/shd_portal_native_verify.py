from pathlib import Path
from unittest.mock import patch
from datetime import datetime, timezone
import ast, json, os

os.chdir('/home/frappe/frappe-bench/sites')
import frappe
frappe.init(site='shd-test.full-dev.localhost', sites_path='.')
frappe.connect()
frappe.set_user('Administrator')
from smart_helpdesk.staff_home import home, extend_bootinfo
from smart_helpdesk.install import sync_customer_portal_role

checks = {}
expected = {'Guest':'customer', 'demo.customer.a@example.invalid':'shd_portal',
    'demo.ops.customer.01@example.invalid':'shd_portal',
    'demo.manager@example.invalid':'desk/shd-home',
    'demo.tech@example.invalid':'desk/shd-home', 'Administrator':'desk/shd-home'}
try:
    for actor, route in expected.items():
        checks['home_'+actor] = home(actor) == route
    checks['customer_role_website_only'] = frappe.db.get_value('Role','AIS Customer Portal','desk_access') == 0
    for actor in ['demo.customer.a@example.invalid','demo.ops.customer.01@example.invalid']:
        checks['website_user_'+actor] = frappe.db.get_value('User',actor,'user_type') == 'Website User'
    for actor in ['demo.manager@example.invalid','demo.tech@example.invalid']:
        checks['staff_system_user_'+actor] = frappe.db.get_value('User',actor,'user_type') == 'System User'
    checks['customer_role_sync_idempotent'] = sync_customer_portal_role() is False
    with patch('smart_helpdesk.staff_home.frappe.db.exists',return_value=False):
        checks['legacy_fallback'] = home('demo.manager@example.invalid') == 'desk/smart-helpdesk'
    for actor, should_chat in [('demo.customer.a@example.invalid',False),('demo.manager@example.invalid',True)]:
        frappe.set_user(actor)
        info=frappe._dict()
        extend_bootinfo(info)
        checks['boot_chat_'+actor] = bool(info.get('shd_agent_chat')) is should_chat
    source=Path('/mnt/e/DUT.K1N4/HTTT/Project_SmartHelpDesk_Mainternance/apps/smart_helpdesk/smart_helpdesk')
    for relative in ['staff_home.py','tests/customer_portal.py']:
        ast.parse((source/relative).read_text())
        checks['syntax_'+relative] = True
    report={'timestamp':datetime.now(timezone.utc).isoformat(),'site':frappe.local.site,'checks':checks,'success':all(checks.values()),'limitation':'Read-only routing, role metadata, chat and syntax checks; dedicated transactional portal fixture suite not rerun.'}
    Path('/home/frappe/.local/share/shd-portal-pull-20261212/native-verification.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report))
    if not report['success']:
        raise RuntimeError('Native integration verification failed')
finally:
    frappe.db.rollback()
    frappe.destroy()
