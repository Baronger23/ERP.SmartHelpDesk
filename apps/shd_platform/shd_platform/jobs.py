"""Durable DB-polled jobs, fenced attempts and an allowlisted executor client."""
import hashlib
import hmac
import json
import os
import secrets
import socket
import time
import traceback
from datetime import timedelta
from pathlib import Path

import frappe
from shd_platform.security import command_mode
from shd_platform.service import STEPS, audit, db_now, decode, digest, insert, enqueue


def locked_job(operation_id, fence):
    rows = frappe.db.sql("SELECT * FROM `tabPlatform Provisioning Job` WHERE name=%s FOR UPDATE", operation_id, as_dict=True)
    if not rows: raise RuntimeError("STALE_FENCE")
    job = frappe.get_doc({"doctype": "Platform Provisioning Job", **rows[0]})
    if job.status != "Running" or job.fence != fence or not job.lease_until or job.lease_until <= db_now():
        raise RuntimeError("STALE_FENCE")
    return job


def claim():
    rows = frappe.db.sql("""SELECT * FROM `tabPlatform Provisioning Job`
        WHERE (status='Queued' AND (next_retry_at IS NULL OR next_retry_at<=UTC_TIMESTAMP(6)))
        OR (status='Running' AND lease_until<UTC_TIMESTAMP(6))
        ORDER BY creation,name LIMIT 1 FOR UPDATE SKIP LOCKED""", as_dict=True)
    if not rows:
        frappe.db.rollback()
        return None
    with command_mode():
        job = frappe.get_doc({"doctype": "Platform Provisioning Job", **rows[0]})
        tenant = frappe.get_doc("Platform Tenant", job.tenant)
        if job.name != tenant.last_operation or job.generation != tenant.generation or job.desired_hash != digest(decode(job.payload)):
            job.status, job.error_code = "ManualReview", "MANIFEST_MISMATCH"
            job.save(ignore_permissions=True)
            audit("claim_rejected", job.tenant, job.name, outcome="ManualReview")
            frappe.db.commit()
            return None
        if job.status == "Running":
            prior = frappe.get_doc("Platform Operation Attempt", {"operation": job.name, "attempt": job.attempts})
            prior.status, prior.finished_at = "LeaseLost", db_now()
            prior.save(ignore_permissions=True)
            if job.attempts >= 5:
                job.status, job.error_code, job.lease_until = "Failed", "RECOVERY_BUDGET_EXHAUSTED", None
                job.save(ignore_permissions=True)
                tenant.lifecycle = "Failed"
                if job.kind == "provision": tenant.provisioning_state = "Failed"
                tenant.version += 1
                tenant.save(ignore_permissions=True)
                audit("recovery_budget_exhausted", job.tenant, job.name, outcome="Failed")
                frappe.db.commit()
                return None
        job.status, job.fence, job.attempts = "Running", job.fence + 1, job.attempts + 1
        job.lease_until, job.next_retry_at = db_now() + timedelta(seconds=900), None
        job.save(ignore_permissions=True)
        insert("Platform Operation Attempt", {"tenant": job.tenant, "operation": job.name,
            "attempt": job.attempts, "fence": job.fence, "status": "Running", "started_at": db_now()})
        event = {"operation": job.name, "attempt": job.attempts}
        insert("Platform Usage Event", {"tenant": job.tenant, "producer": "provisioning-worker",
            "event_id": job.name + ":" + str(job.attempts), "metric": "provisioning_attempt", "quantity": 1,
            "occurred_at": db_now(), "recorded_at": db_now(), "body_hash": digest(event)})
        if job.kind == "provision":
            tenant.lifecycle, tenant.provisioning_state = "Provisioning", "Running"
            tenant.save(ignore_permissions=True)
        audit("claim", job.tenant, job.name, details={"fence": job.fence, "attempt": job.attempts})
        frappe.db.commit()
        return job.name, job.fence


def signature(key, payload):
    return hmac.new(key, json.dumps(payload, sort_keys=True, separators=(",", ":")).encode(), hashlib.sha256).hexdigest()


