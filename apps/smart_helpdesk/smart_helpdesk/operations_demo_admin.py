"""Read-only preservation checks and explicitly guarded staging-only demo replacement.

Never purges the main site. A validated staging database is backed up and restored
by the operator after a separate full main-site backup and maintenance gate.
"""
import json
from pathlib import Path

import frappe

from smart_helpdesk.core import digest
from smart_helpdesk.schema import SCHEMAS

ALLOWED_STAGING = ("shd-test.operations-seed-check-1212.localhost", "shd-test.operations-seed-1212.localhost",
                   "shd-test.operations-seed-realistic-1212.localhost")
NATIVE_TRANSACTIONS={"Sales Invoice","Purchase Invoice","Payment Entry","Payment Ledger Entry","Journal Entry",
    "GL Entry","Stock Entry","Stock Ledger Entry","Stock Reconciliation","Material Request","Purchase Order",
    "Purchase Receipt","Delivery Note","Sales Order","Quotation","Supplier Quotation","Request for Quotation",
    "Repost Item Valuation","Repost Accounting Ledger","Landed Cost Voucher","Serial and Batch Bundle"}
SINGLE_METADATA={"modified","modified_by","creation","owner","docstatus","idx"}


def _config_facts():
    users = frappe.get_all("User", fields=["name", "enabled", "first_name", "last_name", "user_type"], limit_page_length=0)
    roles = frappe.get_all("Has Role", filters={"parenttype":"User"}, fields=["parent","role"], limit_page_length=0)
    auth = frappe.db.sql("SELECT doctype,name,fieldname,password,encrypted FROM `__Auth` WHERE doctype='User'", as_dict=True)
    return {
        "users": {u.name:digest(dict(u)) for u in users},
        "roles": {u.name:digest(sorted(r.role for r in roles if r.parent==u.name)) for u in users},
        "auth": {f"{r.name}:{r.fieldname}":digest(dict(r)) for r in auth},
        "singles": {f"{r.doctype}:{r.field}":digest(r.value) for r in frappe.db.sql("SELECT doctype,field,value FROM tabSingles",as_dict=True) if r.field not in SINGLE_METADATA},
    }


def preservation(stage="before"):
    if frappe.session.user != "Administrator" or stage not in ("before","after") or not (
        frappe.local.site=="shd.localhost" or frappe.local.site in ALLOWED_STAGING
    ):
        raise RuntimeError("Named local sites and Administrator only")
    path=Path(frappe.get_site_path("private","operations_demo_preservation.json"))
    facts=_config_facts()
    if stage=="before":
        if path.exists():
            raise RuntimeError("Preservation baseline already exists; do not overwrite it")
        path.write_text(json.dumps(facts),encoding="utf-8");path.chmod(0o600)
        return {"site":frappe.local.site,"users":len(facts["users"]),"auth_rows":len(facts["auth"]),"baseline_saved":True}
    before=json.loads(path.read_text(encoding="utf-8"))
    if isinstance(before.get("singles"),str):
        old_format=digest(sorted((r.doctype,r.field,r.value) for r in frappe.db.sql("SELECT doctype,field,value FROM tabSingles",as_dict=True)))
        if old_format!=before["singles"]:
            raise RuntimeError("Cannot convert an already changed legacy preservation baseline")
        before["singles"]=facts["singles"]
        path.write_text(json.dumps(before),encoding="utf-8")
    before["singles"]={k:v for k,v in before["singles"].items() if k.rsplit(':',1)[-1] not in SINGLE_METADATA}
    checks={key:all(facts[key].get(k)==v for k,v in before[key].items()) for key in ("users","roles","auth")}
    changed=sorted(k for k in set(before['singles'])|set(facts['singles']) if before['singles'].get(k)!=facts['singles'].get(k))
    allowed={"System Settings:currency_precision","System Settings:rounding_method","System Settings:use_number_format_from_currency"}
    checks["system_and_ai_single_settings_preserved_except_reported_money_profile"]=not (set(changed)-allowed)
    return {"site":frappe.local.site,"success":all(checks.values()),"checks":checks,
            "reported_money_profile_changes":changed,"old_user_count":len(before["users"]),
            "new_user_count":len(set(facts["users"])-set(before["users"]))}


