"""HTTP list/form/export/private-file restrictions with broad native ERP roles."""
import json
import os
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import frappe

from smart_helpdesk.tests import acceptance


def run():
    if not frappe.local.site.startswith("shd-test."):
        raise RuntimeError("Dedicated test site required")
    frappe.set_user("Administrator")
    acceptance.SITE_A = frappe.db.get_value("SHD Site", {"company": acceptance.COMPANY, "customer": acceptance.CUSTOMER_A})
    acceptance.SITE_B = frappe.db.get_value("SHD Site", {"company": acceptance.COMPANY, "customer": acceptance.CUSTOMER_B})
    suffix = frappe.generate_hash(length=8)
    tokens = {}
    for key, customer, site in (("a", acceptance.CUSTOMER_A, acceptance.SITE_A), ("b", acceptance.CUSTOMER_B, acceptance.SITE_B)):
        name = "native-scope-" + key + "-" + suffix + "@example.invalid"
        doc = frappe.get_doc({"doctype": "User", "email": name, "first_name": "Native " + key,
            "send_welcome_email": 0, "roles": [{"role": role} for role in (
                "AIS Service Manager", "Accounts Manager", "Purchase Manager", "Stock Manager", "System Manager")]}).insert()
        doc.api_key = frappe.generate_hash(length=15)
        secret = frappe.generate_hash(length=24)
        doc.api_secret = secret
        doc.save()
        tokens[key] = "token " + doc.api_key + ":" + secret
        for resource in ("Service", "Inventory", "Finance"):
            acceptance.call_as("Administrator", "register", record_type="SHD Access Grant", values={
                "company": acceptance.COMPANY, "customer": customer, "site": site,
                "user": name, "resource_type": resource, "actions": "read,operate"})
    invoice = frappe.db.get_value("Sales Invoice", {"company": acceptance.COMPANY, "custom_shd_work_order": ["is", "set"]}, "name")
    if not invoice:
        raise RuntimeError("Role acceptance invoice required")
    wo = frappe.db.get_value("Sales Invoice", invoice, "custom_shd_work_order")
    native_invoice = frappe.get_doc("Sales Invoice", invoice)
    if native_invoice.docstatus == 0:
        native_invoice.submit()
    payment_name = frappe.db.get_value("Payment Entry Reference", {"reference_doctype": "Sales Invoice", "reference_name": invoice}, "parent")
    if not payment_name:
        from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry
        payment = get_payment_entry("Sales Invoice", invoice)
        payment.paid_amount = payment.received_amount = 50
        payment.paid_to = frappe.db.get_value("Account", {"company": acceptance.COMPANY, "account_type": "Cash", "is_group": 0})
        for reference in payment.references:
            reference.allocated_amount = 50
        payment.reference_no = "SHD-NATIVE-SCOPE"
        payment.reference_date = native_invoice.posting_date
        payment.insert()
        payment.submit()
        payment_name = payment.name
    from frappe.utils.file_manager import save_file
    evidence = save_file("native-scope-" + suffix + ".txt", ("Synthetic private service evidence " + suffix).encode(),
                         "Payment Entry", payment_name, is_private=1)
    frappe.db.commit()

    def request(key, endpoint, payload=None, method="POST"):
        headers = {"Host": frappe.local.site, "Authorization": tokens[key], "Content-Type": "application/json"}
        req = Request("http://127.0.0.1:" + os.environ.get("SHD_TEST_HTTP_PORT", "8000") + endpoint,
            headers=headers, method=method, data=json.dumps(payload).encode() if payload is not None else None)
        try:
            with urlopen(req, timeout=30) as response:
                raw = response.read().decode("utf-8", "replace")
                return response.status, json.loads(raw) if response.headers.get_content_type() == "application/json" else raw
        except HTTPError as error:
            return error.code, error.read().decode("utf-8", "replace")

    checks = []
    for doctype, column in (("Sales Invoice", "custom_shd_work_order"), ("Stock Entry", "custom_shd_work_order"),
                              ("Material Request", "custom_shd_demand"), ("Purchase Order", "custom_shd_demand"),
                              ("Purchase Receipt", "custom_shd_demand"), ("Payment Entry", None)):
        name = payment_name if doctype == "Payment Entry" else frappe.db.get_value(
            doctype, {"company": acceptance.COMPANY, column: ["is", "set"]}, "name")
        if not name:
            checks.append({"case": doctype + "_fixture", "success": False})
            continue
        allowed, _ = request("a", "/api/method/frappe.client.get", {"doctype": doctype, "name": name})
        denied, _ = request("b", "/api/method/frappe.client.get", {"doctype": doctype, "name": name})
        listed, result = request("b", "/api/method/frappe.client.get_list", {
            "doctype": doctype, "fields": ["name"], "filters": {"name": name}})
        checks.append({"case": doctype + "_form_and_list", "allowed_status": allowed, "denied_status": denied,
            "success": allowed == 200 and denied == 403 and listed == 200 and result.get("message") == []})
    path = "/api/method/frappe.desk.reportview.export_query?" + urlencode({"doctype": "Sales Invoice",
        "fields": json.dumps(["name", "grand_total"]), "filters": json.dumps([["name", "=", invoice]]),
        "file_format_type": "CSV", "title": "Synthetic export"})
    status_a, export_a = request("a", path, method="GET")
    status_b, export_b = request("b", path, method="GET")
    checks.append({"case": "native_export_scoped", "allowed_status": status_a, "denied_status": status_b,
        "success": status_a == 200 and invoice in str(export_a) and
                   ((status_b == 200 and invoice not in str(export_b)) or status_b == 403)})
    file_a, body_a = request("a", evidence.file_url, method="GET")
    file_b, _ = request("b", evidence.file_url, method="GET")
    checks.append({"case": "private_native_file", "allowed_status": file_a, "denied_status": file_b,
        "success": file_a == 200 and "Synthetic private service evidence" in str(body_a) and file_b in (403, 404)})
    make_public, _ = request("a", "/api/method/frappe.client.set_value", {
        "doctype": "File", "name": evidence.name, "fieldname": "is_private", "value": 0})
    remove_origin, _ = request("a", "/api/method/frappe.client.set_value", {
        "doctype": "Sales Invoice", "name": invoice, "fieldname": "custom_shd_work_order", "value": ""})
    private_after, _ = request("a", evidence.file_url, method="GET")
    public_after, public_body = request("b", evidence.file_url.replace("/private/files/", "/files/"), method="GET")
    public_exists = Path(frappe.get_site_path("public", "files", evidence.file_url.rsplit("/", 1)[-1])).is_file()
    frappe.db.rollback()
    checks.append({"case": "cannot_remove_origin_or_publish_file", "public_status": make_public, "origin_status": remove_origin,
        "private_after": private_after, "public_after": public_after,
        "public_file_exists": public_exists,
        "success": make_public in (403, 417) and remove_origin in (403, 417) and private_after == 200 and
            public_after in (403, 404, 500) and not public_exists and "Synthetic private service evidence" not in str(public_body) and
            frappe.db.get_value("File", evidence.name, "is_private") == 1 and
            frappe.db.get_value("Sales Invoice", invoice, "custom_shd_work_order") == wo})
    report = {"scope": "native_scope_http", "checks": checks, "success": all(c["success"] for c in checks),
        "limitations": ["Pinned Frappe development static middleware raises NotFound as HTTP 500 for absent /files paths; absence is also checked on disk. Production static 404 handling is not exercised."]}
    print(json.dumps(report))
    if not report["success"]:
        raise RuntimeError("Native list/form/export/file scope regression")
    return report
