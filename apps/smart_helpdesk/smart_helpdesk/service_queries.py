"""Contract IC-06, B03 & B04 permission-aware service read/evidence APIs (Member 2: M02/M03/M04/M08)."""
import base64
import binascii
from datetime import UTC, datetime, time, timedelta
from decimal import Decimal
import json
import os
from zoneinfo import ZoneInfo

import frappe
from frappe.utils import cint, get_datetime, getdate, now_datetime

from smart_helpdesk.core import data, read
from smart_helpdesk.security import grants, permits, roles
from smart_helpdesk.sla import (
    active_waits_by_request,
    due_soon_threshold,
    iso_timestamp,
    site_timezone,
    source_ref,
)

VALID_KINDS = ("REQUEST", "PM", "FINDING")
ATTENTION_ORDER = {"OVERDUE": 0, "DUE_SOON": 1, "MISSING_DATA": 2, "WAITING": 3}
SCHEDULE_ROLES = {"AIS Dispatcher", "AIS Service Manager", "AIS Field Technician"}
WO_ASSIGNABLE_STATUSES = ("Planned", "Assigned")
ALLOWED_EVIDENCE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".pdf", ".txt", ".csv"}
MAX_EVIDENCE_BYTES = 10 * 1024 * 1024


def _parse_kinds(kinds):
    if kinds is None or kinds == "":
        return list(VALID_KINDS)
    if isinstance(kinds, str):
        try:
            kinds = json.loads(kinds)
        except ValueError:
            kinds = [k.strip() for k in kinds.split(",") if k.strip()]
    if not isinstance(kinds, (list, tuple)) or not kinds or any(k not in VALID_KINDS for k in kinds):
        frappe.throw("Invalid kinds filter; expected subset of REQUEST, PM, FINDING")
    return list(dict.fromkeys(kinds))


def _parse_pagination(offset, limit):
    try:
        parsed_offset = int(0 if offset is None else offset)
        parsed_limit = int(20 if limit is None else limit)
    except (TypeError, ValueError):
        frappe.throw("offset and limit must be integers")
    if parsed_offset < 0 or not 1 <= parsed_limit <= 100:
        frappe.throw("offset must be >= 0 and limit must be between 1 and 100")
    return parsed_offset, parsed_limit


def _user_allows_scope_filter(customer, site):
    if frappe.session.user == "Administrator":
        return True
    from smart_helpdesk.security import grants

    active_grants = [
        g for g in grants(frappe.session.user)
        if g.resource_type in ("All", "Service")
        and (not g.valid_until or get_datetime(g.valid_until) > now_datetime())
        and "read" in {a.strip() for a in (g.actions or "").split(",")}
    ]
    if not active_grants:
        return False
    allowed_customers = {g.customer for g in active_grants if g.customer}
    allowed_sites = {g.site for g in active_grants if g.site}
    if customer and all(bool(g.customer) for g in active_grants) and customer not in allowed_customers:
        return False
    if site and all(bool(g.site) for g in active_grants) and site not in allowed_sites:
        return False
    return True


def _classify_deadline(due_dt, now, threshold, is_waiting=False):
    if not due_dt:
        return "MISSING_DATA"
    if now > due_dt:
        return "OVERDUE"
    if (due_dt - now) <= threshold:
        return "DUE_SOON"
    if is_waiting:
        return "WAITING"
    return None


def _request_attention_items(customer, site, owner, now, tz_name):
    filters = [["status", "not in", ["Closed", "Rejected", "Cancelled"]]]
    if customer:
        filters.append(["customer", "=", customer])
    if site:
        filters.append(["site", "=", site])
    if owner:
        filters.append(["service_owner", "=", owner])

    rows = frappe.qb.get_query(
        "SHD Request",
        fields=[
            "name", "revision", "company", "customer", "site", "status",
            "service_owner", "acknowledged_at", "response_due", "restoration_due", "restored_at",
        ],
        filters=filters,
        order_by="creation asc, name asc",
        ignore_permissions=False,
    ).run(as_dict=True)

    wait_map = active_waits_by_request([r.name for r in rows], tz_name)
    resp_threshold = due_soon_threshold("RESPONSE")
    rest_threshold = due_soon_threshold("RESTORATION")

    items = []
    for r in rows:
        waits = [
            {
                "source": w["source"],
                "reason": w["reason"],
                "owner": w["owner"],
                "eta": w["eta"],
                "started_at": w["started_at"],
            }
            for w in wait_map.get(r.name, [])
        ]
        is_waiting = bool(r.status == "Waiting" or waits)
        obligations = []
        if not r.acknowledged_at:
            obligations.append(("RESPONSE", r.response_due, resp_threshold))
        if not r.restored_at:
            obligations.append(("RESTORATION", r.restoration_due, rest_threshold))

        for due_kind, raw_due, threshold in obligations:
            due_dt = get_datetime(raw_due) if raw_due else None
            attention = _classify_deadline(due_dt, now, threshold, is_waiting=is_waiting)
            if not attention:
                continue
            items.append({
                "source": source_ref("SHD Request", r.name, r.revision),
                "kind": "REQUEST",
                "company": r.company,
                "customer": r.customer or None,
                "site": r.site or None,
                "owner": r.service_owner or None,
                "status": r.status,
                "due_at": iso_timestamp(raw_due, tz_name),
                "due_kind": due_kind,
                "attention": attention,
                "waits": waits if is_waiting else [],
                "_sort_due": due_dt or datetime.max,
            })
    return items


def _pm_attention_items(customer, site, owner, now, tz_name):
    filters = [["status", "not in", ["Completed", "Cancelled"]]]
    if customer:
        filters.append(["customer", "=", customer])
    if site:
        filters.append(["site", "=", site])

    rows = frappe.qb.get_query(
        "SHD PM Occurrence",
        fields=["name", "revision", "company", "customer", "site", "status", "plan", "due_original"],
        filters=filters,
        order_by="due_original asc, name asc",
        ignore_permissions=False,
    ).run(as_dict=True)

    plan_names = list({r.plan for r in rows if r.plan})
    plan_owners = {}
    if plan_names:
        for p in frappe.qb.get_query(
            "SHD PM Plan",
            fields=["name", "service_owner"],
            filters=[["name", "in", plan_names]],
            ignore_permissions=False,
        ).run(as_dict=True):
            plan_owners[p.name] = p.service_owner

    pm_threshold = due_soon_threshold("PM_ORIGINAL")
    today = getdate(now)
    items = []
    for r in rows:
        pm_owner = plan_owners.get(r.plan) or None
        if owner and pm_owner != owner:
            continue
        due_d = getdate(r.due_original) if r.due_original else None
        if not due_d:
            attention = "MISSING_DATA"
            sort_due = datetime.max
        elif due_d < today:
            attention = "OVERDUE"
            sort_due = datetime.combine(due_d, time.max)
        elif due_d == today or (datetime.combine(due_d, time.min) - now) <= pm_threshold:
            attention = "DUE_SOON"
            sort_due = datetime.combine(due_d, time.max)
        else:
            continue
        items.append({
            "source": source_ref("SHD PM Occurrence", r.name, r.revision),
            "kind": "PM",
            "company": r.company,
            "customer": r.customer or None,
            "site": r.site or None,
            "owner": pm_owner,
            "status": r.status,
            "due_at": iso_timestamp(r.due_original, tz_name),
            "due_kind": "PM_ORIGINAL",
            "attention": attention,
            "waits": [],
            "_sort_due": sort_due,
        })
    return items


def _finding_attention_items(customer, site, owner, now, tz_name):
    filters = [["status", "in", ["Open", "Monitoring", "Repair pending"]]]
    if customer:
        filters.append(["customer", "=", customer])
    if site:
        filters.append(["site", "=", site])
    if owner:
        filters.append(["service_owner", "=", owner])

    rows = frappe.qb.get_query(
        "SHD Finding",
        fields=["name", "revision", "company", "customer", "site", "status", "service_owner", "due_at"],
        filters=filters,
        order_by="due_at asc, name asc",
        ignore_permissions=False,
    ).run(as_dict=True)

    finding_threshold = due_soon_threshold("FINDING")
    items = []
    for r in rows:
        due_dt = get_datetime(r.due_at) if r.due_at else None
        attention = _classify_deadline(due_dt, now, finding_threshold, is_waiting=False)
        if not attention:
            continue
        items.append({
            "source": source_ref("SHD Finding", r.name, r.revision),
            "kind": "FINDING",
            "company": r.company,
            "customer": r.customer or None,
            "site": r.site or None,
            "owner": r.service_owner or None,
            "status": r.status,
            "due_at": iso_timestamp(r.due_at, tz_name),
            "due_kind": "FINDING",
            "attention": attention,
            "waits": [],
            "_sort_due": due_dt or datetime.max,
        })
    return items


@frappe.whitelist(methods=["POST"])
def list_attention_items(customer=None, site=None, owner=None, kinds=None, offset=0, limit=20):
    """IC-06: Permission-scoped service/PM/finding attention queue."""
    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw("Authentication required", frappe.PermissionError)

    parsed_kinds = _parse_kinds(kinds)
    parsed_offset, parsed_limit = _parse_pagination(offset, limit)
    tz_name = site_timezone()
    observed_at = datetime.now(UTC).isoformat()

    if not _user_allows_scope_filter(customer, site):
        return {
            "contract_version": "1.0",
            "observed_at": observed_at,
            "timezone": tz_name,
            "data": {"items": []},
            "page": {"offset": parsed_offset, "limit": parsed_limit, "has_more": False},
        }

    now = now_datetime()
    items = []
    if "REQUEST" in parsed_kinds:
        items.extend(_request_attention_items(customer, site, owner, now, tz_name))
    if "PM" in parsed_kinds:
        items.extend(_pm_attention_items(customer, site, owner, now, tz_name))
    if "FINDING" in parsed_kinds:
        items.extend(_finding_attention_items(customer, site, owner, now, tz_name))

    items.sort(key=lambda row: (
        ATTENTION_ORDER[row["attention"]],
        row["_sort_due"],
        row["source"]["doctype"],
        row["source"]["name"],
        row["due_kind"] or "",
    ))
    for row in items:
        row.pop("_sort_due", None)

    window = items[parsed_offset:parsed_offset + parsed_limit + 1]
    has_more = len(window) > parsed_limit
    return {
        "contract_version": "1.0",
        "observed_at": observed_at,
        "timezone": tz_name,
        "data": {"items": window[:parsed_limit]},
        "page": {"offset": parsed_offset, "limit": parsed_limit, "has_more": has_more},
    }


