"""P4 bounded read adapters. Writes remain on the existing business/native APIs."""
import json
from decimal import Decimal
from datetime import date, datetime

import frappe
from frappe.utils import now_datetime
from smart_helpdesk.core import data, digest, read, scope
from smart_helpdesk.query_contract import envelope, source, timestamp
from smart_helpdesk.schema import SCHEMAS, COMMON
from smart_helpdesk.security import permits, require, roles, grants

OPS = {"AIS Service Manager", "AIS Dispatcher", "AIS Warehouse Keeper", "AIS Purchasing",
       "AIS Billing Accountant", "AIS Knowledge Reviewer"}
TECH = {"AIS Field Technician", "AIS Service Manager"}
READ_TYPES = {
    "SHD Request", "SHD Incident", "SHD Work Order", "SHD Work Source", "SHD Entitlement",
    "SHD Visit", "SHD Time Log", "SHD Wait Interval", "SHD Acceptance", "SHD Equipment",
    "SHD Site", "SHD Agreement", "SHD PM Plan", "SHD PM Occurrence", "SHD Finding",
    "SHD Reservation", "SHD Material Use", "SHD Material Plan Line", "SHD Material Return",
    "SHD Demand", "SHD Demand Supply", "SHD Supply Allocation", "SHD Stock Review",
    "SHD Estimate", "SHD Charge", "SHD KPI Snapshot", "SHD Knowledge", "SHD Compatibility",
    "SHD Access Grant", "SHD Contact Authority", "SHD Technician", "Customer",
}
TECH_TYPES = {"SHD Work Order", "SHD Visit", "SHD Time Log", "SHD Reservation",
              "SHD Material Use", "SHD PM Occurrence", "SHD Finding", "SHD Knowledge"}
COST_FIELDS = {"cost", "unit_cost", "cost_rate", "valuation_rate", "labor_cost_rate"}
HIDDEN = {"details", "projection_events", "source_events", "metrics", "source_refs"}
FILTERS = {"company", "customer", "site", "status", "equipment", "work_order", "technician",
           "request", "incident", "source", "plan", "demand", "item", "warehouse", "pm_occurrence"}
TITLES = ("subject", "title", "scope", "description", "equipment_code", "customer_name", "item", "user")


def enabled(surface):
    if surface not in ("operations", "technician") or not frappe.conf.get("shd_react_" + surface):
        frappe.throw("Workspace is not enabled", frappe.PermissionError)


def _staff(surface=None, flag=True):
    if frappe.session.user == "Guest" or not frappe.db.get_value("User", frappe.session.user, "enabled"):
        frappe.throw("Workspace unavailable", frappe.PermissionError)
    user_roles = roles()
    allowed = TECH if surface == "technician" else OPS if surface == "operations" else OPS | TECH
    if frappe.session.user != "Administrator" and not user_roles & allowed:
        frappe.throw("Workspace unavailable", frappe.PermissionError)
    if flag:
        if surface:
            enabled(surface)
        elif not (frappe.conf.get("shd_react_operations") or frappe.conf.get("shd_react_technician")):
            frappe.throw("Workspace is not enabled", frappe.PermissionError)
    return user_roles


def _arguments(allowed):
    # Preserve the compiled native endpoints' argument semantics independently.
    submitted = getattr(frappe.local, "form_dict", None) or {}
    if set(submitted) - {"cmd", *allowed}:
        frappe.throw("Unexpected workspace arguments")


def _page(offset, limit):
    if isinstance(offset, bool) or isinstance(limit, bool) or not str(offset).isdigit() or not str(limit).isdigit():
        frappe.throw("Valid pagination required")
    offset, limit = int(offset), int(limit)
    if not 0 <= offset <= 100000 or not 1 <= limit <= 50:
        frappe.throw("Pagination exceeds workspace bound")
    return offset, limit


def _pure_tech():
    return "AIS Field Technician" in roles() and not roles() & OPS and frappe.session.user != "Administrator"


def _assigned_occurrence(name):
    """A PM record has no work_order column; resolve its native work-source edge."""
    src = frappe.db.get_value("SHD Work Source", {"pm_occurrence": name}, "name")
    wo = frappe.db.get_value("SHD Work Order", {"source": src}, "name") if src else None
    return bool(wo and permits(frappe.get_doc("SHD Work Order", wo)))


