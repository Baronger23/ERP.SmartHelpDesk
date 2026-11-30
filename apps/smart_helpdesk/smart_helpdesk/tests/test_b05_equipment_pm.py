"""Automated, concurrency, scheduler & browser setup tests for Task B05: Ho so thiet bi va PM van hanh duoc."""
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import frappe
from frappe.utils import getdate, now_datetime

from smart_helpdesk.api import execute
from smart_helpdesk.service_queries import (
    get_equipment_directory,
    get_equipment_profile,
    get_pm_workspace,
    list_attention_items,
)
from smart_helpdesk.tasks import generate_due_pm, service_user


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


def _setup_b05_fixtures():
    if not frappe.local.site.startswith("shd-test."):
        raise RuntimeError("B05 tests require a dedicated shd-test.* site")

    from smart_helpdesk.tests.test_b04_technician_flow import _setup_b04_fixtures

    ctx = _setup_b04_fixtures()
    frappe.set_user("Administrator")

    # Dedicated scoped Scheduler Service Identity (AIS Dispatcher + Service read,operate ONLY, NOT Administrator)
    sched_user = "b05.scheduler@example.invalid"
    if not frappe.db.exists("User", sched_user):
        frappe.get_doc({
            "doctype": "User",
            "email": sched_user,
            "first_name": "B05 Scheduler",
            "send_welcome_email": 0,
            "roles": [{"role": "AIS Dispatcher"}],
        }).insert(ignore_permissions=True)
    if not frappe.db.exists("SHD Access Grant", {"user": sched_user, "company": ctx["company"], "resource_type": "Service", "status": "Active"}):
        _call("Administrator", "register", record_type="SHD Access Grant", values={
            "company": ctx["company"],
            "customer": ctx["customer_a"],
            "site": ctx["site_a"],
            "user": sched_user,
            "resource_type": "Service",
            "actions": "read,operate",
        })

    # Clean up previous synthetic B05 objects safely under shd_install flag so repeated runs stay deterministic
    frappe.flags.shd_install = True
    try:
        old_plans = frappe.get_all("SHD PM Plan", filters={"equipment": ["in", [ctx["eq_a"], ctx["eq_b"]]], "status": "Active"}, pluck="name")
        # Only revoke plans created by prior B05 synthetic equipment or tagged plans
        b05_eqs = frappe.get_all("SHD Equipment", filters={"equipment_code": ["like", "B05-%"]}, pluck="name")
        if b05_eqs:
            old_b05_plans = frappe.get_all("SHD PM Plan", filters={"equipment": ["in", b05_eqs], "status": "Active"}, pluck="name")
            if old_b05_plans:
                frappe.db.sql("UPDATE `tabSHD PM Plan` SET status='Revoked' WHERE name IN %s", [tuple(old_b05_plans)])
            old_b05_occs = frappe.get_all("SHD PM Occurrence", filters={"equipment": ["in", b05_eqs]}, pluck="name")
            if old_b05_occs:
                frappe.db.sql("UPDATE `tabSHD PM Occurrence` SET status='Cancelled' WHERE name IN %s AND status='Scheduled'", [tuple(old_b05_occs)])
                old_b05_srcs = frappe.get_all("SHD Work Source", filters={"pm_occurrence": ["in", old_b05_occs]}, pluck="name")
                if old_b05_srcs:
                    frappe.db.sql("UPDATE `tabSHD Work Order` SET status='Cancelled' WHERE source IN %s AND status NOT IN ('Closed','Cancelled')", [tuple(old_b05_srcs)])
            old_b05_finds = frappe.get_all("SHD Finding", filters={"equipment": ["in", b05_eqs], "status": ["in", ["Open", "Monitoring", "Repair pending"]]}, pluck="name")
            if old_b05_finds:
                frappe.db.sql("UPDATE `tabSHD Finding` SET status='Reviewed' WHERE name IN %s", [tuple(old_b05_finds)])
        old_b05_wos = frappe.get_all("SHD Work Order", filters={"scope": ["like", "B05 %"], "status": ["not in", ["Closed", "Cancelled"]]}, pluck="name")
        if old_b05_wos:
            frappe.db.sql("UPDATE `tabSHD Work Order` SET status='Cancelled' WHERE name IN %s", [tuple(old_b05_wos)])
        old_ags = frappe.get_all("SHD Agreement", filters={"title": ["like", "B05 Agreement %"], "status": "Active"}, pluck="name")
        if old_ags:
            frappe.db.sql("UPDATE `tabSHD Agreement` SET status='Revoked' WHERE name IN %s", [tuple(old_ags)])
    finally:
        frappe.flags.shd_install = False

    frappe.db.commit()
    ctx["sched_user"] = sched_user
    return ctx


