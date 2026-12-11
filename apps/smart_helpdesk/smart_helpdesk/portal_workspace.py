"""P3 bounded customer projections. No mutation or staff-account impersonation.

IC-01 envelope; legacy projections/commands remain compatible. Internal events
and native Files are projected only after authorizing every requested parent.
"""
import frappe
from frappe.sessions import get_csrf_token
from frappe.utils import get_system_timezone, now_datetime

from smart_helpdesk import portal_queries
from smart_helpdesk.core import data, read
from smart_helpdesk.query_contract import envelope, source, timestamp
from smart_helpdesk.security import permits, roles

EVENTS = {"Created", "RequestTriaged", "RequestAcknowledged", "VisitStarted",
          "VisitCompleted", "WorkOrderAssigned", "WorkOrderRestored", "CustomerAcceptanceRecorded",
          "EstimateProposed", "EstimateApproved", "EstimateRejected", "EstimateSuperseded",
          "ServiceRequestClosed", "WaitEnded", "RestorationCorrected", "IncidentRestorationProjected"}
MAX_PARENTS = 100


def _enabled():
    if not frappe.conf.get("shd_react_portal"):
        frappe.throw("Customer Portal unavailable", frappe.DoesNotExistError)


def _customer(arguments, feature_flag=True):
    if feature_flag:
        _enabled()
    portal_queries._customer(arguments)
    if not frappe.db.get_value("User", frappe.session.user, "enabled"):
        frappe.throw("Authentication required", frappe.AuthenticationError)


def _page(offset, limit):
    if isinstance(offset, bool) or isinstance(limit, bool) or not isinstance(offset, int) or not isinstance(limit, int) or not 0 <= offset <= 100000 or not 1 <= limit <= 50:
        frappe.throw("Invalid page range")


def _visible(doctype, name):
    if not isinstance(name, str) or not 1 <= len(name) <= 140:
        frappe.throw("Invalid resource ID")
    if not frappe.get_list(doctype, filters={"name": name}, pluck="name", limit_page_length=1):
        frappe.throw("Resource unavailable or outside your operational scope", frappe.PermissionError)
    return read(doctype, name)


def _list(doctype, fields, filters, offset, limit, order_by):
    _page(offset, limit)
    rows = frappe.get_list(doctype, fields=fields, filters=filters, order_by=order_by,
                           limit_start=offset, limit_page_length=limit + 1)
    return rows[:limit], {"offset": offset, "limit": limit, "has_more": len(rows) > limit}


@frappe.whitelist(allow_guest=True, methods=["GET"])
def bootstrap():
    _enabled()
    user = frappe.session.user
    allowed = user != "Guest" and "AIS Customer Portal" in roles() and bool(frappe.db.get_value("User", user, "enabled"))
    return envelope({"user": None if user == "Guest" else user,
                     "full_name": frappe.db.get_value("User", user, "full_name") if allowed else None,
                     "can_access": bool(allowed), "csrf_token": get_csrf_token(),
                     "timezone": get_system_timezone(), "customer_upload": False,
                     "subject_max_length": int(frappe.get_meta("SHD Request").get_field("subject").length or frappe.db.VARCHAR_LEN)})


@frappe.whitelist(methods=["POST"])
def dashboard():
    _customer(set())
    counts = frappe.get_list("SHD Request", fields=["status", {"COUNT": "name", "as": "total"}],
                             group_by="status", limit_page_length=50)
    estimates = frappe.get_list("SHD Estimate", filters={"status": "Awaiting approval", "expires_at": [">", now_datetime()]},
                                fields=[{"COUNT": "name", "as": "total"}], limit_page_length=1)
    rows, page = _list("SHD Request", ["name", "subject", "status", "received_at"], {}, 0, 5, "received_at desc, name desc")
    for row in rows:
        row.received_at = timestamp(row.received_at)
    return envelope({"counts": counts, "awaiting_estimates": estimates[0].total if estimates else 0,
                     "recent": rows}, page)


