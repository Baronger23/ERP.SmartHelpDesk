"""Bounded, permission-filtered discovery for the four C workspaces. No writes."""
import frappe
from frappe.utils import now_datetime, get_datetime

from smart_helpdesk.query_contract import envelope
from smart_helpdesk.security import permits, roles
from smart_helpdesk.supply_queries import _unavailable, read_arguments


DOMAINS = {
    "materials": {"AIS Warehouse Keeper", "AIS Dispatcher", "AIS Field Technician", "AIS Service Manager"},
    "purchasing": {"AIS Purchasing", "AIS Warehouse Keeper", "AIS Dispatcher", "AIS Service Manager"},
    "finance": {"AIS Billing Accountant", "AIS Service Manager"},
    "knowledge": {"AIS Knowledge Reviewer", "AIS Service Manager", "AIS Field Technician", "AIS Dispatcher"},
}


def _children(doctype, wo, fields):
    """None means unknown, never absence. Reject incomplete source collections."""
    try:
        rows = frappe.get_list(doctype, filters={"work_order": wo.name},
                               fields=["name", *fields], limit_page_length=101)
        if len(rows) > 100:
            return None
        docs = [frappe.get_doc(doctype, row.name) for row in rows]
        if any(not permits(doc, "read") or any(doc.get(k) != wo.get(k)
               for k in ("company", "customer", "site")) for doc in docs):
            return None
        return docs
    except frappe.PermissionError:
        return None


def _finance_hint(wo):
    charges = _children("SHD Charge", wo, ["source_name", "sales_invoice", "billing_policy", "status"])
    # Historical quote expiry does not undo an invoice already issued.
    if charges is not None and any(row.sales_invoice for row in charges):
        return "Có hóa đơn — mở để kiểm ghi sổ, công nợ và nguồn phí còn lại", "invoice"
    estimates = _children("SHD Estimate", wo, ["status", "expires_at"])
    if estimates is None:
        return "Cần kiểm quyền đọc dự toán", "unknown"
    current = next((row for row in estimates if row.name == wo.estimate), None)
    if wo.estimate and current is None:
        return "Chưa đọc đủ dự toán hiện hành", "unknown"
    if not current:
        if wo.status in ("Technically complete", "Customer accepted", "Closed", "Cancelled"):
            return "Chưa có dự toán — xem hồ sơ trước khi xử lý", "review"
        return "Chưa lập dự toán", "estimate"
    if current.status == "Awaiting approval":
        expired = not current.expires_at or get_datetime(current.expires_at) <= now_datetime()
        return ("Dự toán hết hạn — cần xem lại" if expired else "Chờ khách quyết định dự toán"), "approval"
    if current.status != "Approved":
        return "Dự toán chưa được duyệt — xem lý do", "approval"
    if not current.expires_at or get_datetime(current.expires_at) <= now_datetime():
        return "Dự toán đã duyệt nhưng hết hiệu lực — kiểm lại", "approval"
    uses = _children("SHD Material Use", wo, [])
    times = _children("SHD Time Log", wo, [])
    if any(rows is None for rows in (charges, uses, times)):
        return "Chưa đủ quyền đối chiếu nguồn phí", "unknown"
    charged = {(row.source_type, row.source_name) for row in charges}
    if any((kind, row.name) not in charged for kind, rows in (("Material", uses), ("Time", times)) for row in rows):
        return "Có nguồn vật tư / giờ công chưa đối soát", "reconcile"
    if any(row.status == "Reconciled" and row.billing_policy == "Billable" and not row.sales_invoice for row in charges):
        return ("Có phí chờ lập hóa đơn" if wo.status == "Customer accepted"
                else "Có phí — chờ khách nghiệm thu trước lập hóa đơn"), "invoice"
    return "Chưa có nguồn phí mới — chờ thực hiện", "waiting"


