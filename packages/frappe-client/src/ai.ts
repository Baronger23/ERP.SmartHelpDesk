/** Additive AI/M09 DTOs over the existing tenant cookie/CSRF/epoch transport. */
import {tenantCall,TenantError} from '@shd/frappe-client/tenant'

type Row=Record<string,unknown>
export type PolicyInfo={enabled:boolean;provider?:string;model?:string;stub?:boolean;limits?:Record<string,number>;error_code?:string}
export type Intent={id:string;label:string;fields:string[];proposal_allowed:boolean}
export type Catalog={user:string;ai:PolicyInfo;intents:Intent[];equipment:Row[];requests:Row[];work_orders:Row[];pm_occurrences:Row[];snapshots:Row[];warehouses:Row[];items:string[];runs:Row[];can_review:boolean;can_index:boolean}
export type Source={source_id:string;doctype:string;text:string;knowledge?:string;page?:number;document_version?:string;source_reference?:string}
export type Answer={claims:{text:string;source_id:string;quote:string}[];missing:string[];conflicts:string[]}
export type Run={name:string;intent:string;objective:string;actor:string;status:string;state_version:number;error_code:string|null;worker_active:boolean;source_access_current:boolean;admission_current:boolean;answer:Answer|null;sources:Source[];steps:Row[];counters:Row;proposal:null|{name:string;command_type:string;status:string;binding_hash:string;payload:Row|null;expires_at:string;approval_status:string;can_review:boolean;approver:string|null;reason:string|null};receipt:(Row&{document_id:string;doctype:string})|null}
export type Knowledge={documents:(Row&{name:string;title:string;status:string;generations:(Row&{name:string;status:string;source_file:string|null})[]})[];can_index:boolean;sites:Row[];ai:PolicyInfo}
export type Usage={scope:'actor'|'tenant';items:(Row&{name:string;actor:string;kind:string;status:string;reserved_tokens:number;reported_tokens:number|null;actual_tokens:number|null;usage_source:string;duration_ms:number})[];cost:null;policy?:PolicyInfo;budget?:Row|null}
const obj=(v:unknown):Row=>{if(!v||typeof v!=='object'||Array.isArray(v))throw new TenantError('INVALID_AI_RESPONSE',502);return v as Row}
const str=(v:unknown,max=10000):string=>{if(typeof v!=='string'||v.length>max)throw new TenantError('INVALID_AI_RESPONSE',502);return v}
const array=(v:unknown,max=200):unknown[]=>{if(!Array.isArray(v)||v.length>max)throw new TenantError('INVALID_AI_RESPONSE',502);return v}
const bool=(v:unknown)=>{if(typeof v!=='boolean')throw new TenantError('INVALID_AI_RESPONSE',502)}
export function policyInfo(v:unknown):PolicyInfo{const x=obj(v);bool(x.enabled);if(x.limits)for(const n of Object.values(obj(x.limits)))if(typeof n!=='number'||!Number.isFinite(n)||n<0)throw new TenantError('INVALID_AI_RESPONSE',502);return x as PolicyInfo}
export function runDto(v:unknown):Run{
  const x=obj(v);for(const key of ['name','intent','objective','actor','status'])str(x[key]);for(const key of ['worker_active','source_access_current','admission_current'])bool(x[key])
  if(!Number.isSafeInteger(x.state_version)||Number(x.state_version)<1)throw new TenantError('INVALID_AI_RESPONSE',502)
  array(x.steps,30);obj(x.counters);array(x.sources).forEach(v=>{const s=obj(v);str(s.source_id);str(s.doctype);str(s.text,16000)})
  const sources=new Map((x.sources as Source[]).map(s=>[s.source_id,s.text]));if(sources.size!==(x.sources as Source[]).length)throw new TenantError('INVALID_AI_RESPONSE',502)
  if(x.answer!==null){const a=obj(x.answer);array(a.claims,8).forEach(v=>{const c=obj(v);str(c.text,1500);const id=str(c.source_id,1500),quote=str(c.quote,1500);if(!quote||!sources.get(id)?.includes(quote))throw new TenantError('INVALID_AI_RESPONSE',502)});for(const key of ['missing','conflicts'])array(a[key],8).forEach(v=>str(v,1000))}
  if(x.proposal!==null){const p=obj(x.proposal);for(const k of ['name','command_type','status','binding_hash','expires_at','approval_status'])str(p[k]);bool(p.can_review)}
  return x as unknown as Run
}
const methods={catalog:'agent_api.catalog',run:'agent_api.get_run',start:'agent_runtime.start_run',continue:'agent_runtime.continue_run',cancel:'agent_runtime.cancel_run',decide:'agent_proposals.decide',knowledge:'agent_api.knowledge_catalog',document:'agent_api.document',createKnowledge:'agent_api.create_knowledge',upload:'agent_api.upload_source',ingest:'rag.ingest',publish:'rag.publish',retire:'rag.retire_index',usage:'ai_governance.usage'} as const
export async function aiCall(name:keyof typeof methods,payload?:Row):Promise<unknown>{if(!Object.hasOwn(methods,name))throw Error('Unknown AI method');return tenantCall('smart_helpdesk.'+methods[name],payload)}
export async function catalog():Promise<Catalog>{const x=obj(await aiCall('catalog'));policyInfo(x.ai);array(x.intents,8).forEach(v=>{const i=obj(v);str(i.id);str(i.label);array(i.fields,8).forEach(v=>str(v,128));bool(i.proposal_allowed)});for(const k of ['equipment','requests','work_orders','pm_occurrences','snapshots','warehouses','runs'])array(x[k],100).forEach(obj);array(x.items,100).forEach(v=>str(v,140));return x as unknown as Catalog}
export async function getRun(name:string){return runDto(await aiCall('run',{run_id:name}))}
export async function knowledge():Promise<Knowledge>{const x=obj(await aiCall('knowledge'));policyInfo(x.ai);bool(x.can_index);array(x.documents,100).forEach(v=>{const d=obj(v);str(d.name);str(d.title);str(d.status);array(d.generations,5).forEach(obj)});array(x.sites,50).forEach(obj);return x as unknown as Knowledge}
export async function usage():Promise<Usage>{const x=obj(await aiCall('usage'));if(!['actor','tenant'].includes(String(x.scope))||x.cost!==null)throw new TenantError('INVALID_AI_RESPONSE',502);array(x.items,100).forEach(v=>{const r=obj(v);str(r.name);str(r.usage_source);if(r.actual_tokens!==null&&r.usage_source!=='Provider')throw new TenantError('INVALID_AI_RESPONSE',502)});return x as unknown as Usage}
export async function uploadSource(knowledge:string,file:File){if(file.size>5*1024*1024)throw Error('FILE_TOO_LARGE');const content_base64=await new Promise<string>((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(String(reader.result).split(',')[1]);reader.onerror=reject;reader.readAsDataURL(file)});return obj(await aiCall('upload',{knowledge,file_name:file.name,content_base64}))}
