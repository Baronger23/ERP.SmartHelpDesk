"""Permission-filtered overview and registers for the Smart Helpdesk Desk pages."""
import frappe
from frappe.utils import cint

from smart_helpdesk.schema import ROLES
from smart_helpdesk.security import grants


MODULES = (
    ("M01", "Khách hàng & hợp đồng", "shd-customers", "SHD Agreement", "Hợp đồng", "Địa điểm, hợp đồng và thẩm quyền khách hàng."),
    ("M02", "Tiếp nhận & SLA", "shd-intake", "SHD Request", "Yêu cầu", "Tiếp nhận, phân loại và theo dõi hạn xử lý."),
    ("M03", "Điều phối & tác nghiệp", "shd-dispatch", "SHD Work Order", "Công việc", "Lịch kỹ thuật viên, các lượt làm việc và nghiệm thu."),
    ("M04", "Thiết bị & bảo trì", "shd-maintenance", "SHD Equipment", "Thiết bị", "Lịch sử máy, bảo trì định kỳ và bất thường."),
    ("M05", "Kho & vật tư", "shd-materials", "SHD Reservation", "Phiếu giữ", "Kế hoạch vật tư, bàn giao, xuất dùng và kiểm kê."),
    ("M06", "Mua hàng", "shd-purchasing", "SHD Demand", "Nhu cầu", "Phần thiếu, đơn mua, nhận hàng và mua bù."),
    ("M07", "Chi phí & hóa đơn", "shd-finance", "SHD Estimate", "Dự toán", "Duyệt chi phí, đối soát, hóa đơn và công nợ."),
    ("M08", "Báo cáo & KPI", "shd-kpi", "SHD KPI Snapshot", "Bản báo cáo", "SLA, chất lượng dịch vụ, PM và tài chính."),
    ("M09", "Tri thức kỹ thuật", "shd-knowledge-catalog", "SHD Knowledge", "Tài liệu", "Tra cứu nguồn, phiên bản và hiệu lực tài liệu."),
    ("M10", "Quản trị & kiểm soát", "shd-administration", "SHD Access Grant", "Phân quyền", "Phạm vi truy cập, thẩm quyền và dấu vết nghiệp vụ."),
)

REGISTERS = {
    "customers": {
        "page": "shd-customers",
        "tabs": (
            ("agreements", "Hợp đồng", "SHD Agreement", [("title", "Hợp đồng"), ("customer", "Khách hàng"), ("service_type", "Dịch vụ"), ("valid_from", "Từ ngày"), ("valid_until", "Đến ngày"), ("status", "Trạng thái")]),
            ("sites", "Địa điểm", "SHD Site", [("title", "Địa điểm"), ("customer", "Khách hàng"), ("address", "Địa chỉ"), ("status", "Trạng thái")]),
            ("authorities", "Thẩm quyền khách hàng", "SHD Contact Authority", [("user", "Người đại diện"), ("customer", "Khách hàng"), ("authority", "Thẩm quyền"), ("valid_until", "Đến ngày"), ("status", "Trạng thái")]),
        ),
    },
    "administration": {
        "page": "shd-administration",
        "tabs": (
            ("grants", "Phân quyền truy cập", "SHD Access Grant", [("user", "Tài khoản"), ("company", "Công ty"), ("customer", "Khách hàng"), ("resource_type", "Phạm vi"), ("actions", "Quyền"), ("status", "Trạng thái")]),
            ("authorities", "Thẩm quyền khách hàng", "SHD Contact Authority", [("user", "Người đại diện"), ("customer", "Khách hàng"), ("authority", "Thẩm quyền"), ("valid_until", "Đến ngày"), ("status", "Trạng thái")]),
            ("commands", "Biên nhận thao tác", "SHD Command", [("command_type", "Thao tác"), ("actor", "Người thực hiện"), ("company", "Công ty"), ("creation", "Thời điểm"), ("status", "Kết quả")]),
            ("events", "Nhật ký nghiệp vụ", "SHD Event", [("event_type", "Sự kiện"), ("actor", "Người thực hiện"), ("aggregate_type", "Loại hồ sơ"), ("aggregate_id", "Mã hồ sơ"), ("occurred_at", "Thời điểm")]),
        ),
    },
}


