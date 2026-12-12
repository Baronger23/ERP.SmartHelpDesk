"""Demand fulfilment is traced allocation, not total warehouse stock or PO status."""
from datetime import timedelta
from decimal import Decimal

import frappe
from frappe.utils import get_datetime, getdate, now_datetime

from smart_helpdesk.api import command
from smart_helpdesk.core import change, create, data, digest, locked, number, read, result, same_scope, scope


def check_open(doc):
    if doc.status in ("Cancelled", "Closed short", "Fulfilled"):
        frappe.throw("Demand is terminal; review its original supply instead of buying again")


def check_revision(doc, expected):
    if isinstance(expected, bool) or str(expected) != str(doc.revision):
        frappe.throw("STALE_VERSION: resource changed")


def root_hold(hold):
    visited = set()
    while hold.name not in visited:
        visited.add(hold.name)
        parent = hold.get("source_reservation") or (data(hold.details) or {}).get("source_reservation")
        if not parent:
            return hold
        ancestor = read("SHD Reservation", parent)
        same_scope(hold, ancestor)
        if ancestor.work_order != hold.work_order or ancestor.item != hold.item:
            frappe.throw("Invalid custody chain")
        hold = ancestor
    frappe.throw("Invalid custody cycle")


def allocated_quantity(doc):
    if not (data(doc.details) or {}).get("allocation_initialized"):
        return None
    holds = frappe.get_all("SHD Reservation", filters={"work_order": doc.work_order, "item": doc.item}, fields=["*"])
    by_name = {r.name: r for r in holds}
    uses = frappe.get_all("SHD Material Use", filters={"work_order": doc.work_order, "item": doc.item},
                         fields=["reservation", "quantity"])
    allocations = frappe.get_all("SHD Supply Allocation", filters={"demand": doc.name, "status": "Allocated"}, fields=["*"])
    if frappe.flags.shd_command:
        # Commands can wait behind a consumer/return after their first read.
        # Current locking reads avoid deciding a purchase from an older snapshot.
        holds = frappe.db.sql("SELECT * FROM `tabSHD Reservation` WHERE work_order=%s AND item=%s ORDER BY name FOR UPDATE",
                              (doc.work_order, doc.item), as_dict=True)
        by_name = {r.name: r for r in holds}
        uses = frappe.db.sql("SELECT reservation,quantity FROM `tabSHD Material Use` WHERE work_order=%s AND item=%s ORDER BY name FOR UPDATE",
                             (doc.work_order, doc.item), as_dict=True)
        allocations = frappe.db.sql("SELECT * FROM `tabSHD Supply Allocation` WHERE demand=%s AND status='Allocated' ORDER BY name FOR UPDATE",
                                    doc.name, as_dict=True)
    total = Decimal(0)
    for allocation in allocations:
        ids = {allocation.reservation}
        for _ in range(len(holds)):
            found = {h.name for h in holds if (h.source_reservation or (data(h.details) or {}).get("source_reservation")) in ids}
            if found <= ids:
                break
            ids |= found
        consumed = sum((Decimal(str(u.quantity)) for u in uses if u.reservation in ids), Decimal(0))
        committed = sum((Decimal(str(h.remaining_qty)) for name, h in by_name.items()
                         if name in ids and h.status in ("Held", "Partially consumed")), Decimal(0))
        total += min(Decimal(str(allocation.allocated_qty)), consumed + committed)
    return total