def _assignment_filter(doctype):
    if not _pure_tech() or doctype not in ("SHD PM Occurrence", "SHD Finding"):
        return {}
    sources = frappe.get_list("SHD Work Order", fields=["source"], limit_page_length=501)
    if len(sources) > 500:
        frappe.throw("Workspace exceeds projection limit")
    occurrences = frappe.get_all("SHD Work Source", filters={"name": ["in", [r.source for r in sources]]},
                                pluck="pm_occurrence", limit_page_length=501) if sources else []
    return {"name" if doctype == "SHD PM Occurrence" else "pm_occurrence": ["in", [x for x in occurrences if x]]}


def _type(doctype):
    if doctype not in READ_TYPES or (_pure_tech() and doctype not in TECH_TYPES):
        frappe.throw("Resource unavailable", frappe.PermissionError)
    return doctype


def _customer_names():
    values = frappe.get_list("SHD Site", fields=["customer"], group_by="customer", limit_page_length=501)
    if len(values) > 500:
        frappe.throw("Workspace exceeds projection limit")
    return values


def _visible(doctype, name):
    _type(doctype)
    if not isinstance(name, str) or not 1 <= len(name) <= 140:
        frappe.throw("Record identifier required")
    filters = {"name": name}
    if doctype == "Customer":
        filters["name"] = ["in", [x.customer for x in _customer_names() if x.customer == name]]
    if not frappe.get_list(doctype, filters=filters, fields=["name"], limit_page_length=1):
        frappe.throw("Resource unavailable", frappe.PermissionError)
    doc = frappe.get_doc(doctype, name)
    if doctype != "Customer":
        require(doc, "read")
    doc.check_permission("read")
    if _pure_tech() and doctype in ("SHD PM Occurrence", "SHD Finding"):
        occurrence = name if doctype == "SHD PM Occurrence" else doc.pm_occurrence
        if not _assigned_occurrence(occurrence):
            frappe.throw("Resource unavailable", frappe.PermissionError)
    return doc


def _value(value, kind=None):
    if value is None:
        return None
    if kind in ("Currency", "Float", "Percent") or isinstance(value, Decimal):
        return str(Decimal(str(value)))
    if isinstance(value, datetime):
        return timestamp(value)
    if isinstance(value, date):
        return value.isoformat()
    return value


def _row(doc):
    return {"source": {**source(doc), "revision": int(doc.get("revision") or 1)},
            "title": next((str(doc.get(k)) for k in TITLES if doc.get(k)), doc.name),
            "status": doc.get("status") or "", "company": doc.get("company") or "",
            "customer": doc.get("customer"), "site": doc.get("site"),
            "technician": doc.get("technician"), "scheduled_start": timestamp(doc.get("scheduled_start")),
            "scheduled_end": timestamp(doc.get("scheduled_end")),
            **{k: _value(doc.get(k), "Float") for k in ("quantity", "hours", "billable_hours") if doc.get(k) is not None}}


def _bounded(doctype, filters, maximum=200):
    # Parent is authorized by the caller before any count/relationship lookup.
    if frappe.db.count(doctype, filters=filters) > maximum:
        frappe.throw("Workspace exceeds projection limit")


