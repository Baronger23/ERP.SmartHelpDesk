"""Additive local demo data, created through the real SHD business commands.

Run: bench --site shd.localhost execute smart_helpdesk.demo.seed
Never called on install/migrate. Stable receipts prevent duplicate stock,
purchases and invoices on subsequent runs. Existing demo work is not reset.
"""
import json
from datetime import timedelta
from pathlib import Path

import frappe
from frappe.utils import get_datetime, now_datetime

from smart_helpdesk.api import execute
from smart_helpdesk.core import data, digest
from smart_helpdesk.schema import SCHEMAS

COMPANY = "SHD Demo"
CUSTOMERS = ("DEMO - Nhà máy An Phú", "DEMO - Nhà máy Bình Minh")
STORE = "DEMO Kho chính - SDM"
QUARANTINE = "DEMO Kho cách ly - SDM"
PART = "DEMO-FILTER-001"
SPARE = "DEMO-BEARING-001"
LABOR = "DEMO-LABOR"
SELLING = "DEMO Selling VND"
BUYING = "DEMO Buying VND"
SUPPLIER = "DEMO - Phụ tùng Việt"
USERS = {
    "manager": ("Quản lý dịch vụ", ["AIS Service Manager", "Purchase Manager", "Stock Manager", "Accounts User"]),
    "dispatch": ("Điều phối viên", ["AIS Dispatcher"]),
    "tech": ("Kỹ thuật viên", ["AIS Field Technician", "Stock User"]),
    "keeper": ("Thủ kho", ["AIS Warehouse Keeper", "Stock User", "Purchase User", "Accounts User"]),
    "purchase": ("Nhân viên mua hàng", ["AIS Purchasing", "Purchase User", "Stock User", "Accounts User"]),
    "accounting": ("Kế toán dịch vụ", ["AIS Billing Accountant", "Accounts User"]),
    "reviewer": ("Duyệt tri thức", ["AIS Knowledge Reviewer"]),
    "customer.a": ("Đại diện An Phú", ["AIS Customer Portal"]),
    "customer.b": ("Đại diện Bình Minh", ["AIS Customer Portal"]),
}


def _is_demo_site():
    return frappe.local.site == "shd.localhost" or (
        frappe.local.site.startswith("shd-test.") and frappe.conf.get("allow_tests")
    )


def user(role):
    return f"demo.{role}@example.invalid"


def _native(doctype, name, **values):
    if not frappe.db.exists(doctype, name):
        doc = frappe.get_doc({"doctype": doctype, **values}).insert()
        if doc.name != name:
            frappe.throw(f"Unexpected demo master name: {doctype} {doc.name}")
    return name


def _step(label, actor, command, **payload):
    """Resume seed receipts, without reapplying a workflow the presenter changed."""
    key = "shd-local-demo-v1:" + label
    receipt = digest({"actor": actor, "command": command, "key": key})
    frappe.flags.shd_demo_receipts.append(receipt)
    existing = frappe.db.get_value("SHD Command", receipt, ["status", "result"], as_dict=True)
    if existing:
        if existing.status != "Applied":
            frappe.throw("Incomplete demo receipt: " + label)
        return data(existing.result)
    frappe.set_user(actor)
    try:
        return execute(command, payload, key)
    finally:
        frappe.set_user("Administrator")


def _master(label, doctype, values):
    return _step(label, "Administrator", "register", record_type=doctype, values=values)["name"]


def _activate(label, doctype, name):
    return _step(label, user("manager") if doctype != "SHD Knowledge" else user("reviewer"),
                 "activate", record_type=doctype, name=name)


