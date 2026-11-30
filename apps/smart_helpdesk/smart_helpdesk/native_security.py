"""Native ERP permissions remain required; SHD links add scope restrictions."""
import frappe

from smart_helpdesk.core import scope
from smart_helpdesk.security import grants, permits, query_conditions, roles

PURCHASE = {"Material Request": "Material Request Item", "Purchase Order": "Purchase Order Item",
            "Purchase Receipt": "Purchase Receipt Item"}
NATIVE = {"Sales Invoice", "Stock Entry", "Payment Entry", "Stock Reconciliation", *PURCHASE}


def is_service_document(doc):
    if doc.get("custom_shd_work_order") or doc.get("custom_shd_demand"):
        return True
    if doc.doctype == "Payment Entry":
        return any(row.reference_doctype == "Sales Invoice" and frappe.db.get_value(
            "Sales Invoice", row.reference_name, "custom_shd_work_order") for row in doc.get("references") or [])
    return doc.doctype == "Stock Reconciliation" and frappe.db.exists("DocType", "SHD Stock Review") and bool(
        frappe.db.exists("SHD Stock Review", {"reconciliation": doc.name}))


def _finance(wo, action, user):
    return permits(frappe._dict(doctype="SHD Charge", **scope(wo), work_order=wo.name), action, user)


def _inventory(wo, warehouse, action, user):
    return not warehouse or permits(frappe._dict(doctype="SHD Reservation", **scope(wo),
        work_order=wo.name, warehouse=warehouse), action, user)


def has_permission(doc, user=None, permission_type=None, ptype=None, **kwargs):
    permission_type = permission_type or ptype
    user = user or frappe.session.user
    if user == "Administrator":
        return True
    action = "read" if permission_type in (None, "read", "select", "print", "export") else "operate"
    wo = None
    if doc.doctype == "Stock Reconciliation":
        if doc.get("custom_shd_work_order"):
            wo = frappe.get_doc("SHD Work Order", doc.custom_shd_work_order)
        review = frappe.db.get_value("SHD Stock Review", {"reconciliation": doc.name}, "name")
        if review:
            record = frappe.get_doc("SHD Stock Review", review)
            if not permits(record, action, user):
                return False
            wo = frappe.get_doc("SHD Work Order", record.work_order)
        elif not wo and "AIS Warehouse Keeper" in roles(user) and "Stock Manager" not in roles(user):
            return False
    elif doc.doctype in ("Stock Entry", "Sales Invoice") and doc.get("custom_shd_work_order"):
        wo = frappe.get_doc("SHD Work Order", doc.custom_shd_work_order)
    elif doc.doctype in PURCHASE and doc.get("custom_shd_demand"):
        demand = frappe.get_doc("SHD Demand", doc.custom_shd_demand)
        if not permits(demand, action, user):
            return False
        wo = frappe.get_doc("SHD Work Order", demand.work_order)
    elif doc.doctype == "Payment Entry":
        for row in doc.get("references") or []:
            if row.reference_doctype != "Sales Invoice":
                continue
            invoice = frappe.get_doc("Sales Invoice", row.reference_name)
            if invoice.get("custom_shd_work_order"):
                source = frappe.get_doc("SHD Work Order", invoice.custom_shd_work_order)
                if not permits(source, action, user) or not _finance(source, action, user):
                    return False
        return True
    if not wo:
        return True
    pending_mapping = doc.is_new() and permission_type == "create" and not doc.company
    if (doc.company != wo.company and not pending_mapping) or not permits(wo, action, user):
        return False
    if doc.doctype == "Sales Invoice":
        return True if doc.customer == wo.customer and _finance(wo, action, user) else False
    if doc.doctype == "Stock Entry" and "AIS Field Technician" in roles(user) and not roles(user).intersection(
        {"AIS Service Manager", "AIS Billing Accountant", "AIS Warehouse Keeper"}
    ):
        # Native entry exposes valuation fields; technicians use Material Use
        # and the narrow supply API instead of a native cost-bearing form.
        return False
    for row in doc.get("items") or []:
        for field in ("warehouse", "s_warehouse", "t_warehouse", "rejected_warehouse"):
            if not _inventory(wo, row.get(field), action, user):
                return False
    return True  # Frappe v16 controller hooks can only deny; native roles still apply.


def _grant_sql(resource, alias, user, warehouse=None):
    from frappe.utils import get_datetime, now_datetime
    clauses = []
    if resource == "Finance" and not roles(user).intersection({"AIS Service Manager", "AIS Billing Accountant"}):
        return "1=0"
    for grant in grants(user):
        if grant.resource_type not in ("All", resource) or "read" not in {a.strip() for a in grant.actions.split(",")}:
            continue
        if grant.valid_until and get_datetime(grant.valid_until) <= now_datetime():
            continue
        conditions = [f"{alias}.company={frappe.db.escape(grant.company)}"]
        for key in ("customer", "site"):
            if grant.get(key):
                conditions.append(f"{alias}.`{key}`={frappe.db.escape(grant.get(key))}")
        if grant.warehouse:
            conditions.append(f"{warehouse}={frappe.db.escape(grant.warehouse)}" if warehouse else "1=0")
        clauses.append("(" + " AND ".join(conditions) + ")")
    return "(" + " OR ".join(clauses) + ")" if clauses else "1=0"


