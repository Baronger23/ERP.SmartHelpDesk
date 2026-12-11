"""Exact-content approval and one-effect draft commits. No ledger tools."""
from datetime import timedelta
from decimal import Decimal

import frappe
from frappe.utils import get_datetime, now_datetime

from smart_helpdesk.agent_policy import REGISTRY
from smart_helpdesk.agent_storage import insert, save, preserve_identity
from smart_helpdesk.agent_tools import Context, revalidate, validate_contract
from smart_helpdesk.core import data, digest, number, scope
from smart_helpdesk.security import require, roles
from smart_helpdesk import ai_governance


def binding(proposal):
    tenant = (data(proposal.details) or {}).get("tenant_namespace")
    return digest({**({"tenant_namespace":tenant} if tenant else {}), "actor":proposal.actor,"scope":scope(proposal),"run":proposal.run,
        "command_type":proposal.command_type,"target_domain":proposal.target_domain,
        "payload":data(proposal.payload),"versions":data(proposal.expected_versions),
        "evidence":data(proposal.evidence_refs),"execution":(data(proposal.details) or {}).get("execution"),
        "expires_at":str(get_datetime(proposal.expires_at)),"registry":REGISTRY["registry_version"]})


def prepare(run,ctx):
    values=data(run.context)
    if ctx.flags.get("retrieval",{}).get("conflicts") or data(run.answer).get("conflicts"):
        raise ValueError("KNOWLEDGE_CONFLICT")
    if any("UNSUPPORTED_CITATION" in value for value in data(run.answer).get("missing",[])):
        raise ValueError("UNSUPPORTED_EVIDENCE")
    observations={row["tool"]:row["result"]["data"] for row in data(run.observations) or [] if row["result"]["status"]=="ok"}
    execution={"needed_at":values.get("needed_at") or str((now_datetime()+timedelta(days=3)).date())}
    reason_ref=ctx.sources[0]["source_id"] if ctx.sources else None
    if not reason_ref:
        raise ValueError("EVIDENCE_REQUIRED")
    if run.intent in {"US-44","US-45"}:
        work=ctx.read("SHD Work Order",values["work_order_id"])
        if work.status in {"Closed","Cancelled","Customer accepted","Technically complete"}:
            raise ValueError("OPEN_WORK_ORDER_REQUIRED")
        compatible=observations.get("verify_compatibility",{})
        stock=observations.get("get_available_stock",{})
        supply=observations.get("get_open_supply",{})
        if compatible.get("compatibility")!="VERIFIED" or not stock or "orders" not in supply:
            raise ValueError("MATERIAL_EVIDENCE_INCOMPLETE")
        qty=number(values["quantity"])
        unit=frappe.db.get_value("Item",values["item_code"],"stock_uom")
        if frappe.db.get_value("UOM",unit,"must_be_whole_number") and qty!=qty.to_integral_value():
            raise ValueError("WHOLE_QUANTITY_REQUIRED")
        if run.intent=="US-44":
            if Decimal(stock["available_qty"])<qty:
                raise ValueError("INSUFFICIENT_STOCK")
            command,domain="MATERIAL_ALLOCATION_DRAFT","M05"
        else:
            names=frappe.get_list("SHD Demand",filters={"work_order":values["work_order_id"],"item":values["item_code"],
                "warehouse":values["warehouse_id"],"status":["not in",["Cancelled","Fulfilled"]]},pluck="name",limit_page_length=2)
            if len(names)!=1:
                raise ValueError("EXACT_EXISTING_DEMAND_REQUIRED")
            demand=ctx.read("SHD Demand",names[0])
            if demand.material_request:
                raise ValueError("EXISTING_MATERIAL_REQUEST_REVIEW_REQUIRED")
            if Decimal(str(demand.quantity))!=qty:
                raise ValueError("DEMAND_QUANTITY_MISMATCH")
            qty=max(Decimal(0),qty-Decimal(stock["available_qty"])-sum((Decimal(o["remaining_qty"]) for o in supply["orders"]),Decimal(0)))
            if qty<=0:
                raise ValueError("NO_NET_SHORTAGE")
            execution["demand_id"]=demand.name
            command,domain="MATERIAL_REQUEST_DRAFT","M06"
        payload={"work_order_id":values["work_order_id"],"equipment_id":values["equipment_id"],
                 "item_code":values["item_code"],"warehouse_id":values["warehouse_id"],"quantity":str(qty),"uom":unit,"reason_ref":reason_ref}
    elif run.intent=="US-46":
        occurrence=ctx.read("SHD PM Occurrence",values["pm_occurrence_id"])
        source=frappe.db.get_value("SHD Work Source",{"pm_occurrence":occurrence.name})
        if not source:
            raise ValueError("WORK_SOURCE_REQUIRED")
        ctx.read("SHD Work Source",source)
        findings=observations.get("get_pm_findings",{}).get("findings",[])
        if not findings:
            raise ValueError("NO_FINDINGS")
        command,domain="WORK_ORDER_DRAFT","M03"
        payload={"work_source_id":source,"equipment_id":values["equipment_id"],"package_key":"FOLLOWUP-"+findings[0]["finding_id"],
                 "generation_version":"1","reason_ref":reason_ref}
    elif run.intent=="US-41":
        command,domain="TRIAGE_RECOMMENDATION","M02"
        payload={"request_id":values["request_id"],"recommendation_ref":run.name,"reason_ref":reason_ref}
    elif run.intent=="US-43":
        eligible=observations.get("get_eligible_technicians",{}).get("eligible",[])
        if not eligible:
            raise ValueError("NO_ELIGIBLE_TECHNICIAN")
        command,domain="DISPATCH_RECOMMENDATION","M03"
        payload={"work_order_id":values["work_order_id"],"eligible_technician_id":eligible[0]["user_id"],
                 "slot_ref":eligible[0]["slot_ref"],"reason_ref":reason_ref}
        execution.update(starts_at=values["starts_at"],ends_at=values["ends_at"],required_skill=values["required_skill"])
    else:
        raise ValueError("DRAFT_NOT_ALLOWED_FOR_INTENT")
    revalidate(Context(values),ctx.versions)
    args={"command_type":command,"target_domain":domain,"payload":payload,
          "expected_versions":dict(ctx.versions),"evidence_refs":[s["source_id"] for s in ctx.sources]}
    validate_contract("prepare_proposal_input",args)
    existing=frappe.db.get_value("SHD Agent Proposal",{"run":run.name})
    if existing:
        return frappe.get_doc("SHD Agent Proposal",existing)
    proposal=insert("SHD Agent Proposal",scope(run),{"actor":run.actor,"run":run.name,**args,
        "binding_hash":"pending","expires_at":now_datetime()+timedelta(seconds=REGISTRY["approval_ttl_seconds"]),
        "details":{"execution":execution,"tenant_namespace":ai_governance.namespace()},"status":"Pending"})
    save(proposal,{"binding_hash":binding(proposal)})
    insert("SHD Agent Approval",scope(run),{"actor":run.actor,"run":run.name,"proposal":proposal.name,
        "binding_hash":proposal.binding_hash,"expires_at":proposal.expires_at,"status":"Pending","consumed":0})
    return proposal