def _native_masters(now):
    if not frappe.db.exists("Warehouse Type", "Transit"):
        from erpnext.setup.setup_wizard.operations.install_fixtures import install
        install("Vietnam")
    if not frappe.db.get_value("Currency", "VND", "enabled"):
        frappe.db.set_value("Currency", "VND", "enabled", 1)
    _native("Company", COMPANY, company_name=COMPANY, abbr="SDM", country="Vietnam", default_currency="VND")
    for customer in CUSTOMERS:
        _native("Customer", customer, customer_name=customer, customer_type="Company",
                customer_group="Commercial", territory="All Territories")
    for name, title in ((STORE, "DEMO Kho chính"), (QUARANTINE, "DEMO Kho cách ly")):
        _native("Warehouse", name, warehouse_name=title, company=COMPANY, is_rejected_warehouse=int(name == QUARANTINE))
    for name, kind in ((SELLING, "selling"), (BUYING, "buying")):
        _native("Price List", name, price_list_name=name, enabled=1, currency="VND", **{kind: 1})
    _native("Fiscal Year", str(now.year), year=str(now.year),
            year_start_date=f"{now.year}-01-01", year_end_date=f"{now.year}-12-31")
    for code, title, stock, uom, buy, sell in (
        (PART, "DEMO - Lọc khí máy nén", 1, "Nos", 100000, 150000),
        (SPARE, "DEMO - Vòng bi máy nén", 1, "Nos", 350000, 450000),
        (LABOR, "DEMO - Giờ công kỹ thuật", 0, "Hour", 0, 200000),
    ):
        _native("Item", code, item_code=code, item_name=title, item_group="Products", stock_uom=uom, is_stock_item=stock)
        for price_list, rate, kind in ((BUYING, buy, "buying"), (SELLING, sell, "selling")):
            if not frappe.db.exists("Item Price", {"item_code": code, "price_list": price_list}):
                frappe.get_doc({"doctype": "Item Price", "item_code": code, "price_list": price_list,
                                "currency": "VND", "price_list_rate": rate, kind: 1}).insert()
    _native("Supplier", SUPPLIER, supplier_name=SUPPLIER, supplier_group="All Supplier Groups",
            supplier_type="Company", default_currency="VND")
    for key, (title, role_names) in USERS.items():
        email = user(key)
        _native("User", email, email=email, first_name="DEMO " + title, send_welcome_email=0,
                roles=[{"role": role} for role in role_names])
        # Frappe resolves Link defaults through the lowercase key.
        frappe.defaults.set_user_default("company", COMPANY, email)
    remarks = "SHD local demo v1 - opening inventory"
    if not frappe.db.exists("Stock Entry", {"company": COMPANY, "remarks": remarks, "docstatus": 1}):
        receipt = frappe.get_doc({"doctype": "Stock Entry", "company": COMPANY,
            "stock_entry_type": "Material Receipt", "remarks": remarks,
            "items": [{"item_code": PART, "qty": 20, "t_warehouse": STORE, "basic_rate": 100000},
                      {"item_code": SPARE, "qty": 1, "t_warehouse": STORE, "basic_rate": 350000}]}).insert()
        receipt.submit()