def allocation(doc, reservation, quantity, receipt=None, source_row=None):
    hold = locked("SHD Reservation", reservation)
    same_scope(doc, hold)
    if hold.work_order != doc.work_order or hold.item != doc.item:
        frappe.throw("Allocation must belong to this demand's work order and item")
    root = root_hold(hold)
    # A custody tree belongs to one allocation. Splitting stock across demands
    # requires separate holds; transfers never create another allocatable source.
    if frappe.db.exists("SHD Supply Allocation", {"reservation": root.name}):
        frappe.throw("Reservation custody is already allocated")
    qty = number(quantity)
    if hold.status not in ("Held", "Partially consumed") or qty > Decimal(str(hold.remaining_qty)):
        frappe.throw("Allocation requires an open hold with sufficient remaining quantity")
    covered = allocated_quantity(doc) or Decimal(0)
    if covered + qty > Decimal(str(doc.quantity)):
        frappe.throw("Allocation exceeds demand")
    return create("SHD Supply Allocation", {**scope(doc), "work_order": doc.work_order, "demand": doc.name,
        "item": doc.item, "warehouse": root.warehouse, "reservation": root.name, "allocated_qty": qty,
        "purchase_receipt": receipt, "source_row": source_row}, "Allocated")


def initialize_allocation(doc, *, use_available=True):
    """Only called for a new requisition or an explicit reconciled initialization."""
    from smart_helpdesk.inventory import bin_balance, held, reserve
    wo = read("SHD Work Order", doc.work_order)
    if (data(doc.details) or {}).get("allocation_initialized"):
        return
    change(doc, "DemandAllocationInitialized", {"details": {**(data(doc.details) or {}), "allocation_initialized": True}})
    bin_balance(doc.item, doc.warehouse, doc.company)
    for hold in frappe.get_all("SHD Reservation", filters={"work_order": wo.name, "item": doc.item,
            "warehouse": doc.warehouse, "status": ["in", ["Held", "Partially consumed"]]}, fields=["*"]):
        root = root_hold(hold)
        if frappe.db.exists("SHD Supply Allocation", {"reservation": root.name}):
            continue
        needed = Decimal(str(doc.quantity)) - (allocated_quantity(doc) or Decimal(0))
        if needed <= 0:
            break
        allocation(doc, hold.name, min(needed, Decimal(str(hold.remaining_qty))))
    if use_available:
        balance = bin_balance(doc.item, doc.warehouse, doc.company)
        available = max(Decimal(0), Decimal(str(balance.actual_qty)) - held(doc.item, doc.warehouse))
        needed = max(Decimal(0), Decimal(str(doc.quantity)) - (allocated_quantity(doc) or Decimal(0)))
        qty = min(available, needed)
        if qty:
            expiry = max(get_datetime(doc.needed_at) + timedelta(days=1), now_datetime() + timedelta(days=1))
            hold = reserve(doc.work_order, doc.item, doc.warehouse, str(qty), str(expiry))
            allocation(doc, hold["name"], qty)


def open_supply(doc):
    return Decimal(str(frappe.db.sql("""SELECT COALESCE(SUM(GREATEST(0, i.qty-i.received_qty)),0)
        FROM `tabPurchase Order Item` i JOIN `tabPurchase Order` p ON p.name=i.parent
        WHERE p.docstatus=1 AND p.status NOT IN ('Closed','Cancelled') AND p.custom_shd_demand=%s
        AND p.company=%s AND i.item_code=%s""", (doc.name, doc.company, doc.item))[0][0]))


def refresh_status(doc):
    covered = allocated_quantity(doc)
    if covered is not None and doc.status not in ("Cancelled", "Closed short"):
        status = "Fulfilled" if covered >= Decimal(str(doc.quantity)) else "Partially fulfilled" if covered else "Ordered" if open_supply(doc) else "Open"
        change(doc, "DemandSupplyReconciled", {"status": status})


@command("AIS Purchasing", "AIS Warehouse Keeper", "AIS Dispatcher")
def allocate_demand_supply(demand, expected_revision, reservation, quantity, reason):
    doc = locked("SHD Demand", demand)
    check_revision(doc, expected_revision)
    check_open(doc)
    if not isinstance(reason, str) or not reason.strip():
        frappe.throw("Allocation reason required")
    if not (data(doc.details) or {}).get("allocation_initialized"):
        change(doc, "DemandAllocationInitialized", {"details": {**(data(doc.details) or {}),
            "allocation_initialized": True, "allocation_reason": reason}})
    record = allocation(doc, reservation, quantity)
    refresh_status(doc)
    return {**result(doc), "allocation": record.name}


