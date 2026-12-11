"""Descriptive analysis of frozen P7 raw observations; never rewrites raw runs."""
import argparse
import csv
import hashlib
import json
import statistics
from pathlib import Path


def stats(values):
    values=sorted(values)
    def percentile(q):
        at=(len(values)-1)*q;lo=int(at);hi=min(lo+1,len(values)-1)
        return values[lo]+(values[hi]-values[lo])*(at-lo)
    return {"n":len(values),"mean":statistics.mean(values),"median":statistics.median(values),
            "variance_sample":statistics.variance(values) if len(values)>1 else None,
            "std_sample":statistics.stdev(values) if len(values)>1 else None,
            "p50":percentile(.5),"p95":percentile(.95),"p99":percentile(.99) if len(values)>=1000 else None}


def lines(path):
    return [json.loads(line) for line in path.read_text(encoding="utf8").splitlines() if line]


def analyze(root):
    output=root/"analysis";output.mkdir(exist_ok=False)
    summary={"method":"Descriptive only. Linear percentiles; sample variance/std; no inferential CI. Closed-loop, warm local shared pool.","load":[],"noisy":[]}
    for folder,key in (("load-001","load"),("noisy-001","noisy")):
        for cell in lines(root/folder/"measurements.jsonl"):
            all_requests=cell["requests"];duration=cell["window_seconds"]
            # Beta is the observed victim; Alpha load is the treatment.
            requests=[r for r in all_requests if key!="noisy" or r["tenant"]=="beta"]
            success=[r for r in requests if r["status"]==200]
            row={"cell":cell["id"],"offered":len(requests),"success":len(success),
                 "errors":len(requests)-len(success),"disclosures":sum(r["unexpected_disclosure"] for r in requests),
                 "window_seconds":duration,"offered_per_second":len(requests)/duration,
                 "success_completed_in_window_per_second":sum(r["finished_ms"]<=duration*1000 for r in success)/duration,
                 "success_including_drain_per_second":len(success)/max(duration,max(r["finished_ms"] for r in requests)/1000),
                 "successful_latency_ms":stats([r["latency_ms"] for r in success]),
                 "resource_samples":len(cell["resources"]),
                 "cpu_mean_percent":statistics.mean(r["cpu_percent"] for r in cell["resources"]),
                 "available_memory_min_mib":min(r["available_memory_mib"] for r in cell["resources"]),
                 "db_connections_max":max(r["db_connections"] for r in cell["resources"]),
                 "queue_depth_max":max(r["queue_depth"] for r in cell["resources"])}
            summary[key].append(row)
    summary["provisioning"]=json.loads((root/"onboarding-001/measurements.json").read_text())+json.loads((root/"manual-003/measurements.json").read_text())
    ai=lines(root/"ai-001/measurements.jsonl")
    summary["ai"]={"n":len(ai),"retrieval_only_ms":stats([r["retrieval_only_ms"] for r in ai]),
                   "agent_stub_ms":stats([r["agent_stub_ms"] for r in ai]),"recall_at_5":statistics.mean(r["recall_at_5"] for r in ai),
                   "mrr":statistics.mean(r["mrr"] for r in ai),"completed":sum(r["strict_completed"] for r in ai),
                   "literal_valid":sum(r["valid_citations"] for r in ai),"claims":sum(r["claims"] for r in ai),
                   "foreign_canaries":sum(r["foreign_canaries"] for r in ai),"actual_model":"NOT RUN","cost":None}
    paths=[p for p in root.rglob("*") if p.is_file() and p.name in {"measurements.jsonl","measurements.json","protocol-lock.json"} and output not in p.parents]
    summary["inputs_sha256"]={p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    (output/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    for key in ("load","noisy"):
        flat=[{**{k:v for k,v in row.items() if k!="successful_latency_ms"},**{"latency_"+k:v for k,v in row["successful_latency_ms"].items()}} for row in summary[key]]
        with (output/(key+".csv")).open("w",newline="") as stream:
            writer=csv.DictWriter(stream,fieldnames=list(flat[0]));writer.writeheader();writer.writerows(flat)
    plot(summary,output)
    print(json.dumps({"load_requests":sum(x['offered'] for x in summary['load']),"ai":summary['ai'],"output":str(output)},indent=2))


def plot(s,out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,2,figsize=(12,8),layout="constrained")
    ax=axes[0,0]
    for tenants in (1,2):
        xs=[];ys=[]
        for clients in (1,2,4):
            rows=[r for r in s['load'] if r['cell'].endswith(f't{tenants}-c{clients}')]
            xs.append(clients);ys.append(statistics.mean(r['success_completed_in_window_per_second'] for r in rows))
        ax.plot(xs,ys,marker='o',label=f'{tenants} active tenant(s)')
    ax.set(title='Warm reads: 3 x 12 s per cell',xlabel='Total closed-loop clients',ylabel='Successes completed / second');ax.legend()
    ax=axes[0,1];groups=[[r['successful_latency_ms']['p95'] for r in s['noisy'] if r['cell'].endswith(condition)] for condition in ('steady_beta','alpha_read_load')]
    if not all(groups):raise ValueError('Missing noisy-neighbor condition')
    ax.boxplot(groups,tick_labels=['Beta 1','Beta 1 + Alpha 3']);ax.set(title='Victim Beta p95: 3 repeats / condition',ylabel='Latency (ms)')
    ax=axes[1,0];p=s['provisioning'];ax.bar(['Auto A','Auto B','Manual recovery','Manual fresh'],[r['technical_ms']/1000 for r in p],color=['#6d5bff','#6d5bff','#999999','#369a86'])
    ax.set(title='Native provisioning: 2 auto, 1 fresh manual, 1 recovery',ylabel='Technical wall time (s)');ax.tick_params(axis='x',rotation=12)
    ax=axes[1,1];a=s['ai'];ax.bar(['Recall@5','MRR','Completion','Literal citation'],[a['recall_at_5'],a['mrr'],a['completed']/a['n'],a['literal_valid']/a['claims']]);ax.set(ylim=(0,1.13),title='4 gold cases x 3 repeats; fixed tools + HTTP stub',ylabel='Fraction; semantic quality NOT RUN');ax.tick_params(axis='x',rotation=12)
    fig.suptitle('P7 local descriptive evaluation | WSL 2 CPU / 2.35 GiB | shared pool, small synthetic data')
    fig.supxlabel('Sources: load-001, noisy-001, onboarding-001, manual-003, ai-001; raw hashes in summary.json',fontsize=9)
    fig.savefig(out/'evaluation.png',dpi=135);fig.savefig(out/'evaluation.svg');plt.close(fig)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,required=True);analyze(parser.parse_args().root)