def _provision(now):
    sites, equipment, agreements = [], [], []
    for i, (customer, title) in enumerate(zip(CUSTOMERS, ("DEMO - Xưởng An Phú", "DEMO - Xưởng Bình Minh"))):
        site = _master(f"site-{i}", "SHD Site", {"company": COMPANY, "customer": customer,
            "title": title, "address": "Địa chỉ giả lập phục vụ trình diễn"})
        sites.append(site)
        scope = {"company": COMPANY, "customer": customer, "site": site}
        equipment.append(_master(f"equipment-{i}", "SHD Equipment", {**scope,
            "equipment_code": f"DEMO-AIR-00{i + 1}", "model": "DEMO-AIR-15",
            "serial_number": f"DEMO-SN-2026-00{i + 1}", "criticality": "High",
            "configuration": {"pressure_bar": 8, "power_kw": 15, "demo": True}}))
        agreement = _master(f"agreement-{i}", "SHD Agreement", {**scope,
            "title": "DEMO - Hợp đồng bảo trì " + ("An Phú" if i == 0 else "Bình Minh"),
            "service_type": "Repair", "valid_from": now - timedelta(days=30),
            "valid_until": now + timedelta(days=365), "policy": {
                "anchor": "received_at", "timezone": "Asia/Ho_Chi_Minh", "calendar": "24x7",
                "response_minutes": 30, "restoration_minutes": 240,
                "pause_policy": "No pause", "callback_window_hours": 24}})
        agreements.append(agreement)
        for part in (PART, SPARE):
            _master(f"compatibility-{i}-{part}", "SHD Compatibility", {**scope,
                "model": "DEMO-AIR-15", "item": part, "evidence": "Danh mục tương thích giả lập DEMO v1"})
    for key in USERS:
        if key.startswith("customer."):
            i = 0 if key.endswith("a") else 1
            resources = ["Service", "Finance"]
            scope = {"company": COMPANY, "customer": CUSTOMERS[i], "site": sites[i]}
        else:
            scope = {"company": COMPANY}
            resources = {"manager": ["All"], "dispatch": ["All"], "tech": ["All"],
                "keeper": ["Service", "Inventory"], "purchase": ["Service", "Inventory"],
                "accounting": ["Service", "Finance", "Inventory"],
                "reviewer": ["Service", "Knowledge", "Inventory"]}[key]
        for resource in resources:
            _master(f"grant-{key}-{resource}", "SHD Access Grant", {**scope,
                "user": user(key), "resource_type": resource, "actions": "read,operate"})
        if key.startswith("customer."):
            for kind in ("Accept", "Approve Cost"):
                _master(f"authority-{key}-{kind}", "SHD Contact Authority", {**scope,
                    "user": user(key), "authority": kind, "amount_limit": 10000000,
                    "valid_from": now - timedelta(days=30), "valid_until": now + timedelta(days=365)})
    # Publication runs only after the manager's scoped grants exist.
    for i, agreement in enumerate(agreements):
        _activate(f"agreement-publish-{i}", "SHD Agreement", agreement)
    _master("technician", "SHD Technician", {"company": COMPANY, "user": user("tech"),
        "skills": ["compressor"], "available_from": now - timedelta(days=365),
        "available_until": now + timedelta(days=365)})
    return sites, equipment, agreements


def _case(label, scope, equipment, agreement, subject, received, priority="Medium", triage=True):
    req = _step(label + "-receive", user("dispatch"), "receive_request", **scope,
        equipment=equipment, subject="DEMO - " + subject,
        reported_at=received - timedelta(minutes=5), received_at=received)
    out = {"request": req["name"]}
    if not triage:
        return out
    _step(label + "-triage", user("dispatch"), "triage", request=req["name"],
        priority=priority, reason="Phân loại tình huống trình diễn", owner=user("dispatch"), agreement=agreement)
    _step(label + "-ack", user("dispatch"), "acknowledge", request=req["name"],
        response="Đã tiếp nhận, điều phối kỹ thuật viên kiểm tra", occurred_at=received + timedelta(minutes=10))
    incident = frappe.db.get_value("SHD Request", req["name"], "incident")
    wo = _step(label + "-wo", user("dispatch"), "create_work_order",
        origin_kind="INCIDENT", origin=incident, scope_text="DEMO - " + subject)
    return {**out, "incident": incident, "work_order": wo["name"]}


def _assign(label, wo, starts, ends):
    return _step(label, user("dispatch"), "assign", work_order_id=wo,
        technician=user("tech"), starts_at=starts, ends_at=ends, required_skill="compressor")


