"""Read-only supply contracts for Desk scheduling and field technicians."""
from datetime import UTC, datetime
from decimal import Decimal
import re
from zoneinfo import ZoneInfo

import frappe
from frappe.utils import get_system_timezone

from smart_helpdesk.core import data, scope
from smart_helpdesk.security import permits, roles

OPEN_HOLDS = ("Held", "Partially consumed")
READ_ROLES = {"AIS Warehouse Keeper", "AIS Dispatcher", "AIS Field Technician", "AIS Service Manager"}
METHOD = "smart_helpdesk.supply_queries.get_material_readiness"


def _unavailable():
    frappe.throw("RESOURCE_UNAVAILABLE", frappe.PermissionError)


def _timestamp(value, zone):
    parsed = datetime.fromisoformat(str(value))
    return parsed.replace(tzinfo=zone) if parsed.tzinfo is None else parsed.astimezone(zone)


def _source(doc, zone):
    return {"doctype": doc.doctype, "name": doc.name, "revision": int(doc.revision),
            "modified": _timestamp(doc.modified, zone).isoformat() if doc.modified else None}


def _decimal(value):
    return format(Decimal(str(value or 0)), "f")


def native_source(doc, zone):
    return {"doctype": doc.doctype, "name": doc.name, "revision": None,
            "modified": _timestamp(doc.modified, zone).isoformat()}


def scoped_order(work_order_id, allowed_roles):
    if frappe.session.user == "Guest" or (frappe.session.user != "Administrator" and not roles().intersection(allowed_roles)):
        _unavailable()
    if not isinstance(work_order_id, str) or not 1 <= len(work_order_id.strip()) <= 140:
        frappe.throw("Valid work_order_id required")
    try:
        wo = frappe.get_doc("SHD Work Order", work_order_id.strip())
    except frappe.DoesNotExistError:
        _unavailable()
    if not permits(wo, "read"):
        _unavailable()
    return wo


def read_arguments(method, unexpected, allowed):
    cmd = unexpected.pop("cmd", method)
    submitted = getattr(frappe.local, "form_dict", None) or {}
    if unexpected or cmd != method or set(submitted) - {"cmd", *allowed}:
        frappe.throw("Unexpected query arguments")


@frappe.whitelist(methods=["POST"])
def get_material_readiness(work_order_id=None, needed_at=None, **unexpected):
    read_arguments(METHOD, unexpected, {"work_order_id", "needed_at"})
    return _material_readiness(work_order_id, needed_at)