def _require_schedule_role():
    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw("Authentication required", frappe.PermissionError)
    user_roles = roles(user)
    if user != "Administrator" and not (user_roles & SCHEDULE_ROLES):
        frappe.throw("Dispatch schedule access requires Dispatcher, Service Manager or Field Technician role", frappe.PermissionError)
    return user, user_roles


def _parse_local_datetime(value, tz_name):
    if not value:
        frappe.throw("Timestamp is required")
    try:
        parsed = get_datetime(value)
    except (TypeError, ValueError):
        frappe.throw("Invalid timestamp")
    if parsed.tzinfo:
        parsed = parsed.astimezone(ZoneInfo(tz_name)).replace(tzinfo=None)
    return parsed


def _parse_schedule_window(start_date, end_date, tz_name):
    today = datetime.now(ZoneInfo(tz_name)).date()
    start_d = getdate(start_date) if start_date else today
    end_d = getdate(end_date) if end_date else start_d
    if end_d < start_d:
        frappe.throw("end_date cannot precede start_date")
    if (end_d - start_d).days > 31:
        frappe.throw("Schedule window cannot exceed 31 days")
    return start_d, end_d, datetime.combine(start_d, time.min), datetime.combine(end_d + timedelta(days=1), time.min)


def _get_ic02_provider():
    try:
        from smart_helpdesk.supply_queries import get_material_readiness
        return get_material_readiness
    except ImportError:
        return None


def _batch_material_readiness(work_orders, needed_at_by_wo, tz_name):
    """Evaluate material readiness per WO without N+1 queries; delegates to IC-02 when available."""
    ic02_provider = _get_ic02_provider()
    out = {}
    if not work_orders:
        return out

    if ic02_provider:
        for wo in work_orders:
            needed_at = needed_at_by_wo.get(wo.name) or now_datetime()
            try:
                res = ic02_provider(work_order_id=wo.name, needed_at=iso_timestamp(needed_at, tz_name))
                payload = res.get("data", res) if isinstance(res, dict) else {}
                out[wo.name] = {
                    "ready": bool(payload.get("ready", True)),
                    "status": "READY" if payload.get("ready", True) else "SHORTAGE",
                    "source": "ic02_supply_queries",
                    "items": payload.get("items", []),
                }
            except Exception:
                out[wo.name] = {
                    "ready": None,
                    "status": "RESOURCE_UNAVAILABLE",
                    "source": "ic02_supply_queries",
                    "items": [],
                }
        return out

    wos_with_materials = [wo for wo in work_orders if data(wo.material_requirements)]
    res_map = {}
    if wos_with_materials:
        wo_names = [wo.name for wo in wos_with_materials]
        rows = frappe.qb.get_query(
            "SHD Reservation",
            fields=["name", "revision", "work_order", "item", "warehouse", "remaining_qty", "expires_at", "status"],
            filters=[["work_order", "in", wo_names], ["status", "in", ["Held", "Partially consumed"]]],
            ignore_permissions=False,
        ).run(as_dict=True)
        for row in rows:
            res_map.setdefault((row.work_order, row.item, row.warehouse), []).append(row)

    for wo in work_orders:
        reqs = data(wo.material_requirements) or []
        if not reqs:
            out[wo.name] = {"ready": True, "status": "NOT_REQUIRED", "source": "work_order_declaration", "items": []}
            continue

        # Enforce Inventory read permission on every required warehouse (IC-02 Rule: never drop unauthorized warehouses).
        unauthorized = any(
            not permits(frappe._dict(
                doctype="SHD Reservation",
                company=wo.company,
                customer=wo.customer,
                site=wo.site,
                warehouse=r["warehouse"],
                work_order=wo.name,
            ), action="read")
            for r in reqs
        )
        if unauthorized:
            out[wo.name] = {
                "ready": None,
                "status": "RESOURCE_UNAVAILABLE",
                "source": "pending_ic02_scope_restricted",
                "items": [],
            }
            continue

        needed_at = needed_at_by_wo.get(wo.name) or now_datetime()
        item_summaries = []
        all_ready = True
        for r in reqs:
            req_qty = Decimal(str(r["quantity"]))
            holds = res_map.get((wo.name, r["item"], r["warehouse"]), [])
            valid_qty = Decimal(0)
            expired_qty = Decimal(0)
            hold_items = []
            for h in holds:
                rem = Decimal(str(h.remaining_qty))
                usable = get_datetime(h.expires_at) > needed_at
                if usable:
                    valid_qty += rem
                else:
                    expired_qty += rem
                hold_items.append({
                    "source": source_ref("SHD Reservation", h.name, h.revision),
                    "status": h.status,
                    "remaining_qty": str(rem),
                    "expires_at": iso_timestamp(h.expires_at, tz_name),
                    "usable_through_needed_at": usable,
                })
            shortage = max(Decimal(0), req_qty - valid_qty)
            if shortage > 0:
                all_ready = False
            item_summaries.append({
                "item": r["item"],
                "warehouse": r["warehouse"],
                "required_qty": str(req_qty),
                "reserved_for_work_order_qty": str(valid_qty),
                "expired_before_needed_at_qty": str(expired_qty),
                "shortage_qty": str(shortage),
                "reservations": hold_items,
            })
        out[wo.name] = {
            "ready": all_ready,
            "status": "READY" if all_ready else "SHORTAGE",
            "source": "fallback_pending_ic02",
            "items": item_summaries,
        }
    return out


def _batch_work_order_context(work_orders):
    """Batch-resolve WorkSource, origin (Incident/Request/PM), Equipment, and Site names without N+1 queries."""
    if not work_orders:
        return {}
    source_names = list({wo.source for wo in work_orders if wo.source})
    sources = {}
    if source_names:
        for s in frappe.qb.get_query(
            "SHD Work Source",
            fields=["name", "origin_kind", "incident", "request", "pm_occurrence"],
            filters=[["name", "in", source_names]],
            ignore_permissions=False,
        ).run(as_dict=True):
            sources[s.name] = s

    inc_ids = list({s.incident for s in sources.values() if s.incident})
    req_ids = list({s.request for s in sources.values() if s.request})
    pm_ids = list({s.pm_occurrence for s in sources.values() if s.pm_occurrence})

    incidents = {}
    if inc_ids:
        for r in frappe.qb.get_query(
            "SHD Incident",
            fields=["name", "equipment", "subject"],
            filters=[["name", "in", inc_ids]],
            ignore_permissions=False,
        ).run(as_dict=True):
            incidents[r.name] = r

    requests_by_name = {}
    requests_by_incident = {}
    req_fields = ["name", "incident", "equipment", "subject", "priority", "response_due", "restoration_due", "status"]
    all_reqs = []
    for key, ids in (("name", req_ids), ("incident", inc_ids)):
        if ids:
            all_reqs.extend(frappe.qb.get_query(
                "SHD Request",
                fields=req_fields,
                filters=[[key, "in", ids]],
                order_by="creation asc",
                ignore_permissions=False,
            ).run(as_dict=True))

    for r in all_reqs:
        requests_by_name[r.name] = r
        if r.incident and r.incident not in requests_by_incident:
            requests_by_incident[r.incident] = r

    pms = {}
    if pm_ids:
        for r in frappe.qb.get_query(
            "SHD PM Occurrence",
            fields=["name", "equipment", "period_key", "due_original", "due_adjusted"],
            filters=[["name", "in", pm_ids]],
            ignore_permissions=False,
        ).run(as_dict=True):
            pms[r.name] = r

    eq_ids = set()
    for inc in incidents.values():
        if inc.equipment:
            eq_ids.add(inc.equipment)
    for req in requests_by_name.values():
        if req.equipment:
            eq_ids.add(req.equipment)
    for pm in pms.values():
        if pm.equipment:
            eq_ids.add(pm.equipment)

    equipments = {}
    if eq_ids:
        for eq in frappe.qb.get_query(
            "SHD Equipment",
            fields=["name", "equipment_code", "model", "serial_number"],
            filters=[["name", "in", list(eq_ids)]],
            ignore_permissions=False,
        ).run(as_dict=True):
            equipments[eq.name] = eq

    site_ids = list({wo.site for wo in work_orders if wo.site})
    sites = {}
    if site_ids:
        for st in frappe.qb.get_query(
            "SHD Site",
            fields=["name", "title"],
            filters=[["name", "in", site_ids]],
            ignore_permissions=False,
        ).run(as_dict=True):
            sites[st.name] = st.title

    ctx = {}
    for wo in work_orders:
        src = sources.get(wo.source)
        origin_kind = src.origin_kind if src else None
        origin_id = (src.incident or src.request or src.pm_occurrence) if src else None
        origin_doctype = (
            "SHD Incident" if (src and src.incident) else
            "SHD Request" if (src and src.request) else
            "SHD PM Occurrence" if (src and src.pm_occurrence) else None
        )
        eq_id, subject, priority, resp_due, rest_due = None, None, None, None, None
        if src and src.incident:
            inc = incidents.get(src.incident)
            req = requests_by_incident.get(src.incident)
            eq_id = inc.equipment if inc else (req.equipment if req else None)
            subject = inc.subject if inc else (req.subject if req else None)
            if req:
                priority, resp_due, rest_due = req.priority, req.response_due, req.restoration_due
        elif src and src.request:
            req = requests_by_name.get(src.request)
            if req:
                eq_id, subject, priority, resp_due, rest_due = req.equipment, req.subject, req.priority, req.response_due, req.restoration_due
        elif src and src.pm_occurrence:
            pm = pms.get(src.pm_occurrence)
            if pm:
                eq_id = pm.equipment
                subject = f"PM kỳ {pm.period_key} (hạn {pm.due_original})"
        eq = equipments.get(eq_id) if eq_id else None
        ctx[wo.name] = {
            "origin_kind": origin_kind,
            "origin_doctype": origin_doctype,
            "origin_id": origin_id,
            "equipment": eq_id,
            "equipment_code": eq.equipment_code if eq else None,
            "equipment_model": eq.model if eq else None,
            "subject": subject or wo.scope,
            "priority": priority or "Medium",
            "response_due": resp_due,
            "restoration_due": rest_due,
            "site_title": sites.get(wo.site) or wo.site or "",
        }
    return ctx