def _flows(now, sites, equipment, agreements):
    scope = {"company": COMPANY, "customer": CUSTOMERS[0], "site": sites[0]}
    cases = {}
    completed = _case("completed", scope, equipment[0], agreements[0],
        "Máy nén áp suất thấp — đã sửa và nghiệm thu", now - timedelta(days=3), "High")
    wo = completed["work_order"]
    estimate = _step("completed-estimate", user("accounting"), "propose_estimate", work_order_id=wo,
        lines=[{"item": PART, "quantity": "2", "rate": "150000"},
               {"item": LABOR, "quantity": "1.5", "rate": "200000"}], currency="VND", expires_at=now + timedelta(days=90))
    _step("completed-cost-approval", user("customer.a"), "decide_estimate", estimate=estimate["name"],
        binding_hash=frappe.db.get_value("SHD Estimate", estimate["name"], "binding_hash"),
        approve=True, reason="DEMO - Đồng ý chi phí thay lọc và công sửa chữa")
    _step("completed-materials", user("dispatch"), "declare_materials", work_order_id=wo,
        requirements=[{"item": PART, "warehouse": STORE, "quantity": "2"}])
    hold = _step("completed-reserve", user("keeper"), "reserve", work_order_id=wo,
        item=PART, warehouse=STORE, quantity="2", expires_at=now + timedelta(days=30))
    start, end = now - timedelta(days=3) + timedelta(minutes=20), now - timedelta(days=3) + timedelta(hours=2, minutes=20)
    _assign("completed-assign", wo, start, end)
    visit = _step("completed-start", user("tech"), "start_visit", work_order_id=wo, occurred_at=start)
    used = _step("completed-consume", user("tech"), "consume", reservation=hold["name"], visit=visit["name"], quantity="2")
    _step("completed-finish", user("tech"), "finish_visit", visit=visit["name"],
        outcome="Thay lọc khí, chạy thử ổn định", evidence={"pressure_bar": 8, "demo": True}, occurred_at=end)
    hours = _step("completed-time", user("tech"), "log_time", visit=visit["name"],
        hours="1.5", billable_hours="1.5", work_kind="Labor")
    _step("completed-charge-part", user("accounting"), "reconcile_charge", source_type="Material",
        source_name=used["name"], item=PART, rate="150000", billing_policy="Billable")
    _step("completed-charge-time", user("accounting"), "reconcile_charge", source_type="Time",
        source_name=hours["name"], item=LABOR, rate="200000", billing_policy="Billable",
        labor_cost_rate="100000", reason="DEMO - Đơn giá vốn giờ công nội bộ")
    _step("completed-restore", user("tech"), "restore", work_order_id=wo, criteria="Áp suất đủ 8 bar",
        measurements={"pressure_bar": 8, "vibration_mm_s": 2.1}, occurred_at=end + timedelta(minutes=5))
    _step("completed-accept", user("customer.a"), "accept_work", work_order_id=wo,
        evidence="DEMO - Đại diện An Phú xác nhận máy vận hành ổn định", occurred_at=end + timedelta(minutes=15))
    _step("completed-close", user("dispatch"), "close_request", request=completed["request"], reason="Đã nghiệm thu")
    invoice = _step("completed-invoice", user("accounting"), "prepare_invoice", work_order_id=wo, selling_price_list=SELLING)
    # Keep a draft for a safe on-screen submit demonstration. No fictitious revenue.
    cases["completed_to_draft_invoice"] = {**completed, "estimate": estimate["name"], "sales_invoice": invoice["name"]}

    active = _case("active", scope, equipment[0], agreements[0],
        "Kiểm tra nhiệt độ đầu nén — đang thực hiện", now - timedelta(hours=2), "High")
    _assign("active-assign", active["work_order"], now - timedelta(hours=1), now + timedelta(hours=2))
    visit = _step("active-start", user("tech"), "start_visit", work_order_id=active["work_order"],
        occurred_at=now - timedelta(minutes=45))
    cases["in_progress"] = {**active, "visit": visit["name"]}

    shortage = _case("shortage", scope, equipment[0], agreements[0],
        "Rung vòng bi — chờ bổ sung vật tư", now - timedelta(hours=1))
    demand = _step("shortage-demand", user("purchase"), "create_demand", work_order_id=shortage["work_order"],
        item=SPARE, warehouse=STORE, quantity="5", needed_at=now.date() + timedelta(days=3))
    mr = _step("shortage-mr", user("purchase"), "requisition", demand=demand["name"])
    po = _step("shortage-po", user("purchase"), "prepare_purchase_order", demand=demand["name"],
        supplier=SUPPLIER, rate="350000", delivery_date=now.date() + timedelta(days=3))
    _step("shortage-approve-po", user("manager"), "approve_purchase_order", demand=demand["name"],
        binding_hash=po["binding_hash"], reason="DEMO - Duyệt mua lượng thiếu để thay vòng bi")
    receipt = _step("shortage-receipt", user("keeper"), "receive_purchase", demand=demand["name"],
        accepted_quantity="3", rejected_quantity="1", rejected_warehouse=QUARANTINE)
    wait = _step("shortage-wait", user("dispatch"), "wait", request=shortage["request"],
        reason="DEMO - Còn thiếu hàng đạt chất lượng; yêu cầu nhà cung cấp đổi hàng lỗi",
        owner=user("purchase"), eta=now + timedelta(days=3))
    cases["shortage_and_quarantine"] = {**shortage, "demand": demand["name"],
        "material_request": mr["material_request"], "purchase_order": po["purchase_order"],
        "purchase_receipt": receipt["purchase_receipt"], "wait_interval": wait["name"]}

    pending = _case("pending", scope, equipment[0], agreements[0],
        "Thay lọc định kỳ — chờ khách duyệt chi phí", now - timedelta(minutes=40))
    estimate = _step("pending-estimate", user("accounting"), "propose_estimate", work_order_id=pending["work_order"],
        lines=[{"item": PART, "quantity": "2", "rate": "150000"}], currency="VND", expires_at=now + timedelta(days=30))
    _step("pending-materials", user("dispatch"), "declare_materials", work_order_id=pending["work_order"],
        requirements=[{"item": PART, "warehouse": STORE, "quantity": "2"}])
    reservation = _step("pending-reserve", user("keeper"), "reserve", work_order_id=pending["work_order"],
        item=PART, warehouse=STORE, quantity="2", expires_at=now + timedelta(days=30))
    cases["awaiting_cost_approval"] = {**pending, "estimate": estimate["name"], "reservation": reservation["name"]}
    cases["new_customer_request"] = _case("new-b", {"company": COMPANY, "customer": CUSTOMERS[1], "site": sites[1]},
        equipment[1], agreements[1], "Máy nén báo lỗi — yêu cầu mới từ Bình Minh", now - timedelta(minutes=15), triage=False)

    plan = _master("pm-plan", "SHD PM Plan", {**scope, "equipment": equipment[0],
        "checklist": [{"key": "pressure", "unit": "bar"}, {"key": "vibration", "unit": "mm/s"}, {"key": "visual"}],
        "first_due": (now - timedelta(days=1)).date(), "interval_days": 30, "service_owner": user("dispatch")})
    _activate("pm-publish", "SHD PM Plan", plan)
    occurrence = _step("pm-period-0", user("dispatch"), "generate_pm", plan=plan, period_key="0")
    source = frappe.db.get_value("SHD Work Source", {"pm_occurrence": occurrence["name"]})
    pmwo = frappe.db.get_value("SHD Work Order", {"source": source, "package_key": "PM_MAIN"})
    start, end = now - timedelta(days=1, hours=2), now - timedelta(days=1, hours=1)
    _assign("pm-assign", pmwo, start, end)
    visit = _step("pm-start", user("tech"), "start_visit", work_order_id=pmwo, occurred_at=start)
    _step("pm-finish", user("tech"), "finish_visit", visit=visit["name"], outcome="Hoàn thành kiểm tra PM",
        evidence={"pressure_bar": 8, "vibration_mm_s": 7.2}, occurred_at=end)
    done = _step("pm-complete", user("tech"), "complete_pm", occurrence=occurrence["name"],
        observations=[{"key": "pressure", "unit": "bar", "value": 8, "result": "Passed"},
            {"key": "vibration", "unit": "mm/s", "value": 7.2, "result": "Abnormal"}, {"key": "visual", "result": "Passed"}],
        findings=[{"description": "DEMO - Rung đầu nén 7.2 mm/s; cần kiểm tra căn chỉnh",
            "severity": "High", "service_owner": user("dispatch"), "due_at": now + timedelta(days=7)}], occurred_at=end)
    _step("pm-restore", user("tech"), "restore", work_order_id=pmwo,
        criteria="Đã hoàn thành checklist, finding được theo dõi riêng", measurements={"checklist_completed": True}, occurred_at=end)
    _step("pm-accept", user("customer.a"), "accept_work", work_order_id=pmwo,
        evidence="DEMO - Xác nhận đợt kiểm tra PM; đồng ý mở ca theo dõi rung", occurred_at=end + timedelta(minutes=10))
    finding = done["findings"][0]
    _step("pm-classify", user("dispatch"), "classify_finding", finding=finding,
        disposition="Repair", reason="DEMO - Mở ca sửa chữa từ bất thường PM")
    incident = frappe.db.get_value("SHD Finding", finding, "incident")
    repair = _step("pm-repair-wo", user("dispatch"), "create_work_order", origin_kind="INCIDENT",
        origin=incident, scope_text="DEMO - Kiểm tra căn chỉnh khớp nối theo finding PM")
    next_pm = _step("pm-period-1", user("dispatch"), "generate_pm", plan=plan, period_key="1")
    cases["pm_finding_to_repair"] = {"plan": plan, "occurrence": occurrence["name"], "work_order": pmwo,
        "finding": finding, "repair_incident": incident, "repair_work_order": repair["name"], "next_occurrence": next_pm["name"]}

    knowledge = []
    for i, (title, content) in enumerate((
        ("DEMO - Quy trình kiểm tra áp suất máy nén", "<p>Tài liệu giả lập để trình diễn, không phải hướng dẫn vận hành thực tế.</p><p>Ghi nhận áp suất, kiểm tra lọc khí và so sánh thông số trước/sau xử lý. Tham chiếu ca thay lọc đã nghiệm thu.</p>"),
        ("DEMO - Theo dõi rung và finding sau PM", "<p>Tài liệu giả lập phục vụ demo.</p><p>Khi checklist ghi nhận rung bất thường, tạo finding có người phụ trách và hạn xử lý. Điều phối phân loại Repair để mở Incident và Work Order liên kết.</p>"),
    )):
        name = _master(f"knowledge-{i}", "SHD Knowledge", {**scope, "title": title, "model": "DEMO-AIR-15",
            "document_version": "DEMO-v1", "effective_from": now - timedelta(days=30),
            "effective_until": now + timedelta(days=365), "content": content,
            "source_reference": f"SHD demo v1 - tài liệu giả lập {i + 1}", "lesson_work_order": completed["work_order"]})
        _activate(f"knowledge-publish-{i}", "SHD Knowledge", name)
        knowledge.append(name)
    cases["knowledge"] = knowledge
    snapshot = _step("kpi", user("accounting"), "snapshot_kpis", company=COMPANY,
        period_start=now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=7),
        period_end=now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1))
    cases["kpi_snapshot"] = snapshot["name"]
    return cases


