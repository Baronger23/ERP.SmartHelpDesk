"""Read-only count review content. Native permissions and write guards remain intact."""
from datetime import UTC, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo
import frappe
from frappe.permissions import has_permission
from frappe.utils import get_system_timezone
from smart_helpdesk.core import data, digest
from smart_helpdesk.security import permits, roles
from smart_helpdesk.supply_queries import read_arguments, _source, _unavailable
from smart_helpdesk.quantity_queries import stock_scope, same


@frappe.whitelist(methods=["POST"])
def get_material_plan_warehouses(work_order_id=None, **unexpected):
    """Project existing inventory authority; never grant native Warehouse access."""
    from frappe.utils import get_datetime, now_datetime
    from smart_helpdesk.security import grants
    from smart_helpdesk.supply_queries import scoped_order
    read_arguments('smart_helpdesk.stock_queries.get_material_plan_warehouses', unexpected, {'work_order_id'})
    wo = scoped_order(work_order_id, {'AIS Dispatcher', 'AIS Service Manager'})
    if not permits(wo, 'operate'):
        _unavailable()
    candidates = set()
    for grant in grants():
        if (grant.resource_type not in ('Inventory', 'All') or not grant.warehouse
                or grant.company != wo.company
                or any(grant.get(k) and grant.get(k) != wo.get(k) for k in ('customer', 'site'))
                or not {'read', 'operate'}.issubset({v.strip() for v in grant.actions.split(',')})
                or (grant.valid_until and get_datetime(grant.valid_until) <= now_datetime())):
            continue
        candidates.add(grant.warehouse)
    complete = len(candidates) <= 200
    # Actors with native access retain native list filtering; no unrestricted enumeration.
    if has_permission('Warehouse', 'read', print_logs=False):
        native = frappe.get_list('Warehouse', filters={'company': wo.company, 'is_group': 0, 'disabled': 0},
                                 fields=['name'], order_by='name', limit_page_length=201)
        complete = complete and len(native) <= 200
        candidates.update(row.name for row in native[:200])
    warehouses = []
    for name in sorted(candidates)[:200]:
        if not stock_scope(wo, name, 'read') or not stock_scope(wo, name, 'operate'):
            continue
        wh = frappe.db.get_value('Warehouse', name,
            ['name', 'warehouse_name', 'company', 'is_group', 'disabled', 'is_rejected_warehouse'], as_dict=True)
        if not wh or wh.company != wo.company or wh.is_group or wh.disabled or wh.is_rejected_warehouse:
            continue
        warehouses.append({'name': wh.name, 'title': wh.warehouse_name or wh.name})
    return {'contract_version': '1.0', 'data': {
        'source': _source(wo, ZoneInfo(get_system_timezone())), 'warehouses': warehouses,
        'complete': complete and len(candidates) <= 200, 'can_declare': wo.status == 'Planned'}}