@frappe.whitelist(methods=["POST"])
def requests(offset: int = 0, limit: int = 20, equipment: str = "", completed: bool = False):
    _customer({"offset", "limit", "equipment", "completed"})
    if not isinstance(completed, bool):
        frappe.throw("Boolean completed filter required")
    filters = {}
    if equipment:
        _visible("SHD Equipment", equipment)
        filters["equipment"] = equipment
    if completed:
        filters["status"] = ["in", ["Restored", "Accepted", "Closed"]]
    rows, page = _list("SHD Request", ["name", "subject", "status", "received_at", "equipment", "site"],
                       filters, offset, limit, "received_at desc, name desc")
    for row in rows:
        row.received_at = timestamp(row.received_at)
    return envelope({"items": rows}, page)


@frappe.whitelist(methods=["POST"])
def catalog(kind: str = "sites", site: str = "", offset: int = 0, limit: int = 50):
    _customer({"kind", "site", "offset", "limit"})
    if kind not in ("sites", "equipment"):
        frappe.throw("Invalid catalog kind")
    filters = {"status": "Active"}
    if kind == "equipment":
        _visible("SHD Site", site)
        filters["site"] = site
    fields = ["name", "title", "company", "customer"] if kind == "sites" else ["name", "site", "equipment_code", "model"]
    rows, page = _list("SHD Site" if kind == "sites" else "SHD Equipment", fields, filters, offset, limit, "name asc")
    return envelope({"items": rows}, page)


@frappe.whitelist(methods=["POST"])
def equipment_list(offset: int = 0, limit: int = 20):
    _customer({"offset", "limit"})
    rows, page = _list("SHD Equipment", ["name", "equipment_code", "model", "serial_number", "status", "site"],
                       {}, offset, limit, "equipment_code asc, name asc")
    return envelope({"items": rows}, page)


@frappe.whitelist(methods=["POST"])
def equipment_detail(equipment: str):
    _customer({"equipment"})
    doc = _visible("SHD Equipment", equipment)
    site = _visible("SHD Site", doc.site)
    return envelope({"source": source(doc), "equipment_code": doc.equipment_code,
                     "model": doc.model, "serial_number": doc.serial_number, "status": doc.status,
                     "site": {"name": site.name, "title": site.title}})


def _parents(request, history=False):
    doc = _visible("SHD Request", request)
    origin = {"incident": doc.incident} if doc.incident else {"request": doc.name}
    sources = frappe.get_list("SHD Work Source", filters=origin, pluck="name", limit_page_length=MAX_PARENTS + 1)
    if len(sources) > MAX_PARENTS:
        frappe.throw("Workspace exceeds projection limit; contact service administrator")
    orders = frappe.get_list("SHD Work Order", filters={"source": ["in", sources]},
                             fields=["name", "estimate"], limit_page_length=MAX_PARENTS + 1) if sources else []
    waits = frappe.get_list("SHD Wait Interval", filters={"request": doc.name}, pluck="name", limit_page_length=MAX_PARENTS + 1)
    if len(orders) > MAX_PARENTS or len(waits) > MAX_PARENTS:
        frappe.throw("Workspace exceeds projection limit; contact service administrator")
    parents = {"SHD Request": [doc.name], "SHD Work Order": [o.name for o in orders], "SHD Wait Interval": waits}
    # Explicit recheck on each linked object; never trust a client-provided list.
    estimates = []
    for order in orders:
        read("SHD Work Order", order.name)
        if order.estimate:
            estimate = frappe.get_doc("SHD Estimate", order.estimate)
            if permits(estimate):
                estimates.append(estimate.name)
    parents["SHD Estimate"] = estimates
    if history and parents["SHD Work Order"]:
        for dt in ("SHD Estimate", "SHD Visit"):
            names = frappe.get_list(dt, filters={"work_order": ["in", parents["SHD Work Order"]]},
                                    pluck="name", limit_page_length=MAX_PARENTS + 1)
            if len(names) > MAX_PARENTS:
                frappe.throw("Workspace exceeds projection limit; contact service administrator")
            for name in names:
                read(dt, name)
            parents[dt] = names
    for name in waits:
        read("SHD Wait Interval", name)
    return doc, parents