def seed():
    """Seed only the explicitly designated local demo site, as Administrator."""
    if not _is_demo_site() or frappe.session.user != "Administrator":
        frappe.throw("Run as Administrator on shd.localhost or an enabled shd-test.* site")
    # Freeze dates for resume/re-run. The initial receipt is part of the same transaction.
    receipt = digest({"actor": "Administrator", "command": "register", "key": "shd-local-demo-v1:site-0"})
    anchor = frappe.db.get_value("SHD Command", receipt, "creation")
    now = get_datetime(anchor) if anchor else now_datetime().replace(microsecond=0)
    frappe.flags.shd_demo_receipts = []
    try:
        _native_masters(now)
        sites, equipment, agreements = _provision(now)
        cases = _flows(now, sites, equipment, agreements)
        counts = {doctype: frappe.db.count(doctype, {"company": COMPANY}) for doctype in SCHEMAS}
        receipts = frappe.flags.shd_demo_receipts
        # Command receipts may have no company when no default was configured;
        # their deterministic IDs, actors and access checks still identify the seed.
        counts["SHD Command"] = frappe.db.count("SHD Command", {"name": ["in", receipts]})
        report = {"dataset": "shd-local-demo-v1", "site": frappe.local.site, "company": COMPANY,
            "customers": list(CUSTOMERS), "sites": sites, "equipment": equipment, "agreements": agreements,
            "cases": cases, "counts": counts, "command_receipts": receipts,
            "users": [user(role) for role in USERS],
            "invoice_state": "Draft; no submitted revenue or payment", "success": True}
        frappe.db.commit()
    except Exception:
        frappe.db.rollback()
        raise
    finally:
        frappe.set_user("Administrator")
    folder = Path(frappe.get_site_path("private", "files"))
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "shd_demo_v1.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    frappe.clear_cache()
    return report


