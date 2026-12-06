"""Automated acceptance, stock, private-file & security tests for Task B04: Luong KTV va bang chung hien truong."""
import base64
from datetime import timedelta

import frappe
from frappe.utils import now_datetime

from smart_helpdesk.api import execute
from smart_helpdesk.service_queries import (
    get_evidence_files,
    get_technician_workspace,
    upload_evidence,
)

TINY_PNG_B64 = base64.b64encode(
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\nIDATx\x9cc`\x00\x00\x00\x02\x00\x01H\xaf\xa4q\x00\x00\x00\x00IEND\xaeB`\x82"
).decode("ascii")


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


def _ensure_bin_stock(item_code, warehouse, company, min_qty=5):
    from smart_helpdesk.inventory import held

    qty = float(frappe.db.get_value("Bin", {"item_code": item_code, "warehouse": warehouse}, "actual_qty") or 0)
    held_qty = float(held(item_code, warehouse) or 0)
    avail = qty - held_qty
    if avail >= min_qty:
        return
    prev = frappe.session.user
    frappe.set_user("Administrator")
    try:
        se = frappe.get_doc({
            "doctype": "Stock Entry",
            "stock_entry_type": "Material Receipt",
            "company": company,
            "items": [{
                "item_code": item_code,
                "t_warehouse": warehouse,
                "qty": min_qty - avail + 5,
                "basic_rate": 50,
            }],
        })
        se.insert(ignore_permissions=True)
        se.submit()
    finally:
        frappe.set_user(prev)


def _setup_b04_fixtures():
    if not frappe.local.site.startswith("shd-test."):
        raise RuntimeError("B04 tests require a dedicated shd-test.* site")

    from smart_helpdesk.tests.test_b03_dispatch_schedule import _setup_b03_fixtures

    ctx = _setup_b03_fixtures()
    frappe.set_user("Administrator")
    _ensure_bin_stock(ctx["part"], ctx["warehouse"], ctx["company"], min_qty=8)

    # Keep test site grants/authorities/agreements/technicians valid regardless of clock drift
    frappe.flags.shd_install = True
    try:
        old = frappe.get_all("SHD Work Order", filters={"scope": ["like", "B04 %"], "status": ["not in", ["Closed", "Cancelled"]]}, pluck="name")
        if old:
            frappe.db.sql("UPDATE `tabSHD Work Order` SET status='Cancelled' WHERE name IN %s", [tuple(old)])
        for auth in frappe.get_all("SHD Contact Authority", filters={"user": ctx["cust_a"], "site": ctx["site_a"], "status": "Active"}, pluck="name"):
            frappe.db.set_value("SHD Contact Authority", auth, {
                "valid_from": str(ctx["past"] - timedelta(days=1)),
                "valid_until": str(ctx["future"]),
            })
        for tech_name in frappe.get_all("SHD Technician", filters={"status": "Active"}, pluck="name"):
            frappe.db.set_value("SHD Technician", tech_name, {
                "available_from": str(ctx["past"] - timedelta(days=30)),
                "available_until": str(ctx["future"] + timedelta(days=30)),
            })
    finally:
        frappe.flags.shd_install = False

    frappe.db.commit()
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
    raise AssertionError("No free technician slot in fixture window")