@frappe.whitelist(methods=["POST"])
def request_detail(request: str):
    _customer({"request"})
    doc, parents = _parents(request)
    for name in parents["SHD Estimate"]:
        lines = data(frappe.db.get_value("SHD Estimate", name, "lines"))
        if not isinstance(lines, list) or len(lines) > 200:
            # Never offer approval after silently truncating a financial quote.
            frappe.throw("Workspace exceeds projection limit; contact service administrator")
    response = portal_queries.get_request(request)
    site = _visible("SHD Site", doc.site)
    response["data"]["request"].update({"site": {"name": site.name, "title": site.title},
        "received_at": timestamp(doc.received_at), "acknowledged_at": timestamp(doc.acknowledged_at),
        "closed_at": timestamp(doc.closed_at)})
    return response


@frappe.whitelist(methods=["POST"])
def timeline(request: str, offset: int = 0, limit: int = 20):
    _customer({"request", "offset", "limit"})
    _page(offset, limit)
    _, parents = _parents(request, history=True)
    # SHD Event itself is internal. Only allowlisted metadata of authorized parents
    # is projected, never its full aggregate snapshot, actor or command receipt.
    clauses, values = [], []
    for dt, names in parents.items():
        if names:
            clauses.append("(aggregate_type=%s AND aggregate_id IN (" + ",".join(["%s"] * len(names)) + "))")
            values.extend([dt, *names])
    kinds = sorted(EVENTS)
    sql = "SELECT name,event_type,aggregate_type,aggregate_id,aggregate_version,occurred_at FROM `tabSHD Event` WHERE (" + " OR ".join(clauses) + ") AND event_type IN (" + ",".join(["%s"] * len(kinds)) + ") ORDER BY occurred_at DESC,name DESC LIMIT %s OFFSET %s"
    rows = frappe.db.sql(sql, (*values, *kinds, limit + 1, offset), as_dict=True)
    for row in rows:
        row.occurred_at = timestamp(row.occurred_at)
    return envelope({"items": rows[:limit]}, {"offset": offset, "limit": limit, "has_more": len(rows) > limit})


@frappe.whitelist(methods=["POST"])
def files(request: str, offset: int = 0, limit: int = 20):
    _customer({"request", "offset", "limit"})
    _page(offset, limit)
    _, parents = _parents(request)
    # Only customer-facing request/work/estimate attachments. Visit execution
    # evidence is not automatically republished by this portal.
    clauses, values = [], []
    for dt in ("SHD Request", "SHD Work Order", "SHD Estimate"):
        if parents[dt]:
            clauses.append("(attached_to_doctype=%s AND attached_to_name IN (" + ",".join(["%s"] * len(parents[dt])) + "))")
            values.extend([dt, *parents[dt]])
    rows = frappe.db.sql("SELECT name,file_name,file_url,file_size,attached_to_doctype,attached_to_name FROM `tabFile` WHERE is_private=1 AND (" + " OR ".join(clauses) + ") ORDER BY creation DESC,name DESC LIMIT %s OFFSET %s", (*values, limit + 1, offset), as_dict=True)
    items = [row for row in rows[:limit] if row.file_url and row.file_url.startswith("/private/files/")
             and frappe.has_permission("File", "read", doc=frappe.get_doc("File", row.name))]
    return envelope({"items": items}, {"offset": offset, "limit": limit, "has_more": len(rows) > limit})


@frappe.whitelist(methods=["POST"])
def command_outcome(command: str, idempotency_key: str):
    """Recover an ambiguous response without storing business payload in browser storage."""
    from smart_helpdesk.core import data, digest
    from smart_helpdesk.security import require
    _customer({"command", "idempotency_key"}, feature_flag=False)
    if command not in {"receive_request", "decide_estimate", "accept_work"} or not isinstance(idempotency_key, str) or not 8 <= len(idempotency_key) <= 160:
        frappe.throw("Invalid customer command intent")
    name = digest({"actor": frappe.session.user, "command": command, "key": idempotency_key})
    if not frappe.db.exists("SHD Command", name):
        return envelope({"status": "Unknown", "result": None})
    receipt = frappe.get_doc("SHD Command", name)
    for check in (data(receipt.details) or {}).get("access_checks", []):
        require(frappe.get_doc(check["doctype"], check["name"]), check["action"])
    return envelope({"status": receipt.status, "result": data(receipt.result) if receipt.status == "Applied" else None})
