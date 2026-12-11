"""Site-bound provider admission and durable technical usage; no commercial billing."""
import json
import re
import time
from datetime import timedelta
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

import frappe

from smart_helpdesk.agent_storage import insert, save
from smart_helpdesk.core import digest
from smart_helpdesk.tenant_boundary import require_ai_enabled

LIMITS = {
    "requests_per_minute": (12, 1, 600), "requests_per_day": (500, 1, 100000),
    "tokens_per_day": (500000, 512, 1000000000), "concurrency": (2, 1, 16),
    "timeout_seconds": (30, 1, 60), "max_input_bytes": (32000, 512, 64000),
    "max_output_tokens": (2048, 64, 4096), "circuit_threshold": (3, 1, 20),
    "circuit_seconds": (60, 1, 600),
}


def namespace():
    """Identifiers come from the initialized site and connected database, never RPC args."""
    from frappe.config import get_site_config
    conf = get_site_config(cached=False)
    database = frappe.db.sql("SELECT DATABASE()")[0][0]
    if not frappe.local.site or database != conf.db_name:
        raise ValueError("AI_CONTEXT_MISMATCH")
    return digest({"site": frappe.local.site, "db": database,
        "tenant": conf.get("shd_platform_tenant"), "generation": conf.get("shd_platform_generation")})


def policy():
    require_ai_enabled()
    return configured_policy()


def configured_policy():
    """Offline configuration validation for executor readiness, without dispatch.

    Resume verifies while the tenant is still paused. Runtime callers must use
    policy/admit, which also check activation and current actor admission.
    """
    if not frappe.db.table_exists("SHD AI Usage"):
        raise ValueError("AI_GOVERNANCE_MIGRATION_REQUIRED")
    from frappe.config import get_site_config
    from pathlib import Path
    conf = get_site_config(cached=False)
    # Managed pool configuration must be explicitly local to this site. Never
    # inherit another site's provider credentials or a process-wide AWS profile.
    if conf.get("shd_platform_tenant"):
        conf = frappe._dict(json.loads(Path(frappe.get_site_path("site_config.json")).read_text()))
    provider = conf.get("shd_ai_provider", "bedrock")
    if provider not in {"bedrock", "local_stub"}:
        raise ValueError("AI_POLICY_INVALID")
    limits = {}
    configured = conf.get("shd_ai_limits") or {}
    if not isinstance(configured, dict) or set(configured) - LIMITS.keys():
        raise ValueError("AI_POLICY_INVALID")
    for key, (default, low, high) in LIMITS.items():
        value = configured.get(key, default)
        if type(value) is not int or not low <= value <= high:
            raise ValueError("AI_POLICY_INVALID")
        limits[key] = value
    if provider == "local_stub":
        endpoint = urlsplit(conf.get("shd_ai_stub_url", ""))
        if (conf.get("shd_ai_stub_enabled") not in (True, 1) or endpoint.scheme != "http"
                or endpoint.hostname not in {"127.0.0.1", "::1"} or not endpoint.port
                or endpoint.username or endpoint.password or endpoint.path not in {"", "/"}
                or endpoint.query or endpoint.fragment or not conf.get("shd_ai_stub_secret")):
            raise ValueError("AI_POLICY_INVALID")
    elif conf.get("shd_platform_tenant"):
        if (conf.get("shd_ai_allow_external_data") not in (True, 1) or not conf.get("shd_ai_model") or not conf.get("shd_embedding_model")
                or not conf.get("shd_bedrock_region") or not conf.get("shd_bedrock_access_key_id")
                or not conf.get("shd_bedrock_secret_access_key")):
            raise ValueError("MODEL_NOT_CONFIGURED")
        allowed = conf.get("shd_ai_allowed_models")
        if (not isinstance(allowed, list) or not allowed or any(not isinstance(value,str) or not value for value in allowed)
                or any(conf.get(k) not in allowed for k in ("shd_ai_model", "shd_embedding_model"))):
            raise ValueError("AI_POLICY_INVALID")
    fingerprint = digest({"namespace": namespace(), "provider": provider, "limits": limits,
        "admission_version": conf.get("shd_platform_policy_version"),
        "settings": {k: digest(v) for k, v in conf.items() if k.startswith(("shd_ai_", "shd_bedrock_", "shd_embedding_"))}})
    return {"provider": provider, "limits": limits, "hash": fingerprint, "conf": conf}


