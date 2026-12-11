"""Email verification for new Control Plane accounts only."""
import hashlib
import hmac
import json
import re
import secrets
import uuid
from urllib.parse import urlsplit

import frappe
from frappe.core.doctype.user.user import test_password_strength
from frappe.utils import validate_email_address
from frappe.utils.password import get_encryption_key

from shd_platform.security import command_mode
from shd_platform.service import PlatformError, db_now, insert

CODE_TTL = 15 * 60
CODE_ATTEMPTS = 5
SIGNUP_WINDOW = 15 * 60
RESEND_DELAY = 60
CHALLENGE_ID = re.compile(r"[0-9a-f]{32}")
CODE_FORMAT = re.compile(r"[0-9]{8}")
SINGLE_ADDRESS = re.compile(r"[^\s@<>,;]+@[^\s@<>,;]+")
INCREMENT = """
local n = redis.call('INCR', KEYS[1])
if n == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
return n
"""
CHECK_ATTEMPT = """
if redis.call('GET', KEYS[1]) ~= ARGV[1] then return 0 end
local ttl = redis.call('TTL', KEYS[1])
if ttl < 1 then return 0 end
if ARGV[2] == '1' then
    redis.call('DEL', KEYS[1], KEYS[2])
    return 1
end
local attempts = redis.call('INCR', KEYS[2])
if attempts == 1 then redis.call('EXPIRE', KEYS[2], ttl) end
if attempts >= tonumber(ARGV[3]) then redis.call('DEL', KEYS[1], KEYS[2]) end
return 0
"""


def enabled():
    return bool(frappe.conf.get("shd_console_signup_enabled"))


def demo_delivery():
    return bool(
        frappe.conf.get("shd_platform_synthetic") and frappe.conf.get("mute_emails")
        and frappe.local.site.endswith(".localhost")
    )


def direct_demo_enabled():
    return enabled() and demo_delivery() and frappe.conf.get("shd_console_demo_signup_without_verification") is True


def code_signup_enabled():
    from shd_platform.applicants import available

    return enabled() and not direct_demo_enabled() and not available()


def require_guest_origin():
    if not enabled():
        raise PlatformError("SIGNUP_DISABLED", 404)
    if frappe.session.user != "Guest":
        raise PlatformError("SIGNUP_ALREADY_SIGNED_IN", 409)
    # Native CSRF remains enabled. A public POST also requires the Console origin.
    origin = urlsplit(frappe.conf.get("host_name") or "")
    if origin.scheme != "https" or not origin.netloc:
        raise PlatformError("SIGNUP_DELIVERY_UNAVAILABLE", 503)
    if frappe.get_request_header("Origin") != f"{origin.scheme}://{origin.netloc}":
        raise PlatformError("FORBIDDEN", 403)


def cache_key(kind, value):
    return frappe.cache.make_key("shd-console-signup:" + kind + ":" + value)


