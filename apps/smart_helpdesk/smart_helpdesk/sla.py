"""Calendar arithmetic independent of Frappe; all inputs are explicit policy."""
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo


def deadline(anchor, minutes, policy):
    if minutes <= 0:
        raise ValueError("SLA duration must be positive")
    zone = ZoneInfo(policy["timezone"])
    current = datetime.fromisoformat(str(anchor))
    current = current.replace(tzinfo=zone) if current.tzinfo is None else current.astimezone(zone)
    if policy.get("calendar") == "24x7":
        return current + timedelta(minutes=minutes)
    calendar = policy.get("weekly_windows", {})
    holidays = set(policy.get("holidays", []))
    remaining = float(minutes) * 60
    # Bounded search rejects impossible or malformed calendars rather than hanging a worker.
    for _ in range(3660):
        if current.date().isoformat() not in holidays:
            windows = calendar.get(str(current.weekday()), [])
            previous_end = None
            for start, end in sorted(windows):
                begin = datetime.combine(current.date(), time.fromisoformat(start), zone)
                finish = datetime.combine(current.date(), time.fromisoformat(end), zone)
                if finish <= begin or (previous_end and begin < previous_end):
                    raise ValueError("Invalid or overlapping calendar windows")
                previous_end = finish
                cursor = max(current, begin)
                if cursor < finish:
                    seconds = (finish - cursor).total_seconds()
                    if remaining <= seconds:
                        return cursor + timedelta(seconds=remaining)
                    remaining -= seconds
        current = datetime.combine(current.date() + timedelta(days=1), time.min, zone)
    raise ValueError("SLA calendar has insufficient working time")


def validate_policy(policy):
    if policy.get("anchor") not in ("reported_at", "received_at"):
        raise ValueError("Policy must specify reported_at or received_at as anchor")
    if policy.get("pause_policy") != "No pause":
        raise ValueError("P1 supports No pause; waiting is recorded without hiding elapsed SLA")
    for key in ("response_minutes", "restoration_minutes"):
        deadline("2026-01-01 00:00:00", float(policy[key]), policy)


def site_timezone():
    import frappe
    from frappe.utils import get_system_timezone

    return get_system_timezone() or "Asia/Ho_Chi_Minh"


def iso_timestamp(value, tz_name=None):
    if not value:
        return None
    from frappe.utils import get_datetime

    zone = ZoneInfo(tz_name or site_timezone())
    dt = get_datetime(value)
    dt = dt.replace(tzinfo=zone) if dt.tzinfo is None else dt.astimezone(zone)
    return dt.isoformat()


def source_ref(doctype, name, revision=None, modified=None):
    is_shd = doctype.startswith("SHD ")
    return {
        "doctype": doctype,
        "name": name,
        "revision": int(revision or 1) if is_shd else None,
        "modified": None if is_shd else (str(modified) if modified else None),
    }


def due_soon_threshold(due_kind=None):
    """Read A01 threshold configuration when available (scalar or per-kind map); fallback 60 mins."""
    import frappe

    raw = frappe.conf.get("shd_due_soon_minutes")
    if isinstance(raw, dict):
        minutes = raw.get(due_kind) or raw.get("default") or 60
    else:
        minutes = raw or 60
    return timedelta(minutes=max(1, int(minutes)))


def serialize_wait_interval(interval, timezone_name):
    return {
        "source": source_ref("SHD Wait Interval", interval.name, interval.revision),
        "reason": interval.reason or "",
        "owner": interval.service_owner or "",
        "eta": iso_timestamp(interval.eta, timezone_name),
        "eta_display": str(interval.eta) if interval.eta else "",
        "started_at": iso_timestamp(interval.started_at, timezone_name),
    }


def active_waits_by_request(req_names, tz_name=None):
    """Return all active SHD Wait Intervals per request without merging multiple waits into one fake ETA."""
    import frappe

    wait_map = {}
    if not req_names:
        return wait_map
    tz = tz_name or site_timezone()
    intervals = frappe.qb.get_query(
        "SHD Wait Interval",
        fields=["name", "revision", "request", "reason", "service_owner", "eta", "started_at"],
        filters=[["request", "in", req_names], ["status", "=", "Waiting"]],
        order_by="started_at asc, name asc",
        ignore_permissions=False,
    ).run(as_dict=True)
    for it in intervals:
        wait_map.setdefault(it.request, []).append(serialize_wait_interval(it, tz))
    return wait_map


