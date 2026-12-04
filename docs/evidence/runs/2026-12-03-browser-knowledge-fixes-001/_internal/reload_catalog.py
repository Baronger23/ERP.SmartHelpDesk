import json
import frappe
frappe.init(site="shd-test.final.localhost")
frappe.connect()
try:
    frappe.set_user("Administrator")
    frappe.reload_doc("smart_helpdesk", "page", "shd_knowledge_catalog", force=True)
    frappe.reload_doc("smart_helpdesk", "page", "shd_knowledge", force=True)
    from smart_helpdesk.install import sync_delivery_shortcuts
    sync_delivery_shortcuts()
    frappe.db.commit()
    frappe.clear_cache()
    workspace = frappe.get_doc("Workspace", "Smart Helpdesk")
    print(json.dumps({"catalog_page": frappe.db.get_value("Page", "shd-knowledge-catalog", "title"),
        "shortcut_routes": [r.link_to for r in workspace.shortcuts if r.label == "Catalog tri thức"],
        "business_writes": False}))
finally:
    frappe.destroy()
