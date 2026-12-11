"""Live-authorized views for the staff agent, approvals and knowledge UI."""
import frappe
from frappe.utils import get_datetime, now_datetime

from smart_helpdesk.agent_policy import INTENTS, intents_for
from smart_helpdesk.core import data, scope
from smart_helpdesk.security import require, roles
from smart_helpdesk import ai_governance


def staff():
    if (frappe.session.user in {"Administrator","Guest"} or not intents_for(roles())
            or not frappe.db.get_value("User", frappe.session.user, "enabled")):
        frappe.throw("Sign in with a named staff demo account",frappe.PermissionError)


def _list(doctype,fields,limit=50):
    return frappe.get_list(doctype,fields=fields,order_by="creation desc",limit_page_length=limit)


@frappe.whitelist()
def catalog():
    staff()
    from smart_helpdesk.agent_runtime import REQUIRED_FIELDS
    from smart_helpdesk.agent_policy import PROPOSAL_INTENTS
    allowed=intents_for(roles())
    output={"user":frappe.session.user,"ai":ai_governance.info(),"intents":[{"id":key,"label":INTENTS[key][0],
        "fields":list(REQUIRED_FIELDS[key]),"proposal_allowed":key in PROPOSAL_INTENTS} for key in INTENTS if key in allowed],
        "equipment":_list("SHD Equipment",["name","equipment_code","model","customer","site"]),
        "work_orders":_list("SHD Work Order",["name","scope","status","customer","technician"]),
        "requests":_list("SHD Request",["name","subject","status","customer"]),
        "pm_occurrences":_list("SHD PM Occurrence",["name","equipment","period_key","status"]),
        "snapshots":_list("SHD KPI Snapshot",["name","period_start","period_end","as_of"]),
        "runs":_list("SHD Agent Run",["name","intent","status","objective","actor","error_code"]),
        "can_review":"AIS Service Manager" in roles(),"can_index":bool(roles() & {"AIS Service Manager","AIS Knowledge Reviewer"})}
    compatibility=_list("SHD Compatibility",["name","item","model","company"],100)
    output["items"]=sorted({row.item for row in compatibility})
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
    output["warehouses"]=warehouses
    return output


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
    try:
        ai_governance.guard_run(run)
        admission_current = True
    except (ValueError, frappe.PermissionError):
        admission_current = False
    result={"name":run.name,"intent":run.intent,"objective":run.objective,"actor":run.actor,"status":run.status,
        "state_version":run.state_version,"next_step":run.next_step,"plan":data(run.plan),"counters":data(run.counters),
        "resumes":run.resumes,"error_code":run.error_code,"created":str(run.creation),"source_access_current":source_access,"admission_current":admission_current,
        "execution_mode":(data(run.context) or {}).get("execution_mode","queued"),
        "worker_active":bool(run.lease_until and get_datetime(run.lease_until)>now_datetime()),
        "answer":data(run.answer) if source_access else {"claims":[],"missing":["Nguồn/quyền đã thay đổi; câu trả lời cũ được ẩn. Hãy chạy một lượt mới."],"conflicts":[]},
        "sources":data(run.sources) if source_access else [],"proposal":None,"receipt":None}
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
            "can_review":source_access and admission_current and run.status=="WAITING_APPROVAL" and not approval.consumed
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
    knowledge_reader()
    can_index=frappe.session.user=="Administrator" or bool(roles() & {"AIS Service Manager","AIS Knowledge Reviewer"})
    filters={} if can_index else {"status":"Published","effective_from":["<=",now_datetime()],"effective_until":[">",now_datetime()]}
    rows=frappe.get_list("SHD Knowledge",filters=filters,fields=["name","title","model","document_version","status","effective_from","effective_until","owner"],order_by="creation desc",limit_page_length=100)
    for row in rows:
        row["can_publish"] = can_index and row.owner != frappe.session.user
        row["generations"]=frappe.get_list("SHD Knowledge Generation",filters={"knowledge":row.name},
            fields=["name","status","chunk_count","error_code","embedding_model","source_file"],order_by="creation desc",limit_page_length=5)
    return {"documents":rows,"can_index":can_index,"ai":ai_governance.info(),
        "sites":_list("SHD Site",["name","title","company","customer"]) if can_index else []}


