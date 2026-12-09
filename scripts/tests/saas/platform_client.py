"""Shared real-HTTPS client for an explicitly owned synthetic Control Plane."""
import json
import socket
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import requests


class PlatformClient:
    def __init__(self, runtime):
        self.root = Path(runtime)
        self.marker = json.loads((self.root / "owner.json").read_text(encoding="utf-8"))
        if not self.marker.get("synthetic") or not self.marker["domain_suffix"].endswith(".localhost"):
            raise RuntimeError("OWNERSHIP_MISMATCH")
        self.credentials = json.loads((self.root / "operator/demo-credentials.json").read_text(encoding="utf-8"))
        self.base = f"https://{self.marker['control_site']}:{self.marker['control_port']}"
        self.original_dns = socket.getaddrinfo
        socket.getaddrinfo = lambda host, *a, **kw: self.original_dns(
            "127.0.0.1" if str(host).endswith(self.marker["domain_suffix"]) else host, *a, **kw)
        self.timeline = []

    def session(self, persona=None, base=None, password=None):
        base = base or self.base
        session = requests.Session()
        session.trust_env = False
        session.verify = str(self.root / "tls/ca.crt")
        if persona:
            response = session.post(base + "/api/method/login", data={
                "usr": self.credentials.get(persona, persona), "pwd": password or self.credentials["password"]}, timeout=30)
            if response.status_code != 200:
                raise RuntimeError("LOGIN_FAILED_" + str(response.status_code))
        if base == self.base:
            bootstrap = session.get(base + "/api/method/shd_platform.api.v1.bootstrap", timeout=30)
            session.headers["X-Frappe-CSRF-Token"] = bootstrap.json()["message"]["data"]["csrf_token"]
        return session

    def rpc(self, session, method, payload=None, post=False):
        path = self.base + "/api/method/shd_platform.api.v1." + method
        response = session.post(path, json=payload or {}, timeout=45) if post else session.get(path, params=payload or {}, timeout=45)
        envelope = response.json().get("message", {})
        return response.status_code, envelope.get("data"), envelope.get("error")

    def tenant(self, session, tenant_id):
        status, data, error = self.rpc(session, "get_tenant", {"tenant_id": tenant_id})
        if status != 200: raise RuntimeError(str(error))
        return data

    def action(self, session, tenant_id, kind, **extra):
        tenant = self.tenant(session, tenant_id)
        return self.rpc(session, "request_operation", {"payload": {
            "tenant_id": tenant_id, "kind": kind, "expected_version": tenant["version"],
            "reason": "Synthetic acceptance: " + kind, **extra}, "idempotency_key": str(uuid.uuid4())}, True)

    def wait(self, session, operation_id, timeout=1200):
        last, deadline = None, time.monotonic() + timeout
        while time.monotonic() < deadline:
            status, data, error = self.rpc(session, "get_operation", {"operation_id": operation_id})
            if status != 200: raise RuntimeError(str(error))
            state = [data["status"], data["step"], data["attempts"], data["error_code"]]
            if state != last:
                self.timeline.append({"at": datetime.now(timezone.utc).isoformat(), "operation_id": operation_id, "state": state})
                print("OPERATION", state, flush=True)
                last = state
            if data["status"] in {"Succeeded", "Failed", "ManualReview"}: return data
            time.sleep(2)
        raise RuntimeError("OPERATION_TIMEOUT")

    def close(self):
        socket.getaddrinfo = self.original_dns
