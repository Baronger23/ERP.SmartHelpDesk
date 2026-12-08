"""Automated KPI reconciliation, revision, permission & browser setup tests for Task B06 (M08)."""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from threading import Barrier

import frappe
from frappe.utils import get_datetime, now_datetime

from smart_helpdesk.api import execute
from smart_helpdesk.service_queries import get_kpi_dashboard, get_kpi_drilldown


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


def _assert_auto_revision_race(ctx, period_start):
    test_site = frappe.local.site
    barrier = Barrier(2)
    payload = {
        "company": ctx["company"], "customer": ctx["customer_a"], "site": ctx["b06_site"],
        "period_start": str(period_start), "period_end": str(period_start + timedelta(days=1)),
        "auto_revision": True,
    }

    def worker(user):
        frappe.init(site=test_site, sites_path=".")
        frappe.connect()
        try:
            barrier.wait(timeout=15)
            key = frappe.generate_hash(length=20)
            try:
                receipt = _call(user, "snapshot_kpis", key=key, **payload)
            except frappe.ValidationError as exc:
                if "CONCURRENCY_CONFLICT" not in str(exc):
                    raise
                frappe.db.rollback()
                receipt = _call(user, "snapshot_kpis", key=key, **payload)
            frappe.db.commit()
            return receipt["name"]
        finally:
            frappe.destroy()

    frappe.db.commit()
    with ThreadPoolExecutor(max_workers=2) as pool:
        names = list(pool.map(worker, (ctx["accounting"], ctx["manager"])))
    rows = frappe.get_all("SHD KPI Snapshot", filters={"name": ["in", names]}, fields=["name", "supersedes"])
    assert len(rows) == 2
    assert sum(row.supersedes in names for row in rows) == 1, rows
    return [{"name": row.name, "supersedes": row.supersedes} for row in rows]


def _setup_b06_fixtures():
    if not frappe.local.site.startswith("shd-test."):
        raise RuntimeError("B06 tests require a dedicated shd-test.* site")

    from smart_helpdesk.tests.acceptance import ACCOUNTING, SELLING
    from smart_helpdesk.tests.test_b04_technician_flow import _ensure_bin_stock
    from smart_helpdesk.tests.test_b05_equipment_pm import _free_tech_slot, _setup_b05_fixtures

    ctx = _setup_b05_fixtures()
    frappe.set_user("Administrator")
    _ensure_bin_stock(ctx["part"], ctx["warehouse"], ctx["company"], min_qty=8)

    # Scoped Customer-A-only Accountant (has Finance + Service for Customer A ONLY, NO Customer B)
    acct_a = "b06.accountant.a@example.invalid"
    if not frappe.db.exists("User", acct_a):
        doc = frappe.get_doc({
            "doctype": "User",
            "email": acct_a,
            "first_name": "B06 Accountant A",
            "send_welcome_email": 0,
            "roles": [{"role": "AIS Billing Accountant"}, {"role": "Accounts User"}],
        }).insert(ignore_permissions=True)
    for res_type in ("Service", "Finance"):
        if not frappe.db.exists("SHD Access Grant", {"user": acct_a, "customer": ctx["customer_a"], "resource_type": res_type, "status": "Active"}):
            _call("Administrator", "register", record_type="SHD Access Grant", values={
                "company": ctx["company"],
                "customer": ctx["customer_a"],
                "site": ctx["site_a"],
                "user": acct_a,
                "resource_type": res_type,
                "actions": "read,operate",
            })

    # Isolate B06 cohort in a clean dedicated historical window [now-50d, now-40d) using a dedicated B06 Site + Customer A
    b06_site = frappe.db.get_value("SHD Site", {"company": ctx["company"], "customer": ctx["customer_a"], "title": "B06 KPI Site A"})
    if not b06_site:
        b06_site = _call("Administrator", "register", record_type="SHD Site", values={
            "company": ctx["company"],
            "customer": ctx["customer_a"],
            "title": "B06 KPI Site A",
            "address": "B06 KPI Isolated Zone",
        })["name"]
    # Also grant acct_a access to b06_site
    for res_type in ("Service", "Finance"):
        if not frappe.db.exists("SHD Access Grant", {"user": acct_a, "site": b06_site, "resource_type": res_type, "status": "Active"}):
            _call("Administrator", "register", record_type="SHD Access Grant", values={
                "company": ctx["company"],
                "customer": ctx["customer_a"],
                "site": b06_site,
                "user": acct_a,
                "resource_type": res_type,
                "actions": "read,operate",
            })
    # Ensure Access Grant + Contact Authority on b06_site for CUST_A
    for res_type in ("Service", "Finance"):
        if not frappe.db.exists("SHD Access Grant", {"user": ctx["cust_a"], "site": b06_site, "resource_type": res_type, "status": "Active"}):
            _call("Administrator", "register", record_type="SHD Access Grant", values={
                "company": ctx["company"],
                "customer": ctx["customer_a"],
                "site": b06_site,
                "user": ctx["cust_a"],
                "resource_type": res_type,
                "actions": "read,operate",
            })
    for auth_kind in ("Accept", "Approve Cost"):
        if not frappe.db.exists("SHD Contact Authority", {"user": ctx["cust_a"], "site": b06_site, "authority": auth_kind, "status": "Active"}):
            _call("Administrator", "register", record_type="SHD Contact Authority", values={
                "company": ctx["company"],
                "customer": ctx["customer_a"],
                "site": b06_site,
                "user": ctx["cust_a"],
                "authority": auth_kind,
                "amount_limit": 1000000,
                "valid_from": ctx["now"] - timedelta(days=90),
                "valid_until": ctx["future"],
            })

    # Dedicated Equipment on b06_site
    b06_eq = frappe.db.get_value("SHD Equipment", {"site": b06_site, "equipment_code": "B06-EQ-A1"})
    if not b06_eq:
        b06_eq = _call("Administrator", "register", record_type="SHD Equipment", values={
            "company": ctx["company"],
            "customer": ctx["customer_a"],
            "site": b06_site,
            "equipment_code": "B06-EQ-A1",
            "model": "ACC-R1",
            "serial_number": "SN-B06-A1",
            "criticality": "High",
        })["name"]
    if not frappe.db.exists("SHD Compatibility", {"site": b06_site, "model": "ACC-R1", "item": ctx["part"]}):
        _call("Administrator", "register", record_type="SHD Compatibility", values={
            "company": ctx["company"],
            "customer": ctx["customer_a"],
            "site": b06_site,
            "model": "ACC-R1",
            "item": ctx["part"],
            "evidence": "B06 KPI fixture compatibility",
        })

    # Clean up prior synthetic B06 data on b06_site across reruns using a fresh customer-site sub-window
    # Shift window slightly per unique test cohort or reuse clean B06 site by cancelling prior drafts/requests?
    # Even cleaner: each run picks an explicit untouched 10-day window OR cleans B06 site test records under install flag
    frappe.flags.shd_install = True
    try:
        for tbl in ("SHD KPI Snapshot", "SHD Charge", "SHD Material Use", "SHD Time Log", "SHD Visit",
                    "SHD Wait Interval", "SHD Finding", "SHD PM Occurrence", "SHD PM Plan",
                    "SHD Work Order", "SHD Work Source", "SHD Request", "SHD Incident", "SHD Entitlement", "SHD Agreement"):
            if tbl == "SHD Agreement":
                rows = frappe.get_all(tbl, filters={"site": b06_site, "status": "Active"}, pluck="name")
                if rows:
                    frappe.db.sql("UPDATE `tabSHD Agreement` SET status='Revoked' WHERE name IN %s", [tuple(rows)])
            else:
                rows = frappe.get_all(tbl, filters={"site": b06_site}, pluck="name")
                if rows:
                    frappe.db.sql(f"DELETE FROM `tab{tbl}` WHERE name IN %s", [tuple(rows)])
        old_evts = frappe.get_all("SHD Event", filters={"site": b06_site}, pluck="name")
        if old_evts:
            frappe.db.sql("DELETE FROM `tabSHD Event` WHERE name IN %s", [tuple(old_evts)])
    finally:
        frappe.flags.shd_install = False

    frappe.db.commit()
    ctx.update({
        "accounting": ACCOUNTING,
        "selling": SELLING,
        "acct_a": acct_a,
        "b06_site": b06_site,
        "b06_eq": b06_eq,
        "free_slot": _free_tech_slot,
    })
    return ctx


