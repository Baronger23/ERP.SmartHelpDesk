"""IC-04: accountant projection, keeping native invoice/payment references."""
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from decimal import Decimal

import frappe
from frappe.utils import get_system_timezone

from smart_helpdesk.core import scope
from smart_helpdesk.security import permits
from smart_helpdesk.supply_queries import _decimal, _source, _unavailable, native_source, read_arguments, scoped_order


def payment_allocations(invoices):
    """Return submitted allocations for invoices already authorized by the caller."""
    if not invoices:
        return {}, set()
    by_name = {invoice.name: invoice for invoice in invoices}
    payments_by_invoice = {name: [] for name in by_name}
    restricted = set()
    refs = frappe.qb.get_query(
        "Payment Entry Reference", fields=["parent", "reference_name", "allocated_amount"],
        filters={"reference_doctype": "Sales Invoice", "reference_name": ["in", list(by_name)]},
        ignore_permissions=True,
    ).run(as_dict=True)
    if not refs:
        return payments_by_invoice, restricted
    submitted = set(frappe.get_all("Payment Entry", filters={
        "name": ["in", list({ref.parent for ref in refs})], "docstatus": 1,
    }, pluck="name"))
    if not submitted:
        return payments_by_invoice, restricted
    try:
        visible = {row.name: row for row in frappe.get_list("Payment Entry", filters={
            "name": ["in", list(submitted)],
        }, fields=["name", "company", "party", "modified"], limit_page_length=0)}
    except frappe.PermissionError:
        visible = {}
    for ref in refs:
        if ref.parent not in submitted:
            continue
        invoice = by_name[ref.reference_name]
        payment = visible.get(ref.parent)
        if not payment or payment.company != invoice.company or payment.party != invoice.customer:
            restricted.add(invoice.name)
            continue
        payments_by_invoice[invoice.name].append((payment, ref.allocated_amount))
    return payments_by_invoice, restricted


@frappe.whitelist(methods=["POST"])
def get_work_order_finance(work_order_id=None, **unexpected):
    read_arguments("smart_helpdesk.finance_queries.get_work_order_finance", unexpected, {"work_order_id"})
    wo = scoped_order(work_order_id, {"AIS Service Manager", "AIS Billing Accountant"})
    if not permits(frappe._dict(doctype="SHD Charge", **scope(wo), work_order=wo.name), "read"):
        _unavailable()
    timezone = get_system_timezone()
    zone = ZoneInfo(timezone)
    invoices, charges, charge_docs = [], [], []
    for row in frappe.get_list("SHD Charge", filters={"work_order": wo.name}, fields=["name"], limit_page_length=0):
        charge = frappe.get_doc("SHD Charge", row.name)
        charge_docs.append(charge)
        invoice = None
        if charge.sales_invoice:
            native = frappe.get_doc("Sales Invoice", charge.sales_invoice)
            if native.company != wo.company or native.customer != wo.customer or native.custom_shd_work_order != wo.name or not native.has_permission("read"):
                _unavailable()
            invoice = native_source(native, zone)
        charges.append({"source": _source(charge, zone), "status": charge.status, "source_type": charge.source_type,
            "source_name": charge.source_name, "item": charge.item, "item_name": frappe.db.get_value("Item", charge.item, "item_name"), "uom": "giờ" if charge.source_type == "Time" else frappe.db.get_value("Item", charge.item, "stock_uom"),
            "billing_policy": charge.billing_policy, "quantity": _decimal(charge.quantity),
            "rate": _decimal(charge.rate), "cost": _decimal(charge.cost) if charge.cost is not None else None,
            "invoice": invoice})
    native_invoices = [
        frappe.get_doc("Sales Invoice", name)
        for name in frappe.get_all("Sales Invoice", filters={"custom_shd_work_order": wo.name}, pluck="name")
    ]
    for doc in native_invoices:
        if doc.company != wo.company or doc.customer != wo.customer or not doc.has_permission("read"):
            _unavailable()
    allocations, restricted = payment_allocations(native_invoices)
    if restricted:
        _unavailable()
    for doc in native_invoices:
        payments = {payment.name: payment for payment, _ in allocations[doc.name]}
        paid = sum((Decimal(str(amount or 0)) for _, amount in allocations[doc.name]), Decimal(0))
        invoices.append({"source": native_source(doc, zone), "docstatus": doc.docstatus, "currency": doc.currency,
            "net_total": _decimal(doc.net_total), "grand_total": _decimal(doc.grand_total),
            "outstanding_amount": _decimal(doc.outstanding_amount), "abandoned": bool(doc.get("custom_shd_abandoned")),
            "payment_sources": [native_source(frappe.get_doc("Payment Entry", name), zone) for name in payments],
            "paid_amount": _decimal(paid)})
    from smart_helpdesk.ui_readmodels import finance_breakdown
    comparison = finance_breakdown(wo, charge_docs, native_invoices, invoices, zone)
    return {"contract_version": "1.0", "observed_at": datetime.now(UTC).isoformat(), "timezone": timezone,
            "data": {"work_order": _source(wo, zone), "currency": frappe.db.get_value("Company", wo.company, "default_currency"),
                     "charges": charges, "invoices": invoices, "comparison": comparison}}


