"""Independent MariaDB connections and injected rollback after native stock submit."""
from concurrent.futures import ThreadPoolExecutor
import json
import threading
from datetime import timedelta
from unittest.mock import patch

import frappe

from smart_helpdesk.tests.integration import BusinessIntegration, call


def setup_case():
    case = BusinessIntegration()
    case.setUp()
    case.tech = "race-tech-" + case.site + "@example.invalid"
    frappe.get_doc({"doctype": "User", "email": case.tech, "first_name": "Race technician",
        "send_welcome_email": 0, "roles": [{"role": "AIS Field Technician"}]}).insert()
    call("register", record_type="SHD Technician", values={"company": case.company, "user": case.tech,
        "skills": ["compressor"], "available_from": case.past - timedelta(days=365),
        "available_until": case.future + timedelta(days=365)})
    case.warehouse = frappe.get_doc({"doctype": "Warehouse", "warehouse_name": "Race " + case.site,
                                     "company": case.company}).insert().name
    stock = frappe.get_doc({"doctype": "Stock Entry", "company": case.company, "stock_entry_type": "Material Receipt",
        "items": [{"item_code": case.part, "qty": 2, "basic_rate": 100, "t_warehouse": case.warehouse}]}).insert()
    stock.submit()
    return case


def race(actions):
    site, sites_path = frappe.local.site, frappe.local.sites_path
    barrier = threading.Barrier(2)
    def worker(index):
        frappe.init(site=site, sites_path=sites_path)
        frappe.connect()
        frappe.set_user("Administrator")
        try:
            barrier.wait(timeout=20)
            value = actions[index]()
            frappe.db.commit()
            return {"actor": index, "outcome": "Applied", "result": value}
        except Exception as error:
            frappe.db.rollback()
            return {"actor": index, "outcome": "Rejected", "reason": type(error).__name__ + ": " + str(error)}
        finally:
            frappe.destroy()
    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(worker, range(2)))
    frappe.db.rollback()  # Observe the committed outcomes, not the setup snapshot.
    return outcomes


