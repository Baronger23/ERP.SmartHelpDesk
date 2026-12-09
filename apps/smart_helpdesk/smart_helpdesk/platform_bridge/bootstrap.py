"""Executor-only, repeatable onboarding without customer or transaction fixtures."""
import hashlib
import json
from datetime import datetime, timezone

import frappe
from smart_helpdesk.provision import _native


def apply(profile, synthetic_credentials=None):
    if frappe.session.user != "Administrator":
        frappe.throw("Administrator required for site bootstrap", frappe.PermissionError)
    required = {"tenant_id", "generation", "profile", "company", "owner_email", "site_key"}
    if not isinstance(profile, dict) or set(profile) != required or profile["profile"] != "vn-vnd-1":
        raise ValueError("UNSUPPORTED_PROFILE")
    if frappe.local.site != profile["site_key"] or frappe.conf.get("shd_platform_tenant") != profile["tenant_id"]:
        raise ValueError("OWNERSHIP_MISMATCH")
    if int(frappe.conf.get("shd_platform_generation") or 0) != profile["generation"]:
        raise ValueError("OWNERSHIP_MISMATCH")
    fingerprint = hashlib.sha256(json.dumps(profile, sort_keys=True).encode()).hexdigest()
    existing = frappe.db.get_default("shd_platform_bootstrap_hash")
    if existing and existing != fingerprint:
        raise ValueError("MANIFEST_MISMATCH")
    if not frappe.db.exists("Warehouse Type", "Transit"):
        from erpnext.setup.setup_wizard.operations.install_fixtures import install
        install("Vietnam")
    abbr = "T" + hashlib.sha256(profile["tenant_id"].encode()).hexdigest()[:7].upper()
    company = _native("Company", profile["company"], {"company_name": profile["company"],
        "abbr": abbr, "country": "Vietnam", "default_currency": "VND"})
    if frappe.db.get_value("Company", company, "default_currency") != "VND":
        raise ValueError("MANIFEST_MISMATCH")
    year = datetime.now(timezone.utc).year
    _native("Fiscal Year", str(year), {"year": str(year), "year_start_date": f"{year}-01-01", "year_end_date": f"{year}-12-31"})
    for key, value in {"time_zone": "Asia/Ho_Chi_Minh", "country": "Vietnam", "currency_precision": "0",
                       "float_precision": "6", "rounding_method": "Banker's Rounding"}.items():
        frappe.db.set_single_value("System Settings", key, value)
    admin = profile["owner_email"]
    service = "service-" + profile["tenant_id"][:8] + "@platform.invalid"
    roles = ["AIS Service Manager", "AIS Dispatcher", "AIS Purchasing", "AIS Warehouse Keeper",
             "AIS Billing Accountant", "AIS Knowledge Reviewer", "System Manager", "Stock Manager", "Purchase Manager", "Accounts Manager"]
    for email, name, assigned in [(admin, "Tenant Administrator", roles), (service, "Tenant Automation", ["AIS Dispatcher", "AIS Service Manager"])]:
        _native("User", email, {"email": email, "first_name": name, "user_type": "System User", "send_welcome_email": 0,
                "roles": [{"role": role} for role in assigned]})
        if not set(assigned) <= set(frappe.get_roles(email)):
            raise ValueError("MANIFEST_MISMATCH")
        frappe.defaults.set_user_default("Company", company, email)
        if not frappe.db.exists("SHD Access Grant", {"company": company, "user": email, "resource_type": "All", "status": "Active"}):
            from smart_helpdesk.api import execute
            execute("register", {"record_type": "SHD Access Grant", "values": {
                "company": company, "user": email, "resource_type": "All", "actions": "read,operate"}},
                "platform-bootstrap-grant-" + hashlib.sha256(email.encode()).hexdigest()[:24])
        if synthetic_credentials:
            if not frappe.conf.get("shd_platform_synthetic") or not frappe.local.site.endswith(".localhost"):
                raise ValueError("SYNTHETIC_PROFILE_REQUIRED")
            from frappe.utils.password import update_password
            update_password(email, synthetic_credentials["tenant_password"])
    from frappe.desk.page.setup_wizard.setup_wizard import enable_setup_wizard_complete, disable_future_access
    for app in frappe.get_installed_apps():
        enable_setup_wizard_complete(app)
    disable_future_access()  # Native completion also replaces the setup-wizard home.
    frappe.db.set_default("company", company)
    frappe.db.set_default("shd_platform_bootstrap_hash", fingerprint)
    frappe.clear_cache()
    # Caller commits only after all records validate; config publication is a
    # separate, checkpointed executor step, unlike provision.apply_config.
    return {"company": company, "tenant_admin": admin, "service_user": service, "profile_hash": fingerprint,
            "customers": frappe.db.count("Customer"), "requests": frappe.db.count("SHD Request")}
