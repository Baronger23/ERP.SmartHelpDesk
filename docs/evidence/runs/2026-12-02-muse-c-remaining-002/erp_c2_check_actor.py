# Read-only native check for run 002 (C-D16 / B01 fix verification).
# Run via bench python from the sites dir:
#   wsl -d Ubuntu-24.04 -u shd --cd /home/shd/frappe-bench/sites -- /home/shd/frappe-bench/env/bin/python /mnt/d/PROJECT/ERP.SmartHelpDesk/scripts/tests/erp_c2_check_actor.py --demand <id> --keeper <email> --manager <email> --purchaser <email> --prs <MAT-PRE-...,...> --output <path.json>
# Checks (read-only, no writes):
#  1. Keeper/manager/purchaser Account read/select permissions (tabDocPerm).
#  2. SHD Command / SHD Event records linked to the demand: business actor.
#  3. Purchase Receipt docs: native owner/modified_by (system posting per C-D16).
import argparse
import json

import frappe


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--demand', required=True)
    ap.add_argument('--keeper', required=True)
    ap.add_argument('--manager', required=True)
    ap.add_argument('--purchaser', required=True)
    ap.add_argument('--prs', default='')
    ap.add_argument('--output', required=True)
    args = ap.parse_args()

    frappe.init(site='shd-test.final.localhost')
    frappe.connect()
    out = {'demand': args.demand}

    # 1. DocType list for Command/Event/SHD doctypes.
    out['doctypes'] = frappe.db.sql(
        "SELECT name, module FROM `tabDocType` WHERE name LIKE '%Command%' OR name LIKE '%Event%' OR name LIKE 'SHD%' ORDER BY name",
        as_dict=True,
    )

    # 2. Account permissions per role (read-only tabDocPerm read).
    roles = ['AIS Warehouse Keeper', 'Stock User', 'AIS Service Manager', 'Stock Manager', 'Accounts User', 'AIS Purchasing', 'Purchase Manager']
    perms = frappe.db.sql(
        "SELECT role, `read`, `select`, `write`, `create` FROM `tabDocPerm` WHERE parent='Account' AND role IN (%s)" % ','.join(['%s'] * len(roles)),
        tuple(roles), as_dict=True,
    )
    out['account_docperm'] = perms
    # Effective permission per user via has_permission (read-only evaluation).
    out['account_has_permission'] = {}
    for label, user in [('keeper', args.keeper), ('manager', args.manager), ('purchaser', args.purchaser)]:
        try:
            out['account_has_permission'][label] = {
                'user': user,
                'read': frappe.has_permission('Account', 'read', user=user),
                'select': frappe.has_permission('Account', 'select', user=user),
            }
        except Exception as e:
            out['account_has_permission'][label] = {'user': user, 'error': str(e)[:300]}

    # 3. SHD Command / SHD Event records mentioning this demand (latest 20 each).
    for dt in ['SHD Command', 'SHD Event']:
        try:
            recs = frappe.get_all(dt, fields=['*'], limit=20, order_by='modified desc')
            hits = []
            for r in recs:
                blob = json.dumps(r, default=str)
                if args.demand in blob or args.keeper in blob or args.manager in blob or args.purchaser in blob:
                    hits.append(r)
            out[dt] = {'found': len(recs), 'matching_demand_or_actor': hits}
        except Exception as e:
            out[dt] = {'error': str(e)[:300]}

    # 4. Purchase Receipt docs (native owner/modified_by).
    pr_list = [p.strip() for p in args.prs.split(',') if p.strip()]
    if pr_list:
        out['purchase_receipts'] = frappe.get_all(
            'Purchase Receipt',
            filters={'name': ['in', pr_list]},
            fields=['name', 'owner', 'modified_by', 'docstatus', 'is_return', 'supplier', 'company'],
            order_by='creation asc',
        )
        for pr in out['purchase_receipts']:
            items = frappe.get_all(
                'Purchase Receipt Item',
                filters={'parent': pr['name']},
                # NOTE: no 'accepted_qty' column on Purchase Receipt Item in
                # ERPNext 16.34.2 (accepted = qty - rejected_qty); the field
                # caused MySQL 1054 on the first actor-check run.
                fields=['item_code', 'warehouse', 'qty', 'rejected_qty'],
            )
            pr['items'] = items

    with open(args.output, 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=2, default=str, ensure_ascii=False)
    print(json.dumps(out, indent=2, default=str, ensure_ascii=False)[:3000])


if __name__ == '__main__':
    main()
