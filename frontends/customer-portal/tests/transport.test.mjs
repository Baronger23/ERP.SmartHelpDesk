import test from 'node:test'
import assert from 'node:assert/strict'
import {query,setTenantCsrf,resetTenantSession,execute,TenantError} from '../../../packages/frappe-client/src/tenant.ts'
import {requests} from '../../../packages/shd-contracts/src/index.ts'
globalThis.window=new EventTarget()
const reply=()=>new Response(JSON.stringify({message:{contract_version:'1.0',observed_at:'2026-12-10T00:00:00Z',timezone:'UTC',data:{items:[]},page:{offset:0,limit:20,has_more:false}}}),{status:200})
test('tenant transport is same-origin, no-store, sends CSRF and bounded contract',async()=>{
  setTenantCsrf('unit-csrf');let observed
  globalThis.fetch=async(path,options)=>{observed={path,options};return reply()}
  await query('requests',requests,{offset:0,limit:20},true)
  assert.equal(observed.path,'/api/method/smart_helpdesk.portal_workspace.requests');assert.equal(observed.options.credentials,'same-origin');assert.equal(observed.options.cache,'no-store');assert.equal(observed.options.headers['X-Frappe-CSRF-Token'],'unit-csrf')
  await assert.rejects(query('arbitrary_method',requests),/Unknown customer/);await assert.rejects(execute('triage',{},'key'),/Unknown customer/)
})
test('logout epoch rejects an older response instead of publishing previous-user data',async()=>{
  let finish;globalThis.fetch=()=>new Promise(resolve=>{finish=resolve});const pending=query('requests',requests,{},true);resetTenantSession();finish(reply());await assert.rejects(pending,error=>error instanceof TenantError&&error.code==='SESSION_CHANGED')
})
test('permission denial requests session recheck; traceback is never exposed',async()=>{
  let checks=0;window.addEventListener('shd-tenant-session-check',()=>checks++);globalThis.fetch=async()=>new Response(JSON.stringify({exc_type:'PermissionError',exc:'private traceback must never leave transport'}),{status:403})
  await assert.rejects(query('requests',requests),error=>error.code==='PermissionError'&&!error.message.includes('traceback'));assert.equal(checks,1)
})
