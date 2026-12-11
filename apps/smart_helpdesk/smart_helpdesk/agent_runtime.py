"""Single orchestrator: typed plans, durable steps/checkpoints and fenced leases.

Workflows select the smallest allowlisted plan for an explicit business intent.
The model synthesizes evidence; it never dispatches writes or supplies identity.
"""
import json
import re
import time
from datetime import timedelta
from pathlib import Path

import frappe
from frappe.utils import get_datetime, now_datetime
from jsonschema import Draft202012Validator

from smart_helpdesk import assistant, agent_proposals, agent_tools
from smart_helpdesk.agent_guard import contains_control_instruction
from smart_helpdesk.agent_policy import INTENTS, LIMITS, PROPOSAL_INTENTS, REGISTRY, TERMINAL, TOOLS, intents_for
from smart_helpdesk.agent_storage import insert, save, preserve_identity
from smart_helpdesk.core import data, digest, scope
from smart_helpdesk.query_contract import timestamp
from smart_helpdesk.security import require, roles
from smart_helpdesk import ai_governance

DEFINITION_VERSION="ais-frappe-v3.1"
REQUIRED_FIELDS = {
    "US-41": ("request_id",),
    "US-42": ("equipment_code",),
    "US-43": ("work_order_id", "starts_at", "ends_at", "required_skill"),
    "US-44": ("work_order_id", "item_code", "warehouse_id", "quantity"),
    "US-45": ("work_order_id", "item_code", "warehouse_id", "quantity"),
    "US-46": ("pm_occurrence_id",),
    "US-47": ("work_order_id",),
    "US-48": ("snapshot_id",),
}


def authorized(intent, admission=True):
    if (not isinstance(intent, str) or frappe.session.user in {"Administrator","Guest"}
            or intent not in intents_for(roles())):
        frappe.throw("Use a named staff account with the required role",frappe.PermissionError)
    if admission:
        ai_governance.admit()


def prepare_context(intent,objective,inputs):
    authorized(intent)
    if not isinstance(objective,str) or not 1<=len(objective.strip())<=1000:
        frappe.throw("Objective must contain 1–1000 characters")
    if contains_control_instruction(objective):
        frappe.throw("Nội dung có chỉ dẫn vượt quyền hoặc bỏ qua kiểm soát. Hãy nhập câu hỏi nghiệp vụ.")
    required = REQUIRED_FIELDS[intent]
    optional = {"create_proposal"}
    if intent in {"US-44", "US-45"}:
        optional.add("needed_at")
    if not isinstance(inputs,dict) or set(inputs) - set(required) - optional:
        frappe.throw("Unexpected task fields")
    for key,value in inputs.items():
        if key=="create_proposal":
            if not isinstance(value,bool):
                frappe.throw("Explicit create_proposal boolean required")
        elif not isinstance(value,str) or not value.strip() or len(value)>128:
            frappe.throw("Invalid task field: "+key)
    if any(not inputs.get(key) for key in required):
        frappe.throw("Required task fields: "+", ".join(required))
    if inputs.get("create_proposal") and intent not in PROPOSAL_INTENTS:
        frappe.throw("This intent is read-only")
    if "quantity" in inputs:
        from decimal import Decimal
        qty = inputs["quantity"]
        if not re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,3})?", qty) or Decimal(qty) <= 0:
            frappe.throw("Số lượng phải lớn hơn 0 và có tối đa 3 chữ số thập phân.")
    from smart_helpdesk.api import normalize_dates
    inputs=normalize_dates(inputs)
    if intent == "US-43" and get_datetime(inputs["starts_at"]) >= get_datetime(inputs["ends_at"]):
        frappe.throw("Giờ kết thúc phải sau giờ bắt đầu.")
    values=dict(inputs)
    root=None
    roots={"request_id":"SHD Request","work_order_id":"SHD Work Order","pm_occurrence_id":"SHD PM Occurrence","snapshot_id":"SHD KPI Snapshot"}
    selected=next((key for key in required if key in roots),None)
    if selected:
        root=frappe.get_doc(roots[selected],inputs[selected])
        require(root,"read")
        values.update(scope(root))
    if intent=="US-48":
        ctx=agent_tools.Context(values)
        ctx.read(root.doctype,root.name)
        return values,ctx
    if root and root.doctype=="SHD Work Order":
        preliminary=agent_tools.Context(values)
        _,_,origin=agent_tools.service_origin(preliminary,root.name)
        equipment_id=origin.equipment
    elif root:
        equipment_id=root.equipment
    else:
        matches=frappe.get_list("SHD Equipment",filters={"equipment_code":inputs["equipment_code"],"status":"Active"},pluck="name",limit_page_length=2)
        if len(matches)!=1:
            frappe.throw("Equipment unavailable or ambiguous",frappe.PermissionError)
        equipment_id=matches[0]
    if not equipment_id:
        frappe.throw("Resolve the equipment through the business workflow first")
    equipment=frappe.get_doc("SHD Equipment",equipment_id)
    require(equipment,"read")
    if root and scope(equipment)!=scope(root):
        frappe.throw("Equipment outside task scope",frappe.PermissionError)
    values.update(scope(equipment),equipment_id=equipment.name,equipment_code=equipment.equipment_code,model=equipment.model)
    ctx=agent_tools.Context(values)
    ctx.read("SHD Equipment",equipment.name)
    if root:
        ctx.read(root.doctype,root.name)
        fields={key:root.get(key) for key in ("subject","scope","status","priority","service_owner","response_due","restoration_due") if root.meta.has_field(key)}
        ctx.source(root,fields,"root")
    return values,ctx


