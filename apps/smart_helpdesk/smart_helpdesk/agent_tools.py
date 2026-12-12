"""Typed, scoped read adapters for the pinned AI v3 registry."""
import json
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

import frappe
from frappe.utils import get_datetime, now_datetime
from jsonschema import Draft202012Validator, FormatChecker

from smart_helpdesk.agent_policy import TOOLS
from smart_helpdesk.core import data, digest, scope
from smart_helpdesk.query_contract import timestamp
from smart_helpdesk.security import require

CONTRACT = json.loads((Path(__file__).parent / "agent_contracts/schemas/tool_contracts.schema.json").read_text())


def validate_contract(name, value):
    Draft202012Validator({"$ref": "#/$defs/"+name, "$defs": CONTRACT["$defs"]}, format_checker=FormatChecker()).validate(value)


def version(doc):
    return str(doc.get("revision") or doc.modified)


def quantity(value):
    return format(Decimal(str(value or 0)).quantize(Decimal("0.001")), "f")


class Context:
    def __init__(self, values, versions=None, sources=None):
        self.values = values
        self.scope = {key: values.get(key) for key in ("company", "customer", "site")}
        self.versions = dict(versions or {})
        self.sources = list(sources or [])
        self.flags = {}

    def track(self, key, value):
        if key in self.versions and self.versions[key] != value:
            raise ValueError("SOURCES_CHANGED")
        self.versions[key] = value

    def read(self, doctype, name, *, lock=False, native=False):
        doc = frappe.get_doc(doctype, name, for_update=lock)
        if native:
            doc.check_permission("read")
        else:
            require(doc, "read")
        for key, expected in self.scope.items():
            if expected and doc.meta.has_field(key) and doc.get(key) and doc.get(key) != expected:
                frappe.throw("Resource outside the task scope", frappe.PermissionError)
        self.track(doctype+"|"+name, version(doc))
        return doc

    def source(self, doc, content, suffix=""):
        key = doc.doctype+":"+doc.name+(":"+suffix if suffix else "")
        text = content if isinstance(content,str) else json.dumps(content, ensure_ascii=False, default=str)
        text = text[:3000]
        entry = {"source_id":key, "doctype":doc.doctype, "record_name":doc.name, "revision":version(doc),
                 "text":text, "source_reference":doc.doctype+" / "+doc.name}
        existing = next((s for s in self.sources if s["source_id"]==key),None)
        if existing and existing != entry:
            raise ValueError("SOURCES_CHANGED")
        if not existing:
            self.sources.append(entry)
        return key


def resolve_equipment(ctx, equipment_code):
    rows = frappe.get_list("SHD Equipment", filters={"equipment_code":equipment_code,"status":"Active"}, pluck="name", limit_page_length=2)
    if len(rows) != 1:
        raise ValueError("EQUIPMENT_AMBIGUOUS_OR_UNAVAILABLE")
    doc = ctx.read("SHD Equipment",rows[0])
    ctx.flags["equipment"] = doc.name
    ctx.source(doc,{"equipment_code":doc.equipment_code,"model":doc.model,"serial":doc.serial_number})
    return {"equipment_id":doc.name,"equipment_code":doc.equipment_code,"model":doc.model,
            "serial":doc.serial_number,"site_id":doc.site,"customer_id":doc.customer,"equipment_version":version(doc)}


def service_origin(ctx, work_order_id):
    wo = ctx.read("SHD Work Order",work_order_id)
    source = ctx.read("SHD Work Source",wo.source)
    doctype, name = (("SHD Incident",source.incident) if source.incident else
                     ("SHD Request",source.request) if source.request else ("SHD PM Occurrence",source.pm_occurrence))
    origin = ctx.read(doctype,name)
    return wo,source,origin


def get_service_context(ctx, work_order_id):
    wo,source,origin=service_origin(ctx,work_order_id)
    ctx.source(wo,{"scope":wo.scope,"status":wo.status,"technician":wo.technician,
                   "scheduled_start":wo.scheduled_start,"scheduled_end":wo.scheduled_end})
    return {"work_order_id":wo.name,"source_id":source.name,"origin_kind":source.origin_kind,
            "equipment_id":origin.equipment,"site_id":wo.site,
            "versions":{wo.doctype+"|"+wo.name:version(wo),source.doctype+"|"+source.name:version(source)}}


