/* C display regressions: source time zones, unknown numbers, units, escaping.
 * This does not certify browser accessibility or SOP sanitizer behavior. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const e=v=>String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const context={window:{},frappe:{utils:{escape_html:e},boot:{time_zone:{system:'Asia/Ho_Chi_Minh'}}}};
vm.runInNewContext(fs.readFileSync(path.resolve(__dirname,'../../apps/smart_helpdesk/smart_helpdesk/public/js/c_ui.js'),'utf8'),context);
const ui=context.window.shd_c_ui;let checks=0;
function eq(a,b){assert.deepEqual(a,b);checks++;}
eq(ui.number(null),'Chưa xác định');eq(ui.number(''),'Chưa xác định');eq(ui.number('bad'),'Chưa xác định');eq(ui.number(Infinity),'Chưa xác định');
eq(ui.number('0'),'0');eq(ui.quantity('1','Cái'),'1 Cái');eq(ui.money('150000','VND'),'150.000 VND');eq(ui.money(null,'VND'),'Chưa xác định');
eq(ui.date('2026-12-11'),'11/12/2026');eq(ui.date('2026-12-11 22:20:28.353133'),'11/12/2026 22:20');
eq(ui.date('2026-12-11T17:30:43.123Z'),'12/12/2026 00:30');eq(ui.date('2026-12-12T00:30:43+07:00'),'12/12/2026 00:30');
eq(ui.date('Chưa ghi nhận'),'Chưa ghi nhận');eq(ui.date(null),'Chưa ghi nhận');
eq(ui.facts({note:'<img src=x onerror=alert(1)>'}).includes('<img'),false);eq(ui.facts({value:0}).includes('>0<'),true);
(async()=>{
  eq(await ui.getDoc('User','another-user'),null);
  eq(await ui.label('User','another-user'),'another-user');
  let itemRequests=0;
  context.frappe.call=()=>{itemRequests++;throw Error('A material label must not load the native Item form');};
  ui.primeItemReferences(['PART-1','UNKNOWN'],[{name:'PART-1',item_name:'Lọc khí',stock_uom:'Nos',valuation_rate:123}]);
  eq(await ui.label('Item','PART-1'),'Lọc khí');
  eq((await ui.getDoc('Item','PART-1')).stock_uom,'Nos');
  eq('valuation_rate' in await ui.getDoc('Item','PART-1'),false);
  eq(await ui.getDoc('Item','UNKNOWN'),null);
  eq(itemRequests,0);
  console.log(JSON.stringify({status:'PASS',checks,layer:'offline C display',limitations:'No DOM sanitizer, native permissions, browser or WCAG certification.'}));
})().catch(error=>{console.error(error);process.exitCode=1;});