@frappe.whitelist(allow_guest=True, methods=["GET"])
def bootstrap():
    _arguments(set())
    from smart_helpdesk.api import catalog, master_catalog
    from frappe.sessions import get_csrf_token
    user = frappe.session.user
    current = set() if user == "Guest" else roles()
    active = user != "Guest" and bool(frappe.db.get_value("User", user, "enabled"))
    tenant_label = frappe.conf.get("shd_tenant_display_name")
    if not isinstance(tenant_label, str) or not 1 <= len(tenant_label.strip()) <= 140:
        tenant_label = "Smart HelpDesk"
    ops = active and (user == "Administrator" or bool(current & OPS)) and bool(frappe.conf.get("shd_react_operations"))
    tech = active and (user == "Administrator" or bool(current & TECH)) and bool(frappe.conf.get("shd_react_technician"))
    caps = []
    if ops or tech:
        for capability, allowed in {
            "service": {"AIS Dispatcher", "AIS Service Manager"},
            "dispatch": {"AIS Dispatcher", "AIS Service Manager"},
            "inventory": {"AIS Dispatcher", "AIS Warehouse Keeper", "AIS Purchasing", "AIS Field Technician", "AIS Service Manager"},
            "procurement": {"AIS Purchasing", "AIS Warehouse Keeper", "AIS Service Manager"},
            "finance": {"AIS Billing Accountant", "AIS Service Manager"},
            "kpi": {"AIS Dispatcher", "AIS Billing Accountant", "AIS Service Manager"},
            "knowledge": {"AIS Knowledge Reviewer", "AIS Dispatcher", "AIS Field Technician", "AIS Service Manager"},
            "ai": {"AIS Knowledge Reviewer", "AIS Dispatcher", "AIS Field Technician", "AIS Warehouse Keeper", "AIS Purchasing", "AIS Billing Accountant", "AIS Service Manager"},
            "masters": {"AIS Dispatcher", "AIS Service Manager"},
            "administration": {"AIS Service Manager"},
        }.items():
            if capability == "ai" and user == "Administrator":
                continue  # Native ERP administration does not authorize an AI actor.
            if user == "Administrator" or current & allowed:
                caps.append(capability)
    return envelope({"user": user if active else None, "full_name": frappe.db.get_value("User", user, "full_name") if active else None,
        "roles": sorted(current) if active else [], "csrf_token": get_csrf_token(),
        "timezone": frappe.utils.get_system_timezone(), "tenant_label": tenant_label.strip(),
        "authority_epoch": digest({"roles": sorted(current), "grants": sorted((dict(g) for g in grants(user) if not g.valid_until or g.valid_until > now_datetime()), key=lambda g: digest(g))}) if active else "guest",
        "can_ops": bool(ops), "can_tech": bool(tech),
        "capabilities": caps, "native_read_types": [dt for dt in ("Customer",) if (ops or tech) and frappe.has_permission(dt, "read")],
        "commands": catalog() if ops or tech else [], "masters": master_catalog() if ops or tech else {}})


@frappe.whitelist(methods=["POST"])
def records(doctype, offset=0, limit=20, filters=None, search=""):
    _staff(); _arguments({"doctype", "offset", "limit", "filters", "search"}); _type(doctype)
    offset, limit = _page(offset, limit)
    filters = data(filters) or {}
    if not isinstance(filters, dict) or set(filters) - FILTERS:
        frappe.throw("Unsupported workspace filters")
    meta = frappe.get_meta(doctype)
    for key, value in filters.items():
        if not meta.has_field(key) or not isinstance(value, str) or len(value) > 140:
            frappe.throw("Unsupported workspace filter")
    if not isinstance(search, str) or len(search) > 200:
        frappe.throw("Search exceeds workspace bound")
    if doctype == "Customer":
        filters["name"] = ["in", [x.customer for x in _customer_names()]]
    filters.update(_assignment_filter(doctype))
    title = next((k for k in TITLES if meta.has_field(k)), "name")
    if search:
        filters[title] = ["like", "%" + search + "%"]
    wanted = ["name", "modified", "owner"] + [k for k in ("revision", "status", "company", "customer", "site", title, "technician", "scheduled_start", "scheduled_end", "warehouse", "work_order", "effective_from", "effective_until", "lesson_work_order", "quantity", "hours", "billable_hours") if meta.has_field(k)]
    rows = frappe.get_list(doctype, fields=list(dict.fromkeys(wanted)), filters=filters,
        start=offset, page_length=limit + 1, order_by="creation desc, name desc")
    items = []
    for row in rows[:limit]:
        doc = frappe._dict(doctype=doctype, **row)
        if doctype != "Customer":
            require(doc)
        items.append(_row(doc))
    return envelope({"items": items}, {"offset": offset, "limit": limit, "has_more": len(rows) > limit})


