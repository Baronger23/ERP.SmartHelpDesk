"""Read-only role/source regression on the existing synthetic full-demo site."""
import json

import frappe

from smart_helpdesk import workspace_api
from smart_helpdesk.staff_home import home
from smart_helpdesk.workspaces import access, require


def run():
    if frappe.local.site != "shd-test.full-dev.localhost":
        raise RuntimeError("Use the existing synthetic full-demo site; never recreate it")
    previous = frappe.session.user
    checks = {}
    def denied(fn):
        try:
            fn()
        except frappe.PermissionError:
            frappe.clear_messages()
            return True
        return False
    personas = {
        "Guest": "login", "Administrator": "ops",
        "demo.ops.manager@example.invalid": "tech",
        "demo.tech@example.invalid": "tech",
        "demo.ops.dispatch.1@example.invalid": "ops",
        "demo.ops.keeper@example.invalid": "ops",
        "demo.ops.purchase@example.invalid": "ops",
        "demo.ops.accounting@example.invalid": "ops",
        "demo.ops.customer.01@example.invalid": "customer",
    }
    try:
        for user, expected in personas.items():
            frappe.set_user(user)
            checks["landing_" + user] = home(user) == expected
            if user == "Guest":
                checks["guest_bootstrap_denied"] = denied(workspace_api.bootstrap)
                continue
            for area in ("customer", "tech", "ops"):
                if not access()[area]:
                    checks[user + "_denied_" + area] = denied(lambda: require(area))
            if access()["ops"]:
                data = workspace_api.bootstrap()
                checks[user + "_bootstrap_role"] = data["roles"] == frappe.get_roles()
                if user == "Administrator" or "AIS Service Manager" in frappe.get_roles():
                    checks[user + "_ten_modules"] = len(data["modules"]) == 10
                if "AIS Dispatcher" in frappe.get_roles():
                    ids = {module["id"] for module in data["modules"]}
                    checks["dispatcher_no_finance_admin"] = "M07" not in ids and "M10" not in ids
                    checks["dispatcher_arbitrary_doctype_denied"] = denied(lambda: workspace_api.records("User"))
                    checks["dispatcher_admin_source_denied"] = denied(lambda: workspace_api.records("SHD Access Grant"))
                    checks["dispatcher_finance_source_denied"] = denied(lambda: workspace_api.records("Sales Invoice"))
            else:
                checks[user + "_bootstrap_denied"] = denied(workspace_api.bootstrap)
        frappe.set_user("demo.ops.dispatch.1@example.invalid")
        data = workspace_api.records("SHD Request")
        checks["source_pagination_bounded"] = len(data["items"]) <= 20
        if data["items"]:
            source = data["items"][0]
            record = workspace_api.record("SHD Request", source.name)
            checks["source_detail_same_id"] = record["doc"]["name"] == source.name
            checks["source_detail_native_read"] = frappe.has_permission("SHD Request", "read", source.name)
        frappe.set_user("Administrator")
        other_work = frappe.get_all("SHD Work Order", filters={"technician":["not in",["demo.tech@example.invalid",""]]},
                                     pluck="name", limit_page_length=1)
        frappe.set_user("demo.tech@example.invalid")
        if not other_work:
            raise RuntimeError("A work order assigned to another technician is required")
        from smart_helpdesk.tech_api import source as tech_source
        checks["technician_other_source_denied"] = denied(lambda: tech_source("SHD Work Order",other_work[0]))
        checks["technician_list_assignment_scope"] = all(
            frappe.db.get_value("SHD Work Order",row.name,"technician") == frappe.session.user
            for row in frappe.get_list("SHD Work Order",fields=["name"],limit_page_length=0))
        checks["technician_ops_denied"] = denied(lambda: require("ops"))
        checks["technician_ops_source_denied"] = denied(lambda: workspace_api.records("SHD Work Order"))
        frappe.set_user("Administrator")
        # Pure role combinations use a transaction-local user and native Role
        # calculation. No credentials or existing account settings are changed.
        user = frappe.get_doc({"doctype":"User", "email":"workspace.mixed@example.invalid",
                               "first_name":"Synthetic mixed role", "send_welcome_email":0,
                               "roles":[{"role":"AIS Customer Portal"},{"role":"AIS Dispatcher"}]})
        user.insert(ignore_permissions=True)
        checks["mixed_staff_precedes_customer"] = home(user.name) == "ops" and not access(user.name)["customer"]
        unassigned = frappe.get_doc({"doctype":"User", "email":"workspace.unassigned@example.invalid",
                                    "first_name":"Synthetic unassigned", "send_welcome_email":0})
        unassigned.insert(ignore_permissions=True)
        checks["unassigned_fail_closed"] = home(unassigned.name) == "app-entry" and not any(access(unassigned.name).values())
        from smart_helpdesk.api import execute
        before_roles = {row.role for row in unassigned.roles}
        changed = execute("set_workspace_roles", {"user":unassigned.name,"roles":["AIS Dispatcher"]}, "workspace-roles-native-001")
        checks["native_role_update_landing"] = changed["landing"] == "ops"
        unassigned.reload()
        checks["native_roles_retained"] = before_roles <= {row.role for row in unassigned.roles}
        checks["native_role_update_replay"] = execute("set_workspace_roles", {"user":unassigned.name,"roles":["AIS Dispatcher"]}, "workspace-roles-native-001") == changed
        checks["role_admin_no_secrets"] = all(not any(key in row for key in ("password","new_password","api_secret","api_key")) for row in workspace_api.users()["items"])
        frappe.set_user("demo.ops.manager@example.invalid")
        checks["manager_cannot_assign_roles"] = denied(lambda: execute("set_workspace_roles",{"user":unassigned.name,"roles":["AIS Service Manager"]},"workspace-role-denied-001"))
        checks["manager_cannot_list_users"] = denied(workspace_api.users)
        report = {"checks": checks, "success": all(checks.values()), "count": len(checks)}
        print(json.dumps(report))
        if not report["success"]:
            raise AssertionError("Workspace role/source regression failed")
        return report
    finally:
        frappe.db.rollback()
        frappe.set_user(previous)


