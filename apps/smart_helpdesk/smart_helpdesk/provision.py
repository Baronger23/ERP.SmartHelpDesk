"""Explicit, repeatable staging configuration. Invoked by bench execute."""
import json
from decimal import Decimal
from pathlib import Path

import frappe
from frappe.utils import get_datetime, getdate, now_datetime

from smart_helpdesk.api import execute
from smart_helpdesk.core import data


def _native(doctype, name, values):
    if not frappe.db.exists(doctype, name):
        frappe.get_doc({"doctype": doctype, **values}).insert()
    return name


def _master(doctype, lookup, values):
    existing = frappe.db.get_value(doctype, lookup)
    if existing:
        doc = frappe.get_doc(doctype, existing)
        for key, value in values.items():
            fieldtype = doc.meta.get_field(key).fieldtype
            current = data(doc.get(key)) if fieldtype == "JSON" else doc.get(key)
            if fieldtype == "Datetime":
                current, value = get_datetime(current), get_datetime(value)
            elif fieldtype == "Date":
                current, value = getdate(current), getdate(value)
            elif fieldtype in ("Int", "Float", "Currency"):
                current, value = Decimal(str(current)), Decimal(str(value))
            if current != value:
                frappe.throw(f"Configuration differs from existing {doctype} {existing} ({key}); review a new version")
        return existing
    return execute("register", {"record_type": doctype, "values": values}, frappe.generate_hash(length=24))["name"]


def apply_config(path):
    """Apply a reviewed file on the selected Bench site without importing test fixtures."""
    if frappe.session.user != "Administrator":
        frappe.throw("Administrator required", frappe.PermissionError)
    config = json.loads(Path(path).expanduser().read_text(encoding="utf-8-sig"))
    required = {"company", "abbr", "country", "currency", "customers", "users", "policy", "valid_from", "valid_until"}
    if not required <= set(config) or set(config) - required - {"masters", "services", "technicians"}:
        frappe.throw("Unexpected deployment configuration fields")
    if not frappe.db.exists("Warehouse Type", "Transit"):
        from erpnext.setup.setup_wizard.operations.install_fixtures import install
        install(config["country"])
    company = _native("Company", config["company"], {"company_name": config["company"], "abbr": config["abbr"],
        "country": config["country"], "default_currency": config["currency"]})
    if frappe.db.get_value("Company", company, "default_currency") != config["currency"]:
        frappe.throw("Company currency differs from deployment configuration")
    year = now_datetime().year
    _native("Fiscal Year", str(year), {"year": str(year), "year_start_date": f"{year}-01-01", "year_end_date": f"{year}-12-31"})
    for name in config.get("masters", {}).get("warehouses", []):
        _native("Warehouse", name + " - " + config["abbr"], {"warehouse_name": name, "company": company})
    for item in config.get("masters", {}).get("items", []):
        _native("Item", item["code"], {"item_code": item["code"], "item_name": item["name"], "item_group": "Products",
            "stock_uom": item["uom"], "is_stock_item": 1})
    for supplier in config.get("masters", {}).get("suppliers", []):
        _native("Supplier", supplier, {"supplier_name": supplier, "supplier_type": "Company",
            "supplier_group": "All Supplier Groups", "default_currency": config["currency"]})
    for price_list in config.get("masters", {}).get("price_lists", []):
        _native("Price List", price_list["name"], {"price_list_name": price_list["name"], "enabled": 1,
            "buying": price_list["buying"], "selling": price_list["selling"], "currency": config["currency"]})
        for item in price_list["items"]:
            if not frappe.db.exists("Item Price", {"item_code": item["item"], "price_list": price_list["name"]}):
                frappe.get_doc({"doctype": "Item Price", "item_code": item["item"], "price_list": price_list["name"],
                    "price_list_rate": item["rate"], "currency": config["currency"]}).insert()
    mapping = {}
    for customer in config["customers"]:
        name = _native("Customer", customer["name"], {"customer_name": customer["name"], "customer_type": "Company",
            "customer_group": "Commercial", "territory": "All Territories"})
        scoped = {"company": company, "customer": name}
        site = _master("SHD Site", {**scoped, "title": customer["site"]}, {**scoped, "title": customer["site"]})
        scoped["site"] = site
        equipment = _master("SHD Equipment", {"equipment_code": customer["equipment_code"]}, {
            **scoped, "equipment_code": customer["equipment_code"], "model": customer["model"], "serial_number": customer["serial"]})
        agreement = _master("SHD Agreement", {**scoped, "title": customer["agreement"]}, {**scoped,
            "equipment": equipment, "title": customer["agreement"], "valid_from": config["valid_from"],
            "valid_until": config["valid_until"], "service_type": "Repair", "policy": config["policy"]})
        if frappe.db.get_value("SHD Agreement", agreement, "status") == "Draft":
            execute("activate", {"record_type": "SHD Agreement", "name": agreement}, frappe.generate_hash(length=24))
        mapping[name] = {"site": site, "equipment": equipment, "agreement": agreement}
    for user in config["users"]:
        account = _native("User", user["email"], {"email": user["email"], "first_name": user["first_name"],
            "user_type": user.get("user_type", "System User"), "send_welcome_email": 0,
            "roles": [{"role": role} for role in user["roles"]]})
        current_roles = set(frappe.get_roles(account))
        if not set(user["roles"]).issubset(current_roles):
            frappe.throw("Existing user roles differ; review user provisioning explicitly")
        for grant in user["grants"]:
            customer = grant["customer"]
            values = {"company": company, "customer": customer, "site": mapping[customer]["site"],
                "user": account, "resource_type": grant["resource_type"], "actions": grant["actions"]}
            _master("SHD Access Grant", {**values, "status": "Active"}, values)
        for right in user.get("authorities", []):
            customer = right["customer"]
            values = {"company": company, "customer": customer, "site": mapping[customer]["site"], "user": account,
                "authority": right["authority"], "amount_limit": right["amount_limit"],
                "valid_from": config["valid_from"], "valid_until": config["valid_until"]}
            _master("SHD Contact Authority", {"user": account, "site": values["site"], "authority": values["authority"]}, values)
    for technician in config.get("technicians", []):
        _master("SHD Technician", {"user": technician["user"], "company": company}, {"company": company,
            "user": technician["user"], "skills": technician["skills"],
            "available_from": config["valid_from"], "available_until": config["valid_until"]})
    for setting, value in config.get("services", {}).items():
        if setting not in {"shd_scheduler_user", "shd_report_user", "shd_report_lookback_days"}:
            frappe.throw("Unsupported service setting")
        if setting.endswith("_user") and (value in ("Administrator", "Guest") or not frappe.db.exists("User", {"name": value, "enabled": 1})):
            frappe.throw("Enabled named service user required")
        if setting == "shd_report_lookback_days" and not 1 <= int(value) <= 31:
            frappe.throw("Report lookback must be between 1 and 31")
    # Site configuration is written only after all database records validate.
    frappe.db.commit()
    from frappe.installer import update_site_config
    for setting, value in config.get("services", {}).items():
        update_site_config(setting, value)
    return {"company": company, "customers": mapping}