def _related(doc):
    """Narrow inbound relations, independently permission-filtered, never audit payloads."""
    specs = {
        "SHD Request": [("SHD Wait Interval", "request"), ("SHD Work Source", "request")],
        "SHD Incident": [("SHD Request", "incident"), ("SHD Work Source", "incident")],
        "SHD Work Source": [("SHD Work Order", "source")],
        "SHD Work Order": [(x, "work_order") for x in ("SHD Visit", "SHD Time Log", "SHD Reservation", "SHD Material Use", "SHD Material Plan Line", "SHD Demand", "SHD Estimate", "SHD Charge", "SHD Stock Review")],
        "SHD Demand": [("SHD Demand Supply", "demand"), ("SHD Supply Allocation", "demand")],
        "SHD Equipment": [("SHD Request", "equipment"), ("SHD PM Occurrence", "equipment"), ("SHD PM Plan", "equipment")],
        "SHD Site": [("SHD Equipment", "site"), ("SHD Agreement", "site")],
        "SHD PM Plan": [("SHD PM Occurrence", "plan")],
        "SHD PM Occurrence": [("SHD Finding", "pm_occurrence"), ("SHD Work Source", "pm_occurrence")],
        "Customer": [("SHD Site", "customer")],
    }
    links = []
    for dt, key in specs.get(doc.doctype, []):
        if _pure_tech() and dt not in TECH_TYPES:
            continue
        if not frappe.has_permission(dt, "read"):
            continue
        rows = frappe.get_list(dt, filters={key: doc.name}, fields=["name"], limit_page_length=101)
        if len(rows) > 100:
            frappe.throw("Workspace exceeds projection limit")
        for row in rows:
            target = frappe.get_doc(dt, row.name)
            if permits(target, "read"):
                links.append({"doctype": dt, "name": row.name, "label": dt.removeprefix("SHD ")})
    for f in (COMMON + SCHEMAS.get(doc.doctype, [])):
        dt, name = f.get("options"), doc.get(f["fieldname"])
        if _pure_tech() and dt not in TECH_TYPES:
            continue
        if f["fieldtype"] != "Link" or not name or dt not in READ_TYPES | {"Sales Invoice", "Stock Entry", "Purchase Order", "Purchase Receipt", "Material Request", "Payment Entry", "Stock Reconciliation"}:
            continue
        if not frappe.db.exists(dt, name):
            continue
        target = frappe.get_doc(dt, name)
        if not target.has_permission("read") or (dt in SCHEMAS and not permits(target)):
            continue
        links.append({"doctype": dt, "name": name, "label": f["label"]})
    if doc.doctype == "SHD Request" and doc.get("incident"):
        for src in frappe.get_list("SHD Work Source", filters={"incident": doc.incident}, fields=["name"], limit_page_length=101):
            if len(links) > 200:
                frappe.throw("Workspace exceeds projection limit")
            links.append({"doctype": "SHD Work Source", "name": src.name, "label": "Nguồn gói việc"})
    return list({(x["doctype"], x["name"]): x for x in links}.values())


@frappe.whitelist(methods=["POST"])
def record(doctype, name):
    _staff(); _arguments({"doctype", "name"}); doc = _visible(doctype, name)
    finance = frappe.session.user == "Administrator" or bool(roles() & {"AIS Service Manager", "AIS Billing Accountant"})
    fields = []
    schema = COMMON + SCHEMAS.get(doctype, []) if doctype != "Customer" else [
        {"fieldname": k, "label": k.replace("_", " ").title(), "fieldtype": "Data"} for k in ("customer_name", "customer_group", "territory")]
    seen = set()
    for f in schema:
        key = f["fieldname"]
        if key in seen or key in HIDDEN or key == "revision" or key in COST_FIELDS and not finance:
            continue
        if _pure_tech() and f["fieldtype"] == "Link" and f.get("options") in READ_TYPES - TECH_TYPES:
            continue
        seen.add(key); value = doc.get(key)
        if f["fieldtype"] == "JSON" and value:
            value = data(value)
            if isinstance(value, list) and len(value) > 200:
                frappe.throw("Workspace exceeds projection limit")
        if value is not None and value != "":
            fields.append({**{k: v for k, v in f.items() if k in ("fieldname", "label", "fieldtype", "options")}, "value": _value(value, f["fieldtype"])})
    # Only compiled, non-secret purchase decision metadata is exposed.
    details = data(doc.get("details")) or {}
    bindings = {k: str(details[k]) for k in ("purchase_binding_hash", "native_modified") if details.get(k)}
    if doc.get("company"):
        bindings["currency"] = frappe.db.get_value("Company", doc.company, "default_currency") or ""
    if doctype == "SHD PM Occurrence":
        pm_source = frappe.db.get_value("SHD Work Source", {"pm_occurrence": doc.name}, "name")
        work = frappe.get_list("SHD Work Order", filters={"source": pm_source, "package_key": "PM_MAIN"}, fields=["status"], limit_page_length=1) if pm_source else []
        bindings["pm_work_status"] = work[0].status if work else ""
    if doctype == "SHD Reservation" and doc.status == "Released":
        from smart_helpdesk.inventory import custody_source, unused_at_custody, work_reservations
        if custody_source(doc) and unused_at_custody(
            doc, work_reservations(doc.work_order, for_update=False), for_update=False,
        ) > 0:
            bindings["returnable_custody"] = "1"
    related = _related(doc)
    result = {"record": _row(doc), "fields": fields, "can_operate": doctype != "Customer" and permits(doc, "operate"),
              "related": related, "bindings": bindings}
    if len(json.dumps(result, default=str).encode()) > 512 * 1024:
        frappe.throw("Workspace exceeds projection limit")
    return envelope(result)


