"""Native accounting actions exposed by the web app, with native rights intact."""
from decimal import Decimal, InvalidOperation

import frappe
from frappe.utils import getdate, today

from smart_helpdesk.api import command
from smart_helpdesk.core import check_modified, event, locked, scope
from smart_helpdesk.security import require


def invoice_source(invoice, expected_modified, action):
    doc = frappe.get_doc("Sales Invoice", invoice, for_update=True)
    doc.check_permission("read")
    doc.check_permission(action)
    if not doc.get("custom_shd_work_order") or doc.is_return:
        frappe.throw("Chỉ hỗ trợ hóa đơn dịch vụ có công việc nguồn.")
    wo = locked("SHD Work Order", doc.custom_shd_work_order)
    require(frappe._dict(doctype="SHD Charge", **scope(wo), work_order=wo.name), "operate")
    if (doc.company, doc.customer) != (wo.company, wo.customer):
        frappe.throw("Hóa đơn không khớp phạm vi công việc.")
    check_modified(doc, expected_modified)
    if frappe.flags.shd_access_checks is not None:
        frappe.flags.shd_access_checks.append({"doctype":doc.doctype, "name":doc.name, "native_permission":action})
    return doc, wo


@command("AIS Billing Accountant")
def submit_service_invoice(invoice, expected_modified):
    doc, _ = invoice_source(invoice, expected_modified, "submit")
    if doc.docstatus != 0:
        frappe.throw("Chỉ phát hành hóa đơn đang nháp.")
    # All existing invoice approval, ledger and no-second-stock-issue hooks run.
    doc.submit()
    return {"doctype": doc.doctype, "name": doc.name, "docstatus": doc.docstatus}


@command("AIS Billing Accountant")
def receive_service_payment(invoice, expected_modified, amount, paid_to, reference_no, reference_date):
    doc, wo = invoice_source(invoice, expected_modified, "read")
    if doc.docstatus != 1 or doc.outstanding_amount <= 0:
        frappe.throw("Hóa đơn phải đã phát hành và còn công nợ.")
    try:
        amount = Decimal(str(amount))
        if not amount.is_finite() or amount <= 0 or amount > Decimal(str(doc.outstanding_amount)):
            raise ValueError
        if amount != amount.quantize(Decimal("0.01")):
            raise ValueError
    except (InvalidOperation, ValueError):
        frappe.throw("Nhập số tiền dương không vượt số còn phải thu, tối đa hai chữ số thập phân.")
    if not isinstance(reference_no, str) or not reference_no.strip() or len(reference_no) > 140:
        frappe.throw("Cần tham chiếu giao dịch thu tiền.")
    if not reference_date or getdate(reference_date) > getdate(today()):
        frappe.throw("Ngày giao dịch không được ở tương lai.")
    account = frappe.get_doc("Account", paid_to)
    account.check_permission("read")
    if (account.company != doc.company or account.is_group or account.disabled
            or account.account_type not in {"Bank", "Cash"} or account.account_currency != doc.currency
            or doc.currency != frappe.db.get_value("Company", doc.company, "default_currency")):
        frappe.throw("Chọn tài khoản ngân hàng/tiền mặt cùng công ty và tiền tệ hóa đơn.")
    frappe.has_permission("Payment Entry", "create", throw=True)
    frappe.has_permission("Payment Entry", "submit", throw=True)
    from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry
    payment = get_payment_entry("Sales Invoice", doc.name, bank_account=paid_to,
                                bank_amount=float(amount), reference_date=reference_date)
    payment.paid_amount = payment.received_amount = float(amount)
    payment.reference_no = reference_no.strip()
    payment.reference_date = getdate(reference_date)
    # A single allocation to this source; no FX, write-off or advance allocation.
    if len(payment.references) != 1:
        frappe.throw("Chứng từ phải có đúng một hóa đơn nguồn.")
    for row in payment.references:
        if row.reference_doctype != "Sales Invoice" or row.reference_name != doc.name:
            frappe.throw("Chứng từ thu tiền có nguồn ngoài hóa đơn đã chọn.")
        row.allocated_amount = float(amount)
    payment.deductions = []
    payment.insert()
    payment.submit()
    if frappe.flags.shd_access_checks is not None:
        frappe.flags.shd_access_checks.append({"doctype":payment.doctype, "name":payment.name, "native_permission":"submit"})
    event(wo, "ServicePaymentRecorded")
    return {"doctype": payment.doctype, "name": payment.name, "docstatus": payment.docstatus,
            "invoice": doc.name, "amount": str(amount)}


def role_admin():
    if frappe.session.user != "Administrator" and "System Manager" not in frappe.get_roles():
        frappe.throw("Quản trị tài khoản cần quyền quản trị hệ thống native.", frappe.PermissionError)


MANAGED_NATIVE_ROLES = {"Stock User", "Stock Manager", "Purchase User", "Purchase Manager", "Accounts User", "Accounts Manager"}
NATIVE_ROLE_ALLOWANCE = {
    "AIS Service Manager": MANAGED_NATIVE_ROLES,
    "AIS Warehouse Keeper": {"Stock User"},
    "AIS Purchasing": {"Purchase User"},
    "AIS Billing Accountant": {"Accounts User"},
}


@command("System Manager")
def set_workspace_roles(user, roles, remove_conflicting_native_roles=False):
    """Do not silently retain stock/finance powers after changing app duties."""
    from smart_helpdesk.schema import ROLES
    role_admin()
    if user in {"Administrator", "Guest", frappe.session.user}:
        frappe.throw("Không thay vai trò tài khoản hệ thống hoặc tài khoản đang sử dụng.")
    if not isinstance(roles, list) or any(not isinstance(role,str) or role not in ROLES for role in roles):
        frappe.throw("Chỉ được chọn vai trò Smart HelpDesk.")
    if not isinstance(remove_conflicting_native_roles, bool):
        frappe.throw("Lựa chọn thu hồi quyền native phải là boolean.")
    doc = frappe.get_doc("User", user, for_update=True)
    doc.check_permission("write")
    selected = sorted(set(roles))
    retained = [row.role for row in doc.roles if row.role not in ROLES]
    allowed_native = set().union(*(NATIVE_ROLE_ALLOWANCE.get(role, set()) for role in selected))
    conflicts = sorted(set(retained) & (MANAGED_NATIVE_ROLES - allowed_native)) if selected else []
    if conflicts and not remove_conflicting_native_roles:
        frappe.throw("Vai trò mới còn quyền ERP không phù hợp: " + ", ".join(conflicts)
                     + ". Chọn thu hồi các quyền này trước khi lưu.")
    retained = [role for role in retained if role not in conflicts]
    doc.set("roles", [{"role":role} for role in retained + selected])
    doc.save()
    if frappe.flags.shd_access_checks is not None:
        frappe.flags.shd_access_checks.append({"doctype":"User", "name":user, "native_permission":"write"})
    frappe.clear_cache(user=user)
    from smart_helpdesk.workspaces import landing
    return {"user":user,"roles":selected,"landing":landing(user),"removed_native_roles":conflicts}