def configure_demo_money():
    if frappe.session.user!="Administrator" or frappe.local.site not in ALLOWED_STAGING:
        raise RuntimeError("Configure only the proposed staged monetary profile, never a shared site")
    preservation("after")
    from frappe.model.meta import get_field_precision
    from frappe.custom.doctype.property_setter.property_setter import make_property_setter
    from smart_helpdesk.commercial import money_profile
    changes=[]
    for field,value in [("currency_precision","0"),("rounding_method","Banker's Rounding")]:
        if str(frappe.db.get_single_value("System Settings",field))!=value:
            frappe.db.set_single_value("System Settings",field,value);changes.append("System Settings."+field)
    frappe.clear_cache(doctype="System Settings")
    for field in ("rate","qty"):
        if get_field_precision(frappe.get_meta("Sales Invoice Item").get_field(field),frappe._dict(currency="VND"),"VND")!=6:
            make_property_setter("Sales Invoice Item",field,"precision","6","Int")
            changes.append("Sales Invoice Item."+field+".precision")
    frappe.clear_cache(doctype="Sales Invoice Item")
    if get_field_precision(frappe.get_meta("Sales Invoice Item").get_field("amount"),frappe._dict(currency="VND"),"VND")!=0:
        frappe.db.set_single_value("System Settings","use_number_format_from_currency",1)
        frappe.db.set_value("Currency","VND","number_format","#,###")
        changes.extend(["System Settings.use_number_format_from_currency","Currency.VND.number_format"])
        frappe.clear_cache(doctype="System Settings");frappe.clear_cache(doctype="Currency")
    result=money_profile("VND")
    frappe.db.commit()
    return {"site":frappe.local.site,"changed":changes,"profile":result}


def purge_staging():
    if frappe.session.user != "Administrator" or frappe.local.site not in ALLOWED_STAGING or not frappe.conf.get("shd_demo_refresh_staging"):
        raise RuntimeError("Deletion is restricted to explicitly designated staging clones; never shd.localhost")
    baseline=Path(frappe.get_site_path("private","operations_demo_preservation.json"))
    if not baseline.exists():
        raise RuntimeError("Capture preservation facts before staging cleanup")
    marker=Path(frappe.get_site_path("private","operations_demo_purge.json"))
    if marker.exists():
        raise RuntimeError("Staging cleanup already ran; do not replay it over a seeded demo")
    before={dt:frappe.db.count(dt) for dt in SCHEMAS}
    business_files=frappe.get_all("File",filters={"attached_to_doctype":["in",list(SCHEMAS)+[
        "Sales Invoice","Payment Entry","Stock Entry","Purchase Order","Purchase Receipt","Material Request","Customer","Supplier","Item"]]},pluck="name",limit_page_length=0)
    for name in business_files:
        frappe.delete_doc("File",name,ignore_permissions=True)
    # Keep company-wide access settings for retained staff. Old customer/site-bound
    # grants refer to the business data being replaced and must not survive dangling.
    old_scoped_grants=frappe.get_all("SHD Access Grant",or_filters=[["customer","is","set"],["site","is","set"]],pluck="name",limit_page_length=0)
    records=[]
    from erpnext.setup.doctype.transaction_deletion_record.transaction_deletion_record import PROTECTED_CORE_DOCTYPES
    for index,company in enumerate(frappe.get_all("Company",pluck="name",limit_page_length=0)):
        doc=frappe.get_doc({"doctype":"Transaction Deletion Record","company":company,"process_in_single_transaction":1}).insert()
        doc.generate_to_delete_list()
        rows=[r.as_dict() for r in doc.doctypes_to_delete if r.doctype_name in NATIVE_TRANSACTIONS or
              r.doctype_name in SCHEMAS and r.doctype_name!="SHD Access Grant"]
        if index==0:
            global_types=set(SCHEMAS)-{"SHD Access Grant"}
            global_types|={"Customer","Supplier","Item","Item Price","Contact","Address"}
            rows=[r for r in rows if r["doctype_name"] not in global_types]
            for dt in sorted(global_types):
                if dt in PROTECTED_CORE_DOCTYPES or not frappe.db.exists("DocType",dt):
                    raise RuntimeError("Unexpected protected or missing business type")
                rows.append({"doctype_name":dt,"company_field":None,"document_count":frappe.db.count(dt)})
        doc.set("doctypes_to_delete",rows)
        doc.save();doc.submit();doc.reload()
        if doc.status!="Completed":
            raise RuntimeError("Native transaction cleanup failed; inspect its private deletion record without exporting traceback context")
        if index==0 and old_scoped_grants:
            # Use the same native batch deletion implementation, restricted to the
            # explicitly enumerated stale grant IDs. Never alter core permissions.
            doc.delete_child_tables("SHD Access Grant",old_scoped_grants)
            doc.delete_docs_linked_with_specified_company("SHD Access Grant",old_scoped_grants)
        records.append({"company":company,"record":doc.name,"status":doc.status})
        frappe.db.commit()
    remaining={dt:frappe.db.count(dt) for dt in SCHEMAS if dt!="SHD Access Grant"}
    if any(remaining.values()):
        raise RuntimeError("Staging still contains old SHD business records")
    report={"site":frappe.local.site,"before":before,"remaining_business":remaining,"native_deletion_records":records,
            "removed_stale_scoped_grants":len(old_scoped_grants),"removed_business_files":len(business_files),
            "preserved":"User credentials/roles, Single settings, Company/accounts/warehouses and other configuration"}
    marker.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8");marker.chmod(0o600)
    frappe.clear_cache()
    return report


