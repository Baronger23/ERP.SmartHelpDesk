/* Regression for contextual read-only links and command-opening feedback. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source=fs.readFileSync('apps/smart_helpdesk/smart_helpdesk/public/js/operations.js','utf8');
const context=vm.createContext({console,Error});
const start=source.indexOf('  function readableLink('),end=source.indexOf('  function readableDialog(',start);
vm.runInContext(source.slice(start,end),context);
const checks={};
function check(name,fn){fn();checks[name]=true;}
check('hidden_context_link_has_no_input_and_never_throws',()=>{
  assert.doesNotThrow(()=>context.readableLink({df:{fieldtype:'Link',options:'SHD Request',hidden:1},value:'source-id'}));
});
check('readonly_acceptance_link_has_no_input_and_never_throws',()=>{
  assert.doesNotThrow(()=>context.readableLink({df:{fieldtype:'Link',options:'SHD Work Order',read_only:1},value:'source-id'}));
});
check('section_control_is_ignored',()=>assert.doesNotThrow(()=>context.readableLink({df:{fieldtype:'Section Break'}})));
check('unsupported_native_control_is_not_modified',()=>{
  const native={df:{fieldtype:'Link',options:'Sales Invoice'},value:'INV-1'};
  context.readableLink(native);assert.equal(native.value,'INV-1');assert.equal(native.on_input,undefined);
});
check('user_title_keeps_native_search_and_original_id',()=>{
  let calls=0; const nativeSearch=()=>{};
  const user={df:{fieldtype:'Link',options:'User'},$input:{length:1},awesomplete:{},value:'owner-id',on_input:nativeSearch,set_link_title(value){assert.equal(value,'owner-id');calls++;}};
  context.readableLink(user);assert.equal(user.on_input,nativeSearch);assert.equal(user.value,'owner-id');assert.equal(user.is_title_link(),true);assert.equal(calls,1);
});
const argStart=source.indexOf('  function argumentField('),argEnd=source.indexOf('  async function openCommand(',argStart);
Object.assign(context,{frappe:{datetime:{now_datetime:()=> '2026-12-12 00:00:00'},session:{user:'current-user'}},links:{owner:'User'},selects:{},tables:{},fieldLabels:{}});
vm.runInContext(source.slice(argStart,argEnd),context);
check('wait_owner_uses_service_owner_not_document_creator',()=>{
  const field=context.argumentField({name:'owner',required:true},{doctype:'SHD Request',owner:'customer-creator',service_owner:'dispatcher'});
  assert.equal(field.default,'dispatcher');assert.equal(field.options,'User');
});
check('wait_owner_without_assignment_uses_current_operator',()=>{
  assert.equal(context.argumentField({name:'owner'},{doctype:'SHD Request',owner:'customer-creator'}).default,'current-user');
});
console.log(JSON.stringify({scope:'operations_ui_regression',success:true,checks}));