def _material_readiness(work_order_id, needed_at):
    """Observe stock and holds without creating Bin rows or command receipts.

    Ordinary reads share the request transaction's snapshot. The returned result
    is advisory; reserve/assign/consume still enforce their own locking checks.
    """
    if frappe.session.user == "Guest" or (
        frappe.session.user != "Administrator" and not READ_ROLES.intersection(roles())
    ):
        _unavailable()
    if not isinstance(work_order_id, str) or not 1 <= len(work_order_id.strip()) <= 140:
        frappe.throw("work_order_id must contain 1–140 characters")
    try:
        if not isinstance(needed_at, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?(?:Z|[+-][0-9]{2}:[0-9]{2})",
            needed_at,
        ):
            raise ValueError
        needed = datetime.fromisoformat(needed_at)
        if needed.tzinfo is None:
            raise ValueError
    except (TypeError, ValueError):
        frappe.throw("needed_at must be an ISO 8601 timestamp with an offset")

    timezone = get_system_timezone()
    zone = ZoneInfo(timezone)
    try:
        wo = frappe.get_doc("SHD Work Order", work_order_id.strip())
    except frappe.DoesNotExistError:
        _unavailable()
    if not permits(wo, "read"):
        _unavailable()
    requirements = data(wo.material_requirements) or []
    # Authorize every warehouse before reading stock. Never turn a hidden row
    # into an empty requirement or a misleading ready=true response.
    for row in requirements:
        resource = frappe._dict(doctype="SHD Reservation", **scope(wo),
                                work_order=wo.name, warehouse=row["warehouse"])
        if not permits(resource, "read"):
            _unavailable()
        wh = frappe.db.get_value("Warehouse", row["warehouse"],
                                 ["company", "is_group", "disabled"], as_dict=True)
        if not wh or wh.company != wo.company or wh.is_group or wh.disabled:
            _unavailable()

    items = []
    for row in requirements:
        item, warehouse = row["item"], row["warehouse"]
        actual = Decimal(str(frappe.db.get_value("Bin", {"item_code": item, "warehouse": warehouse},
                                               "actual_qty") or 0))
        # Aggregate ALL open holds, including other WOs and elapsed expiries.
        # Only this WO's individual reservation sources are exposed below.
        held = Decimal(str(frappe.db.sql("""SELECT COALESCE(SUM(remaining_qty), 0)
            FROM `tabSHD Reservation` WHERE item=%s AND warehouse=%s
            AND status IN ('Held', 'Partially consumed')""", (item, warehouse))[0][0]))
        reservations = frappe.get_all("SHD Reservation", filters={
            **scope(wo), "work_order": wo.name, "item": item, "warehouse": warehouse,
        }, fields=["name", "revision", "modified", "status", "remaining_qty", "expires_at"],
            order_by="creation asc, name asc")
        reserved = Decimal(0)
        sources = []
        for hold in reservations:
            expiry = _timestamp(hold.expires_at, zone)
            usable = hold.status in OPEN_HOLDS and expiry.astimezone(UTC) > needed.astimezone(UTC)
            if usable:
                reserved += Decimal(str(hold.remaining_qty))
            sources.append({"source": _source(frappe._dict(doctype="SHD Reservation", **hold), zone),
                            "status": hold.status, "remaining_qty": _decimal(hold.remaining_qty),
                            "expires_at": expiry.isoformat(), "usable_through_needed_at": usable})
        required = Decimal(str(row["quantity"]))
        items.append({"item": item, "warehouse": warehouse,
                      "uom": frappe.db.get_value("Item", item, "stock_uom"),
                      "required_qty": _decimal(required), "actual_qty": _decimal(actual),
                      "held_qty": _decimal(held), "available_qty": _decimal(actual - held),
                      "reserved_for_work_order_qty": _decimal(reserved),
                      "shortage_qty": _decimal(max(Decimal(0), required - reserved)),
                      "reservations": sources})
    return {"contract_version": "1.0", "observed_at": datetime.now(UTC).isoformat(),
            "timezone": timezone, "data": {"work_order": _source(wo, zone),
            "needed_at": needed.isoformat(), "ready": all(Decimal(i["shortage_qty"]) == 0 for i in items),
            "items": items}}


@frappe.whitelist(methods=["POST"])
def get_expired_reservations(offset=0, limit=20, **unexpected):
    """Permission-filtered queue; expiration never changes a hold's state."""
    method = "smart_helpdesk.supply_queries.get_expired_reservations"
    if frappe.session.user == "Guest" or (frappe.session.user != "Administrator" and not roles().intersection(
        {"AIS Warehouse Keeper", "AIS Dispatcher", "AIS Service Manager"}
    )):
        _unavailable()
    cmd = unexpected.pop("cmd", method)
    submitted = getattr(frappe.local, "form_dict", None) or {}
    if unexpected or cmd != method or set(submitted) - {"cmd", "offset", "limit"}:
        frappe.throw("Unexpected expired reservation arguments")
    if isinstance(offset, bool) or isinstance(limit, bool) or not str(offset).isdigit() or not str(limit).isdigit():
        frappe.throw("Non-negative offset and limit from 1 to 100 required")
    offset, limit = int(offset), int(limit)
    if not 1 <= limit <= 100:
        frappe.throw("Limit must be from 1 to 100")
    from frappe.utils import now_datetime
    orders = frappe.qb.get_query("SHD Work Order", fields=["name"], ignore_permissions=False)
    reservation = frappe.qb.DocType("SHD Reservation")
    query = frappe.qb.get_query("SHD Reservation", fields=[
        "name", "revision", "modified", "work_order", "item", "warehouse", "status", "remaining_qty", "expires_at",
    ], filters={"status": ["in", list(OPEN_HOLDS)], "expires_at": ["<=", now_datetime()]},
        order_by="expires_at asc, name asc", limit=limit + 1, ignore_permissions=False)
    rows = query.where(reservation.work_order.isin(orders)).offset(offset).run(as_dict=True)
    timezone = get_system_timezone()
    zone = ZoneInfo(timezone)
    items = []
    for row in rows[:limit]:
        wo = frappe.get_doc("SHD Work Order", row.work_order)
        if not permits(wo, "read"):
            _unavailable()
        items.append({"source": _source(frappe._dict(doctype="SHD Reservation", **row), zone),
                      "work_order": _source(wo, zone), "item": row.item, "warehouse": row.warehouse,
                      "status": row.status, "remaining_qty": _decimal(row.remaining_qty),
                      "expires_at": _timestamp(row.expires_at, zone).isoformat()})
    return {"contract_version": "1.0", "observed_at": datetime.now(UTC).isoformat(),
            "timezone": timezone, "data": {"items": items},
            "page": {"offset": offset, "limit": limit, "has_more": len(rows) > limit}}


