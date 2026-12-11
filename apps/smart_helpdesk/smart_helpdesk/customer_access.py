"""Customer scope policy shared by issuance, legacy reads and audit.

Customer is a native tenant-wide party, not inherently owned by one Company.
An operational Company/Customer relationship is established by an SHD Site.
Only the existing designated management command may issue an explicit grant.
"""
import frappe

PORTAL = "AIS Customer Portal"
INTERNAL = {"AIS Service Manager", "AIS Dispatcher", "AIS Field Technician",
            "AIS Warehouse Keeper", "AIS Purchasing", "AIS Billing Accountant", "AIS Knowledge Reviewer"}


def actor_policy(user, role_names=None):
    assigned = set(role_names if role_names is not None else frappe.get_roles(user))
    website = frappe.db.get_value("User", user, "user_type") == "Website User"
    customer = PORTAL in assigned
    # Legacy role mistakes cannot turn a customer or Website User into staff.
    unsafe = (customer or website) and bool(assigned & INTERNAL)
    return customer, unsafe


def grant_issue(grant, user=None, role_names=None):
    """Return a stable diagnostic code; do not alter the row or actor."""
    target = user or grant.get("user")
    if not target or not frappe.db.exists("User", target):
        return "GRANT_USER_REQUIRED"
    customer, unsafe = actor_policy(target, role_names)
    if unsafe:
        return "CUSTOMER_STAFF_ROLE_CONFLICT"
    if not customer:
        return None  # Company-wide staff grants remain supported.
    company, party, site = (grant.get(k) for k in ("company", "customer", "site"))
    if not company or not party:
        return "CUSTOMER_GRANT_REQUIRES_CUSTOMER"
    if not frappe.db.exists("Company", company) or not frappe.db.exists("Customer", party):
        return "CUSTOMER_GRANT_INVALID_PARTY"
    relationship = {"company": company, "customer": party}
    if site:
        relationship["name"] = site
    if not frappe.db.exists("SHD Site", relationship):
        return "CUSTOMER_GRANT_SCOPE_MISMATCH"
    if grant.get("warehouse"):
        warehouse_company = frappe.db.get_value("Warehouse", grant.get("warehouse"), "company")
        if warehouse_company != company:
            return "CUSTOMER_GRANT_SCOPE_MISMATCH"
    return None


def validate_grant(doc):
    # An incompatible historical grant can still be revoked by its administrator.
    if doc.get("status") != "Active":
        return
    issue = grant_issue(doc)
    if issue:
        frappe.throw(issue, frappe.ValidationError)


def validate_user(doc, method=None):
    assigned = {r.role for r in doc.get("roles", [])}
    if PORTAL in assigned and assigned & INTERNAL:
        frappe.throw("CUSTOMER_STAFF_ROLE_CONFLICT: use separate customer and staff accounts", frappe.ValidationError)


def audit():
    """Read-only. Call as Administrator; output contains no credentials."""
    if frappe.session.user != "Administrator":
        frappe.throw("Administrator required", frappe.PermissionError)
    findings = []
    for row in frappe.get_all("SHD Access Grant", filters={"status": "Active"}, fields=["name","user","company","customer","site","warehouse"]):
        issue = grant_issue(row)
        if issue:
            findings.append({"grant":row.name,"user":row.user,"issue":issue})
    return {"read_only":True,"incompatible_grants":findings,"count":len(findings)}