def call_executor(operation_id, fence, step):
    # Paths and key are process configuration, never fields accepted from HTTP.
    key = Path(frappe.conf.shd_platform_executor_key_file).read_bytes()
    payload = {"operation_id": operation_id, "fence": fence, "verb": step,
               "audience": "shd-platform-executor-v1", "expires_at": int(time.time()) + 120,
               "nonce": secrets.token_hex(16)}
    envelope = {"payload": payload, "signature": signature(key, payload)}
    with socket.socket(socket.AF_UNIX) as client:
        client.settimeout(920)
        client.connect(frappe.conf.shd_platform_executor_socket)
        client.sendall(json.dumps(envelope).encode() + b"\n")
        raw = client.makefile("rb").readline(65537)
    if len(raw) > 65536:
        raise RuntimeError("INVALID_EXECUTOR_RESPONSE")
    response = json.loads(raw)
    data = response["payload"]
    if not hmac.compare_digest(signature(key, data), response["signature"]) or data.get("nonce") != payload["nonce"]:
        raise RuntimeError("INVALID_EXECUTOR_RESPONSE")
    if not data.get("ok"):
        raise RuntimeError(data.get("error_code", "EXECUTOR_FAILED"))
    if data["result"].pop("_synthetic_worker_crash", False):
        if not frappe.conf.shd_platform_synthetic:
            raise RuntimeError("INVALID_EXECUTOR_RESPONSE")
        os._exit(97)  # Synthetic fault after effect, before finish_step commit.
    return data["result"]


def finish_step(operation_id, fence, step, result):
    with command_mode():
        job = locked_job(operation_id, fence)
        receipts = decode(job.receipts) or {}
        receipts[step] = result
        job.receipts = receipts
        steps = STEPS[job.kind]
        job.step = steps[steps.index(step) + 1] if steps.index(step) + 1 < len(steps) else "complete"
        job.lease_until = db_now() + timedelta(seconds=900)
        job.save(ignore_permissions=True)
        audit("step_" + step, job.tenant, job.name, details={"fence": fence, "receipt_hash": digest(result)})
        frappe.db.commit()


def complete(operation_id, fence):
    with command_mode():
        job = locked_job(operation_id, fence)
        tenant = frappe.get_doc("Platform Tenant", job.tenant)
        binding = frappe.get_doc("Platform Site Binding", tenant.binding)
        if job.kind in {"provision", "adopt"}:
            tenant.lifecycle, tenant.provisioning_state, binding.status = "Ready", "Ready", "Ready"
            receipts = decode(job.receipts)
            verified = receipts["verify_adoption" if job.kind == "adopt" else "verify"]
            binding.db_identity = verified["db_identity"]
            binding.release_digest = verified["release_digest"]
            insert("Platform Usage Event", {"tenant": tenant.name, "producer": "provisioning-worker",
                "event_id": "site:" + binding.name, "metric": "site_count", "quantity": 1,
                "occurred_at": db_now(), "recorded_at": db_now(), "body_hash": digest({"binding": binding.name})})
        elif job.kind == "inspect":
            pass  # Read-only inspection never activates or marks a site ready.
        elif job.kind in {"activate", "resume", "renew"}:
            tenant.lifecycle, binding.status = "Active", "Published"
            if job.kind == "activate" and not tenant.activated_at:
                tenant.activated_at = db_now()
        elif job.kind in {"suspend", "expire"}:
            tenant.lifecycle = "Suspended"
        else:
            tenant.lifecycle, binding.status = "Archived", "Retired"
        tenant.version += 1
        tenant.save(ignore_permissions=True)
        binding.save(ignore_permissions=True)
        job.status, job.error_code, job.lease_until = "Succeeded", None, None
        job.save(ignore_permissions=True)
        attempt = frappe.get_doc("Platform Operation Attempt", {"operation": job.name, "attempt": job.attempts})
        attempt.status, attempt.finished_at = "Succeeded", db_now()
        attempt.save(ignore_permissions=True)
        audit("complete_" + job.kind, job.tenant, job.name, details={"fence": fence})
        if job.kind in {"provision", "adopt"} and tenant.activation_policy == "Approval":
            request = frappe.get_doc("Platform Onboarding Request", {"tenant": tenant.name})
            if request.status != "Verified" or not request.confirmed_by:
                raise RuntimeError("APPROVAL_REQUIRED")
            reason = "Automatic activation after approved onboarding and verified provisioning"
            insert("Platform License Event", {"tenant": tenant.name, "action": "activate",
                "before_state": tenant.license_state, "after_state": "Active", "effective_at": db_now(),
                "reason": reason, "confirmed_by": request.confirmed_by})
            tenant.license_state, tenant.valid_until = "Active", None
            # Parent success and child intent commit together. Recovery before
            # commit repeats both; after commit the durable child is claimable.
            enqueue(tenant, "activate", reason)
            tenant.save(ignore_permissions=True)
        frappe.db.commit()


