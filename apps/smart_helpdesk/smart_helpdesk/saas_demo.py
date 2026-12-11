"""Explicit synthetic SaaS showcase. Native ledger + SHD commands, never on migrate.

Only a fresh, opted-in local platform tenant can be seeded. The v1 manifest
makes later invocations read-only, preserving edits made during presentation.
"""
import json
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

import frappe
from frappe.utils import now_datetime
from smart_helpdesk.api import execute
from smart_helpdesk.core import data, digest
from smart_helpdesk.schema import SCHEMAS

PROFILES = {
    "ais": {
        "company": "Công ty Cổ phần Dịch vụ Kỹ thuật AIS",
        "customers": ["Công ty TNHH Bao bì An Phú", "Công ty Cổ phần Thực phẩm Bình Minh"],
        "site_titles": ["An Phú - Xưởng bao bì Hòa Khánh", "Bình Minh - Nhà máy chế biến Điện Nam"],
        "addresses": ["Lô B2, KCN Hòa Khánh, Đà Nẵng (địa chỉ mô phỏng)", "Lô 14, KCN Điện Nam - Điện Ngọc (địa chỉ mô phỏng)"],
        "names": ["Nguyễn Hoàng Nam", "Trần Minh Anh", "Lê Quốc Huy", "Phạm Thị Thu Hà", "Đặng Văn Phúc", "Võ Thị Ngọc Lan", "Bùi Thanh Tùng", "Nguyễn Đức Hải", "Trần Thị Mai"],
        "payment": "2575000",
        "aliases": ["hoangnam", "minhanh", "quochuy", "thuha", "vanphuc", "ngoclan", "thanhtung", "duchai", "thimai"],
        "customer_domains": ["anphu.example", "binhminh.example"],
    },
    "bms": {
        "company": "Công ty TNHH Dịch vụ Bảo trì BMS",
        "customers": ["Công ty TNHH Sản xuất Sao Việt", "Công ty Cổ phần Cơ khí Hải Sơn"],
        "site_titles": ["Sao Việt - Xưởng sản xuất An Hải", "Hải Sơn - Xưởng cơ khí Hòa Cầm"],
        "addresses": ["Lô D1, Đà Nẵng (địa chỉ mô phỏng)", "Lô E2, Đà Nẵng (địa chỉ mô phỏng)"],
        "names": ["Trần Quốc Bảo", "Lê Thu Hương", "Nguyễn Minh Sơn", "Phạm Ngọc Hà", "Võ Đức Long", "Đặng Thùy Linh", "Bùi Anh Khoa", "Lê Văn An", "Trần Mỹ Duyên"],
        "payment": "1545000",
        "aliases": ["quocbao", "thuhuong", "minhson", "ngocha", "duclong", "thuylinh", "anhkhoa", "vanan", "myduyen"],
        "customer_domains": ["saoviet.example", "haison.example"],
    },
    # Preserved historical showcase. Never rename or reset its database.
    "minhphat": {
        "company": "Công ty TNHH Cơ điện Minh Phát",
        "customers": ["Công ty Cổ phần Dệt may Hòa Thọ", "Công ty TNHH Nhựa Đại Thành"],
        "site_titles": ["Hòa Thọ - Xưởng dệt Cẩm Lệ", "Đại Thành - Xưởng nhựa Liên Chiểu"],
        "addresses": ["Cụm công nghiệp Cẩm Lệ, Đà Nẵng (địa chỉ mô phỏng)", "Lô C3, KCN Liên Chiểu, Đà Nẵng (địa chỉ mô phỏng)"],
        "names": ["Phan Văn Minh", "Nguyễn Thị Hồng", "Trương Đức Dũng", "Lê Thị Thanh", "Đỗ Minh Tuấn", "Hồ Thị Kim Oanh", "Vũ Quang Hưng", "Phạm Thành Đạt", "Nguyễn Thu Trang"],
        "payment": "1545000",
        "aliases": ["vanminh", "thihong", "ducdung", "thithanh", "minhtuan", "kimoanh", "quanghung", "thanhdat", "thutrang"],
        "customer_domains": ["hoatho.example", "daithanh.example"],
    },
}
PERSONAS = {
    "manager": ("nam.giamdoc", ["AIS Service Manager", "Purchase Manager", "Stock Manager", "Accounts User"]),
    "dispatch": ("anh.dieuphoi", ["AIS Dispatcher"]),
    "tech": ("huy.kythuat", ["AIS Field Technician", "Stock User"]),
    "keeper": ("ha.kho", ["AIS Warehouse Keeper", "Stock User", "Purchase User", "Accounts User"]),
    "purchase": ("phuc.muahang", ["AIS Purchasing", "Purchase User", "Stock User", "Accounts User"]),
    "accounting": ("lan.ketoan", ["AIS Billing Accountant", "Accounts User"]),
    "reviewer": ("tung.chatluong", ["AIS Knowledge Reviewer"]),
    "customer.a": ("haikhachhang", ["AIS Customer Portal"]),
    "customer.b": ("maikhachhang", ["AIS Customer Portal"]),
}