def _empty_queue_response(page, page_length, tz_name):
    return {
        "items": [],
        "total_count": 0,
        "page": page,
        "page_length": page_length,
        "timezone": tz_name,
        "summary": {
            "total": 0,
            "on_track": 0,
            "due_soon": 0,
            "overdue_response": 0,
            "overdue_restoration": 0,
            "on_wait": 0,
            "missing_deadline": 0,
        },
    }


def get_sla_queue(status=None, customer=None, site=None, owner=None, priority=None,
                  sla_status=None, search=None, page=1, page_length=20, sort_order="sla"):
    """Scoped, server-paginated service request queue with authoritative SLA tracking."""
    import frappe
    from frappe.utils import get_datetime, now_datetime

    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw("Authentication required", frappe.PermissionError)

    if sort_order not in ("sla", "newest"):
        frappe.throw("Unsupported queue sort order")

    page = max(1, int(page or 1))
    page_length = min(100, max(1, int(page_length or 20)))
    tz_name = site_timezone()

    from smart_helpdesk.security import grants

    # Base query: all open requests
    filters = [["status", "not in", ["Closed", "Rejected", "Cancelled", "Duplicate"]]]

    if user != "Administrator":
        active_grants = [
            g for g in grants(user)
            if g.resource_type in ("All", "Service")
            and (not g.valid_until or get_datetime(g.valid_until) > now_datetime())
            and "read" in {a.strip() for a in (g.actions or "").split(",")}
        ]
        if not active_grants:
            return _empty_queue_response(page, page_length, tz_name)

        allowed_customers = {g.customer for g in active_grants if g.customer}
        allowed_sites = {g.site for g in active_grants if g.site}
        # Only reject if ALL grants for this user are restricted to specific customers/sites
        all_customer_scoped = all(bool(g.customer) for g in active_grants)
        all_site_scoped = all(bool(g.site) for g in active_grants)

        if customer and all_customer_scoped and customer not in allowed_customers:
            return _empty_queue_response(page, page_length, tz_name)
        if site and all_site_scoped and site not in allowed_sites:
            return _empty_queue_response(page, page_length, tz_name)

    if customer:
        filters.append(["customer", "=", customer])
    if site:
        filters.append(["site", "=", site])
    if status and status not in ("Closed", "Rejected", "Cancelled", "Duplicate"):
        filters.append(["status", "=", status])
    if owner:
        filters.append(["service_owner", "=", owner])
    if priority:
        filters.append(["priority", "=", priority])

    fields = [
        "name", "revision", "company", "customer", "site", "equipment", "incident", "status",
        "priority", "service_owner", "subject", "reported_at", "received_at",
        "acknowledged_at", "response_due", "restoration_due", "restored_at",
        "accepted_at", "creation"
    ]
    records = frappe.qb.get_query(
        "SHD Request",
        fields=fields,
        filters=filters,
        order_by="creation desc, name asc",
        ignore_permissions=False,
    ).run(as_dict=True)

    req_names = [r.name for r in records]
    wait_map = active_waits_by_request(req_names, tz_name)

    now = now_datetime()
    resp_threshold = due_soon_threshold("RESPONSE")
    rest_threshold = due_soon_threshold("RESTORATION")

    urgency_rank = {
        "overdue_response": 0,
        "overdue_restoration": 1,
        "due_soon": 2,
        "missing_deadline": 3,
        "on_wait": 4,
        "on_track": 5,
    }

    computed = []
    summary = {
        "total": len(records),
        "on_track": 0,
        "due_soon": 0,
        "overdue_response": 0,
        "overdue_restoration": 0,
        "on_wait": 0,
        "missing_deadline": 0
    }

    for r in records:
        waits = wait_map.get(r.name, [])
        is_waiting = bool(r.status == "Waiting" or waits)
        if len(waits) == 1:
            wait_reason = waits[0]["reason"]
            current_eta = waits[0]["eta_display"]
        elif len(waits) > 1:
            wait_reason = " | ".join(w["reason"] for w in waits if w["reason"])
            current_eta = " | ".join(w["eta_display"] or "Chưa chốt ETA" for w in waits)
        else:
            wait_reason = ""
            current_eta = ""

        resp_due = get_datetime(r.response_due) if r.response_due else None
        rest_due = get_datetime(r.restoration_due) if r.restoration_due else None
        resp_done = get_datetime(r.acknowledged_at) if r.acknowledged_at else None
        rest_done = get_datetime(r.restored_at) if r.restored_at else None

        # Evaluate unfinished obligations in urgency order so missing one due date never hides an overdue breach.
        if not resp_done and resp_due and now > resp_due:
            s_status, s_label, s_color = "overdue_response", "Quá hạn phản hồi", "red"
        elif not rest_done and rest_due and now > rest_due:
            s_status, s_label, s_color = "overdue_restoration", "Quá hạn khôi phục", "red"
        elif (not resp_done and resp_due and (resp_due - now) <= resp_threshold) or \
             (not rest_done and rest_due and (rest_due - now) <= rest_threshold):
            s_status, s_label, s_color = "due_soon", "Sắp đến hạn", "orange"
        elif (not resp_done and not resp_due) or (not rest_done and not rest_due):
            s_status, s_label, s_color = "missing_deadline", "Thiếu deadline", "gray"
        elif is_waiting:
            s_status, s_label, s_color = "on_wait", "Đang chờ", "yellow"
        else:
            s_status, s_label, s_color = "on_track", "Đang trong hạn", "green"

        summary[s_status] = summary.get(s_status, 0) + 1

        rem_resp = round((resp_due - now).total_seconds() / 60) if resp_due and not resp_done else None
        rem_rest = round((rest_due - now).total_seconds() / 60) if rest_due and not rest_done else None
        active_dues = [d for d, done in ((resp_due, resp_done), (rest_due, rest_done)) if d and not done]
        earliest_due = min(active_dues) if active_dues else datetime.max

        item = {
            "source": source_ref("SHD Request", r.name, r.revision),
            "request": r.name,
            "incident": r.incident or "",
            "customer": r.customer or "",
            "site": r.site or "",
            "equipment": r.equipment or "",
            "priority": r.priority or "Medium",
            "owner": r.service_owner or "",
            "response_due": str(r.response_due) if r.response_due else "",
            "restoration_due": str(r.restoration_due) if r.restoration_due else "",
            "response_due_iso": iso_timestamp(r.response_due, tz_name),
            "restoration_due_iso": iso_timestamp(r.restoration_due, tz_name),
            "wait_reason": wait_reason,
            "current_eta": current_eta,
            "waits": waits,
            "is_waiting": is_waiting,
            "status": r.status,
            "subject": r.subject or "",
            "created_at": iso_timestamp(r.creation, tz_name),
            "sla_status": s_status,
            "sla_label": s_label,
            "sla_color": s_color,
            "time_remaining_response_min": rem_resp,
            "time_remaining_restoration_min": rem_rest,
            "_sort_key": (urgency_rank[s_status], earliest_due, r.name),
        }
        computed.append(item)

    if sort_order == "sla":
        computed.sort(key=lambda row: row["_sort_key"])
    # For newest, retain the scoped query's creation DESC/name ASC order.
    # Both modes operate before filtering/pagination and preserve SLA facts.
    for item in computed:
        item.pop("_sort_key")

    filtered = computed
    if sla_status:
        filtered = [item for item in filtered if item["sla_status"] == sla_status]

    if search:
        q = str(search).lower().strip()
        filtered = [
            item for item in filtered
            if q in item["request"].lower()
            or q in item["subject"].lower()
            or q in item["incident"].lower()
            or q in item["equipment"].lower()
            or q in item["customer"].lower()
            or q in item["site"].lower()
            or q in item["owner"].lower()
        ]

    total_count = len(filtered)
    start_idx = (page - 1) * page_length
    end_idx = start_idx + page_length
    items = filtered[start_idx:end_idx]

    return {
        "items": items,
        "total_count": total_count,
        "page": page,
        "page_length": page_length,
        "timezone": tz_name,
        "summary": summary
    }
