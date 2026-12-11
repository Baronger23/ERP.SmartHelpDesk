import test from 'node:test'
import assert from 'node:assert/strict'
import {actionsFor} from '../src/action-model.ts'
import {initialPayload} from '../src/command-model.ts'
const detail=(doctype,status,fields={})=>({record:{source:{doctype,name:'source',revision:4,modified:'2026-12-10T00:00:00Z'},status,title:'owned'},fields:Object.entries(fields).map(([fieldname,value])=>({fieldname,value})),can_operate:true,bindings:{},related:[]})
test('partially fulfilled demand can receive an approved replacement supply',()=>{
 const d=detail('SHD Demand','Partially fulfilled',{purchase_order:'primary'})
 assert.ok(actionsFor(d,['receive_purchase']).includes('receive_purchase'))
 assert.ok(!actionsFor({...d,can_operate:false},['receive_purchase']).length)
 assert.ok(!actionsFor(detail('SHD Demand','Fulfilled',{purchase_order:'primary'}),['receive_purchase']).includes('receive_purchase'))
})
test('warehouse receives exact demand and PO from an ordered supply context',()=>{
 const d=detail('SHD Demand Supply','Ordered',{demand:'demand',purchase_order:'replacement'})
 assert.ok(actionsFor(d,['receive_purchase']).includes('receive_purchase'))
 assert.deepEqual(initialPayload('receive_purchase',d,{},['demand','purchase_order','accepted_quantity'].map(name=>({name,default:null}))),{demand:'demand',purchase_order:'replacement',accepted_quantity:''})
 assert.ok(!actionsFor(detail('SHD Demand Supply','Draft',{purchase_order:'draft'}),['receive_purchase']).includes('receive_purchase'))
})
test('knowledge reviewer cannot publish unrelated masters; duplicate demand creation is hidden',()=>{
 const a=detail('SHD Agreement','Draft')
 assert.ok(!actionsFor(a,['activate'],['AIS Knowledge Reviewer']).includes('activate'))
 assert.ok(actionsFor(a,['activate'],['AIS Service Manager']).includes('activate'))
 assert.ok(!actionsFor(detail('SHD Demand','Open'),['create_demand']).includes('create_demand'))
 const p=detail('SHD Demand Supply','Draft',{link_kind:'Primary'})
 assert.ok(!actionsFor(p,['approve_supplementary_purchase']).length)
})
