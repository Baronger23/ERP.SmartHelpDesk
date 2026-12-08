"""Apply SHD scope to native documents carrying a service origin."""
import frappe
from frappe.utils import get_datetime, now_datetime

from smart_helpdesk.core import scope
from smart_helpdesk.security import grants, permits, query_conditions

ORIGINS = {
    "Stock Entry": ("custom_shd_work_order", "SHD Work Order", "Inventory"),
    "Sales Invoice": ("custom_shd_work_order", "SHD Work Order", "Finance"),
    "Material Request": ("custom_shd_demand", "SHD Demand", "Inventory"),
    "Purchase Order": ("custom_shd_demand", "SHD Demand", "Inventory"),
    "Purchase Receipt": ("custom_shd_demand", "SHD Demand", "Inventory"),
}


def has_permission(doc, user=None, ptype=None, **kwargs):
    field, parent_type, resource = ORIGINS[doc.doctype]
    if not doc.get(field):
        return True
    parent = frappe.get_doc(parent_type, doc.get(field))
    proxy_type = "SHD Estimate" if resource == "Finance" else "SHD Reservation"
    action = "read" if ptype in (None, "read", "select", "print", "export") else "operate"
    if not permits(parent, user=user):
        return False
    warehouses = {parent.get("warehouse")}
    if doc.doctype == "Stock Entry":
        warehouses = {row.get(field) for row in doc.items for field in ("s_warehouse", "t_warehouse") if row.get(field)}
    for warehouse in warehouses:
        proxy = frappe._dict(doctype=proxy_type, **scope(parent), warehouse=warehouse,
                             work_order=parent.name if parent_type == "SHD Work Order" else parent.get("work_order"))
        if not permits(proxy, action=action, user=user):
            return False
    return True  # Frappe combines this result with native DocPerm checks.


def conditions(doctype, user=None):
    field, parent_type, resource = ORIGINS[doctype]
    parent_scope = query_conditions(parent_type, user) or "1=1"
    table = "`tab" + doctype + "`"
    if doctype == "Stock Entry":
        wh_conditions = []
        for column in ("s_warehouse", "t_warehouse"):
            alternatives = []
            for grant in grants(user):
                if grant.resource_type not in ("Inventory", "All") or "read" not in grant.actions.split(","):
                    continue
                if grant.valid_until and get_datetime(grant.valid_until) <= now_datetime():
                    continue
                conditions = ["`tabSHD Work Order`.company=" + frappe.db.escape(grant.company)]
                for key in ("customer", "site"):
                    if grant.get(key):
                        conditions.append("`tabSHD Work Order`." + key + "=" + frappe.db.escape(grant.get(key)))
                if grant.warehouse:
                    conditions.append("sed." + column + "=" + frappe.db.escape(grant.warehouse))
                alternatives.append("(" + " AND ".join(conditions) + ")")
            allowed = " OR ".join(alternatives) or "1=0"
            wh_conditions.append(f"(COALESCE(sed.{column},'')<>'' AND NOT ({allowed}))")
        proxy_scope = ("NOT EXISTS (SELECT 1 FROM `tabStock Entry Detail` sed WHERE sed.parent="
                       + table + ".name AND (" + " OR ".join(wh_conditions) + "))")
        if (user or frappe.session.user) == "Administrator":
            proxy_scope = "1=1"
    else:
        proxy_type = "SHD Estimate" if resource == "Finance" else "SHD Reservation"
        proxy_scope = (query_conditions(proxy_type, user) or "1=1").replace(
            "`tab" + proxy_type + "`", "`tab" + parent_type + "`")
        if parent_type == "SHD Work Order":
            proxy_scope = proxy_scope.replace("`tabSHD Work Order`.work_order IN", "`tabSHD Work Order`.name IN")
    return (f"(COALESCE({table}.`{field}`,'')='' OR {table}.`{field}` IN "
            f"(SELECT name FROM `tab{parent_type}` WHERE ({parent_scope}) AND ({proxy_scope})))")


def _query(doctype):
    def apply(user=None):
        return conditions(doctype, user)
    return apply


for _doctype in ORIGINS:
    globals()["query_" + _doctype.lower().replace(" ", "_")] = _query(_doctype)


def payment_has_permission(doc, user=None, ptype=None, **kwargs):
    for row in doc.get("references") or []:
        if row.reference_doctype == "Sales Invoice":
            invoice = frappe.get_doc("Sales Invoice", row.reference_name)
            if invoice.get("custom_shd_work_order") and not has_permission(invoice, user=user, ptype=ptype):
                return False
    return True


def query_payment_entry(user=None):
    invoice_conditions = conditions("Sales Invoice", user)
    return ("NOT EXISTS (SELECT 1 FROM `tabPayment Entry Reference` per "
            "JOIN `tabSales Invoice` ON `tabSales Invoice`.name=per.reference_name "
            "WHERE per.parent=`tabPayment Entry`.name AND per.reference_doctype='Sales Invoice' "
            "AND NOT (" + invoice_conditions + "))")