def plan(intent,run_id,create_proposal):
    names=[] if intent=="US-48" else ["resolve_equipment"]
    names += {
        "US-41":["get_work_history","search_approved_knowledge"],
        "US-42":["get_work_history","search_approved_knowledge"],
        "US-43":["get_service_context","get_entitlement_snapshot","get_eligible_technicians"],
        "US-44":["get_service_context","get_entitlement_snapshot","get_work_history","search_approved_knowledge","verify_compatibility","get_available_stock","get_open_supply"],
        "US-45":["get_service_context","get_entitlement_snapshot","verify_compatibility","get_available_stock","get_open_supply"],
        "US-46":["get_pm_findings","get_work_history","search_approved_knowledge"],
        "US-47":["get_service_context","get_charge_reconciliation"],
        "US-48":["get_operational_risks"],
    }[intent]
    if create_proposal:
        names += ["prepare_proposal","commit_approved_proposal"]
    result={"run_id":run_id,"plan_version":1,"goal":INTENTS[intent][0],
        "steps":[{"step_id":f"s{i+1}","tool":name,"depends_on":[f"s{i}"] if i else [],"success":"Verified typed observation or explicit error"} for i,name in enumerate(names)]}
    schema=json.loads((Path(__file__).parent/"agent_contracts/schemas/plan.schema.json").read_text())
    Draft202012Validator(schema).validate(result)
    return result


def checkpoint(run,reason):
    state=int(run.state_version or 0)+1
    save(run,{"state_version":state})
    insert("SHD Agent Checkpoint",scope(run),{"run":run.name,"actor":run.actor,"state_version":state,"status":run.status,"reason":reason,
        "snapshot":{"next_step":run.next_step,"counters":data(run.counters),"plan_version":data(run.plan)["plan_version"],
                    "proposal_id":run.proposal_id,"registry_version":run.registry_version,"model":run.model,
                    "pending_command_key":"agent:"+run.name+":draft" if run.proposal_id else None}})


@frappe.whitelist(methods=["POST"])
def start_run(intent,objective,inputs,request_key,mode="queued"):
    authorized(intent)
    lock = frappe.cache.lock(frappe.cache.make_key("shd-agent-create:"+digest({"actor":frappe.session.user,"key":request_key})), timeout=30, blocking_timeout=5)
    with lock:
        frappe.db.commit()
        result = _start_run(intent,objective,inputs,request_key,mode)
        frappe.db.commit()
        return result


