"""Opt-in scheduler jobs run as explicitly configured, scoped service identities."""
from datetime import timedelta

import frappe
from frappe.utils import cint, getdate

from smart_helpdesk.api import execute


def service_user(setting):
    user = frappe.conf.get(setting)
    if not user:
        return None
    if user in ("Administrator", "Guest") or not frappe.db.exists("User", {"name": user, "enabled": 1}):
        frappe.throw("Scheduler requires a named, enabled service user with explicit grants")
    return user


def automation_status():
    """Configuration only; this does not claim that a worker has executed a job."""
    return {
        "pm_configured": bool(frappe.conf.get("shd_scheduler_user")),
        "pm_starts_on": frappe.conf.get("shd_pm_start_date"),
        "pm_horizon_days": min(max(cint(frappe.conf.get("shd_pm_horizon_days")), 0), 31),
        "reports_configured": bool(frappe.conf.get("shd_report_user")),
        "reports_starts_on": frappe.conf.get("shd_report_start_date"),
    }


def pm_periods(first_due, interval, today, starts_on=None, horizon_days=0):
    """Bounded, forward-only activation; legacy configuration keeps its catch-up semantics."""
    interval = int(interval or 0)
    if interval <= 0 or starts_on and getdate(today) < getdate(starts_on):
        return range(0)
    first, today = getdate(first_due), getdate(today)
    earliest = max(0, ((getdate(starts_on) - first).days + interval - 1) // interval) if starts_on else 0
    latest = (today + timedelta(days=min(max(cint(horizon_days), 0), 31)) - first).days // interval
    return range(earliest, max(earliest, latest + 1))


def generate_due_pm(dry_run=False):
    user = service_user("shd_scheduler_user")
    if not user:
        return {"enabled": False, "created": 0}
    try:
        max_per_run = int(frappe.conf.get("shd_pm_max_per_run") or 50)
    except (TypeError, ValueError):
        max_per_run = 50
    max_per_run = min(max(max_per_run, 1), 200)
    original = frappe.session.user
    count = 0
    planned = []
    dry_run = bool(cint(dry_run))
    try:
        frappe.set_user(user)
        # get_list applies the same row permissions as Desk; no administrator-wide scan.
        plans = frappe.get_list(
            "SHD PM Plan",
            filters={"status": "Active"},
            fields=["name", "revision", "equipment", "first_due", "interval_days"],
            order_by="first_due asc, name asc",
            limit_page_length=0,
        )
        for plan in plans:
            interval = int(plan.interval_days or 0)
            if interval <= 0:
                continue
            if plan.equipment and not frappe.get_list(
                "SHD Equipment", filters={"name": plan.equipment, "status": "Active"}, limit_page_length=1
            ):
                continue
            existing = set(frappe.get_list(
                "SHD PM Occurrence",
                filters={"plan": plan.name, "plan_version": plan.revision},
                pluck="period_key",
                limit_page_length=0,
            ))
            for ordinal in pm_periods(plan.first_due, interval, getdate(),
                                     frappe.conf.get("shd_pm_start_date"),
                                     frappe.conf.get("shd_pm_horizon_days")):
                if str(ordinal) in existing:
                    continue
                planned.append({"plan": plan.name, "period_key": str(ordinal)})
                if not dry_run:
                    execute("generate_pm", {"plan": plan.name, "period_key": str(ordinal)},
                            f"scheduled-pm:{plan.name}:{plan.revision}:{ordinal}")
                count += 1
                if count >= max_per_run:
                    return {"enabled": True, "created": 0 if dry_run else count, "dry_run": dry_run,
                            "planned": planned, "catchup_may_remain": True, "service_user": user}
        return {"enabled": True, "created": 0 if dry_run else count, "dry_run": dry_run,
                "planned": planned, "catchup_may_remain": False, "service_user": user}
    finally:
        frappe.set_user(original)


def build_daily_reports(dry_run=False):
    user = service_user("shd_report_user")
    if not user:
        return {"enabled": False, "snapshots": 0}
    lookback = int(frappe.conf.get("shd_report_lookback_days") or 0)
    if not 1 <= lookback <= 31:
        frappe.throw("Set an explicit report revision lookback between 1 and 31 days")
    original = frappe.session.user
    count = 0
    planned = []
    dry_run = bool(cint(dry_run))
    try:
        frappe.set_user(user)
        sites = frappe.get_list("SHD Site", filters={"status": "Active"}, fields=["name", "company", "customer"], limit_page_length=0)
        for site in sites:
            for days in range(1, lookback + 1):
                if frappe.conf.get("shd_report_start_date") and getdate() - timedelta(days=days) < getdate(frappe.conf.shd_report_start_date):
                    continue
                start = str(getdate() - timedelta(days=days)) + " 00:00:00"
                end = str(getdate() - timedelta(days=days - 1)) + " 00:00:00"
                planned.append({"site": site.name, "period_start": start, "period_end": end})
                if not dry_run:
                    execute("snapshot_kpis", {"company": site.company, "customer": site.customer, "site": site.name,
                        "period_start": start, "period_end": end, "auto_revision": True},
                        f"daily-report:{site.name}:{getdate()}:{days}")
                count += 1
        return {"enabled": True, "snapshots": 0 if dry_run else count, "dry_run": dry_run, "planned": planned}
    finally:
        frappe.set_user(original)


def dispatch_due_alerts():
    user = service_user("shd_notification_user")
    if not user:
        return {"enabled": False, "sent": 0, "reason": "shd_notification_user not configured"}
    from smart_helpdesk.alerts import run_alert_cycle

    return {"enabled": True, **run_alert_cycle(service_identity=user)}