@frappe.whitelist(methods=["POST"])
def timeline(doctype, name, offset=0, limit=20):
    _staff(); _arguments({"doctype", "name", "offset", "limit"}); doc = _visible(doctype, name)
    offset, limit = _page(offset, limit)
    rows = frappe.get_all("SHD Event", filters={"aggregate_type": doctype, "aggregate_id": doc.name},
        fields=["name", "event_type", "aggregate_version", "occurred_at", "recorded_at"],
        start=offset, page_length=limit + 1, order_by="recorded_at desc, name desc")
    return envelope({"items": [{**r, "occurred_at": timestamp(r.occurred_at), "recorded_at": timestamp(r.recorded_at)} for r in rows[:limit]]},
        {"offset": offset, "limit": limit, "has_more": len(rows) > limit})


@frappe.whitelist(methods=["POST"])
def execution(work_order_id):
    user_roles = _staff("technician"); _arguments({"work_order_id"}); wo = _visible("SHD Work Order", work_order_id)
    from smart_helpdesk import service_queries as q
    for dt in ("SHD Visit", "SHD Time Log", "SHD Material Use", "SHD Reservation", "SHD Material Plan Line"):
        _bounded(dt, {"work_order": wo.name})
    visits = frappe.get_all("SHD Visit", filters={"work_order": wo.name}, pluck="name", limit_page_length=201)
    _bounded("File", {"attached_to_doctype": "SHD Work Order", "attached_to_name": wo.name})
    if visits:
        _bounded("File", {"attached_to_doctype": "SHD Visit", "attached_to_name": ["in", visits]})
    zone = q.site_timezone()
    context = q._batch_work_order_context([wo])
    ready = q._batch_material_readiness([wo], {wo.name: wo.scheduled_end or now_datetime()}, zone)
    card = q._serialize_work_order_card(wo, context, ready, zone)
    card.update(restored_at=timestamp(wo.restored_at), accepted_at=timestamp(wo.accepted_at))
    if card.get("origin_doctype") == "SHD PM Occurrence":
        card["pm_occurrence_status"] = _visible("SHD PM Occurrence", card["origin_id"]).status
    detail = q._build_wo_execution_detail(wo, card, frappe.session.user, user_roles, zone)
    return envelope(detail)


@frappe.whitelist(methods=["POST"])
def dashboard():
    _staff("operations"); _arguments(set())
    metrics = []; work_status = []
    for dt, title in (("SHD Request", "Yêu cầu"), ("SHD Work Order", "Gói công việc"), ("SHD Demand", "Nhu cầu vật tư"), ("SHD Finding", "Bất thường"), ("SHD Charge", "Khoản phí")):
        if dt == "SHD Charge" and frappe.session.user != "Administrator" and not roles() & {"AIS Service Manager", "AIS Billing Accountant"}:
            continue
        if not frappe.has_permission(dt, "read"):
            continue
        grouped = frappe.get_list(dt, fields=["status", {"COUNT": "name", "as": "total"}], group_by="status", limit_page_length=100)
        metrics.append({"key": dt, "label": title, "definition": "Tất cả hồ sơ được phép đọc trong scope hiện tại, gồm trạng thái đã kết thúc.", "value": sum(int(r.total) for r in grouped), "doctype": dt})
        if dt == "SHD Work Order":
            work_status = [{"status": r.status or "", "total": int(r.total)} for r in grouped]
    for dt, filters, key, title, definition in [
        ("SHD Request", {"status": ["not in", ["Closed", "Cancelled", "Duplicate"]], "restoration_due": ["<", now_datetime()], "restored_at": ["is", "not set"]}, "late_requests", "Quá hạn khôi phục", "Request chưa khôi phục, hạn khôi phục nhỏ hơn giờ server; không tính terminal."),
        ("SHD Work Order", {"status": ["in", ["Assigned", "In progress"]], "scheduled_end": ["<", now_datetime()]}, "late_work", "Công việc quá lịch", "Gói Assigned/In progress có lịch kết thúc nhỏ hơn giờ server."),
    ]:
        if frappe.has_permission(dt, "read"):
            count = frappe.get_list(dt, filters=filters, fields=[{"COUNT": "name", "as": "total"}])[0].total
            metrics.append({"key": key, "label": title, "definition": definition, "value": int(count), "doctype": dt})
    return envelope({"metrics": metrics, "work_status": work_status})


