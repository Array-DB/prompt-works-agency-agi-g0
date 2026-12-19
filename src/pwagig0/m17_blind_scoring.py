"""Two-phase offline benchmark. Process separation is not a filesystem sandbox."""
from copy import deepcopy
from dataclasses import asdict
import json
import os
from pathlib import Path
import subprocess
import sys
from .cognition.cross_domain_discovery import ArcTask, ArcPair, TrainingView
from .cognition.family_benchmark import ARM_NAMES
from .cognition.skill_first import digest as historical_digest
from .m17_comparison import compare, paired, paired_summary
from .m17_decomposition import Evidence, digest
from .m17_native_evaluation import ARMS, NativeRow, score_native

def worker_request(development,locked,*,root,isolated_physical=False,strict_prefixes=False):
    """Only development answers cross the worker boundary."""
    return {"root":str(root),"development":[asdict(t) for t in development],
            "locked":[asdict(t.view) for t in locked],"isolated_physical":isolated_physical,"strict_prefixes":strict_prefixes}

def _tuples(value):
    return tuple(map(_tuples,value)) if isinstance(value,list) else value

def _view(data):
    return TrainingView(data["task_id"],tuple(ArcPair(_tuples(p["inputs"]),_tuples(p["outputs"]))
                         for p in data["demonstrations"]),_tuples(data["queries"]))

def strip_scores(report):
    """Discard all dummy locked-label-derived fields and wall-clock measurements."""
    result=deepcopy(report)
    for k in ("paired","paired_summary","solve_counts","evidence_digest","elapsed_ns","cpu_ns","physical_telemetry"):
        result.pop(k,None)
    for rows in result["native"].values():
        for row in rows:
            row.pop("solved",None)
    for rows in result["historical"].values():
        for row in rows:
            if row["split"]=="locked":
                for k in ("gold_digests","solved","correct_test_pairs"):
                    row.pop(k,None)
    return result

def _predict(request):
    development=tuple(ArcTask("exploratory",_view(t["view"]),_tuples(t["answers"]))
                      for t in request["development"])
    # Historical adapters retain their exact interface. A fixed synthetic
    # one-cell answer permits execution, but its derived scores are discarded.
    locked=tuple(ArcTask("locked",view,tuple(((0,),) for _ in view.queries))
                 for view in map(_view,request["locked"]))
    report=compare(development,locked,root=Path(request["root"]),isolated_physical=request.get("isolated_physical",False),strict_prefixes=request.get("strict_prefixes",False))
    return {"predictions":strip_scores(report),
            "telemetry":{k:report[k] for k in ("elapsed_ns","cpu_ns","physical_telemetry")}}

def score_predictions(predictions,locked,*,anchor):
    """Score only after verifying the previously committed prediction artifact."""
    if digest(predictions)!=anchor:
        raise ValueError("prediction artifact mismatch")
    result=deepcopy(predictions)
    by_id={t.view.task_id:t for t in locked}
    if len(by_id)!=len(locked) or not by_id:
        raise ValueError("invalid locked identities")
    if set(result["native"])!=set(ARMS) or set(result["historical"])!=set(ARM_NAMES):
        raise ValueError("incomplete arm set")
    outcomes={}
    for arm,rows in result["native"].items():
        if len(rows)!=len(by_id) or {r["task_id"] for r in rows}!=set(by_id):
            raise ValueError("incomplete native task set")
        outcomes[arm]={}
        for entry in rows:
            task=by_id[entry["task_id"]]
            r=entry["result"]
            row=NativeRow(r["arm"],_tuples(r["predictions"]),r["work"],
                          tuple(Evidence(**e) for e in r["evidence"]),r["anchor"])
            if row.arm!=arm:
                raise ValueError("native arm mismatch")
            entry["solved"]=score_native(row,task.answers,view=task.view,anchor=row.anchor)
            outcomes[arm][task.view.task_id]=entry["solved"]
    for arm,rows in result["historical"].items():
        selected=[r for r in rows if r["split"]=="locked"]
        if len(selected)!=len(by_id) or {r["task_id"] for r in selected}!=set(by_id):
            raise ValueError("incomplete historical task set")
        outcomes[arm]={}
        for row in selected:
            task=by_id[row["task_id"]]
            gold=[historical_digest(a) for a in task.answers]
            predicted=row["prediction_digests"]
            if len(predicted)!=len(gold) or row["test_pairs"]!=len(gold):
                raise ValueError("historical prediction count mismatch")
            exact=[p==g for p,g in zip(predicted,gold)]
            row.update(gold_digests=gold,correct_test_pairs=sum(exact),solved=all(exact))
            outcomes[arm][row["task_id"]]=row["solved"]
    candidate=outcomes["hierarchical_reuse"]
    result["paired"]={a:paired(candidate,v) for a,v in outcomes.items() if a!="hierarchical_reuse"}
    result["paired_summary"]={a:paired_summary(candidate,v) for a,v in outcomes.items() if a!="hierarchical_reuse"}
    result["solve_counts"]={a:{"solved":sum(v.values()),"tasks":len(v)} for a,v in outcomes.items()}
    result["prediction_anchor"]=anchor
    result["evidence_digest"]=digest(result)
    return result

def run_blind(development,locked,*,repo,predictions_path,isolated_physical=False,strict_prefixes=False):
    """Run predictor with a label-free request, seal predictions, then score.

    The caller must put the data in independent custody for an audited run;
    subprocess isolation alone does not deny access to the shared filesystem.
    """
    repo=Path(repo).resolve()
    predictions_path=Path(predictions_path)
    if predictions_path.exists():
        raise ValueError("prediction artifact already exists")
    request=worker_request(development,locked,root=repo/"research/data/arc-agi-m16",isolated_physical=isolated_physical,strict_prefixes=strict_prefixes)
    env=dict(os.environ,PYTHONPATH=str(repo/"src"))
    proc=subprocess.run([sys.executable,"-m","pwagig0.m17_blind_scoring"],cwd=repo,
                        input=json.dumps(request),text=True,capture_output=True,check=True,
                        timeout=3600,env=env)
    response=json.loads(proc.stdout)
    predictions=response["predictions"]
    anchor=digest(predictions)
    with predictions_path.open("x",encoding="utf-8") as file:
        json.dump({"anchor":anchor,"predictions":predictions},file,sort_keys=True,allow_nan=False)
        file.flush()
        os.fsync(file.fileno())
    # Reopen the sealed artifact rather than reusing a mutable worker result.
    sealed=json.loads(predictions_path.read_text(encoding="utf-8"))
    report=score_predictions(sealed["predictions"],locked,anchor=anchor)
    report.update(response["telemetry"])
    return report

if __name__=="__main__":
    json.dump(_predict(json.load(sys.stdin)),sys.stdout,sort_keys=True,allow_nan=False)
