"""Reviewed native stock counts; a pending discrepancy freezes service issues."""
import frappe
from frappe.utils import get_datetime, getdate, get_time, now_datetime
from decimal import Decimal

from smart_helpdesk.api import command
from smart_helpdesk.core import change, create, data, digest, locked, read, result, scope
from smart_helpdesk.security import roles


def assert_not_frozen(item, warehouse):
    pending = frappe.db.sql("""SELECT r.name FROM `tabSHD Stock Review` r
        JOIN `tabStock Reconciliation Item` i ON i.parent=r.reconciliation
        WHERE r.status='Pending' AND i.item_code=%s AND i.warehouse=%s FOR UPDATE""", (item, warehouse))
    if not pending:
        return
    if frappe.flags.shd_command_type in {"review_stock_reconciliation", "revise_stock_review", "release_reservation", "return_unused_material"} and (
        frappe.session.user == "Administrator" or "AIS Service Manager" in roles()
    ):
        return
    frappe.throw("STOCK_REVIEW_PENDING: resolve the physical discrepancy before issuing or reserving material")


def is_frozen(item, warehouse):
    return bool(frappe.db.sql("""SELECT r.name FROM `tabSHD Stock Review` r
        JOIN `tabStock Reconciliation Item` i ON i.parent=r.reconciliation
        WHERE r.status='Pending' AND i.item_code=%s AND i.warehouse=%s LIMIT 1""", (item, warehouse)))


def binding(doc):
    return {"company": doc.company, "posting_date": str(getdate(doc.posting_date)), "posting_time": get_time(doc.posting_time).isoformat(),
            "set_posting_time": int(doc.set_posting_time or 0),
            "purpose": doc.purpose, "expense_account": doc.expense_account, "cost_center": doc.cost_center,
            "items": [{"row": r.name, "item": r.item_code, "warehouse": r.warehouse,
                       "qty": format(Decimal(str(r.qty)).normalize(), "f"),
                       "valuation_rate": format(Decimal(str(r.valuation_rate)).normalize(), "f")} for r in doc.items]}


def check_evidence(doc, evidence_refs):
    refs = data(evidence_refs)
    if not isinstance(refs, list) or not refs or any(not isinstance(name, str) for name in refs):
        frappe.throw("Private evidence file references required")
    for name in refs:
        file = frappe.get_doc("File", name)
        file.check_permission("read")
        if not file.is_private or (file.attached_to_doctype, file.attached_to_name) != (doc.doctype, doc.name):
            frappe.throw("Evidence must be private and attached to this stock count")
    return refs


def lock_rows(wo, doc):
    from smart_helpdesk.inventory import bin_balance, warehouse_scope
    if doc.company != wo.company or doc.purpose != "Stock Reconciliation":
        frappe.throw("Stock count must be a reconciliation in the work order company")
    if doc.get("custom_shd_work_order") and doc.custom_shd_work_order != wo.name:
        frappe.throw("Stock count belongs to a different work order")
    for item, warehouse in sorted({(r.item_code, r.warehouse) for r in doc.items}):
        warehouse_scope(wo, warehouse)
        bin_balance(item, warehouse, doc.company)


@command("AIS Warehouse Keeper")
def create_stock_count(work_order_id, counts, reason):
    """Prepare a scoped native draft without granting keepers submit authority."""
    from smart_helpdesk.core import number
    from smart_helpdesk.inventory import bin_balance, warehouse_scope
    wo = locked("SHD Work Order", work_order_id)
    entries = data(counts)
    if not isinstance(entries, list) or not entries or not isinstance(reason, str) or not reason.strip():
        frappe.throw("Counted rows and reason required")
    seen, items = set(), []
    for entry in sorted(entries, key=lambda r: (str(r.get("item")), str(r.get("warehouse")))):
        if set(entry) != {"item", "warehouse", "quantity"} or (entry["item"], entry["warehouse"]) in seen:
            frappe.throw("Unique item, warehouse and counted quantity rows required")
        seen.add((entry["item"], entry["warehouse"]))
        warehouse_scope(wo, entry["warehouse"])
        balance = bin_balance(entry["item"], entry["warehouse"], wo.company)
        items.append({"item_code": entry["item"], "warehouse": entry["warehouse"],
            "qty": float(number(entry["quantity"], False)), "valuation_rate": balance.valuation_rate})
    doc = frappe.get_doc({"doctype": "Stock Reconciliation", "company": wo.company,
        "purpose": "Stock Reconciliation", "custom_shd_work_order": wo.name,
        "posting_date": getdate(now_datetime()), "posting_time": now_datetime().time(),
        "set_posting_time": 1, "items": items, "remarks": reason})
    doc.insert()
    return {"doctype": doc.doctype, "name": doc.name, "docstatus": 0, "expected_modified": str(doc.modified)}


@command("AIS Warehouse Keeper")
def prepare_stock_review(work_order_id, reconciliation, reason, evidence_refs):
    wo = locked("SHD Work Order", work_order_id)
    doc = frappe.get_doc("Stock Reconciliation", reconciliation, for_update=True)
    doc.check_permission("read")
    if doc.docstatus != 0 or not isinstance(reason, str) or not reason.strip():
        frappe.throw("Draft stock count and reason required")
    if getdate(doc.posting_date) != getdate(now_datetime()):
        frappe.throw("This delivery profile supports current-day counts only")
    # Native reconciliation otherwise replaces posting_time at submission,
    # invalidating the physical cutoff after the manager reviewed it.
    doc.check_permission("write")
    doc.set_posting_time = 1
    doc.save()
    doc.reload()
    lock_rows(wo, doc)
    refs = check_evidence(doc, evidence_refs)
    warehouses = {r.warehouse for r in doc.items}
    review = create("SHD Stock Review", {**scope(wo), "work_order": wo.name,
        "reconciliation": doc.name, "binding_hash": digest(binding(doc)), "reason": reason,
        "evidence_refs": refs, "cut_off": now_datetime(),
        "warehouse": next(iter(warehouses)) if len(warehouses) == 1 else None,
        "details": {"evidence_hash": evidence_hash(refs), "native_modified": str(doc.modified)}}, "Pending")
    return {**result(review), "binding_hash": review.binding_hash, "expected_modified": str(doc.modified)}


