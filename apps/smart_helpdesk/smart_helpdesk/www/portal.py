"""Opt-in customer SPA. Frappe admission/session remains authoritative."""
import json
from pathlib import Path

import frappe

no_cache = 1
no_sitemap = True


def get_context(context):
    from smart_helpdesk.portal_workspace import _enabled
    _enabled()
    context.no_cache = 1
    context.css, context.script = [], None
    manifest = Path(frappe.get_app_path("smart_helpdesk", "public", "portal", ".vite", "manifest.json"))
    if not manifest.is_file():
        frappe.local.response.http_status_code = 503
        return context
    entry = next(value for value in json.loads(manifest.read_text()).values() if value.get("isEntry"))
    context.css = ["/assets/smart_helpdesk/portal/" + name for name in entry.get("css", [])]
    context.script = "/assets/smart_helpdesk/portal/" + entry["file"]
    return context