@frappe.whitelist(methods=["POST"])
def lookup(kind, search="", offset=0, limit=20, reference_doctype=None, reference_name=None):
    _staff(); _arguments({"kind", "search", "offset", "limit", "reference_doctype", "reference_name"})
    offset, limit = _page(offset, limit)
    if not isinstance(search, str) or len(search) > 140:
        frappe.throw("Search exceeds workspace bound")
    if kind in READ_TYPES:
        dt = _type(kind); title = next((k for k in TITLES if frappe.get_meta(dt).has_field(k)), "name")
        filters = {title: ["like", "%" + search + "%"]} if search else {}
        if kind == "Customer":
            filters["name"] = ["in", [x.customer for x in _customer_names()]]
        filters.update(_assignment_filter(dt))
        rows = frappe.get_list(dt, filters=filters, fields=["name", title], start=offset, page_length=limit + 1, order_by="name asc")
    elif kind == "Company":
        values = sorted({g.company for g in grants() if (not g.valid_until or g.valid_until > now_datetime()) and "read" in {x.strip() for x in (g.actions or "").split(",")}})
        if frappe.session.user == "Administrator":
            values = frappe.get_list("Company", pluck="name", limit_page_length=500)
        rows = [{"name": x} for x in values if search.casefold() in x.casefold()][offset:offset + limit + 1];title = "name"
    elif kind in ("Item", "Warehouse", "Supplier", "Price List"):
        _staff("operations")
        if not reference_doctype or not reference_name:
            frappe.throw("Authorized source required for lookup")
        parent = _visible(reference_doctype, reference_name)
        company = parent.get("company")
        filters = {"disabled": 0} if kind in ("Item", "Warehouse", "Supplier") else {"enabled": 1, "selling": 1}
        title = {"Item": "item_name", "Warehouse": "warehouse_name", "Supplier": "supplier_name", "Price List": "name"}[kind]
        if search:filters[title] = ["like", "%" + search + "%"]
        if kind == "Warehouse":
            filters.update(company=company, is_group=0)
            current = [g for g in grants() if g.company == company and g.resource_type in ("All", "Inventory")
                       and (not g.valid_until or g.valid_until > now_datetime())
                       and "read" in {x.strip() for x in (g.actions or "").split(",")}
                       and all(not g.get(k) or g.get(k) == parent.get(k) for k in ("customer", "site"))]
            allowed = [g.warehouse for g in current if g.warehouse]
            if not any(not g.warehouse for g in current) and frappe.session.user != "Administrator":
                filters["name"] = ["in", allowed]
        rows = frappe.get_list(kind, filters=filters, fields=["name", title], start=offset, page_length=limit + 1, order_by="name asc")
    else:
        frappe.throw("Unsupported workspace lookup")
    return envelope({"items": [{"name": r["name"], "label": str(r.get(title) or r["name"])} for r in rows[:limit]]},
                    {"offset": offset, "limit": limit, "has_more": len(rows) > limit})


@frappe.whitelist(methods=["POST"])
def command_outcome(command, idempotency_key):
    _staff(flag=False); _arguments({"command", "idempotency_key"})
    from smart_helpdesk.api import handlers
    handler = handlers().get(command)
    if command in ("available_stock", "search_knowledge") or not handler or frappe.session.user != "Administrator" and not handler.allowed_roles & roles():
        frappe.throw("Workspace unavailable", frappe.PermissionError)
    if not isinstance(idempotency_key, str) or not 8 <= len(idempotency_key) <= 160:
        frappe.throw("Valid idempotency key required")
    name = digest({"actor": frappe.session.user, "command": command, "key": idempotency_key})
    if not frappe.db.exists("SHD Command", name):
        return envelope({"status": "Unknown", "result": None})
    receipt = frappe.get_doc("SHD Command", name)
    for check in (data(receipt.details) or {}).get("access_checks", []):
        require(frappe.get_doc(check["doctype"], check["name"]), check["action"])
    return envelope({"status": "Applied" if receipt.status == "Applied" else "Unknown",
                     "result": data(receipt.result) if receipt.status == "Applied" else None})
