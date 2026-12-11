"""Private operator bootstrap; secrets arrive on stdin rather than argv."""
import json
import sys
from pathlib import Path

import frappe
from frappe.installer import _new_site, install_app
from localio import atomic_json, owned, ensure_site_key

data = json.load(sys.stdin)
root, marker = owned(data["runtime"])
site = marker["control_site"]
if data["site"] != site:
    raise RuntimeError("OWNERSHIP_MISMATCH")
credentials = json.loads((root / "operator/demo-credentials.json").read_text())
if not Path(site).exists():
    frappe.init(site, new_site=True)
    _new_site(None, site, db_root_username="root", db_root_password=data["root_password"],
              admin_password=data["administrator_password"], install_apps=[])
    frappe.destroy()
path = Path(site) / "site_config.json"
config = json.loads(path.read_text())
config.update(shd_trusted_ingress_secret=credentials["control_ingress_secret"], shd_platform_domain_suffix=marker["domain_suffix"],
    shd_platform_pool=marker["pool"], shd_platform_data_tls_port=marker["data_port"],
    shd_platform_executor_socket=str(root / "broker/executor.sock"),
    shd_platform_executor_key_file=str(root / "worker/executor.key"),
    shd_platform_synthetic=True, shd_console_signup_enabled=True, shd_console_demo_signup_without_verification=True,
    pause_scheduler=True, enable_scheduler=0, mute_emails=True,
    host_name=f"https://{site}:{marker['control_port']}")
atomic_json(path, config)
frappe.init(site=site, sites_path=".")
frappe.connect()
ensure_site_key(config, path)
if "shd_platform" not in frappe.get_installed_apps():
    install_app("shd_platform")
from frappe.utils.password import update_password
for role, email in [("SHD Platform Admin", credentials["admin"]), ("SHD Tenant Owner", credentials["owner"]),
                    ("SHD Tenant Owner", credentials["other"]), ("SHD Platform Worker", credentials["worker"])]:
    if not frappe.db.exists("User", email):
        frappe.get_doc({"doctype": "User", "email": email, "first_name": role.replace("SHD ", ""),
            "user_type": "System User" if role != "SHD Tenant Owner" else "Website User",
            "send_welcome_email": 0, "roles": [{"role": role}]}).insert(ignore_permissions=True)
    update_password(email, credentials["password"])
frappe.db.commit()
frappe.destroy()