@command("AIS Purchasing")
def update_demand_eta(demand, expected_revision, eta, reason):
    doc = locked("SHD Demand", demand)
    check_revision(doc, expected_revision)
    check_open(doc)
    if not isinstance(reason, str) or not reason.strip():
        frappe.throw("ETA change reason required")
    try:
        date = getdate(eta)
    except (TypeError, ValueError):
        frappe.throw("ETA must be a valid date")
    change(doc, "DemandETAUpdated", {"eta": date, "details": {**(data(doc.details) or {}),
        "eta_reason": reason, "eta_actor": frappe.session.user, "previous_eta": str(doc.eta) if doc.eta else None}})
    return result(doc)


@command()
def close_remaining_demand(demand, expected_revision, reason):
    doc = locked("SHD Demand", demand)
    check_revision(doc, expected_revision)
    check_open(doc)
    covered = allocated_quantity(doc)
    if covered is None or not isinstance(reason, str) or not reason.strip():
        frappe.throw("Reconciled allocation and closure reason required")
    if open_supply(doc):
        frappe.throw("Resolve or close pending purchase supply before closing demand short")
    missing = max(Decimal(0), Decimal(str(doc.quantity)) - covered)
    if not missing:
        frappe.throw("Demand is fully covered; no shortfall to waive")
    change(doc, "DemandClosedShort", {"status": "Closed short", "details": {**(data(doc.details) or {}),
        "waived_quantity": str(missing), "closure_reason": reason, "closed_by": frappe.session.user}})
    return result(doc)


@command("AIS Purchasing")
def prepare_supplementary_purchase(demand, expected_revision, supplier, rate, delivery_date, reason):
    doc = locked("SHD Demand", demand)
    check_revision(doc, expected_revision)
    check_open(doc)
    covered = allocated_quantity(doc)
    if covered is None or not isinstance(reason, str) or not reason.strip():
        frappe.throw("Reconciled allocation and purchase reason required")
    if frappe.db.exists("SHD Demand Supply", {"demand": demand, "status": "Draft"}):
        frappe.throw("Review the existing draft purchase before preparing another")
    qty = max(Decimal(0), Decimal(str(doc.quantity)) - covered - open_supply(doc))
    if not qty:
        frappe.throw("Existing allocation or open supply covers demand")
    mr = frappe.get_doc({"doctype": "Material Request", "company": doc.company, "material_request_type": "Purchase",
        "custom_shd_demand": doc.name, "schedule_date": getdate(delivery_date),
        "items": [{"item_code": doc.item, "warehouse": doc.warehouse, "qty": float(qty),
                   "schedule_date": getdate(delivery_date)}]})
    mr.insert(ignore_permissions=True)
    mr.flags.ignore_permissions = True
    mr.submit()
    from erpnext.stock.doctype.material_request.material_request import make_purchase_order
    from smart_helpdesk.inventory import purchase_binding
    po = make_purchase_order(mr.name)
    po.supplier = supplier
    po.custom_shd_demand = doc.name
    po.schedule_date = getdate(delivery_date)
    for row in po.items:
        row.rate = float(number(rate, False))
        row.schedule_date = getdate(delivery_date)
    po.insert(ignore_permissions=True)
    record = create("SHD Demand Supply", {**scope(doc), "work_order": doc.work_order,
        "demand": doc.name, "item": doc.item, "warehouse": doc.warehouse, "material_request": mr.name,
        "purchase_order": po.name, "link_kind": "Supplement", "ordered_qty": qty,
        "binding_hash": digest(purchase_binding(po)), "prepared_by": frappe.session.user,
        "details": {"reason": reason, "native_modified": str(po.modified)}}, "Draft")
    change(doc, "SupplementaryPurchasePrepared", {"details": {**(data(doc.details) or {}), "last_supply": record.name}})
    return {**result(record), "purchase_order": po.name, "binding_hash": record.binding_hash}


