"""License-only nginx auth_request for P2 public/protected file delivery."""
import frappe


@frappe.whitelist(allow_guest=True, methods=["GET"])
def check():
    # Existing before_request verifies the trusted ingress and pause policy.
    # This endpoint reads no ERP documents and grants no document permission.
    from frappe.config import get_site_config
    from smart_helpdesk.tenant_boundary import require_platform_license
    policy = get_site_config(cached=False)
    if not policy.get("shd_platform_tenant") or policy.get("shd_tenant_paused"):
        frappe.throw("Product activation required", frappe.PermissionError)
    require_platform_license(policy)
    frappe.local.response.http_status_code = 204