@frappe.whitelist(methods=["POST"])
def get_material_readiness_v2(work_order_id=None, needed_at=None, **unexpected):
    read_arguments("smart_helpdesk.supply_queries.get_material_readiness_v2", unexpected, {"work_order_id", "needed_at"})
    return material_readiness_v2(work_order_id, needed_at)


@frappe.whitelist(methods=["POST"])
def get_material_item_info(work_order_id=None, items=None, **unexpected):
    """Labels/units for material references visible on one authorized work order."""
    from smart_helpdesk.core import data

    read_arguments("smart_helpdesk.supply_queries.get_material_item_info", unexpected, {"work_order_id", "items"})
    wo = scoped_order(work_order_id, READ_ROLES | {"AIS Purchasing"})
    codes = data(items)
    if not isinstance(codes, list) or not 1 <= len(codes) <= 100 or any(
        not isinstance(code, str) or not 1 <= len(code) <= 140 for code in codes
    ):
        frappe.throw("One to 100 material references required")
    wanted = set(codes)
    visible = set()
    for doctype in ("SHD Material Plan Line", "SHD Reservation", "SHD Material Use", "SHD Material Return", "SHD Demand"):
        if frappe.has_permission(doctype, "read"):
            visible.update(frappe.get_list(doctype, filters={"work_order": wo.name, "item": ["in", sorted(wanted)]},
                                           pluck="item", distinct=True, limit_page_length=100))
    if wanted - visible:
        _unavailable()
    return {"items": [{"name": code, "item_name": frappe.db.get_value("Item", code, "item_name"),
                       "stock_uom": frappe.db.get_value("Item", code, "stock_uom")} for code in sorted(wanted)]}


