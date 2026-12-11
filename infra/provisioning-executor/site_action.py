"""Fixed Data Plane verbs in a subprocess; private input/output never enter RPC."""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

import frappe
from frappe.installer import _new_site, install_app, install_db
from localio import atomic_json, owned, source_digest, ensure_site_key

verb = sys.argv[1]
if verb not in {"install", "bootstrap", "verify", "inspect", "verify_adoption", "policy"}:
    raise RuntimeError("INVALID_EXECUTOR_REQUEST")
data = json.load(sys.stdin)
root, marker = owned(data["runtime"])
def private_exception(kind, error, traceback):
    code = str(error)
    if not isinstance(error, (RuntimeError, ValueError)) or not code.isupper() or not code.replace("_", "").isalnum():
        code = "ACTION_FAILED"
    output = Path(data["result_path"])
    if output.resolve().parent == (root / "broker/resources").resolve():
        atomic_json(output, {"error_code": code})
    sys.__excepthook__(kind, error, traceback)
sys.excepthook = private_exception
resource = data["resource"]
site = resource["site_key"]
expected = resource["tenant_slug"] + "." + marker["domain_suffix"]
if site != expected or Path.cwd().resolve() != root / "data/sites":
    raise RuntimeError("OWNERSHIP_MISMATCH")
target = Path(site)
if target.is_symlink() or target.resolve().parent != (root / "data/sites").resolve():
    raise RuntimeError("OWNERSHIP_MISMATCH")
secret = json.loads((root / "broker/secrets" / (resource["binding_id"] + ".json")).read_text())
profile = {key: resource[key] for key in ("tenant_id", "generation", "profile", "company", "owner_email", "site_key")}
if verb == "install":
    import pymysql
    broker = json.loads((root / "broker/db-broker.json").read_text())
    database = resource["db_name"]
    if not database.startswith(broker["db_prefix"]) or not re.fullmatch(r"[a-z0-9_]{1,64}", database):
        raise RuntimeError("OWNERSHIP_MISMATCH")
    # Allocate without DROP/FLUSH or global RELOAD privileges. Native Frappe's
    # setup_database grants an unescaped database pattern; a scoped broker must
    # grant the literal database instead. All identifiers come from the binding.
    connection = pymysql.connect(user=broker["username"], password=broker["password"],
        unix_socket="/run/mysqld/mysqld.sock", autocommit=True)
    try:
        with connection.cursor() as cursor:
            if not broker.get("procedure") or not re.fullmatch(r"shdp2_allocator_[a-f0-9]{8}", broker.get("allocator_database", "")) or broker["procedure"] != "allocate_owned_site":
                raise RuntimeError("BOUNDED_ALLOCATOR_REQUIRED")
            cursor.callproc(broker["allocator_database"] + "." + broker["procedure"],
                [resource["binding_id"], resource["tenant_id"], secret["db_password"]])
    finally:
        connection.close()
    if not target.exists():
        frappe.init(site, new_site=True)
        _new_site(database, site, setup_db=False, admin_password=secret["administrator_password"],
            db_password=secret["db_password"], install_apps=["erpnext", "smart_helpdesk"])
        frappe.destroy()
    else:
        # Resume an allocation which crashed before importing the framework.
        # Never import over any table: a partial import requires operator review.
        saved = json.loads((target / "site_config.json").read_text())
        if saved.get("db_name") != database or saved.get("db_password") != secret["db_password"]:
            raise RuntimeError("OWNERSHIP_MISMATCH")
        frappe.init(site, sites_path=".")
        frappe.connect()
        tables = frappe.db.get_tables(cached=False)
        frappe.destroy()
        if tables and "tabDefaultValue" not in tables:
            raise RuntimeError("PARTIAL_IMPORT_REQUIRES_REVIEW")
        if not tables:
            frappe.init(site, sites_path=".")
            install_db(db_name=database, db_password=secret["db_password"],
                admin_password=secret["administrator_password"], setup=False)
            frappe.db.commit()
            frappe.destroy()
config_path = target / "site_config.json"
if not config_path.is_file():
    raise RuntimeError("SITE_NOT_ALLOCATED")
config = json.loads(config_path.read_text())
if config.get("db_name") != resource["db_name"] or (config.get("shd_platform_tenant") and config["shd_platform_tenant"] != resource["tenant_id"]):
    raise RuntimeError("OWNERSHIP_MISMATCH")
