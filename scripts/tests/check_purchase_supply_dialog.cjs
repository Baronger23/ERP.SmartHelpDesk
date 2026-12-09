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
  const expiryValues = [
    '2026-12-14 13:03:22.608368',
    '2026-12-14 13:03:22.6',
    '2026-12-14 13:03:22'
  ];
  for (const value of expiryValues) {
    await context.window.shd_operations.openCommand(
      {doctype:'SHD Reservation',name:'hold',expires_at:value},
      undefined,
      {
        command:'reserve',
        catalog:[{command:'reserve',arguments:[{name:'expires_at',required:true}]}]
      }
    );
    const expiry = dialogs.at(-1).options.fields[0];
    assert.equal(expiry.fieldtype,'Datetime');
    assert.equal(expiry.default,'2026-12-14 13:03:22');
  }
  const modified = '2026-12-09 13:03:22.608368';
  await context.window.shd_operations.openCommand(
    {doctype:'SHD Demand',name:'demand',expected_modified:modified},
    undefined,
    {
      command:'close_purchase_supply',
      catalog:[{command:'close_purchase_supply',arguments:args.concat({name:'expected_modified'})}]
    }
  );
  assert.equal(dialogs.at(-1).options.fields.find(f=>f.fieldname==='expected_modified').default,modified);
  console.log(JSON.stringify({status:'PASS',layer:'offline JS dialog',checks:14,
    limitation:'Dialog schema/default/lookup regression only; no real browser acceptance.'}));
}
main().catch(error=>{console.error(error);process.exitCode=1;});