def _allowed_order(user, finance=False):
    service = query_conditions("SHD Work Order", user).replace("`tabSHD Work Order`", "w") or "1=1"
    return f"({service})" + (" AND " + _grant_sql("Finance", "w", user) if finance else "")


def query(doctype, user=None):
    user = user or frappe.session.user
    if user == "Administrator":
        return ""
    table = "`tab" + doctype + "`"
    if doctype == "Stock Reconciliation":
        reviewed = f"""NOT EXISTS (SELECT 1 FROM `tabSHD Stock Review` r
            WHERE r.reconciliation={table}.name AND NOT EXISTS
            (SELECT 1 FROM `tabSHD Work Order` w WHERE w.name=r.work_order
            AND {_allowed_order(user)} AND NOT EXISTS
            (SELECT 1 FROM `tabStock Reconciliation Item` i WHERE i.parent={table}.name
            AND NOT ({_grant_sql('Inventory', 'w', user, 'i.warehouse')}))))"""
        tagged = f"""(COALESCE({table}.custom_shd_work_order,'')='' OR EXISTS
            (SELECT 1 FROM `tabSHD Work Order` w WHERE w.name={table}.custom_shd_work_order
            AND w.company={table}.company AND {_allowed_order(user)} AND NOT EXISTS
            (SELECT 1 FROM `tabStock Reconciliation Item` i WHERE i.parent={table}.name
            AND NOT ({_grant_sql('Inventory', 'w', user, 'i.warehouse')}))))"""
        if "AIS Warehouse Keeper" in roles(user) and "Stock Manager" not in roles(user):
            tagged += f" AND (COALESCE({table}.custom_shd_work_order,'')<>'' OR EXISTS (SELECT 1 FROM `tabSHD Stock Review` r WHERE r.reconciliation={table}.name))"
        return f"({reviewed}) AND ({tagged})"
    if doctype == "Payment Entry":
        return f"""NOT EXISTS (SELECT 1 FROM `tabPayment Entry Reference` pr
            JOIN `tabSales Invoice` si ON si.name=pr.reference_name AND pr.reference_doctype='Sales Invoice'
            WHERE pr.parent={table}.name AND COALESCE(si.custom_shd_work_order,'')<>''
            AND NOT EXISTS (SELECT 1 FROM `tabSHD Work Order` w
            WHERE w.name=si.custom_shd_work_order AND {_allowed_order(user, True)}))"""
    column = "custom_shd_demand" if doctype in PURCHASE else "custom_shd_work_order"
    if not frappe.get_meta(doctype).has_field(column):
        return ""
    if doctype == "Sales Invoice":
        return f"""(COALESCE({table}.{column},'')='' OR EXISTS (SELECT 1 FROM `tabSHD Work Order` w
            WHERE w.name={table}.{column} AND w.company={table}.company AND w.customer={table}.customer
            AND {_allowed_order(user, True)}))"""
    if doctype == "Stock Entry":
        if "AIS Field Technician" in roles(user) and not roles(user).intersection({"AIS Service Manager", "AIS Billing Accountant", "AIS Warehouse Keeper"}):
            return f"COALESCE({table}.{column},'')=''"
        child, warehouses = "Stock Entry Detail", ("s_warehouse", "t_warehouse")
        source = f"w.name={table}.{column}"
        join = ""
    else:
        child = PURCHASE[doctype]
        warehouses = ("warehouse", "rejected_warehouse") if doctype == "Purchase Receipt" else ("warehouse",)
        source = f"dem.name={table}.{column} AND w.name=dem.work_order"
        join = ", `tabSHD Demand` dem"
    unauthorized = " OR ".join(f"(COALESCE(i.{field},'')<>'' AND NOT ({_grant_sql('Inventory', 'w', user, 'i.'+field)}))" for field in warehouses)
    return f"""(COALESCE({table}.{column},'')='' OR EXISTS (SELECT 1 FROM `tabSHD Work Order` w{join}
        WHERE {source} AND w.company={table}.company AND {_allowed_order(user)}
        AND NOT EXISTS (SELECT 1 FROM `tab{child}` i WHERE i.parent={table}.name AND ({unauthorized}))))"""


def _make_query(doctype):
    return lambda user=None: query(doctype, user)


for _doctype in NATIVE:
    globals()["query_" + _doctype.lower().replace(" ", "_")] = _make_query(_doctype)
