"""Scoped recovery evidence invoked only from Bench."""
import hashlib
from pathlib import Path

import frappe

from smart_helpdesk.schema import SCHEMAS


def prepare_probe():
    if not frappe.local.site.startswith("shd-test."):
        raise RuntimeError("Recovery probe requires an isolated test site")
    parent = frappe.db.get_value("SHD Request", {"customer": "ACC Customer A"})
    if not parent:
        raise RuntimeError("Acceptance data required")
    if not frappe.db.exists("File", {"attached_to_doctype": "SHD Request", "attached_to_name": parent,
                                    "file_name": "recovery-probe.txt"}):
        frappe.get_doc({"doctype": "File", "file_name": "recovery-probe.txt", "is_private": 1,
            "attached_to_doctype": "SHD Request", "attached_to_name": parent,
            "content": "SHD isolated restore probe"}).insert()
    frappe.db.commit()
    return manifest()


def manifest():
    original = frappe.session.user
    counts = {doctype: frappe.db.count(doctype) for doctype in [*SCHEMAS, "Sales Invoice", "Stock Entry", "Bin"]}
    files = {}
    for name in frappe.get_all("File", filters={"is_private": 1, "attached_to_doctype": ["in", list(SCHEMAS)]}, pluck="name"):
        doc = frappe.get_doc("File", name)
        path = Path(doc.get_full_path())
        files[name] = {"parent": doc.attached_to_name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    visible = {}
    try:
        for user in ("acc.customer.a@example.invalid", "acc.customer.b@example.invalid", "acc.tech@example.invalid"):
            if frappe.db.exists("User", user):
                frappe.set_user(user)
                visible[user] = sorted(frappe.get_list("SHD Request", pluck="name", limit_page_length=0))
    finally:
        frappe.set_user(original)
    links = {}
    for doctype, field, target in (("Sales Invoice", "custom_shd_work_order", "SHD Work Order"),
                                  ("SHD Material Use", "stock_entry", "Stock Entry"),
                                  ("SHD Work Order", "source", "SHD Work Source")):
        missing = [row.name for row in frappe.get_all(doctype, fields=["name", field])
                   if row[field] and not frappe.db.exists(target, row[field])]
        links[doctype] = missing
    # A successful decryption proves that the restored encryption key matches.
    from frappe.utils.password import get_decrypted_password
    token = get_decrypted_password("User", "Administrator", "api_secret", raise_exception=False)
    return {"counts": counts, "private_files": files, "visible_requests": visible, "broken_links": links,
            "credential_decryptable": bool(token)}
