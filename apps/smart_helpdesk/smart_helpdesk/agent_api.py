"""Live-authorized views for the staff agent, approvals and knowledge UI."""
import frappe
from frappe.utils import get_datetime, now_datetime

from smart_helpdesk.agent_policy import INTENTS, intents_for, staff_intents_for
from smart_helpdesk.core import data, scope
from smart_helpdesk.security import require, roles


def staff():
    if not staff_intents_for(frappe.session.user, roles()):
        frappe.throw("Sign in with a named staff demo account",frappe.PermissionError)


def _list(doctype,fields,limit=50):
    return frappe.get_list(doctype,fields=fields,order_by="creation desc",limit_page_length=limit)


@frappe.whitelist()
def catalog():
    staff()
    allowed=intents_for(roles())
    output={"user":frappe.session.user,"intents":[{"id":key,"label":INTENTS[key][0]} for key in INTENTS if key in allowed],
        "equipment":_list("SHD Equipment",["name","equipment_code","model","customer","site"]),
        "work_orders":_list("SHD Work Order",["name","scope","status","customer","technician"]),
        "requests":_list("SHD Request",["name","subject","status","customer"]),
        "pm_occurrences":_list("SHD PM Occurrence",["name","equipment","period_key","status"]),
        "snapshots":_list("SHD KPI Snapshot",["name","period_start","period_end","as_of"]),
        "runs":_list("SHD Agent Run",["name","intent","status","objective","actor","error_code"]),
        "can_review":"AIS Service Manager" in roles(),"can_index":bool(roles() & {"AIS Service Manager","AIS Knowledge Reviewer"})}
    compatibility=_list("SHD Compatibility",["name","item","model","company"],100)
    output["items"]=sorted({row.item for row in compatibility})
    output["warehouses"]=inventory_warehouses()
    return output


def inventory_warehouses():
    from smart_helpdesk.security import grants
    now = now_datetime()
    inventory_grants = [
        grant for grant in grants()
        if grant.resource_type in {"All", "Inventory"}
        and "read" in {action.strip() for action in grant.actions.split(",")}
        and (not grant.valid_until or get_datetime(grant.valid_until) > now)
    ]
    companies={grant.company for grant in inventory_grants}
    warehouses=[]
    if companies:
        for row in frappe.get_all("Warehouse",filters={"company":["in",list(companies)],"is_group":0,"disabled":0},fields=["name","company"]):
            if any(grant.company==row.company and (not grant.warehouse or grant.warehouse==row.name) for grant in inventory_grants):
                warehouses.append(row)
    return warehouses


def _source_access(run):
    """Do not expose a saved answer after a source or permission was revoked."""
    from smart_helpdesk.agent_tools import Context,check_access
    ctx=Context(data(run.context))
    try:
        check_access(ctx,data(run.versions))
        return True
    except Exception:
        return False


