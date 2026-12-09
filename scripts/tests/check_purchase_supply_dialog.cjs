/* Offline dialog regression: execute the shipped UI with a small Frappe stub.
 * Does not replace browser acceptance and performs no network/database writes. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
async function main() {
  const dialogs = [], calls = [];
  const args = ['demand','expected_revision','purchase_order','reason'].map(name=>({name,required:true}));
  const context = {window:{}, document:{getElementById:()=>true}, crypto:require('node:crypto').webcrypto,
    frappe:{listview_settings:{},ui:{form:{on(){}},Dialog:class {
      constructor(options) {this.options=options;dialogs.push(this);}
      get_values() { return {}; }
      get $wrapper() { return {addClass(){}}; }
      show() {} hide() {}
    }},call:async(method)=>{calls.push(method);return {message:[{command:'close_purchase_supply',arguments:args}]};}}};
  const source = path.resolve(__dirname,'../../apps/smart_helpdesk/smart_helpdesk/public/js/operations.js');
  vm.runInNewContext(fs.readFileSync(source,'utf8'),context,{filename:source});
  await context.window.shd_operations.openCommand({doctype:'SHD Demand',name:'authorized-demand',
    revision:7,purchase_order:'authorized-po'});
  dialogs[0].options.primary_action({command:'close_purchase_supply'});
  const fields=dialogs[1].options.fields;
  const po=fields.find(f=>f.fieldname==='purchase_order');
  assert.equal(po.fieldtype,'Data');
  assert.equal(po.default,'authorized-po');
  assert.equal(po.options,undefined);
  assert.equal(po.reqd,true);
  assert.equal(fields.find(f=>f.fieldname==='demand').default,'authorized-demand');
  assert.equal(fields.find(f=>f.fieldname==='expected_revision').default,7);
  assert.deepEqual(calls,['smart_helpdesk.api.catalog']);
  console.log(JSON.stringify({status:'PASS',layer:'offline JS dialog',checks:7,
    limitation:'Dialog schema/default/lookup regression only; no real browser acceptance.'}));
}
main().catch(error=>{console.error(error);process.exitCode=1;});
