"""Read-only native regression for M02 views; never seeds or changes a site.

Run via bench execute on an existing synthetic dataset containing requests.
Checks global pagination against an independent permission-aware query and
confirms SLA facts/visible sets are invariant under the optional sort.
"""
from unittest.mock import patch

import frappe
from frappe.utils import now_datetime

from smart_helpdesk.api import sla_queue
from smart_helpdesk.sla import get_sla_queue


def run():
    if frappe.session.user != "Administrator":
        frappe.throw("Administrator required for read-only regression", frappe.PermissionError)
    checks = []

    def check(name, condition):
        checks.append({"id": name, "passed": bool(condition)})
        if not condition:
            raise AssertionError(name)

    def all_pages(**args):
        first = get_sla_queue(page=1, page_length=12, **args)
        rows = list(first["items"])
        for page in range(2, (first["total_count"] + 11) // 12 + 1):
            rows += get_sla_queue(page=page, page_length=12, **args)["items"]
        return first, rows

    try:
        with patch("frappe.utils.now_datetime", return_value=now_datetime()):
            default, rows = all_pages()
            newest, fresh = all_pages(sort_order="newest")
            check("nonempty-multi-page-positive-control", len(rows) > 12)
            check("same-total-and-summary", (default["total_count"], default["summary"]) == (newest["total_count"], newest["summary"]))
            check("same-visible-facts", {r["request"]: r for r in rows} == {r["request"]: r for r in fresh})
            expected = frappe.qb.get_query("SHD Request", fields=["name"],
                filters=[["status", "not in", ["Closed", "Rejected", "Cancelled", "Duplicate"]]],
                order_by="creation desc, name asc", ignore_permissions=False).run(as_dict=True)
            check("global-newest-before-pagination", [r["request"] for r in fresh] == [r.name for r in expected])
            check("no-duplicates-across-pages", len({r["request"] for r in fresh}) == len(fresh))
            check("explicit-default-compatible", get_sla_queue() == get_sla_queue(sort_order="sla"))
            check("rpc-forwards-new-sort", sla_queue(sort_order="newest") == get_sla_queue(sort_order="newest"))
            rank = {s: i for i, s in enumerate(("overdue_response", "overdue_restoration", "due_soon", "missing_deadline", "on_wait", "on_track"))}
            check("original-sla-group-order", [rank[r["sla_status"]] for r in rows] == sorted(rank[r["sla_status"]] for r in rows))
            check("private-sort-key-not-returned", all("_sort_key" not in r and r["created_at"] for r in rows))
            for sort in ("sla", "newest"):
                _, received = all_pages(status="Received", sort_order=sort)
                check(sort + "-received-state-only", received and all(r["status"] == "Received" for r in received))
                _, combined = all_pages(status="Received", sla_status="missing_deadline", sort_order=sort)
                check(sort + "-combined-filters", combined and all(r["status"] == "Received" and r["sla_status"] == "missing_deadline" for r in combined))
                name = received[0]["request"]
                search = get_sla_queue(status="Received", search=name, sort_order=sort)
                check(sort + "-search-with-filter", [r["request"] for r in search["items"]] == [name])
            for role in ("AIS Dispatcher", "AIS Customer Portal", "AIS Field Technician"):
                user = frappe.db.get_value("Has Role", {"role": role, "parenttype": "User"}, "parent")
                check(role + "-actor-exists", bool(user))
                frappe.set_user(user)
                _, by_sla = all_pages()
                _, by_newest = all_pages(sort_order="newest")
                check(role + "-same-authorized-set", {r["request"] for r in by_sla} == {r["request"] for r in by_newest})
                check(role + "-same-authorized-facts", {r["request"]: r for r in by_sla} == {r["request"]: r for r in by_newest})
                frappe.set_user("Administrator")
            for invalid in ("creation desc", "", "oldest", None):
                try:
                    get_sla_queue(sort_order=invalid)
                except frappe.ValidationError:
                    check("reject-invalid-sort-" + str(invalid), True)
                    frappe.clear_messages()
                else:
                    check("reject-invalid-sort-" + str(invalid), False)
            frappe.set_user("Guest")
            try:
                get_sla_queue(sort_order="newest")
            except frappe.PermissionError:
                check("guest-still-denied", True)
                frappe.clear_messages()
            else:
                check("guest-still-denied", False)
    finally:
        frappe.set_user("Administrator")
    return {"success": True, "read_only": True, "checks": checks, "passed": len(checks)}
