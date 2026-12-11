"""Single-product lifecycle commands. Every intent, receipt and audit is atomic."""
import hashlib
import json
import re
import uuid
from datetime import datetime, timezone

import frappe
from frappe.utils import get_datetime
from shd_platform.security import command_mode, is_admin

SLUG = re.compile(r"^[a-z][a-z0-9-]{2,39}$")
KEY = re.compile(r"^[A-Za-z0-9_.:-]{8,120}$")
RESERVED = {"www", "api", "platform", "admin", "control", "localhost", "files", "private", "assets"}
PROFILE = "vn-vnd-1"
STEPS = {"provision": ["allocate", "install", "bootstrap", "verify"],
         "activate": ["verify", "publish", "enable"], "suspend": ["disable", "publish"],
         "resume": ["verify", "publish", "enable"], "renew": ["verify", "enable"], "decommission": ["disable", "unpublish"]}
STEPS["expire"] = ["disable", "publish"]
STEPS["inspect"] = ["inspect"]
STEPS["adopt"] = ["verify_adoption"]


class PlatformError(Exception):
    def __init__(self, code, status=400, retryable=False):
        self.code, self.status, self.retryable = code, status, retryable
        super().__init__(code)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def decode(value):
    try:
        return json.loads(value) if isinstance(value, str) else value
    except (TypeError, ValueError):
        raise PlatformError("INVALID_SCHEMA")


def db_now():
    return frappe.db.sql("SELECT UTC_TIMESTAMP(6)")[0][0]


def insert(doctype, values, name=None):
    doc = frappe.get_doc({"doctype": doctype, **values})
    return doc.insert(ignore_permissions=True, set_name=name or str(uuid.uuid4()))


def audit(action, tenant=None, operation=None, outcome="Succeeded", reason=None, details=None):
    return insert("Platform Audit Log", {"tenant": tenant, "operation": operation,
        "principal": frappe.session.user, "action": action, "outcome": outcome, "reason": reason,
        "correlation_id": str(uuid.uuid4()), "recorded_at": db_now(), "details": details or {}})


def principal():
    user = frappe.session.user
    if user == "Guest" or not frappe.db.get_value("User", user, "enabled"):
        raise PlatformError("AUTH_REQUIRED", 401)
    if not is_admin() and "SHD Tenant Owner" not in frappe.get_roles(user):
        raise PlatformError("FORBIDDEN", 403)
    return user


def require_admin():
    principal()
    if not is_admin():
        raise PlatformError("FORBIDDEN", 403)


def owned_tenant(tenant_id, lock=False):
    principal()
    if not is_admin():
        membership = frappe.db.sql("SELECT name FROM `tabPlatform Membership` WHERE tenant=%s AND principal=%s AND membership_role='Owner' AND status='Active'" + (" LOCK IN SHARE MODE" if lock else ""), (tenant_id, frappe.session.user))
        if not membership: raise PlatformError("NOT_FOUND", 404)
    rows = frappe.db.sql("SELECT * FROM `tabPlatform Tenant` WHERE name=%s" + (" FOR UPDATE" if lock else ""), tenant_id, as_dict=True)
    if not rows:
        raise PlatformError("NOT_FOUND", 404)
    return frappe.get_doc({"doctype": "Platform Tenant", **rows[0]})


def atomic_intent(method, key, payload, operation):
    actor = principal()
    if not isinstance(key, str) or not KEY.fullmatch(key):
        raise PlatformError("INVALID_IDEMPOTENCY_KEY")
    receipt_id = digest([actor, method, key])
    body_hash = digest(payload)
    with command_mode():
        # INSERT's PK lock and the following row lock serialize duplicate intents.
        # Both the PK and composite unique constraint may report the collision.
        # A SQL upsert locks either conflict without running duplicate insert
        # hooks or converting the composite conflict into a Frappe 417.
        frappe.db.sql("""INSERT INTO `tabPlatform Request Receipt`
            (name,creation,modified,owner,modified_by,docstatus,idx,principal,method,idempotency_key,body_hash)
            VALUES (%s,UTC_TIMESTAMP(6),UTC_TIMESTAMP(6),%s,%s,0,0,%s,%s,%s,%s)
            ON DUPLICATE KEY UPDATE name=name""", (receipt_id,actor,actor,actor,method,key,body_hash))
        row = frappe.db.sql("SELECT * FROM `tabPlatform Request Receipt` WHERE name=%s FOR UPDATE", receipt_id, as_dict=True)[0]
        receipt = frappe.get_doc({"doctype": "Platform Request Receipt", **row})
        if receipt.body_hash != body_hash:
            raise PlatformError("IDEMPOTENCY_CONFLICT", 409)
        if receipt.response:
            response = decode(receipt.response)
            if response.get("tenant_id"):
                # Current reads matter here: a duplicate may have waited for a
                # concurrent commit after this request's RR snapshot started.
                owned_tenant(response["tenant_id"], lock=True)
            return response, int(receipt.http_status)
        response, status = operation()
        receipt.response, receipt.http_status = response, status
        receipt.save(ignore_permissions=True)
        return response, status