def _make_assigned_wo(ctx, subject, slot_offset_hours=0, reserve_qty=0, with_estimate=False, approve_estimate=True, expired_res=False):
    from smart_helpdesk.tests.acceptance import ACCOUNTING, CUST_A

    reported = ctx["now"] - timedelta(hours=12)
    req = _call(ctx["dispatch"], "receive_request",
                company=ctx["company"], customer=ctx["customer_a"], site=ctx["site_a"], equipment=ctx["eq_a"],
                subject=subject, reported_at=str(reported), received_at=str(reported + timedelta(minutes=5)))["name"]
    _call(ctx["dispatch"], "triage", request=req, priority="High", reason="B04 triage",
          owner=ctx["dispatch"], agreement=ctx["ag_a"])
    inc = frappe.db.get_value("SHD Request", req, "incident")
    _call(ctx["dispatch"], "acknowledge", request=req, response="Assigned technician",
          occurred_at=str(reported + timedelta(minutes=10)))
    wo = _call(ctx["dispatch"], "create_work_order", origin_kind="INCIDENT", origin=inc,
               scope_text=subject, package_key="MAIN")["name"]

    est_name = None
    if with_estimate:
        est = _call(ACCOUNTING, "propose_estimate", work_order_id=wo,
                    lines=[{"item": ctx["part"], "quantity": str(reserve_qty or 1), "rate": "150"}],
                    currency="VND", expires_at=str(ctx["future"]))
        est_name = est["name"]
        if approve_estimate:
            binding = frappe.db.get_value("SHD Estimate", est_name, "binding_hash")
            _call(CUST_A, "decide_estimate", estimate=est_name, binding_hash=binding,
                  approve=True, reason="Approved for repair")

    res_name = None
    if reserve_qty > 0:
        _call(ctx["dispatch"], "declare_materials", work_order_id=wo,
              requirements=[{"item": ctx["part"], "warehouse": ctx["warehouse"], "quantity": str(reserve_qty)}])
        exp_at = (ctx["now"] - timedelta(minutes=5)) if expired_res else ctx["future"]
        # Reserve requires expires_at > now during reserve; for expired_res we age it post-reserve under install flag
        res = _call(ctx["keeper"], "reserve", work_order_id=wo, item=ctx["part"],
                    warehouse=ctx["warehouse"], quantity=str(reserve_qty),
                    expires_at=str(ctx["now"] + timedelta(hours=2) if expired_res else exp_at))
        res_name = res["name"]
        if expired_res:
            frappe.flags.shd_install = True
            try:
                frappe.db.set_value("SHD Reservation", res_name, "expires_at", str(ctx["now"] - timedelta(minutes=1)))
            finally:
                frappe.flags.shd_install = False

    # Use past window offset by days+40.. to avoid colliding with future dispatch schedule slots
    s_start, s_end = _free_tech_slot(ctx["tech1"], ctx["now"] - timedelta(days=5) + timedelta(hours=slot_offset_hours))
    _call(ctx["dispatch"], "assign", work_order_id=wo, technician=ctx["tech1"],
          starts_at=str(s_start), ends_at=str(s_end), required_skill="compressor")
    return {"request": req, "incident": inc, "work_order": wo, "reservation": res_name, "estimate": est_name}


