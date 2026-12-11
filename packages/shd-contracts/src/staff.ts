/** P4 additive workspace projections. Native contracts remain independently versioned. */
export type Json = null|string|number|boolean|Json[]|{[key:string]:Json}
export interface StaffBoot {user:string|null;full_name:string|null;csrf_token:string;timezone:string;tenant_label:string;authority_epoch:string;roles:string[];can_ops:boolean;can_tech:boolean;capabilities:string[];native_read_types:string[];commands:{command:string;arguments:{name:string;required:boolean;default:Json}[]}[];masters:Record<string,Field[]>}
export interface Ref {doctype:string;name:string;revision:number;modified:string}
export interface Field {fieldname:string;label:string;fieldtype:string;options?:string;reqd?:number;value?:Json}
export interface Row {source:Ref;title:string;status:string;company:string;customer:string|null;site:string|null;technician?:string|null;scheduled_start?:string|null;scheduled_end?:string|null;quantity?:string|null;hours?:string|null;billable_hours?:string|null}
export interface RecordDetail {record:Row;fields:Field[];can_operate:boolean;related:{doctype:string;name:string;label:string}[];bindings:Record<string,string>}
export interface Summary {metrics:{key:string;label:string;definition:string;value:number;doctype:string;status?:string}[];work_status:{status:string;total:number}[]}
export type ObjectValue=Record<string,unknown>
export const object=(value:unknown):ObjectValue=>{if(!value||typeof value!=='object'||Array.isArray(value))throw Error('INVALID_CONTRACT');return value as ObjectValue}
const list=(v:unknown)=>{if(!Array.isArray(v))throw Error('INVALID_CONTRACT');return v}
const string=(v:unknown)=>{if(typeof v!=='string')throw Error('INVALID_CONTRACT');return v}
const bool=(v:unknown)=>{if(typeof v!=='boolean')throw Error('INVALID_CONTRACT');return v}
const ref=(v:unknown)=>{const x=object(v);string(x.doctype);string(x.name);string(x.modified);if(typeof x.revision!=='number'||!Number.isInteger(x.revision))throw Error('INVALID_CONTRACT')}
const row=(v:unknown)=>{const x=object(v);ref(x.source);string(x.title);string(x.status);string(x.company)}
export const staffBoot=(v:unknown):StaffBoot=>{const x=object(v);if(x.user!==null)string(x.user);if(x.full_name!==null)string(x.full_name);string(x.csrf_token);string(x.timezone);string(x.tenant_label);string(x.authority_epoch);bool(x.can_ops);bool(x.can_tech);list(x.roles).forEach(string);list(x.capabilities).forEach(string);list(x.native_read_types).forEach(string);list(x.commands).forEach(c=>{const q=object(c);string(q.command);list(q.arguments).forEach(a=>{const y=object(a);string(y.name);bool(y.required)})});object(x.masters);return x as unknown as StaffBoot}
export const rows=(v:unknown):{items:Row[]}=>{const x=object(v);list(x.items).forEach(row);return x as unknown as {items:Row[]}}
export const record=(v:unknown):RecordDetail=>{const x=object(v);row(x.record);bool(x.can_operate);object(x.bindings);list(x.fields).forEach(f=>{const y=object(f);string(y.fieldname);string(y.label);string(y.fieldtype)});list(x.related).forEach(f=>{const y=object(f);string(y.doctype);string(y.name);string(y.label)});return x as unknown as RecordDetail}
export const summary=(v:unknown):Summary=>{const x=object(v);list(x.metrics).forEach(m=>{const y=object(m);string(y.key);string(y.label);string(y.definition);string(y.doctype);if(typeof y.value!=='number'||!Number.isFinite(y.value))throw Error('INVALID_CONTRACT')});list(x.work_status).forEach(m=>{const y=object(m);string(y.status);if(typeof y.total!=='number'||!Number.isFinite(y.total))throw Error('INVALID_CONTRACT')});return x as unknown as Summary}
export const receipt=(v:unknown):{status:'Unknown'|'Applied';result:Json}=>{const x=object(v);if(!['Unknown','Applied'].includes(String(x.status)))throw Error('INVALID_CONTRACT');return x as unknown as {status:'Unknown'|'Applied';result:Json}}
export const lookup=(v:unknown):{items:{name:string;label:string}[]}=>{const x=object(v);list(x.items).forEach(i=>{const y=object(i);string(y.name);string(y.label)});return x as unknown as {items:{name:string;label:string}[]}}

/** Validate the independent native DTOs before any screen consumes them.
 * Native B03/B04 refs intentionally allow null modified; native ERP refs have
 * no SHD revision. Never invent a revision for these records.
 */