def prepare_browser():
    if frappe.local.site != "shd-test.full-dev.localhost":
        raise RuntimeError("Only the synthetic full-demo site")
    frappe.set_user("Administrator")
    name = "shd.workspace.qa.1212@example.invalid"
    if frappe.db.exists("User", name):
        raise RuntimeError("Fresh browser role fixture already exists; do not reset it")
    user = frappe.get_doc({"doctype":"User","email":name,"first_name":"QA Workspace 1212", "send_welcome_email":0})
    user.insert(ignore_permissions=True)
    frappe.db.commit()
    return {"user":user.name,"password_set":False,"grants":0,"purpose":"Fresh synthetic role assignment browser case"}


def finance():
    """Post and partially pay a current synthetic draft, then roll back all facts."""
    if frappe.local.site != "shd-test.full-dev.localhost":
        raise RuntimeError("Use only the synthetic full-demo site")
    from smart_helpdesk.api import execute
    from smart_helpdesk.commercial import valid_approval
    from frappe.utils import today
    previous = frappe.session.user
    checks = {}
    try:
        frappe.set_user("Administrator")
        candidates = frappe.get_all("Sales Invoice", filters={"docstatus":0,"custom_shd_abandoned":0,
                                    "custom_shd_work_order":["is","set"]}, fields=["name","custom_shd_work_order"])
        chosen = None
        for row in candidates:
            wo = frappe.get_doc("SHD Work Order", row.custom_shd_work_order)
            if wo.status != "Customer accepted":
                continue
            try:
                valid_approval(wo)
            except frappe.ValidationError:
                frappe.clear_messages()
                continue
            chosen = row.name
            break
        if not chosen:
            raise RuntimeError("A current synthetic approved draft invoice is required")
        invoice = frappe.get_doc("Sales Invoice", chosen)
        user = "demo.accounting@example.invalid" if invoice.company != "GlowUP (Demo)" else "demo.ops.accounting@example.invalid"
        account = frappe.db.get_value("Account", {"company":invoice.company,"account_type":"Cash","is_group":0,"disabled":0}, "name")
        frappe.set_user(user)
        payload = {"invoice":chosen,"expected_modified":str(invoice.modified)}
        posted = execute("submit_service_invoice", payload, "workspace-native-submit-001")
        checks["native_submit"] = posted["docstatus"] == 1
        checks["submit_replay"] = execute("submit_service_invoice", payload, "workspace-native-submit-001") == posted
        invoice.reload()
        outstanding = invoice.outstanding_amount
        payload = {"invoice":chosen,"expected_modified":str(invoice.modified),"amount":str(outstanding/2),
                   "paid_to":account,"reference_no":"SYNTHETIC-WORKSPACE-ROLLBACK","reference_date":today()}
        paid = execute("receive_service_payment", payload, "workspace-native-payment-001")
        checks["payment_submitted"] = paid["docstatus"] == 1
        checks["payment_replay"] = execute("receive_service_payment", payload, "workspace-native-payment-001") == paid
        invoice.reload()
        checks["partial_outstanding"] = invoice.outstanding_amount == outstanding/2
        payment = frappe.get_doc("Payment Entry", paid["name"])
        checks["native_payment_actor"] = payment.owner == user
        checks["native_payment_scope"] = payment.company == invoice.company and payment.party == invoice.customer
        checks["native_gl_created"] = bool(frappe.db.exists("GL Entry", {"voucher_type":"Payment Entry","voucher_no":payment.name}))
        checks["no_second_stock_issue"] = not frappe.db.exists("Stock Ledger Entry", {"voucher_type":"Sales Invoice","voucher_no":chosen})
        from smart_helpdesk.core import scope
        checks["finance_scope_source"] = bool(scope(frappe.get_doc("SHD Work Order",invoice.custom_shd_work_order)))
        def rejected(payload, key):
            try:
                execute("receive_service_payment",payload,key)
            except (frappe.ValidationError,frappe.PermissionError):
                frappe.clear_messages()
                return True
            return False
        changed_payload = {**payload,"expected_modified":str(invoice.modified),"amount":str(outstanding*2)}
        checks["overpayment_denied"] = rejected(changed_payload,"workspace-overpayment-001")
        checks["stale_payment_denied"] = rejected({**payload,"expected_modified":"2000-01-01 00:00:00"},"workspace-stale-payment-001")
        frappe.db.savepoint("workspace_finance_revoke")
        grants = frappe.get_all("SHD Access Grant",filters={"user":user,"resource_type":["in",["Finance","All"]],"status":"Active"},pluck="name")
        for grant in grants:
            frappe.db.set_value("SHD Access Grant",grant,"actions","read")
        checks["replay_rechecks_finance_operate"] = rejected(payload,"workspace-native-payment-001")
        frappe.db.rollback(save_point="workspace_finance_revoke")
        frappe.set_user("demo.ops.keeper@example.invalid")
        try:
            execute("receive_service_payment",payload,"workspace-native-denial-001")
        except frappe.PermissionError:
            checks["keeper_denied_payment"] = True
            frappe.clear_messages()
        report = {"checks":checks,"success":all(checks.values()),"count":len(checks),
                  "invoice":chosen,"accounting_actor":user,"rolled_back":True}
        print(json.dumps(report))
        if not report["success"]:
            raise AssertionError("Native finance workspace regression failed")
        return report
    finally:
        frappe.db.rollback()
        frappe.set_user(previous)
