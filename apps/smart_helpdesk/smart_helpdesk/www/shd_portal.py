from smart_helpdesk.workspaces import redirect


def get_context(context):
    context.no_cache = 1
    redirect("/customer")