def admit():
    if frappe.session.user in {"Guest", "Administrator"} or not frappe.db.get_value("User", frappe.session.user, "enabled"):
        frappe.throw("A named active AI actor is required", frappe.PermissionError)
    from smart_helpdesk.agent_policy import intents_for
    current = set(frappe.get_roles(frappe.session.user))
    if not intents_for(current) and "AIS Knowledge Reviewer" not in current:
        frappe.throw("AI staff role required", frappe.PermissionError)
    return policy()


def scrub(value, conf):
    """Minimize provider egress, without claiming to remove all possible PII."""
    private = {"actor", "user", "email", "company", "customer", "site", "file_url", "file_path", "password", "token", "api_key"}
    if isinstance(value, dict):
        return {k: scrub(v, conf) for k, v in value.items() if k.casefold() not in private}
    if isinstance(value, list):
        return [scrub(v, conf) for v in value]
    if not isinstance(value, str):
        return value
    for key, secret in conf.items():
        if isinstance(secret, str) and len(secret) >= 8 and any(k in key for k in ("password", "secret", "access_key", "session_token", "encryption_key")):
            value = value.replace(secret, "[secret removed]")
    value = re.sub(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", "[email removed]", value)
    value = re.sub(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b", "[key removed]", value)
    return value


def _window(day, ns):
    return "budget-" + digest({"date": str(day), "namespace": ns})[:40]


def reserve(kind, payload, settings):
    # Serialize across UTC midnight as well as within one budget window.
    with frappe.cache.lock(frappe.cache.make_key("shd-ai-reserve:" + namespace()), timeout=30, blocking_timeout=5):
        return _reserve(kind, payload, settings)


def _reserve(kind, payload, settings):
    """Called only at the existing external-I/O transaction frontier.

    The UTC window row serializes reservations and reconciliation under MariaDB
    REPEATABLE READ. Unknown calls retain their token reservation for the day.
    """
    if kind not in {"Inference", "Embedding"}:
        raise ValueError("AI_POLICY_INVALID")
    ns, limits = namespace(), settings["limits"]
    body = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode()
    if len(body) > limits["max_input_bytes"]:
        raise ValueError("AI_INPUT_LIMIT")
    tokens = len(body) + (payload.get("inferenceConfig", {}).get("maxTokens", 0) if kind == "Inference" else 0)
    breaker = "shd-ai-circuit:" + ns + ":" + settings["hash"]
    if frappe.cache.get_value(breaker, use_local_cache=False, expires=True):
        raise ValueError("AI_CIRCUIT_OPEN")
    minute = frappe.cache.make_key("shd-ai-rate:" + ns + ":" + str(int(time.time() // 60)))
    count, _ = frappe.cache.pipeline().incr(minute).expire(minute, 120).execute()
    if count > limits["requests_per_minute"]:
        raise ValueError("AI_RATE_LIMIT")
    frappe.db.commit()
    now = frappe.db.sql("SELECT UTC_TIMESTAMP(6)")[0][0]
    day, actor = now.date(), frappe.session.user
    window = _window(day, ns)
    frappe.db.sql("""INSERT IGNORE INTO `tabSHD AI Usage`
        (name,request_key,kind,window_date,namespace,policy_hash,provider,model,actor,status,revision,
         usage_source,requests,reserved_tokens,used_tokens,creation,modified,owner,modified_by,docstatus,idx)
        VALUES (%s,%s,'Window',%s,%s,%s,%s,'aggregate',%s,'Window',1,'Unknown',0,0,0,%s,%s,%s,%s,0,0)""",
        (window, window, day, ns, settings["hash"], settings["provider"], actor, now, now, actor, actor))
    budget = frappe.db.sql("SELECT requests,reserved_tokens,used_tokens FROM `tabSHD AI Usage` WHERE name=%s FOR UPDATE", window, as_dict=True)[0]
    frappe.db.sql("""UPDATE `tabSHD AI Usage` SET status='Unknown',error_code='PROVIDER_OUTCOME_UNKNOWN'
        WHERE status='Reserved' AND expires_at<=UTC_TIMESTAMP(6)""")
    pending = frappe.db.sql("""SELECT name FROM `tabSHD AI Usage` WHERE
        status='Reserved' AND expires_at>UTC_TIMESTAMP(6) FOR UPDATE""")
    if (budget.requests >= limits["requests_per_day"] or budget.reserved_tokens + budget.used_tokens + tokens > limits["tokens_per_day"]):
        frappe.db.rollback()
        raise ValueError("AI_BUDGET_EXCEEDED")
    if len(pending) >= limits["concurrency"]:
        frappe.db.rollback()
        raise ValueError("AI_CONCURRENCY_LIMIT")
    doc = insert("SHD AI Usage", {}, {"actor": actor, "request_key": frappe.generate_hash(length=32),
        "kind": kind, "window_date": day, "namespace": ns, "policy_hash": settings["hash"],
        "provider": settings["provider"], "model": payload.get("modelId", "unconfigured"),
        "reserved_tokens": tokens, "usage_source": "Unknown", "status": "Reserved",
        "expires_at": now + timedelta(seconds=limits["timeout_seconds"] + 10), "details": {"request_hash": digest(payload)}})
    frappe.db.sql("UPDATE `tabSHD AI Usage` SET requests=requests+1,reserved_tokens=reserved_tokens+%s WHERE name=%s", (tokens, window))
    frappe.db.commit()
    return doc.name


def finish(name, settings, result=None, error=None, elapsed=0, dispatched=True):
    frappe.db.commit()
    saved = frappe.db.get_value("SHD AI Usage", name, ["window_date", "namespace"], as_dict=True)
    window = _window(saved.window_date, saved.namespace)
    frappe.db.sql("SELECT name FROM `tabSHD AI Usage` WHERE name=%s FOR UPDATE", window)
    row = frappe.get_doc("SHD AI Usage", name, for_update=True)
    if row.status not in {"Reserved", "Unknown"}:
        frappe.db.commit()
        return  # Duplicate settlement never changes the budget twice.
    result = result if isinstance(result, dict) else {}
    usage = result.get("usage") if isinstance(result.get("usage"), dict) else {}
    used = usage.get("totalTokens") if row.kind == "Inference" else result.get("inputTextTokenCount")
    known = type(used) is int and 0 <= used <= 1000000000
    code = str(error) if isinstance(error, ValueError) and re.fullmatch(r"[A-Z_]{3,64}", str(error)) else "PROVIDER_OUTCOME_UNKNOWN" if error else None
    provider_ref = (result.get("ResponseMetadata") or {}).get("RequestId")
    metadata = {"provider_request_ref":digest({"namespace":row.namespace,"id":provider_ref})} if isinstance(provider_ref,str) else {}
    save(row, {"status": "Cancelled" if not dispatched else "Completed" if known else "Unknown", "reported_tokens": used if known else 0,
        "details":{**(json.loads(row.details) if isinstance(row.details,str) else row.details or {}),**metadata},
        "usage_source": ("Stub" if settings["provider"] == "local_stub" else "Provider") if known else "Unknown",
        "duration_ms": elapsed, "error_code": code})
    if known or not dispatched:
        frappe.db.sql("UPDATE `tabSHD AI Usage` SET reserved_tokens=reserved_tokens-%s,used_tokens=used_tokens+%s WHERE name=%s", (row.reserved_tokens, used if known else 0, window))
    frappe.db.commit()
    key = frappe.cache.make_key("shd-ai-failures:" + row.namespace + ":" + settings["hash"])
    if error and dispatched:
        failures, _ = frappe.cache.pipeline().incr(key).expire(key, settings["limits"]["circuit_seconds"]).execute()
        if failures >= settings["limits"]["circuit_threshold"]:
            frappe.cache.set_value("shd-ai-circuit:" + row.namespace + ":" + settings["hash"], 1,
                expires_in_sec=settings["limits"]["circuit_seconds"])
    elif error is None:
        frappe.cache.delete(key)


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("AI_PROVIDER_REDIRECT_DENIED")


def call(kind, payload, invoke, expected_policy=None, before_dispatch=None, timeout=None):
    frappe.flags.shd_ai_last_call_dispatched = False
    frappe.flags.shd_ai_last_usage_name = None
    settings = admit()
    if expected_policy is not None and settings["hash"] != expected_policy:
        raise ValueError("AI_POLICY_CHANGED")
    reservation = reserve(kind, payload, settings)
    frappe.flags.shd_ai_last_usage_name = reservation
    started, result, error, dispatched = time.monotonic(), None, None, False
    try:
        # Re-read policy at dispatch, after durable reservation and before I/O.
        if admit()["hash"] != settings["hash"]:
            raise ValueError("AI_POLICY_CHANGED")
        if before_dispatch:
            before_dispatch()
            frappe.db.commit()
        dispatched = True
        frappe.flags.shd_ai_last_call_dispatched = True
        if settings["provider"] == "local_stub":
            conf = settings["conf"]
            req = Request(conf.shd_ai_stub_url.rstrip("/") + "/" + kind.lower(),
                data=json.dumps(payload, ensure_ascii=False).encode(), method="POST",
                headers={"Content-Type": "application/json", "Authorization": "Bearer " + conf.shd_ai_stub_secret,
                    "X-SHD-AI-Namespace": namespace()})
            with build_opener(ProxyHandler({}), _NoRedirect()).open(req, timeout=min(timeout or 60, settings["limits"]["timeout_seconds"])) as response:
                body = response.read(256001)
                if len(body) > 256000:
                    raise ValueError("MODEL_INVALID_OUTPUT")
                result = json.loads(body)
        else:
            result = invoke(settings)
        if not isinstance(result, dict):
            raise ValueError("MODEL_INVALID_OUTPUT")
        return result
    except HTTPError as failure:
        error = ValueError("MODEL_RATE_LIMIT" if failure.code == 429 else "MODEL_UNAVAILABLE")
        raise error from None
    except (URLError, TimeoutError, OSError):
        error = ValueError("MODEL_UNAVAILABLE")
        raise error from None
    except Exception as failure:
        error = failure
        raise
    finally:
        finish(reservation, settings, result, error, int((time.monotonic() - started) * 1000), dispatched)
        if error is None:
            if admit()["hash"] != settings["hash"]:
                raise ValueError("AI_POLICY_CHANGED")  # Settled usage; response is withheld.


@frappe.whitelist(methods=["GET"])
def usage():
    from smart_helpdesk.agent_policy import intents_for
    from smart_helpdesk.security import roles
    current = roles()
    if (frappe.session.user in {"Guest", "Administrator"} or not frappe.db.get_value("User", frappe.session.user, "enabled")
            or not (intents_for(current) or "AIS Knowledge Reviewer" in current)):
        frappe.throw("AI staff role required", frappe.PermissionError)
    filters = {"kind": ["!=", "Window"]}
    if "AIS Service Manager" not in current:
        filters["actor"] = frappe.session.user
    if not frappe.db.table_exists("SHD AI Usage"):
        return {"items": [], "scope": "actor", "cost": None, "available": False}
    rows = frappe.get_all("SHD AI Usage", filters=filters, fields=["name", "actor", "kind", "status", "provider", "model",
        "reserved_tokens", "reported_tokens", "usage_source", "duration_ms", "error_code"], order_by="creation desc", limit_page_length=100)
    for row in rows:
        if row.usage_source == "Unknown":
            row.reported_tokens = None
        row.actual_tokens = row.reported_tokens if row.usage_source == "Provider" else None
    budget = None
    if "AIS Service Manager" in current:
        today = frappe.db.sql("SELECT UTC_DATE()")[0][0]
        budget = frappe.db.get_value("SHD AI Usage", _window(today, namespace()),
            ["window_date","requests","reserved_tokens","used_tokens"], as_dict=True)
    return {"items": rows, "scope": "tenant" if "AIS Service Manager" in current else "actor",
        "cost": None, "policy":info(), "budget":budget}


def info():
    try:
        settings = policy()
        return {"enabled": True, "provider": settings["provider"], "limits": settings["limits"],
            "model": settings["conf"].get("shd_ai_model"), "stub": settings["provider"] == "local_stub"}
    except (ValueError, frappe.PermissionError) as error:
        code = str(error) if isinstance(error,ValueError) and re.fullmatch(r"[A-Z_]{3,64}",str(error)) else "AI_POLICY_INVALID" if isinstance(error,ValueError) else "TENANT_NOT_ADMITTED"
        return {"enabled": False, "error_code":code}


def guard_run(run):
    details = json.loads(run.details) if isinstance(run.details, str) else run.details or {}
    current = admit()
    if details.get("tenant_namespace") not in (None, namespace()):
        raise ValueError("AI_CONTEXT_MISMATCH")
    if details.get("provider_policy_hash") not in (None, current["hash"]):
        raise ValueError("AI_POLICY_CHANGED")
