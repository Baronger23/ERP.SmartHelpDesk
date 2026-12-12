"""Small web-app bootstrap and permission checked source navigation."""
import frappe
from frappe.utils import get_system_timezone

from smart_helpdesk.desk_queries import MODULES, _page_allowed
from smart_helpdesk.workspaces import access, require


def modules():
    if not access()["ops"]:
        return []
    return [{"id": key, "title": title, "route": route, "doctype": doctype,
             "description": description}
            for key, title, route, doctype, _, description in MODULES if _page_allowed(route)]


@frappe.whitelist(methods=["POST"])
def bootstrap():
    require("ops")
    from frappe.defaults import get_defaults
    user = frappe.get_user().load_user()
    # Only the component runtime needed for controls/dialogs; no Desk boot or
    # workspace startup. Native permission checks remain in each API.
    return {"user": user, "roles": frappe.get_roles(), "access": access(), "modules": modules(),
            "can_manage_roles": bool((frappe.session.user == "Administrator" or "System Manager" in frappe.get_roles())
                                     and frappe.has_permission("User", "read") and frappe.has_permission("User", "write")),
            "sysdefaults": get_defaults(), "time_zone": {"system": get_system_timezone(),
                "user": frappe.db.get_value("User", frappe.session.user, "time_zone") or get_system_timezone()},
            "lang": frappe.local.lang, "user_info": {}, "docs": [],
            "sitename": frappe.local.site}


@frappe.whitelist(methods=["POST"])
def users(query: str = "", offset: int = 0):
    require("ops")
    from smart_helpdesk.schema import ROLES
    from smart_helpdesk.workspace_native import role_admin
    role_admin()
    if type(offset) is not int or not 0 <= offset <= 100000 or not isinstance(query,str) or len(query) > 140:
        frappe.throw("Bộ lọc không hợp lệ.")
    rows = frappe.get_list("User", filters={"name":["not in",["Administrator","Guest"]]},
        or_filters=[["name","like","%"+query+"%"],["full_name","like","%"+query+"%"]] if query else None,
        fields=["name","full_name","enabled","user_type"], order_by="full_name, name",
        limit_start=offset, limit_page_length=21)
    from smart_helpdesk.workspaces import landing
    for row in rows[:20]:
        row["workspace_roles"] = [role for role in frappe.get_roles(row.name) if role in ROLES]
        from smart_helpdesk.workspace_native import MANAGED_NATIVE_ROLES
        row["managed_native_roles"] = sorted(set(frappe.get_roles(row.name)) & MANAGED_NATIVE_ROLES)
        row["landing"] = landing(row.name)
    return {"items":rows[:20],"has_more":len(rows)>20,"roles":ROLES}


def _module(doctype):
    for module in modules():
        if module["doctype"] == doctype:
            return module
    # Secondary source registers are tied to an allowed module, never caller
    # supplied SQL or arbitrary DocTypes.
    mapping = {
        "SHD Site": "M01", "SHD Contact Authority": "M10", "SHD Access Grant": "M10",
        "SHD Command": "M10", "SHD Event": "M10", "SHD Technician": "M03",
        "SHD Incident": "M02", "SHD Entitlement": "M02", "SHD Wait Interval": "M02",
        "SHD Work Source": "M03", "SHD Visit": "M03", "SHD Time Log": "M03", "SHD Acceptance": "M03",
        "SHD PM Plan": "M04", "SHD PM Occurrence": "M04", "SHD Finding": "M04",
        "SHD Material Use": "M05", "SHD Material Return": "M05", "SHD Material Plan Line": "M05",
        "SHD Stock Review": "M05", "SHD Compatibility": "M05", "Stock Entry": "M05", "Stock Reconciliation": "M05",
        "SHD Supply Allocation": "M06", "SHD Demand Supply": "M06", "Material Request": "M06",
        "Purchase Order": "M06", "Purchase Receipt": "M06", "SHD Charge": "M07",
        "Sales Invoice": "M07", "Payment Entry": "M07",
    }
    return next((row for row in modules() if row["id"] == mapping.get(doctype)), None)


@frappe.whitelist(methods=["POST"])
def records(doctype: str, offset: int = 0, query: str = ""):
    require("ops")
    if not _module(doctype) or not frappe.has_permission(doctype, "read"):
        frappe.throw("Hồ sơ ngoài quyền truy cập.", frappe.PermissionError)
    if type(offset) is not int or not 0 <= offset <= 100000 or not isinstance(query, str) or len(query) > 200:
        frappe.throw("Bộ lọc không hợp lệ.")
    meta = frappe.get_meta(doctype)
    fields = ["name"] + [key for key in ("subject", "title", "equipment_code", "scope", "status", "customer", "modified")
                         if meta.has_field(key)]
    search = [[field, "like", "%" + query + "%"] for field in fields if field not in {"modified", "status"}] if query else None
    rows = frappe.get_list(doctype, fields=fields, or_filters=search, order_by="modified desc, name",
                           limit_start=offset, limit_page_length=21)
    return {"items": rows[:20], "has_more": len(rows) > 20, "offset": offset, "fields": fields}


@frappe.whitelist(methods=["POST"])
def record(doctype: str, name: str):
    require("ops")
    if not _module(doctype):
        frappe.throw("Hồ sơ ngoài quyền truy cập.", frappe.PermissionError)
    return source_record(doctype, name)


def source_record(doctype, name):
    """Shared field-safe projection; callers must authorize their source allowlist."""
    # Apply native document and field-level permissions, including child/native
    # stock/accounting scope. Never return get_doc as-is.
    doc = frappe.get_doc(doctype, name)
    doc.check_permission("read")
    doc.apply_fieldlevel_read_permissions()
    permitted = set(doc.meta.get_permitted_fieldnames())
    # Native field masking can replace a forbidden Currency field with zero.
    # Omit forbidden fields entirely so a source view never presents that zero
    # as an actual cost or exposes metadata for a restricted field.
    forbidden = {field.fieldname for field in doc.meta.fields if field.fieldname not in permitted}
    doc = {key: value for key, value in doc.as_dict().items() if key not in forbidden}
    columns = {"item_code","item_name","qty","uom","rate","amount","warehouse","s_warehouse","t_warehouse",
               "current_qty","valuation_rate","reference_doctype","reference_name","allocated_amount"}
    return {"doc": doc, "can_submit": bool(frappe.has_permission(doctype, "submit", doc=frappe.get_doc(doctype, name))), "fields": [
        {"fieldname": field.fieldname, "label": field.label, "fieldtype": field.fieldtype, "options": field.options,
         "columns": [{"fieldname":child.fieldname,"label":child.label} for child in frappe.get_meta(field.options).fields
                     if child.fieldname in columns and not child.hidden] if field.fieldtype == "Table" else []}
        for field in frappe.get_meta(doctype).fields if field.fieldname in doc and not field.hidden
        and field.fieldtype not in {"Password", "Attach", "Attach Image"}
    ]}
