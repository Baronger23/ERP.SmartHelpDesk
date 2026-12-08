"""Exercise Gunicorn's authenticated HTTP boundary on the dedicated test site."""
import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import frappe


def run(port=None):
    port = port or os.environ.get("SHD_TEST_PORT", "8000")
    if not frappe.local.site.startswith("shd-test."):
        raise RuntimeError("Dedicated test site required")
    frappe.set_user("Administrator")
    user = frappe.get_doc("User", "Administrator")
    user.api_key = frappe.generate_hash(length=15)
    secret = frappe.generate_hash(length=24)
    user.api_secret = secret
    user.save()
    frappe.db.commit()
    headers = {"Host": frappe.local.site, "Authorization": "token " + user.api_key + ":" + secret,
               "Content-Type": "application/json"}
    def request(method, path, payload=None, authenticated=True):
        request_headers = dict(headers)
        if not authenticated:
            request_headers.pop("Authorization")
        req = Request(f"http://127.0.0.1:{int(port)}" + path, method=method, headers=request_headers,
                      data=json.dumps(payload).encode() if payload is not None else None)
        try:
            with urlopen(req, timeout=30) as response:
                return response.status, json.load(response)
        except HTTPError as error:
            return error.code, json.loads(error.read())
    path = "/api/method/smart_helpdesk.api.execute"
    key = frappe.generate_hash(length=24)
    payload = {"command": "register", "idempotency_key": key, "payload": {"record_type": "SHD Site", "values": {
        "company": "SHD Integration", "customer": "SHD Test Customer", "title": "HTTP boundary smoke"}}}
    status, first = request("POST", path, payload)
    retry_status, second = request("POST", path, payload)
    encoded_status, encoded = request("POST", path, {**payload, "payload": json.dumps(payload["payload"])})
    malformed_status, _ = request("POST", path, {**payload, "payload": "{not-json"})
    scalar_status, _ = request("POST", path, {**payload, "payload": "[]"})
    payload["payload"]["values"]["title"] = "Changed binding"
    conflict, _ = request("POST", path, payload)
    forbidden_method, _ = request("GET", path)
    guest, _ = request("GET", "/api/method/smart_helpdesk.api.catalog", authenticated=False)
    queue_status, queue = request("POST", "/api/method/smart_helpdesk.api.sla_queue",
                                  {"page": 1, "page_length": 15})
    attention_path = "/api/method/smart_helpdesk.service_queries.list_attention_items"
    attention_status, attention = request("POST", attention_path, {"kinds": ["REQUEST"], "limit": 1})
    extra_filter, _ = request("POST", attention_path, {"include_closed": True})
    fractional_limit, _ = request("POST", attention_path, {"limit": 1.5})
    attention_guest, _ = request("POST", attention_path, {}, authenticated=False)
    attention_payload = attention.get("message", {})
    checks = {"authenticated_write": status == 200, "http_retry_same_id": retry_status == 200 and first.get("message") == second.get("message"),
              "desk_json_string_replays_same_intent": encoded_status == 200 and encoded.get("message") == first.get("message"),
              "malformed_json_denied": malformed_status == 417, "array_payload_denied": scalar_status == 417,
              "changed_payload_conflict": conflict == 417, "get_cannot_mutate": forbidden_method in (403, 405),
              "guest_denied": guest in (401, 403),
              "sla_queue_http": queue_status == 200 and queue.get("message", {}).get("page_length") == 15,
              "attention_http": attention_status == 200 and attention_payload.get("contract_version") == "1.0"
              and len(attention_payload.get("data", {}).get("items", [])) == 1
              and attention_payload.get("page", {}).get("limit") == 1,
              "attention_filters_whitelisted": extra_filter == 417 and fractional_limit == 417,
              "attention_guest_denied": attention_guest in (401, 403)}
    report = {"scope": "live_authenticated_http", "site": frappe.local.site, "checks": checks, "success": all(checks.values())}
    print(json.dumps(report))
    if not report["success"]:
        raise RuntimeError("HTTP boundary checks failed")
    return report
