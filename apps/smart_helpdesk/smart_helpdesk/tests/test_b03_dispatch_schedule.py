"""Automated & live MariaDB concurrency tests for Task B03: Lịch điều phối và cập nhật lịch (M03)."""
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from unittest.mock import patch

import frappe
from frappe.utils import get_datetime, now_datetime

from smart_helpdesk.api import execute
from smart_helpdesk.service_queries import check_dispatch_candidates, get_dispatch_schedule


def _call(user, command, key=None, **payload):
    prev = frappe.session.user
    frappe.set_user(user)
    try:
        return execute(command, payload, key or frappe.generate_hash(length=20))
    finally:
        frappe.set_user(prev)


def _setup_b03_fixtures():
    """Provision deterministic isolated B03 dataset on shd-test.* without mutating shared acceptance runs."""
    if not frappe.local.site.startswith("shd-test."):
        raise RuntimeError("B03 tests require a dedicated shd-test.* site")

    from smart_helpdesk.tests.acceptance import (
        COMPANY,
        CUST_A,
        CUST_B,
        CUSTOMER_A,
        CUSTOMER_B,
        DISPATCH,
        KEEPER,
        MANAGER,
        PART,
        TECH,
        WAREHOUSE,
        setup_dataset,
    )

    now = now_datetime().replace(minute=0, second=0, microsecond=0)
    past = now - timedelta(days=2)
    future = now + timedelta(days=30)
    setup_dataset(now, past, future)

    frappe.set_user("Administrator")

    # Add a second active technician (different skill & secondary user) and a scoped Customer-A-only dispatcher
    tech2 = "b03.tech2@example.invalid"
    disp_a = "b03.dispatch.a@example.invalid"
    for email, role in ((tech2, "AIS Field Technician"), (disp_a, "AIS Dispatcher")):
        if not frappe.db.exists("User", email):
            frappe.get_doc({
                "doctype": "User",
                "email": email,
                "first_name": email.split("@")[0],
                "send_welcome_email": 0,
                "roles": [{"role": role}],
            }).insert(ignore_permissions=True)

    # Ensure tech2 has active SHD Technician profile with skill ["electrical"]
    if not frappe.db.exists("SHD Technician", {"user": tech2}):
        _call("Administrator", "register", record_type="SHD Technician", values={
            "company": COMPANY,
            "user": tech2,
            "skills": ["electrical", "compressor"],
            "available_from": past - timedelta(days=30),
            "available_until": future + timedelta(days=30),
        })
    # Ensure a third technician who ONLY has "electrical" (lacks "compressor")
    tech_elec = "b03.tech.elec@example.invalid"
    if not frappe.db.exists("User", tech_elec):
        frappe.get_doc({
            "doctype": "User",
            "email": tech_elec,
            "first_name": "elec",
            "send_welcome_email": 0,
            "roles": [{"role": "AIS Field Technician"}],
        }).insert(ignore_permissions=True)
    if not frappe.db.exists("SHD Technician", {"user": tech_elec}):
        _call("Administrator", "register", record_type="SHD Technician", values={
            "company": COMPANY,
            "user": tech_elec,
            "skills": ["electrical"],
            "available_from": past - timedelta(days=30),
            "available_until": future + timedelta(days=30),
        })

    site_a = frappe.db.get_value("SHD Site", {"customer": CUSTOMER_A, "title": "ACC Factory A"}) or frappe.db.get_value("SHD Site", {"customer": CUSTOMER_A})
    site_b = frappe.db.get_value("SHD Site", {"customer": CUSTOMER_B, "title": "ACC Factory B"}) or frappe.db.get_value("SHD Site", {"customer": CUSTOMER_B})
    eq_a = frappe.db.get_value("SHD Equipment", {"site": site_a, "equipment_code": "ACC-EQ-001"}) or frappe.db.get_value("SHD Equipment", {"site": site_a})
    eq_b = frappe.db.get_value("SHD Equipment", {"site": site_b})
    if not eq_b:
        eq_b = _call("Administrator", "register", record_type="SHD Equipment", values={
            "company": COMPANY, "customer": CUSTOMER_B, "site": site_b,
            "equipment_code": "ACC-EQ-B01", "model": "ACC-R1", "serial_number": "ACC-SER-B01",
        })["name"]

    # Ensure active grants for tech2, tech_elec, and Customer-A-only dispatcher (Service only, NO Inventory)
    for u, res_type, cust, st in (
        (tech2, "All", None, None),
        (tech_elec, "All", None, None),
        (disp_a, "Service", CUSTOMER_A, site_a),
    ):
        flt = {"user": u, "resource_type": res_type, "status": "Active"}
        if cust:
            flt["customer"] = cust
        if not frappe.db.exists("SHD Access Grant", flt):
            vals = {"company": COMPANY, "user": u, "resource_type": res_type, "actions": "read,operate"}
            if cust:
                vals["customer"] = cust
            if st:
                vals["site"] = st
            _call("Administrator", "register", record_type="SHD Access Grant", values=vals)

    # Ensure Agreement for Customer A & B active in [past - 1d, future]
    def ensure_agreement(customer, site, title):
        ag = frappe.db.get_value("SHD Agreement", {"customer": customer, "site": site, "status": "Active", "service_type": "Repair"})
        if ag:
            return ag
        created = _call("Administrator", "register", record_type="SHD Agreement", values={
            "company": COMPANY, "customer": customer, "site": site, "title": title,
            "valid_from": past - timedelta(days=1), "valid_until": future, "service_type": "Repair",
            "policy": {"anchor": "reported_at", "timezone": "Asia/Ho_Chi_Minh", "calendar": "24x7",
                       "response_minutes": 60, "restoration_minutes": 240, "pause_policy": "No pause",
                       "callback_window_hours": 24},
        })["name"]
        _call("Administrator", "activate", record_type="SHD Agreement", name=created)
        return created

    ag_a = ensure_agreement(CUSTOMER_A, site_a, "ACC Agreement A")
    ag_b = ensure_agreement(CUSTOMER_B, site_b, "ACC Agreement B")

    # Find a non-overlapping future window after any existing bookings on TECH / tech2
    max_end = frappe.db.sql("""SELECT MAX(scheduled_end) FROM `tabSHD Work Order`
        WHERE technician IN (%s, %s, %s) AND status NOT IN ('Closed','Cancelled')""", (TECH, tech2, tech_elec))[0][0]
    base_slot = max(now + timedelta(days=2), (frappe.utils.get_datetime(max_end) + timedelta(hours=2)) if max_end else now + timedelta(days=2))
    base_slot = base_slot.replace(minute=0, second=0, microsecond=0)
    # Keep slots safely inside TECH availability (future = now + 30d)
    if base_slot >= future - timedelta(days=2):
        # Clean only prior B03 synthetic WOs if window grew large across many reruns
        base_slot = now + timedelta(days=2)

    frappe.db.commit()
    return {
        "company": COMPANY, "customer_a": CUSTOMER_A, "customer_b": CUSTOMER_B,
        "site_a": site_a, "site_b": site_b, "eq_a": eq_a, "eq_b": eq_b,
        "ag_a": ag_a, "ag_b": ag_b, "warehouse": WAREHOUSE, "part": PART,
        "dispatch": DISPATCH, "manager": MANAGER, "tech1": TECH, "tech2": tech2,
        "tech_elec": tech_elec, "disp_a": disp_a, "cust_a": CUST_A, "cust_b": CUST_B,
        "keeper": KEEPER, "now": now, "past": past, "future": future, "slot_base": base_slot,
    }