def _read_estimate(name):
    from smart_helpdesk.security import roles
    if frappe.session.user == "Guest" or (frappe.session.user != "Administrator" and not roles().intersection(
        {"AIS Service Manager", "AIS Billing Accountant", "AIS Customer Portal", "AIS Dispatcher"}
    )):
        _unavailable()
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 140:
        frappe.throw("Valid estimate required")
    try:
        estimate = frappe.get_doc("SHD Estimate", name.strip())
    except frappe.DoesNotExistError:
        _unavailable()
    wo = scoped_order(estimate.work_order, {"AIS Service Manager", "AIS Billing Accountant", "AIS Customer Portal", "AIS Dispatcher"})
    if not permits(estimate, "read") or any(estimate.get(key) != wo.get(key) for key in ("company", "customer", "site")):
        _unavailable()
    return estimate, wo


@frappe.whitelist(methods=["POST"])
def get_estimate_versions(estimate=None, **unexpected):
    read_arguments("smart_helpdesk.finance_queries.get_estimate_versions", unexpected, {"estimate"})
    doc, wo = _read_estimate(estimate)
    from smart_helpdesk.ui_readmodels import estimate_versions
    timezone = get_system_timezone()
    versions, _ = estimate_versions(wo, ZoneInfo(timezone))
    return {"contract_version": "1.0", "observed_at": datetime.now(UTC).isoformat(), "timezone": timezone,
            "data": {"work_order": _source(wo, ZoneInfo(timezone)), "selected_estimate_id": doc.name, **versions}}


@frappe.whitelist(methods=["POST"])
def compare_estimate_versions(left_estimate=None, right_estimate=None, **unexpected):
    read_arguments("smart_helpdesk.finance_queries.compare_estimate_versions", unexpected, {"left_estimate", "right_estimate"})
    left, wo = _read_estimate(left_estimate)
    right, right_wo = _read_estimate(right_estimate)
    if wo.name != right_wo.name:
        _unavailable()
    from smart_helpdesk.ui_readmodels import compare_estimates
    comparison = compare_estimates(left, right)
    for row in comparison.get("lines", []):
        row["item_name"] = frappe.db.get_value("Item", row["item"], "item_name")
        row["uom"] = frappe.db.get_value("Item", row["item"], "stock_uom")
        from smart_helpdesk.ui_readmodels import item_reference
        row["item_source"] = item_reference(row["item"], ZoneInfo(get_system_timezone()))
    timezone = get_system_timezone()
    zone = ZoneInfo(timezone)
    return {"contract_version": "1.0", "observed_at": datetime.now(UTC).isoformat(), "timezone": timezone,
            "data": {"left": _source(left, zone), "right": _source(right, zone), "comparison": comparison}}

