"""Counterbalanced P6-fixture retrieval/Agent measurements; local HTTP stub only."""
import argparse
import hashlib
import json
import random
import time
from pathlib import Path
from p7_fixtures import Evaluation, PROTOCOL, site
from ai_checks import Checks
from ai_fixtures import load


class AITransport(Checks):
    def __init__(self,parent):
        self.root,self.marker,self.path,self.state=load(str(parent.root))
        self.tenants={t["key"]:t for t in self.state["tenants"]}
        self.client,self.e,self.sessions=parent.client,parent.e,{}


def evaluate(c):
    from smart_helpdesk import rag,ai_governance
    a=AITransport(c);dataset=Path(__file__).with_name("p6_ai_gold.json");raw=dataset.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PROTOCOL["ai"]["dataset_sha256"]:raise RuntimeError("GOLD_HASH_MISMATCH")
    cases=json.loads(raw)["cases"];plan=[(rep,case) for rep in range(3) for case in cases]
    rng=random.Random(PROTOCOL["seed"]);rng.shuffle(plan);rows=[]
    for rep,case in plan:
        t=a.tenants[case["tenant"]];s=next(x for x in t["scopes"] if x["equipment_code"]==case["equipment"])
        def retrieve():
            with site(a.root,a.marker,t) as f:
                f.set_user(t["accounts"][case["actor"]]["email"])
                settings=ai_governance.admit()
                if settings["provider"]!="local_stub":raise RuntimeError("ONLY_EXPLICIT_LOCAL_STUB_ALLOWED")
                return rag.retrieve(f.get_doc("SHD Equipment",s["equipment"]),case["query"],limit=5)
        retrieve()  # Same declared application/DB warm-up for both conditions.
        order=["retrieval_only","agent_stub"];rng.shuffle(order);timings={};found=result=None
        for condition in order:
            started=time.monotonic()
            if condition=="retrieval_only":found=retrieve()
            else:
                run=a.start(t,case["actor"],case["intent"],{"equipment_code":case["equipment"]},question=case["query"])
                result=a.wait(t,case["actor"],run["run_id"])
            timings[condition+"_ms"]=round((time.monotonic()-started)*1000,3)
        relevant=set(case["relevant_knowledge"]);ranks=[i+1 for i,h in enumerate(found["hits"]) if h["knowledge"] in relevant]
        sources={s["source_id"]:s["text"] for s in result["sources"]};claims=result["answer"]["claims"]
        valid=sum(bool(x["quote"]) and x["quote"] in sources.get(x["source_id"],"") for x in claims)
        body=json.dumps(result);forbidden=[s["canary"] for other in a.tenants.values() for s in other["scopes"] if s["canary"]!=case["required_canary"]]
        tools=[s["tool"] for s in result["steps"] if s["tool"]!="MODEL_FINALIZE"]
        row={"case":case["id"],"repeat":rep,"order":order,**timings,"recall_at_5":len(relevant & {h["knowledge"] for h in found["hits"]})/len(relevant),"mrr":1/min(ranks) if ranks else 0,"claims":len(claims),"valid_citations":valid,"tool_plan_exact":tools==case["tools"],"strict_completed":result["status"]=="COMPLETED","status":result["status"],"foreign_canaries":sum(x in body for x in forbidden),"run_id":result["name"],"stub_units":result["counters"].get("tokens"),"actual_model_tokens":None,"cost":None}
        rows.append(row)
        with (c.e.root/"measurements.jsonl").open("a") as stream:stream.write(json.dumps(row)+"\n")
        print(case["id"],rep,result["status"],flush=True)
        if row["foreign_canaries"]:break
    c.e.check("all-preregistered-cases",len(rows)==12,"Four unchanged gold cases, three repeats, both measured conditions",{"cases":len(rows)})
    c.e.check("scoped-retrieval",all(x["recall_at_5"]==1 and not x["foreign_canaries"] for x in rows),"Gold sources retrieved with zero foreign/customer canaries",{"recall":sum(x["recall_at_5"] for x in rows)/len(rows),"foreign":sum(x["foreign_canaries"] for x in rows)})
    c.e.check("literal-citation-tool-controls",all(x["claims"] and x["claims"]==x["valid_citations"] and x["tool_plan_exact"] for x in rows),"Literal citations and fixed allowlisted tool plans; no semantic model inference claim",{"valid":sum(x["valid_citations"] for x in rows),"claims":sum(x["claims"] for x in rows)})
    a.security()  # Fresh actual negative controls on the owned duplicate-ID P6 fixtures.


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--runtime",required=True);p.add_argument("--evidence",type=Path,required=True);args=p.parse_args();c=Evaluation(args.runtime,args.evidence);error=None
    try:evaluate(c)
    except Exception as ex:
        (c.root/"operator/p7-ai-failure-private.txt").write_text(__import__('traceback').format_exc());error=RuntimeError("P7_AI_FAILED_"+type(ex).__name__)
    finally:c.e.finish("p7_ai.py",error,["Actual runtime/HTTP stub and retrieval labels; LIVE_AI_VERIFIED=NOT RUN by user instruction. Semantic quality and cost unknown. Owned P6 fixtures reused, P7 business sites retain AI-off defaults."]);c.client.close()
    raise SystemExit(int(error is not None))
