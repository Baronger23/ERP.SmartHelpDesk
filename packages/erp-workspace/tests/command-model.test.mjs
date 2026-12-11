import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {initialPayload} from '../src/command-model.ts'
import {staffBoot,record,summary,lookup} from '../../shd-contracts/src/staff.ts'

const args=(...names)=>names.map(name=>({name,required:true,default:null}))
const detail=(dt,fields={})=>({record:{source:{doctype:dt,name:'owned',revision:7,modified:'2026-12-10T10:00:00+07:00'},title:'Synthetic job',status:'Planned',company:'Scope'},fields:Object.entries(fields).map(([fieldname,value])=>({fieldname,value})),related:[],bindings:{},can_operate:true})

test('booking retains the observed revision and rejects unrelated UI filter arguments',()=>{
 const value=initialPayload('assign',detail('SHD Work Order'),{technician:'tech',expected_revision:7,offset:20,company:'tampered'},args('work_order_id','technician','expected_revision'))
 assert.deepEqual(value,{work_order_id:'owned',technician:'tech',expected_revision:7})
})
test('work package follows incident or PM work source rather than guessing a request',()=>{
 const a=args('origin_kind','origin','scope_text','package_key','required_for_restoration')
 assert.equal(initialPayload('create_work_order',detail('SHD Request',{incident:'incident'}),{},a).origin,'incident')
 const pm=initialPayload('create_work_order',detail('SHD Work Source',{origin_kind:'PM_OCCURRENCE',pm_occurrence:'occurrence'}),{},a)
 assert.equal(pm.origin_kind,'PM_OCCURRENCE');assert.equal(pm.origin,'occurrence');assert.equal(pm.required_for_restoration,true)
})
test('purchase confirmation takes the exact binding and current supply revision',()=>{
 const d=detail('SHD Demand');d.bindings.purchase_binding_hash='real-source-hash'
 assert.equal(initialPayload('approve_purchase_order',d,{},args('demand','binding_hash')).binding_hash,'real-source-hash')
 assert.deepEqual(initialPayload('approve_supplementary_purchase',detail('SHD Demand Supply',{binding_hash:'revision-hash'}),{},args('supply','binding_hash','expected_revision')),{supply:'owned',binding_hash:'revision-hash',expected_revision:7})
})
test('checklist preserves measured zero and every template key without coercing decimal text',()=>{
 const p=initialPayload('complete_pm',detail('SHD PM Occurrence',{checklist:[{key:'pressure',unit:'bar'},{key:'visual'}]}),{},args('occurrence','observations','findings'))
 assert.deepEqual(p.observations.map(x=>x.key),['pressure','visual']);assert.equal(p.observations[0].value,'');assert.equal(p.observations[0].unit,'bar');assert.deepEqual(p.findings,[])
 const q=initialPayload('reconcile_charge',detail('SHD Material Use',{item:'P4-PART',quantity:'3'}),{rate:'125000.000000'},args('source_type','source_name','item','rate','billing_policy'))
 assert.equal(q.source_type,'Material');assert.equal(q.source_name,'owned');assert.equal(q.rate,'125000.000000')
})
test('shipped legacy field metadata is pinned to the unchanged real command UI',()=>{
 const meta=JSON.parse(readFileSync(new URL('../../shd-contracts/src/legacy-ui.json',import.meta.url),'utf8'))
 const source=readFileSync(new URL('../../../apps/smart_helpdesk/smart_helpdesk/public/js/operations.js',import.meta.url),'utf8').replace(/\r\n/g,'\n')
 const expected=typeof meta.source==='string'?meta.source:meta.source.sha256
 assert.equal(createHash('sha256').update(source).digest('hex'),expected)
 assert.ok(meta.links.reservation==='SHD Reservation');assert.ok(meta.tables.requirements.every(x=>['item','warehouse','quantity'].includes(x.fieldname)))
})
test('workspace DTOs fail closed on malformed capability, source, count or lookup',()=>{
 assert.throws(()=>staffBoot({user:null,full_name:null,csrf_token:'x',timezone:'UTC',roles:[],capabilities:[],native_read_types:[],commands:[],masters:{},can_ops:'true',can_tech:false}))
 assert.throws(()=>record({...detail('SHD Work Order'),record:{...detail('SHD Work Order').record,source:{doctype:'SHD Work Order',name:'x',revision:'7',modified:'today'}}}))
 assert.throws(()=>summary({metrics:[{key:'work',label:'work',definition:'scope',doctype:'SHD Work Order',value:NaN}],work_status:[]}))
 assert.throws(()=>lookup({items:[{name:'x',label:42}]}))
})