@frappe.whitelist(methods=["POST"])
def preview_estimate(work_order_id=None, lines=None, currency=None, expires_at=None, **unexpected):
    """Read a draft proposal with the same decimal/rounding profile as the command."""
    from decimal import ROUND_HALF_EVEN
    from frappe.utils import now_datetime
    from smart_helpdesk.core import data
    from smart_helpdesk.ui_readmodels import dec
    from smart_helpdesk.supply_queries import _timestamp
    from smart_helpdesk.commercial import money_profile
    read_arguments('smart_helpdesk.finance_queries.preview_estimate',unexpected,{'work_order_id','lines','currency','expires_at'})
    wo=scoped_order(work_order_id,{'AIS Billing Accountant','AIS Dispatcher','AIS Service Manager'})
    if not permits(wo,'operate') or not permits(frappe._dict(doctype='SHD Estimate',**scope(wo),work_order=wo.name),'read'):_unavailable()
    if currency!='VND':frappe.throw('MONEY_PROFILE_UNAVAILABLE: this demo uses VND')
    profile=money_profile(currency)
    entries=data(lines)
    if not isinstance(entries,list) or not 1<=len(entries)<=200:frappe.throw('Estimate preview requires1to200 lines')
    zone=ZoneInfo(get_system_timezone());problems=[];expiry=None
    try:
        if not isinstance(expires_at,str) or not expires_at.strip():raise ValueError()
        expiry=_timestamp(expires_at,zone)
        if expiry<=_timestamp(now_datetime(),zone):problems.append('EXPIRY_NOT_FUTURE')
    except (TypeError,ValueError,OverflowError):problems.append('EXPIRY_REQUIRED')
    if wo.status in ('Closed','Cancelled','Technically complete','Customer accepted'):problems.append('SCOPE_CLOSED')
    output=[];seen=set();total=Decimal(0)
    for index,row in enumerate(entries):
        if not isinstance(row,dict) or set(row)!={'item','quantity','rate'}:frappe.throw('Only item,quantity,rate are supported')
        item=row.get('item');issues=[];native=None
        if not isinstance(item,str) or not item.strip():issues.append('ITEM_REQUIRED')
        else:
            if item in seen:issues.append('DUPLICATE_ITEM')
            seen.add(item)
            if not frappe.db.exists('Item',item):issues.append('ITEM_UNAVAILABLE')
            else:
                native=frappe.get_doc('Item',item)
                if native.disabled:issues.append('ITEM_DISABLED')
        quantity,rate=dec(row.get('quantity')),dec(row.get('rate'))
        if quantity is None or quantity<=0:issues.append('QUANTITY_POSITIVE_REQUIRED')
        if rate is None or rate<0:issues.append('RATE_NONNEGATIVE_REQUIRED')
        amount=(quantity*rate).quantize(Decimal(1),rounding=ROUND_HALF_EVEN) if not issues else None
        if amount is not None:total+=amount
        output.append({'row_index':index,'item':item or '', 'item_name':native.item_name if native else None,'uom':native.stock_uom if native else None,'quantity':format(quantity,'f') if quantity is not None else None,'rate':format(rate,'f') if rate is not None else None,'amount':format(amount,'f') if amount is not None else None,'problems':issues})
    valid=not problems and all(not row['problems'] for row in output)
    return {'contract_version':'1.0','observed_at':datetime.now(UTC).isoformat(),'timezone':get_system_timezone(),'data':{'source':_source(wo,zone),'work_order_title':wo.scope,'currency':currency,'expires_at':expiry.isoformat() if expiry else None,'current_estimate':wo.estimate or None,'lines':output,'total':format(total,'f') if all(not row['problems'] for row in output) else None,'can_propose':valid,'problems':problems,'rounding_policy':profile['rounding_method'],'tax_policy':profile['tax_policy']}}

@frappe.whitelist(methods=["POST"])
def get_estimate_price_lists(work_order_id=None, **unexpected):
    """Only native-readable selling lists, never invent a default or widen grants."""
    read_arguments('smart_helpdesk.finance_queries.get_estimate_price_lists', unexpected, {'work_order_id'})
    wo = scoped_order(work_order_id, {'AIS Billing Accountant', 'AIS Dispatcher', 'AIS Service Manager'})
    if not permits(wo, 'operate'):
        _unavailable()
    if not frappe.permissions.has_permission('Price List', ptype='read', print_logs=False):
        return {'data': {'work_order_id': wo.name, 'lists': [], 'complete': False, 'reason': 'PRICE_READ_UNAVAILABLE'}}
    try:
        rows = frappe.get_list('Price List', filters={'enabled': 1, 'selling': 1, 'currency': 'VND'},
                               fields=['name', 'currency'], order_by='name', limit_page_length=101)
    except frappe.PermissionError:
        return {'data': {'work_order_id': wo.name, 'lists': [], 'complete': False, 'reason': 'PRICE_READ_UNAVAILABLE'}}
    default = None
    if wo.customer and frappe.permissions.has_permission('Customer', ptype='read', print_logs=False):
        customer = frappe.get_doc('Customer', wo.customer)
        if frappe.permissions.has_permission('Customer', ptype='read', doc=customer, print_logs=False):
            default = customer.default_price_list
    return {'data': {'work_order_id': wo.name, 'lists': rows[:100], 'complete': len(rows) <= 100,
                     'default': default if any(r.name == default for r in rows[:100]) else None}}


