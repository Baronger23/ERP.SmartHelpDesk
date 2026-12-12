"""Scoped exact-content purchase review; no native permission grant or write."""
from datetime import UTC, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import frappe
from frappe.utils import get_system_timezone

from smart_helpdesk.core import data, digest
from smart_helpdesk.security import permits, roles
from smart_helpdesk.supply_queries import _source, _unavailable, read_arguments


@frappe.whitelist(methods=["POST"])
def get_purchase_decision(source_type=None, source=None, **unexpected):
    method = "smart_helpdesk.purchase_queries.get_purchase_decision"
    read_arguments(method, unexpected, {"source_type", "source"})
    if frappe.session.user == "Guest" or (frappe.session.user != "Administrator" and not roles().intersection({"AIS Service Manager", "AIS Purchasing"})):
        _unavailable()
    if source_type not in ("SHD Demand", "SHD Demand Supply") or not isinstance(source, str) or not 1 <= len(source.strip()) <= 140:
        frappe.throw("Valid purchase decision source required")
    try:
        record = frappe.get_doc(source_type, source.strip())
    except frappe.DoesNotExistError:
        _unavailable()
    if not permits(record, "read"):
        _unavailable()
    demand = record if source_type == "SHD Demand" else frappe.get_doc("SHD Demand", record.demand)
    wo = frappe.get_doc("SHD Work Order", demand.work_order)
    if not permits(demand, "read") or not permits(wo, "read") or any(record.get(key) != demand.get(key) for key in ("company", "customer", "site", "work_order", "item", "warehouse")) or any(demand.get(key) != wo.get(key) for key in ("company", "customer", "site")):
        _unavailable()
    if not record.purchase_order:
        _unavailable()
    po = frappe.get_doc("Purchase Order", record.purchase_order)
    if po.company != demand.company or po.custom_shd_demand != demand.name:
        _unavailable()
    from smart_helpdesk.inventory import purchase_binding
    from smart_helpdesk.procurement import allocated_quantity, open_supply
    binding = purchase_binding(po)
    details = data(record.details) or {}
    expected = details.get("purchase_binding_hash") if source_type == "SHD Demand" else record.binding_hash
    maker = details.get("purchase_prepared_by") or po.owner if source_type == "SHD Demand" else record.prepared_by
    actual = digest(binding)
    blockers = []
    if frappe.session.user != "Administrator" and "AIS Service Manager" not in roles():
        blockers.append("REVIEW_ONLY")
    if po.docstatus != 0 or (source_type == "SHD Demand Supply" and (record.link_kind == "Primary" or record.status != "Draft")) or demand.status in ("Cancelled", "Closed short", "Fulfilled"):
        blockers.append("NOT_DRAFT")
    if frappe.session.user != "Administrator" and frappe.session.user in {maker, po.owner}:
        blockers.append("MAKER_CANNOT_APPROVE")
    if not expected or actual != expected:
        blockers.append("CONTENT_CHANGED")
    covered = allocated_quantity(demand)
    remaining = max(Decimal(0), Decimal(str(demand.quantity)) - covered - open_supply(demand)) if covered is not None else None
    quantity = sum((Decimal(str(row.qty)) for row in po.items if row.item_code == demand.item), Decimal(0))
    if remaining is None:
        blockers.append("ALLOCATION_UNKNOWN")
    elif quantity > remaining:
        blockers.append("DEMAND_CHANGED")
    complete = bool(po.items) and len(po.items) <= 200 and len(po.taxes) <= 200 and bool(po.currency)
    if not complete:
        blockers.append("INCOMPLETE_CONTENT")
    # Binding is the handler's exact native content; labels are supplementary.
    lines = [{**row, "item_name": native.item_name, "uom": native.uom,
              "amount": str(native.amount), "conversion_factor": str(native.conversion_factor)}
             for row, native in zip(binding["items"][:200], po.items[:200])]
    timezone = get_system_timezone(); zone = ZoneInfo(timezone)
    return {"contract_version": "1.0", "observed_at": datetime.now(UTC).isoformat(), "timezone": timezone,
            "data": {"source": _source(record, zone), "demand": _source(demand, zone),
            "work_order_id": wo.name, "work_order_title": wo.scope,
            "purchase_order": po.name, "native_modified": str(po.modified),
            "native_docstatus": po.docstatus, "supplier": po.supplier, "supplier_name": po.supplier_name,
            "company": po.company, "currency": po.currency, "grand_total": binding["grand_total"],
            "net_total": str(po.net_total), "taxes": binding["taxes"][:200], "items": lines,
            "prepared_by": maker, "binding_hash": expected, "content_matches": actual == expected,
            "complete": complete, "remaining_purchase_qty": str(remaining) if remaining is not None else None,
            "can_approve": not blockers, "blockers": blockers}}