@frappe.whitelist(methods=["POST"])
def get_worklist(domain=None, query="", offset=0, **unexpected):
    read_arguments("smart_helpdesk.workbench_queries.get_worklist", unexpected, {"domain", "query", "offset"})
    if domain not in DOMAINS or frappe.session.user == "Guest" or (
        frappe.session.user != "Administrator" and not roles().intersection(DOMAINS[domain])
    ):
        _unavailable()
    if not isinstance(query, str) or len(query) > 200 or isinstance(offset, bool) or not str(offset).isdigit():
        frappe.throw("Valid query and offset required")
    offset = int(offset)
    if offset > 10000:
        frappe.throw("Offset too large")
    if domain == "knowledge":
        # Native list policy hides drafts from technicians; never bypass that policy.
        filters = {"status": ["in", ["Draft", "Published"]]}
        if query.strip():
            filters["title"] = ["like", "%" + query.strip() + "%"]
        rows = frappe.get_list("SHD Knowledge", filters=filters,
            fields=["name", "title", "status", "owner", "effective_from", "effective_until"],
            order_by="modified desc, name desc", limit_start=offset, limit_page_length=21)
        items = []
        for row in rows[:20]:
            doc = frappe.get_doc("SHD Knowledge", row.name)
            if not permits(doc, "read"):
                continue
            hint = "Đã công bố — xem hướng dẫn"
            if row.status == "Draft":
                hint = "Bản nháp của bạn — cần người khác duyệt" if row.owner == frappe.session.user else "Bản nháp — cần xem xét trước công bố"
            elif row.effective_until and get_datetime(row.effective_until) <= now_datetime():
                hint = "Tài liệu hết hiệu lực — cần xem lại"
            elif row.effective_from and get_datetime(row.effective_from) > now_datetime():
                hint = "Đã công bố nhưng chưa đến hiệu lực — chưa dùng để tác nghiệp"
            items.append({"name": row.name, "title": row.title, "customer": doc.customer,
                          "status": row.status, "task": hint, "category": "knowledge", "doctype": "SHD Knowledge"})
    else:
        filters = {"status": ["not in", ["Cancelled", "Closed"]]}
        search = [[key, "like", "%" + query.strip() + "%"] for key in ("name", "scope", "customer")] if query.strip() else None
        rows = frappe.get_list("SHD Work Order", filters=filters, or_filters=search,
            fields=["name"], order_by="modified desc, name desc", limit_start=offset, limit_page_length=21)
        items = []
        for row in rows[:20]:
            wo = frappe.get_doc("SHD Work Order", row.name)
            if not permits(wo, "read"):
                continue
            if domain == "finance":
                task, category = _finance_hint(wo)
            elif domain == "purchasing":
                demands = _children("SHD Demand", wo, ["status"])
                if demands is None:
                    task, category = "Chưa đủ quyền đọc nhu cầu", "unknown"
                elif any(d.status not in ("Fulfilled", "Closed short", "Cancelled") for d in demands):
                    task, category = "Có nhu cầu chưa kết thúc — xem nguồn mua và lượng còn thiếu", "supply"
                else:
                    task, category = "Chưa có nhu cầu mở trong ca — chỉ tra cứu", "waiting"
            else:
                plans = _children("SHD Material Plan Line", wo, [])
                reviews = _children("SHD Stock Review", wo, ["status"])
                if plans is None or reviews is None:
                    task, category = "Chưa đủ quyền đọc kế hoạch / kiểm kê", "unknown"
                elif any(r.status == "Pending" for r in reviews):
                    task, category = "Có kiểm kê chờ xử lý", "count"
                elif not plans:
                    task, category = "Chưa khai kế hoạch vật tư — kiểm tra ca có cần vật tư", "plan"
                else:
                    task, category = "Đối chiếu kế hoạch, giữ chỗ và hàng bàn giao", "custody"
            items.append({"name": wo.name, "title": wo.scope, "customer": wo.customer,
                          "status": wo.status, "task": task, "category": category, "doctype": wo.doctype})
    return envelope({"items": items, "advisory": True},
                    {"offset": offset, "limit": 20, "has_more": len(rows) > 20})
