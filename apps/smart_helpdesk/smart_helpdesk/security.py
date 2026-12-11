"""Fail-closed scope checks shared by commands, lists, forms and file attachments."""
import json

import frappe
from frappe.utils import get_datetime, now_datetime

from smart_helpdesk.schema import AGENT_RECORDS, INTERNAL, KNOWLEDGE_INDEX_RECORDS, SCHEMAS, SENSITIVE


KNOWLEDGE_HISTORY_ROLES = {"AIS Knowledge Reviewer", "AIS Service Manager"}
KNOWLEDGE_STAFF_ROLES = KNOWLEDGE_HISTORY_ROLES | {"AIS Dispatcher", "AIS Field Technician", "AIS Warehouse Keeper", "AIS Purchasing", "AIS Billing Accountant"}


def _knowledge_read_allowed(doc, user_roles):
    """Publication is a read boundary, including native forms and attachments."""
    if not user_roles & KNOWLEDGE_STAFF_ROLES:
        return False
    if user_roles & KNOWLEDGE_HISTORY_ROLES:
        return True  # Scope and source-WO checks still apply in permits/query_conditions.
    if doc.get("status") != "Published" or not doc.get("effective_from") or not doc.get("effective_until"):
        return False
    try:
        return get_datetime(doc.effective_from) <= now_datetime() < get_datetime(doc.effective_until)
    except (TypeError, ValueError):
        return False


def roles(user=None):
    return set(frappe.get_roles(user or frappe.session.user))


def grants(user=None):
    from smart_helpdesk.customer_access import actor_policy, grant_issue
    user = user or frappe.session.user
    customer, unsafe = actor_policy(user)
    if unsafe:
        return []
    suffix = " FOR UPDATE" if frappe.flags.shd_command else ""
    rows = frappe.db.sql("SELECT company,customer,site,warehouse,resource_type,actions,valid_until FROM `tabSHD Access Grant` WHERE user=%s AND status='Active'" + suffix,
                         user, as_dict=True)
    return [row for row in rows if not customer or not grant_issue(row, user=user)]


def resource_type(doctype):
    if doctype in KNOWLEDGE_INDEX_RECORDS:
        return "Knowledge"
    if doctype in INTERNAL:
        return "Administration" if doctype != "SHD Technician" else "Service"
    if doctype in ("SHD Reservation", "SHD Material Use", "SHD Demand", "SHD Compatibility",
                   "SHD Material Plan Line", "SHD Material Return", "SHD Stock Review",
                   "SHD Supply Allocation", "SHD Demand Supply"):
        return "Inventory"
    if doctype in ("SHD Charge", "SHD Estimate", "SHD KPI Snapshot"):
        return "Finance"
    if doctype in ("SHD Knowledge", "SHD AI Run"):
        return "Knowledge"
    return "Service"


def permits(doc, action="read", user=None):
    user = user or frappe.session.user
    if user == "Administrator":
        return True
    if user == "Guest":
        return False
    if not frappe.db.get_value("User", user, "enabled"):
        return False
    user_roles = roles(user)
    if doc.doctype == "SHD Knowledge" and action == "read" and not _knowledge_read_allowed(doc, user_roles):
        return False
    if doc.doctype == "SHD Knowledge" and action != "read" and doc.status == "Draft" and not user_roles & KNOWLEDGE_HISTORY_ROLES:
        if doc.owner!=user and not (not doc.name and frappe.flags.shd_command_type=="register"):
            return False
    if doc.doctype in AGENT_RECORDS:
        from smart_helpdesk.agent_policy import intents_for
        parent = doc if doc.doctype == "SHD Agent Run" else frappe.db.get_value(
            "SHD Agent Run", doc.run, ["actor", "intent", "company", "customer", "site"], as_dict=True)
        if not parent or parent.intent not in intents_for(user_roles):
            return False
        if parent.actor != user and "AIS Service Manager" not in user_roles:
            return False
        if any(doc.get(key) != parent.get(key) for key in ("company", "customer", "site")):
            return False
    if doc.doctype in KNOWLEDGE_INDEX_RECORDS:
        parent = frappe.get_doc("SHD Knowledge", doc.knowledge)
        if not permits(parent, action, user):
            return False
        if not user_roles & {"AIS Service Manager", "AIS Knowledge Reviewer"}:
            if parent.status != "Published" or not get_datetime(parent.effective_from) <= now_datetime() < get_datetime(parent.effective_until):
                return False
            generation = doc if doc.doctype == "SHD Knowledge Generation" else frappe.get_doc("SHD Knowledge Generation", doc.generation)
            if generation.status != "Active":
                return False
    if doc.doctype == "SHD AI Run" and doc.actor != user and "AIS Service Manager" not in user_roles:
        return False
    if doc.doctype in SENSITIVE and not user_roles & {"AIS Service Manager", "AIS Billing Accountant"}:
        return False
    if doc.doctype in INTERNAL and "AIS Service Manager" not in user_roles and not (
            doc.doctype == "SHD Technician" and "AIS Dispatcher" in user_roles):
        return False
    for grant in grants(user):
        if grant.resource_type not in ("All", resource_type(doc.doctype)):
            continue
        if grant.valid_until and get_datetime(grant.valid_until) <= now_datetime():
            continue
        actions = {x.strip() for x in grant.actions.split(",")}
        if action not in actions:
            continue
        if grant.company != doc.get("company"):
            continue
        if any(grant.get(key) and grant.get(key) != (doc.name if key == "site" and doc.doctype == "SHD Site" else doc.get(key))
               for key in ("customer", "site", "warehouse")):
            continue
        if "AIS Field Technician" in user_roles and not user_roles & {"AIS Service Manager", "AIS Dispatcher"}:
            wo = doc.name if doc.doctype == "SHD Work Order" else doc.get("work_order")
            if wo and frappe.db.get_value("SHD Work Order", wo, "technician") != user:
                continue
        if doc.doctype == "SHD Knowledge" and doc.get("lesson_work_order"):
            source = frappe.get_doc("SHD Work Order", doc.lesson_work_order)
            if not permits(source, "read", user) or any(source.get(k) != doc.get(k) for k in ("company", "customer", "site")):
                continue
        return True
    return False


