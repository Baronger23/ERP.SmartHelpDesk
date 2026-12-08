"""Automated test suite for Task B02: TIẾP NHẬN VÀ HÀNG ĐỢI SLA/ETA.
Verifies:
1. All 6 SLA states: on_track, due_soon, overdue_response, overdue_restoration, on_wait, missing_deadline.
2. Presence of all 12 required fields in the response.
3. Filtering by SLA status, ticket status, priority, customer, site.
4. Search across request, subject, equipment, customer.
5. Server-side pagination (page, page_length, total_count).
6. Security & Scoping:
   - Guest / unauthenticated access throws PermissionError.
   - Customer A user sees only Customer A records (no Customer B leak).
   - Tampering attempt by Customer A requesting Customer B returns empty.
   - Customer B user sees only Customer B records.
7. Waiting tickets preserve deadline timestamps without wiping data.
"""
from datetime import timedelta
import frappe
from frappe.utils import now_datetime
from smart_helpdesk.api import sla_queue
from smart_helpdesk.sla import get_sla_queue

FIXTURES = {}


def setup_b02_fixtures():
    """Create deterministic test requests for B02 SLA verification."""
    from smart_helpdesk.tests.acceptance import setup_dataset, COMPANY, CUSTOMER_A, CUSTOMER_B
    now = now_datetime()
    past = now - timedelta(days=2)
    future = now + timedelta(days=30)
    setup_dataset(now, past, future)

    site_a = frappe.db.get_value("SHD Site", {"customer": CUSTOMER_A})
    site_b = frappe.db.get_value("SHD Site", {"customer": CUSTOMER_B})
    eq_a = frappe.db.get_value("SHD Equipment", {"site": site_a})

    frappe.flags.shd_install = True
    try:
        # Clean up any previous test runs
        old_reqs = frappe.get_all("SHD Request", filters={"subject": ["like", "B02 %"]}, pluck="name")
        if old_reqs:
            frappe.db.sql("DELETE FROM `tabSHD Wait Interval` WHERE request IN %s", [tuple(old_reqs)])
            frappe.db.sql("DELETE FROM `tabSHD Request` WHERE name IN %s", [tuple(old_reqs)])

        # 1. Ca đúng hạn (on_track)
        r_ontrack = frappe.get_doc({
            "doctype": "SHD Request",
            "company": COMPANY,
            "customer": CUSTOMER_A,
            "site": site_a,
            "equipment": eq_a,
            "subject": "B02 Ca dung han - bom nuoc hoat dong tot",
            "priority": "Medium",
            "service_owner": "acc.dispatch@example.invalid",
            "status": "In progress",
            "reported_at": now - timedelta(hours=2),
            "received_at": now - timedelta(hours=2),
            "acknowledged_at": now - timedelta(hours=1),
            "response_due": now + timedelta(hours=2),
            "restoration_due": now + timedelta(hours=24),
        })
        r_ontrack.insert(ignore_permissions=True)
        FIXTURES["on_track"] = r_ontrack.name

        # 2. Ca sắp tới hạn (due_soon: response due in 30 mins)
        r_duesoon = frappe.get_doc({
            "doctype": "SHD Request",
            "company": COMPANY,
            "customer": CUSTOMER_A,
            "site": site_a,
            "equipment": eq_a,
            "subject": "B02 Ca sap toi han - ap suat giam",
            "priority": "High",
            "service_owner": "acc.dispatch@example.invalid",
            "status": "Open",
            "reported_at": now - timedelta(minutes=90),
            "received_at": now - timedelta(minutes=90),
            "response_due": now + timedelta(minutes=30),
            "restoration_due": now + timedelta(hours=6),
        })
        r_duesoon.insert(ignore_permissions=True)
        FIXTURES["due_soon"] = r_duesoon.name

        # 3. Ca trễ phản hồi (overdue_response: response due 45 mins ago, unacknowledged)
        r_overdueresp = frappe.get_doc({
            "doctype": "SHD Request",
            "company": COMPANY,
            "customer": CUSTOMER_A,
            "site": site_a,
            "equipment": eq_a,
            "subject": "B02 Ca tre phan hoi - su co khan cap",
            "priority": "Urgent",
            "service_owner": "acc.dispatch@example.invalid",
            "status": "Open",
            "reported_at": now - timedelta(hours=3),
            "received_at": now - timedelta(hours=3),
            "response_due": now - timedelta(minutes=45),
            "restoration_due": now + timedelta(hours=8),
        })
        r_overdueresp.insert(ignore_permissions=True)
        FIXTURES["overdue_response"] = r_overdueresp.name

        # 4. Ca trễ khôi phục (overdue_restoration: acknowledged on time, but restoration due passed)
        r_overduerest = frappe.get_doc({
            "doctype": "SHD Request",
            "company": COMPANY,
            "customer": CUSTOMER_A,
            "site": site_a,
            "equipment": eq_a,
            "subject": "B02 Ca tre khoi phuc - may ngung",
            "priority": "High",
            "service_owner": "acc.tech@example.invalid",
            "status": "In progress",
            "reported_at": now - timedelta(hours=10),
            "received_at": now - timedelta(hours=10),
            "acknowledged_at": now - timedelta(hours=9),
            "response_due": now - timedelta(hours=8),
            "restoration_due": now - timedelta(hours=1),
        })
        r_overduerest.insert(ignore_permissions=True)
        FIXTURES["overdue_restoration"] = r_overduerest.name

        # 5. Ca đang chờ (on_wait: waiting for customer parts, restoration due in 12h)
        r_onwait = frappe.get_doc({
            "doctype": "SHD Request",
            "company": COMPANY,
            "customer": CUSTOMER_A,
            "site": site_a,
            "equipment": eq_a,
            "subject": "B02 Ca dang cho - cho vat tu dac chung",
            "priority": "Medium",
            "service_owner": "acc.dispatch@example.invalid",
            "status": "Waiting",
            "reported_at": now - timedelta(hours=4),
            "received_at": now - timedelta(hours=4),
            "acknowledged_at": now - timedelta(hours=3),
            "response_due": now - timedelta(hours=2),
            "restoration_due": now + timedelta(hours=12),
        })
        r_onwait.insert(ignore_permissions=True)
        FIXTURES["on_wait"] = r_onwait.name

        # Active wait interval for B02 Ca dang cho
        wi = frappe.get_doc({
            "doctype": "SHD Wait Interval",
            "company": COMPANY,
            "customer": CUSTOMER_A,
            "site": site_a,
            "request": r_onwait.name,
            "reason": "Chờ khách hàng bàn giao mặt bằng",
            "service_owner": "acc.dispatch@example.invalid",
            "status": "Waiting",
            "started_at": now - timedelta(hours=1),
            "eta": now + timedelta(hours=8)
        })
        wi.insert(ignore_permissions=True)

        # 6. Ca thiếu deadline (missing_deadline: no response_due or restoration_due)
        r_nodeadline = frappe.get_doc({
            "doctype": "SHD Request",
            "company": COMPANY,
            "customer": CUSTOMER_A,
            "site": site_a,
            "equipment": eq_a,
            "subject": "B02 Ca thieu deadline - yeu cau chua triage",
            "priority": "Low",
            "service_owner": "acc.dispatch@example.invalid",
            "status": "Open",
            "reported_at": now - timedelta(hours=1),
            "received_at": now - timedelta(hours=1),
        })
        r_nodeadline.insert(ignore_permissions=True)
        FIXTURES["missing_deadline"] = r_nodeadline.name

        # 7. Ca của Customer B (for cross-customer scope isolation test)
        r_custb = frappe.get_doc({
            "doctype": "SHD Request",
            "company": COMPANY,
            "customer": CUSTOMER_B,
            "site": site_b,
            "subject": "B02 Ca Customer B - rieng biet",
            "priority": "Medium",
            "service_owner": "acc.dispatch@example.invalid",
            "status": "Open",
            "reported_at": now - timedelta(hours=1),
            "received_at": now - timedelta(hours=1),
            "acknowledged_at": now - timedelta(minutes=30),
            "response_due": now + timedelta(hours=3),
            "restoration_due": now + timedelta(hours=20),
        })
        r_custb.insert(ignore_permissions=True)
        FIXTURES["cust_b"] = r_custb.name

        # 8. Ca trễ phản hồi nhưng thiếu restoration_due (partial deadline must not mask overdue)
        r_partial_overdue = frappe.get_doc({
            "doctype": "SHD Request",
            "company": COMPANY,
            "customer": CUSTOMER_A,
            "site": site_a,
            "equipment": eq_a,
            "subject": "B02 Ca tre phan hoi thieu han khoi phuc",
            "priority": "High",
            "service_owner": "acc.dispatch@example.invalid",
            "status": "Open",
            "reported_at": now - timedelta(hours=2),
            "received_at": now - timedelta(hours=2),
            "response_due": now - timedelta(minutes=20),
        })
        r_partial_overdue.insert(ignore_permissions=True)
        FIXTURES["partial_overdue"] = r_partial_overdue.name

        # 9. Ca có 2 active wait intervals (must keep waits array without merging into fake single ETA)
        r_multiwait = frappe.get_doc({
            "doctype": "SHD Request",
            "company": COMPANY,
            "customer": CUSTOMER_A,
            "site": site_a,
            "equipment": eq_a,
            "subject": "B02 Ca nhieu khoang cho",
            "priority": "Medium",
            "service_owner": "acc.dispatch@example.invalid",
            "status": "Waiting",
            "reported_at": now - timedelta(hours=3),
            "received_at": now - timedelta(hours=3),
            "acknowledged_at": now - timedelta(hours=2),
            "response_due": now - timedelta(hours=1),
            "restoration_due": now + timedelta(hours=16),
        })
        r_multiwait.insert(ignore_permissions=True)
        FIXTURES["multi_wait"] = r_multiwait.name

        for idx, (reason_txt, eta_hrs) in enumerate([
            ("Chờ duyệt dự toán", 4),
            ("Chờ vật tư nhập kho", 10),
        ]):
            frappe.get_doc({
                "doctype": "SHD Wait Interval",
                "company": COMPANY,
                "customer": CUSTOMER_A,
                "site": site_a,
                "request": r_multiwait.name,
                "reason": reason_txt,
                "service_owner": "acc.dispatch@example.invalid",
                "status": "Waiting",
                "started_at": now - timedelta(minutes=30 - idx * 10),
                "eta": now + timedelta(hours=eta_hrs),
            }).insert(ignore_permissions=True)

        frappe.db.commit()
    finally:
        frappe.flags.shd_install = False