def material_readiness_v2(work_order_id, needed_at):
    """Custody-aware remaining requirements for HTTP and server callers."""
    legacy = _material_readiness(work_order_id, needed_at)
    wo = frappe.get_doc("SHD Work Order", work_order_id.strip())
    from smart_helpdesk.materials import state
    rows = state(wo, datetime.fromisoformat(needed_at).astimezone(ZoneInfo(legacy["timezone"])).replace(tzinfo=None))
    zone = ZoneInfo(legacy["timezone"])
    items = []
    location_keys = set()
    for row in rows:
        locations = sorted({h.warehouse for h in row["holds"]} | {row["line"].warehouse})
        for warehouse in locations:
            resource = frappe._dict(doctype="SHD Reservation", **scope(wo), work_order=wo.name, warehouse=warehouse)
            if not permits(resource, "read"):
                _unavailable()
            location_keys.add((row["line"].item, warehouse))
        holds = [{"source": _source(frappe._dict(doctype="SHD Reservation", **h), zone),
                  "warehouse": h.warehouse, "status": h.status, "remaining_qty": _decimal(h.remaining_qty),
                  "expires_at": _timestamp(h.expires_at, zone).isoformat()} for h in row["holds"]]
        expired = sum((Decimal(str(hold.remaining_qty or 0)) for hold in row["holds"]
                       if hold.status in OPEN_HOLDS and _timestamp(hold.expires_at, zone) <= datetime.fromisoformat(needed_at)),
                      Decimal(0))
        items.append({"plan_line": _source(frappe._dict(doctype="SHD Material Plan Line", **row["line"]), zone)
                      if row["line"].name else None, "item": row["line"].item, "warehouse": row["line"].warehouse,
                      "uom": frappe.db.get_value("Item", row["line"].item, "stock_uom"),
                      **{key: _decimal(row[key]) for key in ("planned_qty", "consumed_qty", "remaining_required_qty",
                                                            "usable_reserved_qty", "shortage_qty")},
                      "expired_before_needed_at_qty": _decimal(expired),
                      "reservations": holds})
    location_rows = []
    for item, warehouse in sorted(location_keys):
        actual = Decimal(str(frappe.db.get_value("Bin", {"item_code": item, "warehouse": warehouse}, "actual_qty") or 0))
        committed = Decimal(str(frappe.db.sql("""SELECT COALESCE(SUM(remaining_qty),0) FROM `tabSHD Reservation`
            WHERE item=%s AND warehouse=%s AND status IN ('Held','Partially consumed')""", (item, warehouse))[0][0]))
        location_rows.append({"item": item, "warehouse": warehouse,
            "uom": frappe.db.get_value("Item", item, "stock_uom"), "actual_qty": _decimal(actual),
            "held_qty": _decimal(committed), "available_qty": _decimal(actual - committed)})
    return {"contract_version": "2.0", "observed_at": legacy["observed_at"], "timezone": legacy["timezone"],
            "data": {"work_order": legacy["data"]["work_order"], "needed_at": legacy["data"]["needed_at"],
                     "ready": all(Decimal(r["shortage_qty"]) == 0 for r in items), "items": items, "locations": location_rows}}


def _received_totals(receipts, rows):
    """ERPNext rejected-only returns put the negative quantity in qty, not rejected_qty."""
    returns = {receipt.name for receipt in receipts if receipt.is_return}
    accepted, rejected = Decimal(0), Decimal(0)
    for row in rows:
        qty = Decimal(str(row.qty or 0))
        if row.parent in returns and row.return_qty_from_rejected_warehouse:
            rejected += qty
        else:
            accepted += qty
            rejected += Decimal(str(row.rejected_qty or 0))
    return accepted, rejected


@frappe.whitelist(methods=["POST"])
def get_supply_status(work_order_id=None, **unexpected):
    read_arguments("smart_helpdesk.supply_queries.get_supply_status", unexpected, {"work_order_id"})
    return supply_status(work_order_id)