@frappe.whitelist(methods=["POST"])
def get_stock_count_context(reconciliation=None, review=None, **unexpected):
    read_arguments("smart_helpdesk.stock_queries.get_stock_count_context",unexpected,{"reconciliation","review"})
    if frappe.session.user=="Guest" or (frappe.session.user!="Administrator" and not roles().intersection({"AIS Warehouse Keeper","AIS Service Manager"})):
        _unavailable()
    selected=review or reconciliation
    if bool(review)==bool(reconciliation) or not isinstance(selected,str) or not 1<=len(selected.strip())<=140:
        frappe.throw("Select exactly one stock count or review")
    record=None
    if review:
        record=frappe.get_doc('SHD Stock Review',review.strip())
        if not permits(record,'read'):_unavailable()
        reconciliation=record.reconciliation
    doc=frappe.get_doc('Stock Reconciliation',reconciliation.strip())
    if not has_permission('Stock Reconciliation','read',doc=doc,print_logs=False):_unavailable()
    if not record:
        name=frappe.db.get_value('SHD Stock Review',{'reconciliation':doc.name,'status':'Pending'},'name')
        if name:
            record=frappe.get_doc('SHD Stock Review',name)
            if not permits(record,'read'):_unavailable()
    wo_name=record.work_order if record else doc.custom_shd_work_order
    if not wo_name:_unavailable()
    wo=frappe.get_doc('SHD Work Order',wo_name)
    if not permits(wo,'read') or doc.company!=wo.company or doc.purpose!='Stock Reconciliation' or (doc.custom_shd_work_order and doc.custom_shd_work_order!=wo.name) or (record and not same(record,wo)):
        _unavailable()
    from smart_helpdesk.stock_review import binding,evidence_hash
    values=data(record.details) or {} if record else {}
    history=[];history_more=False;history_payloads=[]
    if record:
        events=frappe.get_all('SHD Event',filters={'aggregate_type':record.doctype,'aggregate_id':record.name,'company':record.company,'customer':record.customer,'site':record.site,'event_type':['in',['Created','StockCountRecounted','StockCountApproved']]},fields=['name','event_type','actor','occurred_at','aggregate_version','payload'],order_by='aggregate_version desc,name desc',limit_page_length=201)
        history_more=len(events)>200
        for ev in reversed(events[:200]):
            payload=data(ev.payload) or {}
            if payload.get('reconciliation')!=doc.name or payload.get('work_order')!=wo.name:
                history_more=True
                continue
            detail=data(payload.get('details')) or {}
            from smart_helpdesk.supply_queries import _timestamp
            history.append({'event_id':ev.name,'event_type':ev.event_type,'actor':ev.actor,'occurred_at':_timestamp(ev.occurred_at,ZoneInfo(get_system_timezone())).isoformat(),'reason':detail.get('approval_reason') if ev.event_type=='StockCountApproved' else payload.get('reason')})
            history_payloads.append((ev.event_type,ev.actor,payload,detail))
    recount_actor=values.get('recounted_by') or next((actor for kind,actor,payload,detail in reversed(history_payloads) if kind=='StockCountRecounted'),None)
    bound_evidence_hash=values.get('evidence_hash') or next((detail.get('evidence_hash') for kind,actor,payload,detail in reversed(history_payloads) if payload.get('binding_hash')==record.binding_hash and detail.get('evidence_hash')),None) if record else None
    complete=bool(doc.items) and len(doc.items)<=200
    lines=[];operable=True
    for row in doc.items[:200]:
        if not stock_scope(wo,row.warehouse,'read'):_unavailable()
        operable=operable and stock_scope(wo,row.warehouse,'operate')
        held=Decimal(str(frappe.db.sql("SELECT COALESCE(SUM(remaining_qty),0) FROM `tabSHD Reservation` WHERE item=%s AND warehouse=%s AND status IN ('Held','Partially consumed')",(row.item_code,row.warehouse))[0][0]))
        physical=Decimal(str(frappe.db.get_value('Bin',{'item_code':row.item_code,'warehouse':row.warehouse},'actual_qty') or 0))
        uom=frappe.db.get_value('Item',row.item_code,'stock_uom')
        counted=Decimal(str(row.qty));at_count=Decimal(str(row.current_qty)) if row.current_qty is not None else None
        lines.append({'row':row.name,'item':row.item_code,'item_name':row.item_name or frappe.db.get_value('Item',row.item_code,'item_name'),'warehouse':row.warehouse,'uom':uom,'whole_number':bool(frappe.db.get_value('UOM',uom,'must_be_whole_number')),'counted_qty':format(counted,'f'),'quantity_at_count':format(at_count,'f') if at_count is not None else None,'difference_at_count':format(counted-at_count,'f') if at_count is not None else None,'current_physical_qty':format(physical,'f'),'held_qty':format(held,'f'),'below_holds':counted<held})
    refs=(data(record.evidence_refs) or []) if record else []
    evidence=[];evidence_valid=True
    for name in refs:
        file=frappe.get_doc('File',name)
        if not has_permission('File','read',doc=file,print_logs=False):_unavailable()
        evidence_valid=evidence_valid and bool(file.is_private) and (file.attached_to_doctype,file.attached_to_name)==(doc.doctype,doc.name)
        evidence.append({'name':file.name,'file_name':file.file_name,'is_private':bool(file.is_private)})
    if record:evidence_valid=evidence_valid and bool(refs) and evidence_hash(refs)==bound_evidence_hash
    pending=bool(record and record.status=='Pending' and doc.docstatus==0)
    computed=digest(binding(doc));expected=record.binding_hash if record else computed
    manager=frappe.session.user=='Administrator' or 'AIS Service Manager' in roles()
    write=has_permission('Stock Reconciliation','write',doc=doc,print_logs=False)
    submit=has_permission('Stock Reconciliation','submit',doc=doc,print_logs=False)
    maker=frappe.session.user!='Administrator' and frappe.session.user in {doc.owner,record.owner if record else None,recount_actor}
    blockers=[]
    if not manager:blockers.append('MANAGER_REQUIRED')
    if not pending:blockers.append('NOT_PENDING_DRAFT')
    if maker:blockers.append('MAKER_CANNOT_APPROVE')
    if not operable or (record and not permits(record,'operate')):blockers.append('OUTSIDE_OPERATE_SCOPE')
    if not submit:blockers.append('NATIVE_SUBMIT_DENIED')
    if expected!=computed:blockers.append('CONTENT_CHANGED')
    if not evidence_valid:blockers.append('EVIDENCE_CHANGED')
    if any(row['below_holds'] for row in lines):blockers.append('COUNT_BELOW_HOLDS')
    if not complete:blockers.append('INCOMPLETE_CONTENT')
    zone=ZoneInfo(get_system_timezone())
    return {'contract_version':'1.0','observed_at':datetime.now(UTC).isoformat(),'timezone':get_system_timezone(),'data':{'work_order_id':wo.name,'work_order_title':wo.scope,'reconciliation':doc.name,'native_modified':str(doc.modified),'native_docstatus':doc.docstatus,'binding_hash':expected,'content_matches':computed==expected,'complete':complete,'review_source':_source(record,zone) if record else None,'review_status':record.status if record else None,'cut_off':str(record.cut_off) if record else None,'count_maker':doc.owner,'review_maker':record.owner if record else None,'recounted_by':recount_actor,'history':{'items':history,'has_more':history_more},'lines':lines,'evidence':evidence,'evidence_valid':evidence_valid,'can_prepare':doc.docstatus==0 and not frappe.db.exists('SHD Stock Review',{'reconciliation':doc.name}) and write and operable and complete,'can_recount':pending and manager and write and operable and complete and bool(record and permits(record,'operate')),'can_approve':not blockers,'approval_blockers':blockers}}