def _free_tech_slot(tech, start_dt):
    s = start_dt.replace(minute=0, second=0, microsecond=0)
    for _ in range(40):
        e = s + timedelta(hours=2)
        conflict = frappe.db.sql(
            """SELECT name FROM `tabSHD Work Order`
               WHERE technician=%s AND status NOT IN ('Closed','Cancelled')
               AND scheduled_start < %s AND scheduled_end > %s LIMIT 1""",
            (tech, e, s),
        )
        if not conflict:
            return s, e
        s = s - timedelta(hours=3)
    return s, s + timedelta(hours=2)


def _make_equipment(ctx, customer, site, code_prefix="B05-EQ", model="ACC-R1", criticality="Critical"):
    code = f"{code_prefix}-{frappe.generate_hash(length=5).upper()}"
    return _call(ctx["dispatch"], "register", record_type="SHD Equipment", values={
        "company": ctx["company"],
        "customer": customer,
        "site": site,
        "equipment_code": code,
        "model": model,
        "serial_number": f"SN-{code}",
        "criticality": criticality,
        "configuration": {"rated_pressure": "8 bar", "power_kw": 22, "install_year": 2024},
    })["name"]


def _make_active_plan(ctx, equipment, customer, site, first_due, interval_days=30, checklist=None):
    if checklist is None:
        checklist = [
            {"key": "discharge_pressure", "unit": "bar", "min": 0, "max": 10},
            {"key": "vibration", "unit": "mm/s"},
            {"key": "seal_visual"},
        ]
    plan = _call(ctx["dispatch"], "register", record_type="SHD PM Plan", values={
        "company": ctx["company"],
        "customer": customer,
        "site": site,
        "equipment": equipment,
        "checklist": checklist,
        "first_due": str(first_due),
        "interval_days": interval_days,
        "service_owner": ctx["dispatch"],
    })["name"]
    _call(ctx["manager"], "activate", record_type="SHD PM Plan", name=plan)
    return plan