def supply_status(work_order_id):
    from smart_helpdesk.ui_readmodels import supply_breakdown, demand_history
    wo = scoped_order(work_order_id, READ_ROLES | {"AIS Purchasing"})
    from smart_helpdesk.procurement import allocated_quantity
    timezone = get_system_timezone()
    zone = ZoneInfo(timezone)
    demands = []
    for row in frappe.get_list("SHD Demand", filters={"work_order": wo.name}, fields=["name"], limit_page_length=0):
        doc = frappe.get_doc("SHD Demand", row.name)
        resource = frappe._dict(doctype="SHD Reservation", **scope(wo), warehouse=doc.warehouse, work_order=wo.name)
        if not permits(resource, "read"):
            _unavailable()
        orders = frappe.get_all("Purchase Order", filters={"custom_shd_demand": doc.name, "docstatus": 1}, pluck="name")
        ordered = sum((Decimal(str(r.qty)) for r in frappe.get_all("Purchase Order Item",
            filters={"parent": ["in", orders], "item_code": doc.item}, fields=["qty"])) , Decimal(0)) if orders else Decimal(0)
        receipt_records = frappe.get_all("Purchase Receipt",
            filters={"custom_shd_demand": doc.name, "docstatus": 1}, fields=["name", "is_return"])
        receipts = [receipt.name for receipt in receipt_records]
        rows = frappe.get_all("Purchase Receipt Item", filters={"parent": ["in", receipts], "item_code": doc.item},
                              fields=["parent", "qty", "rejected_qty", "return_qty_from_rejected_warehouse"]) if receipts else []
        accepted, rejected = _received_totals(receipt_records, rows)
        allocated = allocated_quantity(doc)
        documents = []
        for decision in frappe.get_list("SHD Demand Supply", filters={"demand": doc.name},
                                         fields=["name", "revision", "modified"], limit_page_length=0):
            documents.append(_source(frappe._dict(doctype="SHD Demand Supply", **decision), zone))
        for doctype, names in (("Purchase Order", orders), ("Purchase Receipt", receipts),
                               ("Material Request", frappe.get_all("Material Request", filters={"custom_shd_demand": doc.name}, pluck="name"))):
            for name in names:
                native = frappe.get_doc(doctype, name)
                from frappe.permissions import has_permission
                if has_permission(native.doctype, "read", doc=native, print_logs=False):
                    documents.append(native_source(native, zone))
        # Only offer quarantine locations the current actor may operate for this
        # authorized demand. Native Warehouse read alone can be broader than SHD scope.
        rejected_warehouses = []
        for warehouse in frappe.get_all("Warehouse", filters={"company": doc.company, "is_group": 0, "disabled": 0, "is_rejected_warehouse": 1}, pluck="name"):
            candidate = frappe._dict(doctype="SHD Reservation", **scope(doc), work_order=doc.work_order, warehouse=warehouse)
            if warehouse != doc.warehouse and permits(candidate, "operate"):
                rejected_warehouses.append(warehouse)
        demands.append({"source": _source(doc, zone), "status": doc.status, "item": doc.item,
            "warehouse": doc.warehouse, "uom": frappe.db.get_value("Item", doc.item, "stock_uom"),
            "requested_qty": _decimal(doc.quantity), "ordered_qty": _decimal(ordered),
            "accepted_qty": _decimal(accepted),
            "rejected_qty": _decimal(rejected),
            "usable_allocated_qty": _decimal(allocated) if allocated is not None else None,
            "remaining_to_fulfil_qty": _decimal(max(Decimal(0), Decimal(str(doc.quantity)) - allocated)) if allocated is not None else None,
            "eta": str(doc.eta) if doc.eta else None, "documents": documents,
            "supply_breakdown": supply_breakdown(doc, zone), "history": demand_history(doc, zone),
            "receiving_warehouses": sorted(rejected_warehouses)})
    return {"contract_version": "1.0", "observed_at": datetime.now(UTC).isoformat(), "timezone": timezone,
            "data": {"work_order": _source(wo, zone), "demands": demands}}