@frappe.whitelist()
def get_run(run_id):
    staff()
    run=frappe.get_doc("SHD Agent Run",run_id)
    require(run,"read")
    source_access=_source_access(run)
    sources = data(run.sources) if source_access else []
    answer = data(run.answer) if source_access else {
        "claims": [], "missing": ["Nguồn/quyền đã thay đổi; câu trả lời cũ được ẩn. Hãy chạy một lượt mới."], "conflicts": [],
    }
    if source_access and answer:
        from smart_helpdesk import assistant
        details = data(run.details) or {}
        if run.intent == "US-46":
            from smart_helpdesk.agent_tools import pm_finding_sources

            sources = pm_finding_sources(
                sources or [], data(run.observations) or [], (data(run.context) or {}).get("pm_occurrence_id"),
            )
            visible = {source["source_id"] for source in sources}
            answer["claims"] = [claim for claim in answer.get("claims", []) if claim["source_id"] in visible]
        if details.get("grounding_version") != assistant.GROUNDING_VERSION:
            ids = [claim["source_id"] for claim in answer.get("claims", [])]
            answer = {
                "claims": assistant.render_citations(ids, sources or []),
                "missing": ["Lượt cũ có giới hạn về bằng chứng. Hãy chạy lại để đọc hồ sơ hiện tại."],
                "conflicts": (
                    ["Các nguồn đang hiệu lực có thông số mâu thuẫn; cần reviewer xác minh."]
                    if (details.get("flags") or {}).get("retrieval", {}).get("conflicts") else []
                ),
            }
    result={"name":run.name,"intent":run.intent,"objective":run.objective,"actor":run.actor,"status":run.status,
        "state_version":run.state_version,"next_step":run.next_step,"plan":data(run.plan),"counters":data(run.counters),
        "planning":(data(run.details) or {}).get("planning", []) if source_access else [],
        "resumes":run.resumes,"error_code":run.error_code,"created":str(run.creation),"source_access_current":source_access,
        "execution_mode":(data(run.context) or {}).get("execution_mode","queued"),
        "worker_active":bool(run.lease_until and get_datetime(run.lease_until)>now_datetime()),
        "answer":answer, "sources":sources, "proposal":None,"receipt":None}
    names=frappe.get_list("SHD Agent Step",filters={"run":run.name},pluck="name",order_by="creation asc",limit_page_length=30)
    result["steps"]=[]
    for name in names:
        step=frappe.get_doc("SHD Agent Step",name)
        result["steps"].append({"name":step.name,"step_id":step.step_id,"tool":step.tool,"status":step.status,
            "attempts":step.attempts,"duration_ms":step.duration_ms,"error_code":step.error_code,
            "observation":data(step.observation) if source_access else None})
    if run.proposal_id:
        proposal=frappe.get_doc("SHD Agent Proposal",run.proposal_id)
        require(proposal,"read")
        approval=frappe.get_doc("SHD Agent Approval",{"proposal":proposal.name})
        result["proposal"]={"name":proposal.name,"command_type":proposal.command_type,"domain":proposal.target_domain,
            "status":proposal.status,"binding_hash":proposal.binding_hash,"payload":data(proposal.payload) if source_access else None,
            "expires_at":str(proposal.expires_at),"approval":approval.name,"approval_status":approval.status,
            "approver":approval.approver,"reason":approval.reason,
            "can_review":source_access and run.status=="WAITING_APPROVAL" and not approval.consumed
                and get_datetime(approval.expires_at)>now_datetime()
                and run.actor!=frappe.session.user and "AIS Service Manager" in roles()}
        receipt=frappe.db.get_value("SHD Agent Receipt",{"proposal":proposal.name})
        if receipt:
            doc=frappe.get_doc("SHD Agent Receipt",receipt)
            require(doc,"read")
            result["receipt"]={**data(doc.result),"doctype":(data(proposal.details) or {}).get("result_doctype","SHD Agent Draft")}
    return result


@frappe.whitelist()
def knowledge_catalog():
    if frappe.session.user=="Guest":
        frappe.throw("Login required",frappe.PermissionError)
    can_index=frappe.session.user=="Administrator" or bool(roles() & {"AIS Service Manager","AIS Knowledge Reviewer"})
    filters={} if can_index else {"status":"Published","effective_from":["<=",now_datetime()],"effective_until":[">",now_datetime()]}
    rows=frappe.get_list("SHD Knowledge",filters=filters,fields=["name","title","model","document_version","status","effective_from","effective_until"],order_by="creation desc",limit_page_length=100)
    for row in rows:
        row["generations"]=frappe.get_list("SHD Knowledge Generation",filters={"knowledge":row.name},
            fields=["name","status","chunk_count","error_code","embedding_model","source_file"],order_by="creation desc",limit_page_length=5)
    return {"documents":rows,"can_index":can_index,
        "sites":_list("SHD Site",["name","title","company","customer"]) if can_index else []}


@frappe.whitelist(methods=["POST"])
def create_knowledge(values):
    from smart_helpdesk.rag import reviewer
    from smart_helpdesk.api import execute
    reviewer()
    values=data(values)
    if not isinstance(values,dict) or set(values)-{"company","customer","site","title","model","document_version","effective_from","effective_until","content","source_reference","facts"}:
        frappe.throw("Unexpected knowledge fields")
    facts=data(values.get("facts")) or []
    if not isinstance(facts,list) or len(facts)>30 or any(not isinstance(f,dict) or set(f)-{"key","value","unit"} or not f.get("key") or "value" not in f for f in facts):
        frappe.throw("Facts must be reviewed key/value/unit objects")
    values["facts"]=facts
    return execute("register",{"record_type":"SHD Knowledge","values":values},frappe.generate_hash(length=24))


