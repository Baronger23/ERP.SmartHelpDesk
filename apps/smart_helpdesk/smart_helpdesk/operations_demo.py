"""Linked, resumable synthetic M02/M03/M04/M08 economy; never deletes existing data.

bench --site shd.localhost execute smart_helpdesk.operations_demo.seed
All SHD facts use business commands; ERP vouchers use their native controllers.
Replacing an old dataset is a separate, guarded staging/backup operation.
"""
import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

import frappe
from frappe.utils import add_months, get_datetime, getdate, now_datetime

from smart_helpdesk.api import execute
from smart_helpdesk.core import data, digest
from smart_helpdesk.operations_demo_catalog import (
    CUSTOMERS, MODELS, PARTS, PROFILE, TECHNICIANS, checklist, scenario_list,
)

DATASET = "operations-demo-v2"
GENERATOR_VERSION = "2.1"
PREFIX = "OPS"
COMPANY = "GlowUP (Demo)"


def _guard():
    if frappe.session.user != "Administrator" or not (
        frappe.local.site == "shd.localhost" or
        frappe.local.site.startswith("shd-test.") and frappe.conf.get("allow_tests")
    ):
        frappe.throw("Run as Administrator on shd.localhost or an enabled dedicated shd-test.* site")


class Demo:
    def __init__(self, profile=None, company=COMPANY):
        self.profile = profile or dict(PROFILE)
        self.company = company
        self.folder = Path(frappe.get_site_path("private", "files"))
        self.folder.mkdir(parents=True, exist_ok=True)
        self.state_path = self.folder / "operations_demo_v2_state.json"
        parameters = {"dataset": DATASET, "generator_version":GENERATOR_VERSION, "profile": self.profile, "company": company}
        if self.state_path.exists():
            self.state = json.loads(self.state_path.read_text(encoding="utf-8"))
            if self.state["parameters"] != parameters:
                frappe.throw("This demo batch already has different parameters; do not resize or retime existing records")
        else:
            self.state = {"parameters": parameters, "anchor": str(now_datetime().replace(microsecond=0))}
            self.state_path.write_text(json.dumps(self.state, ensure_ascii=False, indent=2), encoding="utf-8")
            self.state_path.chmod(0o600)
        self.now = get_datetime(self.state["anchor"])
        self.month = self.now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        self.history_start = get_datetime(add_months(self.month, 1-self.profile["history_months"]))
        self.receipts, self.examples, self.cases, self.periods = [], {}, [], []
        self.customers, self.sites, self.equipment, self.techs = [], [], [], []
        self.bookings = defaultdict(list)
        self.callbacks, self.late_finance = [], []
        self.password_path = self.folder / "operations_demo_v2_logins.json"
        self.passwords = json.loads(self.password_path.read_text()) if self.password_path.exists() else {}

    def user(self, key):
        return f"demo.ops.{key}@example.invalid"

    def step(self, label, actor, command, **payload):
        key = DATASET + ":" + label
        name = digest({"actor": actor, "command": command, "key": key})
        self.receipts.append(name)
        existing = frappe.db.get_value("SHD Command", name, ["status", "result"], as_dict=True)
        if existing:
            if existing.status != "Applied":
                frappe.throw("Incomplete demo receipt: " + label)
            return data(existing.result)
        frappe.set_user(actor)
        try:
            return execute(command, payload, key)
        finally:
            frappe.set_user("Administrator")

    def master(self, label, doctype, **values):
        return self.step(label, "Administrator", "register", record_type=doctype, values=values)["name"]

    def native(self, label, action, actor="Administrator"):
        """A native Comment checkpoint commits with its voucher, never reapplies a changed voucher."""
        name = digest({"dataset": DATASET, "native": label})
        content = frappe.db.get_value("Comment", name, "content")
        if content:
            return json.loads(content)
        frappe.set_user(actor)
        try:
            value = action()
            frappe.get_doc({"doctype": "Comment", "comment_type": "Info", "reference_doctype": "Company",
                "reference_name": self.company, "content": json.dumps(value, ensure_ascii=False, default=str)}
            ).insert(ignore_permissions=True, set_name=name)
            return value
        finally:
            frappe.set_user("Administrator")

    def example(self, label, **ids):
        self.examples.setdefault(label, ids)

    def checkpoint(self, stage):
        frappe.db.commit()
        # Non-secret progress, useful even when an interrupted seed must resume.
        self.state["stage"] = stage
        self.state_path.write_text(json.dumps(self.state, ensure_ascii=False, indent=2), encoding="utf-8")
        frappe.publish_realtime("operations_demo_progress", {"stage": stage}, user="Administrator", after_commit=True)

    def native_masters(self):
        from smart_helpdesk.commercial import money_profile
        money_profile("VND")  # Validate configuration; never change shared precision/tax settings here.
        if not frappe.db.exists("Company", self.company):
            frappe.get_doc({"doctype": "Company", "company_name": self.company, "abbr": "OPD",
                "country": "Vietnam", "default_currency": "VND"}).insert()
        if frappe.db.get_value("Company", self.company, "default_currency") != "VND":
            frappe.throw("The selected demo company must use VND")
        abbr = frappe.db.get_value("Company", self.company, "abbr")
        self.warehouse = f"Kho phụ tùng dịch vụ - {abbr}"
        self.quarantine = f"Kho hàng chờ đánh giá - {abbr}"
        for name, title in [(self.warehouse, "Kho phụ tùng dịch vụ"), (self.quarantine, "Kho hàng chờ đánh giá")]:
            if not frappe.db.exists("Warehouse", name):
                frappe.get_doc({"doctype": "Warehouse", "warehouse_name": title, "company": self.company,
                    "is_rejected_warehouse": int(name == self.quarantine)}).insert()
        self.selling = "OPS Bảng giá dịch vụ VND"
        self.buying = "OPS Giá mua phụ tùng VND"
        for name, kind in [(self.selling, "selling"), (self.buying, "buying")]:
            if not frappe.db.exists("Price List", name):
                frappe.get_doc({"doctype": "Price List", "price_list_name": name, "enabled": 1,
                    "currency": "VND", kind: 1}).insert()
        for year in range(self.history_start.year, self.now.year+1):
            if not frappe.db.exists("Fiscal Year", str(year)):
                frappe.get_doc({"doctype": "Fiscal Year", "year": str(year),
                    "year_start_date": f"{year}-01-01", "year_end_date": f"{year}-12-31"}).insert()
        self.parts = {}
        for code, title, cost, price in PARTS + [("CONG-KT", "Giờ công kỹ thuật tại hiện trường", 145000, 265000)]:
            name = PREFIX + "-" + code
            stock = code != "CONG-KT"
            if not frappe.db.exists("Item", name):
                frappe.get_doc({"doctype": "Item", "item_code": name, "item_name": title,
                    "item_group": "Products", "stock_uom": "Nos" if stock else "Hour",
                    "is_stock_item": int(stock)}).insert()
            self.parts[code] = {"name": name, "cost": cost, "rate": price}
            for price_list, rate, kind in [(self.selling, price, "selling"), (self.buying, cost, "buying")]:
                if not frappe.db.exists("Item Price", {"item_code": name, "price_list": price_list}):
                    frappe.get_doc({"doctype": "Item Price", "item_code": name, "price_list": price_list,
                        "currency": "VND", "price_list_rate": rate, kind: 1}).insert()
        supplier = "Phụ tùng Kỹ thuật Phương Nam (Demo)"
        if not frappe.db.exists("Supplier", supplier):
            frappe.get_doc({"doctype": "Supplier", "supplier_name": supplier,
                "supplier_group": "All Supplier Groups", "supplier_type": "Company"}).insert()
        self.supplier = supplier
        def opening():
            doc = frappe.get_doc({"doctype": "Stock Entry", "stock_entry_type": "Material Receipt",
                "company": self.company, "set_posting_time": 1, "posting_date": self.history_start.date(),
                "posting_time": "07:00:00", "remarks": "OPS DEMO v2 - Tồn đầu kỳ giả lập",
                "items": [{"item_code": p["name"], "qty": max(200, self.profile["requests"]),
                    "t_warehouse": self.warehouse, "basic_rate": p["cost"]}
                    for code, p in self.parts.items() if code not in ("BO-MACH", "CONG-KT")]})
            doc.insert(); doc.submit()
            return {"doctype": doc.doctype, "name": doc.name}
        self.native("opening-stock", opening)

    def person(self, key, title, roles):
        email = self.user(key)
        if not frappe.db.exists("User", email):
            frappe.get_doc({"doctype": "User", "email": email, "first_name": title,
                "send_welcome_email": 0, "roles": [{"role": r} for r in roles]}).insert()
            from frappe.utils.password import update_password
            password = frappe.generate_hash(length=28)
            update_password(email, password, logout_all_sessions=False)
            self.passwords[email] = {"full_name": title, "password": password}
            frappe.defaults.set_user_default("company", self.company, email)
        return email

    def provision(self):
        people = [
            ("manager", "Nguyễn Minh Quân — Quản lý dịch vụ", ["AIS Service Manager", "Accounts User", "Stock User", "Purchase Manager"]),
            ("dispatch.1", "Trần Thu Hà — Điều phối miền Nam", ["AIS Dispatcher"]),
            ("dispatch.2", "Lê Thanh Hương — Điều phối nhà máy", ["AIS Dispatcher"]),
            ("keeper", "Phạm Văn Sơn — Thủ kho dịch vụ", ["AIS Warehouse Keeper", "Stock User"]),
            ("purchase", "Đặng Ngọc Mai — Mua hàng", ["AIS Purchasing", "Purchase User"]),
            ("accounting", "Võ Thị Lan — Kế toán dịch vụ", ["AIS Billing Accountant", "Accounts User"]),
        ]
        for key, title, roles in people:
            email = self.person(key, title, roles)
            self.master("grant-"+key, "SHD Access Grant", company=self.company, user=email,
                resource_type="All" if key in ("manager", "dispatch.1", "dispatch.2") else
                    "Finance" if key == "accounting" else "Inventory", actions="read,operate")
            if key in ("keeper", "purchase", "accounting"):
                self.master("service-grant-"+key, "SHD Access Grant", company=self.company,
                    user=email, resource_type="Service", actions="read,operate")
            if key=="accounting":
                self.master("inventory-grant-"+key,"SHD Access Grant",company=self.company,
                    user=email,resource_type="Inventory",actions="read,operate")
        for i in range(self.profile["customers"]):
            brand, industry, province = CUSTOMERS[i % len(CUSTOMERS)]
            name = f"{industry} {brand} (Demo)"
            if not frappe.db.exists("Customer", name):
                frappe.get_doc({"doctype": "Customer", "customer_name": name, "customer_type": "Company",
                    "customer_group": "Commercial", "territory": "All Territories"}).insert()
            self.customers.append({"name": name, "province": province, "industry": industry,
                "contact": self.person(f"customer.{i+1:02}", f"Đại diện kỹ thuật {brand}", ["AIS Customer Portal"])})
        for i in range(self.profile["sites"]):
            customer = self.customers[i % len(self.customers)]
            title = ("Nhà máy sản xuất" if i < len(self.customers) else "Xưởng phụ trợ") + " " + CUSTOMERS[i % len(CUSTOMERS)][0]
            site = self.master(f"site-{i}", "SHD Site", company=self.company, customer=customer["name"],
                title=title, address=f"Khu sản xuất {i+1:02}, {customer['province']} — địa chỉ giả lập")
            scope = {"company": self.company, "customer": customer["name"], "site": site}
            self.master(f"portal-grant-{i}", "SHD Access Grant", **scope, user=customer["contact"],
                resource_type="Service", actions="read,operate")
            self.master(f"portal-finance-grant-{i}", "SHD Access Grant", **scope, user=customer["contact"],
                resource_type="Finance", actions="read,operate")
            for authority in ("Accept", "Approve Cost"):
                self.master(f"authority-{i}-{authority}", "SHD Contact Authority", **scope,
                    user=customer["contact"], authority=authority, amount_limit=100000000,
                    valid_from=self.history_start-timedelta(days=30), valid_until=self.now+timedelta(days=365))
            agreement = self.master(f"agreement-{i}", "SHD Agreement", **scope,
                title=f"Dịch vụ {['Ưu tiên','Tiêu chuẩn','Sản xuất liên tục'][i%3]} — {title}",
                service_type="Repair", valid_from=self.history_start-timedelta(days=30),
                valid_until=self.now+timedelta(days=365), policy={"anchor": "received_at", "timezone": "Asia/Ho_Chi_Minh",
                    "calendar": "24x7", "response_minutes": [30,60,45][i%3],
                    "restoration_minutes": [240,480,360][i%3], "pause_policy": "No pause", "callback_window_hours": 72})
            self.step(f"activate-agreement-{i}", self.user("manager"), "activate", record_type="SHD Agreement", name=agreement)
            self.sites.append({**scope, "title": title, "agreement": agreement, "contact": customer["contact"],
                "owner": self.user(f"dispatch.{i%2+1}"), "response_minutes": [30,60,45][i%3]})
        for setting,resource in [("shd_scheduler_user","Service"),("shd_report_user","Finance")]:
            identity=frappe.conf.get(setting)
            if identity:
                if identity=="Administrator" or not frappe.db.exists("User",{"name":identity,"enabled":1}):
                    frappe.throw("Configured automation identity must be an enabled non-Administrator account")
                for i,site in enumerate(self.sites):
                    self.master(f"automation-{setting}-{i}","SHD Access Grant",**self.scope(site),user=identity,
                        resource_type=resource,actions="read,operate")
        compatibilities=set()
        for i in range(self.profile["equipment"]):
            site = self.sites[i % len(self.sites)]
            model = MODELS[(i // len(self.sites) + i) % len(MODELS)]
            code = f"{model['code']}-{i%len(self.sites)+1:02}-{i//len(self.sites)+1:02}"
            name = self.master(f"equipment-{i}", "SHD Equipment", **self.scope(site), equipment_code=code,
                model=model["model"], serial_number=f"MP-{self.now.year}-{i+1:05}",
                criticality=["Critical", "High", "Medium"][i%3], configuration={"synthetic": True,
                    "asset_name": model["name"], "line": f"Dây chuyền {i%4+1}", "commissioned_year": 2020+i%6,
                    "shift_pattern": "3 ca", "document_note": "Thông số minh họa, không dùng để vận hành máy thật"})
            self.equipment.append({**site, "name": name, "code": code, "model": model})
            compatibility_key=(site["site"],model["model"])
            if compatibility_key not in compatibilities:
                self.master(f"compatibility-{i}", "SHD Compatibility", **self.scope(site), model=model["model"],
                    item=self.parts[model["part"]]["name"], evidence="Danh mục tương thích giả lập OPS v2")
                self.master(f"compatibility-board-{i}", "SHD Compatibility", **self.scope(site), model=model["model"],
                    item=self.parts["BO-MACH"]["name"], evidence="Bo điều khiển đặt theo model, mã minh họa OPS v2")
                compatibilities.add(compatibility_key)
        for i in range(self.profile["technicians"]):
            email = self.person(f"tech.{i+1:02}", TECHNICIANS[i % len(TECHNICIANS)], ["AIS Field Technician"])
            skills = [MODELS[i % 6]["skill"], MODELS[(i+1) % 6]["skill"]]
            self.master(f"tech-profile-{i}", "SHD Technician", company=self.company, user=email, skills=skills,
                available_from=self.history_start-timedelta(days=10), available_until=self.now+timedelta(days=180))
            for resource in ("Service", "Inventory", "Knowledge"):
                self.master(f"tech-grant-{i}-{resource}", "SHD Access Grant", company=self.company, user=email,
                    resource_type=resource, actions="read,operate")
            self.techs.append({"user": email, "skills": skills})
        for row in frappe.get_all("SHD Work Order", filters={"company": self.company,
                "status": ["not in", ["Closed", "Cancelled"]], "technician": ["is", "set"]},
                fields=["name", "technician", "scheduled_start", "scheduled_end"]):
            if row.scheduled_start and row.scheduled_end:
                self.bookings[row.technician].append((get_datetime(row.scheduled_start), get_datetime(row.scheduled_end), row.name))
        self.password_path.write_text(json.dumps(self.passwords, ensure_ascii=False, indent=2), encoding="utf-8")
        self.password_path.chmod(0o600)
        self.checkpoint("masters-ready")

    @staticmethod
    def scope(value):
        return {key: value[key] for key in ("company", "customer", "site")}

    def book(self, label, wo, model, start, hours=2, live=False):
        existing = frappe.db.get_value("SHD Work Order", wo, ["technician", "scheduled_start", "scheduled_end"], as_dict=True)
        if existing.technician:
            return existing.technician, get_datetime(existing.scheduled_start)
        start = get_datetime(start)
        candidates=[]
        for tech in self.techs:
            if model["skill"] not in tech["skills"]:
                continue
            at=start
            for a,b,_ in sorted(self.bookings[tech["user"]]):
                if a < at+timedelta(hours=hours) and b > at:
                    at=b
            if at>start+timedelta(days=2) or live and at>self.now-timedelta(minutes=5):
                continue
            candidates.append((at,tech["user"]))
        if not candidates:
            frappe.throw("No honest technician slot available for demo case " + label)
        at,tech=min(candidates)
        end=at+timedelta(hours=hours)
        self.step(label,self.user("dispatch.1"),"assign",work_order_id=wo,technician=tech,
            starts_at=at,ends_at=end,required_skill=model["skill"])
        self.bookings[tech].append((at,end,wo))
        return tech,at

    def quote(self, label, case, part_code, quantity=1, approve=True):
        part, labor = self.parts[part_code], self.parts["CONG-KT"]
        estimate = self.step(label+"-estimate", self.user("accounting"), "propose_estimate", work_order_id=case["work_order"],
            lines=[{"item": part["name"], "quantity": str(quantity), "rate": str(part["rate"])},
                   {"item": labor["name"], "quantity": case["labor_hours"], "rate": str(labor["rate"])}],
            currency="VND", expires_at=self.now+timedelta(days=60))
        case["estimate"] = estimate["name"]
        if approve is not None:
            self.step(label+"-decision", case["contact"], "decide_estimate", estimate=estimate["name"],
                binding_hash=frappe.db.get_value("SHD Estimate", estimate["name"], "binding_hash"), approve=approve,
                reason="Đại diện khách xác nhận phạm vi và đơn giá minh họa" if approve else "Khách yêu cầu so sánh thêm phương án sửa chữa")

    def invoice(self, label, case, state):
        prepared = self.step(label+"-invoice", self.user("accounting"), "prepare_invoice",
            work_order_id=case["work_order"], selling_price_list=self.selling)
        case["invoice"] = prepared["name"]
        if state == "draft":
            return
        def submit():
            doc = frappe.get_doc("Sales Invoice", prepared["name"])
            doc.set_posting_time = 1
            doc.posting_date = getdate(case.get("restored_at") or case["finished_at"])
            doc.due_date = getdate(doc.posting_date)+timedelta(days=30)
            doc.remarks = "OPS v2 — chứng từ giả lập cho demo; không phát hành hóa đơn thật"
            doc.save(); doc.submit()
            return {"doctype": doc.doctype, "name": doc.name, "docstatus": 1}
        self.native(label+"-submit", submit, self.user("accounting"))
        if state == "cancelled":
            self.step(label+"-cancel",self.user("manager"),"cancel_service_invoice",invoice=prepared["name"],
                reason="Hủy chứng từ giả lập do lập trùng đợt đối soát; không có thanh toán hoặc bút toán phụ thuộc")
        elif state in ("paid", "partial", "late_invoice"):
            def pay():
                from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry
                invoice = frappe.get_doc("Sales Invoice", prepared["name"])
                amount = Decimal(str(invoice.grand_total))
                if state == "partial":
                    amount = (amount*Decimal("0.4")).quantize(Decimal("1"))
                payment = get_payment_entry("Sales Invoice", invoice.name)
                payment.paid_amount = payment.received_amount = amount
                payment.paid_to = frappe.db.get_value("Account", {"company":self.company,"account_type":"Cash","is_group":0})
                payment.posting_date = min(getdate(self.now), getdate(invoice.posting_date)+timedelta(days=7))
                payment.reference_no = f"OPS-{label}"
                payment.reference_date = payment.posting_date
                for ref in payment.references:
                    ref.allocated_amount = amount
                payment.insert();payment.submit()
                return {"doctype":payment.doctype,"name":payment.name,"amount":str(amount),"invoice":invoice.name}
            payment = self.native(label+"-payment", pay, self.user("accounting"))
            case["payment"] = payment["name"]

    def attach(self, label, wo, tech, model):
        def create_file():
            from frappe.utils.file_manager import save_file
            content = "Chi tieu,Don vi,Gia tri,Loai du lieu\n"+f"{model['metric']},{model['unit']},{model['normal']},Minh hoa\n"
            doc = save_file(f"OPS-{label}-bien-ban-do.csv", content.encode("utf-8-sig"), "SHD Work Order", wo, is_private=1)
            return {"doctype":"File","name":doc.name}
        return self.native(label+"-file", create_file, tech)

    def perform(self, label, case, start, scenario, part_code=None):
        wo, model = case["work_order"], case["model"]
        is_live = scenario in ("in_progress", "restored", "accepted")
        duration=float(case["labor_hours"])+0.5
        tech, at = self.book(label+"-assign", wo, model, start, hours=duration+(2.25 if scenario == "multi_visit" else 0.25), live=is_live)
        visit = self.step(label+"-start", tech, "start_visit", work_order_id=wo, occurred_at=at)["name"]
        if scenario == "multi_visit":
            self.step(label+"-incomplete", tech, "finish_visit", visit=visit, outcome="Đã khoanh vùng; cần bổ sung phụ tùng để xử lý dứt điểm",
                evidence={"diagnosis":case["diagnosis"],"synthetic":True}, occurred_at=at+timedelta(minutes=45), completed=False)
            self.step(label+"-waiting-time",tech,"log_time",visit=visit,hours="0.5",billable_hours="0",work_kind="Waiting")
            visit = self.step(label+"-return", tech, "start_visit", work_order_id=wo, occurred_at=at+timedelta(hours=2))["name"]
            at += timedelta(hours=2)
        use = None
        if part_code:
            use = self.step(label+"-consume", tech, "consume", reservation=case["reservation"], visit=visit, quantity=case["material_qty"])["name"]
        case.update(technician=tech, visit=visit)
        if scenario == "in_progress":
            self.attach(label, wo, tech, model)
            return
        finished = at+timedelta(hours=duration)
        self.step(label+"-finish", tech, "finish_visit", visit=visit,
            outcome=case["diagnosis"]+"; đã xử lý và kiểm tra lại khi có tải",
            evidence={"inspection": "Kiểm tra theo phiếu công tác giả lập", "measurements":[
                {"metric":model["metric"],"value":model["normal"],"unit":model["unit"]}],"synthetic":True},
            occurred_at=finished, completed=True)
        time = self.step(label+"-time", tech, "log_time", visit=visit, hours=case["labor_hours"], billable_hours=case["labor_hours"], work_kind="Labor")["name"]
        if scenario=="unpriced":
            self.step(label+"-travel-time",tech,"log_time",visit=visit,hours="0.25",billable_hours="0",work_kind="Travel")
        case.update(finished_at=str(finished), time_log=time)
        policy = "Goodwill" if scenario == "goodwill" else "Billable"
        actor = self.user("manager") if policy == "Goodwill" else self.user("accounting")
        if use:
            self.step(label+"-part-charge", actor, "reconcile_charge", source_type="Material", source_name=use,
                item=self.parts[part_code]["name"], rate="0" if policy == "Goodwill" else str(self.parts[part_code]["rate"]),
                billing_policy=policy, reason="Hỗ trợ khách hàng trong ca theo dõi giả lập" if policy == "Goodwill" else None)
        if scenario not in ("unpriced", "late_invoice"):
            self.time_charge(label, case, policy)
        restore_at = finished+timedelta(minutes=5 if scenario != "late_restore" else 600)
        self.step(label+"-restore", tech, "restore", work_order_id=wo, criteria="Kết quả kiểm tra lại đạt tiêu chí của phiếu công tác demo",
            measurements=[{"metric":model["metric"],"value":model["normal"],"unit":model["unit"]},
                {"metric":"Độ rung sau xử lý","value":2.1,"unit":"mm/s"}], occurred_at=restore_at)
        case["restored_at"] = str(restore_at)
        if scenario != "restored":
            self.step(label+"-accept", case["contact"], "accept_work", work_order_id=wo,
                evidence="Đại diện kỹ thuật khách xác nhận chạy thử; dữ liệu và xác nhận đều là giả lập demo",
                occurred_at=restore_at+timedelta(minutes=5))
        if scenario not in ("restored", "accepted"):
            self.step(label+"-close", case["owner"], "close_request", request=case["request"], reason="Đã có kết quả thử và xác nhận nghiệm thu trong bộ demo")
        if scenario == "late_invoice":
            self.late_finance.append((label,case))
        elif scenario not in ("restored", "goodwill", "unbilled", "accepted"):
            state = scenario if scenario in ("draft","partial","unpaid","cancelled") else "paid"
            self.invoice(label, case, state)

    def time_charge(self, label, case, policy="Billable"):
        self.step(label+"-labor-charge", self.user("manager") if policy == "Goodwill" else self.user("accounting"),
            "reconcile_charge", source_type="Time", source_name=case["time_log"], item=self.parts["CONG-KT"]["name"],
            rate="0" if policy == "Goodwill" else str(self.parts["CONG-KT"]["rate"]), billing_policy=policy,
            labor_cost_rate=str(self.parts["CONG-KT"]["cost"]), reason="Định mức giá vốn nhân công nội bộ giả lập OPS v2")

    def build_cases(self):
        scenarios = scenario_list(self.profile["requests"])
        historical = sum(name not in {"received","ready","unacknowledged","planned","assigned","in_progress",
            "waiting_material","waiting_customer","awaiting_approval","rejected_estimate","restored","accepted"} for name in scenarios)
        span = max(5, (self.now-self.history_start).days-4)
        positions=Counter()
        for i, scenario in enumerate(scenarios):
            label = f"request-{i+1:04}"
            eq = self.equipment[i % len(self.equipment)]
            received = self.history_start+timedelta(days=(i*span)//max(1,historical), hours=8+i%3*3, minutes=i%4*5) if i < historical else self.now-timedelta(hours=4,minutes=i%20)
            parent = None
            if scenario == "callback":
                parent = self.cases[-1]
                eq = next(e for e in self.equipment if e["name"] == parent["equipment"])
                received = get_datetime(parent["restored_at"])+timedelta(hours=2)
            position=positions[scenario];positions[scenario]+=1
            if i>=historical:
                if scenario=="received":
                    received=self.now-timedelta(minutes=5+position*37)
                elif scenario in ("ready","unacknowledged"):
                    received=self.now-timedelta(minutes=[20,45,85,150,300,840][position%6]+(position//6)*1440)
                elif scenario in ("planned","assigned","awaiting_approval","rejected_estimate"):
                    received=self.now-timedelta(days=1+position%10,hours=position%5,minutes=i%60)
                elif scenario in ("waiting_material","waiting_customer"):
                    received=self.now-timedelta(days=3+position%15,hours=position%7)
                else:
                    received=self.now-timedelta(hours=4+position*3,minutes=i%30)
            model = eq["model"]
            subject = model["symptoms"][i%len(model["symptoms"])]+f" — {eq['code']}"
            case = {**eq,"equipment":eq["name"],"scenario":scenario,"subject":subject,
                "diagnosis":model["diagnoses"][i%len(model["diagnoses"])],
                "labor_hours":["0.75","1","1.5","2"][i%4],"material_qty":2 if i%7==0 else 1}
            req = self.step(label+"-receive", eq["contact"] if i%4==0 else eq["owner"], "receive_request", **self.scope(eq),
                equipment=None if scenario=="received" and i%3==0 else eq["name"], subject=subject,
                reported_at=received-timedelta(minutes=5+i%4*7), received_at=received)
            case["request"] = req["name"]
            if scenario != "received":
                self.step(label+"-triage", eq["owner"], "triage", request=req["name"], priority=["High","Medium","Medium","Urgent","Low"][i%5],
                    reason=f"Khách báo ảnh hưởng {['dây chuyền chính','cụm máy dự phòng','năng suất cuối ca'][i%3]}; đã xác nhận phạm vi hợp đồng",
                    owner=eq["owner"], agreement=eq["agreement"])
                case["incident"] = frappe.db.get_value("SHD Request", req["name"], "incident")
                if parent:
                    self.callbacks.append((label, case["incident"], parent["incident"]))
                if scenario not in ("ready","unacknowledged"):
                    ack = received+timedelta(minutes=eq["response_minutes"]+20 if i%6==0 else 10+i%8)
                    self.step(label+"-ack", eq["owner"], "acknowledge", request=req["name"],
                        response="Đã tiếp nhận triệu chứng, xác nhận tình trạng dây chuyền và thống nhất kế hoạch kiểm tra", occurred_at=ack)
                    wo = self.step(label+"-wo", eq["owner"], "create_work_order", origin_kind="INCIDENT", origin=case["incident"],
                        scope_text=f"{model['name']} {eq['code']}: kiểm tra, {case['diagnosis'].lower()} và thử lại")
                    case["work_order"] = wo["name"]
                    self.populate_case(label, case, received, i)
            self.example(scenario, **{k:v for k,v in case.items() if k in ("request","incident","work_order","estimate","invoice","payment","visit","reservation")})
            self.cases.append(case)
            self.checkpoint(f"requests {i+1}/{len(scenarios)}")

    def populate_case(self, label, case, received, i):
        scenario, wo, model = case["scenario"], case["work_order"], case["model"]
        if scenario == "planned":
            return
        if scenario == "assigned":
            self.book(label+"-assign", wo, model, self.now+timedelta(days=1+i%5,hours=i%3*3))
            return
        part_code = "BO-MACH" if scenario=="waiting_material" else model["part"]
        if scenario != "goodwill":
            self.quote(label, case, part_code, quantity=case["material_qty"], approve=None if scenario=="awaiting_approval" else scenario!="rejected_estimate")
        if scenario in ("awaiting_approval","rejected_estimate"):
            return
        self.step(label+"-materials", case["owner"], "declare_materials", work_order_id=wo,
            requirements=[{"item":self.parts[part_code]["name"],"warehouse":self.warehouse,"quantity":case["material_qty"]}])
        if scenario in ("waiting_material","waiting_customer"):
            if scenario == "waiting_material":
                demand = self.step(label+"-demand", self.user("purchase"), "create_demand", work_order_id=wo,
                    item=self.parts[part_code]["name"], warehouse=self.warehouse, quantity=case["material_qty"], needed_at=(self.now+timedelta(days=3)).date())
                case["demand"] = demand["name"]
                self.step(label+"-requisition", self.user("purchase"), "requisition", demand=demand["name"])
            wait = self.step(label+"-wait", case["owner"], "wait", request=case["request"],
                reason="Chờ bo điều khiển đặt hàng theo model, nhà cung cấp đang xác nhận lịch" if scenario=="waiting_material" else "Khách chưa bàn giao cửa sổ dừng dây chuyền để kiểm tra",
                owner=self.user("purchase") if scenario=="waiting_material" else case["owner"], eta=self.now+timedelta(days=2+i%3))
            case["wait_interval"] = wait["name"]
            return
        hold = self.step(label+"-reserve", self.user("keeper"), "reserve", work_order_id=wo,
            item=self.parts[part_code]["name"], warehouse=self.warehouse, quantity=case["material_qty"], expires_at=self.now+timedelta(days=30))
        case["reservation"] = hold["name"]
        start = received+timedelta(minutes=40)
        if scenario == "in_progress":
            start = self.now-timedelta(minutes=30)
        elif scenario in ("restored","accepted"):
            start = self.now-timedelta(hours=3)
        self.perform(label, case, start, scenario, part_code)

    def build_pm(self):
        total = self.profile["pm_occurrences"]
        plans = min(len(self.equipment), max(1,total//6))
        generated = 0
        for i in range(plans):
            eq = self.equipment[i]
            periods = total//plans + int(i < total%plans)
            interval=max(7,self.profile["history_months"]*30//periods)
            first = self.now.date()-timedelta(days=(periods-1)*interval+5-i%25)
            plan = self.master(f"pm-plan-{i}", "SHD PM Plan", **self.scope(eq), equipment=eq["name"],
                first_due=first, interval_days=interval, service_owner=eq["owner"], checklist=checklist(eq["model"]))
            self.step(f"pm-plan-activate-{i}", self.user("manager"), "activate", record_type="SHD PM Plan", name=plan)
            for q in range(periods):
                label = f"pm-{i:03}-{q}"
                occurrence = self.step(label+"-generate", eq["owner"], "generate_pm", plan=plan, period_key=str(q))["name"]
                source = frappe.db.get_value("SHD Work Source", {"pm_occurrence":occurrence})
                wo = frappe.db.get_value("SHD Work Order", {"source":source,"package_key":"PM_MAIN"})
                due = first+timedelta(days=interval*q)
                ids = {"plan":plan,"occurrence":occurrence,"work_order":wo}
                if q == periods-1 or (q==periods-2 and i%8==0):
                    if q == periods-1 and i%10==2:
                        tech, at=self.book(label+"-assign",wo,eq["model"],self.now-timedelta(minutes=20),live=True)
                        visit=self.step(label+"-start",tech,"start_visit",work_order_id=wo,occurred_at=at)
                        self.example("pm_in_progress",**ids,visit=visit["name"],technician=tech)
                    elif i%4==0:
                        adjusted = max(due,self.now.date())+timedelta(days=4)
                        self.step(label+"-postpone",eq["owner"],"postpone_pm",occurrence=occurrence,new_due=adjusted,
                            reason="Khách gom lịch kiểm tra vào kỳ dừng máy, giữ hạn gốc để báo cáo")
                        self.example("pm_postponed",**ids)
                    elif i%4==1:
                        self.book(label+"-assign",wo,eq["model"], max(datetime.combine(due,datetime.min.time())+timedelta(hours=9),self.now+timedelta(days=1)))
                    self.example("pm_scheduled",**ids)
                else:
                    late = (i+q)%5==0
                    if late:
                        self.step(label+"-postpone",eq["owner"],"postpone_pm",occurrence=occurrence,
                            new_due=due+timedelta(days=3),reason="Dời cửa sổ kiểm tra theo kế hoạch sản xuất của khách")
                    at = datetime.combine(due+timedelta(days=1 if late else -1),datetime.min.time())+timedelta(hours=9)
                    tech, at = self.book(label+"-assign",wo,eq["model"],at,hours=1.5)
                    visit = self.step(label+"-start",tech,"start_visit",work_order_id=wo,occurred_at=at)["name"]
                    abnormal=(i+q)%4==0
                    observations=[{"key":"operating","result":"Passed","unit":eq["model"]["unit"],"value":eq["model"]["normal"]},
                        {"key":"vibration","result":"Abnormal" if abnormal else "Passed","unit":"mm/s","value":6.2 if abnormal else (0 if i%7==0 else 2.1)},
                        {"key":"visual","result":"Passed"},
                        {"key":"cleanliness","result":"Not applicable","reason":"Cụm che chắn dạng kín, không áp dụng bước vệ sinh bên trong"} if i%9==0 else {"key":"cleanliness","result":"Passed"}]
                    result=self.step(label+"-complete",tech,"complete_pm",occurrence=occurrence,observations=observations,
                        findings=[{"description":f"{eq['code']}: rung gối đỡ 6,2 mm/s, cần đánh giá căn chỉnh và ổ đỡ",
                            "severity":"High" if i%2==0 else "Medium","service_owner":eq["owner"],
                            "due_at":datetime.combine(max(due+timedelta(days=7),self.now.date()+timedelta(days=2)) if i%2==0 else due+timedelta(days=7),datetime.min.time())+timedelta(hours=16)}] if abnormal else [],
                        occurred_at=at+timedelta(hours=1))
                    self.step(label+"-finish",tech,"finish_visit",visit=visit,outcome="Đã hoàn thành phiếu kiểm tra; bất thường theo dõi riêng",
                        evidence={"checklist":occurrence,"synthetic":True},occurred_at=at+timedelta(hours=1),completed=True)
                    self.step(label+"-time",tech,"log_time",visit=visit,hours=1,billable_hours=0,work_kind="Labor")
                    self.step(label+"-restore",tech,"restore",work_order_id=wo,criteria="Hoàn tất checklist và bàn giao các điểm theo dõi",
                        measurements={"checklist_completed":True,"open_findings":len(result.get('findings',[]))},occurred_at=at+timedelta(hours=1,minutes=5))
                    self.step(label+"-accept",eq["contact"],"accept_work",work_order_id=wo,
                        evidence="Xác nhận phiếu bảo trì giả lập, tiếp tục quản lý bất thường độc lập",occurred_at=at+timedelta(hours=1,minutes=10))
                    self.example("pm_completed_late" if late else "pm_completed_on_time",**ids)
                    if result.get("findings"):
                        finding=result["findings"][0]
                        if (i+q)%16==0:
                            self.example("finding_open",**ids,finding=finding)
                            generated+=1
                            self.checkpoint(f"PM {generated}/{total}")
                            continue
                        disposition=["Monitor","Repair","No fault"][i%3]
                        self.step(label+"-classify",eq["owner"],"classify_finding",finding=finding,disposition=disposition,
                            reason={"Monitor":"Theo dõi xu hướng thêm một chu kỳ, có owner và hạn kiểm tra lại",
                                "Repair":"Rung lặp ở hai điểm đo, mở công việc kiểm tra căn chỉnh",
                                "No fault":"Đối chiếu lại cho thấy tín hiệu xuất hiện khi chuyển tải; ghi nhận kết quả đánh giá giả lập"}[disposition])
                        ids["finding"]=finding
                        if disposition=="Repair":
                            incident=frappe.db.get_value("SHD Finding",finding,"incident")
                            repair=self.step(label+"-repair",eq["owner"],"create_work_order",origin_kind="INCIDENT",origin=incident,
                                scope_text=f"Kiểm tra căn chỉnh gối đỡ {eq['code']} theo bất thường PM")
                            ids.update(repair_incident=incident,repair_work_order=repair["name"])
                        self.example("finding_"+disposition.lower().replace(" ","_"),**ids)
                generated+=1
                self.checkpoint(f"PM {generated}/{total}")
        for i, eq in enumerate(self.equipment[-min(4,len(self.equipment)):]):
            draft=self.master(f"pm-draft-{i}","SHD PM Plan",**self.scope(eq),equipment=eq["name"],
                first_due=(self.now+timedelta(days=14)).date(),interval_days=60,service_owner=eq["owner"],checklist=checklist(eq["model"]))
            self.example("pm_draft_plan",plan=draft)

    def snapshots(self):
        for m in range(self.profile["history_months"]):
            start=get_datetime(add_months(self.history_start,m));end=get_datetime(add_months(start,1))
            v1=self.step(f"snapshot-month-{m}-v1",self.user("accounting"),"snapshot_kpis",company=self.company,
                period_start=start,period_end=end,auto_revision=True)
            stored=frappe.db.get_value("SHD KPI Snapshot",v1["name"],["metrics","as_of"],as_dict=True)
            self.periods.append({"period_start":str(start),"period_end":str(end),"v1":v1["name"],
                "v1_metrics_sha256":digest(data(stored.metrics)),"v1_as_of":str(stored.as_of)})
        self.checkpoint("monthly snapshots v1")
        for label, incident, original in self.callbacks:
            self.step(label+"-callback",self.user("manager"),"classify_callback",incident=incident,original_incident=original,
                classification="Callback",reason="Triệu chứng lặp trong cửa sổ 72 giờ của cùng máy; kết luận giả lập có đối chiếu ca gốc")
        for label,case in self.late_finance:
            self.time_charge(label,case)
            self.invoice(label,case,"late_invoice")
            self.example("late_finance",**{k:case[k] for k in ("request","work_order","invoice","payment")})
        for m,period in enumerate(self.periods):
            v2=self.step(f"snapshot-month-{m}-v2",self.user("accounting"),"snapshot_kpis",company=self.company,
                period_start=period["period_start"],period_end=period["period_end"],auto_revision=True)
            period["v2"]=v2["name"]
        for i,customer in enumerate(self.customers):
            snap=self.step(f"snapshot-customer-{i}",self.user("accounting"),"snapshot_kpis",company=self.company,
                customer=customer["name"],period_start=self.month,period_end=get_datetime(add_months(self.month,1)))
            self.example("customer_finance",snapshot=snap["name"],customer=customer["name"])
        for i,site in enumerate(self.sites[:4]):
            self.step(f"snapshot-site-{i}",self.user("accounting"),"snapshot_kpis",**self.scope(site),
                period_start=self.month,period_end=get_datetime(add_months(self.month,1)))
        for week in range(4):
            end=self.now.replace(hour=0,minute=0,second=0,microsecond=0)-timedelta(days=7*week)
            self.step(f"snapshot-week-{week}",self.user("accounting"),"snapshot_kpis",company=self.company,
                period_start=end-timedelta(days=7),period_end=end)
        self.checkpoint("snapshots-ready")

    def report(self):
        from smart_helpdesk.schema import SCHEMAS
        counts={dt:frappe.db.count(dt,{"company":self.company}) for dt in SCHEMAS}
        native={dt:frappe.db.count(dt,{"company":self.company}) for dt in ["Sales Invoice","Payment Entry","Stock Entry","GL Entry"]}
        invoice_states={str(s):frappe.db.count("Sales Invoice",{"company":self.company,"docstatus":s}) for s in (0,1,2)}
        report={"dataset":DATASET,"generator_version":GENERATOR_VERSION,"site":frappe.local.site,"anchor":str(self.now),"company":self.company,
            "profile":self.profile,"synthetic":True,"success":True,"counts":counts,"native_counts":native,
            "invoice_states":invoice_states,"scenarios":dict(Counter(c['scenario'] for c in self.cases)),
            "examples":self.examples,"periods":self.periods,"command_receipts":sorted(set(self.receipts)),
            "login_file":str(self.password_path),"users":list(self.passwords),
            "notes":["Native timestamps of import/approval/recording remain real; no audit timestamps are rewritten.",
                "All names, measurements, prices and acceptance texts are synthetic.",
                "VND untaxed demo profile; not a statement of real tax or operating policy.",
                "PM/Finding work is independent of the request cohort used by financial KPI."]}
        path=self.folder/"operations_demo_v2.json"
        path.write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str),encoding="utf-8");path.chmod(0o600)
        return report


def seed(profile="full", company=COMPANY):
    _guard()
    if profile not in ("full","test") or profile=="test" and not frappe.local.site.startswith("shd-test."):
        frappe.throw("Only full demo is allowed on the main site; test profile requires a dedicated test site")
    parameters=dict(PROFILE) if profile=="full" else {"customers":2,"sites":4,"equipment":12,"technicians":12,
        "requests":48,"pm_occurrences":24,"history_months":3}
    with frappe.cache.lock("operations-demo-v2-seed",timeout=7200,blocking_timeout=0):
        demo=Demo(parameters,company)
        try:
            demo.native_masters();demo.provision();demo.build_cases();demo.build_pm();demo.snapshots()
            demo.checkpoint("completed")
            result=demo.report()
        except Exception:
            frappe.db.rollback()
            raise
        finally:
            frappe.set_user("Administrator")
    frappe.clear_cache()
    return {k:v for k,v in result.items() if k not in ("command_receipts","users")}


def validate():
    """Read-only acceptance of the freshly seeded economy, with independent source checks."""
    _guard()
    report=json.loads(Path(frappe.get_site_path("private","files","operations_demo_v2.json")).read_text(encoding="utf-8"))
    company,p=report["company"],report["profile"]
    checks={}
    for dt,key in [("SHD Site","sites"),("SHD Equipment","equipment"),("SHD Technician","technicians"),
                   ("SHD Request","requests"),("SHD PM Occurrence","pm_occurrences")]:
        checks["count_"+key]=frappe.db.count(dt,{"company":company})==p[key]
    checks["ten_linked_customers_or_test_profile"]=len(set(frappe.get_all("SHD Site",filters={"company":company},pluck="customer")))==p["customers"]
    checks["all_five_request_workflow_stages_present"]=all(frappe.db.exists("SHD Request",{"company":company,"status":s}) for s in ("Received","Ready","Active","Restored","Accepted","Closed"))
    checks["assigned_and_in_progress_jobs_present"]=all(frappe.db.exists("SHD Work Order",{"company":company,"status":s}) for s in ("Planned","Assigned","In progress","Technically complete","Customer accepted"))
    checks["waiting_material_and_customer"]=frappe.db.count("SHD Wait Interval",{"company":company,"status":"Waiting"})>=2
    hours=frappe.get_all("SHD Time Log",filters={"company":company},fields=["hours","work_kind"],limit_page_length=0)
    checks["varied_labor_travel_waiting_hours"]=len({r.hours for r in hours if r.work_kind=="Labor"})>=4 and {"Labor","Travel","Waiting"}<={r.work_kind for r in hours}
    open_dates=frappe.get_all("SHD Request",filters={"company":company,"status":["not in",["Closed","Cancelled"]]},pluck="received_at",limit_page_length=0)
    checks["open_queue_spans_realistic_multiple_days"]=len({getdate(t) for t in open_dates})>=7
    checks["draft_plan_and_live_pm_present"]=bool(report["examples"].get("pm_draft_plan") and report["examples"].get("pm_in_progress"))
    checks["findings_open_monitoring_and_repair"]=all(frappe.db.exists("SHD Finding",{"company":company,"status":s}) for s in ("Open","Monitoring","Repair pending"))
    checks["postponed_pm_keeps_original_due"]=bool(frappe.db.count("SHD PM Occurrence",{"company":company,"due_adjusted":["is","set"]}))
    overlaps=frappe.db.sql("""SELECT a.name,b.name FROM `tabSHD Work Order` a JOIN `tabSHD Work Order` b
        ON a.technician=b.technician AND a.name<b.name AND a.scheduled_start<b.scheduled_end AND b.scheduled_start<a.scheduled_end
        WHERE a.company=%s AND b.company=%s AND a.status NOT IN ('Closed','Cancelled') AND b.status NOT IN ('Closed','Cancelled') LIMIT 1""",(company,company))
    checks["no_technician_double_booking"]=not overlaps
    invoices=frappe.get_all("Sales Invoice",filters={"company":company,"custom_shd_work_order":["is","set"]},
        fields=["name","docstatus","grand_total","net_total","outstanding_amount","update_stock","custom_shd_work_order"],limit_page_length=0)
    checks["native_draft_submitted_and_cancelled_invoices"]=all(any(i.docstatus==s for i in invoices) for s in (0,1,2))
    checks["invoices_never_issue_stock_twice"]=all(not i.update_stock for i in invoices)
    checks["native_paid_partial_unpaid"]=all(any(i.docstatus==1 and fn(Decimal(str(i.outstanding_amount)),Decimal(str(i.grand_total))) for i in invoices) for fn in
        (lambda o,t:o==0,lambda o,t:0<o<t,lambda o,t:o==t))
    payments=frappe.db.sql("""SELECT r.reference_name,SUM(r.allocated_amount) amount FROM `tabPayment Entry Reference` r
        JOIN `tabPayment Entry` p ON p.name=r.parent WHERE p.company=%s AND p.docstatus=1
        AND r.reference_doctype='Sales Invoice' GROUP BY r.reference_name""",company,as_dict=True)
    allocations={x.reference_name:Decimal(str(x.amount)) for x in payments}
    checks["payment_refs_reconcile_to_outstanding"]=all(Decimal(str(i.grand_total))-allocations.get(i.name,Decimal(0))==Decimal(str(i.outstanding_amount)) for i in invoices if i.docstatus==1)
    imbalance=frappe.db.sql("""SELECT voucher_type,voucher_no FROM `tabGL Entry` WHERE company=%s
        GROUP BY voucher_type,voucher_no HAVING ABS(SUM(debit)-SUM(credit))>0.001 LIMIT 1""",company)
    checks["native_gl_balanced"]=not imbalance
    bins=frappe.db.sql("""SELECT b.item_code,b.warehouse,b.actual_qty,COALESCE(SUM(s.actual_qty),0) ledger_qty
        FROM tabBin b LEFT JOIN `tabStock Ledger Entry` s ON s.item_code=b.item_code AND s.warehouse=b.warehouse AND s.is_cancelled=0
        JOIN tabWarehouse w ON w.name=b.warehouse WHERE w.company=%s GROUP BY b.name""",company,as_dict=True)
    checks["native_stock_ledgers_match_bins"]=all(abs(Decimal(str(b.actual_qty))-Decimal(str(b.ledger_qty)))<Decimal('0.0001') for b in bins)
    immutable=[]
    for period in report["periods"]:
        old=frappe.db.get_value("SHD KPI Snapshot",period["v1"],["metrics","as_of"],as_dict=True)
        if period.get("v1_metrics_sha256"):
            immutable.append(digest(data(old.metrics))==period["v1_metrics_sha256"] and str(old.as_of)==period["v1_as_of"])
    checks["v1_snapshots_unchanged_after_v2"]=bool(immutable) and all(immutable)
    latest=report["periods"][-1]
    snap=frappe.get_doc("SHD KPI Snapshot",latest["v2"])
    metrics=data(snap.metrics)
    start,end,cut=get_datetime(snap.period_start),get_datetime(snap.period_end),get_datetime(snap.as_of)
    requests=frappe.get_all("SHD Request",filters={"company":company,"received_at":["between",[start,end]]},
        fields=["name","received_at","status","incident","response_due","restoration_due","acknowledged_at","restored_at"],limit_page_length=0)
    requests=[r for r in requests if start<=get_datetime(r.received_at)<end and r.status not in ("Cancelled","Duplicate","Rejected")]
    for metric,due,done in [("response_sla","response_due","acknowledged_at"),("restoration_sla","restoration_due","restored_at")]:
        eligible=[r for r in requests if r.get(due) and (get_datetime(r[due])<=cut or r.get(done) and get_datetime(r[done])<=cut)]
        met=sum(bool(r.get(done) and get_datetime(r[done])<=get_datetime(r[due])) for r in eligible)
        checks[metric+"_independent_sources"]=metrics[metric]["denominator"]==len(eligible) and metrics[metric]["numerator"]==met
    due_pm=frappe.get_all("SHD PM Occurrence",filters={"company":company},fields=["due_original","completed_at"],limit_page_length=0)
    due_pm=[r for r in due_pm if start.date()<=getdate(r.due_original)<end.date()]
    checks["pm_kpi_uses_original_due"]=metrics["pm_original"]["denominator"]==len(due_pm) and metrics["pm_original"]["numerator"]==sum(bool(r.completed_at and getdate(r.completed_at)<=getdate(r.due_original)) for r in due_pm)
    request_ids={r.name for r in requests};incident_ids={r.incident for r in requests if r.incident}
    sources=frappe.get_all("SHD Work Source",filters={"company":company},fields=["name","request","incident"],limit_page_length=0)
    source_ids=[s.name for s in sources if s.request in request_ids or s.incident in incident_ids]
    orders=set(frappe.get_all("SHD Work Order",filters={"company":company,"source":["in",source_ids]},pluck="name",limit_page_length=0))
    revenue=sum((Decimal(str(i.net_total)) for i in invoices if i.docstatus==1 and i.custom_shd_work_order in orders),Decimal(0))
    finance=metrics["service_cohort_finance"]
    checks["cohort_revenue_equals_submitted_native_invoices"]=Decimal(finance["submitted_net_revenue"])==revenue
    logs=frappe.get_all("SHD Time Log",filters={"work_order":["in",list(orders)]},fields=["hours","cost_rate","details"],limit_page_length=0)
    known=[r for r in logs if (data(r.details) or {}).get("cost_basis")]
    labor=sum((Decimal(str(r.hours))*Decimal(str(r.cost_rate)) for r in known),Decimal(0))
    checks["cohort_labor_cost_equals_confirmed_time_sources"]=Decimal(finance["known_labor_cost"])==labor and finance["missing_labor_valuations"]==len(logs)-len(known)
    checks["cohort_contains_revenue_and_quality_exceptions"]=revenue>0 and bool(report["examples"].get("unpriced"))
    from smart_helpdesk.presentation import labels
    contact=frappe.db.get_value("SHD Contact Authority",{"company":company,"authority":"Accept"},"user")
    own_site=frappe.db.get_value("SHD Contact Authority",{"company":company,"user":contact},"site")
    own=frappe.db.get_value("SHD Request",{"company":company,"site":own_site})
    other=frappe.db.get_value("SHD Request",{"company":company,"customer":["!=",frappe.db.get_value("SHD Site",own_site,"customer")]})
    frappe.set_user(contact)
    try:
        names=labels([{"doctype":"SHD Request","name":own},{"doctype":"SHD Request","name":other}])["records"]
        checks["customer_read_scope_isolated"]=names[f"SHD Request:{own}"] is not None and names[f"SHD Request:{other}"] is None
    finally:
        frappe.set_user("Administrator")
    return {"dataset":DATASET,"site":frappe.local.site,"success":all(checks.values()),"checks":checks,
        "finance_reconciliation":{"period_start":str(start),"period_end":str(end),"native_net_revenue":str(revenue),
            "confirmed_labor_cost":str(labor),"invoice_count":len(invoices),"payment_count":len(payments)},
        "note":"Fresh baseline acceptance; after manual demos use source-aware checks rather than resetting changed records."}


def verify_rerun():
    """Native regression: replay seed receipts, compare every business/native row and credential."""
    _guard()
    if not frappe.local.site.startswith("shd-test."):
        raise RuntimeError("Rerun acceptance is restricted to a synthetic staging site")
    from smart_helpdesk.schema import SCHEMAS
    report=json.loads(Path(frappe.get_site_path("private","files","operations_demo_v2.json")).read_text(encoding="utf-8"))
    native=["Customer","Supplier","Item","Item Price","Sales Invoice","Sales Invoice Item","Payment Entry",
        "Payment Entry Reference","Stock Entry","Stock Entry Detail","Stock Ledger Entry","GL Entry","Bin","File","Comment"]
    def facts():
        return {dt:digest(frappe.get_all(dt,fields=["*"],order_by="name",limit_page_length=0)) for dt in list(SCHEMAS)+native}
    before=facts()
    auth=digest(frappe.db.sql("SELECT * FROM __Auth ORDER BY doctype,name,fieldname",as_dict=True))
    seed(profile="full" if report["profile"]==PROFILE else "test",company=report["company"])
    after=facts()
    checks={"all_business_and_native_rows_unchanged":before==after,
        "passwords_and_api_credentials_unchanged":auth==digest(frappe.db.sql("SELECT * FROM __Auth ORDER BY doctype,name,fieldname",as_dict=True))}
    return {"site":frappe.local.site,"success":all(checks.values()),"checks":checks,
        "changed_tables":[dt for dt in before if before[dt]!=after[dt]],"table_count":len(before)}
