/* Permission-scoped warehouse choices: source changes cannot reuse a previous response. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const code=fs.readFileSync('apps/smart_helpdesk/smart_helpdesk/public/js/operations.js','utf8');
const fn=code.slice(code.indexOf('  function bindMaterialPlanWarehouses('),code.indexOf('  function bindMaterialInput('));
const tick=()=>new Promise(r=>setImmediate(r));
const answer=(name='wo',extra={})=>({source:{doctype:'SHD Work Order',name,revision:2},warehouses:[{name:'allowed',title:'Kho được phép'}],complete:true,can_declare:true,...extra});
async function harness(reader){
  const values={work_order_id:'wo'};let disabled=false,notes='';
  const fields={work_order_id:{df:{},get_value:()=>values.work_order_id},requirements:{df:{fields:[{fieldname:'warehouse'}]},grid:{refresh(){},update_docfield_property(){}}},shd_plan_warehouses:{$wrapper:{html(v){notes=v;}}}};
  const dialog={get_field:k=>fields[k],get_primary_btn:()=>({prop(k,v){disabled=v;}}),$body:{on(){}}};
  const ctx={frappe:{utils:{escape_html:String},async call({args}){return {message:{data:await reader(args.work_order_id)}};}}};
  vm.runInNewContext(fn+'\nthis.bind=bindMaterialPlanWarehouses;',ctx);
  const binder=ctx.bind(dialog,{});await tick();
  return {binder,fields,values,disabled:()=>disabled,notes:()=>notes,async change(name){values.work_order_id=name;fields.work_order_id.df.onchange();await tick();}};
}
const payload=(warehouse='allowed',quantity='1')=>({work_order_id:'wo',requirements:[{item:'G25',warehouse,quantity}]});
async function main(){
  let h=await harness(async()=>answer());assert.equal(h.disabled(),false);assert.equal(h.binder.apply(payload()),true);
  assert.equal(h.binder.apply(payload('outside')),false);
  for(const qty of ['',0,-1,'150,000.000','NaN','Infinity'])assert.equal(h.binder.apply(payload('allowed',qty)),false);
  let p=payload('allowed','1,5');assert.equal(h.binder.apply(p),true);assert.equal(p.requirements[0].quantity,'1.5');
  for(const extra of [{complete:false},{can_declare:false},{warehouses:[]}]){h=await harness(async()=>answer('wo',extra));assert.equal(h.disabled(),true);assert.equal(h.binder.apply(payload()),false);}
  h=await harness(async()=>answer('other'));assert.equal(h.binder.apply(payload()),false);
  h=await harness(async()=>{throw Error('denied');});assert.equal(h.disabled(),true);
  let release;h=await harness(name=>name==='wo'?new Promise(r=>release=()=>r(answer())):Promise.resolve(answer(name,{warehouses:[]})));
  await h.change('other');release();await tick();assert.equal(h.disabled(),true);assert.equal(h.binder.apply(payload()),false);
  console.log(JSON.stringify({status:'PASS',cases:15,layer:'offline async picker and payload guards',limitations:'Not native or browser acceptance'}));
}
main().catch(e=>{console.error(e);process.exit(1);});