@frappe.whitelist(methods=["POST"])
def preview_stock_count(work_order_id=None, counts=None, **unexpected):
    """Observe candidate count rows; do not create Bin, draft, review or ledger."""
    from smart_helpdesk.supply_queries import scoped_order
    from smart_helpdesk.ui_readmodels import dec
    from smart_helpdesk.stock_review import is_frozen
    read_arguments('smart_helpdesk.stock_queries.preview_stock_count',unexpected,{'work_order_id','counts'})
    wo=scoped_order(work_order_id,{'AIS Warehouse Keeper','AIS Service Manager'})
    if not permits(wo,'operate'):_unavailable()
    entries=data(counts)
    if not isinstance(entries,list) or not 1<=len(entries)<=200:
        frappe.throw('Count preview requires 1 to 200 rows')
    output=[];seen=set()
    for index,entry in enumerate(entries):
        if not isinstance(entry,dict) or set(entry)!={'item','warehouse','quantity'}:
            frappe.throw('Only item, warehouse and quantity are supported')
        item,warehouse=entry.get('item'),entry.get('warehouse')
        if not isinstance(item,str) or not item.strip() or not isinstance(warehouse,str) or not warehouse.strip():
            output.append({'row_index':index,'item':item or '', 'warehouse':warehouse or '', 'problems':['INCOMPLETE_SOURCE'],'counted_qty':None})
            continue
        if not stock_scope(wo,warehouse,'read') or not stock_scope(wo,warehouse,'operate'):_unavailable()
        wh=frappe.db.get_value('Warehouse',warehouse,['company','is_group','disabled','is_rejected_warehouse'],as_dict=True)
        if not wh or wh.company!=wo.company or wh.is_group or wh.disabled:_unavailable()
        native=frappe.get_doc('Item',item)
        problems=[];identity=(item,warehouse)
        if identity in seen:problems.append('DUPLICATE_ROW')
        seen.add(identity)
        if native.disabled or not native.is_stock_item or native.has_serial_no or native.has_batch_no:problems.append('UNSUPPORTED_ITEM')
        whole=bool(frappe.db.get_value('UOM',native.stock_uom,'must_be_whole_number'))
        qty=dec(entry['quantity'])
        if qty is None:problems.append('UNCOUNTED')
        elif qty<0:problems.append('NEGATIVE_COUNT')
        elif whole and qty!=qty.to_integral_value():problems.append('WHOLE_NUMBER_REQUIRED')
        if is_frozen(item,warehouse):problems.append('REVIEW_PENDING')
        actual=Decimal(str(frappe.db.get_value('Bin',{'item_code':item,'warehouse':warehouse},'actual_qty') or 0))
        held=Decimal(str(frappe.db.sql("SELECT COALESCE(SUM(remaining_qty),0) FROM `tabSHD Reservation` WHERE item=%s AND warehouse=%s AND status IN ('Held','Partially consumed')",(item,warehouse))[0][0]))
        output.append({'row_index':index,'item':item,'item_name':native.item_name,'warehouse':warehouse,'uom':native.stock_uom,'whole_number':whole,'counted_qty':format(qty,'f') if qty is not None else None,'actual_qty':format(actual,'f'),'held_qty':format(held,'f'),'difference':format(qty-actual,'f') if qty is not None else None,'below_holds':qty is not None and qty<held,'problems':problems})
    create=has_permission('Stock Reconciliation','create',print_logs=False)
    return {'contract_version':'1.0','observed_at':datetime.now(UTC).isoformat(),'timezone':get_system_timezone(),'data':{'source':_source(wo,ZoneInfo(get_system_timezone())),'work_order_title':wo.scope,'can_create_draft':bool(create and all(not row['problems'] for row in output)),'native_create_allowed':bool(create),'lines':output}}