def actor_revalidation(run,proposal,lock=False):
    restore_identity=preserve_identity()
    try:
        frappe.set_user(run.actor)
        ai_governance.guard_run(run)
        if (data(proposal.details) or {}).get("tenant_namespace") not in (None, ai_governance.namespace()):
            raise ValueError("AI_CONTEXT_MISMATCH")
        account=frappe.get_doc("User",run.actor,for_update=lock)
        from smart_helpdesk.agent_policy import intents_for
        if not account.enabled or run.intent not in intents_for(roles()):
            frappe.throw("Task actor no longer has permission",frappe.PermissionError)
        require(run,"operate")
        values=data(run.context)
        revalidate(Context(values),data(proposal.expected_versions),lock=lock)
        if binding(proposal)!=proposal.binding_hash or get_datetime(proposal.expires_at)<=now_datetime():
            raise ValueError("STALE_OR_EXPIRED_APPROVAL")
    finally:
        restore_identity()


@frappe.whitelist(methods=["POST"])
def decide(proposal_id,binding_hash,decision,reason):
    if decision != "Revoke":
        from smart_helpdesk.tenant_boundary import require_ai_enabled
        require_ai_enabled()
    if frappe.session.user=="Administrator" or "AIS Service Manager" not in roles():
        frappe.throw("Named service manager approval required",frappe.PermissionError)
    proposal=frappe.get_doc("SHD Agent Proposal",proposal_id)
    run=frappe.get_doc("SHD Agent Run",proposal.run,for_update=True)
    proposal=frappe.get_doc("SHD Agent Proposal",proposal_id,for_update=True)
    require(proposal,"operate")
    approval=frappe.get_doc("SHD Agent Approval",{"proposal":proposal_id},for_update=True)
    if proposal.actor==frappe.session.user:
        frappe.throw("The requester cannot approve their own proposal",frappe.PermissionError)
    if decision not in ("Approve","Reject","Revoke") or not isinstance(reason,str) or not 1 <= len(reason.strip()) <= 1000:
        frappe.throw("Explicit decision and reason required")
    if run.status in {"CANCELLED","BLOCKED","FAILED"} or approval.consumed:
        frappe.throw("Task is terminal or approval is already consumed")
    if binding_hash!=proposal.binding_hash or binding(proposal)!=binding_hash:
        frappe.throw("STALE_APPROVAL: reviewed content changed")
    target={"Approve":"Approved","Reject":"Rejected","Revoke":"Revoked"}[decision]
    if approval.status==target:
        return {"proposal":proposal_id,"status":target}
    if approval.status not in ({"Pending","Approved"} if decision=="Revoke" else {"Pending"}):
        frappe.throw("Decision is immutable; create a revised proposal")
    if decision=="Approve":
        actor_revalidation(run,proposal,lock=True)
    save(approval,{"status":target,"approver":frappe.session.user,"decided_at":now_datetime(),"reason":reason.strip()})
    save(proposal,{"status":target})
    # Continue as the initiating actor after the manager's transaction commits.
    # Manual plans still continue only when the requester clicks the next step.
    if (data(run.context) or {}).get("execution_mode", "queued") == "queued":
        frappe.enqueue("smart_helpdesk.agent_runtime.worker", run_id=run.name,
                       tenant_namespace=ai_governance.namespace(),enqueue_after_commit=True, timeout=120)
    return {"proposal":proposal_id,"status":target,"run":run.name}