def object_payload(value, required, optional=()):
    value = decode(value)
    if not isinstance(value, dict) or set(value) - set(required) - set(optional) or not set(required) <= set(value):
        raise PlatformError("INVALID_SCHEMA")
    return value


def tenant_dto(doc):
    admin = is_admin()
    state = doc.lifecycle
    actions = []
    request = frappe.get_doc("Platform Onboarding Request", {"tenant": doc.name})
    # Frappe creation uses the Control site's local timezone, whereas audit
    # recorded_at is written with DB UTC. Use that authoritative registration
    # event rather than relabelling a naive local creation value as UTC.
    registered_at = frappe.db.get_value("Platform Audit Log", {"tenant": doc.name, "action": "request_tenant"}, "recorded_at")
    activated_at = doc.activated_at or frappe.db.get_value("Platform Audit Log", {"tenant": doc.name, "action": "complete_activate"}, "recorded_at")
    if admin:
        if state == "Requested" and request.status == "Requested": actions.extend(["confirm", "reject"])
        if state == "Ready": actions.append("activate")
        if state == "Active": actions.append("suspend")
        if state == "Suspended": actions.append("resume")
        if state == "Failed":
            actions.append("retry")
            if doc.provisioning_state in {"Failed", "ManualReview"}: actions.append("inspect")
            if doc.last_operation:
                last = frappe.db.get_value("Platform Provisioning Job", doc.last_operation, ["kind", "status"])
                if last == ("inspect", "Succeeded"): actions.append("adopt")
        if state in {"Ready", "Active", "Suspended", "Failed"}: actions.append("decommission")
        if state == "Active" and doc.activation_policy != "Approval": actions.append("renew")
    return {"tenant_id": doc.name, "slug": doc.slug, "display_name": doc.display_name,
            "activation_policy": doc.activation_policy or "Manual",
            "registered_at": str(registered_at) if registered_at else None, "activated_at": str(activated_at) if activated_at else None,
            "onboarding": {"status": request.status, "admin_email": request.admin_email or doc.principal,
                "contact_name": request.contact_name, "contact_phone": request.contact_phone,
                "requirements": request.requirements, "review_reason": request.review_reason,
                "reviewed_by": request.confirmed_by, "reviewed_at": str(request.confirmed_at) if request.confirmed_at else None},
            "owner": doc.principal, "lifecycle": state, "provisioning_state": doc.provisioning_state,
            "license_state": doc.license_state, "valid_until": str(doc.valid_until) if doc.valid_until else None,
            "version": doc.version, "generation": doc.generation, "product": "Smart HelpDesk",
            "modules": [f"M{i:02d}" for i in range(1, 11)], "actions": actions,
            "operation_id": doc.last_operation,
            "site_url": ("https://" + doc.canonical_host + ":" + str(frappe.conf.shd_platform_data_tls_port)) if state == "Active" and doc.license_state == "Active" and (not doc.valid_until or get_datetime(doc.valid_until) > db_now()) else None}