def _serialize_work_order_card(wo, ctx, readiness, tz_name):
    info = ctx.get(wo.name, {})
    return {
        "source": source_ref("SHD Work Order", wo.name, wo.revision),
        "work_order": wo.name,
        "revision": int(wo.revision or 1),
        "company": wo.company,
        "customer": wo.customer or "",
        "site": wo.site or "",
        "site_title": info.get("site_title", ""),
        "status": wo.status,
        "can_reassign": wo.status in WO_ASSIGNABLE_STATUSES,
        "package_key": wo.package_key,
        "scope": wo.scope,
        "required_for_restoration": bool(wo.required_for_restoration),
        "technician": wo.technician or None,
        "required_skill": wo.required_skill or None,
        "scheduled_start": iso_timestamp(wo.scheduled_start, tz_name),
        "scheduled_end": iso_timestamp(wo.scheduled_end, tz_name),
        "scheduled_start_local": str(wo.scheduled_start) if wo.scheduled_start else None,
        "scheduled_end_local": str(wo.scheduled_end) if wo.scheduled_end else None,
        "origin_kind": info.get("origin_kind"),
        "origin_doctype": info.get("origin_doctype"),
        "origin_id": info.get("origin_id"),
        "equipment": info.get("equipment"),
        "equipment_code": info.get("equipment_code"),
        "equipment_model": info.get("equipment_model"),
        "subject": info.get("subject") or wo.scope,
        "priority": info.get("priority") or "Medium",
        "response_due": iso_timestamp(info.get("response_due"), tz_name),
        "restoration_due": iso_timestamp(info.get("restoration_due"), tz_name),
        "material_readiness": readiness.get(wo.name, {"ready": True, "status": "NOT_REQUIRED", "items": []}),
    }


def _fetch_technician_rosters(company=None, technician=None, skill=None, tz_name="Asia/Ho_Chi_Minh"):
    filters = [["status", "=", "Active"]]
    if company:
        filters.append(["company", "=", company])
    if technician:
        filters.append(["user", "=", technician])

    rows = frappe.qb.get_query(
        "SHD Technician",
        fields=["name", "revision", "company", "user", "skills", "available_from", "available_until", "status"],
        filters=filters,
        order_by="user asc, name asc",
        ignore_permissions=False,
    ).run(as_dict=True)

    user_ids = list({r.user for r in rows if r.user})
    user_map = {}
    if user_ids:
        for u in frappe.get_all("User", filters={"name": ["in", user_ids]}, fields=["name", "full_name", "enabled"]):
            user_map[u.name] = u

    out = []
    for r in rows:
        skills_list = data(r.skills) or []
        if skill and skill not in skills_list:
            continue
        u_info = user_map.get(r.user, {})
        out.append({
            "source": source_ref("SHD Technician", r.name, r.revision),
            "user": r.user,
            "full_name": u_info.get("full_name") or r.user,
            "enabled": bool(u_info.get("enabled", 1)),
            "company": r.company,
            "skills": skills_list,
            "available_from": iso_timestamp(r.available_from, tz_name),
            "available_until": iso_timestamp(r.available_until, tz_name),
            "available_from_local": str(r.available_from),
            "available_until_local": str(r.available_until),
            "status": r.status,
            "_from_dt": get_datetime(r.available_from),
            "_until_dt": get_datetime(r.available_until),
        })
    return out


@frappe.whitelist(methods=["POST"])
def get_dispatch_schedule(start_date=None, end_date=None, technician=None, status=None,
                          work_order=None, customer=None, site=None, skill=None, company=None):
    """B03: Permission-scoped dispatch schedule bounded to [start_date, end_date] with zero N+1 queries."""
    user, user_roles = _require_schedule_role()
    tz_name = site_timezone()
    observed_at = datetime.now(UTC).isoformat()
    start_d, end_d, window_start, window_end = _parse_schedule_window(start_date, end_date, tz_name)

    can_assign = (user == "Administrator" or bool(user_roles & {"AIS Dispatcher", "AIS Service Manager"}))
    ic02_integrated = bool(_get_ic02_provider())

    if not _user_allows_scope_filter(customer, site):
        return {
            "contract_version": "1.0",
            "observed_at": observed_at,
            "timezone": tz_name,
            "data": {
                "window": {"start_date": str(start_d), "end_date": str(end_d)},
                "capabilities": {"can_assign": can_assign, "supply_queries_integrated": ic02_integrated},
                "technicians": [],
                "bookings": [],
                "unassigned_work_orders": [],
            },
        }

    tech_list = _fetch_technician_rosters(company=company, technician=technician, skill=skill, tz_name=tz_name)

    base_filters = [["status", "not in", ["Closed", "Cancelled"]]]
    if company:
        base_filters.append(["company", "=", company])
    if customer:
        base_filters.append(["customer", "=", customer])
    if site:
        base_filters.append(["site", "=", site])
    if work_order:
        base_filters.append(["name", "=", work_order])
    if status:
        base_filters.append(["status", "=", status])

    booking_filters = list(base_filters) + [
        ["scheduled_start", "<", window_end],
        ["scheduled_end", ">", window_start],
    ]
    if technician:
        booking_filters.append(["technician", "=", technician])
    if skill:
        booking_filters.append(["required_skill", "=", skill])

    wo_fields = [
        "name", "revision", "company", "customer", "site", "status", "source",
        "package_key", "scope", "required_for_restoration", "technician",
        "required_skill", "scheduled_start", "scheduled_end", "material_requirements", "creation",
    ]
    booking_wos = frappe.qb.get_query(
        "SHD Work Order",
        fields=wo_fields,
        filters=booking_filters,
        order_by="scheduled_start asc, name asc",
        ignore_permissions=False,
    ).run(as_dict=True)

    # Backlog / assignable WOs (bounded to 100 recent Planned or Assigned WOs matching filters)
    backlog_filters = list(base_filters)
    if not status:
        backlog_filters.append(["status", "in", list(WO_ASSIGNABLE_STATUSES)])
    if technician and status != "Planned":
        backlog_filters.append(["technician", "=", technician])
    if skill and status == "Assigned":
        backlog_filters.append(["required_skill", "=", skill])

    backlog_wos = frappe.qb.get_query(
        "SHD Work Order",
        fields=wo_fields,
        filters=backlog_filters,
        order_by="creation desc, name asc",
        limit=100,
        ignore_permissions=False,
    ).run(as_dict=True)

    combined_by_name = {w.name: w for w in booking_wos}
    for w in backlog_wos:
        combined_by_name.setdefault(w.name, w)
    all_wos = list(combined_by_name.values())

    ctx = _batch_work_order_context(all_wos)
    now = now_datetime()
    needed_map = {w.name: (get_datetime(w.scheduled_end) if w.scheduled_end else now) for w in all_wos}
    readiness = _batch_material_readiness(all_wos, needed_map, tz_name)

    for t in tech_list:
        t.pop("_from_dt", None)
        t.pop("_until_dt", None)

    return {
        "contract_version": "1.0",
        "observed_at": observed_at,
        "timezone": tz_name,
        "data": {
            "window": {"start_date": str(start_d), "end_date": str(end_d)},
            "capabilities": {"can_assign": can_assign, "supply_queries_integrated": ic02_integrated},
            "technicians": tech_list,
            "bookings": [_serialize_work_order_card(w, ctx, readiness, tz_name) for w in booking_wos],
            "unassigned_work_orders": [_serialize_work_order_card(w, ctx, readiness, tz_name) for w in backlog_wos],
        },
    }


@frappe.whitelist(methods=["POST"])
def check_dispatch_candidates(work_order_id, starts_at, ends_at, required_skill=None):
    """Advisory pre-check of technician skills, availability, slot conflicts and material readiness.
    Server `api.execute('assign', ...)` with FOR UPDATE locking remains the sole write authority.
    """
    user, user_roles = _require_schedule_role()
    if user != "Administrator" and not (user_roles & {"AIS Dispatcher", "AIS Service Manager"}):
        frappe.throw("Only Dispatcher or Service Manager can evaluate dispatch candidates", frappe.PermissionError)

    tz_name = site_timezone()
    observed_at = datetime.now(UTC).isoformat()
    wo = read("SHD Work Order", work_order_id, "read")

    start = _parse_local_datetime(starts_at, tz_name)
    end = _parse_local_datetime(ends_at, tz_name)
    skill = (required_skill or wo.required_skill or "").strip()

    tech_list = _fetch_technician_rosters(company=wo.company, tz_name=tz_name)
    tech_users = [t["user"] for t in tech_list]

    conflicts_by_tech = {}
    if tech_users and end > start:
        overlapping = frappe.qb.get_query(
            "SHD Work Order",
            fields=["name", "technician", "scheduled_start", "scheduled_end", "status"],
            filters=[
                ["technician", "in", tech_users],
                ["status", "not in", ["Closed", "Cancelled"]],
                ["scheduled_start", "<", end],
                ["scheduled_end", ">", start],
                ["name", "!=", wo.name],
            ],
            ignore_permissions=False,
        ).run(as_dict=True)
        for row in overlapping:
            conflicts_by_tech.setdefault(row.technician, []).append({
                "work_order": row.name,
                "status": row.status,
                "scheduled_start": iso_timestamp(row.scheduled_start, tz_name),
                "scheduled_end": iso_timestamp(row.scheduled_end, tz_name),
            })

    readiness = _batch_material_readiness([wo], {wo.name: end}, tz_name).get(wo.name)
    wo_assignable = wo.status in WO_ASSIGNABLE_STATUSES

    candidates = []
    for t in tech_list:
        reasons = []
        if not t["enabled"]:
            reasons.append("Tài khoản kỹ thuật viên đã bị khóa")
        if end <= start:
            reasons.append("Khung giờ kết thúc phải sau giờ bắt đầu")
        elif not (t["_from_dt"] <= start < end <= t["_until_dt"]):
            reasons.append(f"Ngoài khung khả dụng ({t['available_from_local']} – {t['available_until_local']})")
        has_skill = bool(skill) and (skill in t["skills"])
        if not skill:
            reasons.append("Chưa chọn kỹ năng yêu cầu")
        elif not has_skill:
            reasons.append(f"Thiếu kỹ năng '{skill}' (có: {', '.join(t['skills']) or 'trống'})")
        tech_conflicts = conflicts_by_tech.get(t["user"], [])
        if tech_conflicts:
            reasons.append("Trùng lịch với " + ", ".join(c["work_order"] for c in tech_conflicts))
        if not wo_assignable:
            reasons.append(f"Work Order đang ở trạng thái '{wo.status}', không cho phép đổi lịch")
        if readiness and readiness.get("ready") is False:
            reasons.append("Vật tư chưa giữ chỗ đủ tới hết khung giờ dự kiến")

        candidates.append({
            "technician": t["user"],
            "full_name": t["full_name"],
            "skills": t["skills"],
            "available_from": t["available_from"],
            "available_until": t["available_until"],
            "has_skill": has_skill,
            "is_available": t["enabled"] and end > start and (t["_from_dt"] <= start < end <= t["_until_dt"]),
            "has_conflict": bool(tech_conflicts),
            "conflicting_work_orders": tech_conflicts,
            "eligible": len(reasons) == 0,
            "reasons": reasons,
        })

    return {
        "contract_version": "1.0",
        "observed_at": observed_at,
        "timezone": tz_name,
        "data": {
            "work_order": source_ref("SHD Work Order", wo.name, wo.revision),
            "wo_status": wo.status,
            "wo_assignable": wo_assignable,
            "material_readiness": readiness,
            "candidates": candidates,
        },
    }


