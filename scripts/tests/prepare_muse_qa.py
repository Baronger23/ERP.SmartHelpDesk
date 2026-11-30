"""Create a fresh, named browser test pack without resetting the shared test site."""
import argparse
from datetime import timedelta
from decimal import Decimal
import json
from pathlib import Path
import secrets

import frappe
from frappe.utils import now_datetime
from frappe.utils.password import update_password


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--password-file", type=Path, required=True)
    args = parser.parse_args()
    if not args.site.startswith("shd-test."):
        parser.error("Dedicated shd-test.* site required")
    target = args.output / "scenario-inputs.json"
    if target.exists():
        parser.error("Reuse the existing inputs or choose a new run directory; do not overwrite a QA session")
    args.output.mkdir(parents=True, exist_ok=True)
    if not args.password_file.exists():
        args.password_file.write_text(secrets.token_urlsafe(24), encoding="utf-8")
        args.password_file.chmod(0o600)
    password = args.password_file.read_text().strip()
    frappe.init(site=args.site, sites_path=".")
    frappe.connect()
    frappe.set_user("Administrator")
    try:
        from smart_helpdesk.tests import acceptance as a
        from smart_helpdesk.tests.integration import call
        from smart_helpdesk.inventory import held
        from frappe.utils.file_manager import save_file
        now = now_datetime()
        past, future = now - timedelta(hours=4), now + timedelta(days=2)
        a.setup_dataset(now, past, future)
        key = frappe.generate_hash(length=8)
        scoped = {"company": a.COMPANY, "customer": a.CUSTOMER_A, "site": a.SITE_A}
        users = {"keeper": a.KEEPER, "purchasing": a.PURCHASING, "accounting": a.ACCOUNTING,
                 "manager": a.MANAGER, "dispatcher": a.DISPATCH}
        for label, customer, site in (("tech_a", a.CUSTOMER_A, a.SITE_A), ("tech_b", a.CUSTOMER_B, a.SITE_B)):
            user = "muse-" + label.replace("_", "-") + "-" + key + "@example.invalid"
            frappe.get_doc({"doctype": "User", "email": user, "first_name": label,
                "send_welcome_email": 0, "roles": [{"role": "AIS Field Technician"}, {"role": "Stock User"}]}).insert()
            users[label] = user
            for resource in ("Service", "Inventory", "Knowledge"):
                call("register", record_type="SHD Access Grant", values={"company": a.COMPANY,
                    "customer": customer, "site": site, "user": user, "resource_type": resource, "actions": "read,operate"})
        call("register", record_type="SHD Technician", values={"company": a.COMPANY, "user": users["tech_a"],
            "skills": ["compressor"], "available_from": past - timedelta(days=1), "available_until": future})
        for user in [*users.values(), a.TECH]:
            update_password(user, password, logout_all_sessions=True)

        def order(subject):
            req = a.call_as(a.DISPATCH, "receive_request", **scoped, equipment=a.EQUIPMENT_A,
                subject="Muse QA " + key + " / " + subject, reported_at=str(past), received_at=str(past))
            a.call_as(a.DISPATCH, "triage", request=req["name"], priority="Medium", reason="Synthetic QA fixture",
                      owner=a.DISPATCH, agreement=a._agreement_id())
            incident = frappe.db.get_value("SHD Request", req["name"], "incident")
            return a.call_as(a.DISPATCH, "create_work_order", origin_kind="INCIDENT", origin=incident,
                             scope_text="Muse QA " + subject)["name"]

        def warehouse(label):
            return frappe.get_doc({"doctype": "Warehouse", "company": a.COMPANY,
                                   "warehouse_name": "Muse " + key + " " + label}).insert().name

        def opening(item, wh, qty):
            doc = frappe.get_doc({"doctype": "Stock Entry", "company": a.COMPANY, "stock_entry_type": "Material Receipt",
                "items": [{"item_code": item, "t_warehouse": wh, "qty": qty, "basic_rate": 100}]}).insert()
            doc.submit()

        # Existing role flow creates a billable accepted WO and a fresh draft.
        available = Decimal(str(frappe.db.get_value("Bin", {"item_code": a.PART, "warehouse": a.WAREHOUSE}, "actual_qty") or 0)) - held(a.PART, a.WAREHOUSE)
        if available < 1:
            opening(a.PART, a.WAREHOUSE, 3)
        finance = a.flow_one(now, past, future)
        if not finance["success"]:
            raise RuntimeError("Finance browser fixture did not reconcile")
        frappe.set_user("Administrator")

        stores, van, count_wh = warehouse("Stores"), warehouse("Van"), warehouse("Count")
        opening(a.PART, stores, 3)
        opening(a.PART, count_wh, 2)
        material_wo = order("custody")
        a.call_as(a.DISPATCH, "declare_materials", work_order_id=material_wo,
            requirements=[{"item": a.PART, "warehouse": stores, "quantity": "2"}])
        root = a.call_as(a.KEEPER, "reserve", work_order_id=material_wo, item=a.PART, warehouse=stores,
                         quantity="2", expires_at=str(future))["name"]
        moved = a.call_as(a.KEEPER, "transfer_reserved", reservation=root, target_warehouse=van, quantity="2")
        a.call_as(a.DISPATCH, "assign", work_order_id=material_wo, technician=users["tech_a"],
                  starts_at=str(now - timedelta(minutes=5)), ends_at=str(now + timedelta(hours=1)), required_skill="compressor")
        expired_wo = order("expired hold")
        expired = a.call_as(a.KEEPER, "reserve", work_order_id=expired_wo, item=a.PART, warehouse=stores,
                           quantity="1", expires_at=str(future))["name"]
        frappe.db.set_value("SHD Reservation", expired, "expires_at", now - timedelta(hours=1))
        count_wo = order("stock count")
        count_hold = a.call_as(a.KEEPER, "reserve", work_order_id=count_wo, item=a.PART, warehouse=count_wh,
                              quantity="2", expires_at=str(future))["name"]

        demand_wo = order("rejected receipt and replacement")
        opening(a.SPARE, stores, 1)
        demand = a.call_as(a.PURCHASING, "create_demand", work_order_id=demand_wo, item=a.SPARE,
                           warehouse=stores, quantity="5", needed_at=str(future.date()))["name"]
        a.call_as(a.PURCHASING, "requisition", demand=demand)
        purchase = a.call_as(a.PURCHASING, "prepare_purchase_order", demand=demand, supplier="ACC Supplier",
                             rate="100", delivery_date=str(future.date()))
        a.call_as(a.MANAGER, "approve_purchase_order", demand=demand, binding_hash=purchase["binding_hash"], reason="Synthetic QA source approval")
        receipt = a.call_as(a.KEEPER, "receive_purchase", demand=demand, accepted_quantity="3", rejected_quantity="1",
                            rejected_warehouse=a.QUARANTINE)

        knowledge = {}
        for label, status, start, end, customer, site in (
            ("published_a", "Published", past, future, a.CUSTOMER_A, a.SITE_A),
            ("draft_a", "Draft", past, future, a.CUSTOMER_A, a.SITE_A),
            ("revoked_a", "Revoked", past, future, a.CUSTOMER_A, a.SITE_A),
            ("expired_a", "Published", past - timedelta(days=2), past, a.CUSTOMER_A, a.SITE_A),
            ("future_a", "Published", future, future + timedelta(days=1), a.CUSTOMER_A, a.SITE_A),
            ("published_b", "Published", past, future, a.CUSTOMER_B, a.SITE_B),
        ):
            name = a.call_as("Administrator", "register", record_type="SHD Knowledge", values={"company": a.COMPANY,
                "customer": customer, "site": site, "model": "ACC-R1", "title": "Muse QA " + key + " " + label,
                "document_version": "qa-" + key, "source_reference": "synthetic:muse:" + key + ":" + label,
                "content": "Synthetic QA observation only; not manufacturer operating guidance.",
                "effective_from": str(start), "effective_until": str(end)})["name"]
            if status != "Draft":
                a.call_as(a.MANAGER, "activate", record_type="SHD Knowledge", name=name)
            if status == "Revoked":
                a.call_as(a.MANAGER, "revoke", record_type="SHD Knowledge", name=name, reason="Synthetic withdrawal")
            knowledge[label] = name
        frappe.set_user("Administrator")
        attachment = save_file("muse-private-" + key + ".txt", ("Synthetic private QA evidence " + key).encode(),
                               "SHD Knowledge", knowledge["published_a"], is_private=1)
        frappe.db.set_single_value("System Settings", "setup_complete", 1)
        frappe.clear_cache()
        frappe.db.commit()
        report = {"site": args.site, "fixture_key": key, "created_at": str(now), "valid_until": str(future),
            "users": users, "password_file": str(args.password_file), "company": a.COMPANY,
            "scope_a": scoped, "model": "ACC-R1", "catalog_title_filter": "Muse QA " + key,
            "materials": {"work_order": material_wo, "item": a.PART, "stores": stores, "van": van,
                "reservation_on_van": moved["name"], "expired_hold": expired, "expired_work_order": expired_wo},
            "count": {"work_order": count_wo, "warehouse": count_wh, "item": a.PART, "actual_qty": 2, "hold": count_hold},
            "purchasing": {"work_order": demand_wo, "demand": demand, "purchase_order": purchase["purchase_order"],
                "purchase_receipt": receipt["purchase_receipt"], "item": a.SPARE, "warehouse": stores,
                "supplier": "ACC Supplier", "rejected_warehouse": a.QUARANTINE, "expected_allocated_qty": 4, "expected_shortage_qty": 1},
            "finance": finance["documents"], "knowledge": knowledge,
            "private_file": {"name": attachment.name, "url": attachment.file_url},
            "limitations": ["Customer approval and acceptance in finance fixture were seeded through the API; portal browser acceptance is separate."]}
        args.output.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (args.output / "count-evidence.txt").write_text(
            "Synthetic Muse QA stock-count evidence. Fixture " + key +
            ". Simulated counted quantity 1 versus book quantity 2; not a physical count of real inventory.\n", encoding="utf-8")
        print(json.dumps({"scope": "muse_browser_fixture", "success": True, "inputs": str(target), "fixture_key": key}))
    finally:
        frappe.destroy()


if __name__ == "__main__":
    main()