class Showcase:
    def __init__(self, key):
        self.key = key
        self.profile = PROFILES[key]
        self.COMPANY = self.profile["company"]
        self.CUSTOMERS = self.profile["customers"]
        self.USERS = PERSONAS
        abbr = frappe.db.get_value("Company", self.COMPANY, "abbr")
        if not abbr:
            raise ValueError("SHOWCASE_COMPANY_MISMATCH")
        self.STORE = "Kho phụ tùng trung tâm - " + abbr
        self.QUARANTINE = "Kho chờ kiểm định - " + abbr
        self.PART, self.SPARE, self.LABOR = "FLT-AIR-037", "BRG-6208-2RS", "SVC-TECH-HOUR"
        self.SELLING, self.BUYING = "Bảng giá dịch vụ VND", "Bảng giá mua VND"
        self.SUPPLIER = "Công ty TNHH Thiết bị Công nghiệp Việt Hưng"

    def user(self, role):
        index = list(PERSONAS).index(role)
        alias = self.profile["aliases"][index]
        # Names and addresses are fictional, using a reserved, non-delivery domain.
        domain = self.profile["customer_domains"][0 if role.endswith("a") else 1] if role.startswith("customer.") else self.key + ".example"
        return alias + "@" + domain

    def native(self, doctype, name, **values):
        if not frappe.db.exists(doctype, name):
            doc = frappe.get_doc({"doctype": doctype, **values}).insert()
            if doc.name != name:
                raise ValueError("Unexpected showcase master name: " + doctype)
        return name

    def masters(self, now):
        if not frappe.db.exists("Account", {"company":self.COMPANY,"account_type":"Bank","is_group":0}):
            parent = frappe.db.get_value("Account", {"company":self.COMPANY,"account_type":"Bank","is_group":1})
            if not parent:
                parent = frappe.db.get_value("Account", {"company":self.COMPANY,"root_type":"Asset","is_group":1,"parent_account":["is","not set"]})
            if not parent:
                raise ValueError("SHOWCASE_BANK_PARENT_REQUIRED")
            frappe.get_doc({"doctype":"Account","account_name":"Ngân hàng vận hành VND",
                            "company":self.COMPANY,"parent_account":parent,"account_type":"Bank",
                            "account_currency":"VND","is_group":0}).insert()
        for customer in self.CUSTOMERS:
            self.native("Customer", customer, customer_name=customer, customer_type="Company",
                        customer_group="Commercial", territory="All Territories", default_price_list=self.SELLING if frappe.db.exists("Price List", self.SELLING) else None)
        for name, title in ((self.STORE, "Kho phụ tùng trung tâm"), (self.QUARANTINE, "Kho chờ kiểm định")):
            self.native("Warehouse", name, warehouse_name=title, company=self.COMPANY, is_rejected_warehouse=int(name == self.QUARANTINE))
        for name, kind in ((self.SELLING, "selling"), (self.BUYING, "buying")):
            self.native("Price List", name, price_list_name=name, enabled=1, currency="VND", **{kind: 1})
        items = [
            (self.PART, "Lọc khí máy nén trục vít 37 kW", 1, "Nos", 420000, 650000, 20),
            (self.SPARE, "Vòng bi 6208-2RS - bộ truyền động", 1, "Nos", 980000, 1350000, 1),
            (self.LABOR, "Giờ công kỹ thuật tại hiện trường", 0, "Hour", 420000, 850000, 0),
            ("OIL-SYN-46", "Dầu máy nén tổng hợp ISO VG 46 - 1 lít", 1, "Litre", 180000, 250000, 60),
            ("BELT-SPA-1250", "Dây đai truyền động SPA 1250", 1, "Nos", 125000, 190000, 18),
            ("SEAL-KIT-037", "Bộ phớt trục đầu nén 37 kW", 1, "Nos", 750000, 1100000, 8),
            ("SENSOR-PT-16", "Cảm biến áp suất 0-16 bar", 1, "Nos", 850000, 1250000, 6),
            ("SVC-TRANSPORT", "Chi phí di chuyển đội kỹ thuật", 0, "Nos", 100000, 250000, 0),
        ]
        for code, title, stock, uom, buy, sell, qty in items:
            self.native("Item", code, item_code=code, item_name=title, item_group="Products" if stock else "Services",
                        stock_uom=uom, is_stock_item=stock, is_purchase_item=stock, is_sales_item=1)
            for price_list, rate in ((self.BUYING, buy), (self.SELLING, sell)):
                if not frappe.db.exists("Item Price", {"item_code": code, "price_list": price_list}):
                    frappe.get_doc({"doctype": "Item Price", "item_code": code, "price_list": price_list,
                                    "currency": "VND", "price_list_rate": rate}).insert()
        self.native("Supplier", self.SUPPLIER, supplier_name=self.SUPPLIER, supplier_group="All Supplier Groups", supplier_type="Company", default_currency="VND")
        other_supplier = "Công ty TNHH Tự động hóa Hồng Hà"
        self.native("Supplier", other_supplier, supplier_name=other_supplier, supplier_group="All Supplier Groups", supplier_type="Company", default_currency="VND")
        for i, (key, (_, roles)) in enumerate(PERSONAS.items()):
            email = self.user(key)
            self.native("User", email, email=email, first_name=self.profile["names"][i], send_welcome_email=0,
                        user_type="Website User" if key.startswith("customer.") else "System User",
                        roles=[{"role": role} for role in roles])
            frappe.defaults.set_user_default("company", self.COMPANY, email)
        receipt = frappe.get_doc({"doctype": "Stock Entry", "company": self.COMPANY,
            "stock_entry_type": "Material Receipt", "remarks": "Số dư kho đầu kỳ - bộ dữ liệu trình diễn tổng hợp SHD v1",
            "items": [{"item_code": code, "qty": qty, "t_warehouse": self.STORE, "basic_rate": buy}
                      for code, title, stock, uom, buy, sell, qty in items if stock]})
        receipt.insert(); receipt.submit()


    def _step(self, label, actor, command, **payload):
        """Resume seed receipts, without reapplying a workflow the presenter changed."""
        key = "shd-showcase-v1:" + label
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


    def _master(self, label, doctype, values):
        return self._step(label, "Administrator", "register", record_type=doctype, values=values)["name"]


    def _activate(self, label, doctype, name):
        return self._step(label, self.user("manager") if doctype != "SHD Knowledge" else self.user("reviewer"),
                     "activate", record_type=doctype, name=name)


    def _provision(self, now):
        sites, equipment, agreements = [], [], []
        for i, (customer, title) in enumerate(zip(self.CUSTOMERS, self.profile["site_titles"])):
            site = self._master(f"site-{i}", "SHD Site", {"company": self.COMPANY, "customer": customer,
                "title": title, "address": self.profile["addresses"][i]})
            sites.append(site)
            scope = {"company": self.COMPANY, "customer": customer, "site": site}
            equipment.append(self._master(f"equipment-{i}", "SHD Equipment", {**scope,
                "equipment_code": f"AIR-00{i + 1}", "model": "GA37-FF",
                "serial_number": f"VN-2026-00{i + 1}", "criticality": "High",
                "configuration": {"pressure_bar": 8, "power_kw": 37, "synthetic": True}}))
            agreement = self._master(f"agreement-{i}", "SHD Agreement", {**scope,
                "title": "Hợp đồng bảo trì " + self.CUSTOMERS[i],
                "service_type": "Repair", "valid_from": now - timedelta(days=30),
                "valid_until": now + timedelta(days=365), "policy": {
                    "anchor": "received_at", "timezone": "Asia/Ho_Chi_Minh", "calendar": "24x7",
                    "response_minutes": 30, "restoration_minutes": 240,
                    "pause_policy": "No pause", "callback_window_hours": 24}})
            agreements.append(agreement)
            for part in (self.PART, self.SPARE):
                self._master(f"compatibility-{i}-{part}", "SHD Compatibility", {**scope,
                    "model": "GA37-FF", "item": part, "evidence": "Danh mục tương thích giả lập DEMO v1"})
        for key in self.USERS:
            if key.startswith("customer."):
                i = 0 if key.endswith("a") else 1
                resources = ["Service", "Finance"]
                scope = {"company": self.COMPANY, "customer": self.CUSTOMERS[i], "site": sites[i]}
            else:
                scope = {"company": self.COMPANY}
                resources = {"manager": ["All"], "dispatch": ["All"], "tech": ["All"],
                    "keeper": ["Service", "Inventory"], "purchase": ["Service", "Inventory"],
                    "accounting": ["Service", "Finance", "Inventory"],
                    "reviewer": ["Service", "Knowledge", "Inventory"]}[key]
            for resource in resources:
                self._master(f"grant-{key}-{resource}", "SHD Access Grant", {**scope,
                    "user": self.user(key), "resource_type": resource, "actions": "read,operate"})
            if key.startswith("customer."):
                for kind in ("Accept", "Approve Cost"):
                    self._master(f"authority-{key}-{kind}", "SHD Contact Authority", {**scope,
                        "user": self.user(key), "authority": kind, "amount_limit": 10000000,
                        "valid_from": now - timedelta(days=30), "valid_until": now + timedelta(days=365)})
        # Publication runs only after the manager's scoped grants exist.
        for i, agreement in enumerate(agreements):
            self._activate(f"agreement-publish-{i}", "SHD Agreement", agreement)
        self._master("technician", "SHD Technician", {"company": self.COMPANY, "user": self.user("tech"),
            "skills": ["compressor"], "available_from": now - timedelta(days=365),
            "available_until": now + timedelta(days=365)})
        return sites, equipment, agreements


    def _case(self, label, scope, equipment, agreement, subject, received, priority="Medium", triage=True):
        req = self._step(label + "-receive", self.user("dispatch"), "receive_request", **scope,
            equipment=equipment, subject="" + subject,
            reported_at=received - timedelta(minutes=5), received_at=received)
        out = {"request": req["name"]}
        if not triage:
            return out
        self._step(label + "-triage", self.user("dispatch"), "triage", request=req["name"],
            priority=priority, reason="Phân loại tình huống trình diễn", owner=self.user("dispatch"), agreement=agreement)
        self._step(label + "-ack", self.user("dispatch"), "acknowledge", request=req["name"],
            response="Đã tiếp nhận, điều phối kỹ thuật viên kiểm tra", occurred_at=received + timedelta(minutes=10))
        incident = frappe.db.get_value("SHD Request", req["name"], "incident")
        wo = self._step(label + "-wo", self.user("dispatch"), "create_work_order",
            origin_kind="INCIDENT", origin=incident, scope_text="" + subject)
        return {**out, "incident": incident, "work_order": wo["name"]}


    def _assign(self, label, wo, starts, ends):
        return self._step(label, self.user("dispatch"), "assign", work_order_id=wo,
            technician=self.user("tech"), starts_at=starts, ends_at=ends, required_skill="compressor")


    def _flows(self, now, sites, equipment, agreements):
        scope = {"company": self.COMPANY, "customer": self.CUSTOMERS[0], "site": sites[0]}
        cases = {}
        completed = self._case("completed", scope, equipment[0], agreements[0],
            "Máy nén áp suất thấp — đã sửa và nghiệm thu", now - timedelta(days=3), "High")
        wo = completed["work_order"]
        estimate = self._step("completed-estimate", self.user("accounting"), "propose_estimate", work_order_id=wo,
            lines=[{"item": self.PART, "quantity": "2", "rate": "650000"},
                   {"item": self.LABOR, "quantity": "1.5", "rate": "850000"}], currency="VND", expires_at=now + timedelta(days=90))
        self._step("completed-cost-approval", self.user("customer.a"), "decide_estimate", estimate=estimate["name"],
            binding_hash=frappe.db.get_value("SHD Estimate", estimate["name"], "binding_hash"),
            approve=True, reason="Đồng ý chi phí thay lọc và công sửa chữa")
        self._step("completed-materials", self.user("dispatch"), "declare_materials", work_order_id=wo,
            requirements=[{"item": self.PART, "warehouse": self.STORE, "quantity": "2"}])
        hold = self._step("completed-reserve", self.user("keeper"), "reserve", work_order_id=wo,
            item=self.PART, warehouse=self.STORE, quantity="2", expires_at=now + timedelta(days=30))
        start, end = now - timedelta(days=3) + timedelta(minutes=20), now - timedelta(days=3) + timedelta(hours=2, minutes=20)
        self._assign("completed-assign", wo, start, end)
        visit = self._step("completed-start", self.user("tech"), "start_visit", work_order_id=wo, occurred_at=start)
        used = self._step("completed-consume", self.user("tech"), "consume", reservation=hold["name"], visit=visit["name"], quantity="2")
        self._step("completed-finish", self.user("tech"), "finish_visit", visit=visit["name"],
            outcome="Thay lọc khí, chạy thử ổn định", evidence={"pressure_bar": 8, "demo": True}, occurred_at=end)
        hours = self._step("completed-time", self.user("tech"), "log_time", visit=visit["name"],
            hours="1.5", billable_hours="1.5", work_kind="Labor")
        self._step("completed-charge-part", self.user("accounting"), "reconcile_charge", source_type="Material",
            source_name=used["name"], item=self.PART, rate="650000", billing_policy="Billable")
        self._step("completed-charge-time", self.user("accounting"), "reconcile_charge", source_type="Time",
            source_name=hours["name"], item=self.LABOR, rate="850000", billing_policy="Billable",
            labor_cost_rate="420000", reason="Đơn giá vốn giờ công nội bộ")
        self._step("completed-restore", self.user("tech"), "restore", work_order_id=wo, criteria="Áp suất đủ 8 bar",
            measurements={"pressure_bar": 8, "vibration_mm_s": 2.1}, occurred_at=end + timedelta(minutes=5))
        self._step("completed-accept", self.user("customer.a"), "accept_work", work_order_id=wo,
            evidence="Đại diện khách hàng xác nhận máy vận hành ổn định", occurred_at=end + timedelta(minutes=15))
        self._step("completed-close", self.user("dispatch"), "close_request", request=completed["request"], reason="Đã nghiệm thu")
        invoice = self._step("completed-invoice", self.user("accounting"), "prepare_invoice", work_order_id=wo, selling_price_list=self.SELLING)
        cases["completed_service"] = {**completed, "estimate": estimate["name"], "sales_invoice": invoice["name"]}

        active = self._case("active", scope, equipment[0], agreements[0],
            "Kiểm tra nhiệt độ đầu nén — đang thực hiện", now - timedelta(hours=2), "High")
        self._assign("active-assign", active["work_order"], now - timedelta(hours=1), now + timedelta(hours=2))
        visit = self._step("active-start", self.user("tech"), "start_visit", work_order_id=active["work_order"],
            occurred_at=now - timedelta(minutes=45))
        cases["in_progress"] = {**active, "visit": visit["name"]}

        shortage = self._case("shortage", scope, equipment[0], agreements[0],
            "Rung vòng bi — chờ bổ sung vật tư", now - timedelta(hours=1))
        demand = self._step("shortage-demand", self.user("purchase"), "create_demand", work_order_id=shortage["work_order"],
            item=self.SPARE, warehouse=self.STORE, quantity="5", needed_at=now.date() + timedelta(days=3))
        mr = self._step("shortage-mr", self.user("purchase"), "requisition", demand=demand["name"])
        po = self._step("shortage-po", self.user("purchase"), "prepare_purchase_order", demand=demand["name"],
            supplier=self.SUPPLIER, rate="980000", delivery_date=now.date() + timedelta(days=3))
        self._step("shortage-approve-po", self.user("manager"), "approve_purchase_order", demand=demand["name"],
            binding_hash=po["binding_hash"], reason="Duyệt mua lượng thiếu để thay vòng bi")
        receipt = self._step("shortage-receipt", self.user("keeper"), "receive_purchase", demand=demand["name"],
            accepted_quantity="3", rejected_quantity="1", rejected_warehouse=self.QUARANTINE)
        wait = self._step("shortage-wait", self.user("dispatch"), "wait", request=shortage["request"],
            reason="Còn thiếu hàng đạt chất lượng; yêu cầu nhà cung cấp đổi hàng lỗi",
            owner=self.user("purchase"), eta=now + timedelta(days=3))
        cases["shortage_and_quarantine"] = {**shortage, "demand": demand["name"],
            "material_request": mr["material_request"], "purchase_order": po["purchase_order"],
            "purchase_receipt": receipt["purchase_receipt"], "wait_interval": wait["name"]}

        pending = self._case("pending", scope, equipment[0], agreements[0],
            "Thay lọc định kỳ — chờ khách duyệt chi phí", now - timedelta(minutes=40))
        estimate = self._step("pending-estimate", self.user("accounting"), "propose_estimate", work_order_id=pending["work_order"],
            lines=[{"item": self.PART, "quantity": "2", "rate": "650000"}], currency="VND", expires_at=now + timedelta(days=30))
        self._step("pending-materials", self.user("dispatch"), "declare_materials", work_order_id=pending["work_order"],
            requirements=[{"item": self.PART, "warehouse": self.STORE, "quantity": "2"}])
        reservation = self._step("pending-reserve", self.user("keeper"), "reserve", work_order_id=pending["work_order"],
            item=self.PART, warehouse=self.STORE, quantity="2", expires_at=now + timedelta(days=30))
        cases["awaiting_cost_approval"] = {**pending, "estimate": estimate["name"], "reservation": reservation["name"]}
        cases["new_customer_request"] = self._case("new-b", {"company": self.COMPANY, "customer": self.CUSTOMERS[1], "site": sites[1]},
            equipment[1], agreements[1], "Máy nén báo lỗi — yêu cầu mới từ nhà máy", now - timedelta(minutes=15), triage=False)

        plan = self._master("pm-plan", "SHD PM Plan", {**scope, "equipment": equipment[0],
            "checklist": [{"key": "pressure", "unit": "bar"}, {"key": "vibration", "unit": "mm/s"}, {"key": "visual"}],
            "first_due": (now - timedelta(days=1)).date(), "interval_days": 30, "service_owner": self.user("dispatch")})
        self._activate("pm-publish", "SHD PM Plan", plan)
        occurrence = self._step("pm-period-0", self.user("dispatch"), "generate_pm", plan=plan, period_key="0")
        source = frappe.db.get_value("SHD Work Source", {"pm_occurrence": occurrence["name"]})
        pmwo = frappe.db.get_value("SHD Work Order", {"source": source, "package_key": "PM_MAIN"})
        start, end = now - timedelta(days=1, hours=2), now - timedelta(days=1, hours=1)
        self._assign("pm-assign", pmwo, start, end)
        visit = self._step("pm-start", self.user("tech"), "start_visit", work_order_id=pmwo, occurred_at=start)
        self._step("pm-finish", self.user("tech"), "finish_visit", visit=visit["name"], outcome="Hoàn thành kiểm tra PM",
            evidence={"pressure_bar": 8, "vibration_mm_s": 7.2}, occurred_at=end)
        done = self._step("pm-complete", self.user("tech"), "complete_pm", occurrence=occurrence["name"],
            observations=[{"key": "pressure", "unit": "bar", "value": 8, "result": "Passed"},
                {"key": "vibration", "unit": "mm/s", "value": 7.2, "result": "Abnormal"}, {"key": "visual", "result": "Passed"}],
            findings=[{"description": "Rung đầu nén 7.2 mm/s; cần kiểm tra căn chỉnh",
                "severity": "High", "service_owner": self.user("dispatch"), "due_at": now + timedelta(days=7)}], occurred_at=end)
        self._step("pm-restore", self.user("tech"), "restore", work_order_id=pmwo,
            criteria="Đã hoàn thành checklist, finding được theo dõi riêng", measurements={"checklist_completed": True}, occurred_at=end)
        self._step("pm-accept", self.user("customer.a"), "accept_work", work_order_id=pmwo,
            evidence="Xác nhận đợt kiểm tra PM; đồng ý mở ca theo dõi rung", occurred_at=end + timedelta(minutes=10))
        finding = done["findings"][0]
        self._step("pm-classify", self.user("dispatch"), "classify_finding", finding=finding,
            disposition="Repair", reason="Mở ca sửa chữa từ bất thường PM")
        incident = frappe.db.get_value("SHD Finding", finding, "incident")
        repair = self._step("pm-repair-wo", self.user("dispatch"), "create_work_order", origin_kind="INCIDENT",
            origin=incident, scope_text="Kiểm tra căn chỉnh khớp nối theo finding PM")
        next_pm = self._step("pm-period-1", self.user("dispatch"), "generate_pm", plan=plan, period_key="1")
        cases["pm_finding_to_repair"] = {"plan": plan, "occurrence": occurrence["name"], "work_order": pmwo,
            "finding": finding, "repair_incident": incident, "repair_work_order": repair["name"], "next_occurrence": next_pm["name"]}

        knowledge = []
        for i, (title, content) in enumerate((
            ("Quy trình kiểm tra áp suất máy nén", "<p>Tài liệu giả lập để trình diễn, không phải hướng dẫn vận hành thực tế.</p><p>Ghi nhận áp suất, kiểm tra lọc khí và so sánh thông số trước/sau xử lý. Tham chiếu ca thay lọc đã nghiệm thu.</p>"),
            ("Theo dõi rung và finding sau PM", "<p>Tài liệu giả lập phục vụ demo.</p><p>Khi checklist ghi nhận rung bất thường, tạo finding có người phụ trách và hạn xử lý. Điều phối phân loại Repair để mở Incident và Work Order liên kết.</p>"),
        )):
            name = self._master(f"knowledge-{i}", "SHD Knowledge", {**scope, "title": title, "model": "GA37-FF",
                "document_version": "1.0", "effective_from": now - timedelta(days=30),
                "effective_until": now + timedelta(days=365), "content": content,
                "source_reference": f"Hồ sơ đào tạo nội bộ - tình huống tổng hợp {i + 1}", "lesson_work_order": completed["work_order"]})
            self._activate(f"knowledge-publish-{i}", "SHD Knowledge", name)
            knowledge.append(name)
        cases["knowledge"] = knowledge
        return cases
    def enrich(self, now, sites, equipment, agreements, cases):
        extra = []
        for i, location in enumerate(sites):
            common = {"company": self.COMPANY, "customer": self.CUSTOMERS[i], "site": location}
            for code, model, serial in (("DRY", "FD95", "DRY-2025-"), ("AIR2", "GA37-FF", "AIR-2024-")):
                extra.append(self._master(f"extra-{i}-{code}", "SHD Equipment", {**common,
                    "equipment_code": f"{code}-{i+1:03}", "model": model, "serial_number": serial + str(i+1).zfill(4),
                    "criticality": "Medium", "configuration": {"synthetic": True, "commissioned_year": 2025}}))
            # Explicit site/warehouse scopes also support the React technician surface.
            self._master(f"tech-scope-{i}", "SHD Access Grant", {**common, "user": self.user("tech"), "resource_type": "Service", "actions": "read,operate"})
            for wh in (self.STORE, self.QUARANTINE):
                self._master(f"tech-inventory-{i}-{wh}", "SHD Access Grant", {**common, "warehouse": wh, "user": self.user("tech"), "resource_type": "Inventory", "actions": "read,operate"})
        subjects = [
            "Máy sấy khí báo điểm sương cao sau ca đêm", "Kiểm tra rò khí tại cụm lọc đường ống chính",
            "Quạt giải nhiệt có tiếng ồn khi vận hành tải cao", "Đề nghị kiểm tra định kỳ trước đợt cao điểm",
            "Cảm biến áp suất hiển thị dao động", "Nhiệt độ khí đầu ra tăng vào cuối ca",
            "Thay dây đai theo khuyến nghị kiểm tra", "Đối chiếu giờ chạy và kế hoạch bảo dưỡng",
            "Máy dự phòng khởi động chậm sau thời gian nghỉ", "Kiểm tra bộ xả nước tự động của bình tích áp",
        ]
        requests = []
        for i, subject in enumerate(subjects):
            j = i % 2
            requests.append(self._case(f"queue-{i}", {"company": self.COMPANY, "customer": self.CUSTOMERS[j], "site": sites[j]},
                equipment[j], agreements[j], subject, now-timedelta(hours=2, minutes=7*i), "Medium" if i%3 else "High", triage=i<5))
        cases["service_queue"] = requests
        return equipment + extra

    def payment(self, cases, now):
        invoice = frappe.get_doc("Sales Invoice", cases["completed_service"]["sales_invoice"])
        frappe.set_user(self.user("accounting"))
        try:
            invoice.submit()
            from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry
            payment = get_payment_entry("Sales Invoice", invoice.name)
            amount = Decimal(self.profile["payment"])
            payment.paid_amount = amount
            payment.received_amount = amount
            bank = frappe.db.get_value("Account", {"company": self.COMPANY, "account_type": "Bank", "is_group": 0})
            if not bank:
                raise ValueError("SHOWCASE_BANK_ACCOUNT_REQUIRED")
            payment.paid_to = bank
            for ref in payment.references:
                ref.allocated_amount = amount
            payment.reference_no = "UNC-" + self.key.upper() + "-001"
            payment.reference_date = now.date()
            payment.insert(); payment.submit()
            cases["completed_service"]["payment_entry"] = payment.name
        finally:
            frappe.set_user("Administrator")
        return str(amount)