def _batch_callback_and_visit_counts(work_orders, wo_context):
    """Resolve read-only callback and FTFR visit count context per Work Order."""
    if not work_orders:
        return {}
    inc_ids = list({
        wo_context[w.name]["origin_id"]
        for w in work_orders
        if wo_context.get(w.name, {}).get("origin_kind") == "INCIDENT" and wo_context[w.name].get("origin_id")
    })
    incidents = {}
    if inc_ids:
        for inc in frappe.qb.get_query(
            "SHD Incident",
            fields=["name", "callback_of", "callback_classification", "callback_window_hours", "restored_at", "detected_at"],
            filters=[["name", "in", inc_ids]],
            ignore_permissions=False,
        ).run(as_dict=True):
            incidents[inc.name] = inc

    wo_names = [w.name for w in work_orders]
    visit_counts = {}
    if wo_names:
        for v in frappe.qb.get_query(
            "SHD Visit",
            fields=["name", "work_order"],
            filters=[["work_order", "in", wo_names]],
            ignore_permissions=False,
        ).run(as_dict=True):
            visit_counts[v.work_order] = visit_counts.get(v.work_order, 0) + 1

    out = {}
    for w in work_orders:
        info = wo_context.get(w.name, {})
        inc = incidents.get(info.get("origin_id")) if info.get("origin_kind") == "INCIDENT" else None
        v_count = visit_counts.get(w.name, 0)
        cb_class = inc.callback_classification if inc else None
        out[w.name] = {
            "incident": inc.name if inc else None,
            "callback_of": inc.callback_of if inc else None,
            "callback_classification": cb_class,
            "callback_window_hours": float(inc.callback_window_hours) if inc and inc.callback_window_hours else None,
            "is_callback": cb_class == "Callback",
            "visit_count": v_count,
            "multi_visit": v_count > 1,
        }
    return out


def _estimate_gate_summary(wo, tz_name):
    """Expose only approval gate status without leaking financial rates/amounts to technicians (D06)."""
    if not wo.estimate:
        return {"has_estimate": False}
    can_read_fin = permits(frappe._dict(
        doctype="SHD Estimate", company=wo.company, customer=wo.customer, site=wo.site, work_order=wo.name
    ), "read")
    if not can_read_fin:
        return {
            "has_estimate": True,
            "gate_visible": False,
            "status": None,
            "note": "Work order có dự toán đính kèm; hệ thống kiểm tra duyệt tự động khi thực hiện.",
        }
    est = frappe.db.get_value("SHD Estimate", wo.estimate, ["name", "status", "expires_at"], as_dict=True)
    if not est:
        return {"has_estimate": True, "gate_visible": False, "status": None}
    expired = bool(est.expires_at and get_datetime(est.expires_at) <= now_datetime())
    return {
        "has_estimate": True,
        "gate_visible": True,
        "estimate_id": est.name,
        "status": est.status,
        "expires_at": iso_timestamp(est.expires_at, tz_name),
        "is_expired": expired,
        "approved_ready": est.status == "Approved" and not expired,
    }


def _fetch_wo_attachments(wo_name, visit_names, tz_name):
    """Fetch private File attachments linked to authorized Work Order or its Visits."""
    filters = [
        ["is_private", "=", 1],
        ["attached_to_doctype", "in", ["SHD Work Order", "SHD Visit"]],
        ["attached_to_name", "in", [wo_name, *visit_names]],
    ]
    rows = frappe.get_all(
        "File",
        fields=["name", "file_name", "file_url", "file_size", "is_private", "attached_to_doctype", "attached_to_name", "creation"],
        filters=filters,
        order_by="creation desc, name asc",
    )
    out = []
    for f in rows:
        if (f.attached_to_doctype == "SHD Work Order" and f.attached_to_name != wo_name) or (
            f.attached_to_doctype == "SHD Visit" and f.attached_to_name not in visit_names
        ):
            continue
        out.append({
            "name": f.name,
            "file_name": f.file_name,
            "file_url": f.file_url,
            "file_size": int(f.file_size or 0),
            "is_private": bool(f.is_private),
            "attached_to_doctype": f.attached_to_doctype,
            "attached_to_name": f.attached_to_name,
            "created_at": iso_timestamp(f.creation, tz_name),
        })
    return out


def _build_wo_execution_detail(wo, wo_card, user, user_roles, tz_name):
    """Build detailed Visit, Time Log, Material Reservation/Use, File Evidence and Workflow state for a WO."""
    visits_raw = frappe.qb.get_query(
        "SHD Visit",
        fields=["name", "revision", "status", "work_order", "technician", "started_at", "ended_at", "outcome", "evidence"],
        filters=[["work_order", "=", wo.name]],
        order_by="started_at asc, name asc",
        ignore_permissions=False,
    ).run(as_dict=True)
    visit_names = [v.name for v in visits_raw]

    logs_by_visit = {}
    if visit_names:
        # Never select cost_rate so technician views never touch internal labor valuation.
        for row in frappe.qb.get_query(
            "SHD Time Log",
            fields=["name", "revision", "visit", "work_order", "technician", "hours", "billable_hours", "work_kind", "status"],
            filters=[["visit", "in", visit_names]],
            order_by="creation asc, name asc",
            ignore_permissions=False,
        ).run(as_dict=True):
            logs_by_visit.setdefault(row.visit, []).append({
                "source": source_ref("SHD Time Log", row.name, row.revision),
                "name": row.name,
                "hours": float(row.hours or 0),
                "billable_hours": float(row.billable_hours or 0),
                "work_kind": row.work_kind,
                "status": row.status,
            })

    # Inventory visibility check (Reservations & Material Uses without unit_cost)
    has_inv_read = any(
        g.company == wo.company
        and g.resource_type in ("All", "Inventory")
        and (not g.valid_until or get_datetime(g.valid_until) > now_datetime())
        and "read" in {a.strip() for a in (g.actions or "").split(",")}
        for g in grants(user)
    ) if user != "Administrator" else True

    uses_by_visit = {}
    reservations = []
    if has_inv_read:
        if visit_names:
            for row in frappe.qb.get_query(
                "SHD Material Use",
                fields=["name", "revision", "visit", "work_order", "reservation", "item", "warehouse", "quantity", "stock_entry", "status"],
                filters=[["visit", "in", visit_names]],
                order_by="creation asc, name asc",
                ignore_permissions=False,
            ).run(as_dict=True):
                uses_by_visit.setdefault(row.visit, []).append({
                    "source": source_ref("SHD Material Use", row.name, row.revision),
                    "name": row.name,
                    "reservation": row.reservation,
                    "item": row.item,
                    "warehouse": row.warehouse,
                    "quantity": str(Decimal(str(row.quantity or 0))),
                    "stock_entry": row.stock_entry,
                    "status": row.status,
                })

        res_rows = frappe.qb.get_query(
            "SHD Reservation",
            fields=["name", "revision", "work_order", "item", "warehouse", "quantity", "remaining_qty", "expires_at", "status"],
            filters=[["work_order", "=", wo.name]],
            order_by="creation asc, name asc",
            ignore_permissions=False,
        ).run(as_dict=True)
        item_codes = list({r.item for r in res_rows if r.item})
        item_meta = {}
        if item_codes:
            for it in frappe.get_all("Item", filters={"name": ["in", item_codes]}, fields=["name", "item_name", "stock_uom"]):
                item_meta[it.name] = it
        now = now_datetime()
        active_visit = next((v for v in visits_raw if v.status == "Started"), None)
        can_consume_role = (user == "Administrator" or bool(user_roles & {"AIS Field Technician", "AIS Warehouse Keeper", "AIS Service Manager"}))
        for r in res_rows:
            qty = Decimal(str(r.quantity or 0))
            rem = Decimal(str(r.remaining_qty or 0))
            used = max(Decimal(0), qty - rem) if r.status in ("Held", "Partially consumed", "Consumed") else Decimal(0)
            exp_dt = get_datetime(r.expires_at) if r.expires_at else None
            is_expired = bool(exp_dt and exp_dt <= now)
            has_wh_operate = permits(frappe._dict(
                doctype="SHD Reservation", company=wo.company, customer=wo.customer, site=wo.site,
                warehouse=r.warehouse, work_order=wo.name,
            ), "operate")
            meta = item_meta.get(r.item, {})
            reservations.append({
                "source": source_ref("SHD Reservation", r.name, r.revision),
                "reservation": r.name,
                "item": r.item,
                "item_name": meta.get("item_name") or r.item,
                "uom": meta.get("stock_uom") or "",
                "warehouse": r.warehouse,
                "quantity": str(qty),
                "remaining_qty": str(rem),
                "used_qty": str(used),
                "status": r.status,
                "expires_at": iso_timestamp(r.expires_at, tz_name),
                "expires_at_local": str(r.expires_at) if r.expires_at else None,
                "is_expired": is_expired,
                "can_consume": bool(
                    active_visit and can_consume_role and has_wh_operate
                    and r.status in ("Held", "Partially consumed") and not is_expired and rem > 0
                ),
            })

    attachments = _fetch_wo_attachments(wo.name, visit_names, tz_name)
    files_by_visit = {}
    wo_attachments = []
    for f in attachments:
        if f["attached_to_doctype"] == "SHD Visit":
            files_by_visit.setdefault(f["attached_to_name"], []).append(f)
        else:
            wo_attachments.append(f)

    visits = []
    for idx, v in enumerate(visits_raw, start=1):
        v_logs = logs_by_visit.get(v.name, [])
        duration_hrs = None
        remaining_log_hrs = None
        if v.started_at and v.ended_at:
            duration_hrs = round((get_datetime(v.ended_at) - get_datetime(v.started_at)).total_seconds() / 3600.0, 4)
            logged = sum(l["hours"] for l in v_logs)
            remaining_log_hrs = round(max(0.0, duration_hrs - logged), 4)
        visits.append({
            "source": source_ref("SHD Visit", v.name, v.revision),
            "visit": v.name,
            "sequence": idx,
            "status": v.status,
            "technician": v.technician,
            "started_at": iso_timestamp(v.started_at, tz_name),
            "ended_at": iso_timestamp(v.ended_at, tz_name),
            "started_at_local": str(v.started_at) if v.started_at else None,
            "ended_at_local": str(v.ended_at) if v.ended_at else None,
            "duration_hours": duration_hrs,
            "remaining_loggable_hours": remaining_log_hrs,
            "outcome": v.outcome or "",
            "evidence": data(v.evidence) if v.evidence else None,
            "time_logs": v_logs,
            "material_uses": uses_by_visit.get(v.name, []),
            "attachments": files_by_visit.get(v.name, []),
        })

    active_visit = next((v for v in visits if v["status"] == "Started"), None)
    has_completed_visit = any(v["status"] == "Completed" for v in visits)
    is_assigned_tech_or_manager = (
        user == "Administrator"
        or "AIS Service Manager" in user_roles
        or (user == wo.technician and "AIS Field Technician" in user_roles)
    )
    is_tech_role = (user == "Administrator" or bool(user_roles & {"AIS Field Technician", "AIS Service Manager"}))
    wo_operate = permits(wo, "operate")

    workflow_state = {
        "active_visit_id": active_visit["visit"] if active_visit else None,
        "can_start_visit": bool(
            wo_operate and wo.status in ("Assigned", "In progress") and wo.technician
            and not active_visit and is_assigned_tech_or_manager
        ),
        "can_finish_visit": bool(
            wo_operate and active_visit and is_tech_role
            and (user == "Administrator" or "AIS Service Manager" in user_roles or active_visit["technician"] == user)
        ),
        "can_log_time": bool(wo_operate and is_tech_role and any(v["status"] in ("Completed", "Incomplete") for v in visits)),
        "can_restore": bool(
            wo_operate and is_tech_role and wo.status == "In progress"
            and not active_visit and has_completed_visit
        ),
        "can_upload_evidence": bool(wo_operate and is_tech_role and wo.status in ("Assigned", "In progress") and (
            user == "Administrator" or "AIS Service Manager" in user_roles or wo.technician == user
        )),
        "can_consume_material": any(r["can_consume"] for r in reservations),
        # Strictly separate technical completion/restoration from customer acceptance
        "is_technically_complete": wo.status in ("Technically complete", "Customer accepted", "Closed"),
        "awaiting_customer_acceptance": wo.status == "Technically complete",
        "is_customer_accepted": wo.status in ("Customer accepted", "Closed"),
        "is_closed": wo.status == "Closed",
        "can_accept_work": False,
    }

    return {
        "work_order": wo_card,
        "estimate_gate": _estimate_gate_summary(wo, tz_name),
        "visits": visits,
        "reservations": reservations,
        "inventory_scope_restricted": not has_inv_read,
        "wo_attachments": wo_attachments,
        "workflow_state": workflow_state,
    }