@command()
def approve_supplementary_purchase(supply, expected_revision, binding_hash, reason):
    initial = read("SHD Demand Supply", supply)
    doc = locked("SHD Demand", initial.demand)
    check_open(doc)
    record = locked("SHD Demand Supply", supply)
    check_revision(record, expected_revision)
    po = frappe.get_doc("Purchase Order", record.purchase_order, for_update=True)
    from smart_helpdesk.inventory import purchase_binding, _native_purchase_posting
    if frappe.session.user != "Administrator" and record.prepared_by == frappe.session.user:
        frappe.throw("Purchase maker cannot approve their own purchase", frappe.PermissionError)
    if po.docstatus != 0 or record.status != "Draft" or record.binding_hash != binding_hash or digest(purchase_binding(po)) != binding_hash:
        frappe.throw("STALE_APPROVAL: supplementary purchase changed")
    if not isinstance(reason, str) or not reason.strip():
        frappe.throw("Approval reason required")
    covered = allocated_quantity(doc)
    if covered is None or Decimal(str(record.ordered_qty)) > max(Decimal(0), Decimal(str(doc.quantity)) - covered - open_supply(doc)):
        frappe.throw("Demand supply changed; prepare a new purchase decision")
    po.flags.ignore_permissions = True
    with _native_purchase_posting():
        po.submit()
    change(record, "SupplementaryPurchaseApproved", {"status": "Ordered", "approved_by": frappe.session.user,
        "details": {**(data(record.details) or {}), "approval_reason": reason}})
    change(doc, "DemandSupplementarySupplyOrdered", {"eta": getdate(po.schedule_date)})
    return {**result(record), "purchase_order": po.name, "docstatus": 1}


@command("AIS Warehouse Keeper")
def return_rejected_purchase(purchase_receipt, quantity, reason):
    receipt = frappe.get_doc("Purchase Receipt", purchase_receipt)
    if not receipt.get("custom_shd_demand"):
        frappe.throw("Service purchase receipt required")
    doc = locked("SHD Demand", receipt.custom_shd_demand)
    receipt = frappe.get_doc("Purchase Receipt", purchase_receipt, for_update=True)
    if receipt.docstatus != 1 or receipt.is_return or len(receipt.items) != 1 or not isinstance(reason, str) or not reason.strip():
        frappe.throw("Submitted original one-item receipt and return reason required")
    wo = read("SHD Work Order", doc.work_order)
    from smart_helpdesk.inventory import _native_purchase_posting, bin_balance, warehouse_scope
    source = receipt.items[0]
    if receipt.company != doc.company or source.item_code != doc.item or source.warehouse != doc.warehouse:
        frappe.throw("Receipt must match the demand company, item and warehouse")
    warehouse_scope(wo, source.rejected_warehouse)
    if not source.rejected_qty or not frappe.db.get_value("Warehouse", source.rejected_warehouse, "is_rejected_warehouse"):
        frappe.throw("Receipt has no marked rejected stock to return")
    bin_balance(source.item_code, source.rejected_warehouse, doc.company)
    qty = number(quantity)
    from erpnext.stock.doctype.purchase_receipt.purchase_receipt import make_purchase_return_against_rejected_warehouse
    with _native_purchase_posting():
        returned = make_purchase_return_against_rejected_warehouse(receipt.name)
        if len(returned.items) != 1:
            frappe.throw("Return source is no longer available")
        row = returned.items[0]
        available = abs(Decimal(str(row.rejected_qty or row.received_qty or row.qty)))
        if not available or qty > available:
            frappe.throw("Return exceeds rejected quantity remaining on the receipt")
        factor = qty / available
        for field in ("qty", "received_qty", "rejected_qty", "stock_qty"):
            if row.get(field):
                row.set(field, float(Decimal(str(row.get(field))) * factor))
        returned.custom_shd_demand = doc.name
        returned.remarks = reason
        returned.insert(ignore_permissions=True)
        returned.flags.ignore_permissions = True
        returned.submit()
    change(doc, "RejectedPurchaseReturned", {"details": {**(data(doc.details) or {}),
        "last_supplier_return": returned.name, "supplier_return_reason": reason}})
    return {**result(doc), "purchase_return": returned.name, "returned_quantity": str(qty)}