@frappe.whitelist(methods=["POST"])
def suggest_estimate_history(work_order_id=None, item=None, quantity=None, **unexpected):
    """Read already-authorized, current approvals as an explicitly historical reference."""
    from smart_helpdesk.core import data
    from smart_helpdesk.ui_readmodels import dec
    from frappe.utils import now_datetime, get_datetime
    read_arguments('smart_helpdesk.finance_queries.suggest_estimate_history', unexpected,
                   {'work_order_id', 'item', 'quantity'})
    wo = scoped_order(work_order_id, {'AIS Billing Accountant', 'AIS Dispatcher', 'AIS Service Manager'})
    if not permits(wo, 'operate') or not permits(frappe._dict(doctype='SHD Estimate', **scope(wo), work_order=wo.name), 'read'):
        _unavailable()
    qty = dec(quantity)
    if not isinstance(item, str) or not 1 <= len(item.strip()) <= 140 or qty is None or qty <= 0:
        frappe.throw('Select an item and positive quantity')
    result = {'work_order_id': wo.name, 'price_list': '@approved', 'item': item, 'quantity': format(qty, 'f'),
              'currency': 'VND', 'rate': None, 'source': None}
    filters = {**scope(wo), 'currency': 'VND', 'status': 'Approved', 'expires_at': ['>', now_datetime()]}
    try:
        rows = frappe.get_list('SHD Estimate', filters=filters, fields=['name'],
                               order_by='approved_at desc, name desc', limit_page_length=101)
    except frappe.PermissionError:
        result['reason'] = 'PRICE_READ_UNAVAILABLE'
        return {'data': result}
    if len(rows) > 100:
        result['reason'] = 'PRICE_LIST_INCOMPLETE'
        return {'data': result}
    prices = []
    for row in rows:
        estimate = frappe.get_doc('SHD Estimate', row.name)
        if not permits(estimate, 'read'):
            continue
        source_wo = frappe.get_doc('SHD Work Order', estimate.work_order)
        if not permits(source_wo, 'read') or source_wo.estimate != estimate.name:
            continue
        if any(estimate.get(k) != wo.get(k) or source_wo.get(k) != wo.get(k) for k in ('company', 'customer', 'site')):
            continue
        for line in data(estimate.lines):
            rate = dec(line.get('rate'))
            if line.get('item') == item and dec(line.get('quantity')) == qty and rate is not None and rate >= 0:
                prices.append((estimate, rate))
    if not prices:
        result['reason'] = 'NO_APPLICABLE_PRICE'
    elif len({rate for _, rate in prices}) > 1:
        result['reason'] = 'AMBIGUOUS_PRICE'
    else:
        estimate, rate = prices[0]
        result.update(rate=format(rate, 'f'), source=estimate.name,
                      uom=frappe.db.get_value('Item', item, 'stock_uom'), reason='FOUND',
                      valid_upto=str(estimate.expires_at), reference_kind='Previously approved estimate')
    return {'data': result}