@frappe.whitelist(methods=["POST"])
def preview_purchase_preparation(demand=None, mode=None, supplier=None, rate=None, delivery_date=None, reason=None, **unexpected):
    from frappe.utils import getdate,nowdate
    from smart_helpdesk.procurement import allocated_quantity,open_supply
    from smart_helpdesk.ui_readmodels import dec
    read_arguments('smart_helpdesk.purchase_queries.preview_purchase_preparation',unexpected,{'demand','mode','supplier','rate','delivery_date','reason'})
    if frappe.session.user=='Guest' or (frappe.session.user!='Administrator' and 'AIS Purchasing' not in roles()):_unavailable()
    if mode not in ('Primary','Supplement') or not isinstance(demand,str) or not 1<=len(demand.strip())<=140:_unavailable()
    doc=frappe.get_doc('SHD Demand',demand.strip());wo=frappe.get_doc('SHD Work Order',doc.work_order)
    if not permits(doc,'read') or not permits(wo,'read') or any(doc.get(k)!=wo.get(k) for k in ('company','customer','site')):_unavailable()
    problems=[]
    if not permits(doc,'operate') or not permits(wo,'operate'):problems.append('OPERATE_DENIED')
    if doc.status in ('Closed short','Cancelled','Fulfilled'):problems.append('DEMAND_TERMINAL')
    covered=allocated_quantity(doc);pending=open_supply(doc)
    remaining=max(Decimal(0),Decimal(str(doc.quantity))-covered-pending) if covered is not None else None
    if remaining is None:problems.append('ALLOCATION_UNKNOWN')
    qty=None
    if mode=='Primary':
        if not doc.material_request or doc.purchase_order:problems.append('PRIMARY_NOT_READY')
        else:
            mr=frappe.get_doc('Material Request',doc.material_request)
            if mr.company!=doc.company or mr.custom_shd_demand!=doc.name or len(mr.items)!=1 or mr.items[0].item_code!=doc.item or mr.items[0].warehouse!=doc.warehouse:_unavailable()
            if mr.docstatus not in (0,1):problems.append('PRIMARY_NOT_READY')
            qty=dec(mr.items[0].qty)
            if qty is not None and remaining is not None and qty>remaining:problems.append('REQUISITION_CHANGED')
    else:
        qty=remaining
        if frappe.db.exists('SHD Demand Supply',{'demand':doc.name,'status':'Draft'}):problems.append('DRAFT_ALREADY_EXISTS')
        if not isinstance(reason,str) or not reason.strip():problems.append('REASON_REQUIRED')
    if qty is None or qty<=0:problems.append('NOTHING_TO_BUY')
    supplier_doc=None
    if isinstance(supplier,str) and supplier.strip() and frappe.db.exists('Supplier',supplier.strip()):
        supplier_doc=frappe.get_doc('Supplier',supplier.strip())
        if supplier_doc.disabled or not supplier_doc.has_permission('read'):problems.append('SUPPLIER_UNAVAILABLE')
    else:problems.append('SUPPLIER_REQUIRED')
    price=dec(rate)
    if price is None or price<0:problems.append('RATE_REQUIRED')
    date=None
    if isinstance(delivery_date,str) and delivery_date.strip():
        try:date=getdate(delivery_date)
        except (ValueError,TypeError):pass
    if date is None or date<getdate(nowdate()):problems.append('DELIVERY_DATE_REQUIRED')
    # Match the native draft header default without saving a document; the mapped PO retains this default.
    currency=frappe.new_doc('Purchase Order').currency or frappe.db.get_value('Company',doc.company,'default_currency')
    if not currency:problems.append('CURRENCY_UNKNOWN')
    zone=ZoneInfo(get_system_timezone());fmt=lambda v:format(v,'f') if v is not None else None
    return {'contract_version':'1.0','observed_at':datetime.now(UTC).isoformat(),'timezone':get_system_timezone(),'data':{'source':_source(doc,zone),'work_order_id':wo.name,'work_order_title':wo.scope,'mode':mode,'item':doc.item,'item_name':frappe.db.get_value('Item',doc.item,'item_name'),'uom':frappe.db.get_value('Item',doc.item,'stock_uom'),'warehouse':doc.warehouse,'demand_quantity':fmt(dec(doc.quantity)),'allocated_quantity':fmt(covered),'open_supply':fmt(pending),'remaining_purchase_qty':fmt(remaining),'order_quantity':fmt(qty),'material_request':doc.material_request or None,'supplier':supplier_doc.name if supplier_doc else None,'supplier_name':supplier_doc.supplier_name if supplier_doc and 'SUPPLIER_UNAVAILABLE' not in problems else None,'rate':fmt(price),'delivery_date':str(date) if date else None,'currency':currency,'currency_basis':'native-draft-default-estimate','goods_value_unrounded':fmt(qty*price) if qty is not None and price is not None and price>=0 else None,'tax_policy':'not-included-preview','can_prepare':not problems,'problems':sorted(set(problems))}}