def _make_wo(ctx, customer, site, equipment, agreement, subject, package="MAIN"):
    valid_from, valid_until = frappe.db.get_value("SHD Agreement", agreement, ["valid_from", "valid_until"])
    reported = max(get_datetime(valid_from), min(ctx["past"], get_datetime(valid_until) - timedelta(hours=1)))
    req = _call(ctx["dispatch"], "receive_request",
                company=ctx["company"], customer=customer, site=site, equipment=equipment,
                subject=subject, reported_at=str(reported), received_at=str(reported + timedelta(minutes=5)))["name"]
    _call(ctx["dispatch"], "triage", request=req, priority="High", reason="B03 test triage",
          owner=ctx["dispatch"], agreement=agreement)
    inc = frappe.db.get_value("SHD Request", req, "incident")
    wo = _call(ctx["dispatch"], "create_work_order", origin_kind="INCIDENT", origin=inc,
               scope_text=subject, package_key=package)["name"]
    return wo, req, inc


def run():
    print("=== B03 TEST: Setting up isolated fixtures ===")
    ctx = _setup_b03_fixtures()

    slot1_s = ctx["slot_base"] + timedelta(hours=1)
    slot1_e = slot1_s + timedelta(hours=2)
    slot2_s = slot1_e + timedelta(hours=1)
    slot2_e = slot2_s + timedelta(hours=2)

    # Clear leftover synthetic bookings on tech1/tech2/tech_elec for this exact test slot window
    frappe.flags.shd_install = True
    try:
        old = frappe.get_all("SHD Work Order", filters={"scope": ["like", "B03 %"]}, pluck="name")
        if old:
            frappe.db.sql("UPDATE `tabSHD Work Order` SET status='Cancelled' WHERE name IN %s", [tuple(old)])
            frappe.db.commit()
    finally:
        frappe.flags.shd_install = False

    wo1, req1, _ = _make_wo(ctx, ctx["customer_a"], ctx["site_a"], ctx["eq_a"], ctx["ag_a"], "B03 WO1 Sua may nen khi")
    wo2, req2, _ = _make_wo(ctx, ctx["customer_a"], ctx["site_a"], ctx["eq_a"], ctx["ag_a"], "B03 WO2 Kiem tra duong ong")
    wo3, _, _ = _make_wo(ctx, ctx["customer_a"], ctx["site_a"], ctx["eq_a"], ctx["ag_a"], "B03 WO3 Can vat tu")
    wo_b, _, _ = _make_wo(ctx, ctx["customer_b"], ctx["site_b"], ctx["eq_b"], ctx["ag_b"], "B03 WOB Khach B rieng biet")

    # Test 1: Pre-check candidates + Valid assign + Idempotent retry + Conflict retry
    print("--- Test 1: Precheck candidates, Valid Assign, Retry & Idempotency Conflict ---")
    frappe.set_user(ctx["dispatch"])
    pre = check_dispatch_candidates(wo1, str(slot1_s), str(slot1_e), "compressor")
    assert pre["contract_version"] == "1.0"
    assert pre["data"]["wo_assignable"] is True
    cand_map = {c["technician"]: c for c in pre["data"]["candidates"]}
    assert cand_map[ctx["tech1"]]["eligible"] is True
    assert cand_map[ctx["tech_elec"]]["eligible"] is False
    assert cand_map[ctx["tech_elec"]]["has_skill"] is False
    with patch("smart_helpdesk.service_queries._get_ic02_provider",
               return_value=lambda **_: {"contract_version": "1.0", "data": {"items": []}}):
        invalid_read = check_dispatch_candidates(wo1, str(slot1_s), str(slot1_e), "compressor")["data"]
    assert invalid_read["material_readiness"]["status"] == "RESOURCE_UNAVAILABLE"
    assert all(not candidate["eligible"] for candidate in invalid_read["candidates"])

    # Assign failing: lacking skill
    lacks_skill = False
    try:
        _call(ctx["dispatch"], "assign", work_order_id=wo1, technician=ctx["tech_elec"],
              starts_at=str(slot1_s), ends_at=str(slot1_e), required_skill="compressor")
    except frappe.ValidationError as err:
        lacks_skill = "skill" in str(err).lower()
    assert lacks_skill, "Must reject technician lacking required skill"

    # Assign failing: outside availability window
    out_of_avail = False
    tech1_avail_until = frappe.utils.get_datetime(frappe.db.get_value("SHD Technician", {"user": ctx["tech1"]}, "available_until"))
    too_far_s = tech1_avail_until + timedelta(days=2)
    too_far_e = too_far_s + timedelta(hours=2)
    try:
        _call(ctx["dispatch"], "assign", work_order_id=wo1, technician=ctx["tech1"],
              starts_at=str(too_far_s), ends_at=str(too_far_e), required_skill="compressor")
    except frappe.ValidationError as err:
        out_of_avail = "unavailable" in str(err).lower()
    assert out_of_avail, "Must reject slot outside technician availability"

    # Valid assign with expected_revision=1 and stable idempotency_key
    assign_key = "b03-assign-wo1-" + frappe.generate_hash(length=10)
    res1 = _call(ctx["dispatch"], "assign", key=assign_key, work_order_id=wo1, technician=ctx["tech1"],
                 starts_at=str(slot1_s), ends_at=str(slot1_e), required_skill="compressor", expected_revision=1)
    assert res1["status"] == "Assigned"
    assert res1["revision"] == 2

    # Safe retry with same key & payload replays identically without incrementing revision
    replay = _call(ctx["dispatch"], "assign", key=assign_key, work_order_id=wo1, technician=ctx["tech1"],
                   starts_at=str(slot1_s), ends_at=str(slot1_e), required_skill="compressor", expected_revision=1)
    assert replay == res1

    # Same key with changed payload triggers IDEMPOTENCY_CONFLICT
    idem_conflict = False
    try:
        _call(ctx["dispatch"], "assign", key=assign_key, work_order_id=wo1, technician=ctx["tech2"],
              starts_at=str(slot1_s), ends_at=str(slot1_e), required_skill="compressor", expected_revision=1)
    except frappe.ValidationError as err:
        idem_conflict = "IDEMPOTENCY_CONFLICT" in str(err)
    assert idem_conflict, "Changed payload with same key must throw IDEMPOTENCY_CONFLICT"
    print("PASS: Precheck, skill/availability validation, valid assign, and idempotency verified.")

    # Test 2: Occupied slot blocked + Stale expected_revision blocked + Reschedule frees old slot
    print("--- Test 2: Occupied slot blocked, Stale UI version blocked, Reschedule frees old slot ---")
    occupied = False
    try:
        _call(ctx["dispatch"], "assign", work_order_id=wo2, technician=ctx["tech1"],
              starts_at=str(slot1_s + timedelta(minutes=30)), ends_at=str(slot1_e + timedelta(minutes=30)),
              required_skill="compressor")
    except frappe.ValidationError as err:
        occupied = "already booked" in str(err).lower()
    assert occupied, "Must reject overlapping slot on already-booked technician"

    # Stale expected_revision (passing 1 when WO1 is already rev 2)
    stale_blocked = False
    try:
        _call(ctx["dispatch"], "assign", work_order_id=wo1, technician=ctx["tech2"],
              starts_at=str(slot2_s), ends_at=str(slot2_e), required_skill="compressor", expected_revision=1)
    except frappe.ValidationError as err:
        stale_blocked = "STALE_VERSION" in str(err)
    assert stale_blocked, "Stale expected_revision must reject overwrite with STALE_VERSION"

    # Failed reschedule keeps original booking intact
    try:
        _call(ctx["dispatch"], "assign", work_order_id=wo1, technician=ctx["tech_elec"],
              starts_at=str(slot2_s), ends_at=str(slot2_e), required_skill="compressor", expected_revision=2)
    except frappe.ValidationError:
        pass
    wo1_doc = frappe.get_doc("SHD Work Order", wo1)
    assert wo1_doc.technician == ctx["tech1"] and wo1_doc.revision == 2, "Failed reschedule must preserve old booking"

    # Valid reschedule: move WO1 from tech1 [slot1] -> tech2 [slot2]
    res_move = _call(ctx["dispatch"], "assign", work_order_id=wo1, technician=ctx["tech2"],
                     starts_at=str(slot2_s), ends_at=str(slot2_e), required_skill="compressor", expected_revision=2)
    assert res_move["revision"] == 3

    # Old slot1 on tech1 MUST now be free for WO2!
    res_wo2 = _call(ctx["dispatch"], "assign", work_order_id=wo2, technician=ctx["tech1"],
                    starts_at=str(slot1_s), ends_at=str(slot1_e), required_skill="compressor", expected_revision=1)
    assert res_wo2["status"] == "Assigned"
    print("PASS: Stale version protection, rollback preservation, and old-slot release verified.")

    # Test 3: Material readiness guard & IC-02 fallback check (shortage & expired hold)
    print("--- Test 3: Material readiness enforcement & expiry guard ---")
    _call(ctx["dispatch"], "declare_materials", work_order_id=wo3,
          requirements=[{"item": ctx["part"], "warehouse": ctx["warehouse"], "quantity": "1"}])
    # Ensure no unreserved assign succeeds
    mat_blocked = False
    try:
        _call(ctx["dispatch"], "assign", work_order_id=wo3, technician=ctx["tech1"],
              starts_at=str(slot2_s), ends_at=str(slot2_e), required_skill="compressor")
    except frappe.ValidationError as err:
        mat_blocked = "not reserved" in str(err).lower()
    assert mat_blocked, "Must reject assign when declared material is not reserved through slot end"

    # Ensure available stock (actual - held) >= 1, then create a hold that expires BEFORE slot2_e (should still block!)
    from smart_helpdesk.inventory import held
    actual_qty = float(frappe.db.get_value("Bin", {"item_code": ctx["part"], "warehouse": ctx["warehouse"]}, "actual_qty") or 0)
    avail_qty = actual_qty - float(held(ctx["part"], ctx["warehouse"]))
    if avail_qty < 1:
        frappe.set_user("Administrator")
        se = frappe.get_doc({
            "doctype": "Stock Entry", "stock_entry_type": "Material Receipt", "company": ctx["company"],
            "items": [{"item_code": ctx["part"], "t_warehouse": ctx["warehouse"], "qty": 2, "basic_rate": 100}],
        })
        se.insert(ignore_permissions=True)
        se.submit()
    hold_short = _call(ctx["dispatch"], "reserve", work_order_id=wo3, item=ctx["part"],
                       warehouse=ctx["warehouse"], quantity="1", expires_at=str(slot2_s + timedelta(minutes=15)))["name"]
    frappe.set_user(ctx["dispatch"])
    pre_short = check_dispatch_candidates(wo3, str(slot2_s), str(slot2_e), "compressor")
    assert pre_short["data"]["material_readiness"]["ready"] is False
    assert float(pre_short["data"]["material_readiness"]["items"][0]["expired_before_needed_at_qty"]) == 1.0
    expired_blocked = False
    try:
        _call(ctx["dispatch"], "assign", work_order_id=wo3, technician=ctx["tech1"],
              starts_at=str(slot2_s), ends_at=str(slot2_e), required_skill="compressor")
    except frappe.ValidationError:
        expired_blocked = True
    assert expired_blocked, "Must reject assign when reservation expires before scheduled_end"
    _call(ctx["dispatch"], "release_reservation", reservation=hold_short, reason="Need longer expiry window")

    # Reserve past slot2_e -> assign succeeds
    _call(ctx["dispatch"], "reserve", work_order_id=wo3, item=ctx["part"],
          warehouse=ctx["warehouse"], quantity="1", expires_at=str(slot2_e + timedelta(hours=4)))
    res_wo3 = _call(ctx["dispatch"], "assign", work_order_id=wo3, technician=ctx["tech1"],
                    starts_at=str(slot2_s), ends_at=str(slot2_e), required_skill="compressor")
    assert res_wo3["status"] == "Assigned"
    print("PASS: Material readiness & reservation expiry guard enforced.")

    # Test 4: Workflow restriction (In progress cannot be reassigned)
    print("--- Test 4: Workflow boundary (In progress cannot be reassigned) ---")
    # Move slot of WO3 to past to start_visit legitimately (cannot start future visit per timestamp() check)
    past_s = ctx["now"] - timedelta(minutes=30)
    past_e = ctx["now"] + timedelta(minutes=30)
    _call(ctx["dispatch"], "assign", work_order_id=wo3, technician=ctx["tech1"],
          starts_at=str(past_s), ends_at=str(past_e), required_skill="compressor")
    _call(ctx["tech1"], "start_visit", work_order_id=wo3, occurred_at=str(ctx["now"] - timedelta(minutes=5)))
    in_prog_blocked = False
    try:
        _call(ctx["dispatch"], "assign", work_order_id=wo3, technician=ctx["tech2"],
              starts_at=str(slot2_s), ends_at=str(slot2_e), required_skill="compressor")
    except frappe.ValidationError as err:
        in_prog_blocked = "planned work order" in str(err).lower()
    assert in_prog_blocked, "Must NOT allow reassigning In progress work order"
    print("PASS: In progress WO reassignment properly refused per workflow contract.")

    # Test 5: Time-bounded schedule query + Role & Scope Security
    print("--- Test 5: Time-bounded query, Permissions & Cross-customer Isolation ---")
    frappe.set_user(ctx["dispatch"])
    win_d1 = str(slot1_s.date())
    sched = get_dispatch_schedule(start_date=win_d1, end_date=str(slot2_e.date()))
    assert sched["contract_version"] == "1.0"
    b_ids = {b["work_order"] for b in sched["data"]["bookings"]}
    assert wo1 in b_ids and wo2 in b_ids
    # Out-of-window query (10 days after slot2) must NOT return slot1/slot2 bookings
    far_sched = get_dispatch_schedule(start_date=str((slot2_e + timedelta(days=10)).date()),
                                      end_date=str((slot2_e + timedelta(days=11)).date()))
    assert wo1 not in {b["work_order"] for b in far_sched["data"]["bookings"]}

    # Scoped Customer-A-only Dispatcher cannot see Customer B WOs or leak warehouse stock
    frappe.set_user(ctx["disp_a"])
    sched_a = get_dispatch_schedule(start_date=win_d1, end_date=str(slot2_e.date()))
    all_a_ids = {b["work_order"] for b in sched_a["data"]["bookings"] + sched_a["data"]["unassigned_work_orders"]}
    assert wo_b not in all_a_ids, "Customer-A dispatcher must NOT see Customer B work orders"
    # Tampering attempt: request Customer B explicitly
    tamper_a = get_dispatch_schedule(start_date=win_d1, end_date=str(slot2_e.date()), customer=ctx["customer_b"])
    assert tamper_a["data"]["bookings"] == [] and tamper_a["data"]["unassigned_work_orders"] == []
    # Scoped dispatcher without Inventory grant sees RESOURCE_UNAVAILABLE for wo3 (not stock qty)
    wo3_card = next((w for w in sched_a["data"]["bookings"] + sched_a["data"]["unassigned_work_orders"] if w["work_order"] == wo3), None)
    if wo3_card:
        assert wo3_card["material_readiness"]["status"] == "RESOURCE_UNAVAILABLE"

    # Field technician sees only own assigned WOs, cannot see SHD Technician roster, cannot assign
    frappe.set_user(ctx["tech1"])
    sched_t = get_dispatch_schedule(start_date=str(past_s.date()), end_date=str(slot2_e.date()))
    assert sched_t["data"]["capabilities"]["can_assign"] is False
    assert sched_t["data"]["technicians"] == [], "SHD Technician is INTERNAL; field tech must not read roster"
    assert all(b["technician"] == ctx["tech1"] for b in sched_t["data"]["bookings"])
    tech_assign_denied = False
    try:
        _call(ctx["tech1"], "assign", work_order_id=wo1, technician=ctx["tech1"],
              starts_at=str(slot1_s), ends_at=str(slot1_e), required_skill="compressor")
    except frappe.PermissionError:
        tech_assign_denied = True
    assert tech_assign_denied, "Field technician must not be allowed to execute assign"

    # Customer Portal, Warehouse Keeper & Guest must be denied schedule access
    for denied_user in ("Guest", ctx["cust_a"], ctx["cust_b"], ctx["keeper"]):
        frappe.set_user(denied_user)
        denied = False
        try:
            get_dispatch_schedule(start_date=win_d1, end_date=win_d1)
        except frappe.PermissionError:
            denied = True
        assert denied, f"User {denied_user} must be denied get_dispatch_schedule"
    print("PASS: Permissions, time-window bounding and cross-customer isolation verified.")

    # Test 6: LIVE MariaDB Two-Connection Concurrency Tests
    print("--- Test 6: Live MariaDB Concurrency (double-book race + stale-WO race) ---")
    frappe.set_user("Administrator")
    race_wo_a, _, _ = _make_wo(ctx, ctx["customer_a"], ctx["site_a"], ctx["eq_a"], ctx["ag_a"], "B03 Race WO A")
    race_wo_b, _, _ = _make_wo(ctx, ctx["customer_a"], ctx["site_a"], ctx["eq_a"], ctx["ag_a"], "B03 Race WO B")
    race_wo_same, _, _ = _make_wo(ctx, ctx["customer_a"], ctx["site_a"], ctx["eq_a"], ctx["ag_a"], "B03 Race Same WO")
    frappe.db.commit()

    race_s = slot2_e + timedelta(hours=3)
    race_e = race_s + timedelta(hours=2)
    site, sites_path = frappe.local.site, frappe.local.sites_path

    # 6a: Two dispatchers contend for the SAME technician & overlapping slot on two different WOs
    barrier_slot = threading.Barrier(2)

    def contend_same_slot(wo_name):
        frappe.init(site=site, sites_path=sites_path)
        frappe.connect()
        frappe.set_user(ctx["dispatch"])
        try:
            barrier_slot.wait(timeout=15)
            out = execute("assign", {
                "work_order_id": wo_name, "technician": ctx["tech1"],
                "starts_at": str(race_s), "ends_at": str(race_e), "required_skill": "compressor",
            }, "b03-race-slot-" + wo_name)
            frappe.db.commit()
            return {"outcome": "Assigned", "wo": out["name"]}
        except frappe.ValidationError as err:
            frappe.db.rollback()
            return {"outcome": "Rejected", "reason": str(err)}
        finally:
            frappe.destroy()

    with ThreadPoolExecutor(max_workers=2) as pool:
        slot_outcomes = list(pool.map(contend_same_slot, [race_wo_a, race_wo_b]))
    assert sorted(o["outcome"] for o in slot_outcomes) == ["Assigned", "Rejected"], (
        f"Expected 1 Assigned and 1 Rejected in slot race, got {slot_outcomes}"
    )

    # 6b: Two dispatchers contend to assign the SAME Work Order simultaneously with expected_revision=1
    barrier_wo = threading.Barrier(2)
    race_same_s = race_e + timedelta(hours=2)
    race_same_e = race_same_s + timedelta(hours=2)

    def contend_same_wo(target_tech):
        frappe.init(site=site, sites_path=sites_path)
        frappe.connect()
        frappe.set_user(ctx["dispatch"])
        try:
            barrier_wo.wait(timeout=15)
            out = execute("assign", {
                "work_order_id": race_wo_same, "technician": target_tech,
                "starts_at": str(race_same_s), "ends_at": str(race_same_e),
                "required_skill": "compressor", "expected_revision": 1,
            }, "b03-race-same-" + race_wo_same + "-" + target_tech)
            frappe.db.commit()
            return {"outcome": "Assigned", "tech": target_tech, "rev": out["revision"]}
        except frappe.ValidationError as err:
            frappe.db.rollback()
            return {"outcome": "Rejected", "reason": str(err)}
        finally:
            frappe.destroy()

    with ThreadPoolExecutor(max_workers=2) as pool:
        wo_outcomes = list(pool.map(contend_same_wo, [ctx["tech1"], ctx["tech2"]]))
    assert sorted(o["outcome"] for o in wo_outcomes) == ["Assigned", "Rejected"], (
        f"Expected 1 Assigned and 1 Rejected in same-WO race, got {wo_outcomes}"
    )
    rejected_wo = next(o for o in wo_outcomes if o["outcome"] == "Rejected")
    assert "STALE_VERSION" in rejected_wo["reason"], f"Expected STALE_VERSION rejection, got {rejected_wo}"
    print(f"PASS: Live MariaDB races resolved cleanly: slot={slot_outcomes}, same_wo={wo_outcomes}")
    print("=== ALL B03 ACCEPTANCE & CONCURRENCY TESTS PASSED SUCCESSFULLY ===")
    return {
        "success": True,
        "documents": {"wo1": wo1, "wo2": wo2, "wo3": wo3, "wo_b": wo_b, "race_wo_a": race_wo_a, "race_wo_b": race_wo_b, "race_wo_same": race_wo_same},
        "slot_race": slot_outcomes,
        "same_wo_race": wo_outcomes,
    }


