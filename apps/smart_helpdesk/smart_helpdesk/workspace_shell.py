"""Shared manifest rendering for the two P4 surfaces; no data or auth proxy."""
import json
from pathlib import Path
import frappe
def context_for(context, surface, route):
    from smart_helpdesk.staff_workspace import enabled
    enabled(surface)
    context.no_cache = 1
    context.css, context.script = [], None
    manifest = Path(frappe.get_app_path("smart_helpdesk", "public", route, ".vite", "manifest.json"))
    if not manifest.is_file():
        frappe.local.response.http_status_code = 503
        return context
    entry = next(v for v in json.loads(manifest.read_text()).values() if v.get("isEntry"))
    base = "/assets/smart_helpdesk/" + route + "/"
    context.css = [base + name for name in entry.get("css", [])]
    context.script = base + entry["file"]
    return context