if verb == "install":
    config.update(shd_platform_tenant=resource["tenant_id"], shd_platform_generation=resource["generation"],
        shd_trusted_ingress_secret=secret["ingress_secret"], shd_tenant_paused=True,
        shd_platform_license_state="Pending", shd_platform_policy_version=1,
        shd_disable_ai=True, mute_emails=True, pause_scheduler=True, enable_scheduler=0,
        server_script_enabled=False, shd_platform_synthetic=marker["synthetic"],
        host_name=f"https://{site}:{marker['data_port']}")
    atomic_json(config_path, config)
    if resource.get("activation_policy") == "Approval":
        config.update(shd_react_portal=1, shd_react_operations=1, shd_react_technician=1,
            shd_tenant_display_name=resource["company"])
        atomic_json(config_path, config)
frappe.init(site, sites_path=".")
frappe.connect()
frappe.set_user("Administrator")
try:
    if verb == "install":
        ensure_site_key(config, config_path)
        frappe.conf.admin_password = secret["administrator_password"]
        if "frappe" in frappe.get_installed_apps() and not frappe.db.exists("Currency", "VND"):
            # Frappe records installed_apps before after_install. Reconcile
            # interrupted framework fixtures before dependent ERP singles load.
            from frappe.utils.install import after_install
            after_install()
        for app in ("frappe", "erpnext", "smart_helpdesk"):
            if app not in frappe.get_installed_apps(): install_app(app, set_as_patched=True)
        if not frappe.db.get_default("shd_platform_bootstrap_hash"):
            # Same fresh-install semantics as _new_site: historical patches are
            # already represented by the new schema. Never use this on upgrades.
            from frappe.installer import set_all_patches_as_completed
            for app in ("frappe", "erpnext", "smart_helpdesk"):
                set_all_patches_as_completed(app)
        frappe.db.commit()
        from frappe.migrate import SiteMigration
        SiteMigration(skip_search_index=True).run(site)
        frappe.init(site, sites_path=".")
        frappe.connect()
        frappe.set_user("Administrator")
        result = {"installed_apps": frappe.get_installed_apps(), "migrated": True,
                  "db_identity": frappe.db.sql("SELECT DATABASE()")[0][0]}
    elif verb == "bootstrap":
        from smart_helpdesk.platform_bridge.bootstrap import apply
        result = apply(profile, secret if marker["synthetic"] else None)
        if resource.get("activation_policy") == "Approval":
            # Client-cache fallback can rehydrate an earlier app_hooks value
            # during clear_cache. Publish current compiled hooks explicitly,
            # then invalidate native website routing for this site only.
            frappe.client_cache.delete_value("app_hooks")
            frappe.clear_cache()
            frappe.local.cache = {}
            frappe.client_cache.set_value("app_hooks", frappe._load_app_hooks())
            from frappe.website.utils import clear_cache as clear_website_cache
            clear_website_cache()
            result["surface_routes_published"] = True
            if not marker["synthetic"]:
                # No unconfigured invitation transport silently activates a
                # public customer. Production delivery is a separate rollout.
                raise RuntimeError("ACCOUNT_DELIVERY_NOT_CONFIGURED")
            from urllib.parse import parse_qs, urlsplit
            from frappe.utils import sha256_hash
            invitation = root / "broker/secrets" / (resource["binding_id"] + "-account-setup.json")
            user = frappe.get_doc("User", resource["owner_email"])
            saved = json.loads(invitation.read_text()) if invitation.exists() else None
            if saved and (saved.get("tenant_id") != resource["tenant_id"] or saved.get("recipient") != user.name):
                raise RuntimeError("OWNERSHIP_MISMATCH")
            token = parse_qs(urlsplit(saved["setup_url"]).query).get("key", [""])[0] if saved else ""
            valid = bool(token and user.reset_password_key == sha256_hash(token))
            used = bool(saved and not user.reset_password_key and user.last_password_reset_date)
            if not valid and not used:
                link = user._reset_password(send_email=False)
                # Native DB commit precedes private mailbox publication. A
                # crash in between only regenerates an undelivered token.
                frappe.db.commit()
                atomic_json(invitation, {"tenant_id": resource["tenant_id"], "recipient": user.name,
                    "setup_url": link, "delivery": "synthetic-private-mailbox"})
            result["account_setup_prepared"] = True  # Never put the bearer URL in a receipt.
        frappe.db.commit()
        config.update(shd_scheduler_user=result["service_user"], shd_report_user=result["service_user"],
            shd_notification_user=result["service_user"], shd_report_lookback_days=1)
        atomic_json(config_path, config)
    elif verb in {"verify", "inspect", "verify_adoption"}:
        apps = frappe.get_installed_apps()
        actual_db, db_user = frappe.db.sql("SELECT DATABASE(),CURRENT_USER()")[0]
        if not {"frappe", "erpnext", "smart_helpdesk"} <= set(apps) or actual_db != resource["db_name"] or not db_user.startswith(resource["db_name"] + "@"):
            raise RuntimeError("OWNERSHIP_MISMATCH")
        if not frappe.db.exists("Company", resource["company"]) or not frappe.db.exists("User", {"name": resource["owner_email"], "enabled": 1}):
            raise RuntimeError("SITE_NOT_READY")
        if not frappe.db.get_default("shd_platform_bootstrap_hash"):
            raise RuntimeError("SITE_NOT_READY")
        if not config.get("shd_disable_ai"):
            from smart_helpdesk.ai_governance import configured_policy
            try:
                configured_policy()  # Validate explicit P6 config; never call a provider.
            except (ValueError, frappe.PermissionError):
                raise RuntimeError("AI_POLICY_NOT_READY") from None
        if not frappe.is_setup_complete() or frappe.db.get_default("desktop:home_page") == "setup-wizard":
            raise RuntimeError("SITE_NOT_READY")
        if resource.get("activation_policy") == "Approval":
            invitation = root / "broker/secrets" / (resource["binding_id"] + "-account-setup.json")
            if not invitation.is_file() or not all(config.get(flag) for flag in ("shd_react_portal", "shd_react_operations", "shd_react_technician")):
                raise RuntimeError("SITE_NOT_READY")
            routes = {rule.get("from_route") for rule in frappe.get_hooks("website_route_rules")}
            if not {"/portal/<path:app_path>", "/ops/<path:app_path>", "/tech/<path:app_path>"} <= routes:
                raise RuntimeError("SURFACE_ROUTES_NOT_READY")
        clean = {name: frappe.db.count(name) for name in ("Customer", "SHD Site", "SHD Equipment", "SHD Agreement", "SHD Request")}
        snapshot = {name: frappe.db.sql("SELECT * FROM `tab" + name + "` ORDER BY name", as_dict=True) for name in clean}
        snapshot_hash = hashlib.sha256(json.dumps(snapshot, sort_keys=True, default=str, separators=(",", ":")).encode()).hexdigest()
        if data.get("initial") and any(clean.values()):
            raise RuntimeError("UNEXPECTED_BOOTSTRAP_DATA")
        if verb == "verify_adoption" and data.get("adoption_hash") != snapshot_hash:
            raise RuntimeError("ADOPTION_SNAPSHOT_CHANGED")
        result = {"db_identity": actual_db, "db_principal": db_user, "installed_apps": apps,
            "release_digest": source_digest(), "business_counts": clean, "snapshot_hash": snapshot_hash,
            "tenant_admin": resource["owner_email"], "profile": resource["profile"]}
    else:
        policy = data["policy"]
        if policy["version"] < int(config.get("shd_platform_policy_version") or 0):
            raise RuntimeError("STALE_POLICY")
        config.update(shd_tenant_paused=not policy["enabled"], pause_scheduler=not policy["enabled"],
            enable_scheduler=int(policy["enabled"]),
            shd_platform_license_state=policy["license_state"], shd_platform_valid_until=policy["valid_until"],
            shd_platform_policy_version=policy["version"])
        frappe.db.set_single_value("System Settings", "enable_scheduler", int(policy["enabled"]))
        frappe.db.commit()
        if not policy["enabled"]:
            from frappe.sessions import clear_sessions
            for user in frappe.get_all("User", filters={"name": ["!=", "Guest"]}, pluck="name"):
                clear_sessions(user=user)
            frappe.db.commit()
        atomic_json(config_path, config)
        result = {"enabled": policy["enabled"], "policy_version": policy["version"], "sessions_revoked": not policy["enabled"]}
finally:
    frappe.destroy()
atomic_json(Path(data["result_path"]), result)