@frappe.whitelist(methods=["POST"])
def get_reservation_actions(reservation=None, **unexpected):
    """Advisory action context; commands retain locks, authorization and validation."""
    from frappe.utils import get_datetime, now_datetime
    from smart_helpdesk.inventory import traced_unused_quantity

    method = "smart_helpdesk.supply_queries.get_reservation_actions"
    read_arguments(method, unexpected, {"reservation"})
    if frappe.session.user == "Guest" or (
        frappe.session.user != "Administrator" and not roles().intersection(READ_ROLES)
    ):
        _unavailable()
    if not isinstance(reservation, str) or not 1 <= len(reservation.strip()) <= 140:
        frappe.throw("Valid reservation required")
    try:
        doc = frappe.get_doc("SHD Reservation", reservation.strip())
    except frappe.DoesNotExistError:
        _unavailable()
    if not permits(doc, "read"):
        _unavailable()
    remaining = Decimal(str(doc.remaining_qty))
    physical = max(Decimal(0), traced_unused_quantity(doc))
    held = doc.status in OPEN_HOLDS and remaining > 0
    expired = get_datetime(doc.expires_at) <= now_datetime()
    consumable=max(Decimal(0),remaining)
    if doc.get('plan_line'):
        plan=frappe.get_doc('SHD Material Plan Line',doc.plan_line)
        if plan.work_order!=doc.work_order or plan.item!=doc.item or plan.status!='Active':
            consumable=Decimal(0)
        else:
            used=Decimal(str(frappe.db.sql("SELECT COALESCE(SUM(quantity),0) FROM `tabSHD Material Use` WHERE plan_line=%s",plan.name)[0][0]))
            consumable=min(consumable,max(Decimal(0),Decimal(str(plan.planned_qty))-used))
    visits=[]
    for row in frappe.get_all('SHD Visit',filters={'work_order':doc.work_order,'status':'Started'},fields=['name'],order_by='started_at desc,name',limit_page_length=201):
        visit=frappe.get_doc('SHD Visit',row.name)
        if permits(visit,'read') and permits(visit,'operate'):
            visits.append({'name':visit.name,'technician':visit.technician,'started_at':str(visit.started_at)})
    visits_complete=len(visits)<=200
    visits=visits[:200]
    uom=frappe.db.get_value('Item',doc.item,'stock_uom')
    return {"reservation": doc.name, "revision": int(doc.revision), "status": doc.status,
            "work_order_id": doc.work_order, "item": doc.item, "warehouse": doc.warehouse,
            "uom": uom, "item_name":frappe.db.get_value("Item",doc.item,"item_name"),
            "whole_number":bool(frappe.db.get_value("UOM",uom,"must_be_whole_number")),
            "active_visits":visits,"visits_complete":visits_complete,
            "remaining_qty": _decimal(remaining), "returnable_qty": _decimal(physical), "consumable_qty": _decimal(consumable),
            "expired": expired,
            "allowed": {"consume": held and not expired and consumable>0 and bool(visits) and visits_complete, "transfer_reserved": held,
                        "release_reservation": held, "return_unused_material": physical > 0}}

def _custody_link_access_data(doctype,name):
    from frappe.permissions import has_permission
    if doctype not in ('SHD Reservation','SHD Material Use','SHD Material Return') or not isinstance(name,str) or not 1<=len(name.strip())<=140:
        _unavailable()
    if frappe.session.user=='Guest':_unavailable()
    try:doc=frappe.get_doc(doctype,name.strip())
    except frappe.DoesNotExistError:_unavailable()
    if not permits(doc,'read'):_unavailable()
    stock_entry=doc.get('stock_entry');can_read=False
    if stock_entry:
        try:native=frappe.get_doc('Stock Entry',stock_entry)
        except frappe.DoesNotExistError:native=None
        can_read=bool(native and has_permission('Stock Entry','read',doc=native,print_logs=False))
    return {'source':_source(doc,ZoneInfo(get_system_timezone())),'stock_entry':stock_entry,'can_read_stock_entry':can_read}


def _custody_link_envelope(value):
    return {'contract_version':'1.0','observed_at':datetime.now(UTC).isoformat(),'timezone':get_system_timezone(),'data':value}


@frappe.whitelist(methods=["POST"])
def get_custody_link_access(doctype=None, name=None, **unexpected):
    """Native link metadata of an already-readable C custody record."""
    read_arguments('smart_helpdesk.supply_queries.get_custody_link_access',unexpected,{'doctype','name'})
    return _custody_link_envelope(_custody_link_access_data(doctype,name))


@frappe.whitelist(methods=["POST"])
def get_custody_link_access_batch(links=None, **unexpected):
    read_arguments('smart_helpdesk.supply_queries.get_custody_link_access_batch',unexpected,{'links'})
    rows=data(links)
    if not isinstance(rows,list) or not 1<=len(rows)<=100 or any(not isinstance(row,dict) or set(row)!={'doctype','name'} for row in rows):
        frappe.throw('Expected1to100 C custody sources')
    return _custody_link_envelope({'links':[_custody_link_access_data(row['doctype'],row['name']) for row in rows]})
