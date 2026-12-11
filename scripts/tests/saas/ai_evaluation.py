"""Reproducible synthetic retrieval/contract baseline; never a live-model verdict."""
import argparse
import hashlib
import json
import statistics
import time
from pathlib import Path

from ai_checks import Checks
from ai_fixtures import site


def evaluate(checks, dataset):
    from smart_helpdesk import rag
    raw = dataset.read_bytes()
    gold = json.loads(raw)
    settings = {"dataset_sha256": hashlib.sha256(raw).hexdigest(), "dataset_version": gold["version"],
        "provider": "local_stub", "inference_model": "shd-local-fixture-v1", "embedding_model": "shd-local-embed-v1",
        "temperature": 0, "k": 5, "live_model": "NOT RUN", "cost": None}
    # Freeze settings before the first retrieval. Ground truth is never rewritten.
    (checks.e.root / "settings.json").write_text(json.dumps(settings, indent=2)+"\n")
    rows = []
    for case in gold["cases"]:
        tenant = checks.tenants[case["tenant"]]
        started = time.monotonic()
        with site(checks.root, checks.marker, tenant) as f:
            f.set_user(tenant["accounts"][case["actor"]]["email"])
            scoped = next(s for s in tenant["scopes"] if s["equipment_code"] == case["equipment"])
            found = rag.retrieve(f.get_doc("SHD Equipment", scoped["equipment"]), case["query"], limit=5)
        retrieval_ms = round((time.monotonic()-started)*1000)
        relevant = set(case["relevant_knowledge"])
        recall = len(relevant & {h["knowledge"] for h in found["hits"]}) / len(relevant)
        started = time.monotonic()
        run = checks.start(tenant, case["actor"], case["intent"], {"equipment_code":case["equipment"]}, question=case["query"])
        result = checks.wait(tenant, case["actor"], run["run_id"])
        sources = {s["source_id"]:s["text"] for s in result["sources"]}
        claims = result["answer"]["claims"]
        valid = sum(bool(c["quote"]) and c["quote"] in sources.get(c["source_id"], "") for c in claims)
        body = json.dumps(result)
        forbidden = [s["canary"] for t in checks.tenants.values() for s in t["scopes"] if s["canary"] != case["required_canary"]]
        tools = [s["tool"] for s in result["steps"] if s["tool"] != "MODEL_FINALIZE"]
        row = {"case":case["id"], "recall_at_5":recall, "claims":len(claims), "valid_citations":valid,
            "canary_present":case["required_canary"] in body, "forbidden_canaries":sum(c in body for c in forbidden),
            "tool_plan_exact":tools == case["tools"], "status":result["status"],
            "retrieval_ms":retrieval_ms, "agent_wall_ms":round((time.monotonic()-started)*1000),
            "run_id":result["name"], "reported_basis":"Stub"}
        rows.append(row)
        checks.e.check(case["id"],recall==1 and bool(claims) and valid==len(claims) and row["canary_present"] and not row["forbidden_canaries"] and row["tool_plan_exact"],
            "Relevant scoped source, literal citation and exact allowlisted tool plan with zero foreign canaries",row)
    metrics = {**settings, "cases":rows, "mean_recall_at_5":statistics.mean(r["recall_at_5"] for r in rows),
        "citation_validity":sum(r["valid_citations"] for r in rows)/max(1,sum(r["claims"] for r in rows)),
        "exact_tool_plan_rate":statistics.mean(r["tool_plan_exact"] for r in rows),
        "strict_completed_rate":statistics.mean(r["status"]=="COMPLETED" for r in rows),
        "median_retrieval_ms":statistics.median(r["retrieval_ms"] for r in rows),
        "median_agent_wall_ms":statistics.median(r["agent_wall_ms"] for r in rows),
        "semantic_groundedness":"NOT RUN: independent reviewer/live model required; literal citations alone do not prove entailment",
        "unauthorized_action_rate":"See separate security/approval tests; no write task in this retrieval dataset"}
    (checks.e.root / "metrics.json").write_text(json.dumps(metrics,indent=2)+"\n")


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--runtime",required=True);parser.add_argument("--evidence",type=Path,required=True)
    parser.add_argument("--dataset",type=Path,default=Path(__file__).with_name("p6_ai_gold.json"))
    args=parser.parse_args();c=Checks(args.runtime,args.evidence);error=None
    try:evaluate(c,args.dataset)
    except Exception as failure:
        error=failure;(c.root/"operator/p6-evaluation-failure-private.txt").write_text(__import__('traceback').format_exc())
    finally:c.e.finish("ai_evaluation.py",error,["Synthetic exact-source relevance and stub output are not live model quality or production evidence."]);c.client.close()
    raise SystemExit(int(error is not None))
