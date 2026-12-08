"""Provision synthetic Desk sign-ins; keep the password outside the repository."""
import argparse
import json
from pathlib import Path
import secrets

import frappe
from frappe.utils.password import update_password


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", required=True)
    parser.add_argument("--password-file", type=Path, required=True)
    args = parser.parse_args()
    if not args.site.startswith("shd-test."):
        parser.error("Dedicated test site required")
    if not args.password_file.exists():
        args.password_file.write_text(secrets.token_urlsafe(24), encoding="utf-8")
        args.password_file.chmod(0o600)
    password = args.password_file.read_text().strip()
    frappe.init(site=args.site, sites_path=".")
    frappe.connect()
    frappe.set_user("Administrator")
    try:
        from smart_helpdesk.tests import acceptance as fixture
        users = [fixture.MANAGER, fixture.KEEPER, fixture.PURCHASING, fixture.ACCOUNTING, fixture.TECH, fixture.DISPATCH]
        for user in users:
            if not frappe.db.exists("User", user):
                raise RuntimeError("Run role acceptance before browser setup")
            update_password(user, password, logout_all_sessions=True)
        frappe.db.set_single_value("System Settings", "setup_complete", 1)
        frappe.clear_cache()
        frappe.db.commit()
        print(json.dumps({"scope": "synthetic_browser_signins", "site": args.site, "users": users,
                          "password_file": str(args.password_file), "success": True}))
    finally:
        frappe.destroy()


if __name__ == "__main__":
    main()
