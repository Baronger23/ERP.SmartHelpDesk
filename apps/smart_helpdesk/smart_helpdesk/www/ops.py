"""Opt-in Operations SPA; no Desk CSS or alternative authentication."""
from smart_helpdesk.workspace_shell import context_for
no_cache = 1
no_sitemap = True
def get_context(context):
    return context_for(context, "operations", "ops")
