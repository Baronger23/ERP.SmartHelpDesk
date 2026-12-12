/* Async UI regression: a delayed price response must not overwrite user input. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync('apps/smart_helpdesk/smart_helpdesk/public/js/operations.js','utf8');
const fn=source.slice(source.indexOf('  function bindEstimatePrices('),source.indexOf('  function bindChargePreview('));
const tick=()=>new Promise(resolve=>setImmediate(resolve));
async function harness(reader){
  let notes='',invalidations=0,refreshes=0;
  const values={work_order_id:'wo',shd_selling_price_list:'',lines:[{item:'PART',quantity:'1',rate:''}]};
  const fields={
    work_order_id:{df:{}},shd_selling_price_list:{df:{},refresh(){},$input:{attr(){}}},
    shd_price_status:{$wrapper:{html(value){notes=value;}}},
    lines:{df:{fields:[{fieldname:'item'},{fieldname:'quantity'},{fieldname:'rate'}]},get_value:()=>values.lines,
      grid:{refresh(){refreshes++;},grid_rows:[{refresh_field(){refreshes++;}}]}}
  };
  const dialog={get_field:k=>fields[k],get_value:k=>values[k],async set_value(k,v){values[k]=v;},$body:{on(){}}};
  const context={window:{shd_c_ui:{money:(v,c)=>v+' '+c,date:v=>v}},frappe:{utils:{escape_html:v=>String(v)},async call({method,args}){
    if(method.endsWith('get_estimate_price_lists'))return {message:{data:{work_order_id:'wo',complete:false,lists:[]}}};
    return {message:{data:await reader(args)}};
  }}};
  vm.runInNewContext(fn+'\nthis.bind=bindEstimatePrices;',context);
  context.bind(dialog,()=>invalidations++);await tick();await tick();
  return {values,fields,notes:()=>notes,invalidations:()=>invalidations,refreshes:()=>refreshes,
    async change(key,value){values.lines[0][key]=value;fields.lines.df.fields.find(f=>f.fieldname===key).onchange();await tick();await tick();}};
}
const answer=(args,rate='150000',reason='FOUND')=>({...args,work_order_id:'wo',price_list:'@approved',currency:'VND',rate,reason,source:reason==='FOUND'?'approved-source':null,uom:'Cái'});
async function main(){
  let h=await harness(async args=>answer(args));assert.equal(h.values.lines[0].rate,'150000');assert.ok(h.refreshes()>0);assert.match(h.notes(),/approved-source/);
  await h.change('rate','170000');assert.equal(h.values.lines[0].rate,'170000');
  await h.change('quantity','2');assert.equal(h.values.lines[0].rate,'170000');
  h=await harness(async args=>args.quantity==='1'?answer(args):answer(args,null,'NO_APPLICABLE_PRICE'));
  await h.change('quantity','2');assert.equal(h.values.lines[0].rate,'');assert.match(h.notes(),/chưa có giá đúng điều kiện/);
  await h.change('quantity','1');assert.equal(h.values.lines[0].rate,'150000');
  let release;h=await harness(args=>new Promise(resolve=>release=()=>resolve(answer(args))));
  await h.change('rate','230000');release();await tick();assert.equal(h.values.lines[0].rate,'230000');
  h=await harness(async args=>answer(args,null,'AMBIGUOUS_PRICE'));assert.equal(h.values.lines[0].rate,'');assert.match(h.notes(),/nhiều giá cùng phù hợp/);
  h=await harness(async args=>answer(args,'0'));assert.equal(h.values.lines[0].rate,'0');
  h=await harness(async args=>({...answer(args),work_order_id:'other'}));assert.equal(h.values.lines[0].rate,'');
  console.log(JSON.stringify({status:'PASS',cases:['auto-fill-and-render','manual-price-preserved','manual-price-after-quantity-change','auto-price-invalidated-on-quantity-change','no-price-is-not-zero','return-to-valid-quantity','late-response-does-not-overwrite-manual-input','ambiguous-price','explicit-zero-price','wrong-work-order-response'],layer:'offline UI async'}));
}
main().catch(error=>{console.error(error);process.exitCode=1;});
