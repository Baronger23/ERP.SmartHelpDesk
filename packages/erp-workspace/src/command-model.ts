import meta from '@shd/contracts/legacy-ui' with {type:'json'}
import type {RecordDetail,Json} from '@shd/contracts/staff'
type Values=Record<string,unknown>
const tables=meta.tables
const contextKeys:Record<string,string>={'SHD Request':'request','SHD Incident':'incident','SHD Work Order':'work_order_id','SHD Visit':'visit','SHD Reservation':'reservation','SHD Demand':'demand','SHD Demand Supply':'supply','SHD PM Plan':'plan','SHD PM Occurrence':'occurrence','SHD Finding':'finding','SHD Wait Interval':'interval','SHD Estimate':'estimate','SHD Charge':'source_name','SHD Stock Review':'review'}
export function valuesOf(record?:RecordDetail):Values{return Object.fromEntries((record?.fields||[]).map(x=>[x.fieldname,x.value]))}
export function initialPayload(command:string,record:RecordDetail|undefined,extra:Values,arguments_: {name:string;default:Json}[]):Values{
  const fields=valuesOf(record),ref=record?.record.source,values:Values={}
  for(const arg of arguments_)values[arg.name]=arg.default??''
  const assign=(k:string,v:unknown)=>{if(k in values&&v!==undefined&&v!==null)values[k]=v}
  for(const [k,v] of Object.entries(fields))assign(k,v)
  assign('currency',record?.bindings.currency)
  assign('work_order_id',fields.work_order)
  assign('invoice',fields.sales_invoice)
  if(ref){assign(contextKeys[ref.doctype]||'',ref.name);assign('record_type',ref.doctype);assign('name',ref.name);assign('expected_revision',ref.revision);assign('expected_modified',ref.modified)}
  if(command==='create_work_order'&&ref){
    const incident=fields.incident
    values.origin_kind=fields.origin_kind||(ref.doctype==='SHD Incident'||incident?'INCIDENT':ref.doctype==='SHD PM Occurrence'?'PM_OCCURRENCE':'SERVICE_REQUEST')
    values.origin=incident||fields.pm_occurrence||fields.request||ref.name;values.scope_text=record?.record.title;values.package_key='MAIN';values.required_for_restoration=true
  }
  if(command==='reconcile_charge'&&ref){
    values.source_type=ref.doctype==='SHD Material Use'?'Material':'Time';values.source_name=ref.name;values.item=fields.item||'';values.billing_policy='Billable'
  }
  if(command==='approve_purchase_order')values.binding_hash=record?.bindings.purchase_binding_hash||''
  if(command==='approve_supplementary_purchase'&&fields.binding_hash)values.binding_hash=fields.binding_hash
  if(command==='finish_visit')values.evidence=''
  if(command==='complete_pm'&&Array.isArray(fields.checklist))values.observations=(fields.checklist as Record<string,unknown>[]).map(x=>({key:x.key,result:'Passed',value:'',unit:x.unit||'',reason:''}))
  for(const key of Object.keys(tables))if(key in values&&!Array.isArray(values[key]))values[key]=[]
  return{...values,...Object.fromEntries(Object.entries(extra).filter(([k])=>arguments_.some(a=>a.name===k)))}
}
