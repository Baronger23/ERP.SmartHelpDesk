import test,{beforeEach} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import * as c from '../../../packages/shd-contracts/src/index.ts'
import {fingerprint,forgetIntent,pendingIntent,prepareIntent,storageKey} from '../src/lib/intent.ts'
const memory=new Map()
beforeEach(()=>memory.clear())
test('actual owned HTTPS projections satisfy the shipped typed contracts',()=>{
  const samples=JSON.parse(readFileSync(new URL('./fixtures/dto-samples.json',import.meta.url),'utf8'))
  const validators={bootstrap:c.bootstrap,dashboard:c.dashboard,requests:c.requests,catalog:c.sites,equipment_list:c.equipment,equipment_detail:c.equipmentDetail,request_detail:c.detail,timeline:c.timeline,files:c.files}
  for(const [method,validator] of Object.entries(validators))assert.ok(c.envelope(samples[method],validator,['requests','catalog','equipment_list','timeline','files'].includes(method)))
  assert.equal(samples.bootstrap.data.csrf_token,'fixture-redacted')
})
globalThis.sessionStorage={getItem:k=>memory.get(k)||null,setItem:(k,v)=>memory.set(k,v),removeItem:k=>memory.delete(k)}
globalThis.window=new EventTarget()
test('IC-01 rejects wrong version, missing page and unsafe File URL',()=>{
  assert.throws(()=>c.envelope({contract_version:'2.0'},c.requests))
  assert.throws(()=>c.envelope({contract_version:'1.0',observed_at:'2026-12-10T00:00:00Z',timezone:'UTC',data:{items:[]}},c.requests,true))
  assert.throws(()=>c.files({items:[{name:'a',file_name:'a',file_url:'https://attacker.invalid/a',file_size:1,attached_to_doctype:'SHD Request',attached_to_name:'r'}]}))
})
test('IC-01 validates nested quote lines, source and capabilities',()=>{
  assert.throws(()=>c.detail({request:{source:{name:'r'}},work_orders:[],estimates:[],active_waits:[]}))
  assert.throws(()=>c.bootstrap({user:'x',full_name:'x',can_access:'yes',csrf_token:'x',timezone:'UTC',customer_upload:false}))
  assert.deepEqual(c.envelope({contract_version:'1.0',observed_at:'2026-12-10T00:00:00Z',timezone:'UTC',data:{items:[]},page:{offset:0,limit:20,has_more:false}},c.requests,true).data.items,[])
})
test('immutable retry metadata survives reload, uses real server timestamp, stores no payload',async()=>{
  forgetIntent();const payload={subject:'Private business description',site:'location'}
  const first=await prepareIntent('receive_request',payload,'user@example.invalid','2026-12-10T01:00:00Z')
  const retry=await prepareIntent('receive_request',payload,'user@example.invalid','2026-12-10T02:00:00Z')
  assert.deepEqual(first,retry);assert.ok(Object.isFrozen(first));assert.equal(retry.occurred_at,'2026-12-10T01:00:00Z');assert.equal(pendingIntent().key,first.key)
  assert.ok(!sessionStorage.getItem(storageKey).includes(payload.subject));assert.ok(!sessionStorage.getItem(storageKey).includes('user@example.invalid'))
  await assert.rejects(prepareIntent('receive_request',{...payload,subject:'changed'},'user@example.invalid','2026-12-10T03:00:00Z'),/PENDING_INTENT/)
  forgetIntent();assert.equal(pendingIntent(),undefined)
})
test('another principal cannot reuse prior intent metadata; invalid clock fails closed',async()=>{
  forgetIntent();const one=await prepareIntent('accept_work',{id:'x'},'a','2026-12-10T01:00:00Z'),two=await prepareIntent('accept_work',{id:'x'},'b','2026-12-10T01:00:01Z');assert.notEqual(one.key,two.key)
  forgetIntent(one.actor);forgetIntent(two.actor);await assert.rejects(prepareIntent('accept_work',{id:'x'},'a','invalid'),/INVALID_SERVER_TIME/);assert.equal(await fingerprint('x'),await fingerprint('x'));forgetIntent()
})
test('account switches retain unresolved receipt keys for each hashed actor',async()=>{
  const first=await prepareIntent('receive_request',{subject:'A'},'a','2026-12-10T01:00:00Z')
  const second=await prepareIntent('receive_request',{subject:'B'},'b','2026-12-10T01:00:01Z')
  assert.equal(pendingIntent(first.actor).key,first.key)
  assert.equal(pendingIntent(second.actor).key,second.key)
  forgetIntent(second.actor)
  assert.equal(pendingIntent(second.actor),undefined)
  assert.equal(pendingIntent(first.actor).key,first.key)
  const retry=await prepareIntent('receive_request',{subject:'A'},'a','2026-12-10T02:00:00Z')
  assert.equal(retry.key,first.key);assert.equal(retry.occurred_at,first.occurred_at)
})
test('earlier single-intent metadata is preserved before a different account writes',async()=>{
  const first=await prepareIntent('receive_request',{subject:'A'},'a','2026-12-10T01:00:00Z')
  sessionStorage.removeItem(storageKey+':'+first.actor)
  await prepareIntent('receive_request',{subject:'B'},'b','2026-12-10T01:00:01Z')
  assert.equal(pendingIntent(first.actor).key,first.key)
})
