"""C UI read models. No command, lock, save, ledger write or permission grant.

Entry points are called only after the existing inventory/finance scope gates.
Derived values are observations; the original command guards remain authoritative.
"""
from decimal import Decimal, InvalidOperation

import frappe
from frappe.utils import get_datetime, now_datetime

from smart_helpdesk.core import data, digest, scope
from smart_helpdesk.security import permits


def dec(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        number = Decimal(str(value))
        return number if number.is_finite() else None
    except (InvalidOperation, ValueError, TypeError):
        return None


def serial(value):
    return format(value, 'f') if value is not None else None


def parsed(value, fallback=None):
    try:
        return data(value) if value is not None else fallback
    except (ValueError, TypeError):
        return fallback


def item_reference(name, zone):
    from smart_helpdesk.supply_queries import native_source
    item = frappe.get_doc('Item', name)
    from frappe.permissions import has_permission
    return native_source(item, zone) if has_permission('Item', 'read', doc=item, print_logs=False) else None


def estimate_lines(estimate):
    entries = parsed(estimate.get('lines'))
    if not isinstance(entries, list) or not entries:
        return None
    output = {}
    for row in entries:
        if not isinstance(row, dict) or not isinstance(row.get('item'), str):
            return None
        qty, rate = dec(row.get('quantity')), dec(row.get('rate'))
        if not row['item'] or row['item'] in output or qty is None or rate is None or qty <= 0 or rate < 0:
            return None
        output[row['item']] = {'quantity': qty, 'rate': rate}
    return output


def compare_estimates(previous, current):
    """Pure, exact comparison; money deltas are absent across different currencies."""
    old, new = estimate_lines(previous), estimate_lines(current)
    if old is None or new is None:
        return {'available': False, 'reason': 'INVALID_LINES'}
    same_currency = previous.get('currency') == current.get('currency')
    changed = []
    for item in sorted(set(old) | set(new)):
        left, right = old.get(item), new.get(item)
        if left == right and same_currency:
            continue
        changed.append({'item': item, 'change': 'added' if left is None else 'removed' if right is None else 'changed',
                        'old_quantity': serial(left['quantity']) if left else None,
                        'new_quantity': serial(right['quantity']) if right else None,
                        'old_rate': serial(left['rate']) if left else None,
                        'new_rate': serial(right['rate']) if right else None})
    left_amount, right_amount = dec(previous.get('amount')), dec(current.get('amount'))
    return {'available': True, 'currency_changed': not same_currency,
            'old_currency': previous.get('currency'), 'new_currency': current.get('currency'),
            'old_amount': serial(left_amount), 'new_amount': serial(right_amount),
            'amount_delta': serial(right_amount-left_amount) if same_currency and left_amount is not None and right_amount is not None else None,
            'expiry_changed': str(previous.get('expires_at')) != str(current.get('expires_at')),
            'old_expires_at': str(previous.get('expires_at') or ''),
            'new_expires_at': str(current.get('expires_at') or ''), 'lines': changed}


def history_order(doc, kind, payload, details):
    """Resolve the event's own receipt/supply, never the demand's primary PO."""
    if kind in ('SupplyReceived', 'RejectedPurchaseReturned'):
        key = 'last_receipt' if kind == 'SupplyReceived' else 'last_supplier_return'
        name = details.get(key)
        if not name or not frappe.db.exists('Purchase Receipt', name):
            return None
        receipt = frappe.get_doc('Purchase Receipt', name)
        if receipt.company != doc.company or receipt.custom_shd_demand != doc.name:
            return None
        orders = {row.purchase_order for row in receipt.items if row.item_code == doc.item}
        return next(iter(orders)) if len(orders) == 1 else None
    if kind in ('SupplementaryPurchasePrepared', 'DemandSupplementarySupplyOrdered'):
        name = details.get('last_supply')
        if not name or not frappe.db.exists('SHD Demand Supply', name):
            return None
        supply = frappe.get_doc('SHD Demand Supply', name)
        if not permits(supply, 'read') or any(supply.get(k) != doc.get(k) for k in ('company', 'customer', 'site', 'work_order', 'item', 'warehouse')) or supply.demand != doc.name:
            return None
        return supply.purchase_order
    return details.get('closed_purchase_order') if kind == 'RemainingPurchaseClosed' else payload.get('purchase_order')


def demand_history(doc, zone):
    from smart_helpdesk.supply_queries import _timestamp
    kinds = ('DemandETAUpdated', 'DemandClosedShort', 'RemainingPurchaseClosed',
             'RequisitionPrepared', 'PurchaseOrderPrepared', 'PurchaseOrderApproved',
             'SupplyReceived', 'SupplementaryPurchasePrepared', 'RejectedPurchaseReturned', 'DemandSupplementarySupplyOrdered')
    # Only these business fields of events bound to this already-authorized demand
    # are projected. Native Administration/Event access is not widened.
    events = frappe.get_all('SHD Event', filters={**scope(doc), 'aggregate_type': 'SHD Demand',
        'aggregate_id': doc.name, 'event_type': ['in', kinds]},
        fields=['name', 'event_type', 'occurred_at', 'actor', 'payload', 'aggregate_version'],
        order_by='aggregate_version desc, name desc', limit_page_length=201)
    output = []
    for event in reversed(events[:200]):
        payload = parsed(event.payload, {})
        details = parsed(payload.get('details'), {}) if isinstance(payload, dict) else {}
        reason_key = {'DemandETAUpdated': 'eta_reason', 'DemandClosedShort': 'closure_reason',
                      'RemainingPurchaseClosed': 'purchase_closure_reason', 'PurchaseOrderApproved': 'approval_reason', 'RejectedPurchaseReturned': 'supplier_return_reason'}.get(event.event_type)
        output.append({'event_id': event.name, 'event_type': event.event_type,
            'occurred_at': _timestamp(event.occurred_at, zone).isoformat(), 'actor': event.actor,
            'reason': details.get(reason_key) if reason_key else None,
            'eta': str(payload.get('eta') or ''), 'previous_eta': details.get('previous_eta'),
            'waived_qty': details.get('waived_quantity') if event.event_type == 'DemandClosedShort' else None,
            'purchase_order_id': history_order(doc, event.event_type, payload, details)})
    return {'items': output, 'has_more': len(events) > 200}


def supply_breakdown(doc, zone):
    from smart_helpdesk.supply_queries import _source, _received_totals, native_source, _unavailable
    from smart_helpdesk.procurement import open_supply
    decisions = [frappe.get_doc('SHD Demand Supply', row.name) for row in frappe.get_list(
        'SHD Demand Supply', filters={'demand': doc.name}, fields=['name'], limit_page_length=0)]
    by_order = {}
    for decision in decisions:
        if permits(decision, 'read') and all(decision.get(k) == doc.get(k) for k in ('company', 'customer', 'site', 'work_order', 'item', 'warehouse')):
            by_order.setdefault(decision.purchase_order, []).append(decision)
    receipts = frappe.get_all('Purchase Receipt', filters={'custom_shd_demand': doc.name, 'docstatus': 1}, fields=['name', 'is_return'])
    rows = frappe.get_all('Purchase Receipt Item', filters={'parent': ['in', [x.name for x in receipts]], 'item_code': doc.item},
        fields=['parent', 'purchase_order', 'qty', 'rejected_qty', 'return_qty_from_rejected_warehouse']) if receipts else []
    complete, output = True, []
    if any(not row.purchase_order for row in rows):
        complete = False  # Never guess a receipt/return's source from the primary PO.
    for record in frappe.get_all('Purchase Order', filters={'custom_shd_demand': doc.name}, fields=['name'], order_by='creation asc'):
        po = frappe.get_doc('Purchase Order', record.name)
        if po.company != doc.company or po.get('custom_shd_demand') != doc.name:
            _unavailable()
        sources = by_order.get(po.name, [])
        from frappe.permissions import has_permission
        native_read = has_permission('Purchase Order', 'read', doc=po, print_logs=False)
        if not sources and not native_read:
            complete = False
            continue
        items = [row for row in po.items if row.item_code == doc.item]
        planned = sum((Decimal(str(row.qty)) for row in items), Decimal(0))
        opened = sum((max(Decimal(0), Decimal(str(row.qty))-Decimal(str(row.received_qty or 0))) for row in items), Decimal(0)) if po.docstatus == 1 and po.status not in ('Closed', 'Cancelled') else Decimal(0)
        accepted, rejected = _received_totals(receipts, [row for row in rows if row.purchase_order == po.name])
        details = parsed(sources[0].details, {}) if sources else {}
        output.append({'purchase_order_id': po.name, 'purchase_order_source': native_source(po, zone) if native_read else None,
            'decisions': [_source(source, zone) for source in sources],
            'link_kind': sources[0].link_kind if sources else 'Legacy',
            'decision_status': sources[0].status if sources else None,
            'native_docstatus': po.docstatus, 'native_status': po.status,
            'receive_supported': po.docstatus == 1 and po.status not in ('Closed', 'Cancelled') and len(po.items) == 1 and po.items[0].item_code == doc.item and po.items[0].warehouse == doc.warehouse,
            'planned_qty': serial(planned), 'ordered_qty': serial(planned if po.docstatus == 1 else Decimal(0)),
            'accepted_qty': serial(accepted) if complete else None,
            'rejected_qty': serial(rejected) if complete else None,
            'open_qty': serial(opened), 'closed_by': details.get('closed_by'), 'closure_reason': details.get('closure_reason')})
    return {'items': output, 'complete': complete, 'open_qty': serial(open_supply(doc))}


def approval_state(wo, estimate):
    from smart_helpdesk.commercial import estimate_binding, money_profile
    reasons = []
    if estimate_lines(estimate) is None:
        reasons.append('INVALID_LINES')
    current = wo.estimate == estimate.name
    if not current:
        reasons.append('NOT_CURRENT')
    if estimate.status != 'Approved':
        reasons.append('NOT_APPROVED')
    try:
        within_time = bool(estimate.expires_at) and get_datetime(estimate.expires_at) > now_datetime()
    except (ValueError, TypeError):
        within_time = False
    if not within_time:
        reasons.append('EXPIRED')
    if any(wo.get(k) != estimate.get(k) for k in ('company', 'customer', 'site')) or estimate.work_order != wo.name:
        reasons.append('SCOPE_MISMATCH')
    details = parsed(estimate.details, {})
    profile = details.get('money_profile')
    binding_matches = digest(estimate_binding(wo, parsed(estimate.lines), estimate.currency, estimate.expires_at, profile)) == estimate.binding_hash
    if not binding_matches:
        reasons.append('BINDING_MISMATCH')
    profile_matches = True
    if profile is not None:
        message_count = len(frappe.local.message_log or [])
        try:
            profile_matches = profile == money_profile(estimate.currency)
        except frappe.ValidationError:
            profile_matches = False
        finally:
            # A read observation reports the expected invalid profile inline, not
            # as an unrelated server popup. No persisted state is touched.
            if frappe.local.message_log:
                del frappe.local.message_log[message_count:]
    if not profile_matches:
        reasons.append('MONEY_PROFILE_CHANGED')
    authority_valid = False
    if estimate.approved_by:
        now = now_datetime()
        people = frappe.get_all('SHD Contact Authority', filters={**scope(estimate), 'user': estimate.approved_by,
            'authority': 'Approve Cost', 'status': 'Active'}, fields=['amount_limit', 'valid_from', 'valid_until'])
        authority_valid = any(get_datetime(person.valid_from) <= now < get_datetime(person.valid_until) and
            Decimal(str(person.amount_limit)) >= Decimal(str(estimate.amount)) for person in people)
        if not authority_valid:
            reasons.append('NO_CURRENT_AUTHORITY')
    elif estimate.status == 'Approved':
        reasons.append('NO_CURRENT_AUTHORITY')
    return {'is_current': current, 'within_time': within_time, 'binding_matches': binding_matches,
            'money_profile_matches': profile_matches, 'authority_valid': authority_valid,
            'valid': not reasons, 'reason_codes': reasons}


def estimate_versions(wo, zone):
    from smart_helpdesk.supply_queries import _source
    versions_complete = True
    refs = frappe.get_list('SHD Estimate', filters={'work_order': wo.name}, fields=['name'],
                           order_by='creation desc, name desc', limit_page_length=51)
    estimates = [frappe.get_doc('SHD Estimate', ref.name) for ref in reversed(refs[:50])]
    versions, previous = [], None
    for estimate in estimates:
        if not permits(estimate, 'read') or any(estimate.get(k) != wo.get(k) for k in ('company', 'customer', 'site')):
            versions_complete = False
            continue
        lines = estimate_lines(estimate)
        version = {'source': _source(estimate, zone), 'status': estimate.status,
                   'amount': serial(dec(estimate.amount)), 'currency': estimate.currency,
                   'expires_at': str(estimate.expires_at), 'approved_by': estimate.approved_by,
                   'approved_at': str(estimate.approved_at or ''), 'approval': approval_state(wo, estimate),
                   'lines_valid': lines is not None,
                   'lines': [{'item': item, 'quantity': serial(line['quantity']), 'rate': serial(line['rate']),
                              'uom': frappe.db.get_value('Item', item, 'stock_uom'), 'item_name': frappe.db.get_value('Item', item, 'item_name'), 'item_source': item_reference(item, zone)} for item, line in (lines or {}).items()],
                   'previous_source': _source(previous, zone) if previous else None,
                   'comparison': compare_estimates(previous, estimate) if previous else None}
        versions.append(version)
        previous = estimate
    current = next((version for version in versions if version['source']['name'] == wo.estimate), None)
    if wo.estimate and current is None:
        versions_complete = False
    return {'complete': versions_complete, 'current_estimate_id': wo.estimate, 'current_estimate': current, 'estimates': versions, 'has_more_estimates': len(refs) > 50}, {estimate.name: estimate for estimate in estimates}


def finance_breakdown(wo, charge_docs, invoice_docs, invoice_dtos, zone):
    from smart_helpdesk.supply_queries import _source
    charge_names = set(frappe.get_all('SHD Charge', filters={'work_order': wo.name}, pluck='name'))
    complete = charge_names == {doc.name for doc in charge_docs} and all(
        permits(doc, 'read') and all(doc.get(k) == wo.get(k) for k in ('company', 'customer', 'site')) for doc in charge_docs)
    version_data, estimate_docs = estimate_versions(wo, zone)
    versions, current = version_data['estimates'], version_data['current_estimate']
    complete = complete and version_data['complete']
    by_invoice = {doc.name: doc for doc in invoice_docs}
    comparison = []
    if current and current['lines_valid'] and complete:
        by_item = {line['item']: line for line in current['lines']}
        billable = [charge for charge in charge_docs if charge.billing_policy == 'Billable']
        for item in sorted(set(by_item) | {charge.item for charge in billable}):
            line = by_item.get(item)
            charges = [charge for charge in billable if charge.item == item]
            currency_consistent = True
            for charge in charges:
                linked = estimate_docs.get(charge.estimate)
                if linked is None and charge.estimate:
                    linked = frappe.get_doc('SHD Estimate', charge.estimate)
                    estimate_docs[charge.estimate] = linked
                if not linked or not permits(linked, 'read') or linked.currency != current['currency']:
                    currency_consistent = False
            used = sum((Decimal(str(charge.quantity)) for charge in charges), Decimal(0))
            submitted, drafted = Decimal(0), Decimal(0)
            for charge in charges:
                invoice = by_invoice.get(charge.sales_invoice)
                if invoice and not invoice.get('custom_shd_abandoned'):
                    if invoice.docstatus == 1:
                        submitted += Decimal(str(charge.quantity))
                    elif invoice.docstatus == 0:
                        drafted += Decimal(str(charge.quantity))
            quantity = dec(line['quantity']) if line else None
            rate = dec(line['rate']) if line else None
            rates_match = line is not None and all(Decimal(str(charge.rate)) == rate for charge in charges)
            comparison.append({'item': item, 'item_name': frappe.db.get_value('Item', item, 'item_name'), 'item_source': item_reference(item, zone), 'uom': line['uom'] if line else frappe.db.get_value('Item', item, 'stock_uom'),
                'reference_qty': serial(quantity), 'reference_rate': serial(rate), 'billable_qty': serial(used),
                'draft_linked_qty': serial(drafted), 'submitted_linked_qty': serial(submitted),
                'remaining_reference_qty': serial(max(Decimal(0), quantity-used)) if quantity is not None else None,
                'exceeds_quantity': quantity is None or used > quantity, 'rates_match': rates_match, 'currency_consistent': currency_consistent,
                'fee_value_unrounded': serial(sum((Decimal(str(charge.quantity))*Decimal(str(charge.rate)) for charge in charges), Decimal(0))) if currency_consistent else None})
    totals = {}
    for invoice in invoice_dtos:
        currency = invoice['currency']
        row = totals.setdefault(currency, {'currency': currency, 'draft_net': Decimal(0), 'submitted_net': Decimal(0),
            'submitted_total': Decimal(0), 'paid_amount': Decimal(0), 'outstanding_amount': Decimal(0), 'cancelled_count': 0})
        if invoice['docstatus'] == 2:
            row['cancelled_count'] += 1
        elif invoice['docstatus'] == 1:
            for field, source in [('submitted_net', 'net_total'), ('submitted_total', 'grand_total'), ('paid_amount', 'paid_amount'), ('outstanding_amount', 'outstanding_amount')]:
                row[field] += Decimal(str(invoice[source]))
        elif not invoice['abandoned']:
            row['draft_net'] += Decimal(str(invoice['net_total']))
    return {'complete': complete, 'current_estimate_id': wo.estimate, 'current_estimate': current, 'estimates': versions, 'has_more_estimates': version_data['has_more_estimates'],
            'lines': comparison, 'invoice_totals': [{key: serial(value) if isinstance(value, Decimal) else value for key, value in row.items()} for row in totals.values()]}
