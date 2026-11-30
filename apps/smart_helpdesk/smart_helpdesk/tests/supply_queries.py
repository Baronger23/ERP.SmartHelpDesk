"""IC-02 HTTP acceptance. Requires the role-acceptance dataset and a running web server."""
import json
from datetime import timedelta
from decimal import Decimal
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

import frappe
from frappe.utils import get_system_timezone, now_datetime

from smart_helpdesk.tests import acceptance

METHOD = "/api/method/smart_helpdesk.supply_queries.get_material_readiness"


def _request(payload, token=None, method="POST", endpoint=METHOD):
    headers = {"Host": frappe.local.site, "Content-Type": "application/json"}
    if token:
        headers["Authorization"] = token
    port = int(os.environ.get("SHD_TEST_HTTP_PORT", "8000"))
    request = Request(f"http://127.0.0.1:{port}" + endpoint, headers=headers, method=method,
                      data=json.dumps(payload).encode() if method == "POST" else None)
    try:
        with urlopen(request, timeout=30) as response:
            return response.status, json.load(response)
    except HTTPError as error:
        return error.code, json.load(error)


def run():
    if not frappe.local.site.startswith("shd-test."):
        raise RuntimeError("Dedicated test site required")
    frappe.set_user("Administrator")
    now = now_datetime()
    acceptance.setup_dataset(now, now - timedelta(hours=4), now + timedelta(days=2))
    suffix = frappe.generate_hash(length=8)
    scoped = {"company": acceptance.COMPANY, "customer": acceptance.CUSTOMER_A, "site": acceptance.SITE_A}
    warehouses = []
    for kind in ("Stores", "Van"):
        wh = frappe.get_doc({"doctype": "Warehouse", "warehouse_name": f"IC02 {kind} {suffix}",
                             "company": acceptance.COMPANY}).insert()
        warehouses.append(wh.name)
    stores, van = warehouses
    stock = frappe.get_doc({"doctype": "Stock Entry", "stock_entry_type": "Material Receipt",
                            "company": acceptance.COMPANY, "items": [{"item_code": acceptance.PART,
                            "qty": 3, "t_warehouse": stores, "basic_rate": 100}]}).insert()
    stock.submit()
    reader = f"ic02.{suffix}@example.invalid"
    account = frappe.get_doc({"doctype": "User", "email": reader, "first_name": "IC02 keeper",
                              "send_welcome_email": 0, "roles": [{"role": "AIS Warehouse Keeper"}]}).insert()
    account.api_key = frappe.generate_hash(length=15)
    secret = frappe.generate_hash(length=24)
    account.api_secret = secret
    account.save()
    token = f"token {account.api_key}:{secret}"

    def grant(resource, warehouse=None):
        values = {**scoped, "user": reader, "resource_type": resource, "actions": "read"}
        if warehouse:
            values["warehouse"] = warehouse
        acceptance.call_as("Administrator", "register", record_type="SHD Access Grant", values=values)

    grant("Service")
    grant("Inventory", stores)

    def order():
        req = acceptance.call_as(acceptance.CUST_A, "receive_request", **scoped,
            equipment=acceptance.EQUIPMENT_A, subject="IC02 synthetic readiness",
            reported_at=str(now - timedelta(minutes=10)), received_at=str(now - timedelta(minutes=5)))
        acceptance.call_as(acceptance.DISPATCH, "triage", request=req["name"], priority="Medium",
            reason="IC02 provider acceptance", owner=acceptance.DISPATCH, agreement=acceptance._agreement_id())
        incident = frappe.db.get_value("SHD Request", req["name"], "incident")
        return acceptance.call_as(acceptance.DISPATCH, "create_work_order", origin_kind="INCIDENT",
            origin=incident, scope_text="IC02 test")["name"]

    wo, other = order(), order()
    needed = (now + timedelta(hours=1)).replace(tzinfo=ZoneInfo(get_system_timezone())).isoformat()
    payload = {"work_order_id": wo, "needed_at": needed}
    frappe.db.commit()
    empty_status, empty = _request(payload, token)
    acceptance.call_as(acceptance.DISPATCH, "declare_materials", work_order_id=wo,
        requirements=[{"item": acceptance.PART, "warehouse": stores, "quantity": "2"}])

    def reserve(order_id):
        return acceptance.call_as(acceptance.KEEPER, "reserve", work_order_id=order_id,
            item=acceptance.PART, warehouse=stores, quantity="1", expires_at=str(now + timedelta(days=1)))

    first = reserve(wo)["name"]
    elapsed = reserve(other)["name"]
    # Synthesize the passage of time on an isolated test site only.
    frappe.db.set_value("SHD Reservation", elapsed, "expires_at", now - timedelta(hours=1))
    frappe.db.commit()
    status, response = _request(payload, token)
    item = response.get("message", {}).get("data", {}).get("items", [{}])[0]
    frappe.db.set_value("SHD Reservation", first, "expires_at", now - timedelta(hours=1))
    frappe.db.commit()
    expired_status, expired = _request(payload, token)
    expired_item = expired.get("message", {}).get("data", {}).get("items", [{}])[0]
    frappe.db.set_value("SHD Reservation", first, "expires_at", now + timedelta(days=1))
    second = reserve(wo)
    frappe.db.commit()
    ready_status, ready = _request(payload, token)
    transfer = acceptance.call_as(acceptance.KEEPER, "transfer_reserved", reservation=second["name"],
                                   target_warehouse=van, quantity="1")
    frappe.db.commit()
    endpoint_v2 = METHOD + "_v2"
    hidden_status, hidden = _request(payload, token, endpoint=endpoint_v2)
    grant("Inventory", van)
    frappe.db.commit()
    moved_status, moved = _request(payload, token, endpoint=endpoint_v2)
    moved_data = moved.get("message", {}).get("data", {})
    target_holds = [r for row in moved_data.get("items", []) for r in row["reservations"] if r["warehouse"] == van]
    legacy_status, legacy_transfer = _request(payload, token)
    supply_status, supply = _request({"work_order_id": wo}, token,
        endpoint="/api/method/smart_helpdesk.supply_queries.get_supply_status")
    checks = {
        "empty_ready": empty_status == 200 and empty["message"]["data"]["ready"]
                       and empty["message"]["data"]["items"] == [],
        "shortage_and_expired_other_hold": status == 200 and not response["message"]["data"]["ready"]
            and all(Decimal(str(item.get(key, -1))) == Decimal(value) for key, value in {
                "actual_qty": "3", "held_qty": "2", "available_qty": "1",
                "reserved_for_work_order_qty": "1", "shortage_qty": "1"}.items()),
        "own_expired_hold_not_usable": expired_status == 200
            and Decimal(expired_item.get("held_qty", "-1")) == 2
            and Decimal(expired_item.get("reserved_for_work_order_qty", "-1")) == 0
            and not expired_item["reservations"][0]["usable_through_needed_at"],
        "only_own_reservation_sources": bool(item.get("reservations"))
            and elapsed not in [r["source"]["name"] for r in item["reservations"]],
        "ready_when_reserved": ready_status == 200 and ready["message"]["data"]["ready"],
        "hidden_warehouse_denies_whole_response": hidden_status == 403 and "message" not in hidden
            and "RESOURCE_UNAVAILABLE" in hidden.get("exception", ""),
        "transfer_uses_target_reservation": moved_status == 200 and moved_data.get("ready") is True
            and transfer["name"] in [r["source"]["name"] for r in target_holds],
        "v1_semantics_preserved_after_transfer": legacy_status == 200 and legacy_transfer["message"]["data"]["ready"] is False,
        "ic03_scoped_empty": supply_status == 200 and supply["message"]["data"]["demands"] == [],
        "keeper_cannot_read_finance": _request({"work_order_id": wo}, token,
            endpoint="/api/method/smart_helpdesk.finance_queries.get_work_order_finance")[0] == 403,
        "unknown_id_denied": _request({**payload, "work_order_id": "IC02-NOT-FOUND"}, token)[0] == 403,
        "naive_timestamp_denied": _request({**payload, "needed_at": str(now)}, token)[0] == 417,
        "unexpected_fields_denied": _request({**payload, "customer": "other"}, token)[0] == 417,
        "get_denied": _request(payload, token, method="GET")[0] in (403, 405),
        "guest_denied": _request(payload)[0] in (401, 403),
    }
    report = {"scope": "live_ic02_material_readiness", "site": frappe.local.site,
              "checks": checks, "success": all(checks.values()),
              "contract_examples": {"readiness": moved.get("message"), "supply": supply.get("message")}}
    print(json.dumps(report))
    if not report["success"]:
        raise RuntimeError("IC-02 HTTP acceptance failed")
    return report