def request_tenant(payload, key):
    payload = object_payload(payload, ["slug", "display_name", "region", "profile"],
        ["activation_policy", "admin_email", "contact_name", "contact_phone", "requirements"])
    slug = payload["slug"]
    if not isinstance(slug, str) or not SLUG.fullmatch(slug) or slug in RESERVED or slug.endswith("-"):
        raise PlatformError("INVALID_SLUG")
    if not isinstance(payload["display_name"], str) or not 2 <= len(payload["display_name"].strip()) <= 100:
        raise PlatformError("INVALID_COMPANY")
    if payload["region"] != "local" or payload["profile"] != PROFILE:
        raise PlatformError("UNSUPPORTED_PROFILE")
    policy = payload.get("activation_policy", "Manual")
    if not isinstance(policy, str) or policy not in {"Manual", "Approval"}:
        raise PlatformError("INVALID_ACTIVATION_POLICY")
    contact = {}
    for field, maximum in (("admin_email", 140), ("contact_name", 100), ("contact_phone", 40), ("requirements", 2000)):
        value = payload.get(field, "")
        if not isinstance(value, str) or len(value) > maximum or any(ord(char) < 32 and char not in "\n\t" for char in value):
            raise PlatformError("INVALID_CONTACT")
        contact[field] = value.strip()
    if policy == "Approval":
        from frappe.utils import validate_email_address
        email = contact["admin_email"]
        if not email or email.casefold() != principal().casefold() or not validate_email_address(email, throw=False):
            raise PlatformError("INVALID_ADMIN_EMAIL")
        if len(contact["contact_name"]) < 2:
            raise PlatformError("CONTACT_NAME_REQUIRED")

    def create():
        rows = frappe.db.sql("SELECT capacity,status FROM `tabPlatform Pool` WHERE name=%s FOR UPDATE", frappe.conf.shd_platform_pool)
        if not rows or rows[0][1] != "Enabled":
            raise PlatformError("POOL_UNAVAILABLE", 503, True)
        if frappe.db.exists("Platform Tenant", {"slug": slug}):
            raise PlatformError("SLUG_UNAVAILABLE", 409)
        reservations = frappe.db.sql("""SELECT t.slug FROM `tabPlatform Tenant` t
            LEFT JOIN `tabPlatform Onboarding Request` r ON r.tenant=t.name
            WHERE t.lifecycle!='Archived' AND (r.status IS NULL OR r.status!='Rejected') FOR UPDATE""", pluck=True)
        if len(reservations) >= rows[0][0]:
            raise PlatformError("POOL_CAPACITY_REACHED", 429)
        if slug in reservations:
            raise PlatformError("SLUG_UNAVAILABLE", 409)
        try:
            doc = insert("Platform Tenant", {"slug": slug, "display_name": payload["display_name"].strip(),
                "principal": frappe.session.user, "region": "local", "profile": PROFILE, "lifecycle": "Requested",
                "activation_policy": policy,
                "provisioning_state": "Pending", "license_state": "Pending", "version": 1, "generation": 1,
                "canonical_host": slug + "." + frappe.conf.shd_platform_domain_suffix})
        except frappe.DuplicateEntryError:
            raise PlatformError("SLUG_UNAVAILABLE", 409)
        insert("Platform Membership", {"tenant": doc.name, "principal": frappe.session.user,
               "membership_role": "Owner", "status": "Active"})
        insert("Platform Onboarding Request", {"tenant": doc.name, "principal": frappe.session.user,
               "status": "Requested", "request_hash": digest(payload), **contact})
        audit("request_tenant", doc.name, details={"profile": PROFILE})
        return {"tenant_id": doc.name, "tenant": tenant_dto(doc)}, 201
    return atomic_intent("request_tenant", key, payload, create)


def enqueue(doc, kind, reason, extra=None):
    if doc.last_operation:
        prior = frappe.get_doc("Platform Provisioning Job", doc.last_operation)
        if prior.status in {"Queued", "Running"}:
            raise PlatformError("OPERATION_IN_PROGRESS", 409)
    binding = frappe.get_doc("Platform Site Binding", doc.binding)
    payload = {"tenant_id": doc.name, "binding_id": binding.name, "site_key": binding.site_key,
               "generation": doc.generation, "profile": doc.profile, "company": doc.display_name,
               "owner_email": doc.principal, "pool": binding.pool, "kind": kind}
    if doc.activation_policy == "Approval":
        payload["activation_policy"] = "Approval"
    if extra: payload.update(extra)
    job = insert("Platform Provisioning Job", {"tenant": doc.name, "kind": kind, "status": "Queued",
        "step": STEPS[kind][0], "desired_hash": digest(payload), "payload": payload,
        "generation": doc.generation, "fence": 0, "attempts": 0, "receipts": {}})
    doc.last_operation = job.name
    audit("queue_" + kind, doc.name, job.name, reason=reason)
    return job


