"""Permission-scoped source and quantity observations for C forms, never writes."""
from datetime import UTC, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo
import frappe
from frappe.utils import get_system_timezone
from smart_helpdesk.core import scope
from smart_helpdesk.security import permits, roles
from smart_helpdesk.supply_queries import _source, _unavailable, read_arguments, scoped_order


def envelope(data):
    return {"contract_version": "1.0", "observed_at": datetime.now(UTC).isoformat(), "timezone": get_system_timezone(), "data": data}


def same(left, right, keys=("company", "customer", "site")):
    return all(left.get(k) == right.get(k) for k in keys)


def stock_scope(wo, warehouse, action="operate"):
    return permits(frappe._dict(doctype="SHD Reservation", **scope(wo), warehouse=warehouse, work_order=wo.name), action)


@frappe.whitelist(methods=["POST"])
def get_allocation_options(demand=None, **unexpected):
    read_arguments("smart_helpdesk.quantity_queries.get_allocation_options", unexpected, {"demand"})
    if frappe.session.user == "Guest" or (frappe.session.user != "Administrator" and not roles().intersection({"AIS Warehouse Keeper", "AIS Purchasing", "AIS Dispatcher", "AIS Service Manager"})):
        _unavailable()
    if not isinstance(demand, str) or not 1 <= len(demand.strip()) <= 140:
        frappe.throw("Valid demand required")
    try:
        doc = frappe.get_doc("SHD Demand", demand.strip())
    except frappe.DoesNotExistError:
        _unavailable()
    wo = frappe.get_doc("SHD Work Order", doc.work_order)
    if not permits(doc, "read") or not permits(doc, "operate") or not permits(wo, "read") or not same(doc, wo):
        _unavailable()
    from smart_helpdesk.procurement import allocated_quantity, root_hold
    covered = allocated_quantity(doc)
    initial = covered is None and not frappe.db.exists("SHD Supply Allocation", {"demand": doc.name})
    remaining = max(Decimal(0), Decimal(str(doc.quantity))-(covered if covered is not None else Decimal(0))) if covered is not None or initial else None
    rows = frappe.get_all("SHD Reservation", filters={**scope(doc), "work_order": wo.name, "item": doc.item, "status": ["in", ["Held", "Partially consumed"]]}, fields=["name"], order_by="creation asc,name asc", limit_page_length=201)
    options=[]; zone=ZoneInfo(get_system_timezone())
    for entry in rows[:200]:
        hold=frappe.get_doc("SHD Reservation",entry.name)
        if not permits(hold,"read") or not permits(hold,"operate"):
            continue
        root=root_hold(hold)
        if not same(root,doc) or root.work_order != wo.name or root.item != doc.item or not permits(root,"operate") or frappe.db.exists("SHD Supply Allocation",{"reservation":root.name}):
            continue
        maximum=min(remaining,Decimal(str(hold.remaining_qty))) if remaining is not None else None
        if maximum is None or maximum <= 0 or doc.status in ("Fulfilled","Closed short","Cancelled"):
            continue
        options.append({"reservation":hold.name,"source":_source(hold,zone),"root_reservation":root.name,"warehouse":hold.warehouse,"remaining_qty":str(hold.remaining_qty),"max_quantity":format(maximum,'f')})
    uom=frappe.db.get_value('Item',doc.item,'stock_uom')
    return envelope({"source":_source(doc,zone),"work_order_id":wo.name,"work_order_title":wo.scope,"item":doc.item,"item_name":frappe.db.get_value('Item',doc.item,'item_name'),"uom":uom,"whole_number":bool(frappe.db.get_value('UOM',uom,'must_be_whole_number')),"allocated_qty":format(covered,'f') if covered is not None else None,"initial_allocation":initial,"remaining_qty":format(remaining,'f') if remaining is not None else None,"complete":len(rows)<=200,"options":options})


