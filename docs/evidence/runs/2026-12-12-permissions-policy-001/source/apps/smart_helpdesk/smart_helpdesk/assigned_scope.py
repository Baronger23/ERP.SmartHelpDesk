"""One assignment predicate for technician document reads and list queries."""
import frappe

from smart_helpdesk.schema import ROLES, SCHEMAS


def assigned_technician(user_roles):
    return set(user_roles).intersection(set(ROLES) - {"AIS Customer Portal"}) == {"AIS Field Technician"}


def condition(doctype, user, field):
    """field renders an outer field either as a SQL column or an escaped value."""
    who = frappe.db.escape(user)
    work = f"SELECT aw.name FROM `tabSHD Work Order` aw WHERE aw.technician={who}"
    sources = f"SELECT aw.source FROM `tabSHD Work Order` aw WHERE aw.technician={who}"
    incidents = f"SELECT axs.incident FROM `tabSHD Work Source` axs WHERE axs.name IN ({sources})"
    periods = f"SELECT axs.pm_occurrence FROM `tabSHD Work Source` axs WHERE axs.name IN ({sources})"
    requests = (f"SELECT ar.name FROM `tabSHD Request` ar WHERE ar.incident IN ({incidents}) "
                f"OR ar.name IN (SELECT axs.request FROM `tabSHD Work Source` axs WHERE axs.name IN ({sources}))")
    equipment = (f"SELECT ai.equipment FROM `tabSHD Incident` ai WHERE ai.name IN ({incidents}) UNION "
                 f"SELECT ap.equipment FROM `tabSHD PM Occurrence` ap WHERE ap.name IN ({periods}) UNION "
                 f"SELECT ar.equipment FROM `tabSHD Request` ar WHERE ar.name IN ({requests})")
    if doctype == "SHD Work Order":
        return field("technician") + "=" + who
    if any(row["fieldname"] == "work_order" for row in SCHEMAS.get(doctype, [])):
        return field("work_order") + f" IN ({work})"
    relations = {
        "SHD Work Source": ("name", sources), "SHD Request": ("name", requests),
        "SHD Incident": ("name", incidents), "SHD Equipment": ("name", equipment),
        "SHD Site": ("name", f"SELECT aw.site FROM `tabSHD Work Order` aw WHERE aw.technician={who}"),
        "SHD PM Occurrence": ("name", periods),
        "SHD PM Plan": ("name", f"SELECT ap.plan FROM `tabSHD PM Occurrence` ap WHERE ap.name IN ({periods})"),
        "SHD Wait Interval": ("request", requests),
        "SHD Entitlement": ("name", f"SELECT ar.entitlement FROM `tabSHD Request` ar WHERE ar.name IN ({requests})"),
        "SHD Agreement": ("name", f"SELECT ae.agreement FROM `tabSHD Entitlement` ae WHERE ae.name IN "
                          f"(SELECT ar.entitlement FROM `tabSHD Request` ar WHERE ar.name IN ({requests}))"),
        "SHD Compatibility": ("model", f"SELECT aq.model FROM `tabSHD Equipment` aq WHERE aq.name IN ({equipment})"),
    }
    if doctype == "SHD Finding":
        return f"({field('pm_occurrence')} IN ({periods}) OR {field('incident')} IN ({incidents}))"
    if doctype in relations:
        key, query = relations[doctype]
        return field(key) + f" IN ({query})"
    return ""


def permits(doc, user):
    clause = condition(doc.doctype, user, lambda key: frappe.db.escape(doc.get(key)))
    return not clause or bool(frappe.db.sql("SELECT COALESCE((" + clause + "),0)")[0][0])
