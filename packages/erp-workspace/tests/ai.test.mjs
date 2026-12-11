import test from 'node:test'
import assert from 'node:assert/strict'
import {aiCall,policyInfo,runDto,usage} from '../../frappe-client/src/ai.ts'

const run=()=>({name:'R',intent:'US-42',objective:'Inspect pressure',actor:'tech@example.invalid',status:'COMPLETED',state_version:2,
  error_code:null,worker_active:false,source_access_current:true,admission_current:true,
  sources:[{source_id:'K',doctype:'SHD Knowledge Chunk',text:'Pressure reference: 8 bar.'}],
  answer:{claims:[{text:'The reference says 8 bar.',source_id:'K',quote:'8 bar'}],missing:[],conflicts:[]},steps:[],counters:{},proposal:null,receipt:null})

test('AI renderer rejects forged or unsupported citations and ambiguous source IDs',()=>{
  assert.equal(runDto(run()).name,'R')
  for(const change of [r=>r.answer.claims[0].source_id='other-tenant',r=>r.answer.claims[0].quote='99 bar',r=>r.sources.push({...r.sources[0]})]){
    const value=run();change(value);assert.throws(()=>runDto(value),/INVALID_AI_RESPONSE/)
  }
})
test('AI renderer accepts a redacted historical answer, rejects oversized response arrays',()=>{
  const value=run();value.source_access_current=false;value.answer={claims:[],missing:['Access changed'],conflicts:[]};value.sources=[]
  assert.equal(runDto(value).source_access_current,false)
  value.steps=Array(31).fill({});assert.throws(()=>runDto(value),/INVALID_AI_RESPONSE/)
})
test('AI UI cannot supply an arbitrary method or invalid resource limits',async()=>{
  await assert.rejects(aiCall('submit_invoice'),/Unknown AI method/)
  assert.throws(()=>policyInfo({enabled:true,limits:{concurrency:-1}}),/INVALID_AI_RESPONSE/)
  assert.throws(()=>policyInfo({enabled:true,limits:{timeout:Infinity}}),/INVALID_AI_RESPONSE/)
})
test('stub usage must not masquerade as actual model tokens or a price',async()=>{
  const before=globalThis.fetch
  const item={name:'U',usage_source:'Stub',reported_tokens:42,actual_tokens:null}
  globalThis.fetch=async()=>new Response(JSON.stringify({message:{scope:'actor',items:[item],cost:null}}),{status:200})
  try{
    assert.equal((await usage()).items[0].actual_tokens,null)
    item.actual_tokens=42;await assert.rejects(usage(),/INVALID_AI_RESPONSE/)
  }finally{globalThis.fetch=before}
})