def entitlement(ctx, work_order_id):
    wo,source,_ = service_origin(ctx,work_order_id)
    filters = {"incident":source.incident} if source.incident else {"name":source.request}
    names = frappe.get_list("SHD Request",filters=filters,fields=["name","entitlement"],limit_page_length=2) if any(filters.values()) else []
    if not names or not names[0].entitlement:
        raise ValueError("NO_ENTITLEMENT_SNAPSHOT")
    req = ctx.read("SHD Request",names[0].name)
    return ctx.read("SHD Entitlement",req.entitlement)


def get_entitlement_snapshot(ctx, work_order_id):
    doc=entitlement(ctx,work_order_id)
    ctx.source(doc,{"agreement":doc.agreement,"agreement_revision":doc.agreement_revision,"policy":data(doc.policy)})
    return {"snapshot_id":doc.name,"coverage_version":str(doc.agreement_revision),"policy_version":digest(data(doc.policy))}


def get_work_history(ctx, equipment_id):
    from smart_helpdesk.ai_context import _history
    equipment=ctx.read("SHD Equipment",equipment_id)
    pm_occurrence_id = ctx.values.get("pm_occurrence_id")
    history = _history(equipment, pm_occurrence_id=pm_occurrence_id)
    ctx.flags["history_limited"] = (
        history["work_orders"]["has_more"] or (not pm_occurrence_id and history["findings"]["has_more"])
        or any(row["visits"]["has_more"] for row in history["work_orders"]["items"])
    )
    visits=[]
    for row in history["work_orders"]["items"]:
        order = ctx.read("SHD Work Order", row["name"])
        if row["restored_repair"]:
            # Bind the conclusion to the restoration record and its origin.
            _, _, origin = service_origin(ctx, order.name)
            ctx.source(order, {"scope": origin.get("subject") or order.scope, "status": order.status,
                               "restored_at": order.restored_at, "accepted_at": order.accepted_at,
                               "measurements": (data(order.restoration_evidence) or {}).get("measurements")},
                       "repair")
        for item in row["visits"]["items"]:
            doc=ctx.read("SHD Visit",item["name"])
            if doc.status not in {"Completed","Incomplete","Cancelled"}:
                continue
            ctx.source(doc, {"work_order": order.name, "status": doc.status, "outcome": doc.outcome,
                             "ended_at": doc.ended_at, "evidence": data(doc.evidence)})
            visits.append({"visit_id":doc.name,"outcome":doc.status.upper(),
                "occurred_at":timestamp(doc.ended_at or doc.started_at),"source_version":version(doc)})
    if not pm_occurrence_id:
        for item in history["findings"]["items"]:
            doc = ctx.read("SHD Finding", item["name"])
            ctx.source(doc, {"description": doc.description, "status": doc.status}, "history")
    return {"equipment_id":equipment_id,"visits":visits}


def search_approved_knowledge(ctx, query, model, error_code):
    from smart_helpdesk import rag
    equipment=ctx.read("SHD Equipment",ctx.values["equipment_id"])
    if equipment.model != model:
        raise ValueError("MODEL_MISMATCH")
    found=rag.retrieve(equipment,query+(" "+error_code if error_code and error_code!="NONE" else ""))
    ctx.flags["retrieval"]=found
    for hit in found["hits"]:
        ctx.read("SHD Knowledge",hit["knowledge"])
        ctx.read("SHD Knowledge Generation",hit["generation"])
        ctx.read("SHD Knowledge Chunk",hit["source_id"])
        if not any(s["source_id"]==hit["source_id"] for s in ctx.sources):
            ctx.sources.append({**hit,"record_name":hit["source_id"]})
    return {"catalog_version":found.get("catalog_version","empty"),"index_generation":found.get("index_generation","empty"),
        "evidence":[{"evidence_id":h["source_id"],"document_id":h["knowledge"],"document_version":h["document_version"],
                     "page":h["page"],"content_hash":h["content_hash"],"support":"CONFLICTED" if found["conflicts"] else "SUPPORTED","eligible":True} for h in found["hits"]],
        "conflict":bool(found["conflicts"])}


def verify_compatibility(ctx, equipment_id, item_code):
    equipment=ctx.read("SHD Equipment",equipment_id)
    item=ctx.read("Item",item_code,native=True)
    rows=frappe.get_list("SHD Compatibility",filters={**scope(equipment),"model":equipment.model,"item":item_code,"status":"Active"},pluck="name",limit_page_length=3)
    references=[]
    for name in rows:
        doc=ctx.read("SHD Compatibility",name)
        references.append(ctx.source(doc,doc.evidence))
    return {"equipment_id":equipment_id,"item_code":item_code,"compatibility":"VERIFIED" if rows and not item.disabled else "UNKNOWN",
            "compatibility_version":digest({name:ctx.versions["SHD Compatibility|"+name] for name in rows}),"evidence_refs":references}