@frappe.whitelist(methods=["POST"])
def get_technician_workspace(work_order_id=None, status=None, include_completed=False):
    """B04: Permission-scoped Technician execution workspace (WO list, visits, time, materials, files, callback)."""
    user, user_roles = _require_schedule_role()
    tz_name = site_timezone()
    observed_at = datetime.now(UTC).isoformat()

    selected_wo_doc = None
    if work_order_id:
        selected_wo_doc = read("SHD Work Order", work_order_id, "read")

    filters = []
    if not cint(include_completed) and not work_order_id:
        filters.append(["status", "not in", ["Closed", "Cancelled"]])
    if status:
        filters.append(["status", "=", status])

    is_pure_tech = (
        user != "Administrator"
        and "AIS Field Technician" in user_roles
        and not (user_roles & {"AIS Dispatcher", "AIS Service Manager"})
    )
    if is_pure_tech:
        filters.append(["technician", "=", user])

    wo_fields = [
        "name", "revision", "company", "customer", "site", "status", "source",
        "package_key", "scope", "required_for_restoration", "technician",
        "required_skill", "scheduled_start", "scheduled_end", "restored_at",
        "accepted_at", "estimate", "restoration_evidence", "material_requirements", "creation",
    ]
    wos = frappe.qb.get_query(
        "SHD Work Order",
        fields=wo_fields,
        filters=filters,
        order_by="scheduled_start asc, creation desc, name asc",
        limit=100,
        ignore_permissions=False,
    ).run(as_dict=True)

    if selected_wo_doc and not any(w.name == selected_wo_doc.name for w in wos):
        wos.insert(0, selected_wo_doc)

    ctx = _batch_work_order_context(wos)
    cb_ctx = _batch_callback_and_visit_counts(wos, ctx)
    now = now_datetime()
    needed_map = {w.name: (get_datetime(w.scheduled_end) if w.scheduled_end else now) for w in wos}
    readiness = _batch_material_readiness(wos, needed_map, tz_name)

    cards = []
    wo_by_name = {}
    for w in wos:
        wo_by_name[w.name] = w
        card = _serialize_work_order_card(w, ctx, readiness, tz_name)
        card["restored_at"] = iso_timestamp(w.restored_at, tz_name)
        card["accepted_at"] = iso_timestamp(w.accepted_at, tz_name)
        card["restoration_evidence"] = data(w.restoration_evidence) if w.restoration_evidence else None
        card["callback_context"] = cb_ctx.get(w.name, {})
        cards.append(card)

    target_name = None
    if selected_wo_doc:
        target_name = selected_wo_doc.name
    elif cards:
        # Prefer active/assigned WOs first
        in_prog = next((c["work_order"] for c in cards if c["status"] == "In progress"), None)
        assigned = next((c["work_order"] for c in cards if c["status"] == "Assigned"), None)
        target_name = in_prog or assigned or cards[0]["work_order"]

    detail = None
    if target_name and target_name in wo_by_name:
        target_card = next(c for c in cards if c["work_order"] == target_name)
        detail = _build_wo_execution_detail(wo_by_name[target_name], target_card, user, user_roles, tz_name)

    return {
        "contract_version": "1.0",
        "observed_at": observed_at,
        "timezone": tz_name,
        "data": {
            "actor": user,
            "is_pure_technician": is_pure_tech,
            "server_now_local": str(now.replace(microsecond=0)),
            "work_orders": cards,
            "selected_work_order": target_name,
            "detail": detail,
        },
    }


@frappe.whitelist(methods=["POST"])
def upload_evidence(attached_to_doctype=None, attached_to_name=None, is_private=1, content_base64=None, file_name=None):
    """B04: Upload private field evidence attached to an authorized SHD Visit or SHD Work Order."""
    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw("Authentication required", frappe.PermissionError)
    user_roles = roles(user)
    if user != "Administrator" and not (user_roles & {"AIS Field Technician", "AIS Dispatcher", "AIS Service Manager"}):
        frappe.throw("Role does not permit uploading field evidence", frappe.PermissionError)

    # Support both multipart/form-data (browser File input) and JSON base64 payloads
    form = getattr(frappe.local, "form_dict", None) or {}
    doctype = attached_to_doctype or form.get("attached_to_doctype")
    docname = attached_to_name or form.get("attached_to_name")
    raw_private = form.get("is_private") if ("is_private" in form and attached_to_doctype is None) else is_private
    if cint(raw_private) != 1:
        frappe.throw("Service files must be private and attached to an authorized record")

    if doctype not in ("SHD Visit", "SHD Work Order") or not docname:
        frappe.throw("Evidence must attach to an existing SHD Visit or SHD Work Order")

    parent = read(doctype, docname, "operate")
    is_pure_tech = (
        user != "Administrator"
        and "AIS Field Technician" in user_roles
        and not (user_roles & {"AIS Dispatcher", "AIS Service Manager"})
    )
    if is_pure_tech and parent.get("technician") != user:
        frappe.throw("Assigned technician must attach evidence for this work", frappe.PermissionError)

    if doctype == "SHD Visit" and parent.status != "Started":
        frappe.throw("Field evidence for a visit must be uploaded while the visit is Started")
    if doctype == "SHD Work Order" and parent.status not in ("Assigned", "In progress"):
        frappe.throw("Field evidence can only be uploaded for Assigned or In progress work orders")

    req_obj = getattr(frappe.local, "request", None)
    files = (getattr(req_obj, "files", None) or {}) if req_obj else {}
    if "file" in files:
        uploaded = files["file"]
        raw_name = uploaded.filename or file_name or ""
        raw_bytes = uploaded.stream.read()
    elif content_base64 and file_name:
        raw_name = file_name
        try:
            raw_bytes = base64.b64decode(content_base64, validate=True)
        except (binascii.Error, ValueError):
            frappe.throw("Invalid base64 evidence payload")
    else:
        frappe.throw("Evidence file content and filename are required")

    safe_name = os.path.basename(str(raw_name).strip())
    ext = os.path.splitext(safe_name)[1].lower()
    if not safe_name or ext not in ALLOWED_EVIDENCE_EXTENSIONS:
        frappe.throw("Unsupported evidence file type; allowed: jpg, jpeg, png, gif, webp, pdf, txt, csv")
    if not raw_bytes:
        frappe.throw("Evidence file cannot be empty")

    from frappe.utils.file_manager import get_max_file_size

    max_allowed = min(int(get_max_file_size() or MAX_EVIDENCE_BYTES), MAX_EVIDENCE_BYTES)
    if len(raw_bytes) > max_allowed:
        frappe.throw(f"Evidence file exceeds maximum allowed size ({max_allowed} bytes)")

    file_doc = frappe.get_doc({
        "doctype": "File",
        "attached_to_doctype": doctype,
        "attached_to_name": docname,
        "file_name": safe_name,
        "is_private": 1,
        "content": raw_bytes,
    })
    # Security checks (`read(..., "operate")`, tech scope, private flag & protect_file validate hook) already enforced.
    file_doc.insert(ignore_permissions=True)

    return {
        "contract_version": "1.0",
        "observed_at": datetime.now(UTC).isoformat(),
        "timezone": site_timezone(),
        "data": {
            "file": {
                "name": file_doc.name,
                "file_name": file_doc.file_name,
                "file_url": file_doc.file_url,
                "file_size": int(file_doc.file_size or len(raw_bytes)),
                "is_private": 1,
                "attached_to_doctype": doctype,
                "attached_to_name": docname,
            }
        },
    }


@frappe.whitelist(methods=["POST"])
def get_evidence_files(work_order_id):
    """B04: Permission-scoped list of private evidence files for a Work Order and its Visits."""
    user, _ = _require_schedule_role()
    tz_name = site_timezone()
    wo = read("SHD Work Order", work_order_id, "read")
    visits = frappe.qb.get_query(
        "SHD Visit",
        fields=["name"],
        filters=[["work_order", "=", wo.name]],
        ignore_permissions=False,
    ).run(pluck="name")
    return {
        "contract_version": "1.0",
        "observed_at": datetime.now(UTC).isoformat(),
        "timezone": tz_name,
        "data": {
            "work_order": source_ref("SHD Work Order", wo.name, wo.revision),
            "files": _fetch_wo_attachments(wo.name, visits, tz_name),
        },
    }