const bounded=(v:unknown,max=2000)=>{const a=list(v);if(a.length>max)throw Error('INVALID_CONTRACT');return a}
const finite=(v:unknown)=>{if(typeof v!=='number'||!Number.isFinite(v))throw Error('INVALID_CONTRACT');return v}
const decimalText=(v:unknown)=>{if(typeof v!=='string'||v.length>100||!/^[-+]?\d+(?:\.\d+)?$/.test(v))throw Error('INVALID_CONTRACT')}
const nativeRef=(v:unknown)=>{const x=object(v);string(x.doctype);string(x.name);if(x.modified!==null)string(x.modified);if(x.revision!==null&&(!Number.isInteger(x.revision)||Number(x.revision)<1))throw Error('INVALID_CONTRACT')}
const privateFile=(v:unknown)=>{const x=object(v);for(const k of ['name','file_name','attached_to_doctype','attached_to_name'])string(x[k]);finite(x.file_size);if(x.is_private!==true||typeof x.file_url!=='string'||!x.file_url.startsWith('/private/files/')||/[?#\\]/.test(x.file_url))throw Error('INVALID_CONTRACT')}
function boundedJson(v:unknown,depth=0):void{
 if(depth>16)throw Error('INVALID_CONTRACT')
 if(Array.isArray(v)){bounded(v);v.forEach(x=>boundedJson(x,depth+1));return}
 if(v&&typeof v==='object'){const x=object(v);if(Object.keys(x).length>500)throw Error('INVALID_CONTRACT');Object.values(x).forEach(y=>boundedJson(y,depth+1));return}
 if(typeof v==='number')finite(v)
 if(typeof v==='string'&&v.length>524288)throw Error('INVALID_CONTRACT')
}
export function nativeProjection(name:string,value:unknown):ObjectValue{
 const x=object(value);boundedJson(x)
 if(name==='execution'){
  const w=object(x.work_order);for(const k of ['work_order','scope','status','equipment_code','site_title'])string(w[k]);nativeRef(w.source);object(w.material_readiness);object(x.estimate_gate);object(x.workflow_state);bool(x.inventory_scope_restricted)
  bounded(x.reservations,200).forEach(v=>{const r=object(v);for(const k of ['reservation','item','warehouse','status'])string(r[k]);for(const k of ['quantity','remaining_qty','used_qty'])decimalText(r[k]);bool(r.can_consume)})
  bounded(x.wo_attachments,200).forEach(privateFile)
  bounded(x.visits,100).forEach(v=>{const q=object(v);nativeRef(q.source);string(q.visit);string(q.status);finite(q.sequence);if(q.remaining_loggable_hours!==null)finite(q.remaining_loggable_hours);bounded(q.attachments,200).forEach(privateFile);bounded(q.time_logs,200).forEach(v=>{const l=object(v);finite(l.hours);finite(l.billable_hours)});bounded(q.material_uses,200).forEach(v=>decimalText(object(v).quantity))})
 }else if(name==='dispatch'){
  const w=object(x.window);string(w.start_date);string(w.end_date);bounded(x.technicians).forEach(v=>{const t=object(v);string(t.user);bounded(t.skills).forEach(string)})
  for(const k of ['bookings','unassigned_work_orders'])bounded(x[k]).forEach(v=>{const w=object(v);string(w.work_order);string(w.scope);string(w.status);finite(w.revision);nativeRef(w.source)})
 }else if(name==='candidates'){
  nativeRef(x.work_order);bool(x.wo_assignable);bounded(x.candidates).forEach(v=>{const c=object(v);string(c.technician);bool(c.eligible);bool(c.has_conflict);bounded(c.reasons).forEach(string);bounded(c.skills).forEach(string)})
 }else if(name==='readiness'){
  nativeRef(x.work_order);string(x.needed_at);bool(x.ready)
  bounded(x.items).forEach(v=>{const i=object(v);string(i.item);string(i.warehouse);for(const k of ['planned_qty','consumed_qty','remaining_required_qty','usable_reserved_qty','shortage_qty','expired_before_needed_at_qty'])decimalText(i[k]);bounded(i.reservations)})
  bounded(x.locations).forEach(v=>{const i=object(v);for(const k of ['actual_qty','held_qty','available_qty'])decimalText(i[k])})
 }else if(name==='supply'){
  nativeRef(x.work_order);bounded(x.demands).forEach(v=>{const d=object(v);nativeRef(d.source);string(d.item);string(d.status);for(const k of ['requested_qty','ordered_qty','accepted_qty','rejected_qty','usable_allocated_qty','remaining_to_fulfil_qty'])decimalText(d[k]);bounded(d.documents).forEach(nativeRef)})
 }else if(name==='finance'){
  nativeRef(x.work_order);string(x.currency);bounded(x.charges).forEach(v=>{const c=object(v);nativeRef(c.source);for(const k of ['quantity','rate'])decimalText(c[k]);if(c.cost!==null)decimalText(c.cost)})
  bounded(x.invoices).forEach(v=>{const i=object(v);nativeRef(i.source);if(![0,1,2].includes(Number(i.docstatus)))throw Error('INVALID_CONTRACT');string(i.currency);for(const k of ['grand_total','outstanding_amount','paid_amount'])decimalText(i[k]);bounded(i.payment_sources).forEach(nativeRef)})
 }else if(name==='knowledge'){
  bounded(x.items).forEach(v=>{const k=object(v);nativeRef(k.source);for(const f of ['title','model','status','document_version','source_reference'])string(k[f])})
 }else if(name==='notifications'){
  string(x.user);finite(x.unread_count);bounded(x.items).forEach(v=>{const n=object(v);string(n.notification_id);string(n.title);bool(n.read);bool(n.accessible);if(n.source!==null)nativeRef(n.source)})
 }else if(name==='kpi'){
  string(x.mode);object(x.window);bounded(x.snapshots);const metrics=object(x.kpis);for(const k of ['response_sla','restoration_sla','first_time_fix','pm_original']){const m=object(metrics[k]);finite(m.numerator);finite(m.denominator);if(m.rate!==null)finite(m.rate)}
 }else if(name==='kpi_detail'||name==='files')bounded(x.items)
 return x
}