def preflight(profile):
    if (frappe.session.user != "Administrator" or profile not in PROFILES
            or frappe.conf.get("shd_showcase_profile") != profile
            or not frappe.conf.get("shd_platform_synthetic")
            or not frappe.conf.get("shd_platform_tenant")
            or frappe.local.site != profile + ".smarthelpdesk.localhost"):
        raise ValueError("EXPLICIT_LOCAL_SHOWCASE_TENANT_REQUIRED")
    if not frappe.db.exists("Company", PROFILES[profile]["company"]):
        raise ValueError("SHOWCASE_COMPANY_MISMATCH")
    stored = frappe.db.get_default("shd_showcase_manifest_v1")
    if stored:
        report = json.loads(stored)
        if report["tenant_id"] != frappe.conf.shd_platform_tenant or report["profile"] != profile:
            raise ValueError("SHOWCASE_MANIFEST_MISMATCH")
        return {"profile": profile, "state": "existing", "synthetic": True}
    bootstrap_tables = {"SHD Access Grant", "SHD Command", "SHD Event"}
    if any(frappe.db.count(dt) for dt in (*[dt for dt in SCHEMAS if dt not in bootstrap_tables], "Customer", "Stock Entry", "Sales Invoice", "Purchase Order", "Payment Entry")):
        raise ValueError("FRESH_SHOWCASE_SITE_REQUIRED")
    # P2 legitimately bootstraps two All grants through commands (owner and
    # scheduler service), with their Created events. They are not demo data.
    grants = frappe.get_all("SHD Access Grant", fields=["name", "user", "company", "customer", "site", "resource_type"])
    allowed = {"admin@" + profile + ".example", frappe.conf.get("shd_scheduler_user")}
    if (len(grants) != 2 or any(g.user not in allowed or g.company != PROFILES[profile]["company"]
                               or g.customer or g.site or g.resource_type != "All" for g in grants)
            or frappe.db.count("SHD Command") != 2 or frappe.db.count("SHD Event") != 2
            or frappe.db.count("SHD Command", {"command_type": "register", "status": "Applied"}) != 2
            or frappe.db.count("SHD Event", {"aggregate_type": "SHD Access Grant", "event_type": "Created"}) != 2):
        raise ValueError("UNEXPECTED_SHOWCASE_BOOTSTRAP_DATA")
    return {"profile": profile, "state": "fresh", "synthetic": True}