def _pm_due_state(due_original, status, completed_at, now, pm_threshold):
    due_d = getdate(due_original) if due_original else None
    today = getdate(now)
    if status == "Cancelled":
        return "CANCELLED"
    if status == "Completed":
        if not due_d or not completed_at:
            return "COMPLETED"
        return "COMPLETED_ON_TIME" if getdate(completed_at) <= due_d else "COMPLETED_LATE"
    if not due_d:
        return "MISSING_DATA"
    if due_d < today:
        return "OVERDUE"
    if due_d == today or (datetime.combine(due_d, time.min) - now) <= pm_threshold:
        return "DUE_SOON"
    return "ON_SCHEDULE"


def _site_title_map(site_names):
    site_names = list({s for s in site_names if s})
    if not site_names:
        return {}
    return {
        s.name: (s.title or s.name)
        for s in frappe.qb.get_query(
            "SHD Site", fields=["name", "title"], filters=[["name", "in", site_names]], ignore_permissions=False
        ).run(as_dict=True)
    }


def _equipment_work_orders_query(eq_row, wo_status=None):
    from pypika import Criterion

    eq_scope = {"company": eq_row.company, "customer": eq_row.customer, "site": eq_row.site}
    origin_pairs = []
    for doctype, field in (("SHD Incident", "incident"), ("SHD Request", "request"), ("SHD PM Occurrence", "pm_occurrence")):
        sub = frappe.qb.get_query(
            doctype,
            fields=["name"],
            filters={**eq_scope, "equipment": eq_row.name},
            ignore_permissions=False,
        )
        origin_pairs.append((field, sub))

    src_tbl = frappe.qb.DocType("SHD Work Source")
    src_query = frappe.qb.get_query("SHD Work Source", fields=["name"], filters=eq_scope, ignore_permissions=False).where(
        Criterion.any(src_tbl[field].isin(sub) for field, sub in origin_pairs)
    )

    wo_tbl = frappe.qb.DocType("SHD Work Order")
    filters = {**eq_scope}
    if wo_status:
        filters["status"] = wo_status
    return frappe.qb.get_query(
        "SHD Work Order",
        fields=[
            "name", "revision", "company", "customer", "site", "status", "source",
            "package_key", "scope", "required_for_restoration", "technician",
            "required_skill", "scheduled_start", "scheduled_end", "restored_at",
            "accepted_at", "creation",
        ],
        filters=filters,
        order_by="creation desc, name desc",
        ignore_permissions=False,
    ).where(wo_tbl.source.isin(src_query))


def _enrich_pm_occurrences(pm_rows, tz_name, include_checklist=False):
    if not pm_rows:
        return []
    now = now_datetime()
    pm_threshold = due_soon_threshold("PM_ORIGINAL")
    pm_names = [r.name for r in pm_rows]
    plan_names = list({r.plan for r in pm_rows if r.plan})
    eq_names = list({r.equipment for r in pm_rows if r.equipment})

    plan_map = {}
    if plan_names:
        for p in frappe.qb.get_query(
            "SHD PM Plan",
            fields=["name", "revision", "interval_days", "service_owner", "status"],
            filters=[["name", "in", plan_names]],
            ignore_permissions=False,
        ).run(as_dict=True):
            plan_map[p.name] = p

    eq_map = {}
    if eq_names:
        for e in frappe.qb.get_query(
            "SHD Equipment",
            fields=["name", "equipment_code", "model", "serial_number", "criticality"],
            filters=[["name", "in", eq_names]],
            ignore_permissions=False,
        ).run(as_dict=True):
            eq_map[e.name] = e

    sites = _site_title_map([r.site for r in pm_rows])

    src_rows = frappe.qb.get_query(
        "SHD Work Source",
        fields=["name", "pm_occurrence"],
        filters=[["pm_occurrence", "in", pm_names]],
        ignore_permissions=False,
    ).run(as_dict=True)
    src_to_pm = {s.name: s.pm_occurrence for s in src_rows}
    pm_wo_by_pm = {}
    if src_to_pm:
        for w in frappe.qb.get_query(
            "SHD Work Order",
            fields=["name", "revision", "source", "package_key", "status", "technician", "scheduled_start", "scheduled_end", "restored_at"],
            filters=[["source", "in", list(src_to_pm.keys())], ["package_key", "=", "PM_MAIN"]],
            ignore_permissions=False,
        ).run(as_dict=True):
            pm_id = src_to_pm.get(w.source)
            if pm_id:
                pm_wo_by_pm[pm_id] = w

    finding_counts = {}
    for f in frappe.qb.get_query(
        "SHD Finding",
        fields=["name", "pm_occurrence", "status"],
        filters=[["pm_occurrence", "in", pm_names]],
        ignore_permissions=False,
    ).run(as_dict=True):
        entry = finding_counts.setdefault(f.pm_occurrence, {"total": 0, "open": 0})
        entry["total"] += 1
        if f.status in ("Open", "Monitoring", "Repair pending"):
            entry["open"] += 1

    out = []
    for r in pm_rows:
        plan = plan_map.get(r.plan)
        eq = eq_map.get(r.equipment)
        wo = pm_wo_by_pm.get(r.name)
        det = data(r.details) or {}
        fc = finding_counts.get(r.name, {"total": 0, "open": 0})
        due_state = _pm_due_state(r.due_original, r.status, r.completed_at, now, pm_threshold)
        item = {
            "source": source_ref("SHD PM Occurrence", r.name, r.revision),
            "occurrence": r.name,
            "plan": r.plan,
            "plan_version": int(r.plan_version or 1),
            "interval_days": int(plan.interval_days) if plan and plan.interval_days else None,
            "service_owner": plan.service_owner if plan else None,
            "equipment": r.equipment,
            "equipment_code": eq.equipment_code if eq else None,
            "equipment_model": eq.model if eq else None,
            "serial_number": eq.serial_number if eq else None,
            "company": r.company,
            "customer": r.customer or "",
            "site": r.site or "",
            "site_title": sites.get(r.site) or r.site or "",
            "period_key": r.period_key,
            "due_original": str(r.due_original) if r.due_original else None,
            "due_adjusted": str(r.due_adjusted) if r.due_adjusted else None,
            "is_postponed": bool(r.due_adjusted),
            "pm_due_state": due_state,
            "postponement": {
                "reason": det.get("postponement_reason"),
                "approved_by": det.get("approved_by"),
            } if (r.due_adjusted or det.get("postponement_reason")) else None,
            "status": r.status,
            "completed_at": iso_timestamp(r.completed_at, tz_name),
            "pm_work_order": {
                "source": source_ref("SHD Work Order", wo.name, wo.revision),
                "work_order": wo.name,
                "status": wo.status,
                "technician": wo.technician,
                "scheduled_start": iso_timestamp(wo.scheduled_start, tz_name),
                "scheduled_end": iso_timestamp(wo.scheduled_end, tz_name),
                "restored_at": iso_timestamp(wo.restored_at, tz_name),
                "can_complete_pm_now": bool(r.status == "Scheduled" and wo.status in ("In progress", "Technically complete", "Customer accepted")),
            } if wo else None,
            "findings_total": fc["total"],
            "open_findings_count": fc["open"],
        }
        if include_checklist:
            item["checklist"] = data(r.checklist) or []
            item["observations"] = data(r.observations) or []
        out.append(item)
    return out


def _enrich_findings(finding_rows, tz_name):
    if not finding_rows:
        return []
    pm_names = list({f.pm_occurrence for f in finding_rows if f.pm_occurrence})
    eq_names = list({f.equipment for f in finding_rows if f.equipment})
    inc_names = list({f.incident for f in finding_rows if f.incident})

    pm_map = {}
    if pm_names:
        for p in frappe.qb.get_query(
            "SHD PM Occurrence",
            fields=["name", "revision", "plan", "period_key", "due_original", "status"],
            filters=[["name", "in", pm_names]],
            ignore_permissions=False,
        ).run(as_dict=True):
            pm_map[p.name] = p

    eq_map = {}
    if eq_names:
        for e in frappe.qb.get_query(
            "SHD Equipment",
            fields=["name", "equipment_code", "model", "serial_number"],
            filters=[["name", "in", eq_names]],
            ignore_permissions=False,
        ).run(as_dict=True):
            eq_map[e.name] = e

    inc_map = {}
    wo_by_inc = {}
    if inc_names:
        for inc in frappe.qb.get_query(
            "SHD Incident",
            fields=["name", "revision", "status", "subject", "restored_at", "accepted_at"],
            filters=[["name", "in", inc_names]],
            ignore_permissions=False,
        ).run(as_dict=True):
            inc_map[inc.name] = inc

        src_rows = frappe.qb.get_query(
            "SHD Work Source",
            fields=["name", "incident"],
            filters=[["incident", "in", inc_names]],
            ignore_permissions=False,
        ).run(as_dict=True)
        src_to_inc = {s.name: s.incident for s in src_rows}
        if src_to_inc:
            for w in frappe.qb.get_query(
                "SHD Work Order",
                fields=["name", "revision", "source", "package_key", "scope", "status", "technician", "restored_at", "accepted_at"],
                filters=[["source", "in", list(src_to_inc.keys())]],
                order_by="creation asc, name asc",
                ignore_permissions=False,
            ).run(as_dict=True):
                inc_id = src_to_inc.get(w.source)
                if inc_id:
                    wo_by_inc.setdefault(inc_id, []).append({
                        "source": source_ref("SHD Work Order", w.name, w.revision),
                        "work_order": w.name,
                        "package_key": w.package_key,
                        "scope": w.scope,
                        "status": w.status,
                        "technician": w.technician,
                        "restored_at": iso_timestamp(w.restored_at, tz_name),
                        "accepted_at": iso_timestamp(w.accepted_at, tz_name),
                    })

    sites = _site_title_map([f.site for f in finding_rows])
    out = []
    for f in finding_rows:
        pm = pm_map.get(f.pm_occurrence)
        eq = eq_map.get(f.equipment)
        inc = inc_map.get(f.incident) if f.incident else None
        det = data(f.details) or {}
        out.append({
            "source": source_ref("SHD Finding", f.name, f.revision),
            "finding": f.name,
            "status": f.status,
            "description": f.description,
            "severity": f.severity,
            "service_owner": f.service_owner,
            "due_at": iso_timestamp(f.due_at, tz_name),
            "due_at_local": str(f.due_at) if f.due_at else None,
            "company": f.company,
            "customer": f.customer or "",
            "site": f.site or "",
            "site_title": sites.get(f.site) or f.site or "",
            "equipment": f.equipment,
            "equipment_code": eq.equipment_code if eq else None,
            "equipment_model": eq.model if eq else None,
            "pm_occurrence": {
                "source": source_ref("SHD PM Occurrence", pm.name, pm.revision),
                "occurrence": pm.name,
                "plan": pm.plan,
                "period_key": pm.period_key,
                "due_original": str(pm.due_original) if pm.due_original else None,
                "status": pm.status,
            } if pm else None,
            "classification_reason": det.get("classification_reason"),
            "incident": {
                "source": source_ref("SHD Incident", inc.name, inc.revision),
                "incident": inc.name,
                "status": inc.status,
                "restored_at": iso_timestamp(inc.restored_at, tz_name),
                "accepted_at": iso_timestamp(inc.accepted_at, tz_name),
            } if inc else None,
            "repair_work_orders": wo_by_inc.get(f.incident, []) if f.incident else [],
        })
    return out