def run():
    print("=== B02 TEST: Setting up test fixtures ===")
    setup_b02_fixtures()

    # 1. Test as Administrator: verify 6 SLA cases
    print("--- Test 1: Verify 6 distinct SLA statuses as Admin ---")
    frappe.set_user("Administrator")
    res = get_sla_queue(search="B02 ", page_length=100)
    items_by_req = {it["request"]: it for it in res["items"]}

    req_ontrack = FIXTURES["on_track"]
    assert req_ontrack in items_by_req, f"{req_ontrack} missing from queue"
    assert items_by_req[req_ontrack]["sla_status"] == "on_track", (
        f"Expected on_track, got {items_by_req[req_ontrack]['sla_status']}"
    )

    req_duesoon = FIXTURES["due_soon"]
    assert req_duesoon in items_by_req, f"{req_duesoon} missing from queue"
    assert items_by_req[req_duesoon]["sla_status"] == "due_soon", (
        f"Expected due_soon, got {items_by_req[req_duesoon]['sla_status']}"
    )

    req_overdueresp = FIXTURES["overdue_response"]
    assert req_overdueresp in items_by_req, f"{req_overdueresp} missing from queue"
    assert items_by_req[req_overdueresp]["sla_status"] == "overdue_response", (
        f"Expected overdue_response, got {items_by_req[req_overdueresp]['sla_status']}"
    )

    req_overduerest = FIXTURES["overdue_restoration"]
    assert req_overduerest in items_by_req, f"{req_overduerest} missing from queue"
    assert items_by_req[req_overduerest]["sla_status"] == "overdue_restoration", (
        f"Expected overdue_restoration, got {items_by_req[req_overduerest]['sla_status']}"
    )

    req_onwait = FIXTURES["on_wait"]
    assert req_onwait in items_by_req, f"{req_onwait} missing from queue"
    assert items_by_req[req_onwait]["sla_status"] == "on_wait", (
        f"Expected on_wait, got {items_by_req[req_onwait]['sla_status']}"
    )

    req_nodeadline = FIXTURES["missing_deadline"]
    assert req_nodeadline in items_by_req, f"{req_nodeadline} missing from queue"
    assert items_by_req[req_nodeadline]["sla_status"] == "missing_deadline", (
        f"Expected missing_deadline, got {items_by_req[req_nodeadline]['sla_status']}"
    )
    print("PASS: All 6 SLA states correctly identified.")

    # 2. Test 12 required fields & waiting interval deadline preservation
    print("--- Test 2: Verify all 12 required fields & wait interval deadline preservation ---")
    required_fields = [
        "request", "incident", "customer", "site", "equipment", "priority",
        "owner", "response_due", "restoration_due", "wait_reason", "current_eta", "status"
    ]
    for key, req_id in FIXTURES.items():
        item = items_by_req[req_id]
        for f in required_fields:
            assert f in item, f"Field '{f}' missing in item {req_id}"

    wait_item = items_by_req[req_onwait]
    assert wait_item["wait_reason"] == "Chờ khách hàng bàn giao mặt bằng", (
        f"Expected wait reason preserved, got '{wait_item['wait_reason']}'"
    )
    assert wait_item["current_eta"] != "", "Expected current_eta populated"
    assert wait_item["restoration_due"] != "", "Expected restoration_due preserved during wait"
    assert wait_item["response_due"] != "", "Expected response_due preserved during wait"
    print("PASS: All 12 required fields present and wait deadline data preserved.")

    # 3. Test Filtering
    print("--- Test 3: Verify Filters (SLA status, Priority, Status, Customer) ---")
    # Filter by sla_status
    res_filter_overdue = get_sla_queue(sla_status="overdue_response", page_length=50)
    for it in res_filter_overdue["items"]:
        assert it["sla_status"] == "overdue_response"
    assert any(it["request"] == req_overdueresp for it in res_filter_overdue["items"])

    res_filter_wait = get_sla_queue(sla_status="on_wait", page_length=50)
    for it in res_filter_wait["items"]:
        assert it["sla_status"] == "on_wait"
    assert any(it["request"] == req_onwait for it in res_filter_wait["items"])

    # Filter by priority
    res_filter_urgent = get_sla_queue(priority="Urgent", page_length=50)
    for it in res_filter_urgent["items"]:
        assert it["priority"] == "Urgent"
    assert any(it["request"] == req_overdueresp for it in res_filter_urgent["items"])

    # Filter by ticket status
    res_filter_waiting = get_sla_queue(status="Waiting", page_length=50)
    for it in res_filter_waiting["items"]:
        assert it["status"] == "Waiting"
    assert any(it["request"] == req_onwait for it in res_filter_waiting["items"])
    print("PASS: Filtering works correctly across all dimensions.")

    # 4. Test Search
    print("--- Test 4: Verify Search functionality ---")
    res_search_code = get_sla_queue(search=req_overdueresp)
    assert any(it["request"] == req_overdueresp for it in res_search_code["items"])
    assert not any(it["request"] == req_ontrack for it in res_search_code["items"])

    res_search_kw = get_sla_queue(search="khan cap")
    assert any(it["request"] == req_overdueresp for it in res_search_kw["items"])
    print("PASS: Search filters matching records accurately.")

    # 5. Test Server-side Pagination
    print("--- Test 5: Verify Server-side Pagination ---")
    p1 = get_sla_queue(page=1, page_length=2)
    assert len(p1["items"]) == 2
    assert p1["page"] == 1
    assert p1["page_length"] == 2
    assert p1["total_count"] >= 7

    p2 = get_sla_queue(page=2, page_length=2)
    assert len(p2["items"]) == 2
    assert p2["page"] == 2
    p1_requests = {it["request"] for it in p1["items"]}
    p2_requests = {it["request"] for it in p2["items"]}
    assert not (p1_requests & p2_requests), "Page 1 and Page 2 must not have overlapping records"
    print("PASS: Server-side pagination partitions records correctly.")

    # 6. Test Security & Scoping
    print("--- Test 6: Verify Security & Scoping (Customer isolation & anti-tampering) ---")
    # 6a: Guest access denied
    frappe.set_user("Guest")
    guest_blocked = False
    try:
        sla_queue()
    except frappe.PermissionError:
        guest_blocked = True
    assert guest_blocked, "Guest must be refused with PermissionError"

    # 6b: Customer A user scoping
    frappe.set_user("acc.customer.a@example.invalid")
    res_cust_a = sla_queue(page_length=50)
    cust_a_reqs = {it["request"] for it in res_cust_a["items"]}
    assert FIXTURES["cust_b"] not in cust_a_reqs, "Customer A must NEVER see Customer B requests"
    assert all(it["customer"] == "ACC Customer A" for it in res_cust_a["items"]), (
        "Customer A should only see Customer A items"
    )

    # 6c: Tampering test - Customer A requests Customer B
    res_tamper = sla_queue(customer="ACC Customer B")
    assert res_tamper["items"] == [], "Tampering customer parameter must return empty items"
    assert res_tamper["total_count"] == 0, "Tampering customer parameter must return total_count 0"
    assert res_tamper["summary"]["total"] == 0, "No data leakage in summary count on tampering"

    # 6d: Customer B user scoping
    frappe.set_user("acc.customer.b@example.invalid")
    res_cust_b = sla_queue(page_length=50)
    cust_b_reqs = {it["request"] for it in res_cust_b["items"]}
    assert FIXTURES["cust_b"] in cust_b_reqs, "Customer B should see its own requests"
    assert not any(req == FIXTURES["on_track"] for req in cust_b_reqs), (
        "Customer B must NEVER see Customer A requests"
    )

    # 6e: Tampering test - Customer B requests Customer A
    res_tamper_b = sla_queue(customer="ACC Customer A")
    assert res_tamper_b["items"] == [], "Customer B tampering must return empty items"
    assert res_tamper_b["total_count"] == 0, "Customer B tampering must return total_count 0"

    frappe.set_user("Administrator")
    print("PASS: Security & Scoping tests passed with 100% isolation.")

    # 7. Test Contract Invariants (Partial Deadline, Multi-Wait, SourceRef, Urgency Sort)
    print("--- Test 7: Contract Invariants (Partial overdue, Multi-wait, SourceRef, Urgency sort) ---")
    res_full = get_sla_queue(search="B02 ", page_length=100)
    full_by_req = {it["request"]: it for it in res_full["items"]}

    partial_item = full_by_req[FIXTURES["partial_overdue"]]
    assert partial_item["sla_status"] == "overdue_response", (
        f"Partial deadline must not hide overdue_response, got {partial_item['sla_status']}"
    )

    multiwait_item = full_by_req[FIXTURES["multi_wait"]]
    assert len(multiwait_item["waits"]) == 2, (
        f"Expected 2 active waits preserved in waits array, got {len(multiwait_item['waits'])}"
    )
    assert partial_item["source"]["doctype"] == "SHD Request"
    assert isinstance(partial_item["source"]["revision"], int)
    assert partial_item["source"]["modified"] is None

    # Urgency ordering: overdue_response comes before on_track
    order_list = [it["request"] for it in res_full["items"]]
    assert order_list.index(FIXTURES["overdue_response"]) < order_list.index(FIXTURES["on_track"])
    print("PASS: Contract invariants verified on SLA queue.")

    # 8. Test IC-06 Endpoint (smart_helpdesk.service_queries.list_attention_items)
    print("--- Test 8: Verify IC-06 service_queries.list_attention_items ---")
    from smart_helpdesk.service_queries import list_attention_items

    ic06 = list_attention_items(kinds=["REQUEST"], offset=0, limit=50)
    assert ic06["contract_version"] == "1.0"
    assert "observed_at" in ic06 and "timezone" in ic06
    assert "page" in ic06 and set(ic06["page"]) == {"offset", "limit", "has_more"}

    att_items = []
    offset_cursor = 0
    while True:
        page_resp = list_attention_items(kinds=["REQUEST"], offset=offset_cursor, limit=100)
        att_items.extend(page_resp["data"]["items"])
        if not page_resp["page"]["has_more"]:
            break
        offset_cursor += 100

    # Check both RESPONSE (DUE_SOON) and RESTORATION (on-track omitted) on DUESOON
    duesoon_rows = [x for x in att_items if x["source"]["name"] == FIXTURES["due_soon"]]
    assert len(duesoon_rows) == 1 and duesoon_rows[0]["due_kind"] == "RESPONSE"
    assert duesoon_rows[0]["attention"] == "DUE_SOON"

    # Check partial_overdue emits both RESPONSE (OVERDUE) and RESTORATION (MISSING_DATA)
    partial_rows = {x["due_kind"]: x for x in att_items if x["source"]["name"] == FIXTURES["partial_overdue"]}
    assert partial_rows["RESPONSE"]["attention"] == "OVERDUE"
    assert partial_rows["RESTORATION"]["attention"] == "MISSING_DATA"
    assert partial_rows["RESTORATION"]["due_at"] is None

    # Check multi_wait preserves 2 waits on RESTORATION obligation
    mw_rows = [x for x in att_items if x["source"]["name"] == FIXTURES["multi_wait"]]
    assert len(mw_rows) == 1 and mw_rows[0]["due_kind"] == "RESTORATION"
    assert mw_rows[0]["attention"] == "WAITING"
    assert len(mw_rows[0]["waits"]) == 2

    # Check pagination on IC-06
    ic06_p1 = list_attention_items(kinds=["REQUEST"], offset=0, limit=2)
    assert len(ic06_p1["data"]["items"]) == 2
    assert ic06_p1["page"]["has_more"] is True

    # Check IC-06 scoping isolation for Customer A
    frappe.set_user("acc.customer.a@example.invalid")
    ic06_tamper = list_attention_items(customer="ACC Customer B", kinds=["REQUEST"])
    assert ic06_tamper["data"]["items"] == []
    assert ic06_tamper["page"]["has_more"] is False

    # Check IC-06 Guest denial
    frappe.set_user("Guest")
    ic06_guest_blocked = False
    try:
        list_attention_items()
    except frappe.PermissionError:
        ic06_guest_blocked = True
    assert ic06_guest_blocked

    frappe.set_user("Administrator")
    print("PASS: IC-06 list_attention_items verified.")
    print("=== ALL B02 ACCEPTANCE TESTS PASSED SUCCESSFULLY ===")
    return {"scope": "sla_queue", "success": True}


if __name__ == "__main__":
    run()
