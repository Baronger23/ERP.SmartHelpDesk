"""Control-plane writes; never bypass source document business workflows."""
import frappe

from smart_helpdesk.core import command_context


def insert(doctype, scope, values):
    with command_context("runtime:" + frappe.generate_hash(length=16)):
        return frappe.get_doc({"doctype": doctype, "revision": 1, **scope, **values}).insert(ignore_permissions=True)


def save(doc, values):
    with command_context("runtime:" + frappe.generate_hash(length=16)):
        doc.update(values)
        doc.revision = int(doc.revision or 0) + 1
        doc.save(ignore_permissions=True)
    return doc


def preserve_identity():
    """Snapshot request state before Frappe set_user mutates sid/form/session data.

    The returned restore function runs in finally, including permission failures.
    It never replaces an HTTP session with the temporary actor's username.
    """
    names=("session","cache","form_dict","jenv_restricted","jenv_unrestricted",
           "role_permissions","new_doc_templates","user_perms")
    values={name:getattr(frappe.local,name,None) for name in names}
    session=values["session"]
    snapshot=dict(session)
    def restore():
        session.clear()
        session.update(snapshot)
        for name,value in values.items():
            setattr(frappe.local,name,value)
    return restore
