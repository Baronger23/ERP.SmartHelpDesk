"""B07 Alert Engine & IC-07 Notification Dispatcher."""
import hashlib
import json
from datetime import UTC, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import frappe
from frappe.desk.doctype.notification_settings.notification_settings import (
    is_notifications_enabled,
)
from frappe.utils import escape_html, get_datetime, getdate, now_datetime

from smart_helpdesk.core import data
from smart_helpdesk.security import grants, permits, resource_type, roles
from smart_helpdesk.sla import (
    active_waits_by_request,
    due_soon_threshold,
    iso_timestamp,
    site_timezone,
    source_ref,
)

ALERT_RULES = (
    "SLA_RESPONSE",
    "SLA_RESTORATION",
    "SUPPLY_ETA",
    "PM_DUE",
    "FINDING_DUE",
    "AGREEMENT_EXPIRY",
)
TERMINAL_REQUEST_STATUSES = ("Closed", "Rejected", "Cancelled", "Duplicate")
OPEN_FINDING_STATUSES = ("Open", "Monitoring", "Repair pending")
ALERT_HISTORY_CACHE_KEY = "shd:b07:alert_run_history"


def _logger():
    return frappe.logger("smart_helpdesk", allow_site=True)


def _get_ic03_provider(override=None):
    if override is not None:
        return override
    try:
        from smart_helpdesk.supply_queries import supply_status
        return supply_status
    except ImportError:
        return None