def lifecycle(payload, key):
    payload = object_payload(payload, ["tenant_id", "kind", "expected_version", "reason"], ["valid_until", "reference", "adoption_hash"])
    require_admin()
    kind = payload["kind"]
    if kind not in {"confirm", "reject", "activate", "suspend", "resume", "retry", "renew", "decommission", "inspect", "adopt"}:
        raise PlatformError("INVALID_OPERATION")
    if not isinstance(payload["reason"], str) or not 5 <= len(payload["reason"].strip()) <= 500:
        raise PlatformError("REASON_REQUIRED")
    if not isinstance(payload["expected_version"], int) or isinstance(payload["expected_version"], bool):
        raise PlatformError("INVALID_VERSION")

    def change():
        doc = owned_tenant(payload["tenant_id"], lock=True)
        if doc.version != payload["expected_version"]:
            raise PlatformError("VERSION_CONFLICT", 409)
        if kind not in tenant_dto(doc)["actions"]:
            raise PlatformError("INVALID_TRANSITION", 409)
        reason = payload["reason"].strip()
        if payload.get("valid_until"):
            try:
                until = datetime.fromisoformat(str(payload["valid_until"]).replace("Z", "+00:00"))
                if until.tzinfo is None:
                    raise ValueError("UTC offset required")
                until = until.astimezone(timezone.utc).replace(tzinfo=None)
            except (TypeError, ValueError):
                raise PlatformError("INVALID_VALID_UNTIL")
            if until <= db_now():
                raise PlatformError("INVALID_VALID_UNTIL")
        else:
            until = doc.valid_until
        job = None
        if kind in {"confirm", "reject"}:
            onboarding = frappe.get_doc("Platform Onboarding Request", {"tenant": doc.name})
            if onboarding.status != "Requested":
                raise PlatformError("INVALID_TRANSITION", 409)
            onboarding.status = "Rejected" if kind == "reject" else "Verified"
            onboarding.confirmed_by, onboarding.confirmed_at = frappe.session.user, db_now()
            onboarding.review_reason = reason
            onboarding.save(ignore_permissions=True)
        if kind == "reject":
            pass  # Review is separate from tenant lifecycle; no binding/job created.
        elif kind == "confirm":
            binding = insert("Platform Site Binding", {"tenant": doc.name, "pool": frappe.conf.shd_platform_pool,
                "generation": doc.generation, "site_key": doc.canonical_host,
                "resource_ref": "tenant:" + doc.name, "status": "Allocated"})
            doc.binding = binding.name
            doc.lifecycle, doc.provisioning_state = "Verified", "Queued"
            job = enqueue(doc, "provision", reason)
        elif kind == "retry":
            failed = frappe.get_doc("Platform Provisioning Job", doc.last_operation)
            if failed.status != "Failed":
                raise PlatformError("MANUAL_REVIEW_REQUIRED", 409)
            failed.status, failed.error_code, failed.next_retry_at = "Queued", None, None
            failed.save(ignore_permissions=True)
            job = failed
            doc.lifecycle = "Provisioning" if failed.kind == "provision" else doc.lifecycle
            if failed.kind == "provision": doc.provisioning_state = "Queued"
            audit("retry", doc.name, job.name, reason=reason)
        elif kind == "inspect":
            job = enqueue(doc, "inspect", reason)
        elif kind == "adopt":
            inspection = frappe.get_doc("Platform Provisioning Job", doc.last_operation)
            snapshot = (decode(inspection.receipts) or {}).get("inspect", {}).get("snapshot_hash")
            if inspection.kind != "inspect" or inspection.status != "Succeeded" or not snapshot or payload.get("adoption_hash") != snapshot:
                raise PlatformError("ADOPTION_REVIEW_REQUIRED", 409)
            job = enqueue(doc, "adopt", reason, {"adoption_hash": snapshot})
        elif kind in {"activate", "resume", "renew"}:
            if doc.provisioning_state != "Ready":
                raise PlatformError("SITE_NOT_READY", 409)
            if until and get_datetime(until) <= db_now():
                raise PlatformError("LICENSE_EXPIRED", 409)
            insert("Platform License Event", {"tenant": doc.name, "action": kind, "before_state": doc.license_state,
                "after_state": "Active", "effective_at": db_now(), "valid_until": until,
                "reference": str(payload.get("reference") or "")[:140], "reason": reason, "confirmed_by": frappe.session.user})
            doc.license_state, doc.valid_until = "Active", until
            job = enqueue(doc, kind, reason)
        elif kind == "suspend":
            insert("Platform License Event", {"tenant": doc.name, "action": kind, "before_state": doc.license_state,
                "after_state": "Suspended", "effective_at": db_now(), "reason": reason, "confirmed_by": frappe.session.user})
            doc.license_state = "Suspended"
            job = enqueue(doc, kind, reason)
        else:
            doc.license_state = "Revoked"
            doc.lifecycle = "Decommissioning"
            job = enqueue(doc, "decommission", reason)
        doc.version += 1
        doc.save(ignore_permissions=True)
        audit(kind, doc.name, job.name if job else None, reason=reason)
        return {"tenant_id": doc.name, "operation_id": job.name if job else None, "tenant": tenant_dto(doc)}, 202 if job else 200
    return atomic_intent("request_operation", key, payload, change)


def get_operation(operation_id):
    principal()
    if not frappe.db.exists("Platform Provisioning Job", operation_id):
        raise PlatformError("NOT_FOUND", 404)
    doc = frappe.get_doc("Platform Provisioning Job", operation_id)
    owned_tenant(doc.tenant)
    result = {"operation_id": doc.name, "tenant_id": doc.tenant, "kind": doc.kind, "status": doc.status,
            "step": doc.step, "attempts": doc.attempts, "error_code": doc.error_code,
            "next_retry_at": str(doc.next_retry_at) if doc.next_retry_at else None,
            "completed_steps": list(decode(doc.receipts) or {})}
    if is_admin() and doc.kind == "inspect" and doc.status == "Succeeded":
        inspected = decode(doc.receipts)["inspect"]
        result["inspection"] = {key: inspected[key] for key in ("snapshot_hash", "business_counts")}
    return result
