/** Strict method allowlist over the existing native tenant session transport. */
import {tenantCall,resetTenantSession,setTenantCsrf,tenantSignIn,tenantSignOut,TenantError} from '@shd/frappe-client/tenant'
import {envelope,type Validator,type Envelope} from '@shd/contracts'
import {nativeProjection} from '@shd/contracts/staff'
export {resetTenantSession,setTenantCsrf,tenantSignIn,tenantSignOut,TenantError}
export type StaffEnvelope<T>=Omit<Envelope<T>,'contract_version'>&{contract_version:'1.0'|'2.0'}
const methods:Record<string,string>={
  bootstrap:'staff_workspace.bootstrap',records:'staff_workspace.records',record:'staff_workspace.record',dashboard:'staff_workspace.dashboard',timeline:'staff_workspace.timeline',execution:'staff_workspace.execution',lookup:'staff_workspace.lookup',command_outcome:'staff_workspace.command_outcome',
  attention:'service_queries.list_attention_items',dispatch:'service_queries.get_dispatch_schedule',candidates:'service_queries.check_dispatch_candidates',equipment:'service_queries.get_equipment_directory',equipment_profile:'service_queries.get_equipment_profile',pm:'service_queries.get_pm_workspace',kpi:'service_queries.get_kpi_dashboard',kpi_detail:'service_queries.get_kpi_drilldown',notifications:'service_queries.get_user_notifications',files:'service_queries.get_evidence_files',readiness:'supply_queries.get_material_readiness_v2',supply:'supply_queries.get_supply_status',finance:'finance_queries.get_work_order_finance',knowledge:'knowledge_queries.get_catalog',
}
export async function read<T>(name:string,validate:Validator<T>,payload:Record<string,unknown>={},paged=false):Promise<StaffEnvelope<T>>{
  if(!Object.hasOwn(methods,name))throw Error('Unknown workspace projection')
  const raw=await tenantCall('smart_helpdesk.'+methods[name],name==='bootstrap'?undefined:payload)
  if(['execution','dispatch','candidates','readiness','supply','finance','knowledge','notifications','kpi','kpi_detail','files'].includes(name)&&raw&&typeof raw==='object'&&'data'in raw)nativeProjection(name,raw.data)
  if(name==='readiness'&&raw&&typeof raw==='object'&&'contract_version'in raw&&raw.contract_version==='2.0'){
    return {...envelope({...raw,contract_version:'1.0'},validate,paged),contract_version:'2.0'}
  }
  return envelope(raw,validate,paged)
}
export async function nativeSla(payload:Record<string,unknown>={}):Promise<{items:Record<string,unknown>[];total_count:number;summary:Record<string,number>;timezone:string}>{
  const raw=await tenantCall('smart_helpdesk.api.sla_queue',payload)
  if(!raw||typeof raw!=='object'||!('items'in raw)||!Array.isArray(raw.items)||!('total_count'in raw)||typeof raw.total_count!=='number')throw new TenantError('INVALID_RESPONSE',502)
  return raw as {items:Record<string,unknown>[];total_count:number;summary:Record<string,number>;timezone:string}
}
export async function execute(command:string,payload:Record<string,unknown>,key:string,allowed:string[]):Promise<unknown>{
  if(!allowed.includes(command))throw new TenantError('COMMAND_UNAVAILABLE',403)
  return tenantCall('smart_helpdesk.api.execute',{command,payload,idempotency_key:key})
}
export async function upload(parent:{doctype:string;name:string},file:File):Promise<unknown>{
  if(!['SHD Visit','SHD Work Order'].includes(parent.doctype))throw Error('Invalid attachment parent')
  // Upload is separate: no automatic retry or offline queue.
  if(file.size>5*1024*1024)throw Error('FILE_TOO_LARGE')
  const base64=await new Promise<string>((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(String(r.result).split(',')[1]);r.onerror=reject;r.readAsDataURL(file)})
  return tenantCall('smart_helpdesk.service_queries.upload_evidence',{attached_to_doctype:parent.doctype,attached_to_name:parent.name,is_private:1,file_name:file.name,content_base64:base64})
}
export async function markNotification(notification_id:string){return tenantCall('smart_helpdesk.service_queries.mark_user_notification_read',{notification_id})}