@frappe.whitelist(methods=["POST"])
def suggest_estimate_price(work_order_id=None, price_list=None, item=None, quantity=None, **unexpected):
    """An advisory sale price with exact currency/UOM/date/customer, not stock valuation."""
    from frappe.utils import today, getdate
    from smart_helpdesk.ui_readmodels import dec
    read_arguments('smart_helpdesk.finance_queries.suggest_estimate_price', unexpected,
                   {'work_order_id', 'price_list', 'item', 'quantity'})
    wo = scoped_order(work_order_id, {'AIS Billing Accountant', 'AIS Dispatcher', 'AIS Service Manager'})
    if not permits(wo, 'operate'):
        _unavailable()
    if any(not isinstance(v, str) or not 1 <= len(v.strip()) <= 140 for v in (price_list, item)):
        frappe.throw('Select a selling price list and item')
    qty = dec(quantity)
    if qty is None or qty <= 0:
        frappe.throw('Positive quantity required')
    result = {'work_order_id': wo.name, 'price_list': price_list, 'item': item,
              'quantity': format(qty, 'f'), 'currency': 'VND', 'rate': None, 'source': None}
    if any(not frappe.permissions.has_permission(dt, ptype='read', print_logs=False) for dt in ('Price List', 'Item', 'Item Price')):
        result['reason'] = 'PRICE_READ_UNAVAILABLE'
        return {'data': result}
    try:
        listing = frappe.get_doc('Price List', price_list)
        native = frappe.get_doc('Item', item)
        if not frappe.permissions.has_permission('Price List', ptype='read', doc=listing, print_logs=False) or not frappe.permissions.has_permission('Item', ptype='read', doc=native, print_logs=False):
            raise frappe.PermissionError
        if not listing.enabled or not listing.selling or listing.currency != 'VND' or native.disabled:
            result['reason'] = 'PRICE_CONTEXT_UNSUPPORTED'
            return {'data': result}
        rows = frappe.get_list('Item Price', filters={'price_list': price_list, 'item_code': item},
            fields=['name'], limit_page_length=101)
        if len(rows) > 100:
            result['reason'] = 'PRICE_LIST_INCOMPLETE'
            return {'data': result}
        applicable = []
        at = getdate(today())
        for row in rows:
            price = frappe.get_doc('Item Price', row.name)
            if not frappe.permissions.has_permission('Item Price', ptype='read', doc=price, print_logs=False):
                raise frappe.PermissionError
            rate = dec(price.price_list_rate)
            minimum = dec(price.get('min_qty') or 0)
            if (price.currency != 'VND' or price.get('supplier') or price.get('batch_no')
                or price.get('uom') not in (None, '', native.stock_uom)
                or price.get('customer') not in (None, '', wo.customer)
                or minimum is None or minimum > qty or rate is None or rate < 0
                or (price.valid_from and getdate(price.valid_from) > at)
                or (price.valid_upto and getdate(price.valid_upto) < at)
                or (dec(price.get('packing_unit') or 0) or 0) > 1):
                continue
            applicable.append((bool(price.get('customer')), minimum, price, rate))
        if not applicable:
            result['reason'] = 'NO_APPLICABLE_PRICE'
        else:
            rank = max((customer, minimum) for customer, minimum, _, _ in applicable)
            selected = [(p, rate) for customer, minimum, p, rate in applicable if (customer, minimum) == rank]
            if len(selected) != 1:
                result['reason'] = 'AMBIGUOUS_PRICE'
            else:
                price, rate = selected[0]
                result.update(rate=format(rate, 'f'), source=price.name, uom=native.stock_uom,
                              valid_from=str(price.valid_from or ''), valid_upto=str(price.valid_upto or ''),
                              reason='FOUND')
    except (frappe.PermissionError, frappe.DoesNotExistError):
        result['reason'] = 'PRICE_READ_UNAVAILABLE'
    return {'data': result}


def _charge_order(work_order_id):
    wo=scoped_order(work_order_id,{'AIS Billing Accountant','AIS Service Manager'})
    if not permits(frappe._dict(doctype='SHD Charge',**scope(wo),work_order=wo.name),'read'):_unavailable()
    return wo