@command()
def review_stock_reconciliation(reconciliation, expected_modified, binding_hash, reason, evidence_refs):
    name = frappe.db.get_value("SHD Stock Review", {"reconciliation": reconciliation, "status": "Pending"})
    if not name:
        frappe.throw("Pending stock review required")
    initial = read("SHD Stock Review", name)
    wo = locked("SHD Work Order", initial.work_order)
    doc = frappe.get_doc("Stock Reconciliation", reconciliation, for_update=True)
    review = locked("SHD Stock Review", name)
    if frappe.session.user != "Administrator" and frappe.session.user in {
        review.owner, doc.owner, (data(review.details) or {}).get("recounted_by")
    }:
        frappe.throw("Stock count maker cannot approve their own count", frappe.PermissionError)
    from smart_helpdesk.core import check_modified
    check_modified(doc, expected_modified)
    if doc.docstatus != 0 or digest(binding(doc)) != binding_hash or review.binding_hash != binding_hash:
        frappe.throw("STALE_APPROVAL: stock count changed")
    if not isinstance(reason, str) or not reason.strip():
        frappe.throw("Approval reason required")
    refs = check_evidence(doc, evidence_refs)
    if sorted(refs) != sorted(data(review.evidence_refs)) or evidence_hash(refs) != (data(review.details) or {}).get("evidence_hash"):
        frappe.throw("STALE_APPROVAL: stock count evidence changed")
    lock_rows(wo, doc)
    from smart_helpdesk.inventory import held
    for row in doc.items:
        if row.qty < held(row.item_code, row.warehouse):
            frappe.throw("STOCK_COUNT_BELOW_HOLDS: resolve reservations before approving the counted quantity")
    doc.check_permission("submit")
    doc.submit()
    change(review, "StockCountApproved", {"status": "Resolved", "reviewed_by": frappe.session.user,
        "details": {"approval_reason": reason, "approved_binding_hash": binding_hash}})
    return {**result(review), "reconciliation": doc.name, "docstatus": doc.docstatus}


@command()
def revise_stock_review(review, expected_revision, expected_modified, quantities, reason, evidence_refs):
    """A documented recount replaces the binding while the same stock stays frozen."""
    from smart_helpdesk.core import check_modified
    from smart_helpdesk.procurement import check_revision
    initial = read("SHD Stock Review", review)
    wo = locked("SHD Work Order", initial.work_order)
    doc = frappe.get_doc("Stock Reconciliation", initial.reconciliation, for_update=True)
    record = locked("SHD Stock Review", review)
    check_revision(record, expected_revision)
    check_modified(doc, expected_modified)
    entries = data(quantities)
    if record.status != "Pending" or doc.docstatus != 0 or not isinstance(reason, str) or not reason.strip():
        frappe.throw("Pending draft review and recount reason required")
    if not isinstance(entries, list) or len(entries) != len(doc.items):
        frappe.throw("Recount must identify every original stock count row")
    from smart_helpdesk.core import number
    rows = {row.name: row for row in doc.items}
    if {entry.get("row") for entry in entries} != set(rows):
        frappe.throw("Recount row identities changed")
    lock_rows(wo, doc)
    old_hash = record.binding_hash
    for entry in entries:
        if set(entry) != {"row", "quantity"}:
            frappe.throw("Only counted quantity can change during a recount")
        rows[entry["row"]].qty = float(number(entry["quantity"], False))
    doc.check_permission("write")
    doc.save()
    refs = check_evidence(doc, evidence_refs)
    change(record, "StockCountRecounted", {"binding_hash": digest(binding(doc)), "reason": reason,
        "evidence_refs": refs, "details": {**(data(record.details) or {}), "previous_binding_hash": old_hash,
        "evidence_hash": evidence_hash(refs), "native_modified": str(doc.modified), "recounted_by": frappe.session.user}})
    return {**result(record), "binding_hash": record.binding_hash, "expected_modified": str(doc.modified)}


def protect_reconciliation(doc, method=None):
    if not frappe.db.exists("DocType", "SHD Stock Review"):
        return
    review = frappe.db.get_value("SHD Stock Review", {"reconciliation": doc.name}, ["name", "status"], as_dict=True)
    if method == "before_submit" and not review and frappe.db.exists("SHD Access Grant", {
        "company": doc.company, "resource_type": ["in", ["All", "Inventory"]], "status": "Active",
    }):
        frappe.throw("Service inventory counts require a stock review before submission")
    if review and method == "before_submit" and frappe.flags.shd_command_type != "review_stock_reconciliation":
        frappe.throw("Reviewed service stock counts must use the manager approval command")
    if review and method == "validate" and review.status == "Pending":
        old = doc.get_doc_before_save()
        if old and digest(binding(old)) != digest(binding(doc)) and frappe.flags.shd_command_type != "revise_stock_review":
            frappe.throw("Pending stock count is bound to a review; create a new count after resolving this review")
    if review and method in ("on_trash", "before_cancel"):
        frappe.throw("Service count history requires a new traced correction; direct deletion/cancellation is blocked")


def evidence_hash(refs):
    return digest([{ "name": name, "hash": frappe.db.get_value("File", name, "content_hash") }
                   for name in sorted(refs)])