@frappe.whitelist(methods=["POST"])
def get_material_input_context(work_order_id=None, item=None, warehouse=None, mode=None, **unexpected):
    """Read candidate material context without creating a Bin or a command."""
    from smart_helpdesk.supply_queries import scoped_order
    from smart_helpdesk.stock_review import is_frozen
    from smart_helpdesk.inventory import check_compatibility
    read_arguments('smart_helpdesk.stock_queries.get_material_input_context',unexpected,{'work_order_id','item','warehouse','mode'})
    if mode not in ('reserve','create_demand'):
        frappe.throw('Unsupported material input mode')
    allowed={'AIS Warehouse Keeper','AIS Dispatcher'} if mode=='reserve' else {'AIS Purchasing','AIS Dispatcher'}
    wo=scoped_order(work_order_id,allowed)
    if not permits(wo,'operate') or not isinstance(item,str) or not 1<=len(item.strip())<=140 or not isinstance(warehouse,str) or not 1<=len(warehouse.strip())<=140:
        _unavailable()
    if not stock_scope(wo,warehouse,'read') or not stock_scope(wo,warehouse,'operate'):_unavailable()
    wh=frappe.get_doc('Warehouse',warehouse)
    if wh.company!=wo.company or wh.is_group or wh.disabled:_unavailable()
    native=frappe.get_doc('Item',item);issues=[]
    if wh.get('is_rejected_warehouse'):issues.append('QUARANTINED_WAREHOUSE')
    if native.disabled or not native.is_stock_item or native.has_serial_no or native.has_batch_no:issues.append('UNSUPPORTED_ITEM')
    check_compatibility(wo,item)
    if is_frozen(item,warehouse):issues.append('REVIEW_PENDING')
    existing=frappe.db.get_value('SHD Demand',{'work_order':wo.name,'item':item,'warehouse':warehouse},'name') if mode=='create_demand' else None
    if existing:issues.append('DEMAND_ALREADY_EXISTS')
    actual=Decimal(str(frappe.db.get_value('Bin',{'item_code':item,'warehouse':warehouse},'actual_qty') or 0))
    held=Decimal(str(frappe.db.sql("SELECT COALESCE(SUM(remaining_qty),0) FROM `tabSHD Reservation` WHERE item=%s AND warehouse=%s AND status IN ('Held','Partially consumed')",(item,warehouse))[0][0]))
    available=max(Decimal(0),actual-held)
    if mode=='reserve' and not available:issues.append('NO_AVAILABLE_STOCK')
    return {'contract_version':'1.0','observed_at':datetime.now(UTC).isoformat(),'timezone':get_system_timezone(),'data':{'source':_source(wo,ZoneInfo(get_system_timezone())),'mode':mode,'work_order_title':wo.scope,'item':item,'item_name':native.item_name,'warehouse':warehouse,'uom':native.stock_uom,'whole_number':bool(frappe.db.get_value('UOM',native.stock_uom,'must_be_whole_number')),'actual_qty':format(actual,'f'),'held_qty':format(held,'f'),'available_qty':format(available,'f'),'max_quantity':format(available,'f') if mode=='reserve' else None,'eligible':not issues,'problems':issues,'existing_demand':existing}}
