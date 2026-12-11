"""Pool-scoped Unix executor. HTTP clients cannot select scripts, paths or SQL."""
import argparse
import fcntl
import hashlib
import hmac
import grp
import json
import os
import secrets
import signal
import socketserver
import time
import traceback
from datetime import timezone
from pathlib import Path

import frappe
from ingress import health, publish
from localio import REPO, atomic_json, owned, run, source_digest
from shd_platform.jobs import signature
from shd_platform.service import STEPS, db_now, decode, digest


def validate_job(root, marker, payload, check_expiry=True):
    if set(payload) != {"operation_id", "fence", "verb", "audience", "expires_at", "nonce"}:
        raise RuntimeError("INVALID_EXECUTOR_REQUEST")
    if payload["audience"] != "shd-platform-executor-v1" or (check_expiry and not time.time() <= payload["expires_at"] <= time.time() + 125):
        raise RuntimeError("INVALID_EXECUTOR_REQUEST")
    job = frappe.get_doc("Platform Provisioning Job", payload["operation_id"])
    if job.status != "Running" or job.fence != payload["fence"] or not job.lease_until or job.lease_until <= db_now():
        raise RuntimeError("STALE_FENCE")
    intent = decode(job.payload)
    tenant = frappe.get_doc("Platform Tenant", job.tenant)
    binding = frappe.get_doc("Platform Site Binding", tenant.binding)
    expected_site = tenant.slug + "." + marker["domain_suffix"]
    if (job.name != tenant.last_operation or job.desired_hash != digest(intent) or binding.site_key != expected_site or binding.tenant != tenant.name
        or intent["binding_id"] != binding.name or intent["site_key"] != expected_site or binding.pool != marker["pool"]
        or job.generation != tenant.generation or intent["generation"] != binding.generation
        or intent["company"] != tenant.display_name or intent["owner_email"] != tenant.principal
        or intent.get("activation_policy") != ("Approval" if tenant.activation_policy == "Approval" else None)):
        raise RuntimeError("OWNERSHIP_MISMATCH")
    if payload["verb"] not in STEPS[job.kind] or payload["verb"] != job.step:
        raise RuntimeError("INVALID_EXECUTOR_REQUEST")
    if not frappe.db.get_value("User", tenant.principal, "enabled"):
        raise RuntimeError("OWNER_DISABLED")
    return job, tenant, binding, intent


def resource(root, marker, job, tenant, binding, intent, allocate=False):
    path = root / "broker/resources" / (binding.name + ".json")
    expected = {"tenant_id": tenant.name, "binding_id": binding.name, "generation": tenant.generation,
        "site_key": binding.site_key, "tenant_slug": tenant.slug, "profile": tenant.profile,
        "company": tenant.display_name, "owner_email": tenant.principal}
    if tenant.activation_policy == "Approval":
        expected["activation_policy"] = "Approval"
    if not path.exists():
        if not allocate: raise RuntimeError("SITE_NOT_ALLOCATED")
        broker = json.loads((root / "broker/db-broker.json").read_text())
        expected["db_name"] = broker["db_prefix"] + hashlib.sha256(binding.name.encode()).hexdigest()[:16]
        secret = {"administrator_password": secrets.token_urlsafe(32), "tenant_password": secrets.token_urlsafe(28),
                  "db_password": secrets.token_urlsafe(32), "ingress_secret": secrets.token_urlsafe(40)}
        atomic_json(root / "broker/secrets" / (binding.name + ".json"), secret)
        expected["checkpoints"] = {}
        atomic_json(path, expected)
    saved = json.loads(path.read_text())
    if any(saved.get(key) != value for key, value in expected.items() if key not in {"db_name", "checkpoints"}):
        raise RuntimeError("OWNERSHIP_MISMATCH")
    target = root / "data/sites" / saved["site_key"]
    if target.is_symlink() or target.resolve().parent != (root / "data/sites").resolve():
        raise RuntimeError("OWNERSHIP_MISMATCH")
    return path, saved