def configuration_snapshot():
    """Hash protected configuration rows without exporting credential values to evidence."""
    if frappe.session.user!="Administrator" or not (frappe.local.site=="shd.localhost" or frappe.local.site in ALLOWED_STAGING):
        raise RuntimeError("Named local sites only")
    types=["Company","Account","Warehouse","Cost Center","User","Has Role","User Permission","Role",
        "Custom Field","Property Setter","DocPerm","Custom DocPerm","Workflow","Workflow State",
        "Workflow Action Master","Notification","Email Account","Email Domain","Email Template","OAuth Client",
        "Social Login Key","Holiday List","Holiday","Print Format","Currency","Price List","Mode of Payment",
        "Mode of Payment Account","Payment Terms Template","Payment Terms","Payment Term","Letter Head","SHD Access Grant"]
    ignored={"modified","modified_by","_seen","_liked_by","_comments","_assign","_user_tags","idx",
             "last_login","last_active","last_known_versions","last_password_reset_date","reset_password_key",
             "total_monthly_sales","sales_monthly_history"}
    result={}
    for dt in types:
        if not frappe.db.exists("DocType",dt) or frappe.get_meta(dt).issingle:
            continue
        rows=frappe.get_all(dt,fields=["*"],limit_page_length=0)
        if dt=="SHD Access Grant":
            rows=[r for r in rows if not r.get("customer") and not r.get("site")]
        if dt=="Property Setter":
            rows=[r for r in rows if not (r.doc_type=="Sales Invoice Item" and r.field_name in ("rate","qty") and r.property=="precision")]
        if dt=="Currency":
            for r in rows:
                if r.name=="VND":r.pop("number_format",None)
        result[dt]={r.name:digest({k:v for k,v in r.items() if k not in ignored}) for r in rows}
    result["__Auth"]={f"{r.doctype}:{r.name}:{r.fieldname}":digest(dict(r)) for r in frappe.db.sql("SELECT * FROM __Auth",as_dict=True)}
    result["Singles"]=_config_facts()["singles"]
    for key in ("System Settings:currency_precision","System Settings:rounding_method","System Settings:use_number_format_from_currency"):
        result["Singles"].pop(key,None)
    path=Path(frappe.get_site_path("private","operations_demo_configuration.json"))
    path.write_text(json.dumps(result),encoding="utf-8");path.chmod(0o600)
    return {"site":frappe.local.site,"protected_tables":len(result),"rows":sum(len(v) for v in result.values()),"hash_file":str(path)}


def business_replacement(stage="before"):
    if frappe.session.user!="Administrator" or frappe.local.site!="shd.localhost" or stage not in ("before","after"):
        raise RuntimeError("Replacement audit is only for the explicitly authorized main site")
    path=Path(frappe.get_site_path("private","operations_demo_old_business.json"))
    types=(set(SCHEMAS)-{"SHD Access Grant"}) | NATIVE_TRANSACTIONS | {
        "Customer","Supplier","Item","Item Price","Contact","Address"}
    types={dt for dt in types if frappe.db.exists("DocType",dt) and not frappe.get_meta(dt).issingle}
    rows={dt:set(frappe.get_all(dt,pluck="name",limit_page_length=0)) for dt in types}
    if stage=="before":
        if path.exists():
            raise RuntimeError("Old business ID baseline already exists; do not overwrite")
        path.write_text(json.dumps({dt:sorted(ids) for dt,ids in rows.items()}),encoding="utf-8");path.chmod(0o600)
        return {"site":frappe.local.site,"old_counts":{dt:len(ids) for dt,ids in rows.items()}}
    before=json.loads(path.read_text(encoding="utf-8"))
    retained={dt:len(set(ids)&rows[dt]) for dt,ids in before.items()}
    return {"site":frappe.local.site,"success":not any(retained.values()),"old_business_ids_still_present":{dt:n for dt,n in retained.items() if n},
            "old_record_count":sum(len(ids) for ids in before.values())}


def cutover_quiet():
    """Read only: refuse a live switch while source-site work remains queued/running."""
    if frappe.session.user!="Administrator" or frappe.local.site!="shd.localhost" or not frappe.conf.get("maintenance_mode"):
        raise RuntimeError("Named main site must already be in maintenance")
    from frappe.utils.background_jobs import get_queue, get_queue_list, get_running_jobs_in_queue
    count=0
    for queue in get_queue_list():
        q=get_queue(queue)
        count+=sum(job.kwargs.get("site")==frappe.local.site for job in q.jobs+get_running_jobs_in_queue(q))
    return {"site":frappe.local.site,"success":count==0,"queued_or_running_jobs":count}