def fail(operation_id, fence, code):
    with command_mode():
        job = locked_job(operation_id, fence)
        permanent = code in {"OWNERSHIP_MISMATCH", "MANIFEST_MISMATCH", "UNSUPPORTED_PROFILE", "INVALID_EXECUTOR_REQUEST", "RELEASE_MISMATCH", "PARTIAL_IMPORT_REQUIRES_REVIEW", "UNEXPECTED_BOOTSTRAP_DATA", "ADOPTION_SNAPSHOT_CHANGED"}
        retry = not permanent and job.attempts < 5
        job.status = "ManualReview" if permanent else ("Queued" if retry else "Failed")
        job.error_code, job.lease_until = code, None
        job.next_retry_at = db_now() + timedelta(seconds=min(300, 2 ** job.attempts) + secrets.randbelow(3)) if retry else None
        job.save(ignore_permissions=True)
        attempt = frappe.get_doc("Platform Operation Attempt", {"operation": job.name, "attempt": job.attempts})
        attempt.status, attempt.error_code, attempt.finished_at = "Failed", code, db_now()
        attempt.save(ignore_permissions=True)
        if not retry:
            tenant = frappe.get_doc("Platform Tenant", job.tenant)
            tenant.lifecycle = "Failed"
            if job.kind == "provision": tenant.provisioning_state = "ManualReview" if permanent else "Failed"
            tenant.version += 1
            tenant.save(ignore_permissions=True)
        audit("attempt_failed", job.tenant, job.name, outcome=job.status, details={"code": code, "fence": fence})
        frappe.db.commit()


def reconcile_expiry():
    rows = frappe.db.sql("""SELECT name FROM `tabPlatform Tenant`
        WHERE lifecycle='Active' AND license_state='Active' AND valid_until<=UTC_TIMESTAMP(6)
        ORDER BY name LIMIT 1 FOR UPDATE SKIP LOCKED""")
    if not rows:
        frappe.db.rollback()
        return
    with command_mode():
        tenant = frappe.get_doc("Platform Tenant", rows[0][0])
        if tenant.last_operation and frappe.db.get_value("Platform Provisioning Job", tenant.last_operation, "status") in {"Queued", "Running"}:
            frappe.db.rollback()
            return
        before = tenant.license_state
        tenant.license_state = "Expired"
        tenant.version += 1
        job = enqueue(tenant, "expire", "Confirmed license validity elapsed (UTC)")
        tenant.save(ignore_permissions=True)
        insert("Platform License Event", {"tenant": tenant.name, "action": "expire", "before_state": before,
            "after_state": "Expired", "effective_at": db_now(), "valid_until": tenant.valid_until,
            "reason": "Confirmed license validity elapsed (UTC)", "confirmed_by": frappe.session.user})
        audit("license_expired", tenant.name, job.name)
        frappe.db.commit()


def run_one():
    reconcile_expiry()
    acquired = claim()
    if not acquired:
        return False
    operation_id, fence = acquired
    try:
        job = frappe.get_doc("Platform Provisioning Job", operation_id)
        receipts = decode(job.receipts) or {}
        for step in STEPS[job.kind]:
            if step in receipts:
                continue
            result = call_executor(operation_id, fence, step)
            finish_step(operation_id, fence, step, result)
        complete(operation_id, fence)
    except Exception as exc:
        traceback.print_exc()  # Private worker log; only the code enters DTOs.
        frappe.db.rollback()
        code = str(exc) if isinstance(exc, RuntimeError) and str(exc).replace("_", "").isalnum() and str(exc).isupper() else "EXECUTOR_UNAVAILABLE"
        try:
            fail(operation_id, fence, code)
        except RuntimeError:
            frappe.db.rollback()  # A successor owns this operation; no stale receipt.
    return True