def run():
    if not frappe.local.site.startswith("shd-test."):
        raise RuntimeError("Dedicated test site required")
    frappe.set_user("Administrator")
    BusinessIntegration.setUpClass()
    checks = []

    case = setup_case()
    wo = case.work()
    root = call("reserve", work_order_id=wo.name, item=case.part, warehouse=case.warehouse,
                quantity="2", expires_at=str(case.future))["name"]
    van = frappe.get_doc({"doctype": "Warehouse", "warehouse_name": "Race Van " + case.site, "company": case.company}).insert().name
    custody = call("transfer_reserved", reservation=root, target_warehouse=van, quantity="2")
    visit = case.visit(wo)
    frappe.db.commit()
    outcomes = race([
        lambda: call("consume", reservation=custody["name"], visit=visit, quantity="1"),
        lambda: call("return_unused_material", reservation=custody["name"], expected_revision=custody["revision"],
                     target_warehouse=case.warehouse, quantity="2", reason="Synthetic race return"),
    ])
    uses = frappe.get_all("SHD Material Use", filters={"work_order": wo.name}, pluck="quantity")
    returns = frappe.get_all("SHD Material Return", filters={"work_order": wo.name}, pluck="quantity")
    actual = frappe.db.get_value("Bin", {"item_code": case.part, "warehouse": van}, "actual_qty")
    checks.append({"test_id": "T14", "case": "consume_vs_return", "outcomes": outcomes,
        "success": sum(o["outcome"] == "Applied" for o in outcomes) == 1 and actual == 2 - sum(uses) - sum(returns)
                   and sum(uses) + sum(returns) <= 2})

    case = setup_case()
    wo = case.work()
    hold = call("reserve", work_order_id=wo.name, item=case.part, warehouse=case.warehouse,
                quantity="2", expires_at=str(case.future))["name"]
    demand = call("create_demand", work_order_id=wo.name, item=case.part, warehouse=case.warehouse,
                  quantity="2", needed_at=str(case.future.date()))
    frappe.db.commit()
    payload = dict(demand=demand["name"], expected_revision=demand["revision"], reservation=hold,
                   quantity="2", reason="Synthetic race allocation")
    outcomes = race([lambda: call("allocate_demand_supply", **payload), lambda: call("allocate_demand_supply", **payload)])
    allocations = frappe.get_all("SHD Supply Allocation", filters={"demand": demand["name"]}, pluck="allocated_qty")
    checks.append({"test_id": "T18", "case": "allocate_same_custody", "outcomes": outcomes,
        "success": sum(o["outcome"] == "Applied" for o in outcomes) == 1 and len(allocations) == 1 and sum(allocations) == 2})

    case = setup_case()
    from smart_helpdesk.tests.finance_delivery import FinanceDelivery
    helper = FinanceDelivery()
    helper.case = case
    wo, invoice, charge = helper.invoice()
    invoice_name, modified = invoice.name, str(invoice.modified)
    frappe.db.commit()
    def submit():
        doc = frappe.get_doc("Sales Invoice", invoice_name)
        doc.submit()
        return {"name": doc.name, "docstatus": doc.docstatus}
    outcomes = race([submit, lambda: call("abandon_draft_invoice", invoice=invoice_name,
        expected_modified=modified, reason="Synthetic submit/abandon race")])
    doc = frappe.get_doc("Sales Invoice", invoice_name)
    allocated = frappe.db.get_value("SHD Charge", charge, "sales_invoice")
    gl = frappe.db.count("GL Entry", {"voucher_type": "Sales Invoice", "voucher_no": invoice_name, "is_cancelled": 0})
    consistent = (doc.docstatus == 1 and not doc.custom_shd_abandoned and allocated == invoice_name and gl > 0) or (
        doc.docstatus == 0 and doc.custom_shd_abandoned and not allocated and gl == 0)
    checks.append({"test_id": "T33", "case": "submit_vs_abandon", "outcomes": outcomes,
                   "success": sum(o["outcome"] == "Applied" for o in outcomes) == 1 and consistent})

    case = setup_case()
    wo = case.work()
    visit = case.visit(wo)
    hold = call("reserve", work_order_id=wo.name, item=case.part, warehouse=case.warehouse,
                quantity="1", expires_at=str(case.future))["name"]
    before = frappe.db.count("Stock Entry", {"custom_shd_work_order": wo.name})
    from smart_helpdesk import inventory
    original = inventory.create
    def fail_after_stock(doctype, *args, **kwargs):
        if doctype == "SHD Material Use":
            raise RuntimeError("Injected failure after native submit")
        return original(doctype, *args, **kwargs)
    payload = dict(reservation=hold, visit=visit, quantity="1")
    failed = False
    with patch("smart_helpdesk.inventory.create", side_effect=fail_after_stock):
        try:
            call("consume", key="fault-consume-" + wo.name, **payload)
        except RuntimeError as error:
            failed = "Injected failure" in str(error)
    rolled_back = (frappe.db.count("Stock Entry", {"custom_shd_work_order": wo.name}) == before and
        frappe.db.get_value("SHD Reservation", hold, "remaining_qty") == 1 and
        frappe.db.get_value("Bin", {"item_code": case.part, "warehouse": case.warehouse}, "actual_qty") == 2)
    result = call("consume", key="fault-consume-" + wo.name, **payload)
    replay = call("consume", key="fault-consume-" + wo.name, **payload)
    checks.append({"test_id": "T14", "case": "fault_after_native_submit_then_retry",
        "success": failed and rolled_back and result == replay and
            frappe.db.count("Stock Entry", {"custom_shd_work_order": wo.name}) == before + 1})
    frappe.db.commit()
    report = {"scope": "delivery_mariadb_concurrency", "checks": checks, "success": all(c["success"] for c in checks)}
    print(json.dumps(report))
    if not report["success"]:
        raise RuntimeError("Delivery concurrency invariant failed")
    return report