def run():
    ctx = _setup_b04_fixtures()
    tech1 = ctx["tech1"]
    tech2 = ctx["tech2"]
    cust_a = ctx["cust_a"]
    cust_b = ctx["cust_b"]

    # ------------------------------------------------------------------
    # 1. Full single-visit technician lifecycle + stock consume + private files + D06 gate
    # ------------------------------------------------------------------
    bundle = _make_assigned_wo(ctx, "B04 Compressor Seal Repair", slot_offset_hours=0, reserve_qty=1, with_estimate=True, approve_estimate=True)
    wo1 = bundle["work_order"]
    res1 = bundle["reservation"]
    req1 = bundle["request"]
    inc1 = bundle["incident"]

    bin_before = float(frappe.db.get_value("Bin", {"item_code": ctx["part"], "warehouse": ctx["warehouse"]}, "actual_qty") or 0)

    frappe.set_user(tech1)
    try:
        ws0 = get_technician_workspace(work_order_id=wo1)
    finally:
        frappe.set_user("Administrator")

    assert ws0["contract_version"] == "1.0" and ws0["data"]["is_pure_technician"] is True
    detail0 = ws0["data"]["detail"]
    assert detail0["work_order"]["work_order"] == wo1
    assert detail0["workflow_state"]["can_start_visit"] is True
    assert detail0["workflow_state"]["can_consume_material"] is False
    assert detail0["workflow_state"]["can_accept_work"] is False
    # D06: Never expose financial amounts/rates/lines in technician estimate gate
    assert detail0["estimate_gate"]["has_estimate"] is True
    assert "amount" not in detail0["estimate_gate"] and "lines" not in detail0["estimate_gate"] and "rate" not in detail0["estimate_gate"]

    t_v1_start = ctx["now"] - timedelta(hours=4)
    t_v1_end = ctx["now"] - timedelta(hours=2, minutes=30)
    t_restore = ctx["now"] - timedelta(minutes=15)

    # Start Visit 1 + verify idempotency
    idem_start = f"b04-start-{frappe.generate_hash(length=10)}"
    v1_doc = _call(tech1, "start_visit", key=idem_start, work_order_id=wo1, occurred_at=str(t_v1_start))
    v1_retry = _call(tech1, "start_visit", key=idem_start, work_order_id=wo1, occurred_at=str(t_v1_start))
    assert v1_doc["name"] == v1_retry["name"]
    v1 = v1_doc["name"]

    # Idempotency conflict check with same key + different payload
    conflict_err = _expect_fail(_call, tech1, "start_visit", key=idem_start, work_order_id=wo1, occurred_at=str(t_v1_start + timedelta(minutes=1)))
    assert "IDEMPOTENCY_CONFLICT" in conflict_err, conflict_err

    # log_time BEFORE visit ends must fail
    err_log_early = _expect_fail(_call, tech1, "log_time", visit=v1, hours=0.5, billable_hours=0.5, work_kind="Labor")
    assert err_log_early

    # Consume 1 qty from reservation -> real Stock Entry + Bin decrement
    mat_use = _call(tech1, "consume", reservation=res1, visit=v1, quantity="1")
    assert mat_use["stock_entry"]
    se_type = frappe.db.get_value("Stock Entry", mat_use["stock_entry"], "stock_entry_type")
    assert se_type == "Material Issue", se_type
    bin_after = float(frappe.db.get_value("Bin", {"item_code": ctx["part"], "warehouse": ctx["warehouse"]}, "actual_qty") or 0)
    assert bin_after == bin_before - 1.0, (bin_before, bin_after)

    # Technician CANNOT call release_reservation (Keeper/Dispatcher only)
    err_rel = _expect_fail(_call, tech1, "release_reservation", reservation=res1, reason="Tech shouldn't release")
    assert err_rel

    # Upload Private Evidence File attached to Visit 1
    frappe.set_user(tech1)
    try:
        up1 = upload_evidence(
            attached_to_doctype="SHD Visit",
            attached_to_name=v1,
            is_private=1,
            content_base64=TINY_PNG_B64,
            file_name="seal_before.png",
        )
    finally:
        frappe.set_user("Administrator")
    f1 = up1["data"]["file"]
    assert f1["is_private"] == 1 and f1["file_url"].startswith("/private/files/"), f1

    # Restore while Visit 1 is still Started MUST fail
    err_restore_active = _expect_fail(_call, tech1, "restore", work_order_id=wo1,
                                      criteria="Still started", measurements=[{"metric": "p", "value": "8"}], occurred_at=str(t_restore))
    assert err_restore_active

    # Finish Visit 1 as Completed
    _call(tech1, "finish_visit", visit=v1, outcome="Seal replaced and tested",
          evidence={"summary": "Replaced primary seal", "photo": f1["file_name"]},
          occurred_at=str(t_v1_end), completed=True)

    # Consume on finished visit MUST fail
    err_consume_done = _expect_fail(_call, tech1, "consume", reservation=res1, visit=v1, quantity="1")
    assert err_consume_done

    # Log Time > duration must fail
    err_log_over = _expect_fail(_call, tech1, "log_time", visit=v1, hours=5.0, billable_hours=5.0, work_kind="Labor")
    assert err_log_over

    # Valid Log Time on Visit 1
    tl1 = _call(tech1, "log_time", visit=v1, hours=1.0, billable_hours=0.75, work_kind="Labor")["name"]
    assert tl1

    # Record Technical Restoration (restore)
    restored = _call(tech1, "restore", work_order_id=wo1, criteria="Pressure held at 8 bar",
                     measurements=[{"metric": "pressure", "value": "8.0", "unit": "bar"}],
                     occurred_at=str(t_restore))
    assert restored["status"] == "Technically complete", restored
    assert frappe.db.get_value("SHD Work Order", wo1, "accepted_at") is None
    assert frappe.db.get_value("SHD Request", req1, "status") == "Restored"

    # Technician CANNOT accept work on customer's behalf or close request
    assert _expect_fail(_call, tech1, "accept_work", work_order_id=wo1, evidence="self accept", occurred_at=str(ctx["now"]))
    assert _expect_fail(_call, tech1, "close_request", request=req1, reason="self close")

    # Verify workspace payload does NOT leak unit_cost or cost_rate AND separates restore from accept
    frappe.set_user(tech1)
    try:
        ws1 = get_technician_workspace(work_order_id=wo1)
    finally:
        frappe.set_user("Administrator")
    d1 = ws1["data"]["detail"]
    assert d1["workflow_state"]["awaiting_customer_acceptance"] is True
    assert d1["workflow_state"]["can_accept_work"] is False
    for vis in d1["visits"]:
        for mu in vis["material_uses"]:
            assert "unit_cost" not in mu, mu
        for tl in vis["time_logs"]:
            assert "cost_rate" not in tl, tl
    assert len(d1["visits"][0]["attachments"]) == 1

    # Customer accepts work separately -> Accepted
    acc_res = _call(cust_a, "accept_work", work_order_id=wo1, evidence="Verified working on site",
                    occurred_at=str(ctx["now"] - timedelta(minutes=5)))
    assert acc_res["status"] == "Customer accepted", acc_res
    assert frappe.db.get_value("SHD Work Order", wo1, "accepted_at") is not None

    # ------------------------------------------------------------------
    # 1b. Multi-visit flow (Visit 1 Incomplete -> Visit 2 Completed -> Restore)
    # ------------------------------------------------------------------
    mv_bundle = _make_assigned_wo(ctx, "B04 Multi-Visit Inspection", slot_offset_hours=3, reserve_qty=0)
    wo_mv = mv_bundle["work_order"]
    mv1 = _call(tech1, "start_visit", work_order_id=wo_mv, occurred_at=str(ctx["now"] - timedelta(hours=3)))["name"]
    _call(tech1, "finish_visit", visit=mv1, outcome="Needs follow-up calibration",
          evidence={"summary": "Preliminary inspection"}, occurred_at=str(ctx["now"] - timedelta(hours=2)), completed=False)
    # Restore without any Completed visit MUST fail
    err_restore_inc = _expect_fail(_call, tech1, "restore", work_order_id=wo_mv,
                                   criteria="Not ready", measurements=[{"metric": "p", "value": "8"}], occurred_at=str(t_restore))
    assert err_restore_inc
    _call(tech1, "log_time", visit=mv1, hours=0.5, billable_hours=0.5, work_kind="Labor")

    mv2 = _call(tech1, "start_visit", work_order_id=wo_mv, occurred_at=str(ctx["now"] - timedelta(hours=1, minutes=30)))["name"]
    frappe.set_user(tech1)
    try:
        up2 = upload_evidence(
            attached_to_doctype="SHD Visit",
            attached_to_name=mv2,
            is_private=1,
            content_base64=base64.b64encode(b"pressure=8.0 bar\nstatus=PASS\n").decode("ascii"),
            file_name="test_report.txt",
        )
    finally:
        frappe.set_user("Administrator")
    f2 = up2["data"]["file"]
    _call(tech1, "finish_visit", visit=mv2, outcome="Final calibration passed",
          evidence={"summary": "All checks passed", "file": f2["file_name"]},
          occurred_at=str(ctx["now"] - timedelta(minutes=30)), completed=True)
    _call(tech1, "log_time", visit=mv2, hours=0.5, billable_hours=0.5, work_kind="Travel")
    _call(tech1, "restore", work_order_id=wo_mv, criteria="Calibration stable",
          measurements=[{"metric": "pressure", "value": "8.0", "unit": "bar"}],
          occurred_at=str(t_restore))

    frappe.set_user(tech1)
    try:
        ws_mv = get_technician_workspace(work_order_id=wo_mv)
    finally:
        frappe.set_user("Administrator")
    assert ws_mv["data"]["detail"]["work_order"]["callback_context"]["visit_count"] == 2
    assert ws_mv["data"]["detail"]["work_order"]["callback_context"]["multi_visit"] is True
    assert len(ws_mv["data"]["detail"]["visits"][1]["attachments"]) == 1

    # ------------------------------------------------------------------
    # 2. Callback Context + Expired Reservation + Security & File Hardening
    # ------------------------------------------------------------------
    # Create a Callback Incident referencing inc1
    cb_req = _call(ctx["dispatch"], "receive_request",
                   company=ctx["company"], customer=ctx["customer_a"], site=ctx["site_a"], equipment=ctx["eq_a"],
                   subject="B04 Follow-up Noise", reported_at=str(ctx["now"] - timedelta(minutes=2)),
                   received_at=str(ctx["now"] - timedelta(minutes=1)))["name"]
    _call(ctx["dispatch"], "triage", request=cb_req, priority="Medium", reason="Repeat noise",
          owner=ctx["dispatch"], agreement=ctx["ag_a"])
    cb_inc = frappe.db.get_value("SHD Request", cb_req, "incident")
    _call(ctx["dispatch"], "classify_callback", incident=cb_inc, original_incident=inc1,
          classification="Callback", reason="Follow-up within 24h")
    wo_cb = _call(ctx["dispatch"], "create_work_order", origin_kind="INCIDENT", origin=cb_inc,
                  scope_text="B04 Callback Inspection", package_key="MAIN")["name"]
    _call(ctx["dispatch"], "assign", work_order_id=wo_cb, technician=tech1,
          starts_at=str((ctx["now"] - timedelta(days=5) + timedelta(hours=6)).replace(minute=0, second=0, microsecond=0)),
          ends_at=str((ctx["now"] - timedelta(days=5) + timedelta(hours=8)).replace(minute=0, second=0, microsecond=0)),
          required_skill="compressor")

    frappe.set_user(tech1)
    try:
        ws_cb = get_technician_workspace(work_order_id=wo_cb)
    finally:
        frappe.set_user("Administrator")
    assert ws_cb["data"]["detail"]["work_order"]["callback_context"]["is_callback"] is True
    assert ws_cb["data"]["detail"]["work_order"]["callback_context"]["callback_of"] == inc1

    # Expired reservation check (valid when visit starts, expires before consume)
    exp_bundle = _make_assigned_wo(ctx, "B04 Expired Hold Test", slot_offset_hours=10, reserve_qty=1, expired_res=False)
    exp_wo = exp_bundle["work_order"]
    exp_res = exp_bundle["reservation"]
    exp_v = _call(tech1, "start_visit", work_order_id=exp_wo, occurred_at=str(ctx["now"] - timedelta(minutes=10)))["name"]
    frappe.flags.shd_install = True
    try:
        frappe.db.set_value("SHD Reservation", exp_res, "expires_at", str(ctx["now"] - timedelta(minutes=1)))
    finally:
        frappe.flags.shd_install = False
    err_exp_consume = _expect_fail(_call, tech1, "consume", reservation=exp_res, visit=exp_v, quantity="1")
    assert "expired" in err_exp_consume.lower() or err_exp_consume

    # Private File Upload negative cases + Cross-scope / Tampering denials
    frappe.set_user(tech1)
    try:
        assert "private" in _expect_fail(
            upload_evidence, attached_to_doctype="SHD Visit", attached_to_name=exp_v,
            is_private=0, content_base64=TINY_PNG_B64, file_name="public.png"
        ).lower()
        assert "unsupported" in _expect_fail(
            upload_evidence, attached_to_doctype="SHD Visit", attached_to_name=exp_v,
            is_private=1, content_base64=base64.b64encode(b"<script>alert(1)</script>").decode("ascii"), file_name="bad.html"
        ).lower()
        empty_err = _expect_fail(
            upload_evidence, attached_to_doctype="SHD Visit", attached_to_name=exp_v,
            is_private=1, content_base64=base64.b64encode(b"").decode("ascii"), file_name="empty.txt"
        ).lower()
        assert "empty" in empty_err or "required" in empty_err, empty_err
        ev_list = get_evidence_files(wo1)
        assert len(ev_list["data"]["files"]) == 1
    finally:
        frappe.set_user("Administrator")

    # Cross-tech tampering (tech2 cannot inspect, upload, start, finish tech1's WO/Visit)
    frappe.set_user(tech2)
    try:
        assert _expect_fail(get_technician_workspace, work_order_id=wo1)
        assert _expect_fail(get_evidence_files, wo1)
        assert _expect_fail(upload_evidence, attached_to_doctype="SHD Visit", attached_to_name=exp_v,
                            is_private=1, content_base64=TINY_PNG_B64, file_name="hijack.png")
    finally:
        frappe.set_user("Administrator")
    assert _expect_fail(_call, tech2, "finish_visit", visit=exp_v, outcome="hijack", evidence={"x": 1}, occurred_at=str(ctx["now"]))

    # Customer B isolation
    frappe.set_user(cust_b)
    try:
        assert _expect_fail(get_technician_workspace, work_order_id=wo1)
        assert _expect_fail(upload_evidence, attached_to_doctype="SHD Visit", attached_to_name=exp_v,
                            is_private=1, content_base64=TINY_PNG_B64, file_name="custb.png")
    finally:
        frappe.set_user("Administrator")

    # Revoked Grant check on tech2 for a WO assigned to tech2
    rev_bundle = _make_assigned_wo(ctx, "B04 Revoked Grant Test", slot_offset_hours=14)
    rev_wo = rev_bundle["work_order"]
    _call(ctx["dispatch"], "assign", work_order_id=rev_wo, technician=tech2,
          starts_at=str((ctx["now"] - timedelta(days=5) + timedelta(hours=18)).replace(minute=0, second=0, microsecond=0)),
          ends_at=str((ctx["now"] - timedelta(days=5) + timedelta(hours=20)).replace(minute=0, second=0, microsecond=0)),
          required_skill="compressor")
    t2_grants = frappe.get_all("SHD Access Grant", filters={"user": tech2, "status": "Active"}, pluck="name")
    assert t2_grants
    frappe.flags.shd_install = True
    try:
        for gn in t2_grants:
            frappe.db.set_value("SHD Access Grant", gn, "status", "Revoked")
        frappe.set_user(tech2)
        try:
            assert _expect_fail(get_technician_workspace, work_order_id=rev_wo)
        finally:
            frappe.set_user("Administrator")
        assert _expect_fail(_call, tech2, "start_visit", work_order_id=rev_wo, occurred_at=str(ctx["now"]))
    finally:
        for gn in t2_grants:
            frappe.db.set_value("SHD Access Grant", gn, "status", "Active")
        frappe.flags.shd_install = False

    frappe.db.commit()
    print("=== ALL B04 AUTOMATED TESTS PASSED SUCCESSFULLY ===")
    return {
        "success": True,
        "wo1": wo1,
        "wo_cb": wo_cb,
        "exp_wo": exp_wo,
        "files": [f1["file_url"], f2["file_url"]],
        "bin_before": bin_before,
        "bin_after": bin_after,
    }


