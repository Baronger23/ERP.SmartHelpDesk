from urllib.parse import urlencode
import frappe
from smart_helpdesk.workspaces import access, redirect, require


def get_context(context):
    context.no_cache = 1
    require("ops")
    area = "tech" if access()["tech"] else "ops"
    query = {key: value for key, value in frappe.form_dict.items() if key in {"knowledge", "page", "generation", "run"}}
    query["view"] = "knowledge"
    redirect("/" + area + "?" + urlencode(query))
