import meta from '@shd/contracts/legacy-ui' with {type:'json'}
import type {RecordDetail} from '@shd/contracts/staff'
import {valuesOf} from '@shd/erp-workspace/command-model'
const terminal=new Set(['Closed','Cancelled','Revoked'])
export function actionsFor(detail:RecordDetail,allowed:string[],roles:string[]=[]):string[]{
  if(!detail.can_operate)return[]
  const dt=detail.record.source.doctype,status=detail.record.status,fields=valuesOf(detail)
  const candidates=[...((meta.actionsByType as Record<string,string[]>)[dt]||[]),...(dt==='SHD Demand Supply'?['receive_purchase']:[])]
  return candidates.filter(x=>{
    if(!allowed.includes(x)||terminal.has(status)&&x!=='search_knowledge')return false
    if((x==='activate'||x==='revoke')&&dt!=='SHD Knowledge'&&!roles.includes('AIS Service Manager'))return false
    if(x==='create_demand'&&dt!=='SHD Work Order')return false
    if(x==='approve_supplementary_purchase')return fields.link_kind==='Supplement'&&status==='Draft'
    if(x==='receive_request'||x==='available_stock'||x==='search_knowledge')return false
    if(x==='triage')return ['Received','Triage'].includes(status)
    if(x==='acknowledge')return !fields.acknowledged_at&&['Ready','Active','Restored','Accepted'].includes(status)
    if(x==='create_work_order')return dt==='SHD Request'?status==='Ready':true
    if(x==='close_request')return status==='Accepted'
    if(x==='end_wait')return status==='Waiting'
    if(x==='activate')return status==='Draft'
    if(x==='assign'||x==='declare_materials')return x==='assign'?['Planned','Assigned'].includes(status):status==='Planned'
    if(x==='propose_estimate')return ['Planned','Assigned','In progress','Awaiting approval','Rejected'].includes(status)
    if(x==='start_visit')return ['Assigned','In progress'].includes(status)
    if(x==='finish_visit')return status==='Started'
    if(x==='log_time')return ['Completed','Incomplete'].includes(status)
    if(x==='restore')return status==='In progress'
    if(x==='accept_work')return status==='Technically complete'
    if(x==='reserve'||x==='create_demand')return !['Technically complete','Customer accepted'].includes(status)
    if(x==='return_unused_material')return ['Held','Partially consumed'].includes(status)||detail.bindings.returnable_custody==='1'
    if(x==='consume'||x==='release_reservation'||x==='transfer_reserved')return ['Held','Partially consumed'].includes(status)
    if(x==='generate_pm')return status==='Active'
    if(x==='postpone_pm')return status==='Scheduled'
    if(x==='complete_pm')return status==='Scheduled'&&['In progress','Technically complete','Customer accepted'].includes(detail.bindings.pm_work_status||'')
    if(x==='correct_restoration')return Boolean(fields.restored_at)
    if(x==='classify_finding')return status==='Open'
    if(x==='requisition')return !fields.material_request&&!['Fulfilled','Closed short'].includes(status)
    if(x==='prepare_purchase_order')return Boolean(fields.material_request)&&!fields.purchase_order
    if(x==='approve_purchase_order')return Boolean(fields.purchase_order)&&status!=='Ordered'&&status!=='Fulfilled'
    if(x==='receive_purchase')return Boolean(fields.purchase_order)&&['Ordered','Partially received','Partially fulfilled'].includes(status)
    if(x==='reconcile_charge')return ['SHD Time Log','SHD Material Use'].includes(dt)
    if(x==='prepare_invoice')return dt==='SHD Work Order'?status==='Customer accepted':status==='Reconciled'
    if(x==='decide_estimate')return status==='Awaiting approval'
    return true
  })
}