def run():
    ctx = _setup_b05_fixtures()
    today = getdate(ctx["now"])

    # Dedicated test equipment for Customer A & Customer B
    eq_a = _make_equipment(ctx, ctx["customer_a"], ctx["site_a"], "B05-EQA", "ACC-R1", "Critical")
    eq_b = _make_equipment(ctx, ctx["customer_b"], ctx["site_b"], "B05-EQB", "ACC-R1", "Medium")

    ag_eq_a = _call("Administrator", "register", record_type="SHD Agreement", values={
        "company": ctx["company"], "customer": ctx["customer_a"], "site": ctx["site_a"], "equipment": eq_a,
        "title": f"B05 Agreement {eq_a}",
        "valid_from": ctx["past"] - timedelta(days=2), "valid_until": ctx["future"], "service_type": "Repair",
        "policy": {"anchor": "reported_at", "timezone": "Asia/Ho_Chi_Minh", "calendar": "24x7",
                   "response_minutes": 60, "restoration_minutes": 240, "pause_policy": "No pause",
                   "callback_window_hours": 24},
    })["name"]
    _call("Administrator", "activate", record_type="SHD Agreement", name=ag_eq_a)

    # Also ensure 1 regular Repair WO exists on eq_a so Equipment Profile merges Incident + PM WOs via SHD Work Source
    rep_req = _call(ctx["dispatch"], "receive_request",
                    company=ctx["company"], customer=ctx["customer_a"], site=ctx["site_a"], equipment=eq_a,
                    subject="B05 Prior Valve Check", reported_at=str(ctx["past"]),
                    received_at=str(ctx["past"] + timedelta(minutes=5)))["name"]
    _call(ctx["dispatch"], "triage", request=rep_req, priority="Medium", reason="B05 baseline WO",
          owner=ctx["dispatch"], agreement=ag_eq_a)
    # Entitlement snapshot is preserved even after agreement revocation; revoking avoids colliding with ACC-EQ-001 tests
    _call(ctx["manager"], "revoke", record_type="SHD Agreement", name=ag_eq_a, reason="B05 test scoped agreement cleanup")
    rep_inc = frappe.db.get_value("SHD Request", rep_req, "incident")
    prior_wo = _call(ctx["dispatch"], "create_work_order", origin_kind="INCIDENT", origin=rep_inc,
                     scope_text="B05 Prior Valve Inspection")["name"]

    # Create Active PM Plan with Period 0 overdue (-2 days)
    plan_a = _make_active_plan(ctx, eq_a, ctx["customer_a"], ctx["site_a"], today - timedelta(days=2), interval_days=30)
    plan_b = _make_active_plan(ctx, eq_b, ctx["customer_b"], ctx["site_b"], today - timedelta(days=1), interval_days=30)

    # ------------------------------------------------------------------
    # 1. PM Generation (idempotent / DC-01) & Postponement (keeps due_original)
    # ------------------------------------------------------------------
    occ0 = _call(ctx["dispatch"], "generate_pm", plan=plan_a, period_key="0")["name"]
    occ0_dup = _call(ctx["dispatch"], "generate_pm", plan=plan_a, period_key="0")["name"]
    assert occ0 == occ0_dup, (occ0, occ0_dup)

    pm_src0 = frappe.db.get_value("SHD Work Source", {"pm_occurrence": occ0})
    pm_wo0 = frappe.db.get_value("SHD Work Order", {"source": pm_src0, "package_key": "PM_MAIN"})
    assert pm_wo0

    # Postpone with date < due_original or empty reason must fail
    orig_due = getdate(frappe.db.get_value("SHD PM Occurrence", occ0, "due_original"))
    assert _expect_fail(_call, ctx["dispatch"], "postpone_pm", occurrence=occ0, new_due=str(orig_due - timedelta(days=1)), reason="Too early")
    assert _expect_fail(_call, ctx["dispatch"], "postpone_pm", occurrence=occ0, new_due=str(today + timedelta(days=3)), reason="   ")

    # Valid Postpone preserves due_original and sets due_adjusted
    new_due = today + timedelta(days=5)
    _call(ctx["dispatch"], "postpone_pm", occurrence=occ0, new_due=str(new_due), reason="Customer requested weekend window")
    occ_row = frappe.db.get_value("SHD PM Occurrence", occ0, ["due_original", "due_adjusted"], as_dict=True)
    assert getdate(occ_row.due_original) == orig_due
    assert getdate(occ_row.due_adjusted) == new_due

    # ------------------------------------------------------------------
    # 2. PM Checklist Validation, Measurement Zero vs Null, Multi-Finding
    # ------------------------------------------------------------------
    # Cannot complete PM while PM_MAIN WO is only Planned
    assert _expect_fail(_call, ctx["tech1"], "complete_pm", occurrence=occ0,
                        observations=[
                            {"key": "discharge_pressure", "unit": "bar", "value": 0, "result": "Passed"},
                            {"key": "vibration", "unit": "mm/s", "value": 2.1, "result": "Passed"},
                            {"key": "seal_visual", "result": "Passed"},
                        ],
                        findings=[], occurred_at=str(ctx["now"] - timedelta(minutes=10)))

    # Assign PM WO to tech1 and start visit -> In progress
    s_start, s_end = _free_tech_slot(ctx["tech1"], ctx["now"] - timedelta(days=6))
    _call(ctx["dispatch"], "assign", work_order_id=pm_wo0, technician=ctx["tech1"],
          starts_at=str(s_start), ends_at=str(s_end), required_skill="compressor")
    _call(ctx["tech1"], "start_visit", work_order_id=pm_wo0, occurred_at=str(ctx["now"] - timedelta(hours=1)))

    # Validation edge cases:
    # a) Unassigned tech2 CANNOT complete PM on tech1's assigned WO
    assert _expect_fail(_call, ctx["tech2"], "complete_pm", occurrence=occ0,
                        observations=[
                            {"key": "discharge_pressure", "unit": "bar", "value": 0, "result": "Passed"},
                            {"key": "vibration", "unit": "mm/s", "value": 2.1, "result": "Passed"},
                            {"key": "seal_visual", "result": "Passed"},
                        ],
                        findings=[], occurred_at=str(ctx["now"] - timedelta(minutes=5)))

    # b) Skipped step with blank/whitespace reason must fail
    assert _expect_fail(_call, ctx["tech1"], "complete_pm", occurrence=occ0,
                        observations=[
                            {"key": "discharge_pressure", "unit": "bar", "value": 0, "result": "Passed"},
                            {"key": "vibration", "unit": "mm/s", "value": 2.1, "result": "Passed"},
                            {"key": "seal_visual", "result": "Not performed", "reason": "   "},
                        ],
                        findings=[], occurred_at=str(ctx["now"] - timedelta(minutes=5)))

    # c) Numeric unit step with empty string or non-numeric or wrong unit must fail
    assert _expect_fail(_call, ctx["tech1"], "complete_pm", occurrence=occ0,
                        observations=[
                            {"key": "discharge_pressure", "unit": "bar", "value": "", "result": "Passed"},
                            {"key": "vibration", "unit": "mm/s", "value": 2.1, "result": "Passed"},
                            {"key": "seal_visual", "result": "Passed"},
                        ],
                        findings=[], occurred_at=str(ctx["now"] - timedelta(minutes=5)))

    # d) Out-of-template range marked Passed must fail (template has min=0, max=10 for discharge_pressure)
    assert _expect_fail(_call, ctx["tech1"], "complete_pm", occurrence=occ0,
                        observations=[
                            {"key": "discharge_pressure", "unit": "bar", "value": 15, "result": "Passed"},
                            {"key": "vibration", "unit": "mm/s", "value": 2.1, "result": "Passed"},
                            {"key": "seal_visual", "result": "Passed"},
                        ],
                        findings=[], occurred_at=str(ctx["now"] - timedelta(minutes=5)))

    # e) Abnormal without findings must fail
    assert _expect_fail(_call, ctx["tech1"], "complete_pm", occurrence=occ0,
                        observations=[
                            {"key": "discharge_pressure", "unit": "bar", "value": 0, "result": "Passed"},
                            {"key": "vibration", "unit": "mm/s", "value": 8.4, "result": "Abnormal"},
                            {"key": "seal_visual", "result": "Passed"},
                        ],
                        findings=[], occurred_at=str(ctx["now"] - timedelta(minutes=5)))

    # Valid complete_pm: value=0 on bar (zero preserved!), vibration Abnormal, seal Not applicable with reason, 2 findings
    due_f1 = str(ctx["now"] + timedelta(minutes=30))
    due_f2 = str(ctx["now"] + timedelta(days=7))
    done_pm = _call(ctx["tech1"], "complete_pm", occurrence=occ0,
                    observations=[
                        {"key": "discharge_pressure", "unit": "bar", "value": 0, "result": "Passed", "notes": "Depressurized baseline check"},
                        {"key": "vibration", "unit": "mm/s", "value": 8.4, "result": "Abnormal", "notes": "Bearing noise"},
                        {"key": "seal_visual", "result": "Not applicable", "reason": "Cover sealed per safety interlock"},
                    ],
                    findings=[
                        {"description": "B05 High bearing vibration", "severity": "High", "service_owner": ctx["dispatch"], "due_at": due_f1},
                        {"description": "B05 Minor oil weep on housing", "severity": "Low", "service_owner": ctx["dispatch"], "due_at": due_f2},
                    ],
                    occurred_at=str(ctx["now"] - timedelta(minutes=5)))
    assert len(done_pm["findings"]) == 2
    f1_id, f2_id = done_pm["findings"]

    # Completing PM must NOT close findings
    assert frappe.db.get_value("SHD Finding", f1_id, "status") == "Open"
    assert frappe.db.get_value("SHD Finding", f2_id, "status") == "Open"

    # ------------------------------------------------------------------
    # 3. Finding Classification -> Incident -> Repair Work Order (no duplicate)
    # ------------------------------------------------------------------
    _call(ctx["dispatch"], "classify_finding", finding=f1_id, disposition="Repair", reason="Needs bearing replacement")
    _call(ctx["dispatch"], "classify_finding", finding=f2_id, disposition="Monitor", reason="Watch on next PM")

    # Re-classifying already classified finding must fail
    assert _expect_fail(_call, ctx["dispatch"], "classify_finding", finding=f1_id, disposition="No fault", reason="Duplicate try")

    f1_inc = frappe.db.get_value("SHD Finding", f1_id, "incident")
    assert f1_inc and frappe.db.get_value("SHD Finding", f1_id, "status") == "Repair pending"
    assert frappe.db.get_value("SHD Finding", f2_id, "status") == "Monitoring"

    # Create repair WO via create_work_order and check idempotency across distinct keys
    repair_wo1 = _call(ctx["dispatch"], "create_work_order", origin_kind="INCIDENT", origin=f1_inc,
                       scope_text="B05 Replace compressor bearing", package_key="MAIN", required_for_restoration=True)["name"]
    repair_wo1_again = _call(ctx["dispatch"], "create_work_order", origin_kind="INCIDENT", origin=f1_inc,
                             scope_text="B05 Replace compressor bearing", package_key="MAIN", required_for_restoration=True)["name"]
    assert repair_wo1 == repair_wo1_again

    occ_b0 = _call(ctx["dispatch"], "generate_pm", plan=plan_b, period_key="0")["name"]

    # Verify Equipment Profile preserves value=0, due_original, due_adjusted, postpone_history, and links all WOs & findings
    frappe.set_user(ctx["disp_a"])  # Customer-A-only dispatcher WITHOUT Inventory grant
    try:
        dir_a = get_equipment_directory(search="B05-EQ", limit=20)
        eq_ids_seen = {i["equipment"] for i in dir_a["data"]["items"]}
        assert eq_a in eq_ids_seen and eq_b not in eq_ids_seen, eq_ids_seen

        prof_a = get_equipment_profile(eq_a)
        assert prof_a["contract_version"] == "1.0"
        assert prof_a["data"]["compatibility_restricted"] is True  # No Inventory grant -> compatibility hidden
        wo_ids = {w["work_order"] for w in prof_a["data"]["work_orders"]["items"]}
        assert {prior_wo, pm_wo0, repair_wo1}.issubset(wo_ids), wo_ids
        pm_item = next(p for p in prof_a["data"]["pm_occurrences"]["items"] if p["occurrence"] == occ0)
        assert pm_item["due_original"] == str(orig_due) and pm_item["due_adjusted"] == str(new_due)
        obs0 = next(o for o in pm_item["observations"] if o["key"] == "discharge_pressure")
        assert obs0["value"] == 0 and obs0["unit"] == "bar" and obs0["notes"] == "Depressurized baseline check"
        f_item = next(f for f in prof_a["data"]["findings"]["items"] if f["finding"] == f1_id)
        assert any(rw["work_order"] == repair_wo1 for rw in f_item["repair_work_orders"])

        ws_pm = get_pm_workspace(occurrence_id=occ0, equipment=eq_a)
        assert len(ws_pm["data"]["selected_occurrence"]["postpone_history"]) == 1
        assert {f["finding"] for f in ws_pm["data"]["findings_queue"]}.issuperset({f1_id, f2_id})

        # Cross-customer denial
        assert _expect_fail(get_equipment_profile, eq_b)
        assert _expect_fail(get_pm_workspace, occurrence_id=occ_b0)
        ws_b = get_pm_workspace(equipment=eq_b)
        assert ws_b["data"]["occurrences"] == [] and ws_b["data"]["findings_queue"] == [] and ws_b["data"]["plans"] == []
    finally:
        frappe.set_user("Administrator")

    # Check IC-06 list_attention_items includes OVERDUE PM and FINDING cleanly
    frappe.set_user(ctx["dispatch"])
    try:
        att_pm = list_attention_items(kinds=["PM"], limit=100)
        assert any(i["source"]["name"] == occ_b0 and i["attention"] == "OVERDUE" and i["due_kind"] == "PM_ORIGINAL"
                   for i in att_pm["data"]["items"])
        att_f = list_attention_items(kinds=["FINDING"], limit=100)
        assert any(i["source"]["name"] == f1_id and i["due_kind"] == "FINDING" for i in att_f["data"]["items"])
    finally:
        frappe.set_user("Administrator")

    # ------------------------------------------------------------------
    # 4. Reporting (reporting.snapshot_kpis) respects due_original after postpone
    # ------------------------------------------------------------------
    from smart_helpdesk.tests.acceptance import ACCOUNTING
    snap = _call(ACCOUNTING, "snapshot_kpis", company=ctx["company"], customer=ctx["customer_a"], site=ctx["site_a"],
                 period_start=str(orig_due - timedelta(days=1)) + " 00:00:00",
                 period_end=str(orig_due + timedelta(days=1)) + " 00:00:00")
    # occ0 completed AFTER orig_due despite postponement -> numerator must NOT count it on-time (pm_original)
    assert snap["metrics"]["pm_original"]["denominator"] >= 1
    assert snap["metrics"]["pm_original"]["numerator"] < snap["metrics"]["pm_original"]["denominator"]

    # ------------------------------------------------------------------
    # 5. Scheduler & Service Identity (tasks.generate_due_pm) + Bounded Catchup + Concurrency
    # ------------------------------------------------------------------
    # Service identity validation rejects Administrator, Guest, disabled user
    old_su = frappe.conf.get("shd_scheduler_user")
    old_cap = frappe.conf.get("shd_pm_max_per_run")
    try:
        frappe.conf.shd_scheduler_user = "Administrator"
        assert _expect_fail(service_user, "shd_scheduler_user")
        frappe.conf.shd_scheduler_user = "Guest"
        assert _expect_fail(service_user, "shd_scheduler_user")

        # Create an overdue daily-interval plan (first_due = today - 5 days -> 6 periods: 0..5) + test bounded catchup=3
        eq_sched = _make_equipment(ctx, ctx["customer_a"], ctx["site_a"], "B05-SCH", "ACC-R1", "High")
        plan_sched = _make_active_plan(ctx, eq_sched, ctx["customer_a"], ctx["site_a"], today - timedelta(days=5), interval_days=1)

        # Also create a revoked equipment + active plan -> scheduler must skip it
        eq_rev = _make_equipment(ctx, ctx["customer_a"], ctx["site_a"], "B05-REV", "ACC-R1", "Low")
        plan_rev = _make_active_plan(ctx, eq_rev, ctx["customer_a"], ctx["site_a"], today - timedelta(days=2), interval_days=1)
        _call(ctx["manager"], "revoke", record_type="SHD Equipment", name=eq_rev, reason="Decommissioned")

        frappe.conf.shd_scheduler_user = ctx["sched_user"]
        frappe.conf.shd_pm_max_per_run = 3
        frappe.db.commit()

        run1 = generate_due_pm()
        assert run1["enabled"] is True and run1["created"] == 3 and run1["catchup_may_remain"] is True, run1
        run2 = generate_due_pm()
        assert run2["created"] >= 3, run2
        # Verify revoked equipment plan stayed at 0 occurrences
        assert frappe.db.count("SHD PM Occurrence", {"plan": plan_rev}) == 0

        # Idempotent re-run produces 0 new occurrences
        frappe.conf.shd_pm_max_per_run = 50
        run3 = generate_due_pm()
        assert run3["created"] == 0 and run3["catchup_may_remain"] is False, run3
        assert frappe.db.count("SHD PM Occurrence", {"plan": plan_sched}) == 6

        # Verify Event actor is the scoped service user (NOT Administrator)
        actors = frappe.get_all("SHD Event", filters={"aggregate_type": "SHD PM Occurrence", "event_type": "Created",
                                "aggregate_id": ["in", frappe.get_all("SHD PM Occurrence", filters={"plan": plan_sched}, pluck="name")]},
                                pluck="actor")
        assert set(actors) == {ctx["sched_user"]}, actors
    finally:
        frappe.conf.shd_scheduler_user = old_su
        frappe.conf.shd_pm_max_per_run = old_cap

    # Live MariaDB Concurrency Race: 2 separate worker DB connections calling generate_pm concurrently for period 99
    frappe.db.commit()
    site_name = frappe.local.site
    sites_path = frappe.local.sites_path
    barrier = threading.Barrier(2)

    def race_generate(worker_idx):
        frappe.init(site=site_name, sites_path=sites_path)
        frappe.connect()
        frappe.set_user(ctx["dispatch"])
        try:
            barrier.wait(timeout=15)
            res = execute("generate_pm", {"plan": plan_a, "period_key": "99"}, f"b05-race-{worker_idx}-{frappe.generate_hash(length=8)}")
            frappe.db.commit()
            return {"ok": True, "name": res["name"]}
        except Exception as exc:  # noqa: BLE001
            frappe.db.rollback()
            return {"ok": False, "err": str(exc)}
        finally:
            frappe.destroy()

    with ThreadPoolExecutor(max_workers=2) as pool:
        race_results = list(pool.map(race_generate, [1, 2]))

    occ99_count = frappe.db.count("SHD PM Occurrence", {"plan": plan_a, "period_key": "99"})
    assert occ99_count == 1, (occ99_count, race_results)
    occ99_id = frappe.db.get_value("SHD PM Occurrence", {"plan": plan_a, "period_key": "99"})
    assert frappe.db.count("SHD Work Source", {"pm_occurrence": occ99_id}) == 1
    assert frappe.db.count("SHD Work Order", {"source": frappe.db.get_value("SHD Work Source", {"pm_occurrence": occ99_id})}) == 1

    frappe.db.commit()
    print("=== ALL B05 AUTOMATED, SCHEDULER & CONCURRENCY TESTS PASSED SUCCESSFULLY ===")
    return {
        "success": True,
        "eq_a": eq_a,
        "occ0": occ0,
        "pm_wo0": pm_wo0,
        "findings": [f1_id, f2_id],
        "repair_wo1": repair_wo1,
        "plan_sched": plan_sched,
        "race_results": race_results,
    }


