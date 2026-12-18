"""Read-only ordering, authorization and compatibility checks on synthetic sites."""
import hashlib
import json

import frappe

from smart_helpdesk.agent_api import my_work


def run():
    if not frappe.local.site.startswith('shd-test.'):
        raise RuntimeError('Use an existing synthetic site; do not recreate it')
    previous = frappe.session.user
    checks = {}

    def snapshot():
        result = {}
        for table in ['tabSHD Work Order','tabSHD Visit','tabSHD Reservation','tabHas Role','__Auth']:
            rows = frappe.db.sql('SELECT * FROM `' + table + '`',as_dict=True)
            body = '\n'.join(sorted(json.dumps(dict(row),sort_keys=True,default=str) for row in rows))
            result[table] = {'count':len(rows),'sha256':hashlib.sha256(body.encode()).hexdigest()}
        return result

    def denied(label, fn, exception):
        try:
            fn()
        except exception:
            frappe.clear_messages()
            checks[label] = True
        else:
            checks[label] = False

    try:
        before = snapshot()
        actor_reports = []
        for actor in ['demo.ops.tech.01@example.invalid','demo.ops.tech.02@example.invalid']:
            frappe.set_user(actor)
            all_rows = frappe.get_list('SHD Work Order',filters={'technician':actor},
                fields=['name','creation','technician','scheduled_start'],limit_page_length=0)
            expected = sorted(all_rows,key=lambda row:(row.creation,row.name),reverse=True)[:50]
            newest = my_work('newest')['work_orders']
            default = my_work()['work_orders']
            old = frappe.get_list('SHD Work Order',filters={'technician':actor},fields=['name'],
                order_by='scheduled_start desc',limit_page_length=50)
            prefix = actor.split('@')[0]
            checks[prefix+'-newest-global-order'] = [r.name for r in newest]==[r.name for r in expected]
            checks[prefix+'-default-order-preserved'] = [r.name for r in default]==[r.name for r in old]
            checks[prefix+'-default-projection-preserved'] = all('creation' not in r and set(r)=={
                'name','scope','customer','site','status','scheduled_start','scheduled_end','estimate','visits','reservations'} for r in default)
            checks[prefix+'-newest-creation-present'] = all('creation' in r for r in newest)
            checks[prefix+'-bounded'] = len(newest)==min(50,len(all_rows))
            checks[prefix+'-same-assigned-source-set'] = set(r.name for r in newest).issubset({r.name for r in all_rows})
            actor_reports.append({'actor':actor,'total_assigned':len(all_rows),'returned':len(newest),
                'newest_ids':[r.name for r in newest[:5]],'default_ids':[r.name for r in default[:5]]})
            for value in ['bad','creation desc; DROP TABLE',None,[],{}]:
                denied(prefix+'-invalid-sort-'+repr(value),lambda:my_work(value),frappe.ValidationError)
        checks['test-covers-more-than-50-assigned'] = any(r['total_assigned']>50 for r in actor_reports)
        for actor in ['Guest','Administrator','demo.ops.dispatch.1@example.invalid','demo.ops.customer.01@example.invalid']:
            frappe.set_user(actor)
            denied('non-technician-denied-'+actor,lambda:my_work('newest'),frappe.PermissionError)
        frappe.db.rollback()
        after = snapshot()
        checks['read-only-preservation'] = before==after
        return {'success':all(checks.values()),'count':len(checks),'checks':checks,
                'actors':actor_reports,'before':before,'after':after,
                'failures':[name for name,ok in checks.items() if not ok]}
    finally:
        frappe.db.rollback()
        frappe.set_user(previous)
