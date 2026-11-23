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


def get_sla_queue(status=None, customer=None, site=None, owner=None, priority=None,
                  sla_status=None, search=None, page=1, page_length=20):
    """Scoped, server-paginated service request queue with authoritative SLA tracking."""
    import frappe
    from frappe.utils import get_datetime, now_datetime

    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw("Authentication required", frappe.PermissionError)

    page = max(1, int(page or 1))
    page_length = min(100, max(1, int(page_length or 20)))

    from smart_helpdesk.security import grants, roles
    user_roles = roles(user)
    is_admin = (user == "Administrator" or "AIS Service Manager" in user_roles)

    # Scoping resolution from active grants
    allowed_companies = set()
    allowed_customers = set()
    allowed_sites = set()

    if not is_admin:
        active_grants = [
            g for g in grants(user)
            if g.resource_type in ("All", "Service")
            and (not g.valid_until or get_datetime(g.valid_until) > now_datetime())
            and "read" in {a.strip() for a in (g.actions or "").split(",")}
        ]
        if not active_grants:
            return {
                "items": [], "total_count": 0, "page": page, "page_length": page_length,
                "summary": {"total": 0, "on_track": 0, "due_soon": 0, "overdue_response": 0,
                            "overdue_restoration": 0, "on_wait": 0, "missing_deadline": 0}
            }

        allowed_companies = {g.company for g in active_grants if g.company}
        for g in active_grants:
            if g.customer:
                allowed_customers.add(g.customer)
            if g.site:
                allowed_sites.add(g.site)

    # Base query: all open requests
    filters = [["status", "not in", ["Closed", "Rejected", "Cancelled"]]]

    if not is_admin:
        if allowed_companies:
            filters.append(["company", "in", list(allowed_companies)])
        if allowed_customers:
            if customer:
                if customer not in allowed_customers:
                    return {
                        "items": [], "total_count": 0, "page": page, "page_length": page_length,
                        "summary": {"total": 0, "on_track": 0, "due_soon": 0, "overdue_response": 0,
                                    "overdue_restoration": 0, "on_wait": 0, "missing_deadline": 0}
                    }
                filters.append(["customer", "=", customer])
            else:
                filters.append(["customer", "in", list(allowed_customers)])
        elif customer:
            filters.append(["customer", "=", customer])

        if allowed_sites:
            if site:
                if site not in allowed_sites:
                    return {
                        "items": [], "total_count": 0, "page": page, "page_length": page_length,
                        "summary": {"total": 0, "on_track": 0, "due_soon": 0, "overdue_response": 0,
                                    "overdue_restoration": 0, "on_wait": 0, "missing_deadline": 0}
                    }
                filters.append(["site", "=", site])
            else:
                filters.append(["site", "in", list(allowed_sites)])
        elif site:
            filters.append(["site", "=", site])
    else:
        if customer:
            filters.append(["customer", "=", customer])
        if site:
            filters.append(["site", "=", site])

    if status and status not in ("Closed", "Rejected", "Cancelled"):
        filters.append(["status", "=", status])
    if owner:
        filters.append(["service_owner", "=", owner])
    if priority:
        filters.append(["priority", "=", priority])

    fields = [
        "name", "company", "customer", "site", "equipment", "incident", "status",
        "priority", "service_owner", "subject", "reported_at", "received_at",
        "acknowledged_at", "response_due", "restoration_due", "restored_at",
        "accepted_at", "creation"
    ]
    records = frappe.get_all("SHD Request", filters=filters, fields=fields, order_by="creation desc")

    req_names = [r.name for r in records]
    wait_map = {}
    if req_names:
        intervals = frappe.get_all(
            "SHD Wait Interval",
            filters={"request": ["in", req_names], "status": "Waiting"},
            fields=["request", "reason", "eta", "started_at"],
            order_by="started_at desc"
        )
        for it in intervals:
            if it.request not in wait_map:
                wait_map[it.request] = it

    now = now_datetime()
    # Configuration threshold from A01 when available (site config / system settings); fallback to 60 mins
    configured_threshold = frappe.conf.get("shd_due_soon_minutes") or 60
    DUE_SOON_THRESHOLD = timedelta(minutes=int(configured_threshold))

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
        interval = wait_map.get(r.name)
        wait_reason = interval.reason if interval else None
        current_eta = str(interval.eta) if interval and interval.eta else None
        is_waiting = bool(r.status == "Waiting" or interval is not None)

        resp_due = get_datetime(r.response_due) if r.response_due else None
        rest_due = get_datetime(r.restoration_due) if r.restoration_due else None
        resp_done = get_datetime(r.acknowledged_at) if r.acknowledged_at else None
        rest_done = get_datetime(r.restored_at) if r.restored_at else None

        if not resp_due or not rest_due:
            s_status = "missing_deadline"
            s_label = "Thiếu deadline"
            s_color = "gray"
        elif not resp_done and now > resp_due:
            s_status = "overdue_response"
            s_label = "Quá hạn phản hồi"
            s_color = "red"
        elif not rest_done and now > rest_due:
            s_status = "overdue_restoration"
            s_label = "Quá hạn khôi phục"
            s_color = "red"
        elif is_waiting:
            s_status = "on_wait"
            s_label = "Đang chờ"
            s_color = "yellow"
        elif (not resp_done and (resp_due - now) <= DUE_SOON_THRESHOLD) or \
             (not rest_done and (rest_due - now) <= DUE_SOON_THRESHOLD):
            s_status = "due_soon"
            s_label = "Sắp đến hạn"
            s_color = "orange"
        else:
            s_status = "on_track"
            s_label = "Đang trong hạn"
            s_color = "green"

        summary[s_status] = summary.get(s_status, 0) + 1

        rem_resp = round((resp_due - now).total_seconds() / 60) if resp_due and not resp_done else None
        rem_rest = round((rest_due - now).total_seconds() / 60) if rest_due and not rest_done else None

        item = {
            "request": r.name,
            "incident": r.incident or "",
            "customer": r.customer or "",
            "site": r.site or "",
            "equipment": r.equipment or "",
            "priority": r.priority or "Medium",
            "owner": r.service_owner or "",
            "response_due": str(r.response_due) if r.response_due else "",
            "restoration_due": str(r.restoration_due) if r.restoration_due else "",
            "wait_reason": wait_reason or "",
            "current_eta": current_eta or "",
            "is_waiting": is_waiting,
            "status": r.status,
            "subject": r.subject or "",
            "sla_status": s_status,
            "sla_label": s_label,
            "sla_color": s_color,
            "time_remaining_response_min": rem_resp,
            "time_remaining_restoration_min": rem_rest
        }
        computed.append(item)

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
        "summary": summary
    }