def require(doc, action="read"):
    if not permits(doc, action):
        frappe.throw("Resource unavailable or outside your operational scope", frappe.PermissionError)
    if frappe.flags.shd_command and doc.get("name") and doc.doctype != "SHD Command":
        checks = frappe.flags.shd_access_checks
        if checks is not None:
            entry = {"doctype": doc.doctype, "name": doc.name, "action": action}
            if entry not in checks:
                checks.append(entry)


def has_permission(doc, user=None, permission_type=None, ptype=None, **kwargs):
    permission_type = permission_type or ptype
    if permission_type not in (None, "read", "select"):
        return False
    return permits(doc, user=user)


def notification_has_permission(doc, user=None, permission_type=None, **kwargs):
    user = user or frappe.session.user
    if user == "Administrator":
        return None
    if doc.get("app") != "smart_helpdesk":
        return None
    if user == "Guest" or doc.get("for_user") != user:
        return False
    dt, dn = doc.get("document_type"), doc.get("document_name")
    if dt in SCHEMAS and dn and frappe.db.exists(dt, dn):
        return permits(frappe.get_doc(dt, dn), "read", user=user)
    return None


def query_notification_log(user=None):
    """Filter native Notification Log queries so revoked SHD alerts cannot leak via Desk bell or get_list."""
    user = user or frappe.session.user
    if user == "Administrator":
        return ""
    if user == "Guest":
        return "1=0"
    user_esc = frappe.db.escape(user)
    rows = frappe.get_all(
        "Notification Log",
        filters={"for_user": user, "app": "smart_helpdesk"},
        fields=["name", "document_type", "document_name", "custom_shd_alert_meta"],
    )
    allowed_names = []
    perm_cache = {}
    for row in rows:
        dt, dn = row.get("document_type"), row.get("document_name")
        if dt in SCHEMAS and dn:
            key = (dt, dn)
            if key not in perm_cache:
                if not frappe.db.exists(dt, dn):
                    perm_cache[key] = False
                else:
                    perm_cache[key] = permits(frappe.get_doc(dt, dn), "read", user=user)
            if perm_cache[key]:
                allowed_names.append(row["name"])
        else:
            raw_meta = row.get("custom_shd_alert_meta")
            meta = {}
            if isinstance(raw_meta, str) and raw_meta:
                try:
                    meta = json.loads(raw_meta)
                except ValueError:
                    meta = {}
            elif isinstance(raw_meta, dict):
                meta = raw_meta
            if isinstance(meta, dict) and meta.get("company"):
                proxy = frappe._dict(
                    doctype="SHD Request",
                    company=meta.get("company"),
                    customer=meta.get("customer"),
                    site=meta.get("site"),
                )
                if not permits(proxy, "read", user=user):
                    continue
            allowed_names.append(row["name"])

    if allowed_names:
        in_sql = ", ".join(frappe.db.escape(name) for name in allowed_names)
        shd_cond = f"`tabNotification Log`.name IN ({in_sql})"
    else:
        shd_cond = "1=0"
    return (
        f"(`tabNotification Log`.for_user={user_esc} AND ("
        f"IFNULL(`tabNotification Log`.app, '') != 'smart_helpdesk' OR ({shd_cond})))"
    )


