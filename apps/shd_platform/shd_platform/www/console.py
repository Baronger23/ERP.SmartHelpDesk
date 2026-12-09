"""Same-origin shell. React owns only /console and its declared child routes."""
import json
from pathlib import Path

import frappe

no_cache = 1
no_sitemap = True


def get_context(context):
    path = Path(frappe.get_app_path("shd_platform", "public", "console", ".vite", "manifest.json"))
    context.no_cache = 1
    context.title = "Smart HelpDesk Platform"
    context.css = []
    context.script = None
    if not path.is_file():
        frappe.local.response.http_status_code = 503
        return context
    manifest = json.loads(path.read_text())
    entry = next(v for v in manifest.values() if v.get("isEntry"))
    context.css = ["/assets/shd_platform/console/" + value for value in entry.get("css", [])]
    context.script = "/assets/shd_platform/console/" + entry["file"]
    return context
