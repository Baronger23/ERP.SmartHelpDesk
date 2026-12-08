app_name = "smart_helpdesk"
app_title = "Smart Helpdesk"
app_publisher = "AIS"
app_description = "Industrial service operations, design v3"
app_email = "maintainers@example.invalid"
app_license = "MIT"
required_apps = ["erpnext"]
role_home_page = {"AIS Customer Portal": "shd_portal", "AIS Field Technician": "shd_work"}
get_website_user_home_page = "smart_helpdesk.staff_home.home"
after_install = "smart_helpdesk.install.sync"
after_migrate = "smart_helpdesk.install.sync"

from smart_helpdesk.schema import SCHEMAS as _SCHEMAS

doc_events = {
    "*": {
        "validate": "smart_helpdesk.security.guard_write",
        "on_trash": "smart_helpdesk.security.guard_delete",
    },
    "Stock Entry": {
        "before_submit": "smart_helpdesk.inventory.protect_holds",
        "before_cancel": "smart_helpdesk.inventory.protect_holds",
    },
    "Stock Ledger Entry": {"before_insert": "smart_helpdesk.inventory.protect_ledger"},
    "File": {"validate": "smart_helpdesk.security.protect_file"},
    "Sales Invoice": {
        "validate": "smart_helpdesk.commercial.validate_invoice",
        "before_submit": "smart_helpdesk.commercial.validate_invoice",
        "on_submit": "smart_helpdesk.commercial.invoice_event",
        "before_cancel": "smart_helpdesk.commercial.protect_invoice_cancel",
        "on_cancel": "smart_helpdesk.commercial.invoice_event",
    },
    "Purchase Order": {"before_submit": "smart_helpdesk.inventory.protect_purchase_order"},
}
permission_query_conditions = {
    name: "smart_helpdesk.security.query_" + name[4:].lower().replace(" ", "_")
    for name in _SCHEMAS
}
has_permission = {name: "smart_helpdesk.security.has_permission" for name in _SCHEMAS}
from smart_helpdesk.native_permissions import ORIGINS as _NATIVE_ORIGINS

for _name in _NATIVE_ORIGINS:
    permission_query_conditions[_name] = "smart_helpdesk.native_permissions.query_" + _name.lower().replace(" ", "_")
    has_permission[_name] = "smart_helpdesk.native_permissions.has_permission"
permission_query_conditions["Payment Entry"] = "smart_helpdesk.native_permissions.query_payment_entry"
has_permission["Payment Entry"] = "smart_helpdesk.native_permissions.payment_has_permission"
doctype_js = {name: "public/js/operations.js" for name in _SCHEMAS}
doctype_list_js = {name: "public/js/operations.js" for name in _SCHEMAS}
scheduler_events = {"daily": ["smart_helpdesk.tasks.generate_due_pm", "smart_helpdesk.tasks.build_daily_reports"],
                    "cron": {"* * * * *": ["smart_helpdesk.agent_runtime.recover_runs"]}}