def stock(ctx,item_code,warehouse_id,lock=False):
    warehouse=ctx.read("Warehouse",warehouse_id,native=True,lock=lock)
    if warehouse.company != ctx.scope["company"] or warehouse.is_group or warehouse.disabled:
        raise ValueError("WAREHOUSE_UNAVAILABLE")
    require(frappe._dict(doctype="SHD Reservation",**ctx.scope,warehouse=warehouse_id,work_order=ctx.values.get("work_order_id")),"read")
    ctx.read("Item",item_code,native=True)
    suffix=" FOR UPDATE" if lock else ""
    balances=frappe.db.sql("SELECT actual_qty FROM `tabBin` WHERE item_code=%s AND warehouse=%s"+suffix,(item_code,warehouse_id))
    reservations=frappe.db.sql("SELECT name,remaining_qty,revision FROM `tabSHD Reservation` WHERE item=%s AND warehouse=%s AND status IN ('Held','Partially consumed')"+suffix,(item_code,warehouse_id),as_dict=True)
    actual=Decimal(str(balances[0][0] if balances else 0))
    held=sum((Decimal(str(r.remaining_qty)) for r in reservations),Decimal(0))
    if actual<0 or held>actual:
        raise ValueError("STOCK_INVARIANT_FAILED")
    values={"item_code":item_code,"warehouse_id":warehouse_id,"actual_qty":quantity(actual),
            "held_qty":quantity(held),"available_qty":quantity(actual-held),"uom":frappe.db.get_value("Item",item_code,"stock_uom")}
    fingerprint=digest({**values,"holds":[(r.name,quantity(r.remaining_qty),r.revision) for r in reservations]})
    return values,fingerprint


def get_available_stock(ctx,item_code,warehouse_id):
    result,fingerprint=stock(ctx,item_code,warehouse_id)
    ctx.track("Stock|"+item_code+"|"+warehouse_id,fingerprint)
    wo=ctx.read("SHD Work Order",ctx.values["work_order_id"])
    ctx.source(wo,result,"stock")
    return result


def get_open_supply(ctx,item_code,work_order_id):
    wo=ctx.read("SHD Work Order",work_order_id)
    demands=frappe.get_list("SHD Demand",filters={"work_order":wo.name,"item":item_code},fields=["name"],limit_page_length=50)
    orders=[]
    for row in demands:
        demand=ctx.read("SHD Demand",row.name)
        if not demand.purchase_order:
            ctx.source(demand,{"quantity":demand.quantity,"material_request":demand.material_request,"status":demand.status},"supply")
            continue
        # Expose quantity/ETA through an authorized Demand, never native PO costs.
        rows=frappe.db.sql("""SELECT p.name, p.docstatus, i.qty, i.received_qty, i.schedule_date
            FROM `tabPurchase Order` p JOIN `tabPurchase Order Item` i ON i.parent=p.name
            WHERE p.name=%s AND p.company=%s AND p.custom_shd_demand=%s AND i.item_code=%s AND i.warehouse=%s""",
            (demand.purchase_order,wo.company,demand.name,item_code,demand.warehouse),as_dict=True)
        accepted=frappe.db.sql("""SELECT COALESCE(SUM(i.qty),0) FROM `tabPurchase Receipt` r
            JOIN `tabPurchase Receipt Item` i ON i.parent=r.name
            WHERE r.docstatus=1 AND r.custom_shd_demand=%s AND i.item_code=%s""",(demand.name,item_code))[0][0]
        for row in rows:
            if row.docstatus != 1:
                continue
            orders.append({"order_id":row.name,"demand_id":demand.name,
                "remaining_qty":quantity(max(0,Decimal(str(row.qty))-Decimal(str(row.received_qty)))),
                "accepted_qty":quantity(accepted),"eta":timestamp(get_datetime(row.schedule_date))})
        ctx.source(demand,{"material_request":demand.material_request,"orders":[o for o in orders if o["demand_id"]==demand.name]},"supply")
    fingerprint=digest(orders)
    ctx.track("Supply|"+item_code+"|"+work_order_id,fingerprint)
    return {"orders":orders}


