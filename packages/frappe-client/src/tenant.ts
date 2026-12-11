/** Native tenant realm. Does not call the Platform API or select a site. */
import { envelope, command as commandResult, type Envelope, type Validator, type CommandResult } from '@shd/contracts'

let csrf = '', epoch = 0
const controllers = new Set<AbortController>()
const queries = new Set(['bootstrap','dashboard','requests','catalog','equipment_list','equipment_detail','request_detail','timeline','files','command_outcome'])
export class TenantError extends Error {
  code: string; status: number
  constructor(code: string, status: number) { super(code); this.code=code;this.status=status }
}
export function setTenantCsrf(value: string) { csrf=value }
export function resetTenantSession() { epoch++;csrf='';controllers.forEach(c=>c.abort());controllers.clear() }
async function call(path: string, payload?: Record<string,unknown>): Promise<unknown> {
  const current=epoch,controller=new AbortController();controllers.add(controller)
  const timeout=setTimeout(()=>controller.abort(),30000)
  try {
    const response=await fetch('/api/method/'+path,{method:payload?'POST':'GET',credentials:'same-origin',cache:'no-store',signal:controller.signal,
      headers:payload?{'Content-Type':'application/json','X-Frappe-CSRF-Token':csrf}:{},body:payload?JSON.stringify(payload):undefined})
    if(current!==epoch)throw new TenantError('SESSION_CHANGED',401)
    if(response.status===401||response.status===403)window.dispatchEvent(new Event('shd-tenant-session-check'))
    if(!response.ok){
      let code='HTTP_'+response.status
      try {
        const body=await response.json();code=typeof body.exc_type==='string'?body.exc_type:code
        // Recognize only compiled command messages. Never retain or log a raw
        // Frappe exception, SQL, payload or traceback with local variables.
        const messages=typeof body._server_messages==='string'?body._server_messages:''
        const known:[string,string][]=[['Estimate is stale, changed or expired','ESTIMATE_STALE'],['No effective customer authority','AUTHORITY_REQUIRED'],['IDEMPOTENCY_CONFLICT','IDEMPOTENCY_CONFLICT'],['CONCURRENCY_CONFLICT','CONCURRENCY_CONFLICT'],['Business event cannot be in the future','FUTURE_EVENT']]
        known.push(
          ['Workspace exceeds projection limit','PROJECTION_LIMIT'],
          ['MATERIAL_PLAN_CUSTODY','MATERIAL_PLAN_CUSTODY'],
          ['Declare material needs before scheduling work','MATERIAL_PLAN_NOT_PLANNED'],
          ['Unique item, warehouse, quantity rows required','MATERIAL_PLAN_ROWS'],
          ['Equipment must be resolved before preparing material','MATERIAL_EQUIPMENT_REQUIRED'],
          ['No approved item/model compatibility','MATERIAL_INCOMPATIBLE'],
          ['Warehouse must be active, a leaf and in the same company','MATERIAL_WAREHOUSE_INVALID'],
          ['QUARANTINED_STOCK','QUARANTINED_STOCK'],
          ['Invalid decimal quantity','INVALID_QUANTITY'],
          ['Quantity must be finite and','INVALID_QUANTITY'],
          ['MATERIAL_RETURN_REQUIRED','MATERIAL_RETURN_REQUIRED'],
          ['MATERIAL_WORK_COMPLETE','MATERIAL_WORK_COMPLETE'],
        )
        for(const safe of ['STALE_VERSION','BOOKING_CONFLICT','MATERIAL_NOT_READY','INSUFFICIENT_STOCK','STALE_APPROVAL'])known.push([safe,safe])
        known.push(['Technician is already booked','BOOKING_CONFLICT'],['Required material is not reserved','MATERIAL_NOT_READY'],['Purchase maker cannot approve their own purchase','MAKER_CHECKER'],['Source has already been reconciled','SOURCE_RECONCILED'])
        const aiCodes=['AI_DISABLED_FOR_SITE','AI_POLICY_CHANGED','AI_BUDGET_EXCEEDED','AI_CONCURRENCY_LIMIT','AI_RATE_LIMIT','AI_CIRCUIT_OPEN','AI_INPUT_LIMIT','MODEL_NOT_CONFIGURED','MODEL_RATE_LIMIT','MODEL_UNAVAILABLE']
        const exception=typeof body.exception==='string'?body.exception:''
        for(const safe of aiCodes)if(exception==='ValueError: '+safe)code=safe
        code=known.find(([text])=>messages.includes(text))?.[1]||code
      }catch{/* HTML ingress error */}
      console.warn('SHD portal request failed',{method:path.split('.').at(-1),status:response.status,code})
      // Keep only a safe exception category. Native tracebacks and locals never enter the UI/log.
      throw new TenantError(code,response.status)
    }
    const body:unknown=await response.json()
    if(current!==epoch)throw new TenantError('SESSION_CHANGED',401)
    if(!body||typeof body!=='object'||!('message' in body))throw new TenantError('INVALID_RESPONSE',502)
    return body.message
  } finally {clearTimeout(timeout);controllers.delete(controller)}
}
export async function query<T>(method: string, check: Validator<T>, payload: Record<string,unknown> = {}, paginated=false): Promise<Envelope<T>> {
  if(!queries.has(method))throw Error('Unknown customer projection')
  return envelope(await call('smart_helpdesk.portal_workspace.'+method,method==='bootstrap'?undefined:payload),check,paginated)
}
export async function execute(command: string, payload: Record<string,unknown>, key: string): Promise<CommandResult> {
  if(!['receive_request','decide_estimate','accept_work'].includes(command))throw Error('Unknown customer command')
  return commandResult(await call('smart_helpdesk.api.execute',{command,payload,idempotency_key:key}))
}
export async function tenantSignIn(email: string,password: string) {
  const result=await fetch('/api/method/login',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams({usr:email,pwd:password})})
  if(!result.ok)throw new TenantError('AUTH_FAILED',result.status)
  resetTenantSession()
  window.dispatchEvent(new Event('shd-tenant-auth-changed'))
}
export async function tenantSignOut() {await call('logout',{});resetTenantSession();window.dispatchEvent(new Event('shd-tenant-auth-changed'))}

// Shared tenant transport; consumers keep their own compiled method allowlists.
export { call as tenantCall }
