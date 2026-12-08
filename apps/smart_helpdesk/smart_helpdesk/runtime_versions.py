import boto3
import erpnext
import frappe

import smart_helpdesk


def get_versions():
    return {"frappe": frappe.__version__, "erpnext": erpnext.__version__, "smart_helpdesk": smart_helpdesk.__version__,
            "database": frappe.db.sql("SELECT VERSION()")[0][0], "boto3": boto3.__version__}