def _build_reconciliation_cohort(ctx):
    """Build deterministic cohort with known hand-calculated SLA, FTFR, PM & Finance numerators/denominators."""
    now = ctx["now"].replace(minute=0, second=0, microsecond=0)
    win_start = now - timedelta(days=10)
    win_end = now - timedelta(days=1)  # End 24h ago, so R3 restored at win_end-1h is still in observation window at as_of=win_end!
    # Wait: reporting.py compares `restored + timedelta(hours=window) > cut`!
    # At cut_v1 = win_end: R3 restored at win_end - 1h with window=24h -> win_end + 23h > win_end -> PENDING_OBSERVATION!
    # And at cut_v2 = now_datetime() (> win_end + 23h? Let's make win_end = now - 25 hours so by now_datetime() R3 observation HAS elapsed!):
    win_end = now - timedelta(hours=26)
    win_start = win_end - timedelta(days=8)
    cut_v1 = win_end

    ag = _call("Administrator", "register", record_type="SHD Agreement", values={
        "company": ctx["company"],
        "customer": ctx["customer_a"],
        "site": ctx["b06_site"],
        "equipment": ctx["b06_eq"],
        "title": "B06 KPI Agreement",
        "valid_from": win_start - timedelta(days=5),
        "valid_until": ctx["future"],
        "service_type": "Repair",
        "policy": {
            "anchor": "reported_at",
            "timezone": "Asia/Ho_Chi_Minh",
            "calendar": "24x7",
            "response_minutes": 60,
            "restoration_minutes": 240,
            "pause_policy": "No pause",
            "callback_window_hours": 24,
        },
    })["name"]
    _call("Administrator", "activate", record_type="SHD Agreement", name=ag)

    scoped = {"company": ctx["company"], "customer": ctx["customer_a"], "site": ctx["b06_site"]}

    # R_OUTSIDE: outside cohort window (win_start - 3 days) -> MUST NOT enter cohort
    r_out = _call(ctx["dispatch"], "receive_request", **scoped, equipment=ctx["b06_eq"],
                  subject="B06 Outside Window", reported_at=str(win_start - timedelta(days=3)),
                  received_at=str(win_start - timedelta(days=3)))["name"]

    # R5: Cancelled / Duplicate -> excluded from cohort
    # Use triage + wait or keep clean: create R5 and mark Cancelled via install flag? Better: standard flow creates Duplicate or Cancelled?
    # Note schema status is Data, no cancel command for Request -> we keep cohort pure to R1, R2, R3, R4 (4 Requests).

    # R1: On-time Response (ack +30m <= +60m), On-time Restoration (+180m <= +240m), 1 Completed Visit -> FTFR Fixed at v1,
    #     Material Use (1 * unit_cost=50), Submitted Sales Invoice (120 VND).
    t1 = win_start + timedelta(hours=1)
    r1 = _call(ctx["cust_a"], "receive_request", **scoped, equipment=ctx["b06_eq"],
               subject="B06 R1 On-time + Submitted Inv", reported_at=str(t1), received_at=str(t1))["name"]
    _call(ctx["dispatch"], "triage", request=r1, priority="High", reason="R1 triage", owner=ctx["dispatch"], agreement=ag)
    _call(ctx["dispatch"], "acknowledge", request=r1, response="R1 ack on time", occurred_at=str(t1 + timedelta(minutes=30)))
    inc1 = frappe.db.get_value("SHD Request", r1, "incident")
    wo1 = _call(ctx["dispatch"], "create_work_order", origin_kind="INCIDENT", origin=inc1, scope_text="B06 R1 Repair")["name"]
    est1 = _call(ctx["accounting"], "propose_estimate", work_order_id=wo1,
                 lines=[{"item": ctx["part"], "quantity": "1", "rate": "120"}], currency="VND", expires_at=str(ctx["future"]))["name"]
    _call(ctx["cust_a"], "decide_estimate", estimate=est1,
          binding_hash=frappe.db.get_value("SHD Estimate", est1, "binding_hash"), approve=True, reason="Approve R1")
    _call(ctx["dispatch"], "declare_materials", work_order_id=wo1,
          requirements=[{"item": ctx["part"], "warehouse": ctx["warehouse"], "quantity": "1"}])
    hold1 = _call(ctx["keeper"], "reserve", work_order_id=wo1, item=ctx["part"], warehouse=ctx["warehouse"],
                  quantity="1", expires_at=str(ctx["future"]))["name"]
    s1, e1 = ctx["free_slot"](ctx["tech1"], t1)
    _call(ctx["dispatch"], "assign", work_order_id=wo1, technician=ctx["tech1"],
          starts_at=str(s1), ends_at=str(e1), required_skill="compressor")
    v1 = _call(ctx["tech1"], "start_visit", work_order_id=wo1, occurred_at=str(t1 + timedelta(minutes=45)))["name"]
    mu1 = _call(ctx["tech1"], "consume", reservation=hold1, visit=v1, quantity="1")["name"]
    _call(ctx["accounting"], "reconcile_charge", source_type="Material", source_name=mu1, item=ctx["part"],
          rate="120", billing_policy="Billable")
    _call(ctx["tech1"], "finish_visit", visit=v1, outcome="R1 done in 1 visit", evidence={"ok": 1},
          occurred_at=str(t1 + timedelta(hours=2, minutes=30)), completed=True)
    _call(ctx["tech1"], "restore", work_order_id=wo1, criteria="R1 restored",
          measurements=[{"metric": "p", "value": "8"}], occurred_at=str(t1 + timedelta(hours=3)))
    _call(ctx["cust_a"], "accept_work", work_order_id=wo1, evidence="R1 signed", occurred_at=str(t1 + timedelta(hours=3, minutes=10)))
    inv1 = _call(ctx["accounting"], "prepare_invoice", work_order_id=wo1, selling_price_list=ctx["selling"])["name"]
    frappe.set_user(ctx["accounting"])
    try:
        si1 = frappe.get_doc("Sales Invoice", inv1)
        si1.submit()
    finally:
        frappe.set_user("Administrator")

    # R2: Missed Response (+90m > +60m), Missed Restoration (+300m > +240m), 2 Visits (NOT FTFR),
    #     Time Log WITHOUT cost_basis -> missing_labor_valuations=1 at v1, plus DRAFT Invoice (200 VND, docstatus=0 -> excluded from revenue!)
    t2 = win_start + timedelta(hours=10)
    r2 = _call(ctx["cust_a"], "receive_request", **scoped, equipment=ctx["b06_eq"],
               subject="B06 R2 Late + MultiVisit + Draft Inv", reported_at=str(t2), received_at=str(t2))["name"]
    _call(ctx["dispatch"], "triage", request=r2, priority="Urgent", reason="R2 triage", owner=ctx["dispatch"], agreement=ag)
    _call(ctx["dispatch"], "acknowledge", request=r2, response="R2 late ack", occurred_at=str(t2 + timedelta(minutes=90)))
    inc2 = frappe.db.get_value("SHD Request", r2, "incident")
    wo2 = _call(ctx["dispatch"], "create_work_order", origin_kind="INCIDENT", origin=inc2, scope_text="B06 R2 Repair")["name"]
    est2 = _call(ctx["accounting"], "propose_estimate", work_order_id=wo2,
                 lines=[{"item": ctx["part"], "quantity": "1", "rate": "200"}], currency="VND", expires_at=str(ctx["future"]))["name"]
    _call(ctx["cust_a"], "decide_estimate", estimate=est2,
          binding_hash=frappe.db.get_value("SHD Estimate", est2, "binding_hash"), approve=True, reason="Approve R2")
    _call(ctx["dispatch"], "declare_materials", work_order_id=wo2,
          requirements=[{"item": ctx["part"], "warehouse": ctx["warehouse"], "quantity": "1"}])
    hold2 = _call(ctx["keeper"], "reserve", work_order_id=wo2, item=ctx["part"], warehouse=ctx["warehouse"],
                  quantity="1", expires_at=str(ctx["future"]))["name"]
    s2, e2 = ctx["free_slot"](ctx["tech1"], t2)
    _call(ctx["dispatch"], "assign", work_order_id=wo2, technician=ctx["tech1"],
          starts_at=str(s2), ends_at=str(e2), required_skill="compressor")
    v2a = _call(ctx["tech1"], "start_visit", work_order_id=wo2, occurred_at=str(t2 + timedelta(hours=1)))["name"]
    _call(ctx["tech1"], "finish_visit", visit=v2a, outcome="Visit 1 diagnostic incomplete", evidence={"step": 1},
          occurred_at=str(t2 + timedelta(hours=2)), completed=False)
    v2b = _call(ctx["tech1"], "start_visit", work_order_id=wo2, occurred_at=str(t2 + timedelta(hours=3)))["name"]
    mu2 = _call(ctx["tech1"], "consume", reservation=hold2, visit=v2b, quantity="1")["name"]
    _call(ctx["accounting"], "reconcile_charge", source_type="Material", source_name=mu2, item=ctx["part"],
          rate="200", billing_policy="Billable")
    _call(ctx["tech1"], "finish_visit", visit=v2b, outcome="Visit 2 complete", evidence={"step": 2},
          occurred_at=str(t2 + timedelta(hours=4, minutes=30)), completed=True)
    tl2 = _call(ctx["tech1"], "log_time", visit=v2b, hours=1.0, billable_hours=0.0, work_kind="Labor")["name"]
    _call(ctx["tech1"], "restore", work_order_id=wo2, criteria="R2 restored late",
          measurements=[{"metric": "p", "value": "8"}], occurred_at=str(t2 + timedelta(hours=5)))
    _call(ctx["cust_a"], "accept_work", work_order_id=wo2, evidence="R2 signed", occurred_at=str(t2 + timedelta(hours=5, minutes=10)))
    inv2_draft = _call(ctx["accounting"], "prepare_invoice", work_order_id=wo2, selling_price_list=ctx["selling"])["name"]
    # NOTE: inv2_draft stays docstatus=0 (Draft) -> MUST NOT enter submitted_net_revenue!

    # R3: On-time Response (+20m), Wait Interval active, On-time Restoration at win_end - 1h (observation ends win_end + 23h > cut_v1, < now!)
    t3 = win_end - timedelta(hours=2)
    r3 = _call(ctx["cust_a"], "receive_request", **scoped, equipment=ctx["b06_eq"],
               subject="B06 R3 Wait + Pending Window", reported_at=str(t3), received_at=str(t3))["name"]
    _call(ctx["dispatch"], "triage", request=r3, priority="Medium", reason="R3 triage", owner=ctx["dispatch"], agreement=ag)
    _call(ctx["dispatch"], "acknowledge", request=r3, response="R3 ack on time", occurred_at=str(t3 + timedelta(minutes=20)))
    _call(ctx["dispatch"], "wait", request=r3, reason="Awaiting site access", owner=ctx["dispatch"], eta=str(ctx["future"]))
    inc3 = frappe.db.get_value("SHD Request", r3, "incident")
    wo3 = _call(ctx["dispatch"], "create_work_order", origin_kind="INCIDENT", origin=inc3, scope_text="B06 R3 Repair")["name"]
    s3, e3 = ctx["free_slot"](ctx["tech1"], t3)
    _call(ctx["dispatch"], "assign", work_order_id=wo3, technician=ctx["tech1"],
          starts_at=str(s3), ends_at=str(e3), required_skill="compressor")
    v3 = _call(ctx["tech1"], "start_visit", work_order_id=wo3, occurred_at=str(t3 + timedelta(minutes=30)))["name"]
    _call(ctx["tech1"], "finish_visit", visit=v3, outcome="R3 fixed on first visit", evidence={"ok": 1},
          occurred_at=str(win_end - timedelta(hours=1, minutes=10)), completed=True)
    _call(ctx["tech1"], "restore", work_order_id=wo3, criteria="R3 restored",
          measurements=[{"metric": "p", "value": "8"}], occurred_at=str(win_end - timedelta(hours=1)))

    # R4: Missing Deadline (untriaged request inside window)
    t4 = win_start + timedelta(hours=6)
    r4 = _call(ctx["cust_a"], "receive_request", **scoped, equipment=ctx["b06_eq"],
               subject="B06 R4 Missing SLA Deadline", reported_at=str(t4), received_at=str(t4))["name"]

    # PM1 & PM2 inside [win_start.date(), win_end.date())
    pm_plan = _call(ctx["dispatch"], "register", record_type="SHD PM Plan", values={
        **scoped,
        "equipment": ctx["b06_eq"],
        "checklist": [{"key": "pressure", "unit": "bar"}],
        "first_due": str((win_start + timedelta(days=2)).date()),
        "interval_days": 2,
        "service_owner": ctx["dispatch"],
    })["name"]
    _call(ctx["manager"], "activate", record_type="SHD PM Plan", name=pm_plan)

    # Period 0: due_original = win_start + 2d, completed at win_start + 1d -> ON TIME
    pm1 = _call(ctx["dispatch"], "generate_pm", plan=pm_plan, period_key="0")["name"]
    pm1_src = frappe.db.get_value("SHD Work Source", {"pm_occurrence": pm1})
    pm1_wo = frappe.db.get_value("SHD Work Order", {"source": pm1_src, "package_key": "PM_MAIN"})
    sp1, ep1 = ctx["free_slot"](ctx["tech1"], win_start + timedelta(days=1))
    _call(ctx["dispatch"], "assign", work_order_id=pm1_wo, technician=ctx["tech1"],
          starts_at=str(sp1), ends_at=str(ep1), required_skill="compressor")
    _call(ctx["tech1"], "start_visit", work_order_id=pm1_wo, occurred_at=str(win_start + timedelta(days=1)))
    _call(ctx["tech1"], "complete_pm", occurrence=pm1, observations=[{"key": "pressure", "unit": "bar", "value": 8, "result": "Passed"}],
          findings=[], occurred_at=str(win_start + timedelta(days=1, hours=1)))

    # Period 1: due_original = win_start + 4d, Postponed to win_start + 6d, completed at win_start + 5d (missed original, met adjusted) + 1 Open Finding
    pm2 = _call(ctx["dispatch"], "generate_pm", plan=pm_plan, period_key="1")["name"]
    _call(ctx["dispatch"], "postpone_pm", occurrence=pm2, new_due=str((win_start + timedelta(days=6)).date()), reason="Customer deferred")
    pm2_src = frappe.db.get_value("SHD Work Source", {"pm_occurrence": pm2})
    pm2_wo = frappe.db.get_value("SHD Work Order", {"source": pm2_src, "package_key": "PM_MAIN"})
    sp2, ep2 = ctx["free_slot"](ctx["tech1"], win_start + timedelta(days=5))
    _call(ctx["dispatch"], "assign", work_order_id=pm2_wo, technician=ctx["tech1"],
          starts_at=str(sp2), ends_at=str(ep2), required_skill="compressor")
    _call(ctx["tech1"], "start_visit", work_order_id=pm2_wo, occurred_at=str(win_start + timedelta(days=5)))
    pm2_done = _call(ctx["tech1"], "complete_pm", occurrence=pm2,
                     observations=[{"key": "pressure", "unit": "bar", "value": 3, "result": "Abnormal"}],
                     findings=[{"description": "B06 Low pressure finding", "severity": "High",
                                "service_owner": ctx["dispatch"], "due_at": str(ctx["future"])}],
                     occurred_at=str(win_start + timedelta(days=5, hours=1)))
    pm2_finding = pm2_done["findings"][0]

    # Set recorded_at on post-cut_v1 events created above?
    # Note: In live execution, events created above all happened right now (`now_datetime() > cut_v1`).
    # So forSnapshot v1 (`as_of=cut_v1`) to actually observe all historical facts created up to `cut_v1` in this synthetic dataset,
    # we align the synthetic events' `recorded_at` for cohort setup to `occurred_at` (<= cut_v1), while leaving any LATE events later at real `now_datetime()`!
    frappe.flags.shd_install = True
    try:
        evts = frappe.get_all("SHD Event", filters={"site": ctx["b06_site"]}, fields=["name", "occurred_at"])
        for e in evts:
            target_rec = min(get_datetime(e.occurred_at), cut_v1 - timedelta(minutes=1))
            frappe.db.set_value("SHD Event", e.name, "recorded_at", str(target_rec))
    finally:
        frappe.flags.shd_install = False
    frappe.db.commit()

    return {
        "win_start": win_start,
        "win_end": win_end,
        "cut_v1": cut_v1,
        "ag": ag,
        "r_out": r_out,
        "r1": r1, "inc1": inc1, "wo1": wo1, "inv1": inv1, "mu1": mu1,
        "r2": r2, "inc2": inc2, "wo2": wo2, "inv2_draft": inv2_draft, "tl2": tl2,
        "r3": r3, "inc3": inc3, "wo3": wo3,
        "r4": r4,
        "pm1": pm1, "pm2": pm2, "pm2_finding": pm2_finding,
    }


