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

from smart_helpdesk.core import data, read, scope
from smart_helpdesk.security import grants, permits, roles
from smart_helpdesk.tasks import automation_status
from smart_helpdesk.sla import (
    active_waits_by_request,
    due_soon_threshold,
    iso_timestamp,
    serialize_wait_interval,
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
    filters = [["status", "not in", ["Closed", "Rejected", "Cancelled", "Duplicate"]]]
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
def list_attention_items(customer=None, site=None, owner=None, kinds=None, offset=0, limit=20, **transport):
    """IC-06: Permission-scoped service/PM/finding attention queue."""
    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw("Authentication required", frappe.PermissionError)

    # Frappe's v1 RPC dispatch adds cmd independently of the business payload.
    if transport.keys() - {"cmd"}:
        frappe.throw("INVALID_ARGUMENT: unknown attention queue filter")
    if any(isinstance(value, (bool, float)) for value in (offset, limit)):
        frappe.throw("INVALID_ARGUMENT: offset and limit must be integers")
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
        from smart_helpdesk.supply_queries import material_readiness_v2
        return material_readiness_v2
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
            except Exception:
                res = None
            version = res.get("contract_version") if isinstance(res, dict) else None
            payload = res.get("data") if version in {"1.0", "2.0"} else None
            if not isinstance(payload, dict) or not isinstance(payload.get("ready"), bool) or not isinstance(payload.get("items"), list):
                out[wo.name] = {
                    "ready": None,
                    "status": "RESOURCE_UNAVAILABLE",
                    "source": "ic02_supply_queries",
                    "items": [],
                }
                continue
            items = payload["items"]
            if version == "2.0":
                items = [{**item, "required_qty": item["remaining_required_qty"],
                          "reserved_for_work_order_qty": item["usable_reserved_qty"]} for item in items]
            out[wo.name] = {
                "ready": payload["ready"],
                "status": "READY" if payload["ready"] else "SHORTAGE",
                "source": "ic02_supply_queries",
                "items": items,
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
        if not readiness or readiness.get("ready") is None:
            reasons.append("Chưa xác minh được tình trạng vật tư")
        elif readiness["ready"] is False:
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
        and (not g.customer or g.customer == wo.customer)
        and (not g.site or g.site == wo.site)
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
        "can_log_time": bool(wo_operate and is_tech_role and any(
            v["status"] in ("Completed", "Incomplete") and (v["remaining_loggable_hours"] or 0) > 0
            for v in visits
        )),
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


def _equipment_work_orders_query(eq_row, wo_status=None, wo_group=None, wo_search=None):
    from pypika import Criterion
    from pypika import Order
    from frappe.query_builder.functions import Coalesce
    from smart_helpdesk.work_details import WORK_GROUPS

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
    if wo_group:
        if wo_group not in WORK_GROUPS:
            frappe.throw("Unknown work history group")
        if not wo_status:
            filters["status"] = ["in", WORK_GROUPS[wo_group]]
    visits = frappe.qb.get_query("SHD Visit", fields=["work_order", {"MAX": "ended_at", "as": "last_visit_at"}],
        group_by="work_order", ignore_permissions=False).as_("visible_history_visits")
    query = frappe.qb.get_query(
        "SHD Work Order",
        fields=[
            "name", "revision", "company", "customer", "site", "status", "source",
            "package_key", "scope", "required_for_restoration", "technician",
            "required_skill", "scheduled_start", "scheduled_end", "restored_at",
            "accepted_at", "creation",
        ],
        filters=filters,
        ignore_permissions=False,
    ).where(wo_tbl.source.isin(src_query))
    if wo_group and wo_status:
        query = query.where(wo_tbl.status.isin(WORK_GROUPS[wo_group]))
    if wo_search:
        query = query.where(wo_tbl.scope.like("%" + str(wo_search)[:150] + "%"))
    return query.left_join(visits).on(wo_tbl.name == visits.work_order).orderby(
        Coalesce(wo_tbl.accepted_at, wo_tbl.restored_at, visits.last_visit_at, wo_tbl.scheduled_start), order=Order.desc
    ).orderby(wo_tbl.name, order=Order.desc)


def _enrich_pm_occurrences(pm_rows, tz_name, include_checklist=False, as_of=None):
    if not pm_rows:
        return []
    now = as_of if as_of is not None else now_datetime()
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
    wo_group=None,
    wo_search=None,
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
        and (not g.customer or g.customer == eq.customer)
        and (not g.site or g.site == eq.site)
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
    wo_rows = _equipment_work_orders_query(eq, wo_status=wo_status, wo_group=wo_group, wo_search=wo_search).limit(wo_lim + 1).offset(wo_off).run(as_dict=True)
    wo_has_more = len(wo_rows) > wo_lim
    wo_page = wo_rows[:wo_lim]
    wo_ctx = _batch_work_order_context(wo_page)
    from smart_helpdesk.work_details import batch_history, WORK_GROUPS
    history = batch_history(wo_page, tz_name)
    wo_items = []
    for w in wo_page:
        info = wo_ctx.get(w.name, {})
        wo_items.append({
            **history.get(w.name, {}),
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
    all_work = _equipment_work_orders_query(eq).run(as_dict=True)
    open_wo_count = sum(w.status not in ("Closed", "Cancelled") for w in all_work)
    work_counts = {group: sum(w.status in statuses for w in all_work) for group, statuses in WORK_GROUPS.items()}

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
                "active_work_orders": work_counts["active"],
                "awaiting_acceptance": work_counts["acceptance"],
                "historical_work_orders": work_counts["history"],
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

    equipment_labels = {e.name: e for e in frappe.get_list("SHD Equipment",
        filters={"name": ["in", sorted({p.equipment for p in plan_rows if p.equipment})]},
        fields=["name", "equipment_code", "model"], limit_page_length=0)} if plan_rows else {}
    for plan in plans:
        equipment_label = equipment_labels.get(plan["equipment"])
        plan["equipment_label"] = equipment_label.equipment_code if equipment_label else plan["equipment"]
        plan["equipment_model"] = equipment_label.model if equipment_label else ""
        plan["next_due"] = str(getdate(plan["first_due"]) + timedelta(
            days=plan["suggested_next_period"] * plan["interval_days"])) if plan["first_due"] else None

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

    # Eligible service owners scoped to active grants within caller's visible scope
    owner_candidates = set(frappe.get_all(
        "Has Role",
        filters={"role": ["in", ["AIS Dispatcher", "AIS Service Manager", "AIS Field Technician"]], "parenttype": "User"},
        pluck="parent",
    ))
    owner_candidates.difference_update(frappe.conf.get(key) for key in (
        "shd_scheduler_user", "shd_report_user", "shd_notification_user"))
    target_company = selected_occ_doc.company if selected_occ_doc else None
    target_customer = customer or (selected_occ_doc.customer if selected_occ_doc else None)
    target_site = site or (selected_occ_doc.site if selected_occ_doc else None)
    if not target_company and equipment and frappe.db.exists("SHD Equipment", equipment):
        eq_scope = frappe.db.get_value("SHD Equipment", equipment, ["company", "customer", "site"], as_dict=True)
        if eq_scope:
            target_company = eq_scope.company
            target_customer = target_customer or eq_scope.customer
            target_site = target_site or eq_scope.site

    if user != "Administrator":
        caller_service_grants = [
            g for g in grants(user)
            if g.resource_type in ("All", "Service")
            and (not g.valid_until or get_datetime(g.valid_until) > now)
        ]
        caller_companies = {g.company for g in caller_service_grants if g.company}
        caller_customers = {g.customer for g in caller_service_grants if g.customer}
        caller_has_unrestricted_cust = any(not g.customer for g in caller_service_grants)
    else:
        caller_companies = set()
        caller_customers = set()
        caller_has_unrestricted_cust = True

    scoped_grants = frappe.get_all(
        "SHD Access Grant",
        filters={"status": "Active", "resource_type": ["in", ["All", "Service"]]},
        fields=["user", "company", "customer", "site", "valid_until"],
    )
    eligible_scoped_users = set()
    for g in scoped_grants:
        if g.user not in owner_candidates:
            continue
        if g.valid_until and get_datetime(g.valid_until) <= now:
            continue
        if target_company and g.company != target_company:
            continue
        if user != "Administrator" and caller_companies and g.company not in caller_companies:
            continue
        if target_customer and g.customer and g.customer != target_customer:
            continue
        if not caller_has_unrestricted_cust and caller_customers:
            if g.customer and g.customer not in caller_customers:
                continue
            if not g.customer and target_customer and target_customer not in caller_customers:
                continue
        if target_site and g.site and g.site != target_site:
            continue
        eligible_scoped_users.add(g.user)

    owner_users = []
    if eligible_scoped_users:
        owner_users = frappe.get_all(
            "User",
            filters={"name": ["in", sorted(eligible_scoped_users)], "enabled": 1},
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
            "automation": automation_status(),
            "occurrences": occurrences,
            "selected_occurrence": selected_detail,
            "findings_queue": findings_queue,
            "owner_options": [{"user": u.name, "full_name": u.full_name or u.name} for u in owner_users],
        },
        "page": {"offset": parsed_offset, "limit": parsed_limit, "has_more": has_more},
    }


KPI_ROLES = {"AIS Service Manager", "AIS Billing Accountant", "AIS Dispatcher"}
KPI_SNAPSHOT_ROLES = {"AIS Service Manager", "AIS Billing Accountant"}
KPI_DRILLDOWN_GROUPS = ("SLA_RESPONSE", "SLA_RESTORATION", "FTFR", "PM", "FINANCE")


def _require_kpi_role():
    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw("Authentication required", frappe.PermissionError)
    user_roles = roles(user)
    if user != "Administrator" and not (user_roles & KPI_ROLES):
        frappe.throw("KPI Dashboard requires Service Manager, Billing Accountant or Dispatcher role", frappe.PermissionError)
    return user, user_roles


def _has_finance_snapshot_access(user, user_roles, company=None, customer=None, site=None, exact=False,
                                 require_operate=False):
    if user == "Administrator":
        return True
    if not (user_roles & KPI_SNAPSHOT_ROLES):
        return False
    now = now_datetime()
    active_fin = [
        g for g in grants(user)
        if g.resource_type in ("All", "Finance")
        and (not g.valid_until or get_datetime(g.valid_until) > now)
        and ({"read", "operate"} if require_operate else {"read"}).issubset(
            a.strip() for a in (g.actions or "").split(",")
        )
    ]
    if not active_fin:
        return False
    for g in active_fin:
        if company and g.company != company:
            continue
        if customer and g.customer and g.customer != customer:
            continue
        if exact and not customer and g.customer:
            continue
        if site and g.site and g.site != site:
            continue
        if exact and not site and g.site:
            continue
        return True
    return False


def _get_ic04_provider():
    try:
        from smart_helpdesk.finance_queries import payment_allocations
        return payment_allocations
    except ImportError:
        return None


def _ratio_dict(numerator, denominator, missing=0):
    return {
        "numerator": numerator,
        "denominator": denominator,
        "rate": (numerator / denominator) if denominator else None,
        "missing": missing,
    }


def _load_snapshot_facts(snap_doc):
    """Reconstruct authoritative aggregate state at snap_doc.as_of from snap_doc.source_events."""
    event_ids = data(snap_doc.source_events) or []
    if not event_ids:
        return {}
    from smart_helpdesk.reporting import facts_at
    events = frappe.get_all("SHD Event", filters={"name": ["in", event_ids]}, fields=["*"])
    events = [e for e in events if permits(frappe._dict(doctype="SHD KPI Snapshot", **scope(e)), "read")]
    return facts_at(events, get_datetime(snap_doc.as_of))


def _visible_snapshot_rows(facts, doctype):
    names = [name for kind, name in facts if kind == doctype]
    if not names:
        return []
    visible = frappe.qb.get_query(
        doctype, fields=["name"], filters=[["name", "in", names]], ignore_permissions=False,
    ).run(pluck="name")
    return [frappe._dict(facts[(doctype, name)]) for name in visible]


def _compute_snapshot_operational_context(facts, start_dt, end_dt, cut_dt, tz_name):
    """Compute operational_context from snapshot event facts so Snapshot mode never drifts on late events."""
    req_rows = [
        frappe._dict(f) for (kind, _), f in facts.items()
        if kind == "SHD Request"
        and f.get("received_at")
        and start_dt <= get_datetime(f["received_at"]) < end_dt
        and f.get("status") not in ("Duplicate", "Cancelled", "Rejected")
    ]
    waits_by_req = {}
    for (kind, _), f in facts.items():
        if kind == "SHD Wait Interval" and f.get("status") == "Waiting" and f.get("request"):
            waits_by_req.setdefault(f["request"], []).append(f)

    waiting_count = sum(1 for r in req_rows if r.get("status") == "Waiting" or bool(waits_by_req.get(r["name"])))
    missing_owner_count = sum(1 for r in req_rows if not r.get("service_owner"))
    overdue_unrestored_count = sum(
        1 for r in req_rows
        if r.get("restoration_due") and not r.get("restored_at") and get_datetime(r["restoration_due"]) < cut_dt
    )

    inc_rows = [
        frappe._dict(f) for (kind, _), f in facts.items()
        if kind == "SHD Incident"
        and f.get("restored_at")
        and start_dt <= get_datetime(f["restored_at"]) < end_dt
    ]
    sources = {name: f for (kind, name), f in facts.items() if kind == "SHD Work Source"}
    orders = {name: f for (kind, name), f in facts.items() if kind == "SHD Work Order"}
    visits_by_wo = {}
    for (kind, _), f in facts.items():
        if kind == "SHD Visit" and f.get("work_order") and f.get("started_at"):
            visits_by_wo.setdefault(f["work_order"], []).append(f)
    callbacks_by_inc = {}
    for (kind, _), f in facts.items():
        if kind == "SHD Incident" and f.get("callback_of") and f.get("callback_classification") == "Callback":
            callbacks_by_inc.setdefault(f["callback_of"], []).append(f["name"])

    callback_count = 0
    multi_visit_count = 0
    for inc in inc_rows:
        win = inc.get("callback_window_hours")
        restored = get_datetime(inc["restored_at"])
        if win is None or float(win) <= 0 or restored + timedelta(hours=float(win)) > cut_dt:
            continue
        wos = {name for name, wo in orders.items() if sources.get(wo.get("source"), {}).get("incident") == inc["name"]}
        vis = [v for wid in wos for v in visits_by_wo.get(wid, [])]
        if callbacks_by_inc.get(inc["name"]):
            callback_count += 1
        if len(vis) > 1:
            multi_visit_count += 1

    pm_rows = [
        frappe._dict(f) for (kind, _), f in facts.items()
        if kind == "SHD PM Occurrence"
        and f.get("due_original")
        and start_dt.date() <= get_datetime(f["due_original"]).date() < end_dt.date()
    ]
    pm_adj_met = sum(
        1 for p in pm_rows
        if p.get("completed_at") and get_datetime(p["completed_at"]).date() <= getdate(p.get("due_adjusted") or p["due_original"])
    )
    postponed_count = sum(1 for p in pm_rows if p.get("due_adjusted"))
    overdue_orig_count = sum(
        1 for p in pm_rows
        if p.get("status") != "Completed" and getdate(p["due_original"]) < cut_dt.date()
    )
    open_findings = [
        f for (kind, _), f in facts.items()
        if kind == "SHD Finding" and f.get("status") in ("Open", "Monitoring", "Repair pending")
    ]
    repair_pending_findings = sum(1 for f in open_findings if f.get("status") == "Repair pending")

    return {
        "cohort_requests": len(req_rows),
        "waiting_count": waiting_count,
        "missing_owner_count": missing_owner_count,
        "overdue_unrestored_count": overdue_unrestored_count,
        "ftfr_incidents_total": len(inc_rows),
        "callback_count": callback_count,
        "multi_visit_count": multi_visit_count,
        "pm_adjusted_parallel": _ratio_dict(pm_adj_met, len(pm_rows), 0),
        "postponed_count": postponed_count,
        "overdue_original_count": overdue_orig_count,
        "open_findings_count": len(open_findings),
        "repair_pending_findings_count": repair_pending_findings,
    }


def _authorized_scope_filters(company=None, customer=None, site=None):
    flt = []
    if company:
        flt.append(["company", "=", company])
    if customer:
        flt.append(["customer", "=", customer])
    if site:
        flt.append(["site", "=", site])
    return flt


def _compute_live_operational_kpis(company, customer, site, start_dt, end_dt, cut_dt, tz_name):
    """Compute live operational SLA/FTFR/PM cohorts strictly via permission-filtered queries (no Finance/Cost/Snapshot)."""
    base_flt = _authorized_scope_filters(company, customer, site)
    req_rows = frappe.qb.get_query(
        "SHD Request",
        fields=[
            "name", "revision", "company", "customer", "site", "status", "subject",
            "priority", "service_owner", "service_type", "incident", "equipment",
            "received_at", "acknowledged_at", "response_due", "restoration_due", "restored_at",
        ],
        filters=base_flt + [
            ["received_at", ">=", start_dt],
            ["received_at", "<", end_dt],
            ["status", "not in", ["Duplicate", "Cancelled", "Rejected"]],
        ],
        order_by="received_at desc, name desc",
        ignore_permissions=False,
    ).run(as_dict=True)

    wait_map = active_waits_by_request([r.name for r in req_rows], tz_name)

    sla_results = {}
    for metric_name, due_field, done_field in (("response_sla", "response_due", "acknowledged_at"),
                                               ("restoration_sla", "restoration_due", "restored_at")):
        eligible, met, missing = 0, 0, 0
        for r in req_rows:
            raw_due = r.get(due_field)
            if not raw_due:
                missing += 1
                continue
            due = get_datetime(raw_due)
            done = get_datetime(r.get(done_field)) if r.get(done_field) else None
            if due <= cut_dt or (done and done <= cut_dt):
                eligible += 1
                met += int(bool(done and done <= due))
        sla_results[metric_name] = _ratio_dict(met, eligible, missing)

    waiting_count = sum(1 for r in req_rows if r.status == "Waiting" or bool(wait_map.get(r.name)))
    missing_owner_count = sum(1 for r in req_rows if not r.service_owner)
    overdue_unrestored_count = sum(
        1 for r in req_rows
        if r.restoration_due and not r.restored_at and get_datetime(r.restoration_due) < cut_dt
    )

    # FTFR cohort
    inc_rows = frappe.qb.get_query(
        "SHD Incident",
        fields=[
            "name", "revision", "company", "customer", "site", "equipment", "subject",
            "restored_at", "callback_of", "callback_classification", "callback_window_hours", "status",
        ],
        filters=base_flt + [
            ["restored_at", ">=", start_dt],
            ["restored_at", "<", end_dt],
        ],
        order_by="restored_at desc, name desc",
        ignore_permissions=False,
    ).run(as_dict=True)

    inc_names = [i.name for i in inc_rows]
    src_by_inc = {}
    wo_by_inc = {}
    visits_by_wo = {}
    callbacks_by_inc = {}

    if inc_names:
        for s in frappe.qb.get_query(
            "SHD Work Source",
            fields=["name", "incident"],
            filters=[["incident", "in", inc_names]],
            ignore_permissions=False,
        ).run(as_dict=True):
            src_by_inc[s.name] = s.incident
        if src_by_inc:
            wo_rows = frappe.qb.get_query(
                "SHD Work Order",
                fields=["name", "source"],
                filters=[["source", "in", list(src_by_inc.keys())]],
                ignore_permissions=False,
            ).run(as_dict=True)
            wo_names = [w.name for w in wo_rows]
            for w in wo_rows:
                inc_id = src_by_inc.get(w.source)
                if inc_id:
                    wo_by_inc.setdefault(inc_id, set()).add(w.name)
            if wo_names:
                for v in frappe.qb.get_query(
                    "SHD Visit",
                    fields=["name", "work_order", "status", "started_at"],
                    filters=[["work_order", "in", wo_names]],
                    order_by="started_at asc, name asc",
                    ignore_permissions=False,
                ).run(as_dict=True):
                    if v.started_at:
                        visits_by_wo.setdefault(v.work_order, []).append(v)

        for cb in frappe.qb.get_query(
            "SHD Incident",
            fields=["name", "callback_of", "callback_classification"],
            filters=[["callback_of", "in", inc_names], ["callback_classification", "=", "Callback"]],
            ignore_permissions=False,
        ).run(as_dict=True):
            callbacks_by_inc.setdefault(cb.callback_of, []).append(cb.name)

    ft_eligible, fixed, pending_obs, ft_missing = 0, 0, 0, 0
    callback_count, multi_visit_count = 0, 0
    for inc in inc_rows:
        restored = get_datetime(inc.restored_at)
        win = inc.callback_window_hours
        if win is None or float(win) <= 0:
            ft_missing += 1
            continue
        if restored + timedelta(hours=float(win)) > cut_dt:
            pending_obs += 1
            continue
        ft_eligible += 1
        wos = wo_by_inc.get(inc.name, set())
        vis = sorted((v for wid in wos for v in visits_by_wo.get(wid, [])), key=lambda x: str(x.started_at))
        cbs = callbacks_by_inc.get(inc.name, [])
        if cbs:
            callback_count += 1
        if len(vis) > 1:
            multi_visit_count += 1
        if len(vis) == 1 and vis[0].status == "Completed" and not cbs:
            fixed += 1

    # PM cohort
    pm_rows = frappe.qb.get_query(
        "SHD PM Occurrence",
        fields=[
            "name", "revision", "company", "customer", "site", "plan", "plan_version",
            "equipment", "period_key", "due_original", "due_adjusted", "completed_at", "status",
        ],
        filters=base_flt + [
            ["due_original", ">=", start_dt.date()],
            ["due_original", "<", end_dt.date()],
        ],
        order_by="due_original asc, name asc",
        ignore_permissions=False,
    ).run(as_dict=True)

    pm_orig_met = sum(
        1 for p in pm_rows
        if p.completed_at and get_datetime(p.completed_at).date() <= getdate(p.due_original)
    )
    pm_adj_met = sum(
        1 for p in pm_rows
        if p.completed_at and get_datetime(p.completed_at).date() <= getdate(p.due_adjusted or p.due_original)
    )
    postponed_count = sum(1 for p in pm_rows if p.due_adjusted)
    overdue_orig_count = sum(
        1 for p in pm_rows
        if p.status != "Completed" and getdate(p.due_original) < cut_dt.date()
    )

    open_findings_count = len(frappe.qb.get_query(
        "SHD Finding",
        fields=["name"],
        filters=base_flt + [["status", "in", ["Open", "Monitoring", "Repair pending"]]],
        ignore_permissions=False,
    ).run())
    repair_pending_findings = len(frappe.qb.get_query(
        "SHD Finding",
        fields=["name"],
        filters=base_flt + [["status", "=", "Repair pending"]],
        ignore_permissions=False,
    ).run())

    return {
        "response_sla": sla_results["response_sla"],
        "restoration_sla": sla_results["restoration_sla"],
        "first_time_fix": {
            **_ratio_dict(fixed, ft_eligible, ft_missing),
            "pending_observation": pending_obs,
        },
        "pm_original": _ratio_dict(pm_orig_met, len(pm_rows), 0),
        "operational_context": {
            "cohort_requests": len(req_rows),
            "waiting_count": waiting_count,
            "missing_owner_count": missing_owner_count,
            "overdue_unrestored_count": overdue_unrestored_count,
            "ftfr_incidents_total": len(inc_rows),
            "callback_count": callback_count,
            "multi_visit_count": multi_visit_count,
            "pm_adjusted_parallel": _ratio_dict(pm_adj_met, len(pm_rows), 0),
            "postponed_count": postponed_count,
            "overdue_original_count": overdue_orig_count,
            "open_findings_count": open_findings_count,
            "repair_pending_findings_count": repair_pending_findings,
        },
    }


def _snapshot_finance_summary(snap_doc, metrics, tz_name):
    """Build financial KPI + native invoice breakdown (Draft/Submitted/Cancelled) for Finance-authorized users only."""
    fin = dict(metrics.get("service_cohort_finance") or {})
    ic04 = _get_ic04_provider()

    req_sources = metrics.get("request_sources") or []
    cohort_wos = []
    if req_sources:
        req_rows = frappe.qb.get_query(
            "SHD Request",
            fields=["name", "incident"],
            filters=[["name", "in", req_sources]],
            ignore_permissions=False,
        ).run(as_dict=True)
        inc_ids = list({r.incident for r in req_rows if r.incident})
        src_filters = []
        if inc_ids:
            for s in frappe.qb.get_query(
                "SHD Work Source", fields=["name"], filters=[["incident", "in", inc_ids]], ignore_permissions=False
            ).run(pluck="name"):
                src_filters.append(s)
        for s in frappe.qb.get_query(
            "SHD Work Source", fields=["name"], filters=[["request", "in", req_sources]], ignore_permissions=False
        ).run(pluck="name"):
            src_filters.append(s)
        if src_filters:
            cohort_wos = frappe.qb.get_query(
                "SHD Work Order",
                fields=["name", "estimate", "status"],
                filters=[["source", "in", list(set(src_filters))]],
                ignore_permissions=False,
            ).run(as_dict=True)

    wo_names = [w.name for w in cohort_wos]
    invoice_breakdown = {
        "native_invoice_restricted": False,
        "draft": {"count": 0, "net_total": "0", "grand_total": "0"},
        "submitted": {"count": 0, "net_total": "0", "grand_total": "0", "outstanding_amount": "0"},
        "cancelled": {"count": 0, "net_total": "0", "grand_total": "0"},
    }
    payment_summary = {"native_payment_restricted": False, "count": 0, "allocated_amount": "0"} if ic04 else None
    estimate_summary = {"approved_count": 0, "approved_amount": "0", "awaiting_count": 0, "awaiting_amount": "0"}
    charge_summary = {"reconciled_count": 0, "allocated_count": 0}

    if wo_names:
        try:
            inv_rows = frappe.qb.get_query(
                "Sales Invoice",
                fields=["name", "company", "customer", "docstatus", "currency", "net_total", "grand_total", "outstanding_amount", "modified"],
                filters=[["custom_shd_work_order", "in", wo_names]],
                ignore_permissions=False,
            ).run(as_dict=True)
            buckets = {
                0: {"count": 0, "net": Decimal(0), "grand": Decimal(0), "out": Decimal(0)},
                1: {"count": 0, "net": Decimal(0), "grand": Decimal(0), "out": Decimal(0)},
                2: {"count": 0, "net": Decimal(0), "grand": Decimal(0), "out": Decimal(0)},
            }
            for inv in inv_rows:
                b = buckets.get(int(inv.docstatus or 0))
                if b:
                    b["count"] += 1
                    b["net"] += Decimal(str(inv.net_total or 0))
                    b["grand"] += Decimal(str(inv.grand_total or 0))
                    b["out"] += Decimal(str(inv.outstanding_amount or 0))
            if ic04:
                allocations, restricted = ic04([inv for inv in inv_rows if inv.docstatus == 1])
                if restricted:
                    payment_summary = {"native_payment_restricted": True, "count": None, "allocated_amount": None}
                else:
                    entries = [entry for per_invoice in allocations.values() for entry in per_invoice]
                    payment_summary.update(
                        count=len({payment.name for payment, _ in entries}),
                        allocated_amount=str(sum((Decimal(str(amount or 0)) for _, amount in entries), Decimal(0))),
                    )
            invoice_breakdown["draft"] = {"count": buckets[0]["count"], "net_total": str(buckets[0]["net"]), "grand_total": str(buckets[0]["grand"])}
            invoice_breakdown["submitted"] = {
                "count": buckets[1]["count"],
                "net_total": str(buckets[1]["net"]),
                "grand_total": str(buckets[1]["grand"]),
                "outstanding_amount": str(buckets[1]["out"]),
            }
            invoice_breakdown["cancelled"] = {"count": buckets[2]["count"], "net_total": str(buckets[2]["net"]), "grand_total": str(buckets[2]["grand"])}
        except frappe.PermissionError:
            invoice_breakdown["native_invoice_restricted"] = True
            payment_summary = None

        for est in frappe.qb.get_query(
            "SHD Estimate",
            fields=["name", "status", "amount"],
            filters=[["work_order", "in", wo_names]],
            ignore_permissions=False,
        ).run(as_dict=True):
            if est.status == "Approved":
                estimate_summary["approved_count"] += 1
                estimate_summary["approved_amount"] = str(Decimal(estimate_summary["approved_amount"]) + Decimal(str(est.amount or 0)))
            elif est.status == "Awaiting approval":
                estimate_summary["awaiting_count"] += 1
                estimate_summary["awaiting_amount"] = str(Decimal(estimate_summary["awaiting_amount"]) + Decimal(str(est.amount or 0)))

        for ch in frappe.qb.get_query(
            "SHD Charge",
            fields=["name", "status"],
            filters=[["work_order", "in", wo_names]],
            ignore_permissions=False,
        ).run(as_dict=True):
            if ch.status == "Reconciled":
                charge_summary["reconciled_count"] += 1
            elif ch.status == "Allocated":
                charge_summary["allocated_count"] += 1

    return {
        "c04_integrated": bool(ic04),
        "integration_note": None if ic04 else "PENDING_INTEGRATION: Chưa có smart_helpdesk.finance_queries (C04) cho chi tiết Payment Entry allocation; số liệu doanh thu/chi phí lấy từ SHD KPI Snapshot và Sales Invoice docstatus=1.",
        "cohort_finance": fin,
        "invoice_breakdown": invoice_breakdown,
        "estimate_summary": estimate_summary,
        "payment_summary": payment_summary,
        "charge_summary": charge_summary,
    }


def _annotate_snapshot_revisions(snap_rows, tz_name):
    superseded_by_map = {}
    by_name = {s.name: s for s in snap_rows}
    for s in snap_rows:
        if s.supersedes:
            superseded_by_map.setdefault(s.supersedes, []).append(s.name)

    rev_depth_cache = {}

    def depth(sid):
        if sid in rev_depth_cache:
            return rev_depth_cache[sid]
        cur = by_name.get(sid)
        if not cur or not cur.supersedes or cur.supersedes not in by_name:
            rev_depth_cache[sid] = 1
            return 1
        d = depth(cur.supersedes) + 1
        rev_depth_cache[sid] = d
        return d

    out = []
    for s in snap_rows:
        det = data(s.details) or {}
        m = data(s.metrics) or {}
        out.append({
            "source": source_ref("SHD KPI Snapshot", s.name, s.revision),
            "snapshot": s.name,
            "company": s.company,
            "customer": s.customer or "",
            "site": s.site or "",
            "status": s.status,
            "formula_version": s.formula_version,
            "period_start": iso_timestamp(s.period_start, tz_name),
            "period_end": iso_timestamp(s.period_end, tz_name),
            "as_of": iso_timestamp(s.as_of, tz_name),
            "watermark": iso_timestamp(s.watermark, tz_name),
            "supersedes": s.supersedes or None,
            "superseded_by": superseded_by_map.get(s.name, []),
            "is_latest": s.name not in superseded_by_map,
            "revision_index": depth(s.name),
            "label": det.get("label") or s.status or "Provisional",
            "reason": det.get("reason") or "",
            "source_events_count": len(data(s.source_events) or []),
            "metrics_summary": {
                "response_sla": m.get("response_sla"),
                "restoration_sla": m.get("restoration_sla"),
                "first_time_fix": m.get("first_time_fix"),
                "pm_original": m.get("pm_original"),
            },
        })
    return out


def _snapshot_delta(cur_metrics, prev_metrics):
    if not prev_metrics:
        return None
    delta = {}
    for key in ("response_sla", "restoration_sla", "pm_original", "first_time_fix"):
        c = cur_metrics.get(key) or {}
        p = prev_metrics.get(key) or {}
        delta[key] = {
            "numerator_delta": int(c.get("numerator") or 0) - int(p.get("numerator") or 0),
            "denominator_delta": int(c.get("denominator") or 0) - int(p.get("denominator") or 0),
            "missing_delta": int(c.get("missing") or 0) - int(p.get("missing") or 0),
        }
    cf = cur_metrics.get("service_cohort_finance") or {}
    pf = prev_metrics.get("service_cohort_finance") or {}
    delta["submitted_net_revenue_delta"] = str(
        Decimal(str(cf.get("submitted_net_revenue") or 0)) - Decimal(str(pf.get("submitted_net_revenue") or 0))
    )
    return delta


@frappe.whitelist(methods=["POST"])
def get_kpi_dashboard(
    snapshot_id=None,
    company=None,
    customer=None,
    site=None,
    period_start=None,
    period_end=None,
    as_of=None,
    offset=0,
    limit=20,
    live_only=False,
):
    """B06: Permission-scoped KPI Dashboard grounded in SHD KPI Snapshot + reporting semantics."""
    user, user_roles = _require_kpi_role()
    parsed_offset, parsed_limit = _parse_pagination(offset, limit)
    tz_name = site_timezone()
    observed_at = datetime.now(UTC).isoformat()
    now = now_datetime()

    company = (company or "").strip() or None
    customer = (customer or "").strip() or None
    site = (site or "").strip() or None

    # Scope options visible to user
    visible_sites = frappe.qb.get_query(
        "SHD Site", fields=["name", "title", "company", "customer"], filters=[["status", "=", "Active"]],
        order_by="company asc, customer asc, title asc", ignore_permissions=False,
    ).run(as_dict=True)
    companies = sorted({s.company for s in visible_sites if s.company})
    customers = sorted({s.customer for s in visible_sites if s.customer})

    has_fin_access = _has_finance_snapshot_access(user, user_roles, company=company, customer=customer, site=site)

    selected_snap_doc = None
    if snapshot_id:
        if user != "Administrator" and not (user_roles & KPI_SNAPSHOT_ROLES):
            frappe.throw("KPI Snapshot access requires Service Manager or Billing Accountant role", frappe.PermissionError)
        selected_snap_doc = read("SHD KPI Snapshot", snapshot_id, "read")
        if not _has_finance_snapshot_access(user, user_roles, company=selected_snap_doc.company,
                                            customer=selected_snap_doc.customer or None, site=selected_snap_doc.site or None, exact=True):
            frappe.throw("Finance permission required for this KPI Snapshot", frappe.PermissionError)
        has_fin_access = True
        company = selected_snap_doc.company
        customer = selected_snap_doc.customer or None
        site = selected_snap_doc.site or None
        start_dt = get_datetime(selected_snap_doc.period_start)
        end_dt = get_datetime(selected_snap_doc.period_end)
        cut_dt = get_datetime(selected_snap_doc.as_of)
    else:
        default_end = datetime.combine(now.date() + timedelta(days=1), time.min)
        default_start = default_end - timedelta(days=30)
        start_dt = _parse_local_datetime(period_start, tz_name) if period_start else default_start
        end_dt = _parse_local_datetime(period_end, tz_name) if period_end else default_end
        cut_dt = _parse_local_datetime(as_of, tz_name) if as_of else now
        if end_dt <= start_dt:
            frappe.throw("period_end must be after period_start")

    if not _user_allows_scope_filter(customer, site) and not has_fin_access:
        return {
            "contract_version": "1.0",
            "observed_at": observed_at,
            "timezone": tz_name,
            "data": {
                "mode": "FORBIDDEN_SCOPE",
                "capabilities": {"can_view_snapshots": False, "can_view_finance": False, "can_generate_snapshot": False},
                "snapshots": [],
                "selected_snapshot": None,
                "kpis": None,
                "finance": None,
                "filter_options": {"companies": [], "customers": [], "sites": []},
            },
            "page": {"offset": parsed_offset, "limit": parsed_limit, "has_more": False},
        }

    snapshots_meta = []
    snap_has_more = False
    if has_fin_access:
        snap_flt = _authorized_scope_filters(company, customer, site)
        all_snaps = frappe.qb.get_query(
            "SHD KPI Snapshot",
            fields=[
                "name", "revision", "company", "customer", "site", "status",
                "period_start", "period_end", "as_of", "formula_version", "watermark",
                "metrics", "source_events", "supersedes", "details", "creation",
            ],
            filters=snap_flt,
            order_by="creation desc, name desc",
            ignore_permissions=False,
        ).run(as_dict=True)
        annotated = _annotate_snapshot_revisions(all_snaps, tz_name)
        snap_page = annotated[parsed_offset:parsed_offset + parsed_limit + 1]
        snap_has_more = len(snap_page) > parsed_limit
        snapshots_meta = snap_page[:parsed_limit]
        if not selected_snap_doc and all_snaps and str(live_only).lower() not in {"1", "true"}:
            if period_start or period_end or as_of:
                matching = next((
                    s for s in all_snaps
                    if get_datetime(s.period_start) == start_dt and get_datetime(s.period_end) == end_dt
                    and (not as_of or get_datetime(s.as_of) == cut_dt)
                ), None)
            else:
                matching = all_snaps[0]
            selected_snap_doc = matching
            if matching:
                company = matching.company
                customer = matching.customer or None
                site = matching.site or None
                start_dt = get_datetime(matching.period_start)
                end_dt = get_datetime(matching.period_end)
                cut_dt = get_datetime(matching.as_of)

    selected_snap_meta = None
    finance_payload = None
    delta_payload = None
    if selected_snap_doc and has_fin_access:
        snap_metrics = data(selected_snap_doc.metrics) or {}
        annotated_sel = next((a for a in snapshots_meta if a["snapshot"] == selected_snap_doc.name), None)
        if not annotated_sel:
            annotated_sel = _annotate_snapshot_revisions([selected_snap_doc], tz_name)[0]
        selected_snap_meta = annotated_sel
        if selected_snap_doc.supersedes and permits(frappe._dict(
            doctype="SHD KPI Snapshot", company=selected_snap_doc.company,
            customer=selected_snap_doc.customer, site=selected_snap_doc.site,
        ), "read"):
            prev_raw = frappe.db.get_value("SHD KPI Snapshot", selected_snap_doc.supersedes, "metrics")
            if prev_raw:
                delta_payload = _snapshot_delta(snap_metrics, data(prev_raw))

        snap_facts = _load_snapshot_facts(selected_snap_doc)
        kpis_payload = {
            "response_sla": snap_metrics.get("response_sla") or _ratio_dict(0, 0, 0),
            "restoration_sla": snap_metrics.get("restoration_sla") or _ratio_dict(0, 0, 0),
            "first_time_fix": snap_metrics.get("first_time_fix") or {**_ratio_dict(0, 0, 0), "pending_observation": 0},
            "pm_original": snap_metrics.get("pm_original") or _ratio_dict(0, 0, 0),
            "operational_context": _compute_snapshot_operational_context(snap_facts, start_dt, end_dt, cut_dt, tz_name),
        }
        finance_payload = _snapshot_finance_summary(selected_snap_doc, snap_metrics, tz_name)
        mode = "SNAPSHOT"
    else:
        kpis_payload = _compute_live_operational_kpis(company, customer, site, start_dt, end_dt, cut_dt, tz_name)
        mode = "LIVE_OPERATIONAL"

    can_gen_snap = bool(
        (user == "Administrator" or bool(user_roles & KPI_SNAPSHOT_ROLES))
        and _has_finance_snapshot_access(user, user_roles, company=company or (companies[0] if companies else None),
                                        customer=customer, site=site, exact=True, require_operate=True)
    )

    return {
        "contract_version": "1.0",
        "observed_at": observed_at,
        "timezone": tz_name,
        "data": {
            "actor": user,
            "mode": mode,
            "window": {
                "company": company,
                "customer": customer,
                "site": site,
                "period_start": iso_timestamp(start_dt, tz_name),
                "period_end": iso_timestamp(end_dt, tz_name),
                "as_of": iso_timestamp(cut_dt, tz_name),
                "period_start_local": str(start_dt),
                "period_end_local": str(end_dt),
                "as_of_local": str(cut_dt),
            },
            "capabilities": {
                "can_view_snapshots": has_fin_access,
                "can_view_finance": has_fin_access,
                "can_generate_snapshot": can_gen_snap,
            },
            "selected_snapshot": selected_snap_meta,
            "delta_vs_previous": delta_payload,
            "snapshots": snapshots_meta,
            "kpis": kpis_payload,
            "finance": finance_payload,
            "automation": automation_status(),
            "filter_options": {
                "companies": companies,
                "customers": customers,
                "sites": [{"site": s.name, "title": s.title or s.name, "company": s.company, "customer": s.customer} for s in visible_sites],
            },
        },
        "page": {"offset": parsed_offset, "limit": parsed_limit, "has_more": snap_has_more},
    }


@frappe.whitelist(methods=["POST"])
def get_kpi_drilldown(
    kpi_group,
    bucket="ALL",
    snapshot_id=None,
    company=None,
    customer=None,
    site=None,
    period_start=None,
    period_end=None,
    as_of=None,
    offset=0,
    limit=20,
):
    """B06: Server-paginated, permission-scoped KPI drill-down to contributing Requests, Incidents, PMs, Invoices."""
    user, user_roles = _require_kpi_role()
    if kpi_group not in KPI_DRILLDOWN_GROUPS:
        frappe.throw(f"Invalid kpi_group; expected one of {KPI_DRILLDOWN_GROUPS}")
    parsed_offset, parsed_limit = _parse_pagination(offset, limit)
    tz_name = site_timezone()
    observed_at = datetime.now(UTC).isoformat()
    now = now_datetime()

    company = (company or "").strip() or None
    customer = (customer or "").strip() or None
    site = (site or "").strip() or None

    snap_doc = None
    if snapshot_id:
        if user != "Administrator" and not (user_roles & KPI_SNAPSHOT_ROLES):
            frappe.throw("Snapshot drill-down requires Service Manager or Billing Accountant role", frappe.PermissionError)
        snap_doc = read("SHD KPI Snapshot", snapshot_id, "read")
        if not _has_finance_snapshot_access(user, user_roles, company=snap_doc.company,
                                            customer=snap_doc.customer or None, site=snap_doc.site or None, exact=True):
            frappe.throw("Finance permission required for this KPI Snapshot", frappe.PermissionError)
        has_fin_access = True
        company = snap_doc.company
        customer = snap_doc.customer or None
        site = snap_doc.site or None
        start_dt = get_datetime(snap_doc.period_start)
        end_dt = get_datetime(snap_doc.period_end)
        cut_dt = get_datetime(snap_doc.as_of)
    else:
        has_fin_access = _has_finance_snapshot_access(user, user_roles, company=company, customer=customer, site=site)
        if kpi_group == "FINANCE":
            if user != "Administrator" and not (user_roles & KPI_SNAPSHOT_ROLES):
                frappe.throw("Financial KPI drill-down requires Service Manager or Billing Accountant role", frappe.PermissionError)
            if not has_fin_access:
                frappe.throw("Finance permission required for financial drill-down", frappe.PermissionError)
        default_end = datetime.combine(now.date() + timedelta(days=1), time.min)
        default_start = default_end - timedelta(days=30)
        start_dt = _parse_local_datetime(period_start, tz_name) if period_start else default_start
        end_dt = _parse_local_datetime(period_end, tz_name) if period_end else default_end
        cut_dt = _parse_local_datetime(as_of, tz_name) if as_of else now

    if not _user_allows_scope_filter(customer, site) and not has_fin_access:
        return {
            "contract_version": "1.0",
            "observed_at": observed_at,
            "timezone": tz_name,
            "data": {"kpi_group": kpi_group, "bucket": bucket, "items": [], "total_in_bucket": 0},
            "page": {"offset": parsed_offset, "limit": parsed_limit, "has_more": False},
        }

    base_flt = _authorized_scope_filters(company, customer, site)
    rows_out = []
    snapshot_facts = _load_snapshot_facts(snap_doc) if snap_doc and kpi_group != "FINANCE" else {}

    if kpi_group in ("SLA_RESPONSE", "SLA_RESTORATION"):
        due_field = "response_due" if kpi_group == "SLA_RESPONSE" else "restoration_due"
        done_field = "acknowledged_at" if kpi_group == "SLA_RESPONSE" else "restored_at"
        if snap_doc:
            reqs = sorted(
                (row for row in _visible_snapshot_rows(snapshot_facts, "SHD Request")
                 if row.received_at and start_dt <= get_datetime(row.received_at) < end_dt
                 and row.status not in ("Duplicate", "Cancelled", "Rejected")),
                key=lambda row: (get_datetime(row.received_at), row.name),
                reverse=True,
            )
            req_names = {row.name for row in reqs}
            wait_map = {}
            for interval in _visible_snapshot_rows(snapshot_facts, "SHD Wait Interval"):
                if interval.request in req_names and interval.status == "Waiting":
                    wait_map.setdefault(interval.request, []).append(serialize_wait_interval(interval, tz_name))
            for waits in wait_map.values():
                waits.sort(key=lambda wait: (wait["started_at"] or "", wait["source"]["name"]))
        else:
            reqs = frappe.qb.get_query(
                "SHD Request",
                fields=[
                    "name", "revision", "company", "customer", "site", "status", "subject",
                    "priority", "service_owner", "equipment", "incident",
                    "received_at", "acknowledged_at", "response_due", "restoration_due", "restored_at",
                ],
                filters=base_flt + [
                    ["received_at", ">=", start_dt],
                    ["received_at", "<", end_dt],
                    ["status", "not in", ["Duplicate", "Cancelled", "Rejected"]],
                ],
                order_by="received_at desc, name desc",
                ignore_permissions=False,
            ).run(as_dict=True)
            wait_map = active_waits_by_request([r.name for r in reqs], tz_name)
        for r in reqs:
            raw_due = r.get(due_field)
            raw_done = r.get(done_field)
            waits = wait_map.get(r.name, [])
            is_wait = bool(r.status == "Waiting" or waits)
            if not raw_due:
                cls = "MISSING"
            else:
                due_dt = get_datetime(raw_due)
                done_dt = get_datetime(raw_done) if raw_done else None
                if done_dt and done_dt <= cut_dt:
                    cls = "MET" if done_dt <= due_dt else "MISSED"
                elif due_dt <= cut_dt:
                    cls = "MISSED"
                else:
                    cls = "WAITING" if is_wait else "PENDING"
            if bucket not in ("ALL", "", None):
                if bucket == "WAITING" and not is_wait:
                    continue
                if bucket != "WAITING" and cls != bucket:
                    continue
            rows_out.append({
                "source": source_ref("SHD Request", r.name, r.revision),
                "name": r.name,
                "customer": r.customer or "",
                "site": r.site or "",
                "status": r.status,
                "priority": r.priority or "",
                "owner": r.service_owner or "",
                "subject": r.subject,
                "due_at": iso_timestamp(raw_due, tz_name),
                "completed_at": iso_timestamp(raw_done, tz_name),
                "classification": cls,
                "waits": waits,
            })

    elif kpi_group == "FTFR":
        if snap_doc:
            incidents = _visible_snapshot_rows(snapshot_facts, "SHD Incident")
            inc_rows = sorted(
                (inc for inc in incidents if inc.restored_at and start_dt <= get_datetime(inc.restored_at) < end_dt),
                key=lambda inc: (get_datetime(inc.restored_at), inc.name),
                reverse=True,
            )
            inc_names = {inc.name for inc in inc_rows}
            sources = {
                source.name: source.incident for source in _visible_snapshot_rows(snapshot_facts, "SHD Work Source")
                if source.incident in inc_names
            }
            wo_by_inc = {}
            visits_by_wo = {}
            callbacks_by_inc = {}
            for wo in _visible_snapshot_rows(snapshot_facts, "SHD Work Order"):
                if wo.source in sources:
                    wo_by_inc.setdefault(sources[wo.source], set()).add(wo.name)
            for visit in _visible_snapshot_rows(snapshot_facts, "SHD Visit"):
                if visit.started_at:
                    visits_by_wo.setdefault(visit.work_order, []).append(visit)
            for incident in incidents:
                if incident.callback_of in inc_names and incident.callback_classification == "Callback":
                    callbacks_by_inc.setdefault(incident.callback_of, []).append(incident.name)
        else:
            inc_rows = frappe.qb.get_query(
                "SHD Incident",
                fields=[
                    "name", "revision", "company", "customer", "site", "equipment", "subject",
                    "restored_at", "callback_of", "callback_classification", "callback_window_hours", "status",
                ],
                filters=base_flt + [
                    ["restored_at", ">=", start_dt],
                    ["restored_at", "<", end_dt],
                ],
                order_by="restored_at desc, name desc",
                ignore_permissions=False,
            ).run(as_dict=True)
            inc_names = [i.name for i in inc_rows]
            src_by_inc = {}
            wo_by_inc = {}
            visits_by_wo = {}
            callbacks_by_inc = {}
            if inc_names:
                for s in frappe.qb.get_query(
                    "SHD Work Source", fields=["name", "incident"], filters=[["incident", "in", inc_names]], ignore_permissions=False
                ).run(as_dict=True):
                    src_by_inc[s.name] = s.incident
                if src_by_inc:
                    wos = frappe.qb.get_query(
                        "SHD Work Order", fields=["name", "source"], filters=[["source", "in", list(src_by_inc.keys())]], ignore_permissions=False
                    ).run(as_dict=True)
                    for w in wos:
                        wo_by_inc.setdefault(src_by_inc[w.source], set()).add(w.name)
                    if wos:
                        for v in frappe.qb.get_query(
                            "SHD Visit", fields=["name", "work_order", "status", "started_at"],
                            filters=[["work_order", "in", [w.name for w in wos]]], order_by="started_at asc, name asc", ignore_permissions=False,
                        ).run(as_dict=True):
                            if v.started_at:
                                visits_by_wo.setdefault(v.work_order, []).append(v)
                for cb in frappe.qb.get_query(
                    "SHD Incident", fields=["name", "callback_of"],
                    filters=[["callback_of", "in", inc_names], ["callback_classification", "=", "Callback"]],
                    ignore_permissions=False,
                ).run(as_dict=True):
                    callbacks_by_inc.setdefault(cb.callback_of, []).append(cb.name)
        for inc in inc_rows:
            win = inc.callback_window_hours
            restored = get_datetime(inc.restored_at)
            wos = sorted(wo_by_inc.get(inc.name, set()))
            vis = [v for wid in wos for v in visits_by_wo.get(wid, [])]
            cbs = callbacks_by_inc.get(inc.name, [])
            if win is None or float(win) <= 0:
                cls = "MISSING_WINDOW"
                obs_end = None
            else:
                obs_end = restored + timedelta(hours=float(win))
                if obs_end > cut_dt:
                    cls = "PENDING_OBSERVATION"
                elif len(vis) == 1 and vis[0].status == "Completed" and not cbs:
                    cls = "FIXED"
                else:
                    cls = "NOT_FIXED"
            if bucket not in ("ALL", "", None) and cls != bucket:
                continue
            rows_out.append({
                "source": source_ref("SHD Incident", inc.name, inc.revision),
                "name": inc.name,
                "customer": inc.customer or "",
                "site": inc.site or "",
                "equipment": inc.equipment,
                "subject": inc.subject,
                "restored_at": iso_timestamp(inc.restored_at, tz_name),
                "callback_window_hours": float(win) if win is not None else None,
                "observation_ends_at": iso_timestamp(obs_end, tz_name),
                "visit_count": len(vis),
                "callback_incidents": cbs,
                "classification": cls,
            })

    elif kpi_group == "PM":
        if bucket == "OPEN_FINDINGS":
            if snap_doc:
                find_rows = sorted(
                    (row for row in _visible_snapshot_rows(snapshot_facts, "SHD Finding")
                     if row.status in ("Open", "Monitoring", "Repair pending")),
                    key=lambda row: (row.due_at or "", row.name),
                )
            else:
                find_rows = frappe.qb.get_query(
                    "SHD Finding",
                    fields=[
                        "name", "revision", "company", "customer", "site", "status", "pm_occurrence",
                        "equipment", "description", "severity", "service_owner", "due_at", "incident", "details",
                    ],
                    filters=base_flt + [["status", "in", ["Open", "Monitoring", "Repair pending"]]],
                    order_by="due_at asc, name desc",
                    ignore_permissions=False,
                ).run(as_dict=True)
            rows_out = _enrich_findings(find_rows, tz_name)
        else:
            if snap_doc:
                pm_rows = sorted(
                    (row for row in _visible_snapshot_rows(snapshot_facts, "SHD PM Occurrence")
                     if row.due_original and start_dt.date() <= getdate(row.due_original) < end_dt.date()),
                    key=lambda row: (getdate(row.due_original), row.name),
                )
            else:
                pm_rows = frappe.qb.get_query(
                    "SHD PM Occurrence",
                    fields=[
                        "name", "revision", "company", "customer", "site", "status", "plan", "plan_version",
                        "equipment", "period_key", "due_original", "due_adjusted", "completed_at", "details",
                    ],
                    filters=base_flt + [
                        ["due_original", ">=", start_dt.date()],
                        ["due_original", "<", end_dt.date()],
                    ],
                    order_by="due_original asc, name asc",
                    ignore_permissions=False,
                ).run(as_dict=True)
            enriched = _enrich_pm_occurrences(pm_rows, tz_name, as_of=cut_dt if snap_doc else None)
            for item in enriched:
                on_time = bool(item["completed_at"] and item["pm_due_state"] == "COMPLETED_ON_TIME")
                if bucket == "ON_TIME" and not on_time:
                    continue
                if bucket == "LATE_OR_OVERDUE" and item["pm_due_state"] not in ("OVERDUE", "COMPLETED_LATE"):
                    continue
                if bucket == "POSTPONED" and not item["is_postponed"]:
                    continue
                item["classification"] = item["pm_due_state"]
                rows_out.append(item)

    elif kpi_group == "FINANCE":
        snap_metrics = data(snap_doc.metrics) if snap_doc else {}
        req_sources = snap_metrics.get("request_sources") or []
        if not snap_doc:
            req_sources = frappe.qb.get_query(
                "SHD Request",
                fields=["name"],
                filters=base_flt + [
                    ["received_at", ">=", start_dt],
                    ["received_at", "<", end_dt],
                    ["status", "not in", ["Duplicate", "Cancelled", "Rejected"]],
                ],
                ignore_permissions=False,
            ).run(pluck="name")
        wo_rows = []
        if req_sources:
            req_rows = frappe.qb.get_query(
                "SHD Request", fields=["name", "incident"], filters=[["name", "in", req_sources]], ignore_permissions=False
            ).run(as_dict=True)
            inc_ids = list({r.incident for r in req_rows if r.incident})
            src_ids = []
            if inc_ids:
                src_ids.extend(frappe.qb.get_query(
                    "SHD Work Source", fields=["name"], filters=[["incident", "in", inc_ids]], ignore_permissions=False
                ).run(pluck="name"))
            src_ids.extend(frappe.qb.get_query(
                "SHD Work Source", fields=["name"], filters=[["request", "in", req_sources]], ignore_permissions=False
            ).run(pluck="name"))
            if src_ids:
                wo_rows = frappe.qb.get_query(
                    "SHD Work Order",
                    fields=["name", "revision", "customer", "site", "scope", "status", "estimate"],
                    filters=[["source", "in", list(set(src_ids))]],
                    order_by="creation desc, name desc",
                    ignore_permissions=False,
                ).run(as_dict=True)
        wo_names = [w.name for w in wo_rows]
        inv_by_wo = {}
        if wo_names:
            try:
                for inv in frappe.qb.get_query(
                    "Sales Invoice",
                    fields=["name", "custom_shd_work_order", "docstatus", "currency", "net_total", "grand_total", "outstanding_amount", "modified"],
                    filters=[["custom_shd_work_order", "in", wo_names]],
                    ignore_permissions=False,
                ).run(as_dict=True):
                    inv_by_wo.setdefault(inv.custom_shd_work_order, []).append({
                        "source": source_ref("Sales Invoice", inv.name, None, inv.modified),
                        "invoice": inv.name,
                        "docstatus": int(inv.docstatus or 0),
                        "status_label": {0: "Draft", 1: "Submitted", 2: "Cancelled"}.get(int(inv.docstatus or 0), "Unknown"),
                        "currency": inv.currency,
                        "net_total": str(Decimal(str(inv.net_total or 0))),
                        "grand_total": str(Decimal(str(inv.grand_total or 0))),
                        "outstanding_amount": str(Decimal(str(inv.outstanding_amount or 0))),
                    })
            except frappe.PermissionError:
                pass
        charge_by_wo = {}
        mat_cost_by_wo = {}
        labor_cost_by_wo = {}
        if wo_names:
            for ch in frappe.qb.get_query(
                "SHD Charge",
                fields=["name", "revision", "work_order", "status", "billing_policy", "cost", "rate", "quantity", "sales_invoice"],
                filters=[["work_order", "in", wo_names]],
                ignore_permissions=False,
            ).run(as_dict=True):
                charge_by_wo.setdefault(ch.work_order, []).append({
                    "source": source_ref("SHD Charge", ch.name, ch.revision),
                    "status": ch.status,
                    "billing_policy": ch.billing_policy,
                    "sales_invoice": ch.sales_invoice,
                })
            for mu in frappe.qb.get_query(
                "SHD Material Use",
                fields=["name", "work_order", "quantity", "unit_cost"],
                filters=[["work_order", "in", wo_names]],
                ignore_permissions=False,
            ).run(as_dict=True):
                mat_cost_by_wo[mu.work_order] = mat_cost_by_wo.get(mu.work_order, Decimal(0)) + (
                    Decimal(str(mu.quantity or 0)) * Decimal(str(mu.unit_cost or 0))
                )
            for tl in frappe.qb.get_query(
                "SHD Time Log",
                fields=["name", "work_order", "hours", "cost_rate", "details"],
                filters=[["work_order", "in", wo_names]],
                ignore_permissions=False,
            ).run(as_dict=True):
                entry = labor_cost_by_wo.setdefault(tl.work_order, {"cost": Decimal(0), "missing": 0})
                if (data(tl.details) or {}).get("cost_basis"):
                    entry["cost"] += Decimal(str(tl.hours or 0)) * Decimal(str(tl.cost_rate or 0))
                else:
                    entry["missing"] += 1

        for w in wo_rows:
            invs = inv_by_wo.get(w.name, [])
            if bucket == "SUBMITTED_INVOICE" and not any(i["docstatus"] == 1 for i in invs):
                continue
            if bucket == "DRAFT_OR_CANCELLED" and not any(i["docstatus"] in (0, 2) for i in invs):
                continue
            if bucket == "MISSING_COST" and labor_cost_by_wo.get(w.name, {}).get("missing", 0) == 0:
                continue
            lc = labor_cost_by_wo.get(w.name, {"cost": Decimal(0), "missing": 0})
            rows_out.append({
                "source": source_ref("SHD Work Order", w.name, w.revision),
                "work_order": w.name,
                "customer": w.customer or "",
                "site": w.site or "",
                "scope": w.scope,
                "status": w.status,
                "material_cost": str(mat_cost_by_wo.get(w.name, Decimal(0))),
                "labor_cost": str(lc["cost"]),
                "missing_labor_valuations": lc["missing"],
                "charges": charge_by_wo.get(w.name, []),
                "invoices": invs,
            })

    total_in_bucket = len(rows_out)
    window = rows_out[parsed_offset:parsed_offset + parsed_limit + 1]
    has_more = len(window) > parsed_limit
    return {
        "contract_version": "1.0",
        "observed_at": observed_at,
        "timezone": tz_name,
        "data": {
            "kpi_group": kpi_group,
            "bucket": bucket,
            "snapshot_id": snap_doc.name if snap_doc else None,
            "total_in_bucket": total_in_bucket,
            "items": window[:parsed_limit],
        },
        "page": {"offset": parsed_offset, "limit": parsed_limit, "has_more": has_more},
    }


@frappe.whitelist(methods=["POST"])
def get_user_notifications(filter_read="ALL", rule=None, search=None, offset=0, limit=20):
    """B07: Paginated, live-permission-checked in-app notifications for the authenticated user."""
    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw("Authentication required", frappe.PermissionError)

    parsed_offset, parsed_limit = _parse_pagination(offset, limit)
    tz_name = site_timezone()
    observed_at = datetime.now(UTC).isoformat()

    from smart_helpdesk.alerts import (
        ALERT_RULES,
        fetch_user_notifications,
        get_alert_policy,
        get_recent_alert_runs,
    )

    res = fetch_user_notifications(
        user,
        filter_read=filter_read,
        rule=rule,
        search=search,
        offset=parsed_offset,
        limit=parsed_limit,
    )
    user_roles = roles(user)
    can_monitor = user == "Administrator" or bool(user_roles & {"AIS Service Manager", "AIS Dispatcher"})
    can_view_history = user == "Administrator"
    can_trigger = can_view_history and bool(frappe.conf.get("shd_notification_user"))
    policy = get_alert_policy() if can_monitor else None
    recent_runs = get_recent_alert_runs()[:5] if can_view_history else []

    return {
        "contract_version": "1.0",
        "observed_at": observed_at,
        "timezone": tz_name,
        "data": {
            "user": user,
            "unread_count": res["unread_count"],
            "total_filtered": res["total_filtered"],
            "rules": list(ALERT_RULES),
            "items": res["items"],
            "capabilities": {
                "can_monitor": can_monitor,
                "can_view_alert_run_history": can_view_history,
                "can_trigger_alert_cycle": can_trigger,
            },
            "monitor": {
                "service_user_configured": bool(frappe.conf.get("shd_notification_user")),
                "config_source": policy["config_source"] if policy else None,
                "recent_runs": recent_runs,
            } if can_monitor else None,
        },
        "page": {"offset": parsed_offset, "limit": parsed_limit, "has_more": res["has_more"]},
    }


@frappe.whitelist(methods=["POST"])
def mark_user_notification_read(notification_id=None, mark_all=False):
    """B07: Mark current user's Notification Log row(s) as read without touching source docs."""
    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw("Authentication required", frappe.PermissionError)
    from smart_helpdesk.alerts import mark_user_notifications_read

    mark_all_flag = mark_all in (True, 1, "1", "true", "True")
    out = mark_user_notifications_read(user, notification_id=notification_id, mark_all=mark_all_flag)
    return {
        "contract_version": "1.0",
        "observed_at": datetime.now(UTC).isoformat(),
        "timezone": site_timezone(),
        "data": out,
    }


@frappe.whitelist(methods=["POST"])
def run_alert_monitor(run_now=False):
    """B07: Inspect alert scheduler policy/history or invoke configured service-user cycle."""
    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw("Authentication required", frappe.PermissionError)
    user_roles = roles(user)
    if user != "Administrator" and not (user_roles & {"AIS Service Manager", "AIS Dispatcher"}):
        frappe.throw("Alert monitor requires Service Manager or Dispatcher role", frappe.PermissionError)

    from smart_helpdesk.alerts import get_alert_policy, get_recent_alert_runs

    run_result = None
    if run_now in (True, 1, "1", "true", "True"):
        if user != "Administrator":
            frappe.throw("Manual site-wide alert cycle execution requires Administrator", frappe.PermissionError)
        from smart_helpdesk.tasks import dispatch_due_alerts

        run_result = dispatch_due_alerts()

    policy = get_alert_policy()
    return {
        "contract_version": "1.0",
        "observed_at": datetime.now(UTC).isoformat(),
        "timezone": site_timezone(),
        "data": {
            "policy": policy,
            "service_user_configured": bool(frappe.conf.get("shd_notification_user")),
            "recent_runs": get_recent_alert_runs()[:10] if user == "Administrator" else [],
            "run_result": run_result,
        },
    }