@frappe.whitelist(methods=["POST"])
def get_charge_sources(work_order_id=None, source_type=None, **unexpected):
    read_arguments('smart_helpdesk.finance_queries.get_charge_sources',unexpected,{'work_order_id','source_type'})
    wo=_charge_order(work_order_id)
    if source_type not in ('Material','Time'):frappe.throw('Unsupported charge source type')
    doctype='SHD Material Use' if source_type=='Material' else 'SHD Time Log'
    rows=frappe.get_list(doctype,filters={'work_order':wo.name},fields=['name'],order_by='creation desc,name',limit_page_length=201)
    output=[];zone=ZoneInfo(get_system_timezone())
    for row in rows[:200]:
        doc=frappe.get_doc(doctype,row.name)
        if not permits(doc,'read') or any(doc.get(k)!=wo.get(k) for k in ('company','customer','site')):_unavailable()
        if frappe.db.exists('SHD Charge',{'source_key':source_type+':'+doc.name}):continue
        quantity=Decimal(str(doc.quantity if source_type=='Material' else doc.billable_hours))
        if quantity<=0 or doc.status!=('Consumed' if source_type=='Material' else 'Confirmed'):continue
        output.append({'source':_source(doc,zone),'item':doc.item if source_type=='Material' else None,'label':frappe.db.get_value('Item',doc.item,'item_name') if source_type=='Material' else 'Giờ công đã xác nhận','quantity':format(quantity,'f'),'uom':frappe.db.get_value('Item',doc.item,'stock_uom') if source_type=='Material' else 'giờ','created_at':str(doc.creation)})
    return {'contract_version':'1.0','observed_at':datetime.now(UTC).isoformat(),'timezone':get_system_timezone(),'data':{'work_order_id':wo.name,'work_order_title':wo.scope,'source_type':source_type,'complete':len(rows)<=200,'sources':output}}