def get_alert_policy():
    """Read A01/A06/D04 alert configuration from frappe.conf with explicit fallback labeling."""
    raw_policy = frappe.conf.get("shd_alert_policy")
    raw_policy = raw_policy if isinstance(raw_policy, dict) else {}

    def _rule_cfg(rule, defaults):
        custom = raw_policy.get(rule)
        merged = dict(defaults)
        has_custom = isinstance(custom, dict) and bool(custom)
        if isinstance(custom, dict):
            merged.update({k: v for k, v in custom.items() if v is not None})
        return merged, has_custom

    try:
        batch_limit = int(frappe.conf.get("shd_alert_max_per_run") or 100)
    except (TypeError, ValueError):
        batch_limit = 100
    batch_limit = min(max(batch_limit, 1), 500)

    raw_exp_days = frappe.conf.get("shd_agreement_expiry_days")
    has_exp_conf = raw_exp_days is not None
    try:
        exp_days = max(1, int(raw_exp_days)) if has_exp_conf else 30
    except (TypeError, ValueError):
        exp_days = 30
        has_exp_conf = False

    exp_buckets = raw_policy.get("AGREEMENT_EXPIRY", {}).get("buckets_days")
    if isinstance(exp_buckets, (list, tuple)) and exp_buckets:
        buckets_days = sorted({max(1, int(d)) for d in exp_buckets if int(d) <= exp_days}, reverse=True)
    else:
        buckets_days = [d for d in (30, 7, 1) if d <= exp_days] or [exp_days]

    sla_resp_cfg, c1 = _rule_cfg("SLA_RESPONSE", {
        "due_soon_minutes": int(due_soon_threshold("RESPONSE").total_seconds() // 60),
        "overdue_repeat_hours": 24,
        "overdue_max_reminders": 3,
    })
    sla_rest_cfg, c2 = _rule_cfg("SLA_RESTORATION", {
        "due_soon_minutes": int(due_soon_threshold("RESTORATION").total_seconds() // 60),
        "overdue_repeat_hours": 24,
        "overdue_max_reminders": 3,
        "escalate_manager_on_overdue": True,
    })
    eta_cfg, c3 = _rule_cfg("SUPPLY_ETA", {
        "repeat_hours": None,
        "max_reminders": 1,
    })
    pm_cfg, c4 = _rule_cfg("PM_DUE", {
        "due_soon_minutes": int(due_soon_threshold("PM_ORIGINAL").total_seconds() // 60),
        "overdue_repeat_hours": 24,
        "overdue_max_reminders": 3,
    })
    find_cfg, c5 = _rule_cfg("FINDING_DUE", {
        "notify_due_soon": bool(
            isinstance(frappe.conf.get("shd_due_soon_minutes"), dict)
            and frappe.conf.get("shd_due_soon_minutes").get("FINDING")
        ),
        "due_soon_minutes": int(due_soon_threshold("FINDING").total_seconds() // 60),
        "overdue_repeat_hours": 24,
        "overdue_max_reminders": 3,
        "escalate_manager_on_overdue": True,
    })
    agr_cfg, c6 = _rule_cfg("AGREEMENT_EXPIRY", {
        "days": exp_days,
        "buckets_days": buckets_days,
        "roles": ["AIS Service Manager", "AIS Dispatcher"],
    })

    has_site_config = any([
        bool(frappe.conf.get("shd_due_soon_minutes")),
        has_exp_conf,
        bool(frappe.conf.get("shd_alert_max_per_run")),
        c1, c2, c3, c4, c5, c6,
    ])
    return {
        "config_source": "site_config" if has_site_config else "fallback_pending_a01_d04",
        "batch_limit": batch_limit,
        "rules": {
            "SLA_RESPONSE": sla_resp_cfg,
            "SLA_RESTORATION": sla_rest_cfg,
            "SUPPLY_ETA": eta_cfg,
            "PM_DUE": pm_cfg,
            "FINDING_DUE": find_cfg,
            "AGREEMENT_EXPIRY": agr_cfg,
        },
    }


def build_dedup_key(source_doctype, source_name, rule, due_at_key, recipient, bucket):
    """IC-07 dedup key: source.doctype/source.name/rule/due_at/recipient/bucket (no revision)."""
    raw = "|".join([
        str(source_doctype or ""),
        str(source_name or ""),
        str(rule or ""),
        str(due_at_key or ""),
        str(recipient or ""),
        str(bucket or ""),
    ])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _reminder_bucket(level, due_dt, now, repeat_hours, max_reminders):
    """Compute configured reminder bucket; return None when max reminders exceeded."""
    if level in ("DUE_SOON", "ETA_EXCEEDED"):
        return f"{level}:0"
    if level == "OVERDUE":
        try:
            max_rem = max(1, int(max_reminders or 1))
        except (TypeError, ValueError):
            max_rem = 1
        if not repeat_hours or float(repeat_hours) <= 0:
            return "OVERDUE:0"
        elapsed_hours = max(0.0, (now - due_dt).total_seconds() / 3600.0)
        cycle = int(elapsed_hours // float(repeat_hours))
        if cycle >= max_rem:
            return None
        return f"OVERDUE:{cycle}"
    return f"{level}:0"


def _doc_route(doctype, name):
    slug = doctype.lower().replace(" ", "-")
    return f"/desk/{slug}/{name}"


def _active_users_with_roles(role_names):
    if not role_names:
        return []
    user_ids = frappe.get_all(
        "Has Role",
        filters={"role": ["in", list(role_names)], "parenttype": "User"},
        pluck="parent",
    )
    if not user_ids:
        return []
    return frappe.get_all(
        "User",
        filters={"name": ["in", list(set(user_ids))], "enabled": 1},
        pluck="name",
        order_by="name asc",
    )


def _filter_eligible_recipients(doc, candidate_users, stats):
    """Dynamically verify recipient user is active, notifications enabled, and still permits(doc, 'read')."""
    eligible = []
    seen = set()
    for user in candidate_users:
        if not user or user in seen:
            continue
        seen.add(user)
        if user in ("Administrator", "Guest"):
            stats["skipped_inactive"] += 1
            continue
        if not frappe.db.exists("User", {"name": user, "enabled": 1}):
            stats["skipped_inactive"] += 1
            continue
        if not is_notifications_enabled(user):
            stats["skipped_inactive"] += 1
            continue
        if not permits(doc, "read", user=user):
            stats["skipped_scope"] += 1
            continue
        eligible.append(user)
    return eligible


def _scoped_role_recipients(doc, role_names):
    """Find enabled users holding one of role_names whose active grants cover doc."""
    candidates = _active_users_with_roles(role_names)
    out = []
    for u in candidates:
        if u in ("Administrator", "Guest"):
            continue
        if permits(doc, "read", user=u):
            out.append(u)
    return out


def _collect_sla_candidates(now, tz_name, policy, stats):
    """Collect SLA_RESPONSE and SLA_RESTORATION candidates adhering to No Pause."""
    resp_cfg = policy["rules"]["SLA_RESPONSE"]
    rest_cfg = policy["rules"]["SLA_RESTORATION"]
    resp_thresh = timedelta(minutes=max(1, int(resp_cfg["due_soon_minutes"])))
    rest_thresh = timedelta(minutes=max(1, int(rest_cfg["due_soon_minutes"])))

    reqs = frappe.qb.get_query(
        "SHD Request",
        fields=[
            "name", "revision", "company", "customer", "site", "equipment", "incident",
            "status", "subject", "priority", "service_owner",
            "response_due", "acknowledged_at", "restoration_due", "restored_at",
        ],
        filters=[["status", "not in", list(TERMINAL_REQUEST_STATUSES)]],
        order_by="response_due asc, restoration_due asc, name asc",
        ignore_permissions=False,
    ).run(as_dict=True)

    wait_map = active_waits_by_request([r.name for r in reqs], tz_name)

    # Active WO technician map per incident/request for restoration escalation context
    inc_ids = [r.incident for r in reqs if r.incident]
    req_names = [r.name for r in reqs]
    wo_techs_by_inc = {}
    wo_techs_by_req = {}
    src_filters = []
    if inc_ids:
        src_filters.extend(
            frappe.qb.get_query(
                "SHD Work Source",
                fields=["name", "incident", "request"],
                filters=[["incident", "in", list(set(inc_ids))]],
                ignore_permissions=False,
            ).run(as_dict=True)
        )
    if req_names:
        src_filters.extend(
            frappe.qb.get_query(
                "SHD Work Source",
                fields=["name", "incident", "request"],
                filters=[["request", "in", list(set(req_names))]],
                ignore_permissions=False,
            ).run(as_dict=True)
        )
    src_map = {s.name: s for s in src_filters}
    if src_map:
        for wo in frappe.qb.get_query(
            "SHD Work Order",
            fields=["name", "source", "technician", "status"],
            filters=[
                ["source", "in", list(src_map.keys())],
                ["status", "in", ["Assigned", "Accepted", "In progress", "Waiting"]],
            ],
            ignore_permissions=False,
        ).run(as_dict=True):
            if not wo.technician:
                continue
            s = src_map.get(wo.source)
            if s and s.incident:
                wo_techs_by_inc.setdefault(s.incident, set()).add(wo.technician)
            if s and s.request:
                wo_techs_by_req.setdefault(s.request, set()).add(wo.technician)

    candidates = []
    for r in reqs:
        doc = frappe._dict({"doctype": "SHD Request", **r})
        waits = wait_map.get(r.name, [])
        wait_note = ""
        if waits:
            wait_parts = [
                f"{w.get('reason') or 'Đang chờ'} (ETA: {w.get('eta_display') or 'chưa rõ'})"
                for w in waits
            ]
            wait_note = f" | Đang chờ (No pause): {'; '.join(wait_parts)}"

        # 1) SLA_RESPONSE
        if not r.acknowledged_at and r.response_due:
            due_dt = get_datetime(r.response_due)
            level = None
            if now > due_dt:
                level = "OVERDUE"
            elif (due_dt - now) <= resp_thresh:
                level = "DUE_SOON"

            if level:
                bucket = _reminder_bucket(
                    level, due_dt, now,
                    resp_cfg.get("overdue_repeat_hours"),
                    resp_cfg.get("overdue_max_reminders"),
                )
                if bucket:
                    rec_pool = []
                    if r.service_owner:
                        rec_pool.append(r.service_owner)
                    if level == "OVERDUE" or not r.service_owner:
                        rec_pool.extend(_scoped_role_recipients(doc, ["AIS Dispatcher"]))
                    recipients = _filter_eligible_recipients(doc, rec_pool, stats)
                    due_iso = iso_timestamp(r.response_due, tz_name)
                    level_vn = "Quá hạn" if level == "OVERDUE" else "Sắp đến hạn"
                    for u in recipients:
                        candidates.append({
                            "rule": "SLA_RESPONSE",
                            "level": level,
                            "bucket": bucket,
                            "source": source_ref("SHD Request", r.name, r.revision),
                            "doc": doc,
                            "due_at_iso": due_iso,
                            "due_at_key": due_iso,
                            "recipient": u,
                            "title": f"[{level_vn} SLA Phản hồi] {r.name}",
                            "description": (
                                f"Yêu cầu {r.name} ({r.subject or '-'} · {r.priority or 'Medium'}) chưa xác nhận phản hồi. "
                                f"Khách hàng: {r.customer or '-'} | Hạn phản hồi: {due_iso}.{wait_note}"
                            ),
                        })

        # 2) SLA_RESTORATION
        if not r.restored_at and r.restoration_due:
            due_dt = get_datetime(r.restoration_due)
            level = None
            if now > due_dt:
                level = "OVERDUE"
            elif (due_dt - now) <= rest_thresh:
                level = "DUE_SOON"

            if level:
                bucket = _reminder_bucket(
                    level, due_dt, now,
                    rest_cfg.get("overdue_repeat_hours"),
                    rest_cfg.get("overdue_max_reminders"),
                )
                if bucket:
                    rec_pool = []
                    if r.service_owner:
                        rec_pool.append(r.service_owner)
                    if r.incident:
                        rec_pool.extend(sorted(wo_techs_by_inc.get(r.incident, set())))
                    rec_pool.extend(sorted(wo_techs_by_req.get(r.name, set())))
                    if level == "OVERDUE" or not r.service_owner:
                        roles_to_add = ["AIS Dispatcher"]
                        if level == "OVERDUE" and rest_cfg.get("escalate_manager_on_overdue", True):
                            roles_to_add.append("AIS Service Manager")
                        rec_pool.extend(_scoped_role_recipients(doc, roles_to_add))
                    recipients = _filter_eligible_recipients(doc, rec_pool, stats)
                    due_iso = iso_timestamp(r.restoration_due, tz_name)
                    level_vn = "Quá hạn" if level == "OVERDUE" else "Sắp đến hạn"
                    for u in recipients:
                        candidates.append({
                            "rule": "SLA_RESTORATION",
                            "level": level,
                            "bucket": bucket,
                            "source": source_ref("SHD Request", r.name, r.revision),
                            "doc": doc,
                            "due_at_iso": due_iso,
                            "due_at_key": due_iso,
                            "recipient": u,
                            "title": f"[{level_vn} SLA Khôi phục] {r.name}",
                            "description": (
                                f"Yêu cầu {r.name} ({r.subject or '-'} · {r.priority or 'Medium'}) chưa khôi phục thiết bị. "
                                f"Khách hàng: {r.customer or '-'} | Hạn khôi phục: {due_iso}.{wait_note}"
                            ),
                        })
    return candidates


def _collect_pm_candidates(now, tz_name, policy, stats):
    """Collect PM_DUE candidates strictly anchored to due_original (keeping due_adjusted for context)."""
    pm_cfg = policy["rules"]["PM_DUE"]
    pm_thresh = timedelta(minutes=max(1, int(pm_cfg["due_soon_minutes"])))
    today = getdate(now)

    occs = frappe.qb.get_query(
        "SHD PM Occurrence",
        fields=[
            "name", "revision", "company", "customer", "site", "equipment",
            "plan", "period_key", "status", "due_original", "due_adjusted",
        ],
        filters=[["status", "not in", ["Completed", "Cancelled"]]],
        order_by="due_original asc, name asc",
        ignore_permissions=False,
    ).run(as_dict=True)

    plan_owners = {}
    plan_ids = list({o.plan for o in occs if o.plan})
    if plan_ids:
        for p in frappe.qb.get_query(
            "SHD PM Plan",
            fields=["name", "service_owner"],
            filters=[["name", "in", plan_ids]],
            ignore_permissions=False,
        ).run(as_dict=True):
            plan_owners[p.name] = p.service_owner

    occ_techs = {}
    occ_names = [o.name for o in occs]
    if occ_names:
        srcs = frappe.qb.get_query(
            "SHD Work Source",
            fields=["name", "pm_occurrence"],
            filters=[["pm_occurrence", "in", occ_names]],
            ignore_permissions=False,
        ).run(as_dict=True)
        occ_by_src = {s.name: s.pm_occurrence for s in srcs}
        if occ_by_src:
            for wo in frappe.qb.get_query(
                "SHD Work Order",
                fields=["name", "source", "technician", "status"],
                filters=[
                    ["source", "in", list(occ_by_src.keys())],
                    ["status", "in", ["Assigned", "Accepted", "In progress", "Waiting"]],
                ],
                ignore_permissions=False,
            ).run(as_dict=True):
                if wo.technician and occ_by_src.get(wo.source):
                    occ_techs.setdefault(occ_by_src[wo.source], set()).add(wo.technician)

    eq_codes = {}
    eq_ids = list({o.equipment for o in occs if o.equipment})
    if eq_ids:
        for e in frappe.qb.get_query(
            "SHD Equipment",
            fields=["name", "equipment_code"],
            filters=[["name", "in", eq_ids]],
            ignore_permissions=False,
        ).run(as_dict=True):
            eq_codes[e.name] = e.equipment_code

    candidates = []
    for o in occs:
        if not o.due_original:
            continue
        due_d = getdate(o.due_original)
        if due_d < today:
            level = "OVERDUE"
            due_dt = datetime.combine(due_d, time.max)
        elif due_d == today or (datetime.combine(due_d, time.min) - now) <= pm_thresh:
            level = "DUE_SOON"
            due_dt = datetime.combine(due_d, time.min)
        else:
            continue

        bucket = _reminder_bucket(
            level, due_dt, now,
            pm_cfg.get("overdue_repeat_hours"),
            pm_cfg.get("overdue_max_reminders"),
        )
        if not bucket:
            continue

        doc = frappe._dict({"doctype": "SHD PM Occurrence", **o})
        owner = plan_owners.get(o.plan)
        rec_pool = []
        if owner:
            rec_pool.append(owner)
        rec_pool.extend(sorted(occ_techs.get(o.name, set())))
        if level == "OVERDUE" or not owner:
            rec_pool.extend(_scoped_role_recipients(doc, ["AIS Dispatcher"]))
        recipients = _filter_eligible_recipients(doc, rec_pool, stats)
        eq_label = eq_codes.get(o.equipment) or o.equipment or "-"
        adj_note = f" (Hạn điều chỉnh: {o.due_adjusted})" if o.due_adjusted else ""
        level_vn = "Quá hạn" if level == "OVERDUE" else "Tới hạn"
        due_str = str(o.due_original)
        for u in recipients:
            candidates.append({
                "rule": "PM_DUE",
                "level": level,
                "bucket": bucket,
                "source": source_ref("SHD PM Occurrence", o.name, o.revision),
                "doc": doc,
                "due_at_iso": iso_timestamp(o.due_original, tz_name),
                "due_at_key": due_str,
                "recipient": u,
                "title": f"[{level_vn} PM] {o.name} (Kỳ #{o.period_key})",
                "description": (
                    f"Bảo trì định kỳ {o.name} (Thiết bị {eq_label}, Khách {o.customer or '-'}) "
                    f"có hạn gốc {due_str}{adj_note}."
                ),
            })
    return candidates


def _collect_finding_candidates(now, tz_name, policy, stats):
    """Collect FINDING_DUE candidates for unresolved findings past due_at (plus optional DUE_SOON)."""
    find_cfg = policy["rules"]["FINDING_DUE"]
    thresh = timedelta(minutes=max(1, int(find_cfg["due_soon_minutes"])))
    notify_due_soon = bool(find_cfg.get("notify_due_soon"))

    findings = frappe.qb.get_query(
        "SHD Finding",
        fields=[
            "name", "revision", "company", "customer", "site", "equipment",
            "pm_occurrence", "description", "severity", "service_owner", "due_at", "status",
        ],
        filters=[["status", "in", list(OPEN_FINDING_STATUSES)]],
        order_by="due_at asc, name asc",
        ignore_permissions=False,
    ).run(as_dict=True)

    candidates = []
    for f in findings:
        if not f.due_at:
            continue
        due_dt = get_datetime(f.due_at)
        if now > due_dt:
            level = "OVERDUE"
        elif notify_due_soon and (due_dt - now) <= thresh:
            level = "DUE_SOON"
        else:
            continue

        bucket = _reminder_bucket(
            level, due_dt, now,
            find_cfg.get("overdue_repeat_hours"),
            find_cfg.get("overdue_max_reminders"),
        )
        if not bucket:
            continue

        doc = frappe._dict({"doctype": "SHD Finding", **f})
        rec_pool = []
        if f.service_owner:
            rec_pool.append(f.service_owner)
        if level == "OVERDUE" or not f.service_owner:
            roles_to_add = ["AIS Dispatcher"]
            if level == "OVERDUE" and find_cfg.get("escalate_manager_on_overdue", True):
                roles_to_add.append("AIS Service Manager")
            rec_pool.extend(_scoped_role_recipients(doc, roles_to_add))
        recipients = _filter_eligible_recipients(doc, rec_pool, stats)
        due_iso = iso_timestamp(f.due_at, tz_name)
        level_vn = "Quá hạn" if level == "OVERDUE" else "Sắp đến hạn"
        desc_short = (f.description or "").strip()[:120]
        for u in recipients:
            candidates.append({
                "rule": "FINDING_DUE",
                "level": level,
                "bucket": bucket,
                "source": source_ref("SHD Finding", f.name, f.revision),
                "doc": doc,
                "due_at_iso": due_iso,
                "due_at_key": due_iso,
                "recipient": u,
                "title": f"[{level_vn} Finding ({f.severity or 'Medium'})] {f.name}",
                "description": (
                    f"Finding {f.name} trạng thái {f.status} ({desc_short}) "
                    f"có hạn xử lý {due_iso} | Khách: {f.customer or '-'}."
                ),
            })
    return candidates


def _collect_agreement_expiry_candidates(now, tz_name, policy, stats):
    """Collect AGREEMENT_EXPIRY candidates on Active agreements approaching valid_until without an Active successor."""
    agr_cfg = policy["rules"]["AGREEMENT_EXPIRY"]
    exp_days = max(1, int(agr_cfg["days"]))
    buckets_days = sorted({max(1, int(d)) for d in (agr_cfg.get("buckets_days") or [exp_days])}, reverse=True)
    target_roles = agr_cfg.get("roles") or ["AIS Service Manager", "AIS Dispatcher"]

    agreements = frappe.qb.get_query(
        "SHD Agreement",
        fields=[
            "name", "revision", "company", "customer", "site", "equipment",
            "service_type", "title", "status", "valid_from", "valid_until",
        ],
        filters=[["status", "=", "Active"]],
        order_by="valid_until asc, name asc",
        ignore_permissions=False,
    ).run(as_dict=True)

    def _has_active_successor(agr):
        agr_end = get_datetime(agr.valid_until)
        for other in agreements:
            if other.name == agr.name or not other.valid_until:
                continue
            if (other.company, other.customer, other.site, other.service_type) != (
                agr.company, agr.customer, agr.site, agr.service_type
            ):
                continue
            # A site-wide agreement (equipment=None) or matching equipment ending later covers renewal
            if agr.equipment and other.equipment and other.equipment != agr.equipment:
                continue
            if not agr.equipment and other.equipment:
                continue
            if get_datetime(other.valid_until) > agr_end:
                return True
        return False

    candidates = []
    for agr in agreements:
        if not agr.valid_until:
            continue
        valid_until = get_datetime(agr.valid_until)
        if valid_until <= now:
            continue
        remaining = valid_until - now
        if remaining > timedelta(days=exp_days):
            continue
        if _has_active_successor(agr):
            continue

        remaining_days = remaining.total_seconds() / 86400.0
        matched_thresholds = [d for d in buckets_days if remaining_days <= float(d)]
        if not matched_thresholds:
            matched_bucket = f"EXPIRING_{exp_days}D"
        else:
            # Use the tightest crossed milestone (e.g. 7D supersedes 30D once within 7 days)
            matched_bucket = f"EXPIRING_{min(matched_thresholds)}D"

        doc = frappe._dict({"doctype": "SHD Agreement", **agr})
        rec_pool = _scoped_role_recipients(doc, target_roles)
        recipients = _filter_eligible_recipients(doc, rec_pool, stats)
        due_iso = iso_timestamp(agr.valid_until, tz_name)
        days_left = max(1, int(round(remaining_days))) if remaining_days >= 1 else "<1"
        for u in recipients:
            candidates.append({
                "rule": "AGREEMENT_EXPIRY",
                "level": "EXPIRING_SOON",
                "bucket": matched_bucket,
                "source": source_ref("SHD Agreement", agr.name, agr.revision),
                "doc": doc,
                "due_at_iso": due_iso,
                "due_at_key": due_iso,
                "recipient": u,
                "title": f"[Hợp đồng sắp hết hiệu lực] {agr.name}",
                "description": (
                    f"Hợp đồng {agr.name} ({agr.title or '-'} · {agr.service_type}, Khách {agr.customer or '-'}) "
                    f"sẽ hết hiệu lực vào {due_iso} (còn khoảng {days_left} ngày) và chưa có phiên bản gia hạn Active."
                ),
            })
    return candidates


def _collect_supply_eta_candidates(now, tz_name, policy, stats, supply_provider=None):
    """IC-03 / C03 integration hook for SUPPLY_ETA alerts. Never treats eta=None as overdue."""
    provider = _get_ic03_provider(supply_provider)
    if not provider:
        stats["c03_eta_status"] = "PENDING_INTEGRATION"
        return []

    stats["c03_eta_status"] = "INTEGRATED"
    today = getdate(now)

    demands = frappe.qb.get_query(
        "SHD Demand",
        fields=[
            "name", "revision", "company", "customer", "site", "work_order",
            "item", "warehouse", "needed_at", "eta", "status",
        ],
        filters=[["status", "not in", ["Fulfilled", "Cancelled", "Closed short"]]],
        order_by="needed_at asc, name asc",
        ignore_permissions=False,
    ).run(as_dict=True)
    if not demands:
        return []

    wo_names = list({d.work_order for d in demands if d.work_order})
    wos = {}
    if wo_names:
        for wo in frappe.qb.get_query(
            "SHD Work Order",
            fields=["name", "company", "customer", "site", "source", "status"],
            filters=[["name", "in", wo_names], ["status", "not in", ["Closed", "Cancelled"]]],
            ignore_permissions=False,
        ).run(as_dict=True):
            wos[wo.name] = wo

    # Map WO -> Request (service_owner + restoration_due) via SHD Work Source
    src_ids = list({wo.source for wo in wos.values() if wo.source})
    req_by_wo = {}
    if src_ids:
        srcs = frappe.qb.get_query(
            "SHD Work Source",
            fields=["name", "origin_kind", "incident", "request"],
            filters=[["name", "in", src_ids]],
            ignore_permissions=False,
        ).run(as_dict=True)
        src_map = {s.name: s for s in srcs}
        inc_ids = list({s.incident for s in srcs if s.incident})
        req_ids = list({s.request for s in srcs if s.request})
        req_flt = []
        if inc_ids:
            req_flt.append(["incident", "in", inc_ids])
        if req_ids:
            req_flt.append(["name", "in", req_ids])
        reqs_by_inc = {}
        reqs_by_id = {}
        if inc_ids:
            for r in frappe.qb.get_query(
                "SHD Request",
                fields=["name", "incident", "service_owner", "restoration_due"],
                filters=[["incident", "in", inc_ids], ["status", "not in", list(TERMINAL_REQUEST_STATUSES)]],
                ignore_permissions=False,
            ).run(as_dict=True):
                reqs_by_inc.setdefault(r.incident, []).append(r)
        if req_ids:
            for r in frappe.qb.get_query(
                "SHD Request",
                fields=["name", "incident", "service_owner", "restoration_due"],
                filters=[["name", "in", req_ids], ["status", "not in", list(TERMINAL_REQUEST_STATUSES)]],
                ignore_permissions=False,
            ).run(as_dict=True):
                reqs_by_id[r.name] = r
        for wo in wos.values():
            s = src_map.get(wo.source)
            if not s:
                continue
            if s.request and reqs_by_id.get(s.request):
                req_by_wo[wo.name] = reqs_by_id[s.request]
            elif s.incident and reqs_by_inc.get(s.incident):
                req_by_wo[wo.name] = reqs_by_inc[s.incident][0]

    supply_by_wo = {}
    for wo_id in wos:
        try:
            res = provider(work_order_id=wo_id)
            payload = res.get("data", res) if isinstance(res, dict) else {}
            for d_entry in payload.get("demands", []) or []:
                src = d_entry.get("source") or {}
                d_name = src.get("name")
                if d_name:
                    supply_by_wo[(wo_id, d_name)] = d_entry
        except frappe.PermissionError:
            stats["skipped_scope"] += 1
        except Exception as exc:  # noqa: BLE001
            stats["errors"].append({
                "rule": "SUPPLY_ETA",
                "source": wo_id,
                "error_type": type(exc).__name__,
                "retryable": True,
                "message": "IC-03 provider call failed",
            })

    candidates = []
    for d in demands:
        wo = wos.get(d.work_order)
        if not wo:
            continue
        supply_entry = supply_by_wo.get((wo.name, d.name))
        if not supply_entry:
            continue
        raw_eta = supply_entry.get("eta")
        if raw_eta is None or raw_eta == "":
            # Contract Section 8: never treat missing/null ETA as 0 or overdue.
            continue
        rem_str = supply_entry.get("remaining_to_fulfil_qty")
        if rem_str is not None and Decimal(str(rem_str)) <= 0:
            continue

        eta_date = getdate(raw_eta)
        needed_date = getdate(d.needed_at) if d.needed_at else None
        req_info = req_by_wo.get(wo.name)
        req_due_date = getdate(req_info.restoration_due) if (req_info and req_info.restoration_due) else None

        reasons = []
        if needed_date and eta_date > needed_date:
            reasons.append(f"ETA ({eta_date}) vượt ngày cần hàng ({needed_date})")
        if today > eta_date:
            reasons.append(f"Đã quá ngày ETA dự kiến ({eta_date})")
        if req_due_date and eta_date > req_due_date:
            reasons.append(f"ETA vượt hạn khôi phục ca ({req_due_date})")
        if not reasons:
            continue

        # Target date used in dedup key alongside eta so changing eta or target triggers a fresh alert,
        # while editing unrelated demand notes/revision does not duplicate.
        target_marker = str(needed_date or req_due_date or "")
        due_at_key = f"{eta_date}|{target_marker}"

        doc = frappe._dict({"doctype": "SHD Demand", **d})
        wo_doc = frappe._dict({"doctype": "SHD Work Order", **wo})
        rec_pool = []
        if req_info and req_info.service_owner:
            rec_pool.append(req_info.service_owner)
        rec_pool.extend(_scoped_role_recipients(wo_doc, ["AIS Dispatcher"]))
        recipients = _filter_eligible_recipients(doc, rec_pool, stats)
        for u in recipients:
            # Verify recipient can also read the Work Order context
            if not permits(wo_doc, "read", user=u):
                stats["skipped_scope"] += 1
                continue
            candidates.append({
                "rule": "SUPPLY_ETA",
                "level": "ETA_EXCEEDED",
                "bucket": "ETA_EXCEEDED:0",
                "source": source_ref("SHD Demand", d.name, d.revision),
                "doc": doc,
                "due_at_iso": iso_timestamp(str(eta_date), tz_name),
                "due_at_key": due_at_key,
                "recipient": u,
                "title": f"[ETA vật tư vượt hẹn] {d.name}",
                "description": (
                    f"Nhu cầu vật tư {d.name} (WO {wo.name}, Item {d.item}, Kho {d.warehouse}, "
                    f"Còn thiếu: {rem_str if rem_str is not None else 'chưa đối soát'}): {'; '.join(reasons)}."
                ),
                "extra_meta": {"work_order": wo.name, "eta": str(eta_date), "needed_at": str(needed_date or "")},
            })
    return candidates


def _is_candidate_still_valid(cand, now, supply_provider=None):
    """Re-read live DB state right before insert so stale queue items never emit after completion/change."""
    rule = cand["rule"]
    src = cand["source"]
    dt, dn = src["doctype"], src["name"]
    recipient = cand["recipient"]

    if not frappe.db.exists("User", {"name": recipient, "enabled": 1}) or not is_notifications_enabled(recipient):
        return False, "recipient_inactive"

    if dt == "SHD Request":
        row = frappe.db.get_value(
            "SHD Request", dn,
            ["name", "company", "customer", "site", "status", "acknowledged_at", "restored_at",
             "response_due", "restoration_due", "service_owner"],
            as_dict=True,
        )
        if not row or row.status in TERMINAL_REQUEST_STATUSES:
            return False, "source_completed_or_closed"
        live_doc = frappe._dict({"doctype": "SHD Request", **row})
        if not permits(live_doc, "read", user=recipient):
            return False, "recipient_scope_revoked"
        if rule == "SLA_RESPONSE":
            if row.acknowledged_at or not row.response_due:
                return False, "acknowledged"
            if iso_timestamp(row.response_due, site_timezone()) != cand["due_at_iso"]:
                return False, "due_changed"
        elif rule == "SLA_RESTORATION":
            if row.restored_at or not row.restoration_due:
                return False, "restored"
            if iso_timestamp(row.restoration_due, site_timezone()) != cand["due_at_iso"]:
                return False, "due_changed"
        if cand.get("level") == "DUE_SOON" and row.service_owner and recipient != row.service_owner:
            # If DUE_SOON originally targeted old owner who got replaced before emit, drop stale recipient
            dispatchers = set(_scoped_role_recipients(live_doc, ["AIS Dispatcher"]))
            if recipient not in dispatchers:
                return False, "owner_changed"
        return True, None

    if dt == "SHD PM Occurrence":
        row = frappe.db.get_value(
            "SHD PM Occurrence", dn,
            ["name", "company", "customer", "site", "status", "due_original"],
            as_dict=True,
        )
        if not row or row.status in ("Completed", "Cancelled") or str(row.due_original) != cand["due_at_key"]:
            return False, "pm_completed_or_changed"
        if not permits(frappe._dict({"doctype": "SHD PM Occurrence", **row}), "read", user=recipient):
            return False, "recipient_scope_revoked"
        return True, None

    if dt == "SHD Finding":
        row = frappe.db.get_value(
            "SHD Finding", dn,
            ["name", "company", "customer", "site", "status", "due_at", "service_owner"],
            as_dict=True,
        )
        if not row or row.status not in OPEN_FINDING_STATUSES or not row.due_at:
            return False, "finding_resolved"
        if iso_timestamp(row.due_at, site_timezone()) != cand["due_at_iso"]:
            return False, "due_changed"
        live_doc = frappe._dict({"doctype": "SHD Finding", **row})
        if not permits(live_doc, "read", user=recipient):
            return False, "recipient_scope_revoked"
        return True, None

    if dt == "SHD Agreement":
        row = frappe.db.get_value(
            "SHD Agreement", dn,
            ["name", "company", "customer", "site", "status", "valid_until"],
            as_dict=True,
        )
        if not row or row.status != "Active" or not row.valid_until:
            return False, "agreement_inactive"
        if iso_timestamp(row.valid_until, site_timezone()) != cand["due_at_iso"]:
            return False, "valid_until_changed"
        if not permits(frappe._dict({"doctype": "SHD Agreement", **row}), "read", user=recipient):
            return False, "recipient_scope_revoked"
        return True, None

    if dt == "SHD Demand":
        row = frappe.db.get_value(
            "SHD Demand", dn,
            ["name", "company", "customer", "site", "work_order", "status"],
            as_dict=True,
        )
        if not row or row.status in ("Fulfilled", "Cancelled", "Closed short"):
            return False, "demand_closed"
        if not permits(frappe._dict({"doctype": "SHD Demand", **row}), "read", user=recipient):
            return False, "recipient_scope_revoked"
        return True, None

    return True, None


def _emit_candidate(cand, service_identity, now, stats, supply_provider=None):
    """Insert a private Notification Log for one recipient guarded by DB unique dedup constraint."""
    ok, skip_reason = _is_candidate_still_valid(cand, now, supply_provider=supply_provider)
    if not ok:
        if skip_reason == "recipient_scope_revoked":
            stats["skipped_scope"] += 1
        elif skip_reason == "recipient_inactive":
            stats["skipped_inactive"] += 1
        else:
            stats["skipped_stale"] += 1
        return

    src = cand["source"]
    dkey = build_dedup_key(
        src["doctype"], src["name"], cand["rule"],
        cand["due_at_key"], cand["recipient"], cand["bucket"],
    )

    if not frappe.db.has_column("Notification Log", "custom_shd_dedup_key"):
        stats["errors"].append({
            "rule": cand["rule"],
            "source": src["name"],
            "error_type": "SchemaMissing",
            "retryable": False,
            "message": "Notification Log custom_shd_dedup_key missing; run bench migrate",
        })
        return

    # Fast pre-check avoids needless savepoints on already-sent buckets, while DB UNIQUE index guards races.
    if frappe.db.exists("Notification Log", {"custom_shd_dedup_key": dkey}):
        stats["deduplicated"] += 1
        stats["rule_breakdown"].setdefault(cand["rule"], {"sent": 0, "dedup": 0})["dedup"] += 1
        return

    meta_payload = {
        "rule": cand["rule"],
        "level": cand["level"],
        "bucket": cand["bucket"],
        "due_at": cand["due_at_iso"],
        "company": cand["doc"].get("company"),
        "customer": cand["doc"].get("customer"),
        "site": cand["doc"].get("site"),
        "source_revision": src.get("revision"),
        "channel": "IN_APP",
        **(cand.get("extra_meta") or {}),
    }

    notif_type = "Alert" if frappe.db.exists("Notification Type", "Alert") else None
    for attempt in range(3):
        if frappe.db.exists("Notification Log", {"custom_shd_dedup_key": dkey}):
            stats["deduplicated"] += 1
            stats["rule_breakdown"].setdefault(cand["rule"], {"sent": 0, "dedup": 0})["dedup"] += 1
            return
        try:
            doc = frappe.new_doc("Notification Log")
            doc.update({
                "type": notif_type,
                "title": escape_html(cand["title"])[:140],
                "description": f"<p>{escape_html(cand['description'])}</p>",
                "document_type": src["doctype"],
                "document_name": src["name"],
                "source_doctype": src["doctype"],
                "source_name": src["name"],
                "app": "smart_helpdesk",
                "link": _doc_route(src["doctype"], src["name"]),
                "for_user": cand["recipient"],
                "from_user": service_identity,
                "read": 0,
                "custom_shd_dedup_key": dkey,
                "custom_shd_alert_meta": frappe.as_json(meta_payload),
            })
            doc.insert(ignore_permissions=True)
            frappe.db.commit()
            stats["sent"] += 1
            stats["notification_ids"].append(doc.name)
            stats["rule_breakdown"].setdefault(cand["rule"], {"sent": 0, "dedup": 0})["sent"] += 1
            return
        except (frappe.DuplicateEntryError, frappe.UniqueValidationError):
            frappe.db.rollback()
            stats["deduplicated"] += 1
            stats["rule_breakdown"].setdefault(cand["rule"], {"sent": 0, "dedup": 0})["dedup"] += 1
            return
        except (frappe.QueryDeadlockError, frappe.QueryTimeoutError) as exc:
            frappe.db.rollback()
            if attempt == 2:
                stats["errors"].append({
                    "rule": cand["rule"],
                    "source": src["name"],
                    "error_type": type(exc).__name__,
                    "retryable": True,
                    "message": "Concurrent DB contention while writing notification",
                })
        except Exception as exc:  # noqa: BLE001
            frappe.db.rollback()
            stats["errors"].append({
                "rule": cand["rule"],
                "source": src["name"],
                "error_type": type(exc).__name__,
                "retryable": False,
                "message": str(exc)[:200],
            })
            return


def _record_alert_run(summary):
    try:
        raw = frappe.db.get_default(ALERT_HISTORY_CACHE_KEY)
        history = json.loads(raw) if raw else []
        if not isinstance(history, list):
            history = []
        history.insert(0, summary)
        payload = json.dumps(history[:20], default=str)
        frappe.db.set_default(ALERT_HISTORY_CACHE_KEY, payload)
        frappe.db.commit()
    except Exception:  # noqa: BLE001
        try:
            frappe.db.rollback()
        except Exception:  # noqa: BLE001
            pass


def get_recent_alert_runs():
    try:
        raw = frappe.db.get_default(ALERT_HISTORY_CACHE_KEY)
        if not raw:
            return []
        history = json.loads(raw) if isinstance(raw, str) else raw
        return history if isinstance(history, list) else []
    except Exception:  # noqa: BLE001
        return []


def run_alert_cycle(
    service_identity,
    now_override=None,
    rules=None,
    supply_provider=None,
    batch_limit=None,
):
    """Execute one scoped alert evaluation and dispatch pass as service_identity."""
    if not service_identity or service_identity in ("Administrator", "Guest") or not frappe.db.exists(
        "User", {"name": service_identity, "enabled": 1}
    ):
        frappe.throw("Alert dispatcher requires a named, enabled service user with explicit grants")

    run_id = frappe.generate_hash(length=12)
    started_at = datetime.now(UTC).isoformat()
    tz_name = site_timezone()
    now = get_datetime(now_override) if now_override else now_datetime()
    if now.tzinfo:
        now = now.astimezone(ZoneInfo(tz_name)).replace(tzinfo=None)

    policy = get_alert_policy()
    limit = min(max(int(batch_limit or policy["batch_limit"]), 1), 500)
    selected_rules = set(rules) if rules else set(ALERT_RULES)

    stats = {
        "run_id": run_id,
        "started_at": started_at,
        "service_user": service_identity,
        "config_source": policy["config_source"],
        "c03_eta_status": "PENDING_INTEGRATION" if not _get_ic03_provider(supply_provider) else "INTEGRATED",
        "email_channel_status": "DISABLED_SMTP_NOT_CONFIGURED",
        "sent": 0,
        "deduplicated": 0,
        "skipped_scope": 0,
        "skipped_inactive": 0,
        "skipped_stale": 0,
        "notification_ids": [],
        "rule_breakdown": {},
        "errors": [],
    }

    if frappe.db.exists("Email Account", {"enable_outgoing": 1}):
        stats["email_channel_status"] = "SMTP_AVAILABLE_IN_APP_PRIMARY"

    previous_user = frappe.session.user
    try:
        frappe.set_user(service_identity)
        candidates = []
        if "SLA_RESPONSE" in selected_rules or "SLA_RESTORATION" in selected_rules:
            for c in _collect_sla_candidates(now, tz_name, policy, stats):
                if c["rule"] in selected_rules:
                    candidates.append(c)
        if "SUPPLY_ETA" in selected_rules:
            candidates.extend(_collect_supply_eta_candidates(now, tz_name, policy, stats, supply_provider=supply_provider))
        if "PM_DUE" in selected_rules:
            candidates.extend(_collect_pm_candidates(now, tz_name, policy, stats))
        if "FINDING_DUE" in selected_rules:
            candidates.extend(_collect_finding_candidates(now, tz_name, policy, stats))
        if "AGREEMENT_EXPIRY" in selected_rules:
            candidates.extend(_collect_agreement_expiry_candidates(now, tz_name, policy, stats))

        priority_rank = {"OVERDUE": 0, "ETA_EXCEEDED": 1, "DUE_SOON": 2, "EXPIRING_SOON": 3}
        candidates.sort(key=lambda c: (
            priority_rank.get(c["level"], 9),
            c["due_at_iso"] or "",
            c["source"]["doctype"],
            c["source"]["name"],
            c["recipient"],
        ))

        total_candidates = len(candidates)
        stats["processed"] = 0
        stats["total_candidates"] = total_candidates
        stats["catchup_may_remain"] = False

        for cand in candidates:
            if stats["processed"] >= limit:
                stats["catchup_may_remain"] = True
                break
            deduplicated_before = stats["deduplicated"]
            _emit_candidate(cand, service_identity, now, stats, supply_provider=supply_provider)
            if stats["deduplicated"] == deduplicated_before:
                stats["processed"] += 1

        err_count = len(stats["errors"])
        stats["errors_count"] = err_count
        stats["retryable_errors"] = sum(1 for e in stats["errors"] if e.get("retryable"))
        stats["manual_errors"] = sum(1 for e in stats["errors"] if not e.get("retryable"))
        stats["status"] = "PARTIAL_ERROR" if err_count else "SUCCESS"
        stats["finished_at"] = datetime.now(UTC).isoformat()

        safe_log = {k: v for k, v in stats.items() if k != "notification_ids"}
        _logger().info(f"SHD B07 alert cycle {run_id}: {json.dumps(safe_log, default=str)}")
        if err_count:
            frappe.log_error(
                title=f"SHD Alert Cycle {run_id} ({stats['status']})",
                message=json.dumps(safe_log, indent=2, default=str),
            )
        _record_alert_run({
            "run_id": run_id,
            "started_at": stats["started_at"],
            "finished_at": stats["finished_at"],
            "service_user": service_identity,
            "status": stats["status"],
            "config_source": stats["config_source"],
            "c03_eta_status": stats["c03_eta_status"],
            "processed": stats["processed"],
            "total_candidates": total_candidates,
            "catchup_may_remain": stats["catchup_may_remain"],
            "sent": stats["sent"],
            "deduplicated": stats["deduplicated"],
            "skipped_scope": stats["skipped_scope"],
            "skipped_inactive": stats["skipped_inactive"],
            "skipped_stale": stats["skipped_stale"],
            "errors_count": err_count,
            "retryable_errors": stats["retryable_errors"],
            "manual_errors": stats["manual_errors"],
            "rule_breakdown": stats["rule_breakdown"],
        })
        return stats
    finally:
        frappe.set_user(previous_user)


def fetch_user_notifications(user, filter_read="ALL", rule=None, search=None, offset=0, limit=20):
    """Return paginated Notification Log entries for user with live permission re-check on source docs."""
    if not user or user == "Guest" or (frappe.session.user != "Administrator" and user != frappe.session.user):
        frappe.throw("Unauthorized notification access", frappe.PermissionError)
    tz_name = site_timezone()
    parsed_offset = max(0, int(offset or 0))
    parsed_limit = min(100, max(1, int(limit or 20)))

    flt = [["for_user", "=", user]]
    if str(filter_read).upper() == "UNREAD":
        flt.append(["read", "=", 0])
    elif str(filter_read).upper() == "READ":
        flt.append(["read", "=", 1])

    # Query scoped strictly to user's own rows, then redact any record whose live source access was revoked.
    rows = frappe.get_all(
        "Notification Log",
        fields=[
            "name", "type", "title", "description", "document_type", "document_name",
            "source_doctype", "source_name", "app", "link", "read", "creation",
            "custom_shd_alert_meta",
        ],
        filters=flt,
        order_by="creation desc, name desc",
    )

    rule_filter = (rule or "").strip().upper() or None
    q = (search or "").strip().lower() or None

    # Cache live permission checks per (doctype, name) within this request
    perm_cache = {}
    rev_cache = {}

    def _check_source(dt, dn):
        if not dt or not dn:
            return True, None
        key = (dt, dn)
        if key not in perm_cache:
            if not frappe.db.exists(dt, dn):
                perm_cache[key] = False
                rev_cache[key] = None
            else:
                doc = frappe.get_doc(dt, dn)
                if dt.startswith("SHD "):
                    perm_cache[key] = True if user == "Administrator" else permits(doc, "read", user=user)
                else:
                    perm_cache[key] = bool(frappe.has_permission(dt, "read", doc=doc, user=user))
                rev_cache[key] = doc.get("revision") if dt.startswith("SHD ") else None
        return perm_cache[key], rev_cache[key]

    enriched = []
    unread_total = 0
    for row in rows:
        meta = data(row.custom_shd_alert_meta) if row.custom_shd_alert_meta else {}
        if not isinstance(meta, dict):
            meta = {}
        row_rule = meta.get("rule") or "SYSTEM"
        if rule_filter and row_rule != rule_filter:
            continue

        dt = row.document_type or row.source_doctype
        dn = row.document_name or row.source_name
        accessible, live_rev = _check_source(dt, dn)

        if accessible:
            title_text = row.title or ""
            desc_text = frappe.utils.strip_html(row.description or "")
            link = row.link or (_doc_route(dt, dn) if dt and dn else None)
            src_obj = source_ref(dt, dn, live_rev or meta.get("source_revision")) if (dt and dn) else None
            due_disp = meta.get("due_at")
            customer = meta.get("customer") or ""
            site = meta.get("site") or ""
        else:
            # Redact protected record details when access was revoked after notification delivery.
            title_text = f"[{row_rule}] Chứng từ nguồn ngoài phạm vi quyền hiện tại"
            desc_text = "Quyền truy cập hồ sơ nguồn đã thay đổi hoặc bị thu hồi; vui lòng liên hệ quản lý phạm vi."
            link = None
            src_obj = None
            due_disp = None
            customer = ""
            site = ""

        if q and not any(
            q in s for s in (
                title_text.lower(), desc_text.lower(), (dn or "").lower() if accessible else "",
                row_rule.lower(), customer.lower(),
            )
        ):
            continue

        if not row.read:
            unread_total += 1

        enriched.append({
            "notification_id": row.name,
            "rule": row_rule,
            "level": meta.get("level") or ("INFO" if row_rule == "SYSTEM" else "ALERT"),
            "bucket": meta.get("bucket") or "",
            "title": title_text,
            "description": desc_text,
            "read": bool(row.read),
            "created_at": iso_timestamp(row.creation, tz_name),
            "due_at": due_disp,
            "accessible": accessible,
            "access_revoked": not accessible,
            "link": link,
            "source": src_obj,
            "customer": customer,
            "site": site,
        })

    if str(filter_read).upper() != "ALL":
        unread_total = frappe.db.count("Notification Log", {"for_user": user, "read": 0})

    window = enriched[parsed_offset:parsed_offset + parsed_limit + 1]
    has_more = len(window) > parsed_limit
    return {
        "items": window[:parsed_limit],
        "unread_count": unread_total,
        "total_filtered": len(enriched),
        "has_more": has_more,
    }


def mark_user_notifications_read(user, notification_id=None, mark_all=False):
    """Mark only Notification Log.read=1 for user; never mutates business documents."""
    def receipt(marked):
        unread_count = frappe.db.count("Notification Log", {"for_user": user, "read": 0})
        frappe.publish_realtime(
            "shd_notification_read", {"unread_count": unread_count}, user=user, after_commit=True
        )
        return {"marked": marked, "unread_count": unread_count}

    if mark_all:
        frappe.db.set_value(
            "Notification Log",
            {"for_user": user, "read": 0},
            "read",
            1,
            update_modified=False,
        )
        return receipt("ALL")
    if not notification_id:
        frappe.throw("notification_id is required unless mark_all is true")
    owner_user = frappe.db.get_value("Notification Log", notification_id, "for_user")
    if owner_user != user and user != "Administrator":
        frappe.throw("Notification does not belong to current user", frappe.PermissionError)
    frappe.db.set_value(
        "Notification Log",
        {"name": notification_id, "for_user": user},
        "read",
        1,
        update_modified=False,
    )
    return receipt(notification_id)
