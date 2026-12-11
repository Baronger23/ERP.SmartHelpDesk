"""Regression checks for the owner tasks A01-A05."""
import json
import os
from datetime import timedelta
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import frappe
from frappe.utils import now_datetime

from smart_helpdesk import assistant
from smart_helpdesk.api import execute
from smart_helpdesk.tests import acceptance as acc
from smart_helpdesk.tests.ai_context import _token


def run():
    if not frappe.local.site.startswith("shd-test."):
        raise RuntimeError("Dedicated test site required")
    frappe.set_user("Administrator")
    request = frappe.db.get_value("SHD Request", {"customer": acc.CUSTOMER_A, "status": "Closed"})
    if not request:
        raise RuntimeError("Role acceptance dataset required")
    tech_token = _token(acc.TECH)
    customer_token = _token(acc.CUST_A)
    other_token = _token(acc.CUST_B)
    frappe.db.commit()

    def http(path, payload, token):
        req = Request("http://127.0.0.1:" + os.environ.get("SHD_TEST_PORT", "8000") + path, data=json.dumps(payload).encode(),
            headers={"Host": frappe.local.site, "Content-Type": "application/json", "Authorization": token})
        try:
            with urlopen(req, timeout=40) as response:
                return response.status, json.load(response)
        except HTTPError as error:
            return error.code, json.load(error)

    checks = {}
    prefix = "/api/method/smart_helpdesk.portal_queries."
    status, output = http(prefix + "get_request", {"request": request}, customer_token)
    checks["customer_context"] = status == 200 and output["message"]["data"]["request"]["status"] == "Closed"
    status, output = http(prefix + "get_request", {"request": request}, other_token)
    checks["cross_customer_denied"] = status == 403
    status, output = http(prefix + "list_requests", {}, other_token)
    checks["list_filtered"] = status == 200 and not output["message"]["data"]["items"]
    status, output = http(prefix + "intake_catalog", {}, customer_token)
    checks["intake_scoped"] = status == 200 and all(row["customer"] == acc.CUSTOMER_A for row in output["message"]["data"]["sites"])
    status, _ = http(prefix + "get_request", {"request": request}, tech_token)
    checks["portal_role_required"] = status == 403
    status, output = http("/api/method/smart_helpdesk.assistant.ask", {
        "equipment_code": "ACC-EQ-001", "question": "Kiểm tra API trợ lý"}, tech_token)
    checks["assistant_http_boundary"] = status == 200 and output["message"]["status"] in ("Completed", "Partial", "Failed")

    frappe.set_user(acc.TECH)
    def grounded(question, sources, *, before_dispatch=None):
        if before_dispatch:
            before_dispatch()
        first = sources[0]
        return {"claims": [{"text": "Nguồn ghi nhận kết quả kiểm tra trước.",
            "source_id": first["source_id"], "quote": first["text"]}], "missing": [], "conflicts": []}, 42
    with patch.object(assistant, "generate", side_effect=grounded):
        result = assistant.ask("ACC-EQ-001", "SOP và lịch sử ghi nhận gì?")
        checks["grounded_response"] = result["status"] == "Completed" and result["token_count"] == 42
    own_run = result["run_id"]
    def invalid(question, sources, *, before_dispatch=None):
        if before_dispatch:
            before_dispatch()
        return {"claims": [{"text": "Unsupported", "source_id": "forged", "quote": "fake"}], "missing": [], "conflicts": []}, 1
    with patch.object(assistant, "generate", side_effect=invalid):
        result = assistant.ask("ACC-EQ-001", "Kiểm nguồn giả")
        checks["forged_citation_blocked"] = result["error_code"] == "UNSUPPORTED_CITATION" and result["sources"] == []
    with patch.object(assistant, "generate", side_effect=ValueError("MODEL_UNAVAILABLE")):
        result = assistant.ask("ACC-EQ-001", "Kiểm lỗi model")
        checks["model_failure_explicit"] = result["status"] == "Failed" and result["answer"]["claims"] == []
    # Revoke an extra approved source while a model response is in flight.
    frappe.set_user("Administrator")
    from smart_helpdesk.tests.ai_context import _knowledge, _scope
    now = now_datetime()
    temporary = _knowledge(_scope(acc.CUSTOMER_A), "revocation-in-flight-" + frappe.generate_hash(length=8), "ACC-R1",
                           now - timedelta(hours=1), now + timedelta(days=1), "Published")
    frappe.db.commit()
    frappe.set_user(acc.TECH)
    def revoked(question, sources, *, before_dispatch=None):
        result = grounded(question, sources, before_dispatch=before_dispatch)
        acc.call_as(acc.MANAGER, "revoke", record_type="SHD Knowledge", name=temporary, reason="Revocation in flight")
        frappe.db.commit()
        frappe.set_user(acc.TECH)
        return result
    with patch.object(assistant, "generate", side_effect=revoked):
        result = assistant.ask("ACC-EQ-001", "Kiểm nguồn vừa thu hồi")
        checks["revoked_source_discards_answer"] = result["error_code"] == "SOURCES_CHANGED" and result["sources"] == []
    frappe.set_user(acc.CUST_B)
    checks["run_scope_private"] = not frappe.get_list("SHD AI Run", filters={"name": own_run}, pluck="name")
    frappe.set_user("Administrator")
    # Narrow the technician's acceptance fixture grant and verify the approval
    # gate still works without granting Finance reads.
    from smart_helpdesk.commercial import valid_approval
    from smart_helpdesk.security import permits
    wo_name = frappe.db.get_value("SHD Work Order", {"estimate": ["is", "set"], "technician": acc.TECH,
                                                  "status": "Customer accepted"})
    wo = frappe.get_doc("SHD Work Order", wo_name)
    grants = frappe.get_all("SHD Access Grant", filters={"user": acc.TECH, "resource_type": "All", "status": "Active"}, pluck="name")
    for grant in grants:
        execute("revoke", {"record_type": "SHD Access Grant", "name": grant, "reason": "Narrow regression persona"}, frappe.generate_hash(length=20))
    for resource in ("Service", "Inventory", "Knowledge"):
        execute("register", {"record_type": "SHD Access Grant", "values": {"company": acc.COMPANY,
            "customer": acc.CUSTOMER_A, "site": wo.site, "user": acc.TECH,
            "resource_type": resource, "actions": "read,operate"}}, frappe.generate_hash(length=20))
    frappe.set_user(acc.TECH)
    checks["technician_approval_gate_without_finance"] = _technician_approval_gate(wo, valid_approval, permits)
    frappe.set_user("Administrator")
    acc.SITE_A = wo.site
    acc.EQUIPMENT_A = frappe.db.get_value("SHD Equipment", {"equipment_code": "ACC-EQ-001"})
    now = now_datetime()
    narrow_flow = acc.flow_one(now, now - timedelta(hours=4), now + timedelta(days=1))
    checks["narrow_technician_real_consumption"] = narrow_flow["success"]
    invoice = frappe.db.get_value("Sales Invoice", {"custom_shd_work_order": wo.name})
    if invoice:
        native = frappe.get_doc("Sales Invoice", invoice)
        broad_customer = frappe.get_doc("User", acc.CUST_B)
        if "Accounts User" not in {row.role for row in broad_customer.roles}:
            broad_customer.append("roles", {"role": "Accounts User"})
            broad_customer.save()
        checks["native_cross_customer_denied"] = not native.has_permission("read", user=acc.CUST_B)
        frappe.set_user(acc.CUST_B)
        checks["native_list_scope"] = not frappe.get_list("Sales Invoice", filters={"name": invoice}, pluck="name")
        frappe.set_user("Administrator")
    from smart_helpdesk.provision import apply_config
    config_path = frappe.get_app_path("smart_helpdesk", "..", "..", "..", "deploy", "staging.example.json")
    first = apply_config(config_path)
    second = apply_config(config_path)
    checks["deployment_repeatable"] = first == second and len(first["customers"]) == 2
    # Publish a replacement contract and demonstrate historical entitlement.
    frappe.db.savepoint("entitlement_version_test")
    from smart_helpdesk.core import data, digest
    customer = "SHD Demo Customer A"
    scoped = {"company": first["company"], "customer": customer, "site": first["customers"][customer]["site"]}
    old_agreement = first["customers"][customer]["agreement"]
    now = now_datetime()
    def receive(agreement):
        result = acc.call_as("demo.customer.a@example.invalid", "receive_request", **scoped,
            equipment=first["customers"][customer]["equipment"], subject="Deployment entitlement regression",
            reported_at=str(now), received_at=str(now))
        acc.call_as("demo.pm@example.invalid", "triage", request=result["name"], priority="Medium",
            reason="Entitlement version test", owner="demo.pm@example.invalid", agreement=agreement)
        return frappe.db.get_value("SHD Request", result["name"], "entitlement")
    snapshot = receive(old_agreement)
    old_policy = frappe.db.get_value("SHD Entitlement", snapshot, "policy")
    contract = frappe.get_doc("SHD Agreement", old_agreement)
    execute("revoke", {"record_type": "SHD Agreement", "name": old_agreement, "reason": "Reviewed replacement"}, frappe.generate_hash(length=20))
    new_policy = {**data(contract.policy), "response_minutes": 45}
    replacement = execute("register", {"record_type": "SHD Agreement", "values": {**scoped,
        "equipment": contract.equipment, "title": "Replacement " + frappe.generate_hash(length=8),
        "service_type": "Repair", "valid_from": str(contract.valid_from), "valid_until": str(contract.valid_until),
        "policy": new_policy}}, frappe.generate_hash(length=20))["name"]
    execute("activate", {"record_type": "SHD Agreement", "name": replacement}, frappe.generate_hash(length=20))
    new_snapshot = receive(replacement)
    checks["entitlement_history_preserved"] = (
        digest(old_policy) == digest(frappe.db.get_value("SHD Entitlement", snapshot, "policy"))
        and data(frappe.db.get_value("SHD Entitlement", new_snapshot, "policy"))["response_minutes"] == 45)
    frappe.db.rollback(save_point="entitlement_version_test")
    frappe.db.commit()
    report = {"scope": "owner_portal_ai_permissions", "checks": checks, "success": all(checks.values())}
    print(json.dumps(report))
    if not report["success"]:
        raise RuntimeError("Owner task regression failed")
    return report


def _technician_approval_gate(wo, valid_approval, permits):
    previous = frappe.flags.shd_command_type
    frappe.flags.shd_command_type = "start_visit"
    try:
        return bool(valid_approval(wo, operational=True)) and not permits(frappe.get_doc("SHD Estimate", wo.estimate))
    finally:
        frappe.flags.shd_command_type = previous
