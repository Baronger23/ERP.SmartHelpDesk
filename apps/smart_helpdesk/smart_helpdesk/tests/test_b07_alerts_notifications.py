"""Automated unit, contract, race-condition, security & browser setup tests for Task B07 (Alerts & Notifications)."""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from unittest.mock import patch

import frappe
from frappe.utils import get_datetime, now_datetime

from smart_helpdesk.alerts import ALERT_RULES, build_dedup_key, run_alert_cycle
from smart_helpdesk.api import execute
from smart_helpdesk.service_queries import (
    get_user_notifications,
    mark_user_notification_read,
    run_alert_monitor,
)
from smart_helpdesk.tasks import dispatch_due_alerts, service_user


def _call(user, command, key=None, **payload):
    prev = frappe.session.user
    frappe.set_user(user)
    try:
        return execute(command, payload, key or frappe.generate_hash(length=20))
    finally:
        frappe.set_user(prev)


def _expect_fail(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except Exception as exc:  # noqa: BLE001
        return f"{type(exc).__name__}: {exc}"
    raise AssertionError(f"Expected failure calling {fn.__name__} with args={args} kwargs={kwargs}")


def _ensure_user(email, first_name, role_names):
    if not frappe.db.exists("User", email):
        frappe.get_doc({
            "doctype": "User",
            "email": email,
            "first_name": first_name,
            "send_welcome_email": 0,
            "roles": [{"role": r} for r in role_names],
        }).insert(ignore_permissions=True)
    else:
        u = frappe.get_doc("User", email)
        u.enabled = 1
        u.user_type = "System User"
        existing_roles = {r.role for r in u.roles}
        for r in role_names:
            if r not in existing_roles:
                u.append("roles", {"role": r})
        u.save(ignore_permissions=True)


def _ensure_grant(user, company, customer, site, resource_type="Service", actions="read,operate"):
    flt = {"user": user, "company": company, "resource_type": resource_type, "status": "Active"}
    if customer:
        flt["customer"] = customer
    if site:
        flt["site"] = site
    if not frappe.db.exists("SHD Access Grant", flt):
        vals = {
            "company": company,
            "user": user,
            "resource_type": resource_type,
            "actions": actions,
        }
        if customer:
            vals["customer"] = customer
        if site:
            vals["site"] = site
        _call("Administrator", "register", record_type="SHD Access Grant", values=vals)


def _setup_b07_fixtures():
    if not frappe.local.site.startswith("shd-test."):
        raise RuntimeError("B07 tests require a dedicated shd-test.* site")

    from smart_helpdesk.install import sync as install_sync
    from smart_helpdesk.tests.test_b05_equipment_pm import _free_tech_slot, _setup_b05_fixtures

    install_sync()
    ctx = _setup_b05_fixtures()
    frappe.set_user("Administrator")

    notifier = "b07.notifier@example.invalid"
    owner_a1 = "b07.owner1@example.invalid"
    owner_a2 = "b07.owner2@example.invalid"
    disp_b = "b07.dispatch.b@example.invalid"

    _ensure_user(notifier, "B07 Notifier Service", ["AIS Dispatcher", "AIS Service Manager"])
    _ensure_user(owner_a1, "B07 Owner One", ["AIS Dispatcher"])
    _ensure_user(owner_a2, "B07 Owner Two", ["AIS Dispatcher"])
    _ensure_user(disp_b, "B07 Dispatcher B", ["AIS Dispatcher"])

    # Dedicated isolated Customer-A site for B07 alerts
    b07_site = frappe.db.get_value("SHD Site", {"company": ctx["company"], "customer": ctx["customer_a"], "title": "B07 Alerts Site A"})
    if not b07_site:
        b07_site = _call("Administrator", "register", record_type="SHD Site", values={
            "company": ctx["company"],
            "customer": ctx["customer_a"],
            "title": "B07 Alerts Site A",
            "address": "B07 Alert Zone",
        })["name"]

    for u in (notifier, owner_a1, owner_a2, ctx["dispatch"], ctx["manager"]):
        _ensure_grant(u, ctx["company"], ctx["customer_a"], b07_site, "Service", "read,operate")
    for u in (notifier, owner_a1, owner_a2):
        _ensure_grant(u, ctx["company"], ctx["customer_a"], b07_site, "Inventory", "read,operate")
    _ensure_grant(ctx["cust_a"], ctx["company"], ctx["customer_a"], b07_site, "Service", "read,operate")
    _ensure_grant(disp_b, ctx["company"], ctx["customer_b"], ctx["site_b"], "Service", "read,operate")

    b07_eq = frappe.db.get_value("SHD Equipment", {"site": b07_site, "equipment_code": "B07-EQ-A1"})
    if not b07_eq:
        b07_eq = _call("Administrator", "register", record_type="SHD Equipment", values={
            "company": ctx["company"],
            "customer": ctx["customer_a"],
            "site": b07_site,
            "equipment_code": "B07-EQ-A1",
            "model": "ACC-R1",
            "serial_number": "SN-B07-A1",
            "criticality": "High",
        })["name"]
    if not frappe.db.exists("SHD Compatibility", {"site": b07_site, "model": "ACC-R1", "item": ctx["part"]}):
        _call("Administrator", "register", record_type="SHD Compatibility", values={
            "company": ctx["company"],
            "customer": ctx["customer_a"],
            "site": b07_site,
            "model": "ACC-R1",
            "item": ctx["part"],
            "evidence": "B07 compatibility",
        })

    # Clean previous synthetic B07 objects + Notification Logs targeting b07 users/site
    frappe.flags.shd_install = True
    try:
        old_reqs = frappe.get_all("SHD Request", filters={"site": b07_site}, pluck="name")
        old_occs = frappe.get_all("SHD PM Occurrence", filters={"site": b07_site}, pluck="name")
        old_finds = frappe.get_all("SHD Finding", filters={"site": b07_site}, pluck="name")
        old_agrs = frappe.get_all("SHD Agreement", filters={"site": b07_site}, pluck="name")
        old_dems = frappe.get_all("SHD Demand", filters={"site": b07_site}, pluck="name")
        old_wos = frappe.get_all("SHD Work Order", filters={"site": b07_site}, pluck="name")
        target_names = old_reqs + old_occs + old_finds + old_agrs + old_dems + old_wos
        if target_names:
            old_notifs = frappe.get_all("Notification Log", filters={"document_name": ["in", target_names]}, pluck="name")
            if old_notifs:
                frappe.db.sql("DELETE FROM `tabNotification Log` WHERE name IN %s", [tuple(old_notifs)])
        for u in (owner_a1, owner_a2, disp_b, notifier):
            frappe.db.sql("DELETE FROM `tabNotification Log` WHERE for_user=%s", (u,))

        for tbl in ("SHD Demand", "SHD Wait Interval", "SHD Finding", "SHD PM Occurrence", "SHD PM Plan",
                    "SHD Work Order", "SHD Work Source", "SHD Request", "SHD Incident", "SHD Entitlement"):
            rows = frappe.get_all(tbl, filters={"site": b07_site}, pluck="name")
            if rows:
                frappe.db.sql(f"DELETE FROM `tab{tbl}` WHERE name IN %s", [tuple(rows)])
        if old_agrs:
            frappe.db.sql("DELETE FROM `tabSHD Agreement` WHERE name IN %s", [tuple(old_agrs)])
        old_evts = frappe.get_all("SHD Event", filters={"site": b07_site}, pluck="name")
        if old_evts:
            frappe.db.sql("DELETE FROM `tabSHD Event` WHERE name IN %s", [tuple(old_evts)])
    finally:
        frappe.flags.shd_install = False

    frappe.db.commit()
    ctx.update({
        "notifier": notifier,
        "owner_a1": owner_a1,
        "owner_a2": owner_a2,
        "disp_b": disp_b,
        "b07_site": b07_site,
        "b07_eq": b07_eq,
        "free_slot": _free_tech_slot,
    })
    return ctx


def run():
    ctx = _setup_b07_fixtures()
    now = now_datetime().replace(minute=0, second=0, microsecond=0)
    scoped = {"company": ctx["company"], "customer": ctx["customer_a"], "site": ctx["b07_site"]}

    # 1. Service Identity & Disabled Configuration Checks
    old_su = frappe.conf.get("shd_notification_user")
    old_due_soon = frappe.conf.get("shd_due_soon_minutes")
    old_exp_days = frappe.conf.get("shd_agreement_expiry_days")
    try:
        frappe.conf.shd_notification_user = None
        off_res = dispatch_due_alerts()
        assert off_res["enabled"] is False
        for bad_user in ("Administrator", "Guest"):
            frappe.conf.shd_notification_user = bad_user
            assert _expect_fail(service_user, "shd_notification_user")

        frappe.conf.shd_notification_user = ctx["notifier"]
        frappe.conf.shd_due_soon_minutes = {"RESPONSE": 60, "RESTORATION": 60, "PM_ORIGINAL": 120, "default": 60}
        frappe.conf.shd_agreement_expiry_days = 15

        # Agreement A: expiring in 10 days (within 15d) with NO Active renewal -> triggers AGREEMENT_EXPIRY!
        ag_exp = _call("Administrator", "register", record_type="SHD Agreement", values={
            **scoped,
            "equipment": ctx["b07_eq"],
            "title": "B07 Expiring Agreement",
            "valid_from": now - timedelta(days=30),
            "valid_until": now + timedelta(days=10),
            "service_type": "Repair",
            "policy": {
                "anchor": "reported_at", "timezone": "Asia/Ho_Chi_Minh", "calendar": "24x7",
                "response_minutes": 60, "restoration_minutes": 240,
                "pause_policy": "No pause", "callback_window_hours": 24,
            },
        })["name"]
        _call("Administrator", "activate", record_type="SHD Agreement", name=ag_exp)

        # Agreement B (Consultation): expiring in 10 days BUT renewed by Active Agreement C -> MUST NOT alert!
        ag_old_cons = _call("Administrator", "register", record_type="SHD Agreement", values={
            **scoped,
            "equipment": ctx["b07_eq"],
            "title": "B07 Renewed Consultation Old",
            "valid_from": now - timedelta(days=30),
            "valid_until": now + timedelta(days=10),
            "service_type": "Consultation",
            "policy": {
                "anchor": "reported_at", "timezone": "Asia/Ho_Chi_Minh", "calendar": "24x7",
                "response_minutes": 60, "restoration_minutes": 240,
                "pause_policy": "No pause", "callback_window_hours": 24,
            },
        })["name"]
        _call("Administrator", "activate", record_type="SHD Agreement", name=ag_old_cons)
        # Note: create a separate equipment or site-level? Note valid_from starts after ag_old_cons for clean renewal!
        ag_new_cons = _call("Administrator", "register", record_type="SHD Agreement", values={
            **scoped,
            "equipment": ctx["b07_eq"],
            "title": "B07 Renewed Consultation New",
            "valid_from": now + timedelta(days=10),
            "valid_until": now + timedelta(days=180),
            "service_type": "Consultation",
            "policy": {
                "anchor": "reported_at", "timezone": "Asia/Ho_Chi_Minh", "calendar": "24x7",
                "response_minutes": 60, "restoration_minutes": 240,
                "pause_policy": "No pause", "callback_window_hours": 24,
            },
        })["name"]
        _call("Administrator", "activate", record_type="SHD Agreement", name=ag_new_cons)

        # Request 1: Not yet due (reported now -> response_due = +60m > +30m? Wait: now + 60m IS <= 60m! Use Consultation with +300m or set anchor -3h ago for others and ag with 300m?
        # Even cleaner: anchor=reported_at; ag_exp expires in 10d and has response_minutes=60, restoration_minutes=240.
        # For req_safe: reported_at = now - 5m -> response_due = now + 55m (wait threshold=60m so 55m <= 60m triggers DUE_SOON!).
        # Set shd_due_soon_minutes RESPONSE to 30m! Then +55m > +30m (SAFE), +20m <= +30m (DUE_SOON)!
        frappe.conf.shd_due_soon_minutes = {"RESPONSE": 30, "RESTORATION": 45, "PM_ORIGINAL": 120, "default": 30}

        # Safe Request: response_due = now + 55m (> 30m), restoration_due = now + 235m (> 45m) -> NO ALERT!
        t_safe = now - timedelta(minutes=5)
        req_safe = _call(ctx["cust_a"], "receive_request", **scoped, equipment=ctx["b07_eq"],
                         subject="B07 Safe Request", reported_at=str(t_safe), received_at=str(t_safe))["name"]
        _call(ctx["dispatch"], "triage", request=req_safe, priority="Medium", reason="Safe", owner=ctx["owner_a1"], agreement=ag_exp)

        # Due Soon Response Request: reported now - 40m -> response_due = now + 20m (<= 30m) -> SLA_RESPONSE DUE_SOON
        t_soon = now - timedelta(minutes=40)
        req_soon = _call(ctx["cust_a"], "receive_request", **scoped, equipment=ctx["b07_eq"],
                         subject="B07 Response Due Soon", reported_at=str(t_soon), received_at=str(t_soon))["name"]
        _call(ctx["dispatch"], "triage", request=req_soon, priority="High", reason="Soon", owner=ctx["owner_a1"], agreement=ag_exp)

        # Overdue Response Request: reported now - 90m -> response_due = now - 30m -> SLA_RESPONSE OVERDUE:0
        t_resp_late = now - timedelta(minutes=90)
        req_resp_late = _call(ctx["cust_a"], "receive_request", **scoped, equipment=ctx["b07_eq"],
                              subject="B07 Response Overdue", reported_at=str(t_resp_late), received_at=str(t_resp_late))["name"]
        _call(ctx["dispatch"], "triage", request=req_resp_late, priority="Urgent", reason="Resp late", owner=ctx["owner_a1"], agreement=ag_exp)

        # Waiting + Overdue Restoration Request: reported now - 6h -> acked on time, Wait active, restoration_due = now - 2h (No pause!)
        t_rest_late = now - timedelta(hours=6)
        req_rest_wait = _call(ctx["cust_a"], "receive_request", **scoped, equipment=ctx["b07_eq"],
                              subject="B07 Waiting Overdue Restoration", reported_at=str(t_rest_late), received_at=str(t_rest_late))["name"]
        _call(ctx["dispatch"], "triage", request=req_rest_wait, priority="Urgent", reason="Rest late", owner=ctx["owner_a1"], agreement=ag_exp)
        _call(ctx["dispatch"], "acknowledge", request=req_rest_wait, response="Ack on time", occurred_at=str(t_rest_late + timedelta(minutes=20)))
        _call(ctx["dispatch"], "wait", request=req_rest_wait, reason="Waiting spare shipment", owner=ctx["owner_a1"], eta=str(now + timedelta(days=2)))

        # Work Order + Demands (for SUPPLY_ETA IC-03 integration test)
        inc_wait = frappe.db.get_value("SHD Request", req_rest_wait, "incident")
        wo_eta = _call(ctx["dispatch"], "create_work_order", origin_kind="INCIDENT", origin=inc_wait, scope_text="B07 ETA WO")["name"]
        dem_exceed = _call(ctx["dispatch"], "create_demand", work_order_id=wo_eta, item=ctx["part"], warehouse=ctx["warehouse"],
                           quantity="2", needed_at=str((now + timedelta(days=2)).date()))["name"]

        # PM Plan & Occurrence: due_original = today - 2d, postponed to today + 5d -> STILL OVERDUE by due_original!
        pm_plan = _call(ctx["dispatch"], "register", record_type="SHD PM Plan", values={
            **scoped,
            "equipment": ctx["b07_eq"],
            "checklist": [{"key": "pressure", "unit": "bar"}],
            "first_due": str((now - timedelta(days=2)).date()),
            "interval_days": 30,
            "service_owner": ctx["owner_a1"],
        })["name"]
        _call(ctx["manager"], "activate", record_type="SHD PM Plan", name=pm_plan)
        pm_occ = _call(ctx["dispatch"], "generate_pm", plan=pm_plan, period_key="0")["name"]
        _call(ctx["dispatch"], "postpone_pm", occurrence=pm_occ, new_due=str((now + timedelta(days=5)).date()), reason="Deferred in test")
        pm_src = frappe.db.get_value("SHD Work Source", {"pm_occurrence": pm_occ})
        pm_wo = frappe.db.get_value("SHD Work Order", {"source": pm_src, "package_key": "PM_MAIN"})
        sp1, ep1 = ctx["free_slot"](ctx["tech1"], now)
        _call(ctx["dispatch"], "assign", work_order_id=pm_wo, technician=ctx["tech1"],
              starts_at=str(sp1), ends_at=str(ep1), required_skill="compressor")
        _call(ctx["tech1"], "start_visit", work_order_id=pm_wo, occurred_at=str(now - timedelta(hours=2)))
        pm_done = _call(ctx["tech1"], "complete_pm", occurrence=pm_occ,
                        observations=[{"key": "pressure", "unit": "bar", "value": 4, "result": "Abnormal"}],
                        findings=[{"description": "B07 Overdue Seal Finding", "severity": "High",
                                   "service_owner": ctx["owner_a1"], "due_at": str(now - timedelta(hours=3))}],
                        occurred_at=str(now - timedelta(hours=1)))
        finding_over = pm_done["findings"][0]

        # Generate Period 1 overdue PM occurrence (first_due = today - 31d? Plan has interval 30, create separate plan for overdue PM!)
        pm_plan2 = _call(ctx["dispatch"], "register", record_type="SHD PM Plan", values={
            **scoped,
            "equipment": ctx["b07_eq"],
            "checklist": [{"key": "pressure", "unit": "bar"}],
            "first_due": str((now - timedelta(days=2)).date()),
            "interval_days": 30,
            "service_owner": ctx["owner_a1"],
        })["name"]
        _call(ctx["manager"], "activate", record_type="SHD PM Plan", name=pm_plan2)
        pm_occ_over = _call(ctx["dispatch"], "generate_pm", plan=pm_plan2, period_key="0")["name"]
        _call(ctx["dispatch"], "postpone_pm", occurrence=pm_occ_over, new_due=str((now + timedelta(days=5)).date()), reason="Deferred still overdue original")

        frappe.db.commit()

        # Mock IC-03 Supply Provider verifying ETA=None skipped & ETA > needed_at alerted!
        mock_eta_state = {"eta": str((now + timedelta(days=6)).date())}

        def mock_ic03(work_order_id):
            if work_order_id != wo_eta:
                return {"contract_version": "1.0", "data": {"demands": []}}
            return {
                "contract_version": "1.0",
                "data": {
                    "demands": [
                        {
                            "source": {"doctype": "SHD Demand", "name": dem_exceed, "revision": 1, "modified": None},
                            "eta": mock_eta_state["eta"],
                            "remaining_to_fulfil_qty": "2",
                        },
                    ]
                },
            }

        # A. Verify fallback when the C03 provider is unavailable.
        with patch("smart_helpdesk.alerts._get_ic03_provider", return_value=None):
            r_no_c03 = run_alert_cycle(ctx["notifier"], now_override=now, rules={"SLA_RESPONSE", "SUPPLY_ETA"})
        assert r_no_c03["c03_eta_status"] == "PENDING_INTEGRATION"
        assert r_no_c03["sent"] > 0

        # With a one-item budget, an already sent alert must not starve the next candidate.
        frappe.db.sql("DELETE FROM `tabNotification Log` WHERE name IN %s", [tuple(r_no_c03["notification_ids"])])
        frappe.db.commit()
        first = run_alert_cycle(ctx["notifier"], now_override=now, rules={"SLA_RESPONSE"}, batch_limit=1)
        second = run_alert_cycle(ctx["notifier"], now_override=now, rules={"SLA_RESPONSE"}, batch_limit=1)
        assert first["sent"] == second["sent"] == 1 and second["deduplicated"] >= 1, (first, second)

        # Clear those test notifications before full 6-rule + concurrency check so counts are exact
        frappe.db.sql("DELETE FROM `tabNotification Log` WHERE name IN %s",
                      [tuple(first["notification_ids"] + second["notification_ids"])])
        frappe.db.commit()

        # B. Test eta=None under IC-03 -> MUST NOT alert SUPPLY_ETA
        mock_eta_state["eta"] = None
        r_eta_null = run_alert_cycle(ctx["notifier"], now_override=now, rules={"SUPPLY_ETA"}, supply_provider=mock_ic03)
        assert r_eta_null["c03_eta_status"] == "INTEGRATED" and r_eta_null["sent"] == 0, r_eta_null

        # Restore ETA exceeding needed_at (+6d > +2d)
        mock_eta_state["eta"] = str((now + timedelta(days=6)).date())

        # C. Concurrent execution of two workers simultaneously on MariaDB -> ZERO duplicate notifications!
        import threading

        site_name = frappe.local.site
        due_soon_copy = dict(frappe.conf.shd_due_soon_minutes)
        exp_days_copy = frappe.conf.shd_agreement_expiry_days
        barrier = threading.Barrier(2)

        def _worker():
            frappe.init(site=site_name, sites_path=".")
            frappe.connect()
            frappe.conf.shd_notification_user = ctx["notifier"]
            frappe.conf.shd_due_soon_minutes = due_soon_copy
            frappe.conf.shd_agreement_expiry_days = exp_days_copy
            try:
                barrier.wait(timeout=15)
                out = run_alert_cycle(ctx["notifier"], now_override=now, supply_provider=mock_ic03)
                frappe.db.commit()
                return out
            finally:
                frappe.destroy()

        with ThreadPoolExecutor(max_workers=2) as pool:
            race_res = [f.result() for f in (pool.submit(_worker), pool.submit(_worker))]

        total_sent_in_race = sum(r["sent"] for r in race_res)
        total_dedup_in_race = sum(r["deduplicated"] for r in race_res)
        assert all(r["status"] == "SUCCESS" and r["errors_count"] == 0 for r in race_res), race_res
        assert total_sent_in_race > 0 and total_dedup_in_race > 0, race_res
        # Both workers processed the same candidates; one inserted each unique dedup_key and the other deduplicated cleanly
        assert total_sent_in_race == total_dedup_in_race, race_res
        unique_sent_count = len({nid for r in race_res for nid in r["notification_ids"]})
        assert unique_sent_count == total_sent_in_race, race_res

        # D. Re-run with same state (idempotency check) -> 0 new sent!
        r_again = run_alert_cycle(ctx["notifier"], now_override=now, supply_provider=mock_ic03)
        assert r_again["sent"] == 0 and r_again["deduplicated"] > 0, r_again

        # Verify all 6 rules exist for owner_a1/scoped users, ZERO for req_safe, ZERO for ag_old_cons, ZERO for disp_b!
        frappe.set_user(ctx["owner_a1"])
        try:
            u_notifs = get_user_notifications(limit=100)["data"]["items"]
        finally:
            frappe.set_user("Administrator")

        rules_seen = {n["rule"] for n in u_notifs}
        assert rules_seen == set(ALERT_RULES), f"Missing rules: {set(ALERT_RULES) - rules_seen}"
        doc_names_seen = {n["source"]["name"] for n in u_notifs if n["source"]}
        assert {req_soon, req_resp_late, req_rest_wait, dem_exceed, pm_occ_over, finding_over, ag_exp}.issubset(doc_names_seen)
        assert req_safe not in doc_names_seen
        assert ag_old_cons not in doc_names_seen

        # Customer B Dispatcher MUST see zero notifications from Customer A!
        frappe.set_user(ctx["disp_b"])
        try:
            b_notifs = get_user_notifications(limit=100)["data"]["items"]
            assert not any((n.get("source") or {}).get("name") in doc_names_seen for n in b_notifs)
        finally:
            frappe.set_user("Administrator")

        # E. Revision bump without due/recipient change MUST NOT duplicate
        frappe.flags.shd_install = True
        try:
            req_doc = frappe.get_doc("SHD Request", req_resp_late)
            req_doc.revision = int(req_doc.revision or 1) + 1
            req_doc.save(ignore_permissions=True)
            frappe.db.commit()
        finally:
            frappe.flags.shd_install = False
        r_rev = run_alert_cycle(ctx["notifier"], now_override=now, rules={"SLA_RESPONSE"})
        assert r_rev["sent"] == 0 and r_rev["deduplicated"] > 0, r_rev

        # F. ETA update to new exceeded date (+7d) triggers new SUPPLY_ETA notification!
        mock_eta_state["eta"] = str((now + timedelta(days=7)).date())
        r_eta_v2 = run_alert_cycle(ctx["notifier"], now_override=now, rules={"SUPPLY_ETA"}, supply_provider=mock_ic03)
        assert r_eta_v2["sent"] >= 1, r_eta_v2

        # G. Owner change + Completion stops reminders; Repeat reminder intervals + max_reminders stop at cap
        # Complete req_soon via acknowledge -> future cycles must never alert SLA_RESPONSE for req_soon
        _call(ctx["dispatch"], "acknowledge", request=req_soon, response="Acked before next run", occurred_at=str(now + timedelta(minutes=1)))
        # Change owner on req_resp_late -> owner_a2 becomes owner; in next overdue cycle (+25h), owner_a2 receives, NOT owner_a1 (for owner field)
        frappe.db.set_value("SHD Request", req_resp_late, "service_owner", ctx["owner_a2"])
        # Acknowledge req_resp_late? Keep open to test OVERDUE:1 at +25h and OVERDUE:2 at +49h, then cap at +75h!
        r_25h = run_alert_cycle(ctx["notifier"], now_override=now + timedelta(hours=25), rules={"SLA_RESPONSE"})
        assert r_25h["sent"] >= 1
        frappe.set_user(ctx["owner_a2"])
        try:
            a2_items = get_user_notifications(rule="SLA_RESPONSE", limit=50)["data"]["items"]
            assert any(i["source"]["name"] == req_resp_late and i["bucket"] == "OVERDUE:1" for i in a2_items)
        finally:
            frappe.set_user("Administrator")

        r_49h = run_alert_cycle(ctx["notifier"], now_override=now + timedelta(hours=49), rules={"SLA_RESPONSE"})
        assert r_49h["sent"] >= 1
        # Max reminders = 3 (buckets 0, 1, 2). At +75h (cycle 3) -> MUST STOP!
        r_75h = run_alert_cycle(ctx["notifier"], now_override=now + timedelta(hours=75), rules={"SLA_RESPONSE"})
        assert r_75h["sent"] == 0, r_75h

        # H. Mark as read MUST NOT modify business docstatus/status/revision!
        req_before = frappe.db.get_value("SHD Request", req_resp_late, ["status", "revision"], as_dict=True)
        frappe.set_user(ctx["owner_a2"])
        try:
            target_nid = get_user_notifications(rule="SLA_RESPONSE", limit=5)["data"]["items"][0]["notification_id"]
            mark_user_notification_read(notification_id=target_nid)
            assert frappe.db.get_value("Notification Log", target_nid, "read") == 1
        finally:
            frappe.set_user("Administrator")
        req_after = frappe.db.get_value("SHD Request", req_resp_late, ["status", "revision"], as_dict=True)
        assert req_before == req_after

        # I. Revoke ALL owner_a1 grants on b07_site -> existing notifications MUST redact source & block links + future runs skip owner_a1!
        for grant_a1 in frappe.get_all(
            "SHD Access Grant",
            filters={"user": ctx["owner_a1"], "site": ctx["b07_site"], "status": "Active"},
            pluck="name",
        ):
            _call("Administrator", "revoke", record_type="SHD Access Grant", name=grant_a1, reason="Access revoked in B07 test")
        frappe.db.commit()

        frappe.set_user(ctx["owner_a1"])
        try:
            revoked_view = get_user_notifications(limit=20)["data"]["items"]
            assert len(revoked_view) > 0
            assert all(i["accessible"] is False and i["access_revoked"] is True and i["link"] is None for i in revoked_view)
            assert all("B07 " not in i["description"] for i in revoked_view)
            assert get_user_notifications(search=req_resp_late)["data"]["items"] == []
            # Also verify direct Notification Log form/doc read is denied by notification_has_permission hook
            sample_nid = revoked_view[0]["notification_id"]
            assert not frappe.has_permission("Notification Log", "read", doc=sample_nid, user=ctx["owner_a1"])
            # Raw Notification Log.title must not leak subject/agreement title
            raw_titles = frappe.get_all("Notification Log", filters={"for_user": ctx["owner_a1"]}, pluck="title")
            assert all("B07 " not in (t or "") and "Expiring" not in (t or "") for t in raw_titles), raw_titles
        finally:
            frappe.set_user("Administrator")

        # Lượt chạy sau khi thu hồi quyền của owner_a1 không gửi mới cho owner_a1 (ở bất kỳ bucket/rule nào)
        a1_count_before = frappe.db.count("Notification Log", {"for_user": ctx["owner_a1"]})
        r_after_revoke = run_alert_cycle(ctx["notifier"], now_override=now + timedelta(hours=25), rules={"PM_DUE"})
        a1_count_after = frappe.db.count("Notification Log", {"for_user": ctx["owner_a1"]})
        assert a1_count_after == a1_count_before and r_after_revoke["skipped_scope"] > 0, (a1_count_before, a1_count_after, r_after_revoke)

        # J. Technical error simulation -> must record PARTIAL_ERROR / retryable_errors, never report SUCCESS silently, then retry succeeds!
        def failing_ic03(work_order_id):
            if work_order_id == wo_eta:
                raise frappe.QueryDeadlockError("Simulated transient DB contention")
            return {"contract_version": "1.0", "data": {"demands": []}}

        mock_eta_state["eta"] = str((now + timedelta(days=8)).date())
        r_err = run_alert_cycle(ctx["notifier"], now_override=now, rules={"SUPPLY_ETA"}, supply_provider=failing_ic03)
        assert r_err["status"] == "PARTIAL_ERROR" and r_err["retryable_errors"] >= 1 and r_err["sent"] == 0, r_err
        # Retry with healthy provider -> succeeds for the new +8d ETA!
        r_retry_ok = run_alert_cycle(ctx["notifier"], now_override=now, rules={"SUPPLY_ETA"}, supply_provider=mock_ic03)
        assert r_retry_ok["status"] == "SUCCESS" and r_retry_ok["sent"] >= 1, r_retry_ok

        frappe.set_user(ctx["manager"])
        try:
            mon = run_alert_monitor(run_now=False)["data"]
            assert mon["service_user_configured"] is True and mon["recent_runs"] == []
            caps = get_user_notifications()["data"]["capabilities"]
            assert caps["can_monitor"] and not caps["can_view_alert_run_history"] and not caps["can_trigger_alert_cycle"]
            try:
                run_alert_monitor(run_now=True)
            except frappe.PermissionError:
                pass
            else:
                raise AssertionError("A scoped Service Manager cannot trigger the site-wide alert cycle")
        finally:
            frappe.set_user("Administrator")
        assert run_alert_monitor()["data"]["recent_runs"]

        # Verify no OutgoingEmailError was produced by type="Alert"
        email_errs = frappe.db.count("Error Log", {"method": ["like", "%send_notification_email%"], "creation": [">=", now - timedelta(minutes=10)]})
        assert email_errs == 0, f"Unexpected OutgoingEmailError logs: {email_errs}"

        frappe.db.commit()
        print("=== ALL B07 ALERTS, DEDUP, CONCURRENCY, PERMISSION & REVOCATION TESTS PASSED ===")
        return {
            "success": True,
            "b07_site": ctx["b07_site"],
            "req_resp_late": req_resp_late,
            "pm_occ_over": pm_occ_over,
            "finding_over": finding_over,
            "ag_exp": ag_exp,
            "race_sent": total_sent_in_race,
            "race_dedup": total_dedup_in_race,
        }
    finally:
        frappe.conf.shd_notification_user = old_su
        frappe.conf.shd_due_soon_minutes = old_due_soon
        frappe.conf.shd_agreement_expiry_days = old_exp_days


def prepare_b07_browser_test():
    """Run B07 suite & ensure Dispatcher + Technician browser credentials see live B07 Notification Logs."""
    if not frappe.local.site.startswith("shd-test."):
        raise RuntimeError("B07 browser setup requires shd-test.* site")
    from frappe.desk.page.setup_wizard.setup_wizard import disable_future_access, enable_setup_wizard_complete
    from frappe.utils.password import update_password

    res = run()
    frappe.set_user("Administrator")
    from smart_helpdesk.tests.acceptance import DISPATCH, MANAGER

    for email, pwd in (
        (DISPATCH, "Dispatch@2026"),
        (MANAGER, "Manager@2026"),
        ("b07.owner1@example.invalid", "Owner1@2026"),
        ("b07.owner2@example.invalid", "Owner2@2026"),
    ):
        u = frappe.get_doc("User", email)
        u.enabled = 1
        u.user_type = "System User"
        u.save(ignore_permissions=True)
        update_password(email, pwd)
    # Give acc.dispatch@example.invalid direct Notifications from an active alert run on b07_site
    notifier = "b07.notifier@example.invalid"
    out = run_alert_cycle(notifier, now_override=now_datetime(), rules={"SLA_RESPONSE", "SLA_RESTORATION", "PM_DUE", "FINDING_DUE", "AGREEMENT_EXPIRY"})
    for app_name in frappe.get_installed_apps():
        enable_setup_wizard_complete(app_name)
    disable_future_access()
    frappe.clear_cache()
    frappe.db.commit()
    info = {
        "site": frappe.local.site,
        "dispatch_user": DISPATCH,
        "owner2_user": "b07.owner2@example.invalid",
        "revoked_user": "b07.owner1@example.invalid",
        "alerts_created_for_browser": out["sent"],
        **res,
    }
    print("B07_BROWSER_READY:", info)
    return info
