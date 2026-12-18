/* Offline form regression. Exercises shipped command schema/defaults and menu scoping;
 * opening/closing forms must never invoke execute. Browser evidence is separate. */
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
function harness(catalog, custody, masters, docs, versionReader) {
  const dialogs=[],calls=[],fetches=[],messages=[],styles=new Set();
  const wrapper=()=>{const w={0:{addEventListener(){}},classes:new Set(),addClass(s){this.classes.add(s);return this;},modal(){return this;},one(){return this;},events:[],on(event,selector,handler){if(handler)this.events.push({event,selector,handler});return this;}};return w;};
  class Dialog {
    constructor(options){this.options=options;this.$wrapper=wrapper();this.$body=wrapper();this.fields_dict={};
      for(const df of options.fields||[])if(df.fieldname&&!['HTML','Section Break','Column Break'].includes(df.fieldtype))this.fields_dict[df.fieldname]={df,get_value:()=>df.default,$input:{attr(){}},grid:df.fieldtype==='Table'?{link:{},get_field(){return this.link;}}:undefined};
      dialogs.push(this);
    }
    async set_value(name,value){if(this.fields_dict[name])this.fields_dict[name].df.default=value;}
    get_field(name){if(name==='master_scope_status')return {$wrapper:{text(){}}};return this.fields_dict[name];}
    get_value(name){return this.fields_dict[name]?.get_value();}
    get_primary_btn(){return {prop:(key,value)=>{if(key==='disabled')this.primaryDisabled=value;}};}
    get_values(){return Object.fromEntries(Object.entries(this.fields_dict).map(([k,f])=>[k,f.get_value()]));}
    show(){this.display=true;} hide(){this.display=false;}
  }
  const escape=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
  const context={window:{},$:()=>({on(){}}),fetch:async(url,options)=>{fetches.push({url,...JSON.parse(options.body)});return {ok:true,json:async()=>({message:{doctype:'SHD Stock Review',name:'mock-review'}})};},crypto:require('node:crypto').webcrypto,document:{getElementById:id=>styles.has(id),createElement:()=>({}),head:{appendChild(node){styles.add(node.id);}}},
    is_null:v=>v===undefined||v===null||v==='',strip_html:v=>v.replace(/<[^>]*>/g,''),
    frappe:{require(){},session:{user:'manager@example.invalid'},datetime:{now_datetime:()=> '2026-12-11 12:00:00'},listview_settings:{},show_alert(){},set_route(){},msgprint:message=>messages.push(message),utils:{escape_html:escape},get_route_str:()=> 'shd-purchasing',
      db:{get_doc:async(type,name)=>{if(docs instanceof Error)throw docs;if(typeof docs==='function')return docs(type,name);return docs?.[name]||{doctype:type,name,revision:7,purchase_order:'authorized-po'};}},
      ui:{open_dialogs:[],form:{on(){}},Dialog},call:async method=>{calls.push(method);if(typeof method==='object'){if(method.method==='smart_helpdesk.supply_queries.get_supply_status')return {message:docs?.__supply};if(method.method==='smart_helpdesk.stock_queries.get_material_input_context'){if(docs?.__material instanceof Error)throw docs.__material;return {message:typeof docs?.__material==='function'?await docs.__material(method.args):docs?.__material};}if(method.method==='smart_helpdesk.stock_queries.preview_stock_count'){if(docs?.__preview instanceof Error)throw docs.__preview;return {message:typeof docs?.__preview==='function'?await docs.__preview(method.args):docs?.__preview};}if(method.method==='smart_helpdesk.stock_queries.get_stock_count_context'){if(docs?.__stock instanceof Error)throw docs.__stock;return {message:docs?.__stock};}if(method.method.startsWith('smart_helpdesk.quantity_queries.')){if(docs?.__quantity instanceof Error)throw docs.__quantity;return {message:typeof docs?.__quantity==='function'?await docs.__quantity(method.args):docs?.__quantity};}if(method.method==='smart_helpdesk.knowledge_queries.get_authoring_scopes'){if(docs?.__authoring_scopes instanceof Error)throw docs.__authoring_scopes;return {message:docs?.__authoring_scopes||{data:{complete:true,scopes:[{id:'scope1',company:'Co',customer:'Customer',site:'site',site_title:'Site named'}]}}};}if(method.method==='smart_helpdesk.purchase_queries.preview_purchase_preparation'){if(docs?.__prepare instanceof Error)throw docs.__prepare;return {message:typeof docs?.__prepare==='function'?await docs.__prepare(method.args):docs?.__prepare};}if(method.method==='smart_helpdesk.purchase_queries.get_purchase_decision'){if(docs?.__purchase instanceof Error)throw docs.__purchase;return {message:docs?.__purchase};}if(method.method==='smart_helpdesk.finance_queries.get_charge_sources'){if(docs?.__charge_sources instanceof Error)throw docs.__charge_sources;return {message:typeof docs?.__charge_sources==='function'?await docs.__charge_sources(method.args):docs?.__charge_sources};}if(method.method==='smart_helpdesk.finance_queries.preview_charge'){if(docs?.__charge_preview instanceof Error)throw docs.__charge_preview;return {message:typeof docs?.__charge_preview==='function'?await docs.__charge_preview(method.args):docs?.__charge_preview};}if(method.method==='smart_helpdesk.finance_queries.preview_estimate'){if(docs?.__estimate_preview instanceof Error)throw docs.__estimate_preview;return {message:typeof docs?.__estimate_preview==='function'?await docs.__estimate_preview(method.args):docs?.__estimate_preview};}if(method.method==='smart_helpdesk.finance_queries.get_estimate_versions'){if(versionReader)return {message:await versionReader(method.args.estimate)};const d=typeof docs==='function'?await docs('SHD Estimate',method.args.estimate):docs?.[method.args.estimate];return {message:{data:{estimates:d?[{source:{name:d.name,revision:d.revision},lines_valid:true,lines:[{item:'G25',item_name:'Gioang',quantity:'2',rate:'60000',uom:'Cai'}],approval:{is_current:true,within_time:true}}]:[]}}};}if(custody instanceof Error)throw custody;return {message:typeof custody==='function'?custody(method.args.reservation):custody};}return {message:method==='smart_helpdesk.api.master_catalog'?masters:catalog};}}};
  const source=path.resolve(__dirname,'../../apps/smart_helpdesk/smart_helpdesk/public/js/operations.js');
  const originalCall=context.frappe.call;
  context.frappe.call=async method=>{
    if(method?.method==='smart_helpdesk.workflow_assist.master_context'){
      calls.push(method);
      if(docs?.__master instanceof Error)throw docs.__master;
      return {message:typeof docs?.__master==='function'?await docs.__master(method.args):docs?.__master};
    }
    return originalCall(method);
  };
  const originalDialog=context.frappe.ui.Dialog;
  context.frappe.ui.Dialog=class extends originalDialog{
    constructor(options){super(options);Object.values(this.fields_dict).forEach(field=>field.refresh=()=>{});}
  };
  vm.runInNewContext(fs.readFileSync(source,'utf8'),context,{filename:source});
  return {api:context.window.shd_operations,dialogs,calls,fetches,messages};
}
const spec=(command,names)=>({command,arguments:names.map(name=>({name,required:true}))});
async function main(){
  const catalog=[spec('close_purchase_supply',['demand','expected_revision','purchase_order','reason']),spec('reserve',['work_order_id','item','warehouse','quantity','expires_at']),spec('receive_purchase',['demand','accepted_quantity','rejected_quantity','rejected_warehouse','purchase_order']),spec('prepare_invoice',['work_order_id','selling_price_list']),spec('review_stock_reconciliation',['reconciliation','expected_modified','binding_hash','reason','evidence_refs']),spec('prepare_stock_review',['work_order_id','reconciliation','reason','evidence_refs']),spec('abandon_draft_invoice',['invoice','expected_modified','reason']),spec('acknowledge',['request','response'])];
  let checks=0;const eq=(a,b)=>{assert.deepEqual(a,b);checks++;};
  let h=harness(catalog);
  await h.api.openCommand({doctype:'SHD Demand',name:'authorized-demand',revision:7,purchase_order:'authorized-po'},null,{domain:'purchasing'});
  const choices=h.dialogs[0].options.fields.find(f=>f.fieldname==='command').options.map(o=>o.value);
  eq(Array.from(choices),['close_purchase_supply','receive_purchase']);
  await h.dialogs[0].options.primary_action({command:'close_purchase_supply'});
  await new Promise(resolve=>setImmediate(resolve));
  let form=h.dialogs[1],fields=form.options.fields,po=fields.find(f=>f.fieldname==='purchase_order');
  eq(po.fieldtype,'Data');eq(po.default,'authorized-po');eq(po.options,undefined);eq(po.reqd,true);
  eq(fields.find(f=>f.fieldname==='demand').default,'authorized-demand');eq(fields.find(f=>f.fieldname==='expected_revision').default,7);
  eq(Object.keys(form.fields_dict).sort(),['demand','expected_revision','purchase_order','reason'].sort());
  eq(form.options.fields.filter(f=>f.fieldtype==='Section Break').every(f=>!f.collapsible),true);
  eq(form.$wrapper.classes.has('shd-c-command'),true);eq(form.options.primary_action_label,'Kết thúc phần đơn mua còn mở');
  eq(Array.from(h.calls.map(call=>typeof call==='string'?call:call.method)),['smart_helpdesk.api.catalog','smart_helpdesk.presentation.labels']);
  // A WO supplied by the workspace reaches a compatible form; unrelated source IDs do not.
  h=harness(catalog);await h.api.openCommand(null,null,{domain:'materials',work_order_id:'selected-wo'});
  eq(Array.from(h.dialogs[0].options.fields.find(f=>f.fieldname==='command').options.map(o=>o.value)),['reserve','review_stock_reconciliation','prepare_stock_review']);
  await h.dialogs[0].options.primary_action({command:'reserve'});form=h.dialogs[1];
  eq(form.options.fields.find(f=>f.fieldname==='work_order_id').default,'selected-wo');
  eq(Object.keys(form.fields_dict).sort(),['work_order_id','item','warehouse','quantity','expires_at'].sort());
  eq(form.options.fields.some(f=>f.fieldtype==='Section Break'&&f.label.includes('Nội dung')),true);
  eq(Array.from(h.calls),['smart_helpdesk.api.catalog']);
  // Explicit finance command preserves native arguments; no layout keys enter get_values.
  h=harness(catalog);await h.api.openCommand(null,null,{domain:'finance',work_order_id:'wo-finance',command:'prepare_invoice'});form=h.dialogs[0];
  eq(form.get_values(true).work_order_id,'wo-finance');eq(Object.keys(form.get_values(true)).sort(),['work_order_id','selling_price_list'].sort());
  eq(form.options.primary_action_label,'Lập hóa đơn từ nguồn đã đối soát');eq(Array.from(h.calls),['smart_helpdesk.api.catalog']);
  // Non-C operation retains its existing form rather than inheriting C styling.
  h=harness(catalog);await h.api.openCommand({doctype:'SHD Request',name:'request'},null,{command:'acknowledge'});
  eq(h.dialogs[0].$wrapper.classes.has('shd-c-command'),false);eq(Object.keys(h.dialogs[0].fields_dict).sort(),['request','response'].sort());
  // Source text is escaped in the explanatory card.
  h=harness(catalog);await h.api.openCommand({doctype:'SHD Demand',name:'<img src=x>',revision:7,purchase_order:'po'},null,{command:'receive_purchase'});
  eq(h.dialogs[0].options.fields[0].options.includes('<img src=x>'),false);
  eq(h.dialogs[0].options.fields[0].options.includes('&lt;img src=x&gt;'),true);
  h=harness(catalog,null,null,{invoice:{doctype:'Sales Invoice',name:'invoice',docstatus:0,modified:'2026-12-11 10:00:00'}});await h.api.openCommand({doctype:'Sales Invoice',name:'invoice',modified:'cached-old-time'},null,{command:'abandon_draft_invoice'});
  await new Promise(resolve=>setImmediate(resolve));
  eq(h.dialogs[0].fields_dict.expected_modified.df.default,'2026-12-11 10:00:00');
  // Only this isolated VM test invokes a mocked submit; fetch never reaches a server.
  h=harness(catalog,null,null,{__stock:{data:{work_order_id:'wo',work_order_title:'Named count',reconciliation:'count',native_modified:'now',binding_hash:'count-hash',complete:true,content_matches:true,can_prepare:true,count_maker:'keeper',lines:[{row:'row1',item:'G33',warehouse:'Stores',uom:'Cai',whole_number:true,counted_qty:'4',quantity_at_count:'5',difference_at_count:'-1',held_qty:'2'}],evidence:[]}}});await h.api.openCommand(null,null,{domain:'materials',work_order_id:'wo',command:'prepare_stock_review',stayOnPage:true});
  eq(h.dialogs[0].fields_dict.evidence_refs.df.fieldtype,'Table');
  h.dialogs[0].fields_dict.reconciliation.df.default='count';
  await h.dialogs[0].fields_dict.reconciliation.df.onchange();
  eq(JSON.parse(JSON.stringify(h.dialogs[0].fields_dict.evidence_refs.grid.link.get_query().filters)),{is_private:1,attached_to_doctype:'Stock Reconciliation',attached_to_name:'count'});
  await h.dialogs[0].options.primary_action({work_order_id:'wo',reconciliation:'count',reason:'test',evidence_refs:[{file:'private-evidence',idx:1}]});
  eq(h.fetches.length,1);eq(Array.from(h.fetches[0].payload.evidence_refs),['private-evidence']);
  eq(Object.keys(h.fetches[0].payload).sort(),['work_order_id','reconciliation','reason','evidence_refs'].sort());eq(h.messages.length,0);
  // G1: action choices and physical return quantity are separate from held stock.
  const custodyCatalog=[spec('available_stock',['item','warehouse']),spec('reserve',['quantity']),spec('consume',['reservation','visit','quantity']),spec('transfer_reserved',['reservation','target_warehouse','quantity']),spec('release_reservation',['reservation','reason']),spec('return_unused_material',['reservation','expected_revision','target_warehouse','quantity','reason'])];
  const context={reservation:'hold',revision:9,status:'Released',item:'G25',warehouse:'Van',uom:'Cái',consumable_qty:'0',whole_number:true,visits_complete:true,active_visits:[{name:'active-visit',technician:'tech',started_at:'2026-12-12 10:00:00'}],remaining_qty:'0',returnable_qty:'1',allowed:{consume:false,transfer_reserved:false,release_reservation:false,return_unused_material:true}};
  h=harness(custodyCatalog,context);
  await h.api.openCommand({doctype:'SHD Reservation',name:'hold',status:'Released',quantity:2,remaining_qty:0,revision:8});
  eq(Array.from(h.dialogs[0].options.fields.find(f=>f.fieldname==='command').options.map(o=>o.value)),['available_stock','return_unused_material']);
  await h.dialogs[0].options.primary_action({command:'return_unused_material'});form=h.dialogs[1];
  eq(form.fields_dict.quantity.df.default,'');eq(form.fields_dict.quantity.df.fieldtype,'Data');
  eq(form.fields_dict.expected_revision.df.default,9);eq(form.fields_dict.expected_revision.df.read_only,1);
  await form.options.primary_action({reservation:'hold',expected_revision:9,target_warehouse:'Stores',quantity:2,reason:'return'});
  eq(h.fetches.length,0);eq(h.messages.length,1); // Invalid quantity stops before transport.
  await form.options.primary_action({reservation:'other-hold',quantity:1});eq(h.fetches.length,0);
  h=harness(custodyCatalog,{...context,returnable_qty:'0',allowed:{}});
  await assert.rejects(h.api.openCommand({doctype:'SHD Reservation',name:'hold',quantity:2},{},{command:'return_unused_material'}),/chưa khả dụng/);checks++;
  eq(h.dialogs.length,0);eq(h.fetches.length,0);
  h=harness(custodyCatalog,{...context,status:'Held',remaining_qty:'1',returnable_qty:'2',allowed:{consume:true,transfer_reserved:true,release_reservation:true,return_unused_material:true}});
  await h.api.openCommand({doctype:'SHD Reservation',name:'hold',quantity:5},null,{command:'consume'});
  eq(h.dialogs[0].fields_dict.quantity.df.default,'');
  // Module form has no trusted limit until its source has been resolved.
  h=harness(custodyCatalog,context);await h.api.openCommand(null,null,{domain:'materials',command:'return_unused_material'});form=h.dialogs[0];
  eq(form.fields_dict.quantity.df.default,'');
  await form.options.primary_action({reservation:'hold',quantity:1});eq(h.fetches.length,0);
  await form.set_value('reservation','hold');await form.fields_dict.reservation.df.onchange();
  eq(form.fields_dict.quantity.df.default,'');eq(form.fields_dict.expected_revision.df.default,9);
  // A source-context error must not fall back to original quantity.
  h=harness(custodyCatalog,new Error('denied'));await assert.rejects(h.api.openCommand({doctype:'SHD Reservation',name:'hold',quantity:99},null,{command:'consume'}),/chưa khả dụng/);checks++;
  eq(h.dialogs.length,0);eq(h.fetches.length,0);
  h=harness(custodyCatalog,{...context,work_order_id:'other-wo'});
  await h.api.openCommand(null,null,{domain:'materials',work_order_id:'selected-wo',command:'return_unused_material'});form=h.dialogs[0];
  eq(form.fields_dict.reservation.get_query().filters.work_order,'selected-wo');
  await form.set_value('reservation','hold');await form.fields_dict.reservation.df.onchange();
  eq(form.fields_dict.quantity.df.default,'');eq(h.messages.length,1);
  await form.options.primary_action({reservation:'hold',quantity:1});eq(h.fetches.length,0);
  h=harness(custodyCatalog,context);await h.api.openCommand({doctype:'SHD Reservation',name:'hold'},null,{command:'return_unused_material'});form=h.dialogs[0];
  eq(form.primaryDisabled,true);
  for(const invalid of [0,-1,2,0.5,Infinity,NaN]) {
    await form.set_value('quantity',invalid);form.fields_dict.quantity.df.onchange();eq(form.primaryDisabled,true);
  }
  await form.set_value('quantity',1);form.fields_dict.quantity.df.onchange();eq(form.primaryDisabled,false);
  // A real active visit is required; payload cannot swap a visit from another work order.
  const activeCustody={...context,status:'Held',consumable_qty:'1',remaining_qty:'2',returnable_qty:'2',allowed:{consume:true,transfer_reserved:true,release_reservation:true,return_unused_material:true}};
  h=harness(custodyCatalog,activeCustody);await h.api.openCommand({doctype:'SHD Reservation',name:'hold'},null,{command:'consume'});await new Promise(resolve=>setImmediate(resolve));form=h.dialogs[0];eq(form.get_value('visit'),'active-visit');eq(form.primaryDisabled,true);
  for(const value of ['',0,0.5,2,3,-1]){await form.set_value('quantity',value);form.fields_dict.quantity.df.onchange();eq(form.primaryDisabled,true);await form.options.primary_action({reservation:'hold',visit:'active-visit',quantity:value});eq(h.fetches.length,0);}
  await form.set_value('quantity','1');form.fields_dict.quantity.df.onchange();eq(form.primaryDisabled,false);await form.options.primary_action({reservation:'hold',visit:'foreign-visit',quantity:'1'});eq(h.fetches.length,0);
  await form.set_value('visit','foreign-visit');form.fields_dict.visit.df.onchange();eq(form.primaryDisabled,true);
  h=harness(custodyCatalog,{...activeCustody,active_visits:[],visits_complete:false});await h.api.openCommand({doctype:'SHD Reservation',name:'hold'},null,{command:'consume'});await new Promise(resolve=>setImmediate(resolve));form=h.dialogs[0];await form.set_value('quantity',1);form.fields_dict.quantity.df.onchange();eq(form.primaryDisabled,true);
  h=harness(custodyCatalog,{...activeCustody,remaining_qty:'1',consumable_qty:'0',allowed:{...activeCustody.allowed,consume:false}});await assert.rejects(h.api.openCommand({doctype:'SHD Reservation',name:'hold'},null,{command:'consume'}),/chưa khả dụng/);checks++;eq(h.dialogs.length,0);eq(h.fetches.length,0);
  // C module source starts locked; native read supplies audit fields and scope.
  const auditCatalog=[spec('decide_estimate',['estimate','binding_hash','approve','reason']),spec('update_demand_eta',['demand','expected_revision','eta','reason'])];
  const quote={doctype:'SHD Estimate',name:'quote',work_order:'wo',status:'Awaiting approval',binding_hash:'live-hash',revision:4,expires_at:'2026-12-18 12:00:00'};
  h=harness(auditCatalog,null,null,{quote});await h.api.openCommand(null,null,{domain:'finance',work_order_id:'wo',command:'decide_estimate'});form=h.dialogs[0];
  eq(form.primaryDisabled,true);eq(form.fields_dict.binding_hash.df.read_only,1);
  eq(form.fields_dict.estimate.get_query().filters.work_order,'wo');
  await form.options.primary_action({estimate:'quote',binding_hash:'forged'});eq(h.fetches.length,0);
  await form.set_value('estimate','quote');await form.fields_dict.estimate.df.onchange();
  eq(form.primaryDisabled,false);eq(form.get_value('binding_hash'),'live-hash');
  await form.options.primary_action({estimate:'other',binding_hash:'live-hash'});eq(h.fetches.length,0);
  await form.set_value('estimate','');await form.fields_dict.estimate.df.onchange();eq(form.primaryDisabled,true);eq(form.get_value('binding_hash'),'');
  h=harness(auditCatalog,null,null,{quote:{...quote,work_order:'other'}});await h.api.openCommand(null,null,{domain:'finance',work_order_id:'wo',command:'decide_estimate'});form=h.dialogs[0];await form.set_value('estimate','quote');await form.fields_dict.estimate.df.onchange();eq(form.primaryDisabled,true);
  h=harness(auditCatalog,null,null,new Error('denied'));await h.api.openCommand(null,null,{domain:'finance',command:'decide_estimate'});form=h.dialogs[0];await form.set_value('estimate','quote');await form.fields_dict.estimate.df.onchange();eq(form.primaryDisabled,true);eq(form.get_value('binding_hash'),'');
  const demand={doctype:'SHD Demand',name:'demand',work_order:'wo',status:'Ordered',revision:12};
  h=harness(auditCatalog,null,null,{demand});await h.api.openCommand(null,null,{domain:'purchasing',work_order_id:'wo',command:'update_demand_eta'});form=h.dialogs[0];await form.set_value('demand','demand');await form.fields_dict.demand.df.onchange();eq(form.get_value('expected_revision'),12);eq(form.fields_dict.expected_revision.df.read_only,1);eq(form.primaryDisabled,false);
  h=harness(auditCatalog,null,null,{demand:{...demand,status:'Fulfilled'}});await h.api.openCommand(null,null,{domain:'purchasing',command:'update_demand_eta'});form=h.dialogs[0];await form.set_value('demand','demand');await form.fields_dict.demand.df.onchange();eq(form.primaryDisabled,true);
  eq(h.api.estimateDestination('wo',['AIS Customer Portal'],'customer').url,'/shd_portal');
  eq(h.api.estimateDestination('wo',['AIS Billing Accountant'],'accountant').url,'/desk/shd-finance?work_order_id=wo');
  eq(h.api.estimateDestination('wo',['AIS Dispatcher'],'dispatcher').url,'/desk/shd-estimate');
  eq(h.api.estimateDestination('wo',[],'Administrator').label,'Về chi phí và công nợ');
  eq(h.api.estimateDestination('wo',['AIS Customer Portal','AIS Service Manager'],'manager').url,'/desk/shd-finance?work_order_id=wo');
  // Decision cannot use metadata from a different snapshot or an unreadable response.
  for(const versionReader of [async()=>({data:{estimates:[]}}),async()=>({data:{estimates:[{source:{name:'quote',revision:99},lines_valid:true,approval:{is_current:true,within_time:true}}]}}),async()=>{throw new Error('denied');}]) {
    h=harness(auditCatalog,null,null,{quote},versionReader);await h.api.openCommand(null,null,{domain:'finance',work_order_id:'wo',command:'decide_estimate'});form=h.dialogs[0];await form.set_value('estimate','quote');await form.fields_dict.estimate.df.onchange();eq(form.primaryDisabled,true);eq(form.get_value('binding_hash'),'');
  }
  h=harness(auditCatalog,null,null,{quote});await h.api.openCommand(quote);eq(h.dialogs[0].fields_dict.command.df.default,'decide_estimate');
  h=harness([spec('acknowledge',['request','response'])]);await h.api.openCommand({doctype:'SHD Request',name:'request'});eq(h.dialogs[0].fields_dict.command.df.default,undefined);
  // Receive form uses an open, matching PO from the source DTO, never a closed primary.
  const rd={doctype:'SHD Demand',name:'rd',revision:8,work_order:'wo',company:'C',item:'G30',warehouse:'Stores',status:'Ordered',purchase_order:'CLOSED'};
  const supply={data:{demands:[{source:{name:'rd',revision:8},item:'G30',warehouse:'Stores',uom:'Cai',receiving_warehouses:['Reject'],supply_breakdown:{complete:true,items:[{purchase_order_id:'CLOSED',native_docstatus:1,native_status:'Closed',open_qty:'2',receive_supported:false},{purchase_order_id:'OPEN',native_docstatus:1,native_status:'To Receive and Bill',open_qty:'2',receive_supported:true}]}}]}};
  h=harness(catalog,null,null,{rd,__supply:supply});await h.api.openCommand(rd,null,{command:'receive_purchase',domain:'purchasing'});await new Promise(resolve=>setImmediate(resolve));form=h.dialogs[0];
  eq(form.get_value('purchase_order'),'OPEN');eq(form.fields_dict.purchase_order.df.fieldtype,'Select');eq(form.fields_dict.purchase_order.df.options.length,2);eq(form.get_value('accepted_quantity'),0);eq(form.primaryDisabled,true);
  await form.set_value('accepted_quantity',3);form.fields_dict.accepted_quantity.df.onchange();eq(form.primaryDisabled,true);
  await form.set_value('accepted_quantity',1);await form.set_value('rejected_quantity',1);form.fields_dict.rejected_quantity.df.onchange();eq(form.primaryDisabled,true);
  await form.set_value('rejected_warehouse','Stores');form.fields_dict.rejected_warehouse.df.onchange();eq(form.primaryDisabled,true);
  await form.set_value('rejected_warehouse','Reject');form.fields_dict.rejected_warehouse.df.onchange();eq(form.primaryDisabled,false);eq(form.fields_dict.rejected_warehouse.get_query().filters.company,'C');
  await form.options.primary_action({demand:'rd',purchase_order:'OPEN',accepted_quantity:2,rejected_quantity:1,rejected_warehouse:'Reject'});eq(h.fetches.length,0);
  await form.options.primary_action({demand:'rd',purchase_order:'CLOSED',accepted_quantity:1,rejected_quantity:0});eq(h.fetches.length,0);
  eq(h.api.validReceiptQuantities('0.1','0.2','0.3'),true);eq(h.api.validReceiptQuantities('0.1','0.200000001','0.3'),false);eq(h.api.validReceiptQuantities(0,0,2),false);eq(h.api.validReceiptQuantities(-1,1,2),false);eq(h.api.validReceiptQuantities(Infinity,0,2),false);eq(h.api.validReceiptQuantities('1e-6','2e-6','0.000003'),true);
  // Purchase approval is locked unless full content and its binding match this source.
  const purchaseDoc={doctype:'SHD Demand',name:'pd',revision:6,work_order:'wo',status:'Open',purchase_order:'PO',details:{purchase_binding_hash:'bound'}};
  const purchaseData={source:{doctype:'SHD Demand',name:'pd',revision:6},work_order_id:'wo',binding_hash:'bound',content_matches:true,complete:true,can_approve:true,blockers:[],purchase_order:'PO',supplier:'SUP',supplier_name:'Supplier',prepared_by:'maker',currency:'VND',net_total:'80000',grand_total:'80000',taxes:[],items:[{item:'G31',item_name:'Gioang G31',qty:'2',uom:'Cai',rate:'40000',amount:'80000',warehouse:'Stores',schedule_date:'2026-12-13'}]};
  const approvalCatalog=[spec('approve_purchase_order',['demand','binding_hash','reason']),spec('approve_supplementary_purchase',['supply','expected_revision','binding_hash','reason'])];
  const flush=()=>new Promise(resolve=>setImmediate(resolve));
  for(const [patch,enabled] of [[{},true],[{content_matches:false},false],[{complete:false},false],[{binding_hash:'different'},false],[{source:{doctype:'SHD Demand',name:'pd',revision:7}},false],[{work_order_id:'other'},false],[{can_approve:false,blockers:['MAKER_CANNOT_APPROVE']},false],[{can_approve:false,blockers:['DEMAND_CHANGED']},false]]) {
    h=harness(approvalCatalog,null,null,{pd:purchaseDoc,__purchase:{data:{...purchaseData,...patch}}});
    await h.api.openCommand(purchaseDoc,null,{command:'approve_purchase_order'});await flush();form=h.dialogs[0];eq(form.primaryDisabled,!enabled);
    if(!enabled){await form.options.primary_action({demand:'pd',binding_hash:'bound',reason:'test'});eq(h.fetches.length,0);}
  }
  for(const answer of [undefined,new Error('denied')]) {
    h=harness(approvalCatalog,null,null,{pd:purchaseDoc,__purchase:answer});await h.api.openCommand(purchaseDoc,null,{command:'approve_purchase_order'});await flush();eq(h.dialogs[0].primaryDisabled,true);
  }
  const supplementary={doctype:'SHD Demand Supply',name:'sd',revision:3,status:'Draft',work_order:'wo',link_kind:'Supplement',purchase_order:'PO',binding_hash:'bound',prepared_by:'maker'};
  h=harness(approvalCatalog,null,null,{sd:supplementary,__purchase:{data:{...purchaseData,source:{doctype:'SHD Demand Supply',name:'sd',revision:3}}}});await h.api.openCommand(supplementary,null,{command:'approve_supplementary_purchase'});await flush();form=h.dialogs[0];eq(form.primaryDisabled,false);eq(form.get_value('expected_revision'),3);
  await form.set_value('supply','');await form.fields_dict.supply.df.onchange();eq(form.primaryDisabled,true);eq(form.get_value('binding_hash'),'');
  // Allocation source must be an unassigned hold; exact positive/whole range enforced before transport.
  const quantityCatalog=[spec('allocate_demand_supply',['demand','expected_revision','reservation','quantity','reason']),spec('return_rejected_purchase',['purchase_receipt','quantity','reason'])];
  const allocationData={source:{doctype:'SHD Demand',name:'qd',revision:4},work_order_id:'wo',work_order_title:'Named work',item:'G32',item_name:'Gioang32',uom:'Cai',whole_number:true,complete:true,remaining_qty:'3',options:[{reservation:'free-hold',warehouse:'Stores',remaining_qty:'1',max_quantity:'1'}]};
  h=harness(quantityCatalog,null,null,{__quantity:{data:allocationData}});await h.api.openCommand({doctype:'SHD Demand',name:'qd',work_order:'wo',status:'Open'},null,{command:'allocate_demand_supply'});await flush();form=h.dialogs[0];eq(form.get_value('reservation'),'free-hold');eq(form.get_value('expected_revision'),4);eq(form.get_value('quantity'),0);eq(form.primaryDisabled,true);
  for(const value of [0,-1,2,0.5,Infinity]){await form.set_value('quantity',value);form.fields_dict.quantity.df.onchange();eq(form.primaryDisabled,true);await form.options.primary_action({demand:'qd',reservation:'free-hold',quantity:value});eq(h.fetches.length,0);}
  await form.set_value('quantity',1);form.fields_dict.quantity.df.onchange();eq(form.primaryDisabled,false);
  await form.options.primary_action({demand:'qd',reservation:'already-assigned',quantity:1});eq(h.fetches.length,0);
  await form.set_value('demand','');await form.fields_dict.demand.df.onchange();eq(form.primaryDisabled,true);eq(form.get_value('expected_revision'),'');
  for(const data of [{...allocationData,complete:false},{...allocationData,work_order_id:'other'},{...allocationData,source:{...allocationData.source,revision:null}},{...allocationData,options:[]}]) {
    h=harness(quantityCatalog,null,null,{__quantity:{data}});await h.api.openCommand({doctype:'SHD Demand',name:'qd',work_order:'wo',status:'Open'},null,{command:'allocate_demand_supply'});await flush();eq(h.dialogs[0].primaryDisabled,true);
  }
  const returnData={work_order_id:'wo',work_order_title:'Named work',complete:true,options:[{purchase_receipt:'PR',item:'G32',item_name:'Gioang32',warehouse:'Reject',uom:'Cai',stock_uom:'Cai',whole_number:true,max_quantity:'3',original_rejected_qty:'3',returned_qty:'0',remaining_rejected_qty:'3',physical_stock_qty:'3',conversion_factor:'1'}]};
  h=harness(quantityCatalog,null,null,{__quantity:{data:returnData}});await h.api.openCommand(null,null,{domain:'purchasing',work_order_id:'wo',command:'return_rejected_purchase'});await flush();form=h.dialogs[0];eq(form.get_value('purchase_receipt'),'PR');eq(form.primaryDisabled,true);
  for(const value of [4,0,-1,0.5]){await form.set_value('quantity',value);form.fields_dict.quantity.df.onchange();eq(form.primaryDisabled,true);await form.options.primary_action({purchase_receipt:'PR',quantity:value});eq(h.fetches.length,0);}
  await form.set_value('quantity',1);form.fields_dict.quantity.df.onchange();eq(form.primaryDisabled,false);await form.options.primary_action({purchase_receipt:'wrong-PR',quantity:1});eq(h.fetches.length,0);
  h=harness(quantityCatalog,null,null,{__quantity:new Error('denied')});await h.api.openCommand(null,null,{domain:'purchasing',work_order_id:'wo',command:'return_rejected_purchase'});await flush();eq(h.dialogs[0].primaryDisabled,true);
  // Stock manager command really takes reconciliation, not a nonexistent review argument.
  const stockCatalog=[spec('review_stock_reconciliation',['reconciliation','expected_modified','binding_hash','reason','evidence_refs']),spec('revise_stock_review',['review','expected_revision','expected_modified','quantities','reason','evidence_refs'])];
  const stockData={work_order_id:'wo',work_order_title:'Named count',reconciliation:'count',native_modified:'live-native-time',binding_hash:'count-hash',content_matches:true,complete:true,review_source:{doctype:'SHD Stock Review',name:'review',revision:2},review_status:'Pending',can_recount:true,can_approve:true,approval_blockers:[],count_maker:'keeper',evidence:[{name:'private-file',file_name:'Count.txt',is_private:true}],lines:[{row:'row1',item:'G33',item_name:'Gioang',warehouse:'Stores',uom:'Cai',whole_number:true,counted_qty:'4',quantity_at_count:'5',difference_at_count:'-1',held_qty:'2'}]};
  h=harness(stockCatalog,null,null,{__stock:{data:stockData}});await h.api.openCommand({doctype:'SHD Stock Review',name:'review',status:'Pending',work_order:'wo',reconciliation:'count'},null,{command:'review_stock_reconciliation'});await flush();form=h.dialogs[0];eq(form.primaryDisabled,false);eq(form.get_value('reconciliation'),'count');eq(form.get_value('expected_modified'),'live-native-time');eq(form.get_value('binding_hash'),'count-hash');eq(form.fields_dict.evidence_refs.df.read_only,1);eq(form.fields_dict.evidence_refs.df.cannot_add_rows,1);eq(form.fields_dict.evidence_refs.df.cannot_delete_rows,1);eq(form.fields_dict.evidence_refs.df.fields.every(f=>f.read_only===1),true);
  await form.options.primary_action({reconciliation:'other-count',reason:'test'});eq(h.fetches.length,0);
  for(const data of [{...stockData,can_approve:false,approval_blockers:['MAKER_CANNOT_APPROVE']},{...stockData,can_approve:false,approval_blockers:['COUNT_BELOW_HOLDS']},{...stockData,complete:false},{...stockData,work_order_id:'other'},{...stockData,review_source:null}]){
    h=harness(stockCatalog,null,null,{__stock:{data}});await h.api.openCommand({doctype:'SHD Stock Review',name:'review',status:'Pending',work_order:'wo',reconciliation:'count'},null,{command:'review_stock_reconciliation'});await flush();eq(h.dialogs[0].primaryDisabled,true);
  }
  h=harness(stockCatalog,null,null,{__stock:{data:stockData}});await h.api.openCommand({doctype:'SHD Stock Review',name:'review',status:'Pending',work_order:'wo',reconciliation:'count'},null,{command:'revise_stock_review'});await flush();form=h.dialogs[0];eq(form.primaryDisabled,true);eq(form.get_value('expected_revision'),2);eq(form.fields_dict.quantities.df.fields.find(f=>f.fieldname==='row').read_only,1);eq(form.fields_dict.expected_revision.df.read_only,1);eq(form.fields_dict.expected_modified.df.read_only,1);eq(form.fields_dict.quantities.df.cannot_add_rows,1);eq(form.fields_dict.quantities.df.cannot_delete_rows,1);
  for(const rows of [[],[{row:'row1',quantity:''}],[{row:'other',quantity:3}],[{row:'row1',quantity:-1}],[{row:'row1',quantity:0.5}],[{row:'row1',quantity:Infinity}]]){
    await form.set_value('quantities',rows);form.fields_dict.quantities.df.onchange();eq(form.primaryDisabled,true);await form.options.primary_action({review:'review',quantities:rows,evidence_refs:[{file:'private-file'}]});eq(h.fetches.length,0);
  }
  await form.set_value('quantities',[{row:'row1',quantity:0}]);form.fields_dict.quantities.df.onchange();eq(form.primaryDisabled,false);await form.options.primary_action({review:'review',quantities:[{row:'row1',quantity:0}],evidence_refs:[]});eq(h.fetches.length,0);
  await form.set_value('review','');await form.fields_dict.review.df.onchange();eq(form.primaryDisabled,true);eq(form.get_value('expected_revision'),'');
  // Count creation uses explicit preview, preserves blank vs0 and seals the exact entered rows.
  const countCatalog=[spec('create_stock_count',['work_order_id','counts','reason'])];
  const countReply=async args=>({data:{source:{doctype:'SHD Work Order',name:args.work_order_id,revision:1},work_order_title:'Named count',can_create_draft:args.counts.every(r=>r.quantity!==''&&Number(r.quantity)>=0&&Number.isInteger(Number(r.quantity))),lines:args.counts.map((r,i)=>({row_index:i,item:r.item,item_name:'Gioang',warehouse:r.warehouse,uom:'Cai',actual_qty:'5',held_qty:'2',counted_qty:r.quantity===''?null:r.quantity,difference:r.quantity===''?null:String(Number(r.quantity)-5),below_holds:r.quantity!==''&&Number(r.quantity)<2,problems:r.quantity===''?['UNCOUNTED']:Number(r.quantity)<0?['NEGATIVE_COUNT']:!Number.isInteger(Number(r.quantity))?['WHOLE_NUMBER_REQUIRED']:[]}))}});
  h=harness(countCatalog,null,null,{__preview:countReply});await h.api.openCommand(null,null,{domain:'materials',work_order_id:'wo',command:'create_stock_count'});form=h.dialogs[0];eq(form.primaryDisabled,true);eq(form.fields_dict.counts.df.fields.find(f=>f.fieldname==='quantity').fieldtype,'Data');
  const preview=form.$body.events.find(e=>e.selector==='.shd-count-preview').handler;
  for(const quantity of ['',-1,0.5]){await form.set_value('counts',[{item:'G34',warehouse:'Stores',quantity}]);await preview();eq(form.primaryDisabled,true);await form.options.primary_action({work_order_id:'wo',counts:[{item:'G34',warehouse:'Stores',quantity}],reason:'test'});eq(h.fetches.length,0);}
  await form.set_value('counts',[{item:'G34',warehouse:'Stores',quantity:0}]);await preview();eq(form.primaryDisabled,false);
  await form.set_value('counts',[{item:'G34',warehouse:'Stores',quantity:4}]);form.fields_dict.counts.df.onchange();eq(form.primaryDisabled,true);await preview();eq(form.primaryDisabled,false);
  await form.options.primary_action({work_order_id:'wo',counts:[{item:'G34',warehouse:'Other',quantity:4}],reason:'test'});eq(h.fetches.length,0);
  await form.set_value('counts',[{item:'G34',warehouse:'Stores',quantity:3}]);await form.options.primary_action({work_order_id:'wo',counts:[{item:'G34',warehouse:'Stores',quantity:3}],reason:'test'});eq(h.fetches.length,0);
  h=harness(countCatalog,null,null,{__preview:new Error('denied')});await h.api.openCommand(null,null,{domain:'materials',work_order_id:'wo',command:'create_stock_count'});form=h.dialogs[0];await form.set_value('counts',[{item:'G34',warehouse:'Stores',quantity:4}]);await form.$body.events.find(e=>e.selector==='.shd-count-preview').handler();eq(form.primaryDisabled,true);
  // Material input reads the exact source before quantity can be sent; no ledger writes from preview.
  const materialCatalog=[spec('reserve',['work_order_id','item','warehouse','quantity','expires_at']),spec('create_demand',['work_order_id','item','warehouse','quantity','needed_at'])];
  const materialData={source:{doctype:'SHD Work Order',name:'wo',revision:1},mode:'reserve',item:'G35',item_name:'Gioang',warehouse:'Stores',uom:'Cai',whole_number:true,actual_qty:'5',held_qty:'2',available_qty:'3',max_quantity:'3',eligible:true,problems:[]};
  for(const command of ['reserve','create_demand']){
    h=harness(materialCatalog,null,null,{__material:async args=>({data:{...materialData,mode:args.mode,max_quantity:args.mode==='reserve'?'3':null}})});await h.api.openCommand(null,null,{domain:command==='reserve'?'materials':'purchasing',work_order_id:'wo',command});form=h.dialogs[0];eq(form.primaryDisabled,true);eq(form.fields_dict.quantity.df.default,'');if(command==='reserve')eq(form.fields_dict.expires_at.df.default,'');
    await form.set_value('item','G35');await form.set_value('warehouse','Stores');const load=form.$body.events.find(e=>e.selector==='.shd-material-input').handler;await load();eq(form.primaryDisabled,true);
    for(const quantity of ['',0,-1,0.5,Infinity]){await form.set_value('quantity',quantity);form.fields_dict.quantity.df.onchange();eq(form.primaryDisabled,true);await form.options.primary_action({work_order_id:'wo',item:'G35',warehouse:'Stores',quantity});eq(h.fetches.length,0);}
    await form.set_value('quantity',command==='reserve'?4:5);form.fields_dict.quantity.df.onchange();eq(form.primaryDisabled,command==='reserve');
    await form.set_value('quantity',1);form.fields_dict.quantity.df.onchange();eq(form.primaryDisabled,false);await form.options.primary_action({work_order_id:'wo',item:'G35',warehouse:'Other',quantity:1});eq(h.fetches.length,0);
    await form.set_value('warehouse','Other');form.fields_dict.warehouse.df.onchange();eq(form.primaryDisabled,true);
  }
  for(const data of [{...materialData,eligible:false,problems:['QUARANTINED_WAREHOUSE']},{...materialData,source:{name:'other'}},{...materialData,item:'other'},{...materialData,mode:'create_demand'}]){
    h=harness(materialCatalog,null,null,{__material:{data}});await h.api.openCommand(null,null,{domain:'materials',work_order_id:'wo',command:'reserve'});form=h.dialogs[0];await form.set_value('item','G35');await form.set_value('warehouse','Stores');await form.set_value('quantity',1);await form.$body.events.find(e=>e.selector==='.shd-material-input').handler();eq(form.primaryDisabled,true);
  }
  h=harness(materialCatalog,null,null,{__material:new Error('denied')});await h.api.openCommand(null,null,{domain:'materials',work_order_id:'wo',command:'reserve'});form=h.dialogs[0];await form.set_value('item','G35');await form.set_value('warehouse','Stores');await form.$body.events.find(e=>e.selector==='.shd-material-input').handler();eq(form.primaryDisabled,true);
  // Estimate composer must preview exact rows, quantity/rate and expiry before posting.
  const estimateCatalog=[spec('propose_estimate',['work_order_id','lines','currency','expires_at','expected_revision'])];
  const estimateReply=async args=>({data:{source:{doctype:'SHD Work Order',name:args.work_order_id,revision:12},work_order_title:'Named estimate',currency:'VND',expires_at:args.expires_at||null,current_estimate:null,total:'150000',lines:args.lines.map((r,i)=>({row_index:i,item:r.item,item_name:'Gioang',uom:'Cai',quantity:r.quantity===''?null:r.quantity,rate:r.rate===''?null:r.rate,amount:'150000',problems:r.quantity===''||Number(r.quantity)<=0?['QUANTITY_POSITIVE_REQUIRED']:r.rate===''||Number(r.rate)<0?['RATE_NONNEGATIVE_REQUIRED']:[]})),problems:args.expires_at?[]:['EXPIRY_REQUIRED'],can_propose:Boolean(args.expires_at&&args.lines.every(r=>r.quantity!==''&&Number(r.quantity)>0&&r.rate!==''&&Number(r.rate)>=0))}});
  h=harness(estimateCatalog,null,null,{__estimate_preview:estimateReply});await h.api.openCommand(null,null,{domain:'finance',work_order_id:'wo',command:'propose_estimate'});form=h.dialogs[0];eq(form.primaryDisabled,true);eq(form.get_value('currency'),'VND');eq(form.fields_dict.currency.df.read_only,1);eq(form.get_value('expires_at'),'');eq(form.fields_dict.expected_revision.df.read_only,1);
  const showQuote=form.$body.events.find(e=>e.selector==='.shd-estimate-preview').handler;
  for(const [quantity,rate,expiry] of [['','150000','2026-12-14 18:00:00'],['0','150000','2026-12-14 18:00:00'],['1','','2026-12-14 18:00:00'],['1','-1','2026-12-14 18:00:00'],['1','150000','']]){
    await form.set_value('lines',[{item:'G37',quantity,rate}]);await form.set_value('expires_at',expiry);await showQuote();eq(form.primaryDisabled,true);await form.options.primary_action({work_order_id:'wo',lines:[{item:'G37',quantity,rate}],currency:'VND',expires_at:expiry,expected_revision:''});eq(h.fetches.length,0);
  }
  await form.set_value('lines',[{item:'G37',quantity:'1',rate:'150000'}]);await form.set_value('expires_at','2026-12-14 18:00:00');await showQuote();eq(form.primaryDisabled,false);eq(form.get_value('expected_revision'),12);
  await form.options.primary_action({work_order_id:'wo',lines:[{item:'G37',quantity:'2',rate:'150000'}],currency:'VND',expires_at:'2026-12-14 18:00:00',expected_revision:12});eq(h.fetches.length,0);
  await form.options.primary_action({work_order_id:'wo',lines:[{item:'G37',quantity:'1',rate:'150000',idx:1}],currency:'VND',expires_at:'2026-12-14 18:00:00',expected_revision:''});eq(h.fetches.length,1);eq(h.fetches[0].payload.expected_revision,12);eq(JSON.parse(JSON.stringify(h.fetches[0].payload.lines)),[{item:'G37',quantity:'1',rate:'150000'}]);
  await form.set_value('expires_at','2026-12-15 18:00:00');form.fields_dict.expires_at.df.onchange();eq(form.primaryDisabled,true);
  for(const response of [new Error('denied'),{data:{source:{doctype:'SHD Work Order',name:'other',revision:12},lines:[],currency:'VND',can_propose:true}}]){
    h=harness(estimateCatalog,null,null,{__estimate_preview:response});await h.api.openCommand(null,null,{domain:'finance',work_order_id:'wo',command:'propose_estimate'});form=h.dialogs[0];await form.set_value('lines',[{item:'G37',quantity:1,rate:150000}]);await form.set_value('expires_at','2026-12-14 18:00:00');await form.$body.events.find(e=>e.selector==='.shd-estimate-preview').handler();eq(form.primaryDisabled,true);
  }
  // Charge selection is scoped to a work order; policy and confirmed labor basis are explicit.
  const prepCatalog=[spec('prepare_purchase_order',['demand','supplier','rate','delivery_date','expected_revision']),spec('prepare_supplementary_purchase',['demand','supplier','rate','delivery_date','expected_revision','reason'])];
  const prepDoc={doctype:'SHD Demand',name:'demand',work_order:'wo',status:'Open',revision:7,material_request:'mr',purchase_order:null};
  const prepReply=async a=>({data:{source:{doctype:'SHD Demand',name:a.demand,revision:7},work_order_id:'wo',work_order_title:'Named work',mode:a.mode,item:'G40',item_name:'Named gasket',uom:'Cai',warehouse:'Stores',demand_quantity:'5',allocated_quantity:'1',open_supply:'0',remaining_purchase_qty:'4',order_quantity:'4',material_request:'mr',supplier:a.supplier||null,supplier_name:'Supplier named',rate:a.rate||null,delivery_date:a.delivery_date,currency:'INR',currency_basis:'native-draft-default-estimate',goods_value_unrounded:a.rate?String(Number(a.rate)*4):null,tax_policy:'not-included-preview',can_prepare:!!(a.supplier&&a.rate!==''&&Number(a.rate)>=0&&a.delivery_date&&(a.mode==='Primary'||a.reason)),problems:['RATE_REQUIRED']}});
  for(const command of ['prepare_purchase_order','prepare_supplementary_purchase']){
    h=harness(prepCatalog,null,null,{demand:prepDoc,__prepare:prepReply});await h.api.openCommand(prepDoc,null,{domain:'purchasing',work_order_id:'wo',command});await new Promise(resolve=>setImmediate(resolve));form=h.dialogs[0];eq(form.primaryDisabled,true);eq(form.get_value('rate'),'');eq(form.get_value('delivery_date'),'');eq(form.fields_dict.expected_revision.df.read_only,1);
    const show=form.$body.events.find(e=>e.selector==='.shd-purchase-prepare').handler;await show();eq(form.primaryDisabled,true);
    await form.set_value('supplier','supplier');await form.set_value('rate','400');await form.set_value('delivery_date','2026-12-14');if(command==='prepare_supplementary_purchase')await form.set_value('reason','Supplier old source closed');await show();eq(form.primaryDisabled,false);form.fields_dict.rate.df.onchange();eq(form.primaryDisabled,false);
    const args={demand:'demand',supplier:'supplier',rate:'400',delivery_date:'2026-12-14',expected_revision:7,...(command==='prepare_supplementary_purchase'?{reason:'Supplier old source closed'}:{})};
    await form.options.primary_action({...args,rate:'401'});eq(h.fetches.length,0);await form.options.primary_action(args);eq(h.fetches.length,1);eq(h.fetches[0].payload.expected_revision,7);eq(h.fetches[0].payload.rate,'400');
    await form.set_value('rate','401');form.fields_dict.rate.df.onchange();eq(form.primaryDisabled,true);
  }
  for(const answer of [new Error('denied'),{data:{source:{doctype:'SHD Demand',name:'other',revision:7}}},async a=>{const x=await prepReply(a);x.data.source.revision=8;return x;}]){
    h=harness(prepCatalog,null,null,{demand:prepDoc,__prepare:answer});await h.api.openCommand(prepDoc,null,{domain:'purchasing',work_order_id:'wo',command:'prepare_purchase_order'});await new Promise(resolve=>setImmediate(resolve));form=h.dialogs[0];await form.set_value('supplier','supplier');await form.set_value('rate','400');await form.set_value('delivery_date','2026-12-14');await form.$body.events.find(e=>e.selector==='.shd-purchase-prepare').handler();eq(form.primaryDisabled,true);
  }
  const chargeCatalog=[spec('reconcile_charge',['source_type','source_name','item','rate','billing_policy','labor_cost_rate','reason'])];
  const chargeSources=async args=>({data:{work_order_id:args.work_order_id,work_order_title:'Named work',source_type:args.source_type,complete:true,sources:[{source:{doctype:args.source_type==='Time'?'SHD Time Log':'SHD Material Use',name:args.source_type==='Time'?'time1':'use1',revision:1},label:args.source_type==='Time'?'Confirmed hours':'Gioang',quantity:args.source_type==='Time'?'0.05':'1',uom:args.source_type==='Time'?'gio':'Cai',created_at:'2026-12-12 10:00:00'}]}});
  const chargeReply=async args=>({data:{work_order:{doctype:'SHD Work Order',name:args.work_order_id,revision:4},work_order_title:'Named work',source:{doctype:args.source_type==='Time'?'SHD Time Log':'SHD Material Use',name:args.source_name,revision:1},source_type:args.source_type,item:args.source_type==='Time'?args.item:'G37',item_name:'Named item',uom:args.source_type==='Time'?'gio':'Cai',quantity:args.source_type==='Time'?'0.05':'1',actual_hours:args.source_type==='Time'?'0.1':null,currency:'VND',cost:args.source_type==='Time'?'10000':'100000',recommended_rate:args.source_type==='Time'?'300000':'150000',fee_value_unrounded:args.source_type==='Time'?'15000':'150000',billing_policy:args.billing_policy,policies:[{value:'Billable',allowed:true,problems:[]},{value:'Warranty',allowed:false,problems:['NOT_INCLUDED_IN_ENTITLEMENT']},{value:'Goodwill',allowed:false,problems:['MANAGER_REQUIRED']}],estimate:{name:'quote'},approved_quantity:'1',already_billable_quantity:'0',can_reconcile:args.billing_policy==='Billable'&&(args.source_type==='Material'||(args.item==='LABOR'&&Number(args.labor_cost_rate)>=0&&args.labor_cost_rate!==''&&Boolean(args.reason))),problems:args.billing_policy==='Billable'?[]:['NOT_INCLUDED_IN_ENTITLEMENT'],existing_charge:null}});
  for(const type of ['Material','Time']){
    h=harness(chargeCatalog,null,null,{__charge_sources:chargeSources,__charge_preview:chargeReply});await h.api.openCommand(null,null,{domain:'finance',work_order_id:'wo',command:'reconcile_charge'});await new Promise(resolve=>setImmediate(resolve));form=h.dialogs[0];eq(form.primaryDisabled,true);eq(form.fields_dict.item.df.read_only,1);eq(form.fields_dict.rate.df.read_only,1);eq(form.get_value('billing_policy'),'');
    if(type==='Time'){await form.set_value('source_type','Time');await form.fields_dict.source_type.df.onchange();}
    eq(form.get_value('source_name'),type==='Time'?'time1':'use1');await form.set_value('billing_policy','Warranty');form.fields_dict.billing_policy.df.onchange();await form.$body.events.find(e=>e.selector==='.shd-charge-preview').handler();eq(form.primaryDisabled,true);
    await form.set_value('billing_policy','Billable');form.fields_dict.billing_policy.df.onchange();
    if(type==='Time'){await form.set_value('service_item','LABOR');await form.$body.events.find(e=>e.selector==='.shd-charge-preview').handler();eq(form.primaryDisabled,true);await form.set_value('labor_cost_rate','100000');await form.set_value('reason','Confirmed actual hours cost basis');}
    await form.$body.events.find(e=>e.selector==='.shd-charge-preview').handler();eq(form.primaryDisabled,false);eq(form.get_value('item'),type==='Time'?'LABOR':'G37');eq(form.get_value('rate'),type==='Time'?'300000':'150000');
    // A deferred blur/onchange with unchanged business inputs must preserve the first preview.
    form.fields_dict.reason.df.onchange();eq(form.primaryDisabled,false);form.fields_dict.source_name.df.onchange();eq(form.primaryDisabled,false);
    const payload={work_order_id:'wo',source_type:type,source_name:type==='Time'?'time1':'use1',service_item:type==='Time'?'LABOR':undefined,item:form.get_value('item'),rate:form.get_value('rate'),billing_policy:'Billable',labor_cost_rate:type==='Time'?'100000':'',reason:type==='Time'?'Confirmed actual hours cost basis':''};
    await form.options.primary_action({...payload,rate:'999999'});eq(h.fetches.length,0);await form.options.primary_action({...payload,source_name:'other-source'});eq(h.fetches.length,0);
    await form.options.primary_action({...payload});eq(h.fetches.length,1);eq('work_order_id' in h.fetches[0].payload,false);eq('service_item' in h.fetches[0].payload,false);eq('labor_cost_rate' in h.fetches[0].payload,type==='Time');
    await form.set_value('reason','changed');form.fields_dict.reason.df.onchange();eq(form.primaryDisabled,true);
  }
  for(const sourceAnswer of [new Error('denied'),{data:{work_order_id:'other',source_type:'Material',complete:true,sources:[]}},{data:{work_order_id:'wo',source_type:'Material',complete:false,sources:[]}}]){
    h=harness(chargeCatalog,null,null,{__charge_sources:sourceAnswer});await h.api.openCommand(null,null,{domain:'finance',work_order_id:'wo',command:'reconcile_charge'});await new Promise(resolve=>setImmediate(resolve));eq(h.dialogs[0].primaryDisabled,true);
  }
  // M09 opens its own draft form directly. Internal identity/reviewer are never user input.
  const masters={'SHD Knowledge':[{fieldname:'company',fieldtype:'Link',options:'Company'}, {fieldname:'customer',fieldtype:'Link',options:'Customer'}, {fieldname:'site',fieldtype:'Link',options:'SHD Site'},
    {fieldname:'title',fieldtype:'Data'},
    {fieldname:'document_version',fieldtype:'Data'}, {fieldname:'content',fieldtype:'Text Editor'},
    {fieldname:'effective_from',fieldtype:'Datetime'}, {fieldname:'effective_until',fieldtype:'Datetime'},
    {fieldname:'facts',fieldtype:'JSON'}, {fieldname:'reviewed_by',fieldtype:'Link',options:'User'},
    {fieldname:'version_key',fieldtype:'Data'}]};
  h=harness([],null,masters);await h.api.openMaster(null,'SHD Knowledge');form=h.dialogs[0];
  eq(h.dialogs.length,1);eq(form.options.title,'Soạn bản nháp tri thức');eq(form.fields_dict.type,undefined);
  eq(form.fields_dict.version_key,undefined);eq(form.fields_dict.reviewed_by,undefined);
  eq(form.fields_dict.facts.df.fieldtype,'Table');eq(form.fields_dict.content.df.label,'Nội dung hướng dẫn');
  await form.options.primary_action({title:'Synthetic draft',effective_from:'2026-12-12 10:00:00',effective_until:'2026-12-11 10:00:00'});eq(h.fetches.length,0);
  await new Promise(resolve=>setImmediate(resolve));await form.set_value('knowledge_scope','scope1');await form.fields_dict.knowledge_scope.df.onchange();eq(form.primaryDisabled,false);eq(form.fields_dict.company.df.read_only,1);eq(form.fields_dict.company.df.fieldtype,'Data');
  await form.options.primary_action({knowledge_scope:'scope1',company:'Other',customer:'Customer',site:'site',title:'Forged scope'});eq(h.fetches.length,0);
  await form.options.primary_action({knowledge_scope:'scope1',company:'Co',customer:'Customer',site:'site',title:'Synthetic draft',facts:[{label:'Limit',value:'10',unit:'bar',idx:1,__islocal:1}]});
  eq(h.fetches.length,1);eq(h.fetches[0].payload.record_type,'SHD Knowledge');eq(h.fetches[0].payload.values.knowledge_scope,undefined);
  eq(Object.keys(h.fetches[0].payload.values.facts[0]).sort(),['label','unit','value']);
  for(const scopes of [new Error('denied'),{data:{complete:false,scopes:[]}},{data:{complete:true,scopes:[]}}]){h=harness([],null,masters,{__authoring_scopes:scopes});await h.api.openMaster(null,'SHD Knowledge');await new Promise(resolve=>setImmediate(resolve));eq(h.dialogs[0].primaryDisabled,true);await h.dialogs[0].options.primary_action({knowledge_scope:'forged',company:'Co',customer:'Customer',site:'site',title:'No valid scope'});eq(h.fetches.length,0);}
  // A/B still enters the unchanged generic record-type chooser.
  h=harness([],null,masters);await h.api.openMaster(null);eq(h.dialogs[0].options.title,'Tạo hồ sơ nghiệp vụ');
  // Integration with develop: PM remains an editable checklist table, while
  // Knowledge retains its scoped rich-text/facts authoring flow above.
  const masterCommon=[{fieldname:'company',fieldtype:'Link',options:'Company'},{fieldname:'customer',fieldtype:'Link',options:'Customer'},{fieldname:'site',fieldtype:'Link',options:'SHD Site'}];
  const pmMasters={'SHD PM Plan':[...masterCommon,{fieldname:'equipment',fieldtype:'Link',options:'SHD Equipment'},{fieldname:'first_due',fieldtype:'Date'},{fieldname:'interval_days',fieldtype:'Int'},{fieldname:'checklist',fieldtype:'JSON'},{fieldname:'service_owner',fieldtype:'Link',options:'User'}]};
  const pmScope={company:'Co',customer:'Customer',site:'site',service_owner:'manager@example.invalid'};
  const pmContext={source:{doctype:'SHD Equipment',name:'machine'},scope:{company:'Co',customer:'Customer',site:'site'},site_title:'Site',owners:[{name:'manager@example.invalid',label:'Manager'}],suggested_owner:'manager@example.invalid'};
  h=harness([],null,pmMasters,{__master:pmContext});await h.api.openMaster(null,'SHD PM Plan');form=h.dialogs[0];
  eq(form.primaryDisabled,true);eq(form.options.fields[0].fieldname,'equipment');
  for(const name of ['company','customer','site']){eq(form.fields_dict[name].df.fieldtype,'Data');eq(form.fields_dict[name].df.read_only,1);}
  eq(form.fields_dict.service_owner.df.fieldtype,'Select');
  await form.set_value('equipment','machine');await form.fields_dict.equipment.df.onchange();eq(form.primaryDisabled,false);
  eq(form.fields_dict.checklist.df.fieldtype,'Table');eq(form.fields_dict.first_due.df.label,'Ngày bảo trì đầu tiên');
  eq(form.$wrapper.classes.has('shd-c-command'),false);eq(form.$wrapper.classes.has('shd-readable-dialog'),true);
  await form.options.primary_action({...pmScope,equipment:'machine',first_due:'2026-12-13',interval_days:30,checklist:[{label:'Đọc áp suất',min:'không phải số',max:'10'}]});eq(h.fetches.length,0);
  await form.options.primary_action({...pmScope,equipment:'machine',first_due:'2026-12-13',interval_days:30,checklist:[{label:'Đọc áp suất',unit:'bar',min:'0',max:'10',idx:1,__islocal:1},{label:'Kiểm tra rò rỉ',min:'',max:''}]});
  eq(h.fetches.length,1);eq(JSON.stringify(h.fetches[0].payload.values.checklist),JSON.stringify([{key:'step-1',label:'Đọc áp suất',unit:'bar',min:0,max:10},{key:'step-2',label:'Kiểm tra rò rỉ'}]));
  // Operational master sources lock inherited scope, ignore late responses and fail closed.
  const equipmentMasters={'SHD Equipment':[...masterCommon,{fieldname:'equipment_code',fieldtype:'Data'},{fieldname:'model',fieldtype:'Data'},{fieldname:'serial_number',fieldtype:'Data'}]};
  const scopeFor=name=>({source:{doctype:'SHD Site',name},scope:{company:'Co',customer:'Customer-'+name,site:name},site_title:name,owners:[]});
  const pending={};
  h=harness([],null,equipmentMasters,{__master:args=>new Promise(resolve=>pending[args.source]=resolve)});
  await h.api.openMaster(null,'SHD Equipment');form=h.dialogs[0];
  eq(form.options.fields[0].fieldname,'site');eq(form.primaryDisabled,true);eq(h.fetches.length,0);
  await form.set_value('site','A');const first=form.fields_dict.site.df.onchange();
  await form.set_value('site','B');const second=form.fields_dict.site.df.onchange();
  pending.B(scopeFor('B'));await second;eq(form.get_value('customer'),'Customer-B');eq(form.primaryDisabled,false);
  pending.A(scopeFor('A'));await first;eq(form.get_value('customer'),'Customer-B');
  for(const forged of [{site:'A',company:'Co',customer:'Customer-A'},{site:'B',company:'Other',customer:'Customer-B'}]){
    await form.options.primary_action(forged);eq(h.fetches.length,0);
  }
  await form.set_value('site','');await form.fields_dict.site.df.onchange();
  eq(form.get_value('company'),'');eq(form.get_value('customer'),'');eq(form.primaryDisabled,true);
  await form.options.primary_action(scopeFor('B').scope);eq(h.fetches.length,0);
  for(const failure of [new Error('denied'),{...scopeFor('B'),source:{doctype:'SHD Site',name:'Other'}}]){
    h=harness([],null,equipmentMasters,{__master:failure});await h.api.openMaster(null,'SHD Equipment');form=h.dialogs[0];
    await form.set_value('site','B');await form.fields_dict.site.df.onchange();
    eq(form.primaryDisabled,true);eq(form.get_value('company'),'');
    await form.options.primary_action(scopeFor('B').scope);eq(h.fetches.length,0);
  }
  h=harness([spec('activate',['record_type','name','expected_revision'])]);await h.api.openCommand({doctype:'SHD PM Plan',name:'plan',revision:3,status:'Draft'},null,{command:'activate'});form=h.dialogs[0];
  eq(form.options.primary_action_label,'Kích hoạt kế hoạch');eq(form.fields_dict.name.df.hidden,1);eq(form.fields_dict.name.df.read_only,1);eq(h.fetches.length,0);
  h=harness(catalog);await h.api.openCommand({doctype:'SHD Demand',name:'done-demand',status:'Fulfilled',purchase_order:'po'});
  eq(h.dialogs.length,0);eq(h.messages.length,1);
  eq(h.api.hasRecordActions('SHD Demand',{status:'Closed short'}),false);
  eq(h.api.hasRecordActions('SHD Material Return',{}),false);
  eq(h.api.hasRecordActions('SHD Stock Review',{status:'Resolved'}),false);
  eq(h.api.hasRecordActions('SHD Demand Supply',{status:'Ordered'}),false);
  const knowledgeCatalog=[spec('activate',['record_type','name']),spec('revoke',['record_type','name','reason']),spec('search_knowledge',['model','query']),spec('acknowledge',['request','response'])];
  h=harness(knowledgeCatalog);await h.api.openCommand(null,null,{domain:'knowledge'});
  eq(Array.from(h.dialogs[0].options.fields.find(f=>f.fieldname==='command').options.map(o=>o.value)),['activate','revoke','search_knowledge']);
  h=harness(knowledgeCatalog);await h.api.openCommand({doctype:'SHD Agreement',name:'agreement'},null,{command:'activate'});
  eq(h.dialogs[0].$wrapper.classes.has('shd-c-command'),false);
  h=harness(knowledgeCatalog);await h.api.openCommand({doctype:'SHD Knowledge',name:'draft',status:'Draft',owner:'manager@example.invalid'});
  eq(Array.from(h.dialogs[0].options.fields.find(f=>f.fieldname==='command').options.map(o=>o.value)),['search_knowledge']);
  eq(h.api.hasRecordActions('SHD Material Use',{},[]),false);
  eq(h.api.hasRecordActions('SHD Material Use',{},[spec('reconcile_charge',[])]),true);
  console.log(JSON.stringify({status:'PASS',layer:'offline JS forms',checks,limitations:'Mocked schema/default/menu and payload adapter; no live HTTP, native permission or DB writes.'}));
}
main().catch(e=>{console.error(e);process.exitCode=1;});
