/** P3 IC-01 customer projections; amounts stay decimal strings. */
export interface Ref { doctype: string; name: string; revision: number; modified: string }
export interface Page { offset: number; limit: number; has_more: boolean }
export interface Envelope<T> { contract_version: '1.0'; observed_at: string; timezone: string; data: T; page?: Page }
export interface Bootstrap { user: string | null; full_name: string | null; can_access: boolean; csrf_token: string; timezone: string; customer_upload: false; subject_max_length?: number }
export interface RequestRow { name: string; subject: string; status: string; received_at: string; equipment?: string | null; site?: string }
export interface Site { name: string; title: string; company: string; customer: string }
export interface Equipment { name: string; equipment_code: string; model: string; site: string; status?: string; serial_number?: string }
export interface EquipmentDetail { source: Ref; equipment_code: string; model: string; serial_number: string; status: string; site: { name: string; title: string } }
export interface Estimate { source: Ref; status: string; work_order: string; binding_hash: string; expires_at: string; currency: string; amount: string; lines: { item: string; quantity: string; rate: string }[]; can_decide: boolean }
export interface WorkOrder { source: Ref; status: string; scope: string; can_accept: boolean }
export interface RequestDetail {
  request: { source: Ref; status: string; subject: string; equipment: Ref | null; site: {name: string; title: string}; received_at: string; acknowledged_at: string | null; response_due: string | null; restoration_due: string | null; restored_at: string | null; accepted_at: string | null; closed_at: string | null }
  work_orders: WorkOrder[]; estimates: Estimate[]; estimate: Estimate | null
  active_waits: { source: Ref; reason: string; owner: string; eta: string | null; started_at: string }[]
  actions: {approve_estimate: boolean; reject_estimate: boolean; accept_work: boolean}
}
export interface TimelineEvent { name: string; event_type: string; aggregate_type: string; aggregate_id: string; aggregate_version: number; occurred_at: string }
export interface Attachment { name: string; file_name: string; file_url: string; file_size: number; attached_to_doctype: string; attached_to_name: string }
export interface Dashboard { counts: {status: string; total: number}[]; awaiting_estimates: number; recent: RequestRow[] }
export interface CommandResult { name: string; doctype: string; status: string; revision: number }
export type Validator<T> = (value: unknown) => T
type Obj = Record<string, unknown>
const obj = (v: unknown): Obj => { if (!v || typeof v !== 'object' || Array.isArray(v)) throw Error('INVALID_CONTRACT'); return v as Obj }
const field = (o: Obj, key: string, kind: 'string' | 'number' | 'boolean', nullable = false) => {
  if (nullable && o[key] === null) return
  if (typeof o[key] !== kind || kind === 'number' && !Number.isFinite(o[key])) throw Error('INVALID_CONTRACT:' + key)
}
const fields = (o: Obj, keys: string[], kind: 'string' | 'number' | 'boolean' = 'string') => keys.forEach(k => field(o,k,kind))
const array = (v: unknown, check: (x: Obj) => void) => { if (!Array.isArray(v)) throw Error('INVALID_CONTRACT'); v.forEach(x => check(obj(x))) }
const ref = (v: unknown) => {const o=obj(v); fields(o,['doctype','name','modified']); field(o,'revision','number')}
const row = (o: Obj) => fields(o,['name','subject','status','received_at'])
export const bootstrap: Validator<Bootstrap> = value => { const o=obj(value); field(o,'user','string',true); field(o,'full_name','string',true); fields(o,['csrf_token','timezone']);field(o,'can_access','boolean'); if(o.customer_upload!==false)throw Error('INVALID_CONTRACT');if(o.subject_max_length!==undefined){field(o,'subject_max_length','number');if(!Number.isInteger(o.subject_max_length)||(o.subject_max_length as number)<1)throw Error('INVALID_CONTRACT')}return o as unknown as Bootstrap }
export const dashboard: Validator<Dashboard> = value => {const o=obj(value);array(o.counts,x=>{field(x,'status','string');field(x,'total','number')});field(o,'awaiting_estimates','number');array(o.recent,row);return o as unknown as Dashboard}
export const requests: Validator<{items: RequestRow[]}> = value => {const o=obj(value);array(o.items,row);return o as unknown as {items: RequestRow[]}}
export const sites: Validator<{items: Site[]}> = value => {const o=obj(value);array(o.items,x=>fields(x,['name','title','company','customer']));return o as unknown as {items: Site[]}}
export const equipment: Validator<{items: Equipment[]}> = value => {const o=obj(value);array(o.items,x=>fields(x,['name','equipment_code','model','site']));return o as unknown as {items: Equipment[]}}
export const equipmentDetail: Validator<EquipmentDetail> = value => {const o=obj(value);ref(o.source);fields(o,['equipment_code','model','serial_number','status']);fields(obj(o.site),['name','title']);return o as unknown as EquipmentDetail}
export const detail: Validator<RequestDetail> = value => {
  const o=obj(value),r=obj(o.request);ref(r.source);fields(r,['status','subject','received_at']);fields(obj(r.site),['name','title']);if(r.equipment!==null)ref(r.equipment)
  for(const key of ['acknowledged_at','response_due','restoration_due','restored_at','accepted_at','closed_at'])field(r,key,'string',true)
  array(o.work_orders,w=>{ref(w.source);fields(w,['status','scope']);field(w,'can_accept','boolean')})
  array(o.estimates,e=>{ref(e.source);fields(e,['status','work_order','binding_hash','expires_at','currency','amount']);field(e,'can_decide','boolean');array(e.lines,l=>fields(l,['item','quantity','rate']))})
  array(o.active_waits,w=>{ref(w.source);fields(w,['reason','owner','started_at']);field(w,'eta','string',true)})
  fields(obj(o.actions),['approve_estimate','reject_estimate','accept_work'],'boolean');return o as unknown as RequestDetail
}
export const timeline: Validator<{items: TimelineEvent[]}> = value => {const o=obj(value);array(o.items,x=>{fields(x,['name','event_type','aggregate_type','aggregate_id','occurred_at']);field(x,'aggregate_version','number')});return o as unknown as {items:TimelineEvent[]}}
export const files: Validator<{items: Attachment[]}> = value => {const o=obj(value);array(o.items,x=>{fields(x,['name','file_name','file_url','attached_to_doctype','attached_to_name']);field(x,'file_size','number');if(!(x.file_url as string).startsWith('/private/files/'))throw Error('INVALID_FILE_URL')});return o as unknown as {items:Attachment[]}}
export const command: Validator<CommandResult> = value => {const o=obj(value);fields(o,['name','doctype','status']);field(o,'revision','number');return o as unknown as CommandResult}
export const outcome: Validator<{status:string;result:CommandResult|null}> = value => {const o=obj(value);field(o,'status','string');if(o.result!==null)command(o.result);return o as unknown as {status:string;result:CommandResult|null}}
export function envelope<T>(value: unknown, check: Validator<T>, paginated = false): Envelope<T> {
  const o=obj(value);if(o.contract_version!=='1.0')throw Error('CONTRACT_VERSION');fields(o,['observed_at','timezone'])
  if(paginated){const p=obj(o.page);fields(p,['offset','limit'],'number');field(p,'has_more','boolean');if((p.offset as number)<0||(p.limit as number)<1||(p.limit as number)>50)throw Error('INVALID_PAGE')}
  return {...o,data:check(o.data)} as unknown as Envelope<T>
}
