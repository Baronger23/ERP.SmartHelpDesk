"""Same-origin Frappe session/CSRF RPC. No HTTP handler executes provisioning."""
import functools
import base64
import hashlib
import hmac
import json
import time
import uuid

import frappe
from shd_platform import service, signup
from shd_platform.security import is_admin


def cursor_token(after, filters=None):
    from frappe.utils.password import get_encryption_key
    value = {"after": after, "actor": frappe.session.user, "admin": is_admin(), "exp": int(time.time()) + 900}
    if filters:
        value["filters"] = service.digest(filters)
    body = base64.urlsafe_b64encode(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).decode().rstrip("=")
    signature = hmac.new(get_encryption_key().encode(), body.encode(), hashlib.sha256).hexdigest()
    return body + "." + signature


def cursor_after(token, filters=None):
    from frappe.utils.password import get_encryption_key
    try:
        if not isinstance(token, str) or len(token) > 1400: raise ValueError()
        body, signature = token.split(".")
        expected = hmac.new(get_encryption_key().encode(), body.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected): raise ValueError()
        value = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        keys = {"after", "actor", "admin", "exp"} | ({"filters"} if filters else set())
        if (set(value) != keys or value["actor"] != frappe.session.user or value["admin"] != is_admin()
            or value["exp"] < time.time() or not isinstance(value["after"], str)
            or (filters and value.get("filters") != service.digest(filters))): raise ValueError()
        return value["after"]
    except (ValueError, TypeError, KeyError):
        raise service.PlatformError("INVALID_CURSOR")


def endpoint(fn=None, *, public_post=False):
    if fn is None:
        return functools.partial(endpoint, public_post=public_post)

    @functools.wraps(fn)
    def wrapped(*args, **kwargs):
        request_id = str(uuid.uuid4())
        try:
            if frappe.request.method == "POST" and not public_post:
                actor = service.principal()
                # Atomic Redis counter with TTL; namespace is the Control DB.
                # A lost cache connection fails the request before any intent.
                rate_key = frappe.cache.make_key("platform-write-rate:" + actor)
                count = frappe.cache.eval("local n=redis.call('INCR',KEYS[1]); if n==1 then redis.call('EXPIRE',KEYS[1],60) end; return n", 1, rate_key)
                if count > 120:
                    raise service.PlatformError("RATE_LIMITED", 429, True)
            data, status = fn(*args, **kwargs)
            frappe.local.response.http_status_code = status
            return {"api_version": 1, "request_id": request_id, "data": data}
        except service.PlatformError as exc:
            frappe.db.rollback()
            frappe.local.response.http_status_code = exc.status
            return {"api_version": 1, "request_id": request_id, "error": {"code": exc.code, "retryable": exc.retryable}}
    return wrapped


@frappe.whitelist(allow_guest=True, methods=["GET"])
@endpoint
def bootstrap():
    from frappe.sessions import get_csrf_token
    user = frappe.session.user
    enabled = user != "Guest" and bool(frappe.db.get_value("User", user, "enabled"))
    from shd_platform.applicants import available, pending
    return {"user": user if enabled else None, "is_admin": enabled and is_admin(),
            "full_name": frappe.db.get_value("User", user, "full_name") if enabled else None,
            "signup_available": available(),
            "applicant_pending": bool(enabled and pending(user)),
            "can_register": enabled and (is_admin() or "SHD Tenant Owner" in frappe.get_roles()),
            "can_sign_up": signup.direct_demo_enabled() or signup.code_signup_enabled(),
            "demo_signup_without_verification": signup.direct_demo_enabled(),
            "csrf_token": get_csrf_token(), "product": "Smart HelpDesk", "profile": service.PROFILE,
            "region": "local", "single_product": True}, 200


@frappe.whitelist(allow_guest=True, methods=["POST"])
@endpoint(public_post=True)
def start_console_signup(email, full_name):
    return signup.start(email, full_name), 202


@frappe.whitelist(allow_guest=True, methods=["POST"])
@endpoint(public_post=True)
def verify_console_signup(challenge_id, code, password):
    return signup.verify(challenge_id, code, password), 201


@frappe.whitelist(allow_guest=True, methods=["POST"])
@endpoint(public_post=True)
def complete_demo_console_signup(email, full_name, password):
    return signup.complete_demo(email, full_name, password), 201


@frappe.whitelist(methods=["POST"])
@endpoint
def request_tenant(payload, idempotency_key):
    return service.request_tenant(payload, idempotency_key)