def availability(ctx,work_order_id):
    wo=ctx.read("SHD Work Order",work_order_id)
    start,end=get_datetime(ctx.values["starts_at"]),get_datetime(ctx.values["ends_at"])
    if end<=start:
        raise ValueError("INVALID_SCHEDULE_WINDOW")
    skill=ctx.values.get("required_skill") or wo.required_skill
    if not skill:
        raise ValueError("REQUIRED_SKILL_MISSING")
    profiles=frappe.get_list("SHD Technician",filters={"company":wo.company,"status":"Active"},pluck="name",limit_page_length=100)
    eligible=[]
    fingerprints={}
    for name in profiles:
        profile=ctx.read("SHD Technician",name)
        if skill not in data(profile.skills) or not get_datetime(profile.available_from)<=start<end<=get_datetime(profile.available_until):
            continue
        # Return free/busy, not another customer's booking details.
        busy=frappe.db.sql("""SELECT name,revision FROM `tabSHD Work Order` WHERE company=%s AND technician=%s
            AND status NOT IN ('Closed','Cancelled') AND name!=%s AND scheduled_start<%s AND scheduled_end>%s""",
            (wo.company,profile.user,wo.name,end,start))
        fingerprints[profile.user] = digest(busy)
        if not busy and frappe.db.get_value("User",profile.user,"enabled"):
            eligible.append({"user_id":profile.user,"skill_refs":[skill],"available":True,
                "slot_ref":digest({"technician":profile.user,"start":str(start),"end":str(end)})})
    return {"eligible":eligible,"availability_version":digest(fingerprints)}


def get_eligible_technicians(ctx,work_order_id):
    result=availability(ctx,work_order_id)
    ctx.track("Availability|"+work_order_id,result["availability_version"])
    ctx.source(ctx.read("SHD Work Order",work_order_id),{"starts_at":ctx.values["starts_at"],"ends_at":ctx.values["ends_at"],**result},"availability")
    return result


def get_pm_findings(ctx,pm_occurrence_id):
    occurrence=ctx.read("SHD PM Occurrence",pm_occurrence_id)
    ctx.source(occurrence,{"checklist":data(occurrence.checklist),"observations":data(occurrence.observations),"status":occurrence.status})
    names = frappe.get_list("SHD Finding", filters={**scope(occurrence), "equipment": occurrence.equipment,
                            "pm_occurrence": occurrence.name}, pluck="name",
                            order_by="creation desc, name desc", limit_page_length=51)
    ctx.flags["pm_findings_limited"] = len(names) > 50
    outcomes = {"Open": "OPEN", "Monitoring": "FOLLOW_UP", "Reviewed": "RESOLVED"}
    rows=[]
    for name in names[:50]:
        doc=ctx.read("SHD Finding",name)
        ctx.source(doc,{"pm_occurrence": occurrence.name, "description":doc.description,"severity":doc.severity,
                        "service_owner":doc.service_owner,"due_at":doc.due_at,"status":doc.status,"incident":doc.incident})
        severity = (doc.severity or "").strip().upper()
        outcome = "INCIDENT" if doc.status == "Repair pending" and doc.incident else outcomes.get(doc.status)
        rows.append({
            "finding_id": doc.name,
            "occurrence_id": occurrence.name,
            "equipment_id": doc.equipment,
            "owner_id": doc.service_owner,
            "severity": severity if severity in {"LOW", "MEDIUM", "HIGH", "URGENT"} else None,
            "outcome": outcome,
        })
    return {"findings":rows}


def pm_finding_sources(sources, observations, pm_occurrence_id):
    """Use the findings confirmed by the selected occurrence's successful read."""
    allowed = {
        finding["finding_id"]
        for step in observations
        if step["tool"] == "get_pm_findings" and step["result"]["status"] == "ok"
        for finding in step["result"]["data"]["findings"]
        if finding["occurrence_id"] == pm_occurrence_id
    }
    return [
        source for source in sources
        if source["doctype"] != "SHD Finding" or source.get("record_name") in allowed
    ]


def get_charge_reconciliation(ctx,work_order_id):
    wo=ctx.read("SHD Work Order",work_order_id)
    coverage=entitlement(ctx,work_order_id)
    ctx.source(coverage,{"policy":data(coverage.policy),"agreement_revision":coverage.agreement_revision})
    names=frappe.get_list("SHD Charge",filters={"work_order":wo.name},pluck="name",limit_page_length=100)
    charges=[]
    for name in names:
        doc=ctx.read("SHD Charge",name)
        ctx.source(doc,{"source_type":doc.source_type,"source_name":doc.source_name,"quantity":doc.quantity,"rate":doc.rate,
            "billing_policy":doc.billing_policy,"estimate":doc.estimate,"sales_invoice":doc.sales_invoice,"status":doc.status})
        charges.append({"charge_id":doc.name,"amount":quantity(Decimal(str(doc.quantity))*Decimal(str(doc.rate))),
            "currency":frappe.db.get_value("Company",wo.company,"default_currency"),
            "reconciled":doc.status in {"Reconciled","Allocated"},"source_ref":doc.source_name})
    if wo.estimate:
        estimate=ctx.read("SHD Estimate",wo.estimate)
        ctx.source(estimate,{"amount":estimate.amount,"status":estimate.status,"expires_at":estimate.expires_at})
    return {"coverage_snapshot_id":coverage.name,"charges":charges}