@frappe.whitelist(methods=["POST"])
def get_equipment_directory(search=None, customer=None, site=None, status=None, criticality=None, offset=0, limit=20):
    """B05: Permission-scoped Equipment directory with server-side pagination and open counters."""
    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw("Authentication required", frappe.PermissionError)
    parsed_offset, parsed_limit = _parse_pagination(offset, limit)
    tz_name = site_timezone()
    observed_at = datetime.now(UTC).isoformat()

    if not _user_allows_scope_filter(customer, site):
        return {
            "contract_version": "1.0",
            "observed_at": observed_at,
            "timezone": tz_name,
            "data": {"items": []},
            "page": {"offset": parsed_offset, "limit": parsed_limit, "has_more": False},
        }

    filters = []
    if customer:
        filters.append(["customer", "=", customer])
    if site:
        filters.append(["site", "=", site])
    if status:
        filters.append(["status", "=", status])
    if criticality:
        filters.append(["criticality", "=", criticality])

    eq_tbl = frappe.qb.DocType("SHD Equipment")
    query = frappe.qb.get_query(
        "SHD Equipment",
        fields=[
            "name", "revision", "company", "customer", "site", "status",
            "equipment_code", "model", "serial_number", "criticality",
        ],
        filters=filters,
        order_by="equipment_code asc, name asc",
        limit=parsed_limit + 1,
        offset=parsed_offset,
        ignore_permissions=False,
    )
    if search and str(search).strip():
        q = f"%{str(search).strip()}%"
        query = query.where(
            eq_tbl.equipment_code.like(q)
            | eq_tbl.model.like(q)
            | eq_tbl.serial_number.like(q)
            | eq_tbl.customer.like(q)
            | eq_tbl.name.like(q)
        )
    rows = query.run(as_dict=True)
    has_more = len(rows) > parsed_limit
    page_rows = rows[:parsed_limit]
    eq_names = [r.name for r in page_rows]
    sites = _site_title_map([r.site for r in page_rows])

    pm_open_map = {}
    finding_open_map = {}
    plan_count_map = {}
    if eq_names:
        for p in frappe.qb.get_query(
            "SHD PM Plan",
            fields=["name", "equipment"],
            filters=[["equipment", "in", eq_names], ["status", "=", "Active"]],
            ignore_permissions=False,
        ).run(as_dict=True):
            plan_count_map[p.equipment] = plan_count_map.get(p.equipment, 0) + 1
        for occ in frappe.qb.get_query(
            "SHD PM Occurrence",
            fields=["name", "equipment"],
            filters=[["equipment", "in", eq_names], ["status", "=", "Scheduled"]],
            ignore_permissions=False,
        ).run(as_dict=True):
            pm_open_map[occ.equipment] = pm_open_map.get(occ.equipment, 0) + 1
        for f in frappe.qb.get_query(
            "SHD Finding",
            fields=["name", "equipment"],
            filters=[["equipment", "in", eq_names], ["status", "in", ["Open", "Monitoring", "Repair pending"]]],
            ignore_permissions=False,
        ).run(as_dict=True):
            finding_open_map[f.equipment] = finding_open_map.get(f.equipment, 0) + 1

    items = [
        {
            "source": source_ref("SHD Equipment", r.name, r.revision),
            "equipment": r.name,
            "equipment_code": r.equipment_code,
            "model": r.model,
            "serial_number": r.serial_number,
            "criticality": r.criticality or "",
            "status": r.status,
            "company": r.company,
            "customer": r.customer or "",
            "site": r.site or "",
            "site_title": sites.get(r.site) or r.site or "",
            "active_pm_plans": plan_count_map.get(r.name, 0),
            "open_pm_occurrences": pm_open_map.get(r.name, 0),
            "open_findings": finding_open_map.get(r.name, 0),
        }
        for r in page_rows
    ]
    return {
        "contract_version": "1.0",
        "observed_at": observed_at,
        "timezone": tz_name,
        "data": {"items": items},
        "page": {"offset": parsed_offset, "limit": parsed_limit, "has_more": has_more},
    }


@frappe.whitelist(methods=["POST"])
def get_equipment_profile(
    equipment_id,
    wo_offset=0,
    wo_limit=10,
    pm_offset=0,
    pm_limit=10,
    finding_offset=0,
    finding_limit=10,
    wo_status=None,
    pm_status=None,
    finding_status=None,
):
    """B05: Permission-scoped Equipment Profile with paginated WO, PM and Finding history traced from sources."""
    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw("Authentication required", frappe.PermissionError)
    wo_off, wo_lim = _parse_pagination(wo_offset, wo_limit)
    pm_off, pm_lim = _parse_pagination(pm_offset, pm_limit)
    find_off, find_lim = _parse_pagination(finding_offset, finding_limit)
    tz_name = site_timezone()
    observed_at = datetime.now(UTC).isoformat()

    eq = read("SHD Equipment", equipment_id, "read")
    sites = _site_title_map([eq.site])

    # Active / historical PM plans on this equipment
    plans = [
        {
            "source": source_ref("SHD PM Plan", p.name, p.revision),
            "plan": p.name,
            "plan_version": int(p.revision or 1),
            "status": p.status,
            "first_due": str(p.first_due) if p.first_due else None,
            "interval_days": int(p.interval_days or 0),
            "service_owner": p.service_owner,
            "checklist": data(p.checklist) or [],
        }
        for p in frappe.qb.get_query(
            "SHD PM Plan",
            fields=["name", "revision", "status", "first_due", "interval_days", "service_owner", "checklist"],
            filters=[["equipment", "=", eq.name]],
            order_by="creation desc, name asc",
            ignore_permissions=False,
        ).run(as_dict=True)
    ]

    # Compatible parts (only if user has Inventory read permission in scope)
    has_inv_read = any(
        g.company == eq.company
        and g.resource_type in ("All", "Inventory")
        and (not g.valid_until or get_datetime(g.valid_until) > now_datetime())
        and "read" in {a.strip() for a in (g.actions or "").split(",")}
        for g in grants(user)
    ) if user != "Administrator" else True
    compatible_items = []
    if has_inv_read:
        comp_rows = frappe.qb.get_query(
            "SHD Compatibility",
            fields=["name", "revision", "item", "evidence"],
            filters=[
                ["company", "=", eq.company],
                ["customer", "=", eq.customer],
                ["site", "=", eq.site],
                ["model", "=", eq.model],
                ["status", "=", "Active"],
            ],
            order_by="item asc, name asc",
            ignore_permissions=False,
        ).run(as_dict=True)
        item_codes = list({c.item for c in comp_rows if c.item})
        item_meta = {
            it.name: it
            for it in (
                frappe.get_all("Item", filters={"name": ["in", item_codes]}, fields=["name", "item_name", "stock_uom"])
                if item_codes else []
            )
        }
        for c in comp_rows:
            meta = item_meta.get(c.item, {})
            compatible_items.append({
                "source": source_ref("SHD Compatibility", c.name, c.revision),
                "item": c.item,
                "item_name": meta.get("item_name") or c.item,
                "uom": meta.get("stock_uom") or "",
                "evidence": c.evidence,
            })

    # Work Orders traced exclusively via SHD Work Source XOR
    wo_rows = _equipment_work_orders_query(eq, wo_status=wo_status).limit(wo_lim + 1).offset(wo_off).run(as_dict=True)
    wo_has_more = len(wo_rows) > wo_lim
    wo_page = wo_rows[:wo_lim]
    wo_ctx = _batch_work_order_context(wo_page)
    wo_items = []
    for w in wo_page:
        info = wo_ctx.get(w.name, {})
        wo_items.append({
            "source": source_ref("SHD Work Order", w.name, w.revision),
            "work_order": w.name,
            "status": w.status,
            "package_key": w.package_key,
            "scope": w.scope,
            "required_for_restoration": bool(w.required_for_restoration),
            "origin_kind": info.get("origin_kind"),
            "origin_doctype": info.get("origin_doctype"),
            "origin_id": info.get("origin_id"),
            "technician": w.technician,
            "scheduled_start": iso_timestamp(w.scheduled_start, tz_name),
            "scheduled_end": iso_timestamp(w.scheduled_end, tz_name),
            "restored_at": iso_timestamp(w.restored_at, tz_name),
            "accepted_at": iso_timestamp(w.accepted_at, tz_name),
        })

    # PM Occurrences (paginated, newest period first)
    pm_filters = [["equipment", "=", eq.name]]
    if pm_status:
        pm_filters.append(["status", "=", pm_status])
    pm_rows = frappe.qb.get_query(
        "SHD PM Occurrence",
        fields=[
            "name", "revision", "company", "customer", "site", "status", "plan", "plan_version",
            "equipment", "period_key", "due_original", "due_adjusted", "completed_at",
            "checklist", "observations", "details",
        ],
        filters=pm_filters,
        order_by="due_original desc, name desc",
        limit=pm_lim + 1,
        offset=pm_off,
        ignore_permissions=False,
    ).run(as_dict=True)
    pm_has_more = len(pm_rows) > pm_lim
    pm_items = _enrich_pm_occurrences(pm_rows[:pm_lim], tz_name, include_checklist=True)

    # Findings (paginated, open/newest first)
    find_filters = [["equipment", "=", eq.name]]
    if finding_status:
        find_filters.append(["status", "=", finding_status])
    find_rows = frappe.qb.get_query(
        "SHD Finding",
        fields=[
            "name", "revision", "company", "customer", "site", "status", "pm_occurrence",
            "equipment", "description", "severity", "service_owner", "due_at", "incident", "details",
        ],
        filters=find_filters,
        order_by="due_at asc, name desc",
        limit=find_lim + 1,
        offset=find_off,
        ignore_permissions=False,
    ).run(as_dict=True)
    find_has_more = len(find_rows) > find_lim
    find_items = _enrich_findings(find_rows[:find_lim], tz_name)

    open_pm_count = len(frappe.qb.get_query(
        "SHD PM Occurrence", fields=["name"], filters=[["equipment", "=", eq.name], ["status", "=", "Scheduled"]], ignore_permissions=False
    ).run())
    open_finding_count = len(frappe.qb.get_query(
        "SHD Finding", fields=["name"], filters=[["equipment", "=", eq.name], ["status", "in", ["Open", "Monitoring", "Repair pending"]]], ignore_permissions=False
    ).run())
    open_wo_count = len(_equipment_work_orders_query(eq).where(
        frappe.qb.DocType("SHD Work Order").status.notin(["Closed", "Cancelled"])
    ).run())

    return {
        "contract_version": "1.0",
        "observed_at": observed_at,
        "timezone": tz_name,
        "data": {
            "equipment": {
                "source": source_ref("SHD Equipment", eq.name, eq.revision),
                "equipment": eq.name,
                "equipment_code": eq.equipment_code,
                "model": eq.model,
                "serial_number": eq.serial_number,
                "criticality": eq.criticality or "",
                "status": eq.status,
                "company": eq.company,
                "customer": eq.customer or "",
                "site": eq.site or "",
                "site_title": sites.get(eq.site) or eq.site or "",
                "configuration": data(eq.configuration) or {},
            },
            "summary": {
                "open_work_orders": open_wo_count,
                "open_pm_occurrences": open_pm_count,
                "open_findings": open_finding_count,
                "active_pm_plans": sum(1 for p in plans if p["status"] == "Active"),
            },
            "active_plans": plans,
            "compatibility_restricted": not has_inv_read,
            "compatible_items": compatible_items,
            "work_orders": {"items": wo_items, "page": {"offset": wo_off, "limit": wo_lim, "has_more": wo_has_more}},
            "pm_occurrences": {"items": pm_items, "page": {"offset": pm_off, "limit": pm_lim, "has_more": pm_has_more}},
            "findings": {"items": find_items, "page": {"offset": find_off, "limit": find_lim, "has_more": find_has_more}},
        },
    }


