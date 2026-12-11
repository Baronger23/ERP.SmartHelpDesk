import test from 'node:test'
import assert from 'node:assert/strict'
import {decimal,date,setTimezone} from '../src/lib/format.ts'
test('decimal formatting preserves exact server strings beyond binary integer precision',()=>{
  assert.equal(decimal('125000.0'),'125.000');assert.equal(decimal('900719925474099312345.123400'),'900.719.925.474.099.312.345,1234');assert.equal(decimal('1E+30'),'1E+30');assert.equal(decimal('0.000001'),'0,000001')
})
test('dates use the tenant timezone independently of the browser timezone',()=>{
  setTimezone('Asia/Ho_Chi_Minh');const local=date('2026-12-10T00:00:00Z');assert.match(local,/07:00:00/);setTimezone('UTC');assert.match(date('2026-12-10T00:00:00Z'),/00:00:00/);assert.equal(date(null),'Chưa xác định')
})