def run():
    ctx = _setup_b06_fixtures()
    d = _build_reconciliation_cohort(ctx)

    # ------------------------------------------------------------------
    # 1. Snapshot v1 (as_of = cut_v1) + Hand-Calculated KPI Reconciliation
    # ------------------------------------------------------------------
    snap_v1 = _call(ctx["accounting"], "snapshot_kpis",
                    company=ctx["company"], customer=ctx["customer_a"], site=ctx["b06_site"],
                    period_start=str(d["win_start"]), period_end=str(d["win_end"]), as_of=str(d["cut_v1"]))["name"]

    frappe.set_user(ctx["accounting"])
    try:
        dash_v1 = get_kpi_dashboard(snapshot_id=snap_v1)
        scope_filters = {"company": ctx["company"], "customer": ctx["customer_a"], "site": ctx["b06_site"]}
        matching = get_kpi_dashboard(
            **scope_filters, period_start=str(d["win_start"]), period_end=str(d["win_end"]),
        )["data"]
        assert matching["selected_snapshot"]["snapshot"] == snap_v1
        assert matching["window"]["as_of"] == dash_v1["data"]["window"]["as_of"]
        other_period = get_kpi_dashboard(
            **scope_filters, period_start=str(d["win_end"]), period_end=str(d["win_end"] + timedelta(days=1)),
        )["data"]
        assert other_period["mode"] == "LIVE_OPERATIONAL"
        assert other_period["selected_snapshot"] is None
    finally:
        frappe.set_user("Administrator")

    assert dash_v1["contract_version"] == "1.0"
    k1 = dash_v1["data"]["kpis"]
    m1 = dash_v1["data"]["selected_snapshot"]
    f1 = dash_v1["data"]["finance"]

    # Hand-calculated Expected Results for v1:
    assert (k1["response_sla"]["numerator"], k1["response_sla"]["denominator"], k1["response_sla"]["missing"]) == (2, 3, 1), k1["response_sla"]
    assert (k1["restoration_sla"]["numerator"], k1["restoration_sla"]["denominator"], k1["restoration_sla"]["missing"]) == (2, 3, 1), k1["restoration_sla"]
    # FTFR at cut_v1: R1 fixed, R2 2-visits not fixed, R3 pending_observation (window ends win_end + 23h > cut_v1)
    assert (k1["first_time_fix"]["numerator"], k1["first_time_fix"]["denominator"], k1["first_time_fix"]["pending_observation"]) == (1, 2, 1), k1["first_time_fix"]
    # PM original: PM1 on-time, PM2 postponed & missed original -> 1 / 2
    assert (k1["pm_original"]["numerator"], k1["pm_original"]["denominator"]) == (1, 2), k1["pm_original"]
    assert (k1["operational_context"]["pm_adjusted_parallel"]["numerator"], k1["operational_context"]["pm_adjusted_parallel"]["denominator"]) == (2, 2)
    assert k1["operational_context"]["postponed_count"] == 1
    assert k1["operational_context"]["waiting_count"] == 1

    # Finance v1: ONLY inv1 (Submitted 120) counts; inv2_draft (200 Draft) does NOT; missing_labor_valuations=1 -> contribution=None
    assert Decimal(f1["cohort_finance"]["submitted_net_revenue"]) == Decimal("120"), f1["cohort_finance"]
    assert f1["cohort_finance"]["missing_labor_valuations"] == 1
    assert f1["cohort_finance"]["provisional_contribution"] is None
    assert f1["invoice_breakdown"]["submitted"]["count"] == 1
    assert f1["invoice_breakdown"]["draft"]["count"] == 1
    assert Decimal(f1["invoice_breakdown"]["draft"]["net_total"]) == Decimal("200")
    assert m1["formula_version"] == "ais-p1-v1" and m1["is_latest"] is True and m1["revision_index"] == 1

    # Drill-down verification against v1
    frappe.set_user(ctx["accounting"])
    try:
        dr_sla = get_kpi_drilldown(kpi_group="SLA_RESPONSE", bucket="MISSED", snapshot_id=snap_v1)
        assert [i["name"] for i in dr_sla["data"]["items"]] == [d["r2"]]
        dr_miss = get_kpi_drilldown(kpi_group="SLA_RESPONSE", bucket="MISSING", snapshot_id=snap_v1)
        assert [i["name"] for i in dr_miss["data"]["items"]] == [d["r4"]]
        dr_pm_post = get_kpi_drilldown(kpi_group="PM", bucket="POSTPONED", snapshot_id=snap_v1)
        assert [i["occurrence"] for i in dr_pm_post["data"]["items"]] == [d["pm2"]]
        dr_pm_find = get_kpi_drilldown(kpi_group="PM", bucket="OPEN_FINDINGS", snapshot_id=snap_v1)
        assert [i["finding"] for i in dr_pm_find["data"]["items"]] == [d["pm2_finding"]]
        # Pagination test on drill-down (limit=2 across 4 requests)
        dr_p1 = get_kpi_drilldown(kpi_group="SLA_RESPONSE", bucket="ALL", snapshot_id=snap_v1, offset=0, limit=2)
        dr_p2 = get_kpi_drilldown(kpi_group="SLA_RESPONSE", bucket="ALL", snapshot_id=snap_v1, offset=2, limit=2)
        assert len(dr_p1["data"]["items"]) == 2 and dr_p1["page"]["has_more"] is True
        assert len(dr_p2["data"]["items"]) == 2 and dr_p2["page"]["has_more"] is False
    finally:
        frappe.set_user("Administrator")

    # ------------------------------------------------------------------
    # 2. Late Events -> Cancel Invoice + Late Callback on R1 + Confirm Labor Cost -> Auto Revision v2
    # ------------------------------------------------------------------
    # Confirm zero-billable or small billable? Note reconcile_charge requires qty > 0 (`source.billable_hours`),
    # so log a small 0.5h billable Warranty Time Log on wo2 and reconcile_charge with labor_cost_rate="40" -> confirm cost!
    # Also note tl2 had billable_hours=0 so tl2 remains missing? Wait: let's confirm labor cost directly on tl2 OR keep tl2!
    # Actually let's check: R1 is cancelled via cancel_service_invoice AND R1 gets a Callback within 24h!
    _call(ctx["manager"], "cancel_service_invoice", invoice=d["inv1"], reason="Disputed billing correction")
    _call(ctx["dispatch"], "triage", request=d["r4"], priority="Medium",
          reason="Coverage confirmed after first snapshot", owner=ctx["dispatch"], agreement=d["ag"])
    _call(ctx["dispatch"], "classify_finding", finding=d["pm2_finding"],
          disposition="No fault", reason="Finding reviewed after first snapshot")

    # Late callback on R1's incident within R1's 24h window (`reported_at` = R1 restored_at + 4h)
    cb_at = (d["win_start"] + timedelta(hours=1) + timedelta(hours=7))
    r_cb = _call(ctx["dispatch"], "receive_request", company=ctx["company"], customer=ctx["customer_a"], site=ctx["b06_site"],
                 equipment=ctx["b06_eq"], subject="B06 Late Callback on R1", reported_at=str(cb_at), received_at=str(cb_at))["name"]
    _call(ctx["dispatch"], "triage", request=r_cb, priority="High", reason="Callback", owner=ctx["dispatch"], agreement=d["ag"])
    inc_cb = frappe.db.get_value("SHD Request", r_cb, "incident")
    _call(ctx["dispatch"], "classify_callback", incident=inc_cb, original_incident=d["inc1"],
          classification="Callback", reason="Repeat fault within 24h")

    # Note: at `cut_v2 = now_datetime()`, R3's 24h observation window (which ended at win_end + 23h <= now - 3h) has ELAPSED!
    # Create Snapshot v2 with auto_revision=True (and also test idempotency replay!)
    idem_v2 = f"b06-v2-{frappe.generate_hash(length=8)}"
    snap_v2_res = _call(ctx["accounting"], "snapshot_kpis", key=idem_v2,
                        company=ctx["company"], customer=ctx["customer_a"], site=ctx["b06_site"],
                        period_start=str(d["win_start"]), period_end=str(d["win_end"]), auto_revision=True)
    snap_v2_replay = _call(ctx["accounting"], "snapshot_kpis", key=idem_v2,
                           company=ctx["company"], customer=ctx["customer_a"], site=ctx["b06_site"],
                           period_start=str(d["win_start"]), period_end=str(d["win_end"]), auto_revision=True)
    assert snap_v2_res["name"] == snap_v2_replay["name"]
    snap_v2 = snap_v2_res["name"]
    assert snap_v2 != snap_v1
    assert frappe.db.get_value("SHD KPI Snapshot", snap_v2, "supersedes") == snap_v1

    frappe.set_user(ctx["accounting"])
    try:
        dash_v2 = get_kpi_dashboard(snapshot_id=snap_v2)
        # Re-read snap_v1 -> MUST remain immutable!
        dash_v1_recheck = get_kpi_dashboard(snapshot_id=snap_v1)
        fixed_v1 = get_kpi_drilldown(kpi_group="FTFR", bucket="FIXED", snapshot_id=snap_v1)
        fixed_v2 = get_kpi_drilldown(kpi_group="FTFR", bucket="FIXED", snapshot_id=snap_v2)
        assert [row["name"] for row in fixed_v1["data"]["items"]] == [d["inc1"]]
        assert [row["name"] for row in fixed_v2["data"]["items"]] == [d["inc3"]]
        missing_v1 = get_kpi_drilldown(kpi_group="SLA_RESPONSE", bucket="MISSING", snapshot_id=snap_v1)
        missing_v2 = get_kpi_drilldown(kpi_group="SLA_RESPONSE", bucket="MISSING", snapshot_id=snap_v2)
        assert [row["name"] for row in missing_v1["data"]["items"]] == [d["r4"]]
        assert missing_v2["data"]["items"] == []
        findings_v1 = get_kpi_drilldown(kpi_group="PM", bucket="OPEN_FINDINGS", snapshot_id=snap_v1)
        findings_v2 = get_kpi_drilldown(kpi_group="PM", bucket="OPEN_FINDINGS", snapshot_id=snap_v2)
        assert [row["finding"] for row in findings_v1["data"]["items"]] == [d["pm2_finding"]]
        assert findings_v2["data"]["items"] == []
    finally:
        frappe.set_user("Administrator")

    assert dash_v1_recheck["data"]["selected_snapshot"]["is_latest"] is False
    assert (dash_v1_recheck["data"]["kpis"]["first_time_fix"]["numerator"],
            dash_v1_recheck["data"]["kpis"]["first_time_fix"]["denominator"]) == (1, 2)
    assert Decimal(dash_v1_recheck["data"]["finance"]["cohort_finance"]["submitted_net_revenue"]) == Decimal("120")

    k2 = dash_v2["data"]["kpis"]
    f2 = dash_v2["data"]["finance"]
    # Expected v2 FTFR: R1 lost FTFR due to late Callback! R2 not fixed! R3 window elapsed & fixed! -> 1 / 3, pending_observation = 0!
    assert (k2["first_time_fix"]["numerator"], k2["first_time_fix"]["denominator"], k2["first_time_fix"]["pending_observation"]) == (1, 3, 0), k2["first_time_fix"]
    # Expected v2 Finance: Cancelled invoice -> submitted_net_revenue = 0! Cancelled invoice breakdown = 1!
    assert Decimal(f2["cohort_finance"]["submitted_net_revenue"]) == Decimal("0"), f2["cohort_finance"]
    assert f2["invoice_breakdown"]["cancelled"]["count"] == 1
    assert f2["invoice_breakdown"]["submitted"]["count"] == 0
    assert Decimal(dash_v2["data"]["delta_vs_previous"]["submitted_net_revenue_delta"]) == Decimal("-120")

    # ------------------------------------------------------------------
    # 3. Security, Cross-Customer Scope & Role Isolation
    # ------------------------------------------------------------------
    # Dispatcher (NO Accountant / Service Manager role) -> LIVE_OPERATIONAL only, snapshots/finance hidden, Finance drill-down 403
    frappe.set_user(ctx["dispatch"])
    try:
        dash_disp = get_kpi_dashboard(company=ctx["company"], customer=ctx["customer_a"], site=ctx["b06_site"],
                                      period_start=str(d["win_start"]), period_end=str(d["win_end"]))
        assert dash_disp["data"]["mode"] == "LIVE_OPERATIONAL"
        assert dash_disp["data"]["capabilities"]["can_view_finance"] is False
        assert dash_disp["data"]["capabilities"]["can_view_snapshots"] is False
        assert dash_disp["data"]["finance"] is None
        assert dash_disp["data"]["snapshots"] == []
        assert _expect_fail(get_kpi_dashboard, snapshot_id=snap_v2)
        assert _expect_fail(get_kpi_drilldown, kpi_group="FINANCE", company=ctx["company"])
    finally:
        frappe.set_user("Administrator")

    # Scoped Customer-A Accountant can read snap_v2, CANNOT read Customer B / cross-customer scope
    frappe.set_user(ctx["acct_a"])
    try:
        dash_acct_a = get_kpi_dashboard(snapshot_id=snap_v2)
        assert dash_acct_a["data"]["selected_snapshot"]["snapshot"] == snap_v2
        # Cross-customer filter returns empty snapshots + no unauthorized metrics
        dash_b = get_kpi_dashboard(company=ctx["company"], customer=ctx["customer_b"], site=ctx["site_b"])
        assert dash_b["data"]["mode"] == "FORBIDDEN_SCOPE"
        assert dash_b["data"]["snapshots"] == [] and dash_b["data"]["finance"] is None
        assert _expect_fail(get_kpi_drilldown, kpi_group="FINANCE", company=ctx["company"], customer=ctx["customer_b"], site=ctx["site_b"])
    finally:
        frappe.set_user("Administrator")

    # Technician & Customer B are completely denied
    for blocked_user in (ctx["tech1"], ctx["cust_b"]):
        frappe.set_user(blocked_user)
        try:
            assert _expect_fail(get_kpi_dashboard)
            assert _expect_fail(get_kpi_drilldown, kpi_group="SLA_RESPONSE")
        finally:
            frappe.set_user("Administrator")

    frappe.db.commit()
    revision_race = _assert_auto_revision_race(ctx, d["win_start"] - timedelta(days=100))
    print("=== ALL B06 KPI RECONCILIATION, REVISION & PERMISSION TESTS PASSED SUCCESSFULLY ===")
    return {
        "success": True,
        "snap_v1": snap_v1,
        "snap_v2": snap_v2,
        "revision_race": revision_race,
        "b06_site": ctx["b06_site"],
        "win_start": str(d["win_start"]),
        "win_end": str(d["win_end"]),
    }


def prepare_b06_browser_test():
    """Provision Accountant & Dispatcher credentials + clean v1 & v2 KPI Snapshots on shd-test.*."""
    if not frappe.local.site.startswith("shd-test."):
        raise RuntimeError("B06 browser setup requires shd-test.* site")
    from frappe.desk.page.setup_wizard.setup_wizard import disable_future_access, enable_setup_wizard_complete
    from frappe.utils.password import update_password

    res = run()
    frappe.set_user("Administrator")
    from smart_helpdesk.tests.acceptance import ACCOUNTING, DISPATCH

    for email, pwd in ((ACCOUNTING, "Account@2026"), (DISPATCH, "Dispatch@2026")):
        u = frappe.get_doc("User", email)
        u.enabled = 1
        u.user_type = "System User"
        u.save(ignore_permissions=True)
        update_password(email, pwd)
    for app_name in frappe.get_installed_apps():
        enable_setup_wizard_complete(app_name)
    disable_future_access()
    frappe.clear_cache()
    frappe.db.commit()
    out = {
        "site": frappe.local.site,
        "accounting_user": ACCOUNTING,
        "dispatch_user": DISPATCH,
        **res,
    }
    print("B06_BROWSER_READY:", out)
    return out


if __name__ == "__main__":
    run()