def query_conditions(doctype, user=None):
    user = user or frappe.session.user
    if user == "Administrator":
        return ""
    if user == "Guest":
        return "1=0"
    if not frappe.db.get_value("User", user, "enabled"):
        return "1=0"
    user_roles = roles(user)
    actor_condition = ""
    if doctype in KNOWLEDGE_INDEX_RECORDS | {"SHD Knowledge"} and not user_roles & KNOWLEDGE_STAFF_ROLES:
        return "1=0"
    if doctype=="SHD Knowledge" and not user_roles & {"AIS Service Manager","AIS Knowledge Reviewer"}:
        actor_condition=" AND (`tabSHD Knowledge`.status!='Draft' OR `tabSHD Knowledge`.owner="+frappe.db.escape(user)+")"
    if doctype in AGENT_RECORDS:
        from smart_helpdesk.agent_policy import intents_for
        allowed = intents_for(user_roles)
        if not allowed:
            return "1=0"
        intent_sql = ",".join(frappe.db.escape(value) for value in sorted(allowed))
        own_sql = "" if "AIS Service Manager" in user_roles else " AND actor=" + frappe.db.escape(user)
        if doctype == "SHD Agent Run":
            actor_condition = f" AND `tabSHD Agent Run`.intent IN ({intent_sql})" + own_sql
        else:
            actor_condition = f" AND `tab{doctype}`.run IN (SELECT name FROM `tabSHD Agent Run` WHERE intent IN ({intent_sql}){own_sql})"
    if doctype in KNOWLEDGE_INDEX_RECORDS and not user_roles & {"AIS Service Manager", "AIS Knowledge Reviewer"}:
        now = frappe.db.escape(str(now_datetime()))
        actor_condition += (f" AND `tab{doctype}`.knowledge IN (SELECT name FROM `tabSHD Knowledge` WHERE status='Published'"
                            f" AND effective_from <= {now} AND effective_until > {now})")
        actor_condition += (f" AND `tab{doctype}`.status='Active'" if doctype == "SHD Knowledge Generation" else
                            f" AND `tab{doctype}`.generation IN (SELECT name FROM `tabSHD Knowledge Generation` WHERE status='Active')")
    if doctype == "SHD AI Run" and "AIS Service Manager" not in user_roles:
        actor_condition = " AND `tabSHD AI Run`.actor=" + frappe.db.escape(user)
    if doctype in SENSITIVE and not user_roles & {"AIS Service Manager", "AIS Billing Accountant"}:
        return "1=0"
    if doctype in INTERNAL and "AIS Service Manager" not in user_roles and not (
            doctype == "SHD Technician" and "AIS Dispatcher" in user_roles):
        return "1=0"
    table = "`tab" + doctype + "`"
    meta = frappe.get_meta(doctype)
    alternatives = []
    for grant in grants(user):
        if grant.resource_type not in ("All", resource_type(doctype)):
            continue
        if "read" not in {a.strip() for a in grant.actions.split(",")} or grant.valid_until and get_datetime(grant.valid_until) <= now_datetime():
            continue
        conditions = [table + ".company=" + frappe.db.escape(grant.company)]
        for key in ("customer", "site", "warehouse"):
            if not grant.get(key):
                continue
            column = "name" if key == "site" and doctype == "SHD Site" else key
            conditions.append(table + ".`" + column + "`=" + frappe.db.escape(grant.get(key)) if column == "name" or meta.has_field(column) else "1=0")
        alternatives.append("(" + " AND ".join(conditions) + ")")
    condition = "(" + " OR ".join(alternatives) + ")" if alternatives else "1=0"
    if "AIS Field Technician" in user_roles and not user_roles & {"AIS Service Manager", "AIS Dispatcher"}:
        if doctype == "SHD Work Order":
            condition += " AND " + table + ".technician=" + frappe.db.escape(user)
        elif meta.has_field("work_order"):
            condition += " AND " + table + ".work_order IN (SELECT name FROM `tabSHD Work Order` WHERE technician=" + frappe.db.escape(user) + ")"
    if doctype == "SHD Knowledge":
        if not user_roles & KNOWLEDGE_HISTORY_ROLES:
            at = frappe.db.escape(str(now_datetime()))
            condition += " AND " + table + ".status='Published' AND " + table + ".effective_from<=" + at + " AND " + table + ".effective_until>" + at
        source_condition = query_conditions("SHD Work Order", user)
        same_scope = " AND ".join("COALESCE(`tabSHD Work Order`." + key + ",'')=COALESCE(" + table + "." + key + ",'')" for key in ("company", "customer", "site"))
        condition += " AND (COALESCE(" + table + ".lesson_work_order,'')='' OR " + table + ".lesson_work_order IN (SELECT name FROM `tabSHD Work Order` WHERE (" + (source_condition or "1=1") + ") AND " + same_scope + "))"
    return condition + actor_condition