def commit(run,proposal_id,approval_id,idempotency_key):
    validate_contract("commit_approved_proposal_input",{"proposal_id":proposal_id,"approval_id":approval_id,"idempotency_key":idempotency_key})
    if frappe.session.user!=run.actor:
        frappe.throw("Only the task actor may commit the reviewed draft",frappe.PermissionError)
    proposal=frappe.get_doc("SHD Agent Proposal",proposal_id,for_update=True)
    require(proposal,"operate")
    if proposal.run!=run.name or binding(proposal)!=proposal.binding_hash:
        raise ValueError("IDEMPOTENCY_CONFLICT")
    receipt_name=frappe.db.get_value("SHD Agent Receipt",{"command_key":idempotency_key})
    if receipt_name:
        receipt=frappe.get_doc("SHD Agent Receipt",receipt_name,for_update=True)
        if receipt.actor!=run.actor or receipt.proposal!=proposal_id or receipt.binding_hash!=proposal.binding_hash:
            raise ValueError("IDEMPOTENCY_CONFLICT")
        require(receipt,"read")
        return data(receipt.result)
    ai_governance.guard_run(run)
    approval=frappe.get_doc("SHD Agent Approval",approval_id,for_update=True)
    if approval.proposal!=proposal.name or approval.binding_hash!=proposal.binding_hash or approval.status!="Approved" or approval.consumed:
        raise ValueError("APPROVAL_REQUIRED")
    approver=frappe.get_doc("User",approval.approver,for_update=True)
    if not approver.enabled or "AIS Service Manager" not in frappe.get_roles(approval.approver):
        raise ValueError("APPROVER_AUTHORITY_REVOKED")
    restore_identity=preserve_identity()
    try:
        frappe.set_user(approval.approver)
        require(proposal,"operate")
    finally:
        restore_identity()
    actor_revalidation(run,proposal,lock=True)
    payload=data(proposal.payload)
    if proposal.command_type=="MATERIAL_REQUEST_DRAFT":
        from smart_helpdesk.api import execute
        result=execute("requisition",{"demand":data(proposal.details)["execution"]["demand_id"]},idempotency_key)
        if not result.get("material_request"):
            raise ValueError("NO_NET_SHORTAGE")
        doc=frappe.get_doc("Material Request",result["material_request"])
        if doc.docstatus!=0 or sum(Decimal(str(i.qty)) for i in doc.items)!=Decimal(payload["quantity"]):
            raise ValueError("DRAFT_CONTENT_CHANGED")
    else:
        doc=insert("SHD Agent Draft",scope(run),{"actor":run.actor,"run":run.name,"proposal":proposal.name,
            "title":"Đề nghị đã duyệt — "+proposal.command_type,"command_type":proposal.command_type,"target_domain":proposal.target_domain,
            "work_order":payload.get("work_order_id"),"work_source":payload.get("work_source_id"),"item":payload.get("item_code"),
            "warehouse":payload.get("warehouse_id"),"quantity":payload.get("quantity"),"payload":payload,
            "binding_hash":proposal.binding_hash,"status":"Draft"})
    result={"command_state":"APPLIED","command_id":proposal.name,"idempotency_key":idempotency_key,
            "binding_hash":proposal.binding_hash,"effect_count":1,"document_id":doc.name,"docstatus":0}
    receipt=insert("SHD Agent Receipt",scope(run),{"actor":run.actor,"run":run.name,"proposal":proposal.name,
        "command_key":idempotency_key,"binding_hash":proposal.binding_hash,"result":result,"status":"Applied"})
    save(approval,{"consumed":1})
    save(proposal,{"status":"Applied","details":{**(data(proposal.details) or {}),"result_doctype":doc.doctype,"receipt":receipt.name}})
    return result


def outcome(run,command_id,idempotency_key,binding_hash):
    name=frappe.db.get_value("SHD Agent Receipt",{"command_key":idempotency_key})
    if not name:
        return {"command_state":"NOT_FOUND","command_id":command_id}
    doc=frappe.get_doc("SHD Agent Receipt",name)
    require(doc,"read")
    if doc.run!=run.name or doc.actor!=run.actor or doc.proposal!=command_id or doc.binding_hash!=binding_hash:
        raise ValueError("IDEMPOTENCY_CONFLICT")
    return {"command_state":"APPLIED","receipt":data(doc.result)}