def fingerprint(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def enforce_limit(kind, value, maximum):
    count = frappe.cache.eval(INCREMENT, 1, cache_key(kind, fingerprint(value)), SIGNUP_WINDOW)
    if count > maximum:
        raise PlatformError("SIGNUP_RATE_LIMITED", 429, True)


def code_digest(challenge, code):
    return hmac.new(get_encryption_key().encode(), f"console-signup:{challenge}:{code}".encode(), hashlib.sha256).hexdigest()


def normalize_email(value):
    email = value.strip().lower() if isinstance(value, str) else ""
    if (
        not 3 <= len(email) <= 140 or not email.isascii() or not SINGLE_ADDRESS.fullmatch(email)
        or validate_email_address(email, throw=False) != email
    ):
        raise PlatformError("SIGNUP_INVALID_EMAIL")
    if demo_delivery() and not (email.endswith("@example.invalid") or email.endswith(".example.invalid")):
        raise PlatformError("SIGNUP_DEMO_EMAIL_REQUIRED")
    return email


def deliver(challenge, email, code):
    subject = "Mã xác minh tài khoản Smart HelpDesk"
    if demo_delivery():
        # Runtime-only mailbox for the local operator. The API never returns the code.
        frappe.cache.set(cache_key("demo-mail", challenge), json.dumps({"recipient": email, "code": code}), ex=CODE_TTL)
        return
    if frappe.conf.get("mute_emails"):
        raise PlatformError("SIGNUP_DELIVERY_UNAVAILABLE", 503, True)
    try:
        queued = frappe.sendmail(
            recipients=[email], subject=subject,
            message=f"<p>Mã xác minh của bạn là <strong>{code}</strong>.</p><p>Mã có hiệu lực trong 15 phút.</p>",
            delayed=True, add_unsubscribe_link=0, redact_message_after_send=True,
        )
    except frappe.OutgoingEmailError:
        raise PlatformError("SIGNUP_DELIVERY_UNAVAILABLE", 503, True) from None
    if not queued:
        raise PlatformError("SIGNUP_DELIVERY_UNAVAILABLE", 503, True)


def normalize_name(value):
    name = " ".join(value.split()) if isinstance(value, str) and len(value) <= 100 else ""
    if len(name) < 2 or any(ord(char) < 32 or char in "<>" for char in name):
        raise PlatformError("SIGNUP_INVALID_NAME")
    return name


def validate_password(password):
    if not isinstance(password, str) or not 12 <= len(password) <= 128 or any(ord(char) < 32 for char in password):
        raise PlatformError("SIGNUP_PASSWORD_WEAK")


def validate_password_strength(password, name, email):
    strength = test_password_strength(password, user_data=(name, email))
    if strength and not strength.get("feedback", {}).get("password_policy_validation_passed"):
        raise PlatformError("SIGNUP_PASSWORD_WEAK")


def start(email, full_name):
    require_guest_origin()
    if not code_signup_enabled():
        raise PlatformError("SIGNUP_CODE_DISABLED", 409)
    enforce_limit("start-ip", frappe.local.request_ip, 12)
    email = normalize_email(email)
    name = normalize_name(full_name)
    email_tag = fingerprint(email)
    delivery_key = cache_key("cooldown", email_tag)
    if not frappe.cache.set(delivery_key, "1", ex=RESEND_DELAY, nx=True):
        raise PlatformError("SIGNUP_RATE_LIMITED", 429, True)
    enforce_limit("start-email", email, 3)

    challenge = uuid.uuid4().hex
    # Existing accounts get the same public response and never gain a new role/password.
    if not frappe.db.exists("User", email):
        code = f"{secrets.randbelow(100_000_000):08d}"
        payload = {"email": email, "name": name, "digest": code_digest(challenge, code)}
        key = cache_key("challenge", challenge)
        frappe.cache.set(key, json.dumps(payload), ex=CODE_TTL)
        try:
            deliver(challenge, email, code)
        except Exception:
            frappe.cache.delete(key, delivery_key)
            raise
    return {"challenge_id": challenge, "expires_in": CODE_TTL, "resend_after": RESEND_DELAY}


def verify(challenge_id, code, password):
    require_guest_origin()
    if not code_signup_enabled():
        raise PlatformError("SIGNUP_CODE_DISABLED", 409)
    enforce_limit("verify-ip", frappe.local.request_ip, 40)
    if not isinstance(challenge_id, str) or not CHALLENGE_ID.fullmatch(challenge_id):
        raise PlatformError("SIGNUP_CODE_INVALID")
    if not isinstance(code, str) or not CODE_FORMAT.fullmatch(code):
        raise PlatformError("SIGNUP_CODE_INVALID")
    validate_password(password)
    key = cache_key("challenge", challenge_id)
    raw = frappe.cache.get(key)
    if not raw:
        raise PlatformError("SIGNUP_CODE_INVALID")
    entry = json.loads(raw)
    matched = hmac.compare_digest(entry["digest"], code_digest(challenge_id, code))
    if matched:
        validate_password_strength(password, entry["name"], entry["email"])
    if not frappe.cache.eval(
        CHECK_ATTEMPT, 2, key, cache_key("attempts", challenge_id), raw, int(matched), CODE_ATTEMPTS,
    ):
        raise PlatformError("SIGNUP_CODE_INVALID")

    if demo_delivery():
        frappe.cache.delete(cache_key("demo-mail", challenge_id))
    create_owner(entry["email"], entry["name"], password, "console_signup_verified", "SIGNUP_CODE_INVALID", 400)
    return {"verified": True}


def complete_demo(email, full_name, password):
    require_guest_origin()
    if not direct_demo_enabled():
        raise PlatformError("SIGNUP_DISABLED", 404)
    enforce_limit("demo-signup-ip", frappe.local.request_ip, 12)
    email = normalize_email(email)
    name = normalize_name(full_name)
    enforce_limit("demo-signup-email", email, 5)
    validate_password(password)
    validate_password_strength(password, name, email)
    create_owner(email, name, password, "console_demo_signup", "SIGNUP_EMAIL_IN_USE", 409)
    return {"created": True}


def create_owner(email, name, password, action, duplicate_error, duplicate_status):
    try:
        # The native User primary key also handles concurrent signup for the same email.
        if frappe.db.exists("User", email):
            raise PlatformError(duplicate_error, duplicate_status)
        frappe.get_doc({
            "doctype": "User", "email": email, "first_name": name,
            "user_type": "Website User", "enabled": 1, "send_welcome_email": 0,
            "new_password": password, "roles": [{"role": "SHD Tenant Owner"}],
        }).insert(ignore_permissions=True)
    except frappe.DuplicateEntryError:
        raise PlatformError(duplicate_error, duplicate_status) from None
    with command_mode():
        insert("Platform Audit Log", {
            "principal": email, "action": action, "outcome": "Succeeded",
            "correlation_id": str(uuid.uuid4()), "recorded_at": db_now(),
        })