def get_operational_risks(ctx,snapshot_id):
    snapshot=ctx.read("SHD KPI Snapshot",snapshot_id)
    metrics=data(snapshot.metrics)
    ctx.source(snapshot,{"period_start":snapshot.period_start,"period_end":snapshot.period_end,"as_of":snapshot.as_of,
        "formula_version":snapshot.formula_version,"metrics":metrics})
    risks=[]
    for exception in metrics.get("operational_exceptions",[])[:30]:
        req=ctx.read("SHD Request",exception["name"])
        ctx.source(req,{"subject":req.subject,"status":req.status,"owner":req.service_owner,"restoration_due":req.restoration_due,"restored_at":req.restored_at})
        risks.append({"request_id":req.name,"reason":"UNASSIGNED" if not req.service_owner else "OVERDUE_AT_SNAPSHOT",
            "deadline":timestamp(req.restoration_due),"source_event_refs":(data(snapshot.source_events) or [])[:20]})
    return {"snapshot_id":snapshot.name,"formula_version":snapshot.formula_version,"as_of":timestamp(snapshot.as_of),"risks":risks}


READS = {fn.__name__:fn for fn in (resolve_equipment,get_service_context,get_entitlement_snapshot,get_work_history,
    search_approved_knowledge,verify_compatibility,get_available_stock,get_open_supply,get_eligible_technicians,
    get_pm_findings,get_charge_reconciliation,get_operational_risks)}


def dispatch(ctx,name,arguments):
    if name not in TOOLS or name not in READS:
        raise ValueError("TOOL_NOT_ALLOWED")
    validate_contract(name+"_input",arguments)
    # Scope is carried by Context, never supplied through model/tool args.
    values=READS[name](ctx,**arguments)
    result={"tool_version":TOOLS[name]["version"],"status":"ok","observed_at":timestamp(now_datetime()),
        "source_version":digest(ctx.versions),"data":values,"evidence_refs":[s["source_id"] for s in ctx.sources]}
    validate_contract(name+"_output",result)
    return result


def revalidate(ctx,expected,lock=False):
    """Fresh authoritative reads, including dynamic stock/supply/free-busy."""
    for key,recorded in expected.items():
        parts=key.split("|")
        if parts[0]=="Stock":
            _,current=stock(ctx,parts[1],parts[2],lock=lock)
        elif parts[0]=="Supply":
            clean=Context(ctx.values)
            current=digest(get_open_supply(clean,parts[1],parts[2])["orders"])
        elif parts[0]=="Availability":
            current=availability(Context(ctx.values),parts[1])["availability_version"]
        else:
            doc=ctx.read(parts[0],parts[1],lock=lock,native=parts[0] in {"Item","Warehouse"})
            current=version(doc)
            if doc.doctype=="SHD Knowledge Generation":
                from smart_helpdesk import rag
                knowledge=ctx.read("SHD Knowledge",doc.knowledge,lock=lock)
                if doc.status!="Active" or knowledge.status!="Published" or doc.source_revision!=knowledge.revision or rag.source_hash(knowledge,doc.source_file)!=doc.source_hash:
                    raise ValueError("SOURCES_CHANGED")
        if current != recorded:
            raise ValueError("STALE_APPROVAL" if lock else "SOURCES_CHANGED")


def check_access(ctx,expected):
    """Authorize historical trace reads without presenting old stock as current."""
    for key in expected:
        parts=key.split("|")
        if parts[0]=="Stock":
            stock(ctx,parts[1],parts[2])
        elif parts[0]=="Supply":
            get_open_supply(Context(ctx.values),parts[1],parts[2])
        elif parts[0]=="Availability":
            availability(Context(ctx.values),parts[1])
        else:
            doc=ctx.read(parts[0],parts[1],native=parts[0] in {"Item","Warehouse"})
            if doc.doctype=="SHD Knowledge Generation":
                from smart_helpdesk import rag
                knowledge=ctx.read("SHD Knowledge",doc.knowledge)
                if doc.status!="Active" or knowledge.status!="Published" or doc.source_revision!=knowledge.revision or rag.source_hash(knowledge,doc.source_file)!=doc.source_hash:
                    raise ValueError("SOURCE_REVOKED_OR_CHANGED")