def prepare_b04_browser_test():
    """Provision TECH credentials & clean Assigned WO with active Reservation for browser desktop/mobile tests."""
    if not frappe.local.site.startswith("shd-test."):
        raise RuntimeError("B04 browser setup requires shd-test.* site")
    from frappe.desk.page.setup_wizard.setup_wizard import disable_future_access, enable_setup_wizard_complete
    from frappe.utils.password import check_password, update_password

    ctx = _setup_b04_fixtures()
    frappe.set_user("Administrator")
    u = frappe.get_doc("User", ctx["tech1"])
    u.enabled = 1
    u.user_type = "System User"
    u.new_password = "Tech@2026"
    u.save(ignore_permissions=True)
    update_password(ctx["tech1"], "Tech@2026")
    for other_u in (ctx["tech2"], ctx["cust_b"]):
        ou = frappe.get_doc("User", other_u)
        ou.enabled = 1
        ou.user_type = "System User"
        ou.save(ignore_permissions=True)
        update_password(other_u, "Other@2026")
    for app_name in frappe.get_installed_apps():
        enable_setup_wizard_complete(app_name)
    disable_future_access()
    frappe.clear_cache()

    frappe.flags.shd_install = True
    try:
        old = frappe.get_all("SHD Work Order", filters={"scope": ["like", "B04 Browser %"]}, pluck="name")
        if old:
            frappe.db.sql("UPDATE `tabSHD Work Order` SET status='Cancelled' WHERE name IN %s", [tuple(old)])
    finally:
        frappe.flags.shd_install = False

    b = _make_assigned_wo(ctx, "B04 Browser Repair & Consume", slot_offset_hours=24, reserve_qty=1, with_estimate=False)
    b_multi = _make_assigned_wo(ctx, "B04 Browser Multi-Visit", slot_offset_hours=28, reserve_qty=0, with_estimate=False)
    frappe.db.commit()
    out = {
        "site": frappe.local.site,
        "tech_user": ctx["tech1"],
        "password_ok": check_password(ctx["tech1"], "Tech@2026"),
        "setup_complete": frappe.is_setup_complete(),
        "work_order": b["work_order"],
        "reservation": b["reservation"],
        "request": b["request"],
        "multi_work_order": b_multi["work_order"],
    }
    print("B04_BROWSER_READY:", out)
    return out


if __name__ == "__main__":
    run()
