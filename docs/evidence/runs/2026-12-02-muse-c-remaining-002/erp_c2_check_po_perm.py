# Read-only native check: who can read the Purchase Order doctype?
# (Follows the MC06 close_purchase_supply dialog showing
# "Insufficient Permission for Purchase Order" for the manager.)
# Usage (bench python from the sites dir):
#   .../python erp_c2_check_po_perm.py --keeper <email> --manager <email>
#       --purchaser <email> --po PUR-ORD-2026-00007 --output <path.json>
import argparse
import json

import frappe


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--keeper', required=True)
    ap.add_argument('--manager', required=True)
    ap.add_argument('--purchaser', required=True)
    ap.add_argument('--po', required=True)
    ap.add_argument('--output', required=True)
    args = ap.parse_args()

    frappe.init(site='shd-test.final.localhost')
    frappe.connect()
    out = {'purchase_order': args.po}

    out['tabDocPerm_PurchaseOrder'] = frappe.db.sql(
        "SELECT role, `read`, `select`, `write`, `create`, `submit`, `cancel` "
        "FROM `tabDocPerm` WHERE parent='Purchase Order' ORDER BY role",
        as_dict=True,
    )
    out['users'] = {}
    for label, user in [('keeper', args.keeper), ('manager', args.manager), ('purchaser', args.purchaser)]:
        roles = frappe.get_roles(user)
        perms = {}
        for perm in ['read', 'select', 'write']:
            try:
                perms[perm] = frappe.has_permission('Purchase Order', perm, user=user)
            except Exception as e:
                perms[perm] = 'error: ' + str(e)[:200]
        out['users'][label] = {'user': user, 'roles': roles, 'purchase_order_permission': perms}
    po = frappe.db.get_value(
        'Purchase Order', args.po,
        ['name', 'owner', 'modified_by', 'docstatus', 'status', 'supplier', 'company'],
        as_dict=True,
    )
    out['po_doc'] = po
    with open(args.output, 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=2, default=str, ensure_ascii=False)
    print(json.dumps(out, indent=2, default=str, ensure_ascii=False)[:4000])


if __name__ == '__main__':
    main()
