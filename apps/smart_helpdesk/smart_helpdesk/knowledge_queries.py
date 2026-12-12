"""Bounded, permission-aware catalog for authors, reviewers and technicians."""
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import frappe
from frappe.utils import get_system_timezone, now_datetime

from smart_helpdesk.security import roles
from smart_helpdesk.supply_queries import _source, _timestamp, _unavailable, read_arguments


@frappe.whitelist(methods=["POST"])
def get_catalog(model=None, query="", status="Published", effective="current", offset=0, limit=20, document_version=None, **unexpected):
    read_arguments("smart_helpdesk.knowledge_queries.get_catalog", unexpected,
                   {"model", "query", "status", "effective", "offset", "limit", "document_version"})
    user_roles = roles()
    if frappe.session.user != "Administrator" and not user_roles.intersection(
        {"AIS Knowledge Reviewer", "AIS Service Manager", "AIS Field Technician", "AIS Dispatcher"}
    ):
        _unavailable()
    reviewer = frappe.session.user == "Administrator" or bool(user_roles.intersection({"AIS Knowledge Reviewer", "AIS Service Manager"}))
    if status not in ("Published", "Draft", "Revoked") or effective not in ("current", "expired", "future", "all"):
        frappe.throw("Unsupported catalog filter")
    if not reviewer and (status != "Published" or effective != "current"):
        _unavailable()
    if model is not None and (not isinstance(model, str) or len(model) > 140):
        frappe.throw("Model must be a string up to 140 characters")
    if not isinstance(query, str) or len(query) > 200:
        frappe.throw("Catalog query must be at most 200 characters")
    if isinstance(offset, bool) or isinstance(limit, bool) or not str(offset).isdigit() or not str(limit).isdigit():
        frappe.throw("Valid offset and limit required")
    offset, limit = int(offset), int(limit)
    if not 1 <= limit <= 100:
        frappe.throw("Limit must be from 1 to 100")
    filters = {"status": status}
    if model:
        filters["model"] = model
    if document_version is not None:
        if not isinstance(document_version, str) or len(document_version) > 140:
            frappe.throw("Version must be a string up to 140 characters")
        if document_version.strip():
            filters["document_version"] = document_version.strip()
    if query:
        filters["title"] = ["like", "%" + query + "%"]
    now = now_datetime()
    if effective == "current":
        filters.update(effective_from=["<=", now], effective_until=[">", now])
    elif effective == "expired":
        filters["effective_until"] = ["<=", now]
    elif effective == "future":
        filters["effective_from"] = [">", now]
    rows = frappe.get_list("SHD Knowledge", filters=filters, fields=["name", "revision", "modified", "title", "model",
        "document_version", "status", "effective_from", "effective_until", "source_reference", "reviewed_by", "lesson_work_order", "owner"],
        order_by="effective_from desc, name desc", start=offset, page_length=limit + 1)
    timezone = get_system_timezone()
    zone = ZoneInfo(timezone)
    items = [{"source": _source(frappe._dict(doctype="SHD Knowledge", **r), zone), "title": r.title,
        "model": r.model, "document_version": r.document_version, "status": r.status,
        "effective_from": _timestamp(r.effective_from, zone).isoformat(),
        "effective_until": _timestamp(r.effective_until, zone).isoformat(), "source_reference": r.source_reference,
        "reviewed_by": r.reviewed_by, "author": r.owner, "lesson_work_order": r.lesson_work_order} for r in rows[:limit]]
    return {"contract_version": "1.0", "observed_at": datetime.now(UTC).isoformat(), "timezone": timezone,
            "data": {"items": items}, "page": {"offset": offset, "limit": limit, "has_more": len(rows) > limit}}


@frappe.whitelist(methods=["POST"])
def get_authoring_scopes(**unexpected):
    from smart_helpdesk.core import digest
    from smart_helpdesk.security import grants,permits
    read_arguments('smart_helpdesk.knowledge_queries.get_authoring_scopes',unexpected,set())
    if frappe.session.user=='Guest' or (frappe.session.user!='Administrator' and not roles().intersection({'AIS Field Technician','AIS Knowledge Reviewer','AIS Service Manager'})):_unavailable()
    # Project only scopes this user may operate as Knowledge; no native Company/Customer grant is needed.
    candidates=[]
    for grant in grants():
        if grant.resource_type in ('Knowledge','All') and grant.customer and not grant.site:
            candidates.append({'company':grant.company,'customer':grant.customer,'site':None,'site_title':None})
    sites=frappe.get_list('SHD Site',fields=['name','company','customer','title'],order_by='name',limit_page_length=201)
    for site in sites[:200]:candidates.append({'company':site.company,'customer':site.customer,'site':site.name,'site_title':site.title})
    output=[];seen=set()
    for values in candidates:
        key=tuple(values.get(k) for k in ('company','customer','site'))
        if key in seen:continue
        seen.add(key)
        doc=frappe._dict(doctype='SHD Knowledge',name=None,status='Draft',owner=frappe.session.user,**{k:values.get(k) for k in ('company','customer','site')})
        if not values.get('customer') or not permits(doc,'operate'):continue
        if values['site']:
            site=frappe.get_doc('SHD Site',values['site'])
            if not permits(site,'read') or site.company!=values['company'] or site.customer!=values['customer']:continue
        output.append({'id':digest(key),**values})
    return {'contract_version':'1.0','observed_at':datetime.now(UTC).isoformat(),'timezone':get_system_timezone(),'data':{'scopes':output[:200],'complete':len(sites)<=200 and len(output)<=200}}