def seed(profile):
    preflight(profile)
    lock = "shd-showcase:" + digest(frappe.local.site)[:40]
    if not frappe.db.sql("SELECT GET_LOCK(%s,0)", lock)[0][0]:
        raise ValueError("SHOWCASE_SEED_IN_PROGRESS")
    try:
        return _seed(profile)
    finally:
        frappe.db.sql("SELECT RELEASE_LOCK(%s)", lock)


def _seed(profile):
    preflight(profile)
    path = Path(frappe.get_site_path("private", "shd-showcase-v1.json"))
    stored = frappe.db.get_default("shd_showcase_manifest_v1")
    if stored or path.exists():
        # No writes and no credential rotation after the presenter changes data.
        result = json.loads(stored or path.read_text())
        if result["tenant_id"] != frappe.conf.shd_platform_tenant or result["profile"] != profile:
            raise ValueError("SHOWCASE_MANIFEST_MISMATCH")
        return {**result, "reused": True}
    if any(frappe.db.count(dt) for dt in ("Customer", "SHD Site", "SHD Request", "Sales Invoice")):
        raise ValueError("FRESH_SHOWCASE_SITE_REQUIRED")
    demo = Showcase(profile)
    now = now_datetime().replace(microsecond=0)
    frappe.flags.shd_demo_receipts = []
    try:
        demo.masters(now)
        sites, equipment, agreements = demo._provision(now)
        cases = demo._flows(now, sites, equipment, agreements)
        equipment = demo.enrich(now, sites, equipment, agreements, cases)
        paid = demo.payment(cases, now)
        snapshot = demo._step("kpi-final", demo.user("accounting"), "snapshot_kpis", company=demo.COMPANY,
            period_start=now.replace(hour=0, minute=0, second=0)-timedelta(days=7),
            period_end=now.replace(hour=0, minute=0, second=0)+timedelta(days=1))
        cases["kpi_snapshot"] = snapshot["name"]
        invoice = frappe.get_doc("Sales Invoice", cases["completed_service"]["sales_invoice"])
        stock = {"filters": frappe.db.get_value("Bin", {"item_code": demo.PART, "warehouse": demo.STORE}, "actual_qty"),
                 "bearings": frappe.db.get_value("Bin", {"item_code": demo.SPARE, "warehouse": demo.STORE}, "actual_qty"),
                 "quarantined": frappe.db.get_value("Bin", {"item_code": demo.SPARE, "warehouse": demo.QUARANTINE}, "actual_qty")}
        gl = frappe.db.sql("SELECT SUM(debit)-SUM(credit) FROM `tabGL Entry` WHERE company=%s AND is_cancelled=0", demo.COMPANY)[0][0]
        checks = {"15_requests": frappe.db.count("SHD Request")==15,
            "12_orders": frappe.db.count("SHD Work Order")==12,
            "stock": stock=={"filters":18,"bearings":4,"quarantined":1},
            "invoice": invoice.docstatus==1 and Decimal(str(invoice.grand_total))==Decimal("2575000") and not invoice.update_stock,
            "payment": Decimal(str(invoice.outstanding_amount))==Decimal("2575000")-Decimal(paid),
            "balanced_gl": Decimal(str(gl))==0,
            "no_invoice_stock_issue": not frappe.db.exists("Stock Ledger Entry", {"voucher_type":"Sales Invoice","voucher_no":invoice.name}),
            "receipts": all(frappe.db.get_value("SHD Command", receipt, "status")=="Applied" for receipt in frappe.flags.shd_demo_receipts)}
        if not all(checks.values()):
            raise ValueError("SHOWCASE_RECONCILIATION_FAILED:"+str([k for k,v in checks.items() if not v]))
        report = {"dataset":"shd-showcase-v1", "profile":profile, "tenant_id":frappe.conf.shd_platform_tenant,
            "company":demo.COMPANY,"site_key":frappe.local.site,"anchor":str(now),"synthetic":True,
            "customers":demo.CUSTOMERS,"sites":sites,"equipment":equipment,"agreements":agreements,"cases":cases,
            "accounts":{role:{"email":demo.user(role),"name":demo.profile["names"][i]} for i,role in enumerate(PERSONAS)},
            "counts":{dt:frappe.db.count(dt) for dt in SCHEMAS},"checks":checks,"stock":stock,
            "invoice_total":str(invoice.grand_total),"paid":paid,"outstanding":str(invoice.outstanding_amount)}
        # Commit manifest in the database with the business rows. Private JSON is
        # published by the operator only after this transaction commits.
        frappe.db.set_default("shd_showcase_manifest_v1", json.dumps(report,ensure_ascii=False,default=str))
        frappe.db.commit()
        return report
    except Exception:
        frappe.db.rollback()
        raise
    finally:
        frappe.set_user("Administrator")