def validate():
    """Read-only reconciliation of the initial demo, before manual presentation."""
    if not _is_demo_site() or frappe.session.user != "Administrator":
        frappe.throw("Validate as Administrator on an allowed demo site")
    report = json.loads(Path(frappe.get_site_path("private", "files", "shd_demo_v1.json")).read_text(encoding="utf-8"))
    cases = report["cases"]
    done = cases["completed_to_draft_invoice"]
    invoice = frappe.get_doc("Sales Invoice", done["sales_invoice"])
    stock = {"filters": float(frappe.db.get_value("Bin", {"item_code": PART, "warehouse": STORE}, "actual_qty")),
             "bearings": float(frappe.db.get_value("Bin", {"item_code": SPARE, "warehouse": STORE}, "actual_qty")),
             "quarantined": float(frappe.db.get_value("Bin", {"item_code": SPARE, "warehouse": QUARANTINE}, "actual_qty"))}
    held = sum(frappe.get_all("SHD Reservation", filters={"company": COMPANY,
        "status": ["in", ["Held", "Partially consumed"]]}, pluck="remaining_qty"))
    checks = {
        "two_active_agreements": frappe.db.count("SHD Agreement", {"company": COMPANY, "status": "Active"}) == 2,
        "five_requests_seven_orders": frappe.db.count("SHD Request", {"company": COMPANY}) == 5
            and frappe.db.count("SHD Work Order", {"company": COMPANY}) == 7,
        "completed_request_closed": frappe.db.get_value("SHD Request", done["request"], "status") == "Closed",
        "approved_estimate_600000": float(frappe.db.get_value("SHD Estimate", done["estimate"], "amount")) == 600000
            and frappe.db.get_value("SHD Estimate", done["estimate"], "status") == "Approved",
        "draft_invoice_600000_no_second_stock_issue": invoice.docstatus == 0 and float(invoice.grand_total) == 600000
            and not invoice.update_stock and invoice.custom_shd_work_order == done["work_order"],
        "stock_and_reservation": stock == {"filters": 18, "bearings": 4, "quarantined": 1} and float(held) == 2,
        "approved_po_and_partial_supply": frappe.db.get_value("Purchase Order", cases["shortage_and_quarantine"]["purchase_order"], "docstatus") == 1
            and frappe.db.get_value("SHD Demand", cases["shortage_and_quarantine"]["demand"], "status") == "Partially fulfilled",
        "pm_completed_and_next_scheduled": frappe.db.get_value("SHD PM Occurrence", cases["pm_finding_to_repair"]["occurrence"], "status") == "Completed"
            and frappe.db.get_value("SHD PM Occurrence", cases["pm_finding_to_repair"]["next_occurrence"], "status") == "Scheduled",
        "reviewed_knowledge": frappe.db.count("SHD Knowledge", {"company": COMPANY, "status": "Published"}) == 2,
        "all_command_receipts_applied": frappe.db.count("SHD Command", {"name": ["in", report["command_receipts"]], "status": "Applied"}) == len(report["command_receipts"]),
    }
    try:
        frappe.set_user(user("customer.b"))
        visible = frappe.get_list("SHD Request", filters={"company": COMPANY}, pluck="name", limit_page_length=0)
        checks["customer_b_only_sees_their_request"] = visible == [cases["new_customer_request"]["request"]]
    finally:
        frappe.set_user("Administrator")
    if not all(checks.values()):
        frappe.throw("Demo reconciliation failed: " + ", ".join(key for key, ok in checks.items() if not ok))
    return {"success": True, "checks": checks, "stock": stock, "held_filter_quantity": held,
            "invoice_total_vnd": invoice.grand_total, "counts": report["counts"]}