def step(root, marker, request):
    # Serialize all effects for one binding. A new lease can reconcile an
    # already-completed effect only after the predecessor releases this lock.
    job, tenant, binding, intent = validate_job(root, marker, request)
    with (root / "broker/resources" / (binding.name + ".lock")).open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        frappe.db.rollback()  # Refresh RR snapshot after waiting for the writer.
        job, tenant, binding, intent = validate_job(root, marker, request)
        verb = request["verb"]
        path, record = resource(root, marker, job, tenant, binding, intent, allocate=verb == "allocate")
        if marker.get("release_digest") and marker["release_digest"] != source_digest():
            raise RuntimeError("RELEASE_MISMATCH")
        faults_path = root / "broker/faults.json"
        faults = json.loads(faults_path.read_text()) if marker["synthetic"] and faults_path.exists() else {}
        if faults.get("fail_before") == verb:
            faults.pop("fail_before"); atomic_json(faults_path, faults)
            raise RuntimeError("INJECTED_TRANSIENT_FAILURE")
        if verb == "allocate":
            result = {"binding_id": binding.name, "site_key": binding.site_key, "generation": binding.generation}
        elif verb in {"install", "bootstrap", "verify", "inspect", "verify_adoption"}:
            output = root / "broker/resources" / (binding.name + "-" + verb + "-result.json")
            output.unlink(missing_ok=True)
            try:
                run([root / "data/env/bin/python", REPO / "infra/provisioning-executor/site_action.py", verb],
                    root / "data/sites", root / "logs" / (binding.name + "-" + verb + "-private.txt"),
                    input_json={"runtime": str(root), "resource": record, "initial": job.kind == "provision", "adoption_hash": intent.get("adoption_hash"), "result_path": str(output)},
                    env={**os.environ, "FRAPPE_BENCH_ROOT": str(root / "data"), "AWS_EC2_METADATA_DISABLED": "true"})
            except RuntimeError:
                if output.is_file(): raise RuntimeError(json.loads(output.read_text()).get("error_code", "ACTION_FAILED"))
                raise
            result = json.loads(output.read_text())
            from permissions import site_permissions
            site_permissions(root, binding.site_key)
        elif verb in {"publish", "unpublish"}:
            def desired_entries():
                latest_job, latest_tenant, _, _ = validate_job(root, marker, request, check_expiry=False)
                rows = frappe.get_all("Platform Tenant", filters={"binding": ["is", "set"]}, fields=["name", "binding", "lifecycle", "license_state", "generation", "version", "valid_until"])
                entries = []
                for other in rows:
                    if other.name == latest_tenant.name:
                        if verb == "unpublish": continue
                        enabled = latest_job.kind in {"activate", "resume"}
                    elif other.lifecycle in {"Active", "Suspended"}:
                        enabled = other.lifecycle == "Active" and other.license_state == "Active" and (not other.valid_until or other.valid_until > db_now())
                    else: continue
                    target = frappe.get_doc("Platform Site Binding", other.binding)
                    if target.pool != marker["pool"]: continue
                    entries.append({"tenant_id": other.name, "site_key": target.site_key, "generation": other.generation,
                        "policy_version": other.version, "enabled": enabled})
                return sorted(entries, key=lambda x: x["site_key"])
            result = publish(root, marker, desired_entries, job.name, job.fence)
        elif verb in {"enable", "disable"}:
            enabled = verb == "enable"
            if enabled and (tenant.provisioning_state != "Ready" or tenant.license_state != "Active"
                    or (tenant.valid_until and tenant.valid_until <= db_now())):
                raise RuntimeError("LICENSE_NOT_ACTIVE")
            output = root / "broker/resources" / (binding.name + "-policy-result.json")
            until = tenant.valid_until.replace(tzinfo=timezone.utc).isoformat() if tenant.valid_until else None
            run([root / "data/env/bin/python", REPO / "infra/provisioning-executor/site_action.py", "policy"],
                root / "data/sites", root / "logs" / (binding.name + "-policy-private.txt"),
                input_json={"runtime": str(root), "resource": record, "result_path": str(output),
                    "policy": {"enabled": enabled, "version": tenant.version,
                               "license_state": tenant.license_state, "valid_until": until}},
                env={**os.environ, "FRAPPE_BENCH_ROOT": str(root / "data")})
            result = json.loads(output.read_text())
            from permissions import site_permissions
            site_permissions(root, binding.site_key)
            if enabled:
                try:
                    health(root, marker, binding.site_key, marker["data_port"], 200)
                    if record.get("activation_policy") == "Approval":
                        for surface_path in ("/portal/requests", "/ops/service", "/tech/schedule"):
                            health(root, marker, binding.site_key, marker["data_port"], 200, path=surface_path)
                        result["surface_health_checks"] = ["/portal/requests", "/ops/service", "/tech/schedule"]
                except Exception:
                    # An unknown health outcome must not leave a newly enabled
                    # tenant serving requests while its operation is failed.
                    run([root / "data/env/bin/python", REPO / "infra/provisioning-executor/site_action.py", "policy"],
                        root / "data/sites", root / "logs" / (binding.name + "-policy-private.txt"),
                        input_json={"runtime": str(root), "resource": record, "result_path": str(output),
                            "policy": {"enabled": False, "version": tenant.version,
                                       "license_state": tenant.license_state, "valid_until": until}},
                        env={**os.environ, "FRAPPE_BENCH_ROOT": str(root / "data")})
                    raise RuntimeError("INGRESS_HEALTH_FAILED")
        else:
            raise RuntimeError("INVALID_EXECUTOR_REQUEST")
        # A worker may have died while this immutable effect was in flight.
        # A stale caller gets no ack; the successor rechecks the real resource.
        record["checkpoints"][verb] = {"hash": digest(result), "operation_id": job.name, "fence": job.fence}
        atomic_json(path, record)
        crashes = faults.get("crash_worker_after_steps", [])
        if faults.get("crash_worker_after") == verb or verb in crashes:
            faults.pop("crash_worker_after", None)
            if verb in crashes:
                crashes.remove(verb); faults["crash_worker_after_steps"] = crashes
            atomic_json(faults_path, faults)
            # The executor cannot signal another UID. The authenticated worker
            # kills itself after this acknowledged effect, before its DB receipt.
            result["_synthetic_worker_crash"] = True
        frappe.db.rollback()  # Re-read current lease/fence rather than a snapshot.
        validate_job(root, marker, request, check_expiry=False)
        return result


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.request.settimeout(925)
        nonce = None
        try:
            raw = self.rfile.readline(65537)
            if len(raw) > 65536: raise RuntimeError("INVALID_EXECUTOR_REQUEST")
            envelope = json.loads(raw)
            payload = envelope["payload"]
            nonce = payload.get("nonce")
            if not hmac.compare_digest(signature(self.server.key, payload), envelope.get("signature", "")):
                raise RuntimeError("INVALID_EXECUTOR_REQUEST")
            frappe.init(self.server.marker["control_site"], sites_path=str(self.server.root / "control/sites"))
            frappe.connect()
            frappe.set_user(frappe.conf.get("shd_platform_worker_user") or "worker@p2.example.invalid")
            result = step(self.server.root, self.server.marker, payload)
            response = {"nonce": nonce, "ok": True, "result": result}
        except Exception as exc:
            traceback.print_exc()  # Coordinator routes stderr to a private log.
            code = str(exc) if isinstance(exc, RuntimeError) and str(exc).isupper() and str(exc).replace("_", "").isalnum() else "EXECUTOR_FAILED"
            response = {"nonce": nonce, "ok": False, "error_code": code}
        finally:
            frappe.destroy()
        try:
            self.wfile.write(json.dumps({"payload": response, "signature": signature(self.server.key, response)}).encode() + b"\n")
        except (BrokenPipeError, ConnectionResetError):
            pass  # Durable operation and resource checkpoints drive recovery.


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime", required=True)
    args = parser.parse_args()
    root, marker = owned(args.runtime)
    path = root / "broker/executor.sock"
    if path.exists():
        import socket
        with socket.socket(socket.AF_UNIX) as probe:
            if probe.connect_ex(str(path)) == 0: raise RuntimeError("EXECUTOR_ALREADY_RUNNING")
        path.unlink()
    os.environ["FRAPPE_BENCH_ROOT"] = str(root / "control")
    with socketserver.UnixStreamServer(str(path), Handler) as server:
        if marker.get("groups"):
            os.chown(path, -1, grp.getgrnam(marker["groups"]["provision"]).gr_gid)
            os.chmod(path, 0o660)
        else:
            os.chmod(path, 0o600)
        server.root, server.marker = root, marker
        server.key = (root / "worker/executor.key").read_bytes()
        server.serve_forever()