def prepare_b05_browser_test():
    """Seed clean Equipment, Active PM Plan, Due & Postponable PM Occurrences (with started WO for checklist) on shd-test.*."""
    if not frappe.local.site.startswith("shd-test."):
        raise RuntimeError("B05 browser setup requires shd-test.* site")
    from frappe.desk.page.setup_wizard.setup_wizard import disable_future_access, enable_setup_wizard_complete
    from frappe.utils.password import update_password

    ctx = _setup_b05_fixtures()
    frappe.set_user("Administrator")
    for user_email, pwd in ((ctx["tech1"], "Tech@2026"), (ctx["dispatch"], "Dispatch@2026")):
        u = frappe.get_doc("User", user_email)
        u.enabled = 1
        u.user_type = "System User"
        u.save(ignore_permissions=True)
        update_password(user_email, pwd)
    for app_name in frappe.get_installed_apps():
        enable_setup_wizard_complete(app_name)
    disable_future_access()
    frappe.clear_cache()

    today = getdate(ctx["now"])
    eq = _make_equipment(ctx, ctx["customer_a"], ctx["site_a"], "B05-UI", "ACC-R1", "Critical")
    plan = _make_active_plan(ctx, eq, ctx["customer_a"], ctx["site_a"], today - timedelta(days=1), interval_days=30, checklist=[
        {"key": "suction_pressure", "unit": "bar", "min": 0, "max": 12},
        {"key": "vibration", "unit": "mm/s"},
        {"key": "safety_interlock"},
    ])
    # Period 0: Assigned to tech1 + visit Started so technician can execute checklist UI immediately
    occ0 = _call(ctx["dispatch"], "generate_pm", plan=plan, period_key="0")["name"]
    pm_src0 = frappe.db.get_value("SHD Work Source", {"pm_occurrence": occ0})
    pm_wo0 = frappe.db.get_value("SHD Work Order", {"source": pm_src0, "package_key": "PM_MAIN"})
    s0, e0 = _free_tech_slot(ctx["tech1"], ctx["now"] - timedelta(days=4))
    _call(ctx["dispatch"], "assign", work_order_id=pm_wo0, technician=ctx["tech1"],
          starts_at=str(s0), ends_at=str(e0), required_skill="compressor")
    _call(ctx["tech1"], "start_visit", work_order_id=pm_wo0, occurred_at=str(ctx["now"] - timedelta(minutes=30)))

    # Period 1: Scheduled occurrence available for Dispatcher to test postpone_pm & generate_pm
    occ1 = _call(ctx["dispatch"], "generate_pm", plan=plan, period_key="1")["name"]
    frappe.db.commit()

    out = {
        "site": frappe.local.site,
        "equipment": eq,
        "plan": plan,
        "occ_for_tech": occ0,
        "pm_wo_for_tech": pm_wo0,
        "occ_for_dispatch_postpone": occ1,
        "tech_user": ctx["tech1"],
        "dispatch_user": ctx["dispatch"],
    }
    print("B05_BROWSER_READY:", out)
    return out


if __name__ == "__main__":
    run()
