"""Applicant onboarding on the Control Plane, using Frappe's User lifecycle.

No password, reset key, ERP credential or permission choice is accepted here.
The native one-time email link establishes the password and session first.
"""
import frappe
from frappe.rate_limiter import rate_limit
from frappe.website.utils import is_signup_disabled


def available():
    return (bool(frappe.conf.get("shd_applicant_signup")) and not is_signup_disabled()
            and frappe.get_meta("User").has_field("shd_applicant"))


def pending(user):
    # Historical Control Plane sites remain usable before additive migration.
    return bool(frappe.get_meta("User").has_field("shd_applicant")
                and frappe.db.get_value("User", user, "shd_applicant")
                and "SHD Tenant Owner" not in frappe.get_roles(user))


def sync():
    from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
    create_custom_fields({"User": [
        {"fieldname": "shd_applicant", "label": "SHD self-registered applicant", "fieldtype": "Check",
         "read_only": 1, "hidden": 1, "no_copy": 1},
        {"fieldname": "shd_applicant_verified_at", "label": "SHD applicant verified at", "fieldtype": "Datetime",
         "read_only": 1, "hidden": 1, "no_copy": 1},
    ]})


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=5, seconds=3600)
def register(email: str, full_name: str):
    from frappe.core.doctype.user.user import sign_up
    from frappe.utils import validate_email_address
    if not available():
        frappe.throw("Applicant registration is unavailable", frappe.PermissionError)
    if frappe.session.user != "Guest":
        frappe.throw("Sign out before creating another account", frappe.PermissionError)
    if not isinstance(full_name, str) or not 2 <= len(full_name.strip()) <= 100:
        frappe.throw("Contact name must contain 2 to 100 characters")
    if not isinstance(email, str) or len(email) > 140:
        frappe.throw("Invalid email")
    email = validate_email_address(email.strip().lower(), throw=True)
    # Native signup may assign this role before verification. CP applicants
    # deliberately receive their sole role only in complete(), below.
    if frappe.get_single_value("Portal Settings", "default_role"):
        frappe.throw("Applicant registration requires an unprivileged signup configuration", frappe.PermissionError)
    previous = frappe.flags.shd_applicant_signup
    frappe.flags.shd_applicant_signup = True
    try:
        result = sign_up(email=email, full_name=full_name.strip(), redirect_to="/console/complete-registration")
    finally:
        frappe.flags.shd_applicant_signup = previous
    if result[0] in (1, 2):
        frappe.db.set_value("User", email, "shd_applicant", 1)
    # Existing, disabled and new accounts have the same public response.
    return {"status": "verification_required"}


@frappe.whitelist(methods=["POST"])
def complete():
    user = frappe.get_doc("User", frappe.session.user)
    if not user.enabled or not user.get("shd_applicant") or not user.get("shd_applicant_verified_at"):
        frappe.throw("Applicant verification required", frappe.PermissionError)
    if "SHD Tenant Owner" not in frappe.get_roles(user.name):
        # Native User roles are protected from self-service writes. This is a
        # fixed platform-granted role after verification, never caller input.
        user.append_roles("SHD Tenant Owner")
        user.save(ignore_permissions=True)
        from shd_platform.security import command_mode
        from shd_platform.service import audit
        with command_mode():
            audit("applicant_verified")
    return {"status": "verified"}


def verified_password_reset(doc, method=None):
    """Document.hook, reached after the native HTTP handler validates the key.

    reset_password() also calls this hook *before* generating a link; it must
    never verify an address. Direct run_doc_method calls cannot verify either.
    """
    request = getattr(frappe.local, "request", None)
    native_method = "frappe.core.doctype.user.user.update_password"
    native_rpc = request and (request.path in {"/api/method/" + native_method, "/api/v1/method/" + native_method}
                             or (request.path == "/" and frappe.form_dict.get("cmd") == native_method))
    if (request and request.method == "POST"
            and native_rpc
            and frappe.form_dict.get("key") and doc.get("shd_applicant")
            and not doc.reset_password_key and not doc.get("shd_applicant_verified_at")):
        from frappe.utils import now_datetime
        doc.db_set("shd_applicant_verified_at", now_datetime())


def guard_verification_fields(doc, method=None):
    from shd_platform.security import is_admin
    if is_admin() or frappe.flags.in_migrate or frappe.flags.in_install:
        return
    previous = doc.get_doc_before_save()
    for field in ("shd_applicant", "shd_applicant_verified_at"):
        if (doc.get(field) or None) != ((previous.get(field) if previous else None) or None):
            frappe.throw("Applicant verification fields are managed by the platform", frappe.PermissionError)


class LocalApplicantMail:
    """Native User email transport for the explicitly opted-in local demo only.

    The real native reset key is preserved in an operator-only mailbox. No HTTP
    endpoint exports it; production SMTP configuration is never changed.
    """
    def send_login_mail(self, subject, template, add_args, now=None, custom_template=None):
        if (frappe.conf.get("shd_platform_synthetic") and frappe.conf.get("mute_emails")
                and frappe.conf.get("shd_applicant_signup") and frappe.local.site.endswith(".localhost")
                and (frappe.flags.shd_applicant_signup or self.get("shd_applicant"))
                and template in {"new_user", "password_reset"} and add_args.get("link")):
            import json
            import os
            from pathlib import Path
            from hashlib import sha256
            path = Path(frappe.get_site_path("private", "applicant-mailbox"))
            path.mkdir(mode=0o700, parents=True, exist_ok=True)
            target = path / (sha256(self.name.encode()).hexdigest() + ".json")
            fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w") as handle:
                json.dump({"recipient": self.name, "subject": subject, "link": add_args["link"],
                           "synthetic": True, "transport": "local-private-mailbox"}, handle)
        return super().send_login_mail(subject, template, add_args, now=now, custom_template=custom_template)