def protect_file(doc, method=None):
    previous = doc.get_doc_before_save()
    if previous and (previous.attached_to_doctype, previous.attached_to_name) != (doc.attached_to_doctype, doc.attached_to_name):
        protected = previous.attached_to_doctype in SCHEMAS
        if not protected and previous.attached_to_doctype in {
            "Sales Invoice", "Stock Entry", "Payment Entry", "Material Request", "Purchase Order", "Purchase Receipt", "Stock Reconciliation"
        } and previous.attached_to_name:
            from smart_helpdesk.native_security import is_service_document
            parent = frappe.get_doc(previous.attached_to_doctype, previous.attached_to_name)
            protected = is_service_document(parent)
        if protected:
            frappe.throw("Service evidence cannot be detached or reassigned; retain its private source history")
    if doc.attached_to_doctype in SCHEMAS:
        parent = frappe.get_doc(doc.attached_to_doctype, doc.attached_to_name)
        require(parent, "read")
        if not doc.is_private:
            frappe.throw("Service files must be private and attached to an authorized record")
    else:
        from smart_helpdesk.native_security import NATIVE, has_permission as native_permission, is_service_document
        if doc.attached_to_doctype in NATIVE and doc.attached_to_name:
            parent = frappe.get_doc(doc.attached_to_doctype, doc.attached_to_name)
            if is_service_document(parent):
                if native_permission(parent, permission_type="read") is False or not parent.has_permission("read"):
                    frappe.throw("Resource unavailable", frappe.PermissionError)
                if not doc.is_private:
                    frappe.throw("Files attached to service documents must be private")


def guard_write(doc, method=None):
    if doc.doctype == "SHD Access Grant":
        from smart_helpdesk.customer_access import validate_grant
        validate_grant(doc)
    if doc.doctype not in SCHEMAS:
        previous = doc.get_doc_before_save()
        if previous:
            for field in ("custom_shd_work_order", "custom_shd_demand"):
                if previous.get(field) and previous.get(field) != doc.get(field):
                    frappe.throw("Service document origin cannot be removed or changed")
        return
    if not (frappe.flags.shd_command or frappe.flags.shd_install):
        frappe.throw("Use Smart Helpdesk business commands; direct writes bypass workflow", frappe.PermissionError)
    for field in doc.meta.fields:
        if field.fieldtype == "JSON" and isinstance(doc.get(field.fieldname), (dict, list)):
            doc.set(field.fieldname, frappe.as_json(doc.get(field.fieldname)))


def guard_delete(doc, method=None):
    if doc.doctype in SCHEMAS and not frappe.flags.shd_install:
        frappe.throw("Operational history cannot be deleted", frappe.PermissionError)


def has_effective_authority(doc, kind, amount=0, for_update=False):
    lock = " FOR UPDATE" if for_update else ""
    rows = frappe.db.sql("""SELECT valid_from, valid_until, amount_limit FROM `tabSHD Contact Authority`
        WHERE user=%s AND company=%s AND customer=%s AND site=%s AND authority=%s AND status='Active'""" + lock,
        (frappe.session.user, doc.company, doc.customer, doc.site, kind), as_dict=True)
    now = now_datetime()
    return any(get_datetime(r.valid_from) <= now < get_datetime(r.valid_until) and
               (kind != "Approve Cost" or float(r.amount_limit or 0) >= float(amount)) for r in rows)


def authority(doc, kind, amount=0):
    if not has_effective_authority(doc, kind, amount, for_update=True):
        frappe.throw("No effective customer authority for this decision", frappe.PermissionError)


def _make_query(doctype):
    def query(user=None):
        return query_conditions(doctype, user)
    return query


for _doctype in SCHEMAS:
    globals()["query_" + _doctype[4:].lower().replace(" ", "_")] = _make_query(_doctype)
