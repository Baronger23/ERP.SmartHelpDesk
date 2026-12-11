app_name = "smart_helpdesk"
app_title = "Smart Helpdesk"
app_publisher = "AIS"
app_description = "Industrial service operations, design v3"
app_email = "maintainers@example.invalid"
app_license = "MIT"
required_apps = ["erpnext"]
role_home_page = {"AIS Customer Portal": "shd_portal", "AIS Field Technician": "shd_work"}
get_website_user_home_page = "smart_helpdesk.staff_home.home"
website_route_rules = [
    {"from_route": "/portal/<path:app_path>", "to_route": "portal"},
    {"from_route": "/ops/<path:app_path>", "to_route": "ops"},
    {"from_route": "/tech/<path:app_path>", "to_route": "tech"},
]
after_install = "smart_helpdesk.install.sync"
after_migrate = "smart_helpdesk.install.sync"
before_request = ["smart_helpdesk.tenant_boundary.before_request"]
before_job = ["smart_helpdesk.tenant_boundary.before_job"]
app_include_css = [
    "/assets/smart_helpdesk/css/tokens.css?v=4.0",
    "/assets/smart_helpdesk/css/desk.css?v=4.0",
]
app_include_js = ["/assets/smart_helpdesk/js/desk.js?v=4.0"]

from smart_helpdesk.schema import SCHEMAS as _SCHEMAS

doc_events = {
    "User": {"validate": "smart_helpdesk.customer_access.validate_user"},
    "*": {
        "validate": "smart_helpdesk.security.guard_write",
        "on_trash": "smart_helpdesk.security.guard_delete",
    },
    "Stock Entry": {
        "before_submit": "smart_helpdesk.inventory.protect_holds",
        "before_cancel": "smart_helpdesk.inventory.protect_holds",
    },
    "Stock Ledger Entry": {"before_insert": "smart_helpdesk.inventory.protect_ledger"},
    "Warehouse": {"validate": "smart_helpdesk.inventory.protect_warehouse_classification"},
    "Stock Reconciliation": {
        "validate": "smart_helpdesk.stock_review.protect_reconciliation",
        "before_submit": "smart_helpdesk.stock_review.protect_reconciliation",
        "before_cancel": "smart_helpdesk.stock_review.protect_reconciliation",
        "on_trash": "smart_helpdesk.stock_review.protect_reconciliation",
    },
    "File": {"before_validate": "smart_helpdesk.security.protect_file", "validate": "smart_helpdesk.security.protect_file"},
    "Sales Invoice": {
        "validate": "smart_helpdesk.commercial.validate_invoice",
        "before_submit": "smart_helpdesk.commercial.validate_invoice",
        "on_submit": "smart_helpdesk.commercial.invoice_event",
        "before_cancel": "smart_helpdesk.commercial.protect_invoice_cancel",
        "on_cancel": "smart_helpdesk.commercial.invoice_event",
        "on_trash": "smart_helpdesk.commercial.protect_invoice_delete",
    },
    "Purchase Order": {"before_submit": "smart_helpdesk.inventory.protect_purchase_order"},
}
permission_query_conditions = {
    **{
        name: "smart_helpdesk.security.query_" + name[4:].lower().replace(" ", "_")
        for name in _SCHEMAS
    },
    "Notification Log": "smart_helpdesk.security.query_notification_log",
}
has_permission = {name: "smart_helpdesk.security.has_permission" for name in _SCHEMAS}
for _native in ("Sales Invoice", "Stock Entry", "Payment Entry", "Material Request", "Purchase Order", "Purchase Receipt", "Stock Reconciliation"):
    has_permission[_native] = "smart_helpdesk.native_security.has_permission"
    permission_query_conditions[_native] = "smart_helpdesk.native_security.query_" + _native.lower().replace(" ", "_")
has_permission["Notification Log"] = "smart_helpdesk.security.notification_has_permission"
doctype_js = {name: "public/js/operations.js" for name in _SCHEMAS}
doctype_js.update({name: "public/js/operations.js" for name in ("Stock Reconciliation", "Purchase Receipt", "Sales Invoice")})
doctype_list_js = {name: "public/js/operations.js" for name in _SCHEMAS}
doctype_list_js["Notification Log"] = "public/js/operations.js"
scheduler_events = {
    "cron": {"* * * * *": ["smart_helpdesk.agent_runtime.recover_runs"]},
    "hourly": ["smart_helpdesk.tasks.dispatch_due_alerts"],
    "daily": ["smart_helpdesk.tasks.generate_due_pm", "smart_helpdesk.tasks.build_daily_reports"],
}