@frappe.whitelist(methods=["POST"])
def get_rejected_purchase_options(work_order_id=None, purchase_receipt=None, **unexpected):
    read_arguments("smart_helpdesk.quantity_queries.get_rejected_purchase_options",unexpected,{"work_order_id","purchase_receipt"})
    allowed={"AIS Warehouse Keeper","AIS Service Manager"}
    if frappe.session.user == "Guest" or (frappe.session.user != "Administrator" and not roles().intersection(allowed)):
        _unavailable()
    if bool(work_order_id)==bool(purchase_receipt):
        frappe.throw("Select one work order or original receipt")
    if purchase_receipt:
        if not isinstance(purchase_receipt,str) or not 1<=len(purchase_receipt.strip())<=140:
            frappe.throw("Valid receipt required")
        original=frappe.get_doc('Purchase Receipt',purchase_receipt.strip())
        if not original.custom_shd_demand:
            _unavailable()
        linked=frappe.get_doc('SHD Demand',original.custom_shd_demand)
        work_order_id=linked.work_order
    wo=scoped_order(work_order_id,allowed)
    demands=[]
    for row in frappe.get_list('SHD Demand',filters={'work_order':wo.name},fields=['name'],limit_page_length=0):
        doc=frappe.get_doc('SHD Demand',row.name)
        if same(doc,wo) and permits(doc,'read') and permits(doc,'operate'):
            demands.append(doc)
    by_name={d.name:d for d in demands}
    filters={'custom_shd_demand':['in',list(by_name)],'company':wo.company,'docstatus':1,'is_return':0}
    if purchase_receipt:filters['name']=purchase_receipt.strip()
    rows=frappe.get_all('Purchase Receipt',filters=filters,pluck='name',order_by='creation desc,name desc',limit_page_length=201) if demands else []
    from erpnext.controllers.sales_and_purchase_return import get_returned_qty_map_for_purchase_flow
    options=[]
    for name in rows[:200]:
        receipt=frappe.get_doc('Purchase Receipt',name);doc=by_name[receipt.custom_shd_demand]
        if len(receipt.items)!=1:continue
        row=receipt.items[0];wh=row.rejected_warehouse
        if row.item_code!=doc.item or row.warehouse!=doc.warehouse or not wh or not row.rejected_qty or not stock_scope(wo,wh):continue
        warehouse=frappe.db.get_value('Warehouse',wh,['company','is_group','disabled','is_rejected_warehouse'],as_dict=True)
        if not warehouse or warehouse.company!=wo.company or warehouse.is_group or warehouse.disabled or not warehouse.is_rejected_warehouse:continue
        returned=get_returned_qty_map_for_purchase_flow(receipt.name,receipt.supplier,row.name,'Purchase Receipt').get(wh) or {}
        original_qty=Decimal(str(row.rejected_qty));already=Decimal(str(returned.get('qty') or 0));remaining=max(Decimal(0),original_qty-already)
        stock=Decimal(str(frappe.db.get_value('Bin',{'item_code':row.item_code,'warehouse':wh},'actual_qty') or 0));factor=Decimal(str(row.conversion_factor or 0))
        maximum=min(remaining,max(Decimal(0),stock)/factor) if factor>0 else None
        options.append({'purchase_receipt':receipt.name,'demand':doc.name,'demand_revision':doc.revision,'item':row.item_code,'item_name':row.item_name,'uom':row.uom,'stock_uom':row.stock_uom,'whole_number':bool(frappe.db.get_value('UOM',row.uom,'must_be_whole_number')),'warehouse':wh,'purchase_order':row.purchase_order,'original_rejected_qty':format(original_qty,'f'),'returned_qty':format(already,'f'),'remaining_rejected_qty':format(remaining,'f'),'physical_stock_qty':format(stock,'f'),'conversion_factor':format(factor,'f'),'max_quantity':format(maximum,'f') if maximum is not None else None})
    return envelope({'work_order_id':wo.name,'work_order_title':wo.scope,'complete':len(rows)<=200,'options':options})
