"""Opt-in ingress and dispatch boundary for site-per-database deployments."""
import hmac
from datetime import datetime, timezone

import frappe


def require_platform_license(policy):
    if not policy.get("shd_platform_tenant"):
        return  # Existing ERP/P1 sites retain their current admission contract.
    if policy.get("shd_platform_license_state") != "Active" or not policy.get("shd_platform_policy_version"):
        frappe.throw("Product activation required", frappe.PermissionError)
    until = policy.get("shd_platform_valid_until")
    if until:
        try:
            expires = datetime.fromisoformat(str(until).replace("Z", "+00:00"))
            valid = expires.tzinfo is not None and datetime.now(timezone.utc) < expires
        except (TypeError, ValueError):
            valid = False
        if not valid:
            frappe.throw("Product activation expired", frappe.PermissionError)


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
    require_platform_license(policy)


def before_job(**kwargs):
    if not frappe.conf.get("shd_trusted_ingress_secret"):
        return
    from frappe.config import get_site_config
    try:
        policy = get_site_config(cached=False)
        if policy.get("shd_tenant_paused"):
            raise frappe.PermissionError("Tenant is paused; resume and requeue explicitly")
        require_platform_license(policy)
    except Exception:
        # Frappe v16 invokes before_job outside execute_job's try/finally.
        # Release the site connection even when admission rejects the job.
        frappe.destroy()
        raise


def require_ai_enabled():
    from frappe.config import get_site_config
    policy = get_site_config(cached=False)
    if policy.get("shd_tenant_paused"):
        raise frappe.PermissionError("Tenant is paused")
    require_platform_license(policy)
    if policy.get("shd_disable_ai"):
        raise ValueError("AI_DISABLED_FOR_SITE")