def prepare_agent_demo(reset_passwords=False):
    """Explicit local UI provisioning; never changes Administrator or AWS keys."""
    if not _is_demo_site() or frappe.session.user!="Administrator":
        frappe.throw("Local Administrator provisioning required")
    import secrets
    from frappe.utils.password import update_password
    folder=Path(frappe.get_site_path("private","files"))
    credentials_path=folder/"demo_access.json"
    if not credentials_path.exists() or reset_passwords:
        accounts=[]
        for role,(title,_) in USERS.items():
            password="ShdDemo-"+secrets.token_urlsafe(9)+"!"
            update_password(user(role),password,logout_all_sessions=False)
            accounts.append({"role":role,"label":title,"username":user(role),"password":password})
        credentials_path.write_text(json.dumps({"site":frappe.local.site,"accounts":accounts},ensure_ascii=False,indent=2),encoding="utf-8")
        credentials_path.chmod(0o600)
        lines=["# Đăng nhập demo local", "", f"Site: {frappe.utils.get_url()}", "", "Tài khoản Administrator không thay đổi.", "", "| Vai trò | Tên đăng nhập | Mật khẩu |", "| --- | --- | --- |"]
        lines += [f"| {a['label']} | {a['username']} | {a['password']} |" for a in accounts]
        (folder/"demo_logins.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
        (folder/"demo_logins.md").chmod(0o600)
    frappe.flags.shd_demo_receipts=[]
    now=now_datetime().replace(microsecond=0)
    site=frappe.db.get_value("SHD Site",{"company":COMPANY,"customer":CUSTOMERS[0]})
    equipment=frappe.db.get_value("SHD Equipment",{"company":COMPANY,"equipment_code":"DEMO-AIR-001"})
    agreement=frappe.db.get_value("SHD Agreement",{"company":COMPANY,"site":site,"status":"Active"})
    scoped={"company":COMPANY,"customer":CUSTOMERS[0],"site":site}
    material=_case("ai-material",scoped,equipment,agreement,"AI - Kiểm tra và chuẩn bị vật tư",now-timedelta(minutes=30))
    existing=frappe.db.get_value("SHD Work Order",material["work_order"],"technician")
    if not existing:
        latest=frappe.db.sql("SELECT MAX(scheduled_end) FROM `tabSHD Work Order` WHERE technician=%s AND status NOT IN ('Closed','Cancelled')",user("tech"))[0][0]
        start=max(now+timedelta(days=1),get_datetime(latest)+timedelta(minutes=30) if latest else now)
        _assign("ai-material-assign",material["work_order"],start,start+timedelta(hours=1))
    procurement=_case("ai-procurement",scoped,equipment,agreement,"AI - Mua phần thiếu theo demand",now-timedelta(minutes=25))
    demand=_step("ai-procurement-demand",user("purchase"),"create_demand",work_order_id=procurement["work_order"],
        item=SPARE,warehouse=STORE,quantity="20",needed_at=now.date()+timedelta(days=3))
    report={"material_case":material,"procurement_case":{**procurement,"demand":demand["name"]},
        "equipment_code":"DEMO-AIR-001","item_for_allocation":PART,"item_for_purchase":SPARE,"warehouse":STORE,
        "login_file":str(folder/"demo_logins.md")}
    (folder/"agent_demo.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    frappe.db.commit()
    return report