def prepare_browser_test():
    """Seed clean Dispatcher credentials + 1 Assigned & 1 Planned WO inside today/+2d window on shd-test.*."""
    if not frappe.local.site.startswith("shd-test."):
        raise RuntimeError("Browser smoke setup requires shd-test.* site")
    from frappe.utils.password import check_password, update_password

    ctx = _setup_b03_fixtures()
    frappe.set_user("Administrator")
    u = frappe.get_doc("User", ctx["dispatch"])
    u.enabled = 1
    u.user_type = "System User"
    u.new_password = "Dispatch@2026"
    u.save(ignore_permissions=True)
    update_password(ctx["dispatch"], "Dispatch@2026")
    from frappe.desk.page.setup_wizard.setup_wizard import disable_future_access, enable_setup_wizard_complete
    for app_name in frappe.get_installed_apps():
        enable_setup_wizard_complete(app_name)
    disable_future_access()
    frappe.clear_cache()
    frappe.db.commit()
    print("VERIFIED_PASSWORD_FOR:", check_password(ctx["dispatch"], "Dispatch@2026"), "SETUP_COMPLETE:", frappe.is_setup_complete())

    tomorrow_s = (ctx["now"] + timedelta(days=1)).replace(hour=9, minute=0, second=0, microsecond=0)
    tomorrow_e = tomorrow_s + timedelta(hours=2)

    frappe.flags.shd_install = True
    try:
        old = frappe.get_all("SHD Work Order", filters={"scope": ["like", "B03 Browser %"]}, pluck="name")
        if old:
            frappe.db.sql("UPDATE `tabSHD Work Order` SET status='Cancelled' WHERE name IN %s", [tuple(old)])
    finally:
        frappe.flags.shd_install = False

    wo_assigned, _, _ = _make_wo(ctx, ctx["customer_a"], ctx["site_a"], ctx["eq_a"], ctx["ag_a"], "B03 Browser Occupied Slot")
    _call(ctx["dispatch"], "assign", work_order_id=wo_assigned, technician=ctx["tech1"],
          starts_at=str(tomorrow_s), ends_at=str(tomorrow_e), required_skill="compressor")
    wo_planned, _, _ = _make_wo(ctx, ctx["customer_a"], ctx["site_a"], ctx["eq_a"], ctx["ag_a"], "B03 Browser Planned Task")
    frappe.db.commit()
    info = {
        "site": frappe.local.site,
        "dispatcher_user": ctx["dispatch"],
        "wo_assigned": wo_assigned,
        "wo_planned": wo_planned,
        "occupied_slot_start": str(tomorrow_s)[:16].replace(" ", "T"),
        "occupied_slot_end": str(tomorrow_e)[:16].replace(" ", "T"),
        "tech1": ctx["tech1"],
        "tech2": ctx["tech2"],
    }
    print("BROWSER_SMOKE_READY:", info)
    return info


if __name__ == "__main__":
    run()