@frappe.whitelist(methods=["POST"])
@endpoint
def request_operation(payload, idempotency_key):
    return service.lifecycle(payload, idempotency_key)


@frappe.whitelist(methods=["GET"])
@endpoint
def get_tenant(tenant_id):
    return service.tenant_dto(service.owned_tenant(tenant_id)), 200


@frappe.whitelist(methods=["GET"])
@endpoint
def list_tenants(limit=50, cursor=None, search=None, review_status=None, lifecycle=None):
    service.principal()
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        raise service.PlatformError("INVALID_LIMIT")
    if not 1 <= limit <= 100:
        raise service.PlatformError("INVALID_LIMIT")
    from shd_platform.security import conditions
    condition = conditions("Platform Tenant") or "1=1"
    args = []
    filters = {}
    if search:
        if not isinstance(search, str) or len(search) > 100:
            raise service.PlatformError("INVALID_SEARCH")
        search = search.strip().casefold()
        if search:
            filters["search"] = search
            condition += " AND LOCATE(%s,LOWER(CONCAT_WS(' ',`tabPlatform Tenant`.slug,`tabPlatform Tenant`.display_name,`tabPlatform Tenant`.principal)))>0"
            args.append(search)
    if review_status:
        if review_status not in {"Requested", "Verified", "Rejected"}:
            raise service.PlatformError("INVALID_REVIEW_STATUS")
        filters["review_status"] = review_status
        condition += " AND review.status=%s"
        args.append(review_status)
    if lifecycle:
        if lifecycle not in {"Requested", "Verified", "Provisioning", "Ready", "Active", "Failed", "Suspended", "Decommissioning", "Archived"}:
            raise service.PlatformError("INVALID_LIFECYCLE")
        filters["lifecycle"] = lifecycle
        condition += " AND `tabPlatform Tenant`.lifecycle=%s"
        args.append(lifecycle)
    if cursor:
        condition += " AND `tabPlatform Tenant`.name>%s"
        args.append(cursor_after(cursor, filters))
    rows = frappe.db.sql("SELECT `tabPlatform Tenant`.name FROM `tabPlatform Tenant` LEFT JOIN `tabPlatform Onboarding Request` review ON review.tenant=`tabPlatform Tenant`.name WHERE " + condition + " ORDER BY `tabPlatform Tenant`.name LIMIT %s", [*args, limit + 1])
    items = [service.tenant_dto(frappe.get_doc("Platform Tenant", row[0])) for row in rows[:limit]]
    return {"items": items, "next_cursor": cursor_token(items[-1]["tenant_id"], filters) if len(rows) > limit else None}, 200


@frappe.whitelist(methods=["GET"])
@endpoint
def get_history(tenant_id, limit=50, cursor=None):
    service.owned_tenant(tenant_id)
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        raise service.PlatformError("INVALID_LIMIT")
    if not 1 <= limit <= 100:
        raise service.PlatformError("INVALID_LIMIT")
    filters = {"history_tenant": tenant_id}
    condition = "tenant=%s"
    args = [tenant_id]
    if cursor:
        before, name = json.loads(cursor_after(cursor, filters))
        condition += " AND (recorded_at<%s OR (recorded_at=%s AND name<%s))"
        args.extend([before, before, name])
    rows = frappe.db.sql("SELECT name,principal,operation,action,outcome,reason,recorded_at FROM `tabPlatform Audit Log` WHERE " + condition + " ORDER BY recorded_at DESC,name DESC LIMIT %s", [*args, limit+1], as_dict=True)
    return {"items": [{**row, "recorded_at": str(row.recorded_at)} for row in rows[:limit]],
        "next_cursor": cursor_token(json.dumps([str(rows[limit-1].recorded_at), rows[limit-1].name]), filters) if len(rows)>limit else None}, 200


@frappe.whitelist(methods=["GET"])
@endpoint
def get_operation(operation_id):
    return service.get_operation(operation_id), 200


@frappe.whitelist(methods=["GET"])
@endpoint
def get_usage(tenant_id):
    service.owned_tenant(tenant_id)
    rows = frappe.db.sql("SELECT metric,SUM(quantity) AS quantity FROM `tabPlatform Usage Event` WHERE tenant=%s GROUP BY metric", tenant_id, as_dict=True)
    return {"tenant_id": tenant_id, "metrics": rows, "billing_mode": "manual_activation", "price": None}, 200