@frappe.whitelist(methods=["POST"])
def preview_charge(work_order_id=None, source_type=None, source_name=None, item=None, billing_policy=None, labor_cost_rate=None, reason=None, **unexpected):
    from smart_helpdesk.core import data
    from smart_helpdesk.security import roles
    from smart_helpdesk.ui_readmodels import dec,approval_state,estimate_lines
    read_arguments('smart_helpdesk.finance_queries.preview_charge',unexpected,{'work_order_id','source_type','source_name','item','billing_policy','labor_cost_rate','reason'})
    wo=_charge_order(work_order_id)
    if source_type not in ('Material','Time') or not isinstance(source_name,str) or not 1<=len(source_name.strip())<=140:_unavailable()
    doctype='SHD Material Use' if source_type=='Material' else 'SHD Time Log'
    try:source=frappe.get_doc(doctype,source_name.strip())
    except frappe.DoesNotExistError:_unavailable()
    if source.work_order!=wo.name or not permits(source,'read') or any(source.get(k)!=wo.get(k) for k in ('company','customer','site')):_unavailable()
    zone=ZoneInfo(get_system_timezone());problems=[];selected=source.item if source_type=='Material' else item
    if source.status!=('Consumed' if source_type=='Material' else 'Confirmed'):problems.append('SOURCE_STATUS_INVALID')
    if wo.status in ('Closed','Cancelled'):problems.append('WORK_ORDER_TERMINAL')
    if not permits(wo,'operate') or not permits(source,'operate') or not permits(frappe._dict(doctype='SHD Charge',**scope(wo),work_order=wo.name),'operate'):problems.append('OPERATE_DENIED')
    existing_name=frappe.db.get_value('SHD Charge',{'source_key':source_type+':'+source.name},'name');existing=None
    if existing_name:
        problems.append('SOURCE_ALREADY_RECONCILED');record=frappe.get_doc('SHD Charge',existing_name)
        if record.work_order==wo.name and permits(record,'read'):existing=_source(record,zone)
    native_item=None
    if isinstance(selected,str) and selected.strip() and frappe.db.exists('Item',selected):
        native_item=frappe.get_doc('Item',selected)
        if source_type=='Time' and (native_item.disabled or native_item.is_stock_item):problems.append('SERVICE_ITEM_REQUIRED')
    else:problems.append('SERVICE_ITEM_REQUIRED' if source_type=='Time' else 'ITEM_UNAVAILABLE')
    quantity=dec(source.quantity if source_type=='Material' else source.billable_hours)
    if quantity is None or quantity<=0:problems.append('BILLABLE_QUANTITY_REQUIRED')
    actual_hours=dec(source.hours) if source_type=='Time' else None
    labor=dec(labor_cost_rate) if source_type=='Time' else None
    unit_cost=dec(source.unit_cost) if source_type=='Material' else None
    if source_type=='Time' and (labor is None or labor<0):problems.append('LABOR_COST_REQUIRED')
    cost=quantity*unit_cost if source_type=='Material' and quantity is not None and unit_cost is not None else actual_hours*labor if source_type=='Time' and actual_hours is not None and labor is not None and labor>=0 else None
    if cost is None:problems.append('COST_UNCONFIRMED')
    if not isinstance(reason,str):reason=''
    if (source_type=='Time' or billing_policy in ('Warranty','Goodwill')) and not reason.strip():problems.append('REASON_REQUIRED')
    estimate=None;approval=None;approved_line=None;already=Decimal(0)
    if wo.estimate:
        estimate=frappe.get_doc('SHD Estimate',wo.estimate)
        if not permits(estimate,'read') or any(estimate.get(k)!=wo.get(k) for k in ('company','customer','site')):_unavailable()
        approval=approval_state(wo,estimate);approved_line=(estimate_lines(estimate) or {}).get(selected)
        if selected:
            already=sum((Decimal(str(q)) for q in frappe.get_all('SHD Charge',filters={'work_order':wo.name,'item':selected,'billing_policy':'Billable'},pluck='quantity')),Decimal(0))
    billable=[]
    if not estimate or not approval or not approval['valid']:billable.append('CURRENT_APPROVAL_REQUIRED')
    if not approved_line:billable.append('ITEM_NOT_APPROVED')
    if approved_line and quantity is not None and already+quantity>approved_line['quantity']:billable.append('APPROVED_QUANTITY_EXCEEDED')
    warranty=False
    source_ref=frappe.get_doc('SHD Work Source',wo.source)
    if permits(source_ref,'read'):
        req=frappe.db.get_value('SHD Request',{'incident':source_ref.incident},'name') if source_ref.incident else source_ref.request
        if req:
            request=frappe.get_doc('SHD Request',req)
            if permits(request,'read') and request.entitlement:
                entitlement=frappe.get_doc('SHD Entitlement',request.entitlement)
                if permits(entitlement,'read'):warranty=selected in (data(entitlement.policy) or {}).get('included_items',[])
    policies=[{'value':'Billable','allowed':not billable,'problems':billable},{'value':'Warranty','allowed':warranty,'problems':[] if warranty else ['NOT_INCLUDED_IN_ENTITLEMENT']},{'value':'Goodwill','allowed':frappe.session.user=='Administrator' or 'AIS Service Manager' in roles(),'problems':[] if frappe.session.user=='Administrator' or 'AIS Service Manager' in roles() else ['MANAGER_REQUIRED']}]
    policy=next((p for p in policies if p['value']==billing_policy),None)
    if not policy:problems.append('POLICY_REQUIRED')
    elif not policy['allowed']:problems+=policy['problems']
    currency=estimate.currency if billing_policy=='Billable' and estimate else frappe.db.get_value('Company',wo.company,'default_currency')
    if currency!='VND':problems.append('CURRENCY_UNSUPPORTED')
    rate=approved_line['rate'] if billing_policy=='Billable' and approved_line else Decimal(0) if billing_policy in ('Warranty','Goodwill') else None
    fee=quantity*rate if quantity is not None and rate is not None else None
    fmt=lambda v:format(v,'f') if v is not None else None
    return {'contract_version':'1.0','observed_at':datetime.now(UTC).isoformat(),'timezone':get_system_timezone(),'data':{'work_order':_source(wo,zone),'work_order_title':wo.scope,'source':_source(source,zone),'source_type':source_type,'item':selected or None,'item_name':native_item.item_name if native_item else None,'uom':native_item.stock_uom if source_type=='Material' and native_item else 'giờ' if source_type=='Time' else None,'quantity':fmt(quantity),'actual_hours':fmt(actual_hours),'currency':currency,'unit_cost':fmt(unit_cost),'labor_cost_rate':fmt(labor),'cost':fmt(cost),'recommended_rate':fmt(rate),'fee_value_unrounded':fmt(fee),'billing_policy':billing_policy,'policies':policies,'estimate':_source(estimate,zone) if estimate else None,'approval':approval,'approved_quantity':fmt(approved_line['quantity']) if approved_line else None,'already_billable_quantity':fmt(already),'can_reconcile':not problems,'problems':sorted(set(problems)),'existing_charge':existing}}
