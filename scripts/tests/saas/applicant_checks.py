"""Real HTTPS/native applicant acceptance; only owned synthetic local resources.

Mailbox keys/passwords stay under runtime/operator. This is not browser or
SMTP-delivery evidence. Retains failed runs and never drops a site.
"""
import argparse
import hashlib
import json
import secrets
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts/demo"))
from saas import database, load
from localio import atomic_json
from platform_client import PlatformClient
from workspace_common import Evidence


def run(runtime, evidence):
    root, marker, _, _ = load(runtime)
    client = PlatformClient(root)
    e = Evidence(evidence, ["FP02"], "native/http", {"runtime": str(root), "mail": "private-local-native-link"})
    state_path = root / "operator" / ("applicant-acceptance-" + Path(evidence).name + ".json")
    if state_path.exists():
        raise ValueError("APPLICANT_ACCEPTANCE_ALREADY_EXECUTED_USE_NEW_FIXTURE")
    tag = secrets.token_hex(4)
    email = "applicant-" + tag + "@showcase.example"
    password = secrets.token_urlsafe(32)
    state = {"owner": "FP02-applicant-acceptance", "email": email, "password": password}
    atomic_json(state_path, state)
    error = None
    try:
        guest = client.session()
        def call(method, payload, session=guest):
            return session.post(client.base + "/api/method/" + method, json=payload, timeout=45)
        boot = guest.get(client.base + "/api/method/shd_platform.api.v1.bootstrap", timeout=30).json()["message"]["data"]
        e.check("FP02-signup-enabled", boot["signup_available"] and not boot["can_register"], "Guest can request verification, cannot request a tenant", {"signup_available": boot["signup_available"], "can_register": boot["can_register"]})
        response = call("shd_platform.applicants.register", {"email": email, "full_name": "Nguyễn Minh Demo"})
        e.check("FP02-register", response.status_code == 200 and response.json()["message"]["status"] == "verification_required", "Native signup sends a private local verification link", {"http": response.status_code})
        with database(root, marker, "control", marker["control_site"]) as f:
            user = f.get_doc("User", email)
            pending = user.shd_applicant and not user.shd_applicant_verified_at and "SHD Tenant Owner" not in f.get_roles(email)
            mailbox = Path(f.get_site_path("private", "applicant-mailbox", hashlib.sha256(email.encode()).hexdigest() + ".json"))
            mail = json.loads(mailbox.read_text())
            key = parse_qs(urlsplit(mail["link"]).query)["key"][0]
            e.check("FP02-pending-unprivileged", bool(pending) and bool(user.reset_password_key), "Pending applicant has a hashed native key and no Owner role", {"pending": bool(pending), "native_key_hashed": user.reset_password_key != key, "private_mailbox": mailbox.stat().st_mode & 0o777 == 0o600})
            before = f.db.count("User")
        response = call("shd_platform.applicants.register", {"email": email, "full_name": "Nguyễn Minh Demo"})
        with database(root, marker, "control", marker["control_site"]) as f:
            e.check("FP02-duplicate", response.status_code == 200 and f.db.count("User") == before, "Duplicate registration has generic response and creates no duplicate user", {"http": response.status_code, "user_count_unchanged": f.db.count("User") == before})
        response = call("shd_platform.applicants.complete", {})
        e.check("FP02-guest-complete-denied", response.status_code in (401, 403), "Guest cannot complete verification", {"http": response.status_code})
        response = call("frappe.core.doctype.user.user.update_password", {"key": "invalid-synthetic-key", "new_password": password})
        e.check("FP02-invalid-key", response.status_code == 410, "Native password reset rejects an invalid key", {"http": response.status_code})
        response = call("frappe.core.doctype.user.user.update_password", {"key": key, "new_password": password})
        e.check("FP02-native-verification", response.status_code == 200, "Native one-time reset creates an authenticated session", {"http": response.status_code})
        boot = guest.get(client.base + "/api/method/shd_platform.api.v1.bootstrap", timeout=30).json()["message"]["data"]
        guest.headers["X-Frappe-CSRF-Token"] = boot["csrf_token"]
        response = call("shd_platform.applicants.complete", {})
        e.check("FP02-complete", response.status_code == 200, "Only natively verified applicant receives Owner role", {"http": response.status_code})
        boot = guest.get(client.base + "/api/method/shd_platform.api.v1.bootstrap", timeout=30).json()["message"]["data"]
        guest.headers["X-Frappe-CSRF-Token"] = boot["csrf_token"]
        e.check("FP02-owner-ready", boot["user"] == email and boot["can_register"] and boot["full_name"] == "Nguyễn Minh Demo", "Verified applicant can submit a company request with their display name", {"can_register": boot["can_register"], "display_name_correct": boot["full_name"] == "Nguyễn Minh Demo"})
        replay = client.session()
        response = call("frappe.core.doctype.user.user.update_password", {"key": key, "new_password": password}, replay)
        e.check("FP02-key-single-use", response.status_code == 410, "Consumed native verification key cannot be replayed", {"http": response.status_code})
        payload = {"slug": "fp02-" + tag, "display_name": "Doanh nghiệp Đăng ký Demo " + tag,
                   "region": "local", "profile": "vn-vnd-1", "activation_policy": "Approval",
                   "admin_email": email, "contact_name": "Nguyễn Minh Demo"}
        code, dto, err = client.rpc(guest, "request_tenant", {"payload": payload, "idempotency_key": "fp02-" + tag}, True)
        e.check("FP02-request-review", code == 201 and dto["tenant"]["onboarding"]["status"] == "Requested", "Company request waits for manual Platform Admin approval", {"http": code, "error": err, "tenant_id": dto and dto["tenant_id"]})
        state.update(tenant_id=dto["tenant_id"], slug=payload["slug"])
        atomic_json(state_path, state)
        code, _, err = client.action(guest, dto["tenant_id"], "confirm")
        e.check("FP02-owner-approval-denied", code == 403, "Applicant cannot approve their own company", {"http": code, "error": err})
        admin = client.session("admin")
        code, operation, err = client.action(admin, dto["tenant_id"], "confirm")
        e.check("FP02-admin-approval", code in (200, 202), "Platform Admin approves through unchanged P5 command", {"http": code, "error": err})
        op = client.wait(admin, operation["operation_id"])
        # P5 chains activation after provisioning; wait for authoritative tenant state.
        import time
        deadline = time.monotonic() + 240
        tenant = client.tenant(admin, dto["tenant_id"])
        while tenant["lifecycle"] != "Active" and time.monotonic() < deadline:
            time.sleep(2)
            tenant = client.tenant(admin, dto["tenant_id"])
        e.check("FP02-active", op["status"] == "Succeeded" and tenant["lifecycle"] == "Active" and tenant["site_url"], "Existing worker provisions, verifies health and activates the site", {"operation": op["status"], "lifecycle": tenant["lifecycle"], "site_url": tenant["site_url"]})
        with database(root, marker, "data", payload["slug"] + "." + marker["domain_suffix"]) as f:
            counts = {dt: f.db.count(dt) for dt in ("Customer", "SHD Equipment", "SHD Request", "Sales Invoice")}
            e.check("FP02-no-automatic-showcase", all(n == 0 for n in counts.values()), "Ordinary approved tenant contains no showcase business records", counts)
    except Exception as exc:
        error = exc
        import traceback
        (root / "operator/applicant-acceptance-failure-private.txt").write_text(traceback.format_exc())
    finally:
        client.close()
        e.finish("applicant_checks.py --runtime <owned-local-demo> --evidence <external-run>", error,
                 ["HTTP/native only; no browser screenshots or external SMTP delivery", "Security review and final integrated acceptance remain separate"])
    if error:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args()
    run(args.runtime, args.evidence)