@command("AIS Purchasing")
def refresh_purchase_decision(supply, expected_revision, expected_modified, reason):
    """Bind a revised native draft to a new maker decision without losing its origin."""
    from smart_helpdesk.core import check_modified
    from smart_helpdesk.inventory import purchase_binding
    initial = read("SHD Demand Supply", supply)
    demand = locked("SHD Demand", initial.demand)
    check_open(demand)
    record = locked("SHD Demand Supply", supply)
    check_revision(record, expected_revision)
    po = frappe.get_doc("Purchase Order", record.purchase_order, for_update=True)
    po.check_permission("write")
    check_modified(po, expected_modified)
    if record.status != "Draft" or po.docstatus != 0 or not isinstance(reason, str) or not reason.strip():
        frappe.throw("Draft purchase and reason required")
    if po.company != demand.company or po.get("custom_shd_demand") != demand.name or any(
        r.item_code != demand.item or r.warehouse != demand.warehouse for r in po.items
    ):
        frappe.throw("Purchase scope differs from the original demand")
    qty = sum((Decimal(str(r.qty)) for r in po.items), Decimal(0))
    covered = allocated_quantity(demand)
    if covered is None or qty <= 0 or qty > max(Decimal(0), Decimal(str(demand.quantity)) - covered - open_supply(demand)):
        frappe.throw("Revised draft exceeds the remaining traced demand")
    value = digest(purchase_binding(po))
    change(record, "PurchaseDecisionRefreshed", {"binding_hash": value, "ordered_qty": qty,
        "prepared_by": frappe.session.user, "details": {**(data(record.details) or {}), "reason": reason,
            "native_modified": str(po.modified), "previous_binding_hash": record.binding_hash}})
    if record.link_kind == "Primary":
        change(demand, "PrimaryPurchaseDecisionRefreshed", {"details": {**(data(demand.details) or {}),
            "purchase_binding_hash": value, "purchase_prepared_by": frappe.session.user}})
    return {**result(record), "purchase_order": po.name, "binding_hash": value}


@command()
def close_purchase_supply(demand, expected_revision, purchase_order, reason):
    """Close the remaining native order before a replacement buying decision."""
    doc = locked("SHD Demand", demand)
    check_revision(doc, expected_revision)
    check_open(doc)
    if not isinstance(reason, str) or not reason.strip():
        frappe.throw("Supplier closure justification required")
    from smart_helpdesk.inventory import usable_warehouse
    usable_warehouse(read("SHD Work Order", doc.work_order), doc.warehouse)
    po = frappe.get_doc("Purchase Order", purchase_order, for_update=True)
    if po.docstatus != 1 or po.status in ("Closed", "Cancelled") or po.company != doc.company or po.get("custom_shd_demand") != doc.name:
        frappe.throw("Open submitted purchase for this demand required")
    if len(po.items) != 1 or po.items[0].item_code != doc.item or po.items[0].warehouse != doc.warehouse:
        frappe.throw("Purchase order must match the demand item and warehouse")
    # C-D17: service-manager authority is scoped to this exact service source.
    # Native PO read/write is deliberately neither required nor granted. Keep
    # the native status updater and the original actor/transaction for audit.
    po.update_status("Closed")
    name = frappe.db.get_value("SHD Demand Supply", {"purchase_order": po.name})
    if name:
        record = locked("SHD Demand Supply", name)
        change(record, "PurchaseSupplyClosed", {"status": "Closed", "details": {**(data(record.details) or {}),
            "closed_by": frappe.session.user, "closure_reason": reason}})
    change(doc, "RemainingPurchaseClosed", {"details": {**(data(doc.details) or {}),
        "closed_purchase_order": po.name, "purchase_closure_reason": reason, "purchase_closed_by": frappe.session.user}})
    return {**result(doc), "purchase_order": po.name, "purchase_status": po.status}