@frappe.whitelist(methods=["POST"])
def create_knowledge(values, request_key=None):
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
    if request_key is not None and (not isinstance(request_key,str) or not 8 <= len(request_key) <= 128):
        frappe.throw("Stable request key required")
    return execute("register",{"record_type":"SHD Knowledge","values":values},request_key or frappe.generate_hash(length=24))


@frappe.whitelist(methods=["POST"])
def upload_source(knowledge, file_name=None, content_base64=None):
    """Typed upload for read-only SHD forms, authorized through the reviewer gate."""
    from pathlib import Path
    from frappe.utils.file_manager import save_file
    from smart_helpdesk.rag import reviewer
    reviewer()
    doc=frappe.get_doc("SHD Knowledge",knowledge)
    require(doc,"operate")
    if doc.status!="Draft":
        frappe.throw("Create a new document version before changing a published source")
    uploaded=frappe.request.files.get("file") if frappe.request else None
    if uploaded:
        name=Path(uploaded.filename).name
        content=uploaded.stream.read(10*1024*1024+1)
    else:
        import base64,binascii
        if not isinstance(file_name,str) or not isinstance(content_base64,str) or len(content_base64)>14*1024*1024:
            frappe.throw("Source file required")
        name=Path(file_name).name
        try:
            content=base64.b64decode(content_base64,validate=True)
        except (ValueError,binascii.Error):
            frappe.throw("Invalid source encoding")
    if Path(name).suffix.lower() not in {".pdf",".txt",".md"}:
        frappe.throw("Only PDF/TXT/MD source files are supported")
    if not content or len(content)>10*1024*1024:
        frappe.throw("Source file must contain 1 byte–10 MiB")
    result=save_file(name,content,"SHD Knowledge",doc.name,is_private=1)
    return {"name":result.name,"is_private":True}


@frappe.whitelist()
def document(knowledge,generation=None):
    knowledge_reader()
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
    files=frappe.get_list("File",filters={"attached_to_doctype":"SHD Knowledge","attached_to_name":doc.name,"is_private":1},fields=["name","file_name"],limit_page_length=20) if is_reviewer else []
    return {"name":doc.name,"title":doc.title,"version":doc.document_version,"status":doc.status,"chunks":chunks,"source_reference":doc.source_reference,"files":files}


def knowledge_reader():
    from smart_helpdesk.security import KNOWLEDGE_STAFF_ROLES
    if frappe.session.user != "Administrator" and (frappe.session.user=="Guest"
            or not frappe.db.get_value("User",frappe.session.user,"enabled")
            or not roles() & KNOWLEDGE_STAFF_ROLES):
        frappe.throw("Knowledge staff role required",frappe.PermissionError)


@frappe.whitelist()
def my_work():
    if frappe.session.user in {"Administrator","Guest"} or "AIS Field Technician" not in roles():
        frappe.throw("Named field technician required",frappe.PermissionError)
    work=frappe.get_list("SHD Work Order",filters={"technician":frappe.session.user},
        fields=["name","scope","customer","site","status","scheduled_start","scheduled_end","estimate"],order_by="scheduled_start desc",limit_page_length=50)
    for row in work:
        row["visits"]=frappe.get_list("SHD Visit",filters={"work_order":row.name},fields=["name","status","started_at","ended_at","outcome"],limit_page_length=10)
        row["reservations"]=frappe.get_list("SHD Reservation",filters={"work_order":row.name,"status":["in",["Held","Partially consumed"]]},fields=["name","item","remaining_qty","expires_at"],limit_page_length=20)
    return {"user":frappe.session.user,"work_orders":work}