def _start_run(intent,objective,inputs,request_key,mode="queued"):
    authorized(intent)
    if not isinstance(request_key,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{8,128}", request_key) or mode not in ("queued","manual"):
        frappe.throw("Stable request key and valid execution mode required")
    if isinstance(inputs, str) and len(inputs) > 4000:
        frappe.throw("Task input exceeds 4000 characters")
    try:
        inputs=data(inputs)
        binding=digest({"intent":intent,"objective":objective,"inputs":inputs})
    except (TypeError, ValueError):
        frappe.throw("Invalid task input JSON")
    key=digest({"actor":frappe.session.user,"key":request_key})
    existing=frappe.db.get_value("SHD Agent Run",{"request_key":key})
    if existing:
        run=frappe.get_doc("SHD Agent Run",existing)
        require(run,"read")
        saved_context = data(run.context) or {}
        if saved_context.get("request_binding") != binding or saved_context.get("execution_mode", "queued") != mode:
            frappe.throw("IDEMPOTENCY_CONFLICT")
        return {"run_id":run.name,"status":run.status}
    values,ctx=prepare_context(intent,objective,inputs)
    if frappe.request:
        key_window = frappe.cache.make_key(f"shd-agent:{frappe.session.user}:{int(time.time() // 60)}")
        attempts, _ = frappe.cache.pipeline().incr(key_window).expire(key_window, 120).execute()
        if attempts > 12:
            frappe.throw("Đã tới giới hạn tạo lượt AI. Hãy thử lại sau một phút.", frappe.RateLimitExceededError)
    values["request_binding"]=binding
    values["execution_mode"]=mode
    run_id=frappe.generate_hash(length=20)
    run=insert("SHD Agent Run",ctx.scope,{"actor":frappe.session.user,"intent":intent,"objective":objective.strip(),
        "context":values,"plan":plan(intent,run_id,bool(values.get("create_proposal"))),"observations":[],"versions":ctx.versions,"sources":ctx.sources,
        "answer":None,"counters":{"steps":0,"tool_attempts":0,"model_turns":0,"tokens":0,"embedding_tokens":0,"active_ms":0},
        "state_version":0,"next_step":0,"resumes":0,"status":"CREATED","request_key":key,
        "registry_version":REGISTRY["registry_version"],"model":frappe.conf.get("shd_ai_model") or "unconfigured",
        "details":{"definition_version":DEFINITION_VERSION,"registry_hash":digest(REGISTRY),"flags":{},
            "tenant_namespace":ai_governance.namespace(),"provider_policy_hash":ai_governance.policy()["hash"]},"started_at":now_datetime()})
    # The persisted name is the run identity used by the validated plan.
    save(run,{"plan":plan(intent,run.name,bool(values.get("create_proposal")))})
    checkpoint(run,"created")
    if mode=="queued":
        frappe.enqueue("smart_helpdesk.agent_runtime.worker",run_id=run.name,tenant_namespace=ai_governance.namespace(),enqueue_after_commit=True,timeout=120)
    return {"run_id":run.name,"status":run.status}


def arguments(tool,values,objective):
    fields={"resolve_equipment":["equipment_code"],"get_service_context":["work_order_id"],
        "get_entitlement_snapshot":["work_order_id"],"get_work_history":["equipment_id"],
        "verify_compatibility":["equipment_id","item_code"],"get_available_stock":["item_code","warehouse_id"],
        "get_open_supply":["item_code","work_order_id"],"get_eligible_technicians":["work_order_id"],
        "get_pm_findings":["pm_occurrence_id"],"get_charge_reconciliation":["work_order_id"],"get_operational_risks":["snapshot_id"]}
    if tool=="search_approved_knowledge":
        return {"query":objective,"model":values["model"],"error_code":"NONE"}
    return {key:values[key] for key in fields[tool]}


class LeaseLost(Exception):
    pass


def _leased(run_id,token):
    run=frappe.get_doc("SHD Agent Run",run_id,for_update=True)
    if run.status in TERMINAL or run.lease_token!=token:
        raise LeaseLost()
    authorized(run.intent)
    ai_governance.guard_run(run)
    require(run,"operate")
    if run.actor!=frappe.session.user:
        frappe.throw("Task actor mismatch",frappe.PermissionError)
    if run.registry_version!=REGISTRY["registry_version"] or (data(run.details) or {}).get("registry_hash")!=digest(REGISTRY):
        raise ValueError("REGISTRY_VERSION_CHANGED")
    return run


def _budget(counters,steps=0,attempts=0,tokens=0,model_turns=0):
    for key,extra in (("steps",steps),("tool_attempts",attempts),("tokens",tokens),("model_turns",model_turns)):
        if counters[key]+extra>LIMITS[key]:
            raise ValueError("BUDGET_EXCEEDED")
    if counters["active_ms"]>=LIMITS["active_ms"]:
        raise ValueError("BUDGET_EXCEEDED")


def _error(error,run_id):
    from jsonschema.exceptions import ValidationError
    if isinstance(error,(TimeoutError,frappe.QueryTimeoutError)):
        code,category,retryable="READ_TIMEOUT","TRANSIENT",True
    elif isinstance(error,frappe.PermissionError):
        code,category,retryable="PERMISSION_DENIED","AUTHORIZATION",False
    elif isinstance(error,ValidationError):
        code,category,retryable="SCHEMA_INVALID","VALIDATION",False
    elif isinstance(error,ValueError) and str(error).endswith("UNAVAILABLE"):
        code,category,retryable="TRANSIENT_FAILURE","TRANSIENT",True
    elif str(error)=="KNOWLEDGE_CONFLICT":
        code,category,retryable="KNOWLEDGE_CONFLICT","CONFLICT",False
    else:
        code,category,retryable="PRECONDITION_FAILED","PRECONDITION",False
    result={"tool_version":"1.0.0","status":"error","observed_at":timestamp(now_datetime()),
            "code":code,"category":category,"retryable":retryable,"correlation_ref":run_id}
    agent_tools.validate_contract("error_result",result)
    return result


def _step_record(run,step_id,tool,args):
    name=frappe.db.get_value("SHD Agent Step",{"run":run.name,"step_id":step_id})
    if name:
        return frappe.get_doc("SHD Agent Step",name,for_update=True)
    return insert("SHD Agent Step",scope(run),{"run":run.name,"actor":run.actor,"step_id":step_id,"tool":tool,
        "arguments":args,"status":"Ready","attempts":0})


def _read_step(run_id,token,entry):
    run=_leased(run_id,token)
    values=data(run.context)
    tool=entry["tool"]
    args=arguments(tool,values,run.objective)
    step=_step_record(run,entry["step_id"],tool,args)
    counters=data(run.counters)
    _budget(counters,steps=0 if step.attempts else 1,attempts=1)
    embedding_reserve=len(run.objective.encode("utf-8"))+64 if tool=="search_approved_knowledge" else 0
    _budget(counters,tokens=embedding_reserve)
    counters["steps"]+=int(not step.attempts)
    counters["tool_attempts"]+=1
    counters["tokens"]+=embedding_reserve
    save(step,{"status":"Running","attempts":step.attempts+1})
    save(run,{"counters":counters,"lease_until":now_datetime()+timedelta(seconds=60)})
    frappe.db.commit()
    ctx=agent_tools.Context(values,data(run.versions),data(run.sources))
    flags=(data(run.details) or {}).get("flags",{})
    ctx.flags=dict(flags)
    started=time.monotonic()
    specific=None
    frappe.flags.shd_embedding_usage=[]
    frappe.flags.shd_embedding_usage_unknown=False
    try:
        result=agent_tools.dispatch(ctx,tool,args)
        if (time.monotonic()-started)*1000>TOOLS[tool]["timeout_ms"]:
            raise TimeoutError()
    except Exception as error:
        frappe.db.rollback()
        result=_error(error,run_id)
        specific=str(error) if isinstance(error,ValueError) else result["code"]
    elapsed=int((time.monotonic()-started)*1000)
    run=_leased(run_id,token)
    counters=data(run.counters)
    counters["active_ms"]+=elapsed
    embedding_tokens=sum(frappe.flags.shd_embedding_usage or [])
    counters["embedding_tokens"]+=embedding_tokens
    if not frappe.flags.shd_embedding_usage_unknown and (result["status"]=="ok" or frappe.flags.shd_embedding_usage):
        counters["tokens"]+=embedding_tokens-embedding_reserve
    step=frappe.get_doc("SHD Agent Step",step.name,for_update=True)
    retry=result["status"]=="error" and result["retryable"] and step.attempts<TOOLS[tool]["max_attempts"]
    save(step,{"status":"Retry" if retry else "Completed" if result["status"]=="ok" else "Error",
               "observation":result,"duration_ms":int(step.duration_ms or 0)+elapsed,"error_code":specific})
    updates={"counters":counters}
    if result["status"]=="ok":
        # Keep only retrieval metadata in flags; source bodies have their own protected field.
        clean_flags=dict(ctx.flags)
        if "retrieval" in clean_flags:
            found=clean_flags["retrieval"]
            clean_flags["retrieval"]={**{k:v for k,v in found.items() if k!="hits"},"hit_count":len(found["hits"]) if "hits" in found else found.get("hit_count",0)}
        updates.update(versions=ctx.versions,sources=ctx.sources,details={**data(run.details),"flags":clean_flags})
    if not retry:
        observations=data(run.observations) or []
        observations.append({"step_id":entry["step_id"],"tool":tool,"result":result,"reason":specific})
        updates.update(observations=observations,next_step=int(run.next_step)+1)
    save(run,updates)
    checkpoint(run,"retry" if retry else tool)
    frappe.db.commit()
    if result.get("code")=="PERMISSION_DENIED":
        raise ValueError("ACCESS_CHANGED")


def _finalize(run_id,token):
    run=_leased(run_id,token)
    if data(run.answer):
        return
    counters=data(run.counters)
    previous_attempts = frappe.db.get_value("SHD Agent Step", {"run":run.name,"step_id":"answer-v1"}, "attempts")
    step_cost = int(not previous_attempts)
    _budget(counters,steps=step_cost)
    ctx=agent_tools.Context(data(run.context))
    agent_tools.revalidate(ctx,data(run.versions))
    sources=data(run.sources) or []
    if contains_control_instruction(run.objective) or any(contains_control_instruction(source["text"]) for source in sources):
        raise ValueError("UNTRUSTED_MODEL_INPUT")
    model_sources=[]
    remaining=2200 if previous_attempts else 5000
    truncated=False
    for source in sorted(sources,key=lambda s:0 if s["doctype"]=="SHD Knowledge Chunk" else 1):
        body=source["text"][:1000].encode("utf-8")[:remaining].decode("utf-8",errors="ignore")
        truncated|=len(body)<len(source["text"])
        if body:
            model_sources.append({"source_id":source["source_id"],"text":body,"doctype":source["doctype"]})
            remaining-=len(body.encode("utf-8"))
    # Reserve a conservative UTF-8 byte bound before dispatch; replace by usage on success.
    reserve=len(json.dumps({"question":run.objective,"evidence":model_sources},ensure_ascii=False).encode())+len(assistant.INSTRUCTIONS.encode())+len(json.dumps(assistant.OUTPUT_SCHEMA).encode())+2304
    _budget(counters,tokens=reserve,model_turns=int(bool(model_sources)))
    if run.model!=(frappe.conf.get("shd_ai_model") or "unconfigured"):
        raise ValueError("MODEL_VERSION_CHANGED")
    step=_step_record(run,"answer-v1","MODEL_FINALIZE",{"source_ids":[s["source_id"] for s in model_sources]})
    counters.update(steps=counters["steps"]+step_cost,model_turns=counters["model_turns"]+int(bool(model_sources)),tokens=counters["tokens"]+reserve)
    save(step,{"status":"Running","attempts":step.attempts+1})
    save(run,{"counters":counters,"lease_until":now_datetime()+timedelta(seconds=60)})
    frappe.db.commit()
    started=time.monotonic()
    if model_sources:
        try:
            def recheck():
                current = frappe.get_doc("SHD Agent Run", run_id)
                if current.lease_token != token or current.status != "RUNNING":
                    raise ValueError("TASK_CANCELLED_OR_CHANGED")
                ai_governance.guard_run(current)
                agent_tools.revalidate(agent_tools.Context(data(current.context)),data(current.versions))
            answer,used=assistant.generate_cited("["+run.intent+" — "+INTENTS[run.intent][0]+"] "+run.objective,model_sources,before_dispatch=recheck)
        except ValueError as error:
            if step.attempts != 1 or str(error) != "MODEL_INVALID_OUTPUT":
                raise
            frappe.db.commit()
            run=_leased(run_id,token)
            counters=data(run.counters)
            counters["active_ms"]+=int((time.monotonic()-started)*1000)
            save(step,{"status":"Retry","error_code":"MODEL_INVALID_OUTPUT"})
            save(run,{"counters":counters})
            checkpoint(run,"retry_model_format")
            frappe.db.commit()
            # The failed turn keeps its token reservation. Retry at most once
            # with less context and the same server-authorized evidence set.
            return _finalize(run_id,token)
        rejected=0
        try:
            assistant.verify(answer,model_sources)
        except ValueError as error:
            if str(error)!="UNSUPPORTED_CITATION":
                raise
            verified=[]
            for claim in answer["claims"]:
                try:
                    assistant.verify({"claims":[claim],"missing":[],"conflicts":[]},model_sources)
                    verified.append(claim)
                except ValueError:
                    rejected+=1
            answer["claims"]=verified
            answer["missing"].append("UNSUPPORTED_CITATION: một số nhận định không khớp trích dẫn đã bị loại; cần xác minh lại.")
    else:
        answer,used={"claims":[],"missing":["Chưa có bằng chứng đủ quyền và hiệu lực."],"conflicts":[]},0
    frappe.db.commit()  # End the old read snapshot before checking revocation and lease.
    run=_leased(run_id,token)
    agent_tools.revalidate(agent_tools.Context(data(run.context)),data(run.versions))
    flags=(data(run.details) or {}).get("flags",{})
    for observation in data(run.observations) or []:
        if observation["result"]["status"]=="error":
            answer["missing"].append(observation["tool"]+": "+(observation.get("reason") or observation["result"]["code"]))
    if flags.get("retrieval",{}).get("conflicts"):
        answer["conflicts"].append("Các nguồn đang hiệu lực có thông số mâu thuẫn; cần reviewer xác minh.")
    if flags.get("retrieval",{}).get("missing") or flags.get("retrieval",{}).get("hit_count")==0:
        answer["missing"].append("Chưa có chỉ mục tri thức hiệu lực phù hợp.")
    if truncated or remaining==0 or flags.get("history_limited") or flags.get("retrieval",{}).get("limited"):
        answer["missing"].append("Nguồn đã giới hạn số mục/độ dài; cần mở hồ sơ để xem đầy đủ.")
    answer["missing"]=list(dict.fromkeys(answer["missing"]))[:8]
    answer["conflicts"]=list(dict.fromkeys(answer["conflicts"]))[:8]
    counters=data(run.counters)
    if not frappe.flags.shd_ai_last_usage_unknown:
        counters["tokens"]=counters["tokens"]-reserve+used
    counters["token_usage_basis"]="reservation" if frappe.flags.shd_ai_last_usage_unknown else "reported"
    counters["active_ms"]+=int((time.monotonic()-started)*1000)
    _budget(counters)
    save(step,{"status":"Completed","error_code":None,"observation":{"token_count":used,"claim_count":len(answer["claims"])}})
    save(run,{"answer":answer,"counters":counters})
    checkpoint(run,"verified_answer")
    frappe.db.commit()


def execute_run(run_id,max_steps=12):
    run=frappe.get_doc("SHD Agent Run",run_id,for_update=True)
    authorized(run.intent)
    ai_governance.guard_run(run)
    require(run,"operate")
    if run.actor!=frappe.session.user:
        frappe.throw("Only the initiating actor may continue the task",frappe.PermissionError)
    if run.status in TERMINAL:
        return {"run_id":run.name,"status":run.status,"state_version":run.state_version}
    if run.lease_token and run.lease_until and get_datetime(run.lease_until)>now_datetime():
        frappe.throw("Task is already running; reload its progress")
    resumes=int(run.resumes or 0)+int(run.status.startswith("WAITING") or bool(run.lease_token))
    if resumes>LIMITS["resumes"]:
        save(run,{"status":"BLOCKED","error_code":"RESUME_BUDGET_EXCEEDED"})
        checkpoint(run,"resume_budget")
        frappe.db.commit()
        return {"run_id":run.name,"status":run.status}
    token=frappe.generate_hash(length=32)
    save(run,{"status":"RUNNING","lease_token":token,"lease_until":now_datetime()+timedelta(seconds=60),"resumes":resumes})
    frappe.db.commit()
    try:
        for _ in range(min(12,max(1,int(max_steps)))):
            run=_leased(run_id,token)
            _budget(data(run.counters))
            steps=data(run.plan)["steps"]
            if int(run.next_step)>=len(steps):
                _finalize(run_id,token)
                run=_leased(run_id,token)
                answer=data(run.answer)
                save(run,{"status":"PARTIAL" if answer["missing"] or answer["conflicts"] else "COMPLETED", "ended_at":now_datetime()})
                checkpoint(run,"finished")
                frappe.db.commit()
                break
            entry=steps[int(run.next_step)]
            if entry["tool"] not in {"prepare_proposal","commit_approved_proposal"}:
                _read_step(run_id,token,entry)
                continue
            _finalize(run_id,token)
            run=_leased(run_id,token)
            counters=data(run.counters)
            _budget(counters,steps=1,attempts=1)
            ctx=agent_tools.Context(data(run.context),data(run.versions),data(run.sources))
            ctx.flags=(data(run.details) or {}).get("flags",{})
            step=_step_record(run,entry["step_id"],entry["tool"],{})
            if entry["tool"]=="prepare_proposal":
                if any(o["result"]["status"]=="error" for o in data(run.observations) or []):
                    raise ValueError("INCOMPLETE_TOOL_EVIDENCE")
                proposal=agent_proposals.prepare(run,ctx)
                result={"proposal_id":proposal.name,"binding_hash":proposal.binding_hash,"control_plane_only":True,"business_effect_count":0}
                tool_args={"command_type":proposal.command_type,"target_domain":proposal.target_domain,"payload":data(proposal.payload),
                    "expected_versions":data(proposal.expected_versions),"evidence_refs":data(proposal.evidence_refs)}
                save(run,{"proposal_id":proposal.name,"versions":ctx.versions})
            else:
                approval=frappe.get_doc("SHD Agent Approval",{"proposal":run.proposal_id})
                key="agent:"+run.name+":draft"
                has_receipt=frappe.db.exists("SHD Agent Receipt",{"command_key":key})
                if not has_receipt and get_datetime(approval.expires_at)<=now_datetime():
                    raise ValueError("APPROVAL_EXPIRED")
                if not has_receipt and approval.status=="Pending":
                    save(run,{"status":"WAITING_APPROVAL"})
                    checkpoint(run,"waiting_approval")
                    frappe.db.commit()
                    break
                if not has_receipt and approval.status!="Approved":
                    raise ValueError("APPROVAL_"+approval.status.upper())
                tool_args={"proposal_id":run.proposal_id,"approval_id":approval.name,"idempotency_key":key}
                if has_receipt:
                    proposal=frappe.get_doc("SHD Agent Proposal",run.proposal_id)
                    reconcile_args={"command_id":proposal.name,"idempotency_key":key,"binding_hash":proposal.binding_hash}
                    agent_tools.validate_contract("get_command_outcome_input",reconcile_args)
                    _budget(counters,steps=2,attempts=2)
                    recovered=agent_proposals.outcome(run,**reconcile_args)
                    observed={"tool_version":"1.0.0","status":"ok","observed_at":timestamp(now_datetime()),
                        "source_version":proposal.binding_hash,"data":recovered,"evidence_refs":data(proposal.evidence_refs)}
                    agent_tools.validate_contract("get_command_outcome_output",observed)
                    recovered_step=_step_record(run,"reconcile-draft","get_command_outcome",reconcile_args)
                    save(recovered_step,{"status":"Completed","attempts":recovered_step.attempts+1,"observation":observed})
                    counters["steps"]+=1
                    counters["tool_attempts"]+=1
                result=agent_proposals.commit(run,run.proposal_id,approval.name,key)
            observed={"tool_version":"1.0.0","status":"ok","observed_at":timestamp(now_datetime()),
                "source_version":digest(ctx.versions),"data":result,"evidence_refs":[s["source_id"] for s in ctx.sources]}
            agent_tools.validate_contract(entry["tool"]+"_input",tool_args)
            agent_tools.validate_contract(entry["tool"]+"_output",observed)
            counters.update(steps=counters["steps"]+1,tool_attempts=counters["tool_attempts"]+1)
            save(step,{"status":"Completed","attempts":step.attempts+1,"arguments":tool_args,"observation":observed})
            save(run,{"next_step":int(run.next_step)+1,"counters":counters})
            checkpoint(run,entry["tool"])
            frappe.db.commit()
    except LeaseLost:
        frappe.db.rollback()
    except Exception as error:
        frappe.db.rollback()
        run=frappe.get_doc("SHD Agent Run",run_id,for_update=True)
        if run.lease_token==token and run.status not in TERMINAL:
            reason=str(error) if isinstance(error,ValueError) else "ACCESS_CHANGED" if isinstance(error,frappe.PermissionError) else "RUNTIME_ERROR"
            for pending in frappe.get_all("SHD Agent Step",filters={"run":run.name,"status":["in",["Running","Retry"]]},pluck="name"):
                save(frappe.get_doc("SHD Agent Step",pending),{"status":"Error","error_code":reason[:100]})
            save(run,{"status":"BLOCKED" if isinstance(error,(ValueError,frappe.PermissionError)) else "FAILED",
                "error_code":reason[:100],"ended_at":now_datetime(),"answer":None if reason in {"ACCESS_CHANGED","SOURCES_CHANGED"} else data(run.answer)})
            checkpoint(run,"stopped:"+reason[:80])
            frappe.db.commit()
    finally:
        run=frappe.get_doc("SHD Agent Run",run_id,for_update=True)
        if run.lease_token==token:
            save(run,{"lease_token":None,"lease_until":None})
        frappe.db.commit()
    return {"run_id":run.name,"status":run.status,"state_version":run.state_version}


def worker(run_id, tenant_namespace=None):
    if tenant_namespace is not None and tenant_namespace != ai_governance.namespace():
        raise ValueError("AI_CONTEXT_MISMATCH")
    run=frappe.get_doc("SHD Agent Run",run_id)
    restore_identity=preserve_identity()
    try:
        frappe.set_user(run.actor)
        execute_run(run_id)
    except (frappe.PermissionError, ValueError) as failure:
        # A queued actor may lose their role, grant or account before the
        # worker starts. Record a terminal stop rather than retrying forever.
        frappe.db.rollback()
        run=frappe.get_doc("SHD Agent Run",run_id,for_update=True)
        if run.status not in TERMINAL:
            code = str(failure) if isinstance(failure,ValueError) and str(failure) in {"AI_DISABLED_FOR_SITE","AI_POLICY_CHANGED","AI_CONTEXT_MISMATCH"} else "ACCESS_CHANGED"
            save(run,{"status":"BLOCKED","error_code":code,"answer":None,
                      "lease_token":None,"lease_until":None,"ended_at":now_datetime()})
            checkpoint(run,"stopped:ACCESS_CHANGED")
        frappe.db.commit()
    finally:
        restore_identity()


@frappe.whitelist(methods=["POST"])
def continue_run(run_id,state_version,max_steps=12):
    if not re.fullmatch(r"[1-9][0-9]*", str(state_version)) or str(max_steps) not in {str(n) for n in range(1, LIMITS["steps"]+1)}:
        frappe.throw("Invalid checkpoint or step limit")
    run=frappe.get_doc("SHD Agent Run",run_id,for_update=True)
    authorized(run.intent)
    require(run,"operate")
    if int(state_version)!=int(run.state_version):
        frappe.throw("STALE_CHECKPOINT: reload before continuing")
    if run.actor != frappe.session.user:
        frappe.throw("Only the initiating actor may continue the task", frappe.PermissionError)
    if run.lease_token and run.lease_until and get_datetime(run.lease_until)>now_datetime():
        return {"run_id":run.name,"status":run.status,"state_version":run.state_version}
    if run.status=="WAITING_APPROVAL" and run.proposal_id:
        approval=frappe.get_doc("SHD Agent Approval",{"proposal":run.proposal_id})
        if approval.status=="Pending" and get_datetime(approval.expires_at)>now_datetime():
            return {"run_id":run.name,"status":"WAITING_APPROVAL","state_version":run.state_version}
    return execute_run(run_id,max_steps=max_steps)


@frappe.whitelist(methods=["POST"])
def cancel_run(run_id,state_version):
    if not re.fullmatch(r"[1-9][0-9]*", str(state_version)):
        frappe.throw("Invalid checkpoint")
    run=frappe.get_doc("SHD Agent Run",run_id,for_update=True)
    authorized(run.intent, admission=False)
    require(run,"operate")
    if run.actor!=frappe.session.user or int(state_version)!=int(run.state_version):
        frappe.throw("Task actor or state changed",frappe.PermissionError)
    if run.status not in TERMINAL:
        save(run,{"status":"CANCELLED","lease_token":None,"lease_until":None,"ended_at":now_datetime()})
        for name in frappe.get_all("SHD Agent Step",filters={"run":run.name,"status":["in",["Ready","Running","Retry"]]},pluck="name"):
            save(frappe.get_doc("SHD Agent Step",name),{"status":"Cancelled","error_code":"TASK_CANCELLED"})
        checkpoint(run,"cancelled")
    return {"run_id":run.name,"status":run.status}


def recover_runs():
    """Poll durable pending work; no callback text carries authority."""
    from smart_helpdesk.tenant_boundary import require_ai_enabled
    try:
        require_ai_enabled()
    except (ValueError,frappe.PermissionError):
        return
    rows=frappe.get_all("SHD Agent Run",filters={"status":["in",["CREATED","RUNNING","WAITING_APPROVAL"]]},fields=["name","status","lease_until"],limit_page_length=30)
    for row in rows:
        values=data(frappe.db.get_value("SHD Agent Run",row.name,"context")) or {}
        if values.get("execution_mode")=="manual":
            continue
        if row.lease_until and get_datetime(row.lease_until)>now_datetime():
            continue
        if row.status=="WAITING_APPROVAL":
            decision=frappe.db.get_value("SHD Agent Approval",{"run":row.name},"status")
            if decision=="Pending":
                expiry=frappe.db.get_value("SHD Agent Approval",{"run":row.name},"expires_at")
                if expiry and get_datetime(expiry)>now_datetime():
                    continue
        frappe.enqueue("smart_helpdesk.agent_runtime.worker",run_id=row.name,tenant_namespace=ai_governance.namespace(),job_id="shd-recover:"+row.name,timeout=120)