@frappe.whitelist(methods=["POST"])
def upload_source(knowledge):
    """Typed upload for read-only SHD forms, authorized through the reviewer gate."""
    from pathlib import Path
    from frappe.utils.file_manager import save_file
    from smart_helpdesk.rag import reviewer
    reviewer()
    doc=frappe.get_doc("SHD Knowledge",knowledge)
    require(doc,"operate")
    if doc.status!="Draft":
        frappe.throw("Create a new document version before changing a published source")
    uploaded=frappe.request.files.get("file")
    if not uploaded:
        frappe.throw("Source file required")
    name=Path(uploaded.filename).name
    if Path(name).suffix.lower() not in {".pdf",".txt",".md"}:
        frappe.throw("Only PDF/TXT/MD source files are supported")
    content=uploaded.stream.read(10*1024*1024+1)
    if not content or len(content)>10*1024*1024:
        frappe.throw("Source file must contain 1 byte–10 MiB")
    result=save_file(name,content,"SHD Knowledge",doc.name,is_private=1)
    return {"name":result.name,"is_private":True}


@frappe.whitelist()
def document(knowledge,generation=None):
    doc=frappe.get_doc("SHD Knowledge",knowledge)
    require(doc,"read")
    from smart_helpdesk.rag import reviewer
    is_reviewer=frappe.session.user=="Administrator" or bool(roles() & {"AIS Service Manager","AIS Knowledge Reviewer"})
    if not is_reviewer and (doc.status!="Published" or not get_datetime(doc.effective_from)<=now_datetime()<get_datetime(doc.effective_until)):
        frappe.throw("Source is no longer eligible",frappe.PermissionError)
    if generation:
        gen=frappe.get_doc("SHD Knowledge Generation",generation)
        require(gen,"read")
        if gen.knowledge!=knowledge or (not is_reviewer and gen.status!="Active"):
            frappe.throw("Index outside the allowed source version",frappe.PermissionError)
        generations=[gen.name]
    else:
        generations=frappe.get_list("SHD Knowledge Generation",filters={"knowledge":knowledge,"status":"Active"},pluck="name",limit_page_length=1)
    chunks=frappe.get_list("SHD Knowledge Chunk",filters={"generation":["in",generations]},fields=["name","page","section","text","text_hash"],order_by="page asc, creation asc",limit_page_length=64) if generations else []
    return {"name":doc.name,"title":doc.title,"version":doc.document_version,"status":doc.status,"chunks":chunks,"source_reference":doc.source_reference}


@frappe.whitelist()
def my_work(sort: str = "schedule"):
    if frappe.session.user in {"Administrator","Guest"} or "AIS Field Technician" not in roles():
        frappe.throw("Named field technician required",frappe.PermissionError)
    orderings = {"schedule": "scheduled_start desc", "newest": "creation desc, name desc"}
    if not isinstance(sort, str) or sort not in orderings:
        frappe.throw("Unsupported work order sort")
    fields = ["name","scope","customer","site","status","scheduled_start","scheduled_end","estimate"]
    if sort == "newest":
        fields.append("creation")
    work=frappe.get_list("SHD Work Order",filters={"technician":frappe.session.user},
        fields=fields,order_by=orderings[sort],limit_page_length=50)
    for row in work:
        row["visits"]=frappe.get_list("SHD Visit",filters={"work_order":row.name},fields=["name","status","started_at","ended_at","outcome"],limit_page_length=10)
        row["reservations"]=frappe.get_list("SHD Reservation",filters={"work_order":row.name,"status":["in",["Held","Partially consumed"]]},fields=["name","item","remaining_qty","expires_at"],limit_page_length=20)
    return {"user":frappe.session.user,"work_orders":work}
