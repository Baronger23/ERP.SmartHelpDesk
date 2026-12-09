"""Opt-in ingress and dispatch boundary for site-per-database deployments."""
import hmac

import frappe


def before_request():
    if not frappe.conf.get("shd_trusted_ingress_secret"):
        return
    from frappe.config import get_site_config
    policy = get_site_config(cached=False)
    expected = str(policy.shd_trusted_ingress_secret or "")
    supplied = frappe.get_request_header("X-SHD-Ingress-Token") or ""
    if not expected or not hmac.compare_digest(expected, supplied):
        frappe.throw("Trusted ingress required", frappe.PermissionError)
    if policy.get("shd_tenant_paused"):
        frappe.throw("Tenant is paused", frappe.PermissionError)


def before_job(**kwargs):
    if not frappe.conf.get("shd_trusted_ingress_secret"):
        return
    from frappe.config import get_site_config
    try:
        if get_site_config(cached=False).get("shd_tenant_paused"):
            raise frappe.PermissionError("Tenant is paused; resume and requeue explicitly")
    except Exception:
        # Frappe v16 invokes before_job outside execute_job's try/finally.
        # Release the site connection even when admission rejects the job.
        frappe.destroy()
        raise


def require_ai_enabled():
    if frappe.conf.get("shd_disable_ai"):
        raise ValueError("AI_DISABLED_FOR_SITE")
