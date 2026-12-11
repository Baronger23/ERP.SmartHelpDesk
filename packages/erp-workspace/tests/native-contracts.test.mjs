import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {nativeProjection} from '@shd/contracts/staff'

// Frozen synthetic P4 DTOs, moved from archived evidence without changing values.
const fixtures=JSON.parse(readFileSync(new URL('./fixtures/native.json',import.meta.url),'utf8'))
const sample=(name,tenant='alpha')=>structuredClone(fixtures[`${tenant}-${name}`])
for(const tenant of ['alpha','beta'])test(`Native ${tenant} DTOs preserve independent contracts`,()=>{
 for(const name of ['dispatch','candidates','execution','readiness','supply','finance','knowledge','notifications','kpi'])assert.doesNotThrow(()=>nativeProjection(name,sample(name,tenant)))
})
test('Nested private files and exact monetary/stock decimals are validated',()=>{
 const execution=sample('execution');execution.visits[0].attachments[0].file_url='https://foreign.invalid/private/files/a.png'
 assert.throws(()=>nativeProjection('execution',execution))
 const finance=sample('finance');finance.charges[0].rate=125000
 assert.throws(()=>nativeProjection('finance',finance))
 const readiness=sample('readiness');readiness.items[0].shortage_qty='NaN'
 assert.throws(()=>nativeProjection('readiness',readiness))
})
test('Malformed candidate eligibility, KPI numbers and oversized projections fail closed',()=>{
 const candidates=sample('candidates');candidates.candidates[0].eligible='true'
 assert.throws(()=>nativeProjection('candidates',candidates))
 const kpi=sample('kpi');kpi.kpis.response_sla.rate=NaN
 assert.throws(()=>nativeProjection('kpi',kpi))
 const notification=sample('notifications');notification.items=Array(2001).fill({})
 assert.throws(()=>nativeProjection('notifications',notification))
})
