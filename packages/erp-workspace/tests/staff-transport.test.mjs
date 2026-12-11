import test from 'node:test'
import assert from 'node:assert/strict'
import {read,execute,nativeSla,resetTenantSession,setTenantCsrf,TenantError} from '../../frappe-client/src/staff.ts'
import {object} from '../../shd-contracts/src/staff.ts'
globalThis.window=new EventTarget()
const response=(message,status=200)=>new Response(JSON.stringify({message}),{status})
const dto=(version='1.0')=>({contract_version:version,observed_at:'2026-12-10T00:00:00Z',timezone:'UTC',data:{items:[]}})

test('only compiled staff reads and supplied business catalog commands reach same-origin transport',async()=>{
 resetTenantSession();setTenantCsrf('unit-only');let sent
 globalThis.fetch=async(path,options)=>{sent={path,options};return response(dto())}
 await read('records',object,{doctype:'SHD Work Order',limit:20})
 assert.equal(sent.path,'/api/method/smart_helpdesk.staff_workspace.records');assert.equal(sent.options.credentials,'same-origin');assert.equal(sent.options.cache,'no-store');assert.equal(sent.options.headers['X-Frappe-CSRF-Token'],'unit-only')
 for(const name of ['constructor','__proto__','arbitrary'])await assert.rejects(read(name,object),/Unknown workspace/)
 await assert.rejects(execute('triage',{},'key',[]),e=>e instanceof TenantError&&e.status===403)
 await execute('triage',{request:'owned'},'same-key',['triage']);assert.equal(JSON.parse(sent.options.body).idempotency_key,'same-key')
})
test('actual IC-02 v2 is retained and other projections reject that unsupported version',async()=>{
 globalThis.fetch=async()=>response({...dto('2.0'),data:{work_order:{doctype:'SHD Work Order',name:'owned',revision:1,modified:null},needed_at:'2026-12-10T00:00:00Z',ready:true,items:[],locations:[]}})
 const value=await read('readiness',object,{work_order_id:'owned',needed_at:'2026-12-10T00:00:00Z'})
 assert.equal(value.contract_version,'2.0')
 await assert.rejects(read('finance',object,{work_order_id:'owned'}))
})
test('legacy SLA is validated separately without manufacturing contract time or version',async()=>{
 globalThis.fetch=async()=>response({items:[],total_count:0,summary:{},timezone:'UTC'})
 const value=await nativeSla({page:1});assert.equal(value.contract_version,undefined);assert.equal(value.observed_at,undefined)
 globalThis.fetch=async()=>response({items:[],total_count:'0'});await assert.rejects(nativeSla(),e=>e.code==='INVALID_RESPONSE')
})
test('compiled booking/material errors are understandable while raw locals stay out of UI',async()=>{
 for(const [message,code] of [['Technician is already booked','BOOKING_CONFLICT'],['Required material is not reserved through the planned visit','MATERIAL_NOT_READY'],['STALE_VERSION: reservation changed','STALE_VERSION']]){
  globalThis.fetch=async()=>new Response(JSON.stringify({exc_type:'ValidationError',_server_messages:message,exc:'secret-local-variable'}),{status:417})
  await assert.rejects(execute('assign',{},'same-key',['assign']),e=>e.code===code&&!e.message.includes('secret'))
 }
})