def _fetch_postpone_history(occurrence_doc, tz_name):
    """Fetch PMPostponed audit entries strictly after parent occurrence read permission succeeds."""
    rows = frappe.get_all(
        "SHD Event",
        fields=["name", "aggregate_version", "occurred_at", "actor", "payload"],
        filters={
            "aggregate_type": "SHD PM Occurrence",
            "aggregate_id": occurrence_doc.name,
            "event_type": "PMPostponed",
            "company": occurrence_doc.company,
        },
        order_by="aggregate_version asc, name asc",
    )
    history = []
    for row in rows:
        pl = data(row.payload) or {}
        det = data(pl.get("details")) or {}
        history.append({
            "event": row.name,
            "version": int(row.aggregate_version or 1),
            "occurred_at": iso_timestamp(row.occurred_at, tz_name),
            "actor": row.actor,
            "due_original": str(pl.get("due_original") or ""),
            "due_adjusted": str(pl.get("due_adjusted") or ""),
            "reason": det.get("postponement_reason") or "",
            "approved_by": det.get("approved_by") or row.actor,
        })
    return history


@frappe.whitelist(methods=["POST"])
def get_pm_workspace(occurrence_id=None, equipment=None, customer=None, site=None, status=None, finding_status=None, offset=0, limit=20):
    """B05: Permission-scoped PM Checklist Execution, Postponement, and Finding Management Workspace."""
    user, user_roles = _require_schedule_role()
    parsed_offset, parsed_limit = _parse_pagination(offset, limit)
    tz_name = site_timezone()
    observed_at = datetime.now(UTC).isoformat()
    now = now_datetime()

    selected_occ_doc = None
    if occurrence_id:
        selected_occ_doc = read("SHD PM Occurrence", occurrence_id, "read")

    if not _user_allows_scope_filter(customer, site):
        return {
            "contract_version": "1.0",
            "observed_at": observed_at,
            "timezone": tz_name,
            "data": {"occurrences": [], "findings_queue": [], "plans": [], "selected_occurrence": None},
            "page": {"offset": parsed_offset, "limit": parsed_limit, "has_more": False},
        }

    occ_filters = []
    if equipment:
        occ_filters.append(["equipment", "=", equipment])
    if customer:
        occ_filters.append(["customer", "=", customer])
    if site:
        occ_filters.append(["site", "=", site])
    if status:
        occ_filters.append(["status", "=", status])

    occ_rows = frappe.qb.get_query(
        "SHD PM Occurrence",
        fields=[
            "name", "revision", "company", "customer", "site", "status", "plan", "plan_version",
            "equipment", "period_key", "due_original", "due_adjusted", "completed_at",
            "checklist", "observations", "details",
        ],
        filters=occ_filters,
        order_by="due_original asc, name desc",
        limit=parsed_limit + 1,
        offset=parsed_offset,
        ignore_permissions=False,
    ).run(as_dict=True)
    has_more = len(occ_rows) > parsed_limit
    page_occ = occ_rows[:parsed_limit]
    if selected_occ_doc and not any(r.name == selected_occ_doc.name for r in page_occ):
        page_occ.insert(0, selected_occ_doc)

    occurrences = _enrich_pm_occurrences(page_occ, tz_name, include_checklist=True)

    target_occ_name = selected_occ_doc.name if selected_occ_doc else (
        next((o["occurrence"] for o in occurrences if o["status"] == "Scheduled"), None)
        or (occurrences[0]["occurrence"] if occurrences else None)
    )
    selected_detail = None
    if target_occ_name:
        target_occ_dto = next((o for o in occurrences if o["occurrence"] == target_occ_name), None)
        if target_occ_dto:
            occ_for_perm = selected_occ_doc if (selected_occ_doc and selected_occ_doc.name == target_occ_name) else read("SHD PM Occurrence", target_occ_name, "read")
            occ_findings_rows = frappe.qb.get_query(
                "SHD Finding",
                fields=[
                    "name", "revision", "company", "customer", "site", "status", "pm_occurrence",
                    "equipment", "description", "severity", "service_owner", "due_at", "incident", "details",
                ],
                filters=[["pm_occurrence", "=", target_occ_name]],
                order_by="due_at asc, name asc",
                ignore_permissions=False,
            ).run(as_dict=True)
            selected_detail = {
                **target_occ_dto,
                "postpone_history": _fetch_postpone_history(occ_for_perm, tz_name),
                "findings": _enrich_findings(occ_findings_rows, tz_name),
            }

    # Plans in scope (for generate_pm bar)
    plan_filters = [["status", "=", "Active"]]
    if equipment:
        plan_filters.append(["equipment", "=", equipment])
    if customer:
        plan_filters.append(["customer", "=", customer])
    if site:
        plan_filters.append(["site", "=", site])
    plan_rows = frappe.qb.get_query(
        "SHD PM Plan",
        fields=["name", "revision", "company", "customer", "site", "equipment", "first_due", "interval_days", "service_owner", "status"],
        filters=plan_filters,
        order_by="first_due asc, name asc",
        limit=50,
        ignore_permissions=False,
    ).run(as_dict=True)
    plan_names = [p.name for p in plan_rows]
    next_period_by_plan = {}
    if plan_names:
        for p in plan_rows:
            existing_keys = frappe.qb.get_query(
                "SHD PM Occurrence",
                fields=["period_key"],
                filters=[["plan", "=", p.name], ["plan_version", "=", p.revision]],
                ignore_permissions=False,
            ).run(pluck="period_key")
            ints = []
            for k in existing_keys:
                try:
                    ints.append(int(k))
                except (TypeError, ValueError):
                    pass
            next_period_by_plan[p.name] = (max(ints) + 1) if ints else 0

    plans = [
        {
            "source": source_ref("SHD PM Plan", p.name, p.revision),
            "plan": p.name,
            "plan_version": int(p.revision or 1),
            "equipment": p.equipment,
            "customer": p.customer,
            "site": p.site,
            "first_due": str(p.first_due) if p.first_due else None,
            "interval_days": int(p.interval_days or 0),
            "suggested_next_period": next_period_by_plan.get(p.name, 0),
        }
        for p in plan_rows
    ]

    # Findings Queue across authorized scope (keeps Open/Monitoring/Repair pending tracked after PM completion)
    fq_filters = []
    if equipment:
        fq_filters.append(["equipment", "=", equipment])
    if customer:
        fq_filters.append(["customer", "=", customer])
    if site:
        fq_filters.append(["site", "=", site])
    if finding_status:
        fq_filters.append(["status", "=", finding_status])
    else:
        fq_filters.append(["status", "in", ["Open", "Monitoring", "Repair pending"]])

    fq_rows = frappe.qb.get_query(
        "SHD Finding",
        fields=[
            "name", "revision", "company", "customer", "site", "status", "pm_occurrence",
            "equipment", "description", "severity", "service_owner", "due_at", "incident", "details",
        ],
        filters=fq_filters,
        order_by="due_at asc, name desc",
        limit=50,
        ignore_permissions=False,
    ).run(as_dict=True)
    findings_queue = _enrich_findings(fq_rows, tz_name)

    can_dispatch = (user == "Administrator" or bool(user_roles & {"AIS Dispatcher", "AIS Service Manager"}))
    can_tech = (user == "Administrator" or bool(user_roles & {"AIS Field Technician", "AIS Dispatcher", "AIS Service Manager"}))

    # Eligible service owners for finding assignment dropdown
    owner_candidates = frappe.get_all(
        "Has Role",
        filters={"role": ["in", ["AIS Dispatcher", "AIS Service Manager", "AIS Field Technician"]], "parenttype": "User"},
        pluck="parent",
    )
    owner_users = []
    if owner_candidates:
        owner_users = frappe.get_all(
            "User",
            filters={"name": ["in", list(set(owner_candidates))], "enabled": 1},
            fields=["name", "full_name"],
            order_by="full_name asc, name asc",
            limit=50,
        )

    return {
        "contract_version": "1.0",
        "observed_at": observed_at,
        "timezone": tz_name,
        "data": {
            "actor": user,
            "server_now_local": str(now.replace(microsecond=0)),
            "capabilities": {
                "can_generate_pm": can_dispatch,
                "can_postpone_pm": can_dispatch,
                "can_complete_pm": can_tech,
                "can_classify_finding": can_dispatch,
                "can_create_repair_wo": can_dispatch,
            },
            "plans": plans,
            "occurrences": occurrences,
            "selected_occurrence": selected_detail,
            "findings_queue": findings_queue,
            "owner_options": [{"user": u.name, "full_name": u.full_name or u.name} for u in owner_users],
        },
        "page": {"offset": parsed_offset, "limit": parsed_limit, "has_more": has_more},
    }
