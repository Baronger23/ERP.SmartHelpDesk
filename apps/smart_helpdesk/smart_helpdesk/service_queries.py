"""Contract IC-06 permission-aware service read queries (owned by Member 2: M02/M04/M08)."""
from datetime import UTC, datetime
import json

import frappe
from frappe.utils import get_datetime, now_datetime

from smart_helpdesk.sla import (
    active_waits_by_request,
    due_soon_threshold,
    iso_timestamp,
    site_timezone,
    source_ref,
)

VALID_KINDS = ("REQUEST", "PM", "FINDING")
ATTENTION_ORDER = {"OVERDUE": 0, "DUE_SOON": 1, "MISSING_DATA": 2, "WAITING": 3}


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
    items = []
    for r in rows:
        pm_owner = plan_owners.get(r.plan) or None
        if owner and pm_owner != owner:
            continue
        due_dt = get_datetime(r.due_original) if r.due_original else None
        attention = _classify_deadline(due_dt, now, pm_threshold, is_waiting=False)
        if not attention:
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
            "_sort_due": due_dt or datetime.max,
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
