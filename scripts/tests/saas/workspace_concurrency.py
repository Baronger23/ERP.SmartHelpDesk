"""Distinct actors contend on native technician/bin locks; traced custody return."""
import argparse
import concurrent.futures
import json
import threading
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from workspace_common import WorkspaceClient, Evidence

p = argparse.ArgumentParser()
p.add_argument('--runtime', required=True)
p.add_argument('--evidence', required=True, type=Path)
args = p.parse_args()
c = WorkspaceClient(args.runtime)
e = Evidence(args.evidence, ['P4-concurrency', 'P4-custody'], 'native-http', {'runtime': str(c.root)})
private = c.root / 'operator/p4-distinct-actor-state.json'
state = json.loads(private.read_text()) if private.exists() else {}
error = None

def save():
    private.write_text(json.dumps(state, indent=2)+'\n')
    private.chmod(0o600)

try:
    for t in c.fixtures()['tenants']:
        key = t['key']
        a = t['scopes'][0]
        sessions = {who: c.tenant_session(t, who) for who in ('dispatcher', 'manager', 'warehouse')}
        def check(label, condition, expected, actual):
            e.check(key+'-'+label, condition, expected, actual)
        def detail(dt, name):
            r, d, _ = c.read(sessions['manager'], t, 'record', {'doctype': dt, 'name': name})
            if r.status_code != 200:
                raise RuntimeError('DETAIL_'+str(r.status_code))
            return d['data']
        def command(label, who, name, payload):
            k = key+':'+label
            if k not in state:
                state[k] = {'key': str(uuid.uuid4()), 'payload': payload}
                save()
            intent = state[k]
            if 'result' not in intent:
                r, result, ex = c.command(sessions[who], t, name, intent['payload'], intent['key'])
                check(label, r.status_code == 200, 'Native command commits once', {'http': r.status_code, 'result': result, 'error': ex})
                intent['result'] = result
                save()
            return intent['result']
        works = []
        for i in (4, 5):
            request = a['requests'][i]
            command('triage-'+str(i), 'dispatcher', 'triage', {'request': request, 'priority': 'High', 'reason': 'P4 distinct actors race', 'owner': t['accounts']['dispatcher']['email'], 'agreement': a['agreement']})
            fields = {f['fieldname']: f.get('value') for f in detail('SHD Request', request)['fields']}
            works.append(command('work-'+str(i), 'dispatcher', 'create_work_order', {'origin_kind': 'INCIDENT', 'origin': fields['incident'], 'scope_text': 'P4 distinct actors '+str(i), 'package_key': 'DISTINCT'})['name'])
        tomorrow = datetime.now().replace(hour=18, minute=0, second=0, microsecond=0)+timedelta(days=2)
        for race, actors in (('assign', ('dispatcher', 'manager')), ('reserve', ('warehouse', 'manager'))):
            label = key+':race-'+race
            if label not in state:
                payloads = []
                for wo in works:
                    payloads.append({'work_order_id': wo, 'technician': t['accounts']['racefieldtech']['email'], 'required_skill': 'P4-pump', 'starts_at': tomorrow.isoformat(), 'ends_at': (tomorrow+timedelta(minutes=30)).isoformat(), 'expected_revision': detail('SHD Work Order', wo)['record']['source']['revision']} if race == 'assign' else {'work_order_id': wo, 'item': 'P4-RACE', 'warehouse': a['warehouses']['race'], 'quantity': '1', 'expires_at': (tomorrow+timedelta(days=1)).isoformat()})
                state[label] = {'payloads': payloads, 'keys': [str(uuid.uuid4()), str(uuid.uuid4())]}
                save()
            attempt = state[label]
            if 'results' not in attempt:
                barrier = threading.Barrier(2)
                def compete(i):
                    barrier.wait(timeout=10)
                    r, result, ex = c.command(sessions[actors[i]], t, race, attempt['payloads'][i], attempt['keys'][i])
                    return {'actor': actors[i], 'index': i, 'http': r.status_code, 'result': result, 'error': ex}
                with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
                    attempt['results'] = list(executor.map(compete, (0, 1)))
                save()
            results = attempt['results']
            check(race+'-distinct-actors', len([x for x in results if x['http'] == 200]) == 1 and all(x['http'] in (200, 417) for x in results), 'Different User rows: exactly one winner at shared resource', results)
        winner = next(x for x in state[key+':race-reserve']['results'] if x['http'] == 200)
        held = winner['result']['name']
        target = command('transfer', 'warehouse', 'transfer_reserved', {'reservation': held, 'target_warehouse': a['warehouses']['van'], 'quantity': '1'})
        target_detail = detail('SHD Reservation', target['name'])
        revision = target_detail['record']['source']['revision']
        ret = command('return', 'warehouse', 'return_unused_material', {'reservation': target['name'], 'expected_revision': revision, 'target_warehouse': a['warehouses']['race'], 'quantity': '1', 'reason': 'P4 traced unused part returned from van'})
        intent = state[key+':return']
        r, replay, ex = c.command(sessions['warehouse'], t, 'return_unused_material', intent['payload'], intent['key'])
        check('return-replay', r.status_code == 200 and replay == ret, 'Same key returns same native transfer, no second ledger movement', {'http': r.status_code, 'result': replay})
        r, _, ex = c.command(sessions['warehouse'], t, 'return_unused_material', intent['payload'])
        check('return-stale', r.status_code == 417, 'Old revision cannot return twice', {'http': r.status_code, 'error': ex})
        stock = c.operator('inspect', {'tenant': key, 'doctype': 'Bin', 'fields': ['warehouse', 'actual_qty'], 'filters': {'item_code': 'P4-RACE', 'warehouse': ['in', [a['warehouses']['race'], a['warehouses']['van']]]}})
        balances = {r['warehouse']: float(r['actual_qty']) for r in stock}
        check('custody-balances', balances.get(a['warehouses']['race']) == 1 and balances.get(a['warehouses']['van']) == 0, 'Native Bin returns to 1 in race warehouse / 0 on van', stock)
        ledger = c.operator('ledgers', {'tenant': key, 'work_order': works[winner['index']]})
        (e.root/(key+'-custody-ledgers.json')).write_text(json.dumps(ledger, indent=2)+'\n')
        check('two-native-transfers', set(ledger['stock_entries']) == {target['stock_entry'], ret['stock_entry']} and len(ledger['stock_ledger']) == 4, 'One outbound and one return native voucher; four SLE rows', {'vouchers': ledger['stock_entries'], 'sle_rows': len(ledger['stock_ledger'])})
except Exception as ex:
    error = ex
finally:
    save()
    e.finish('workspace_concurrency.py', error, ['Real distinct actor HTTPS races. No database resets or cancelled custody history.'])
raise SystemExit(int(error is not None))
