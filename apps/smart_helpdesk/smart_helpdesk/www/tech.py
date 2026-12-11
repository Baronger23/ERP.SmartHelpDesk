"""Opt-in Technician SPA using the native tenant realm."""
from smart_helpdesk.workspace_shell import context_for
no_cache = 1
no_sitemap = True
def get_context(context):
    return context_for(context, "technician", "tech")