def _staff():
    from smart_helpdesk.workspaces import require
    require("ops")


def _page_allowed(name):
    return bool(frappe.db.exists("Page", name) and frappe.get_cached_doc("Page", name).is_permitted())


def _companies():
    if frappe.session.user == "Administrator":
        return frappe.get_list("Company", pluck="name", order_by="name", limit_page_length=0)
    from frappe.utils import get_datetime, now_datetime
    return sorted({row.company for row in grants() if row.company and "read" in row.actions.split(",")
                   and (not row.valid_until or get_datetime(row.valid_until) > now_datetime())})


def _filters(company):
    if company and company not in _companies():
        frappe.throw("Company outside your access scope", frappe.PermissionError)
    return {"company": company} if company else {}


def _count(doctype, filters):
    if not frappe.has_permission(doctype, "read"):
        return None
    rows = frappe.get_list(doctype, filters=filters, fields=[{"COUNT": "name", "as": "total"}], limit_page_length=1)
    return cint(rows[0].total) if rows else 0


@frappe.whitelist()
def overview(company=None):
    _staff()
    filters = _filters(company)
    modules = [{"id": key, "title": title, "route": route, "description": description,
                "count": _count(doctype, filters), "count_label": label}
               for key, title, route, doctype, label, description in MODULES if _page_allowed(route)]
    metrics = []
    for label, doctype, status in (
        ("Yêu cầu đang mở", "SHD Request", ["not in", ["Closed", "Cancelled", "Rejected", "Duplicate"]]),
        ("Chờ phân công", "SHD Work Order", "Planned"),
        ("Đang thực hiện", "SHD Work Order", "In progress"),
        ("Chờ nghiệm thu", "SHD Work Order", "Technically complete"),
    ):
        count = _count(doctype, {**filters, "status": status})
        if count is not None:
            metrics.append({"label": label, "value": count})
    return {"modules": modules, "metrics": metrics, "companies": _companies(), "company": company}


def _tabs(module):
    config = REGISTERS.get(module)
    if not config or not _page_allowed(config["page"]):
        frappe.throw("Module outside your access scope", frappe.PermissionError)
    manager = frappe.session.user == "Administrator" or "AIS Service Manager" in frappe.get_roles()
    return [tab for tab in config["tabs"] if frappe.has_permission(tab[2], "read")
            and (tab[2] != "SHD Contact Authority" or manager)]


@frappe.whitelist()
def register(module, tab=None, company=None, query="", status=None, offset=0):
    _staff()
    tabs = _tabs(module)
    if not tabs:
        frappe.throw("No readable registers", frappe.PermissionError)
    selected = next((row for row in tabs if row[0] == (tab or tabs[0][0])), None)
    if not selected:
        frappe.throw("Register outside your access scope", frappe.PermissionError)
    key, label, doctype, columns = selected
    query = str(query or "").strip()
    if len(query) > 200:
        frappe.throw("Search must be at most 200 characters")
    filters = _filters(company)
    if status:
        filters["status"] = str(status)[:80]
    offset = max(0, cint(offset))
    fields = list(dict.fromkeys(["name"] + [field for field, _ in columns]))
    searchable = [field for field, _ in columns if field not in ("valid_from", "valid_until", "creation", "occurred_at")]
    matches = [[field, "like", "%" + query + "%"] for field in ["name"] + searchable] if query else None
    rows = frappe.get_list(doctype, filters=filters, or_filters=matches, fields=fields,
                           order_by="modified desc, name", limit_start=offset, limit_page_length=21)
    return {"module": module, "tab": key, "label": label, "doctype": doctype,
            "tabs": [{"key": row[0], "label": row[1]} for row in tabs],
            "columns": [{"field": field, "label": title} for field, title in columns],
            "items": rows[:20], "has_more": len(rows) > 20, "offset": offset,
            "companies": _companies(), "company": company}
