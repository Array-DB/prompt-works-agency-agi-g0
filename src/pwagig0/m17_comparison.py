"""Development comparison only. Independent provenance requires external review."""
from dataclasses import asdict
from time import perf_counter_ns, process_time_ns
from .m17_native_evaluation import evaluate_native, score_native, ARMS
from .m17_arc_bridge import historical, admission
from .m17_decomposition import digest
from .cognition.family_benchmark import acquire, family_calibration
from .cognition.cognitive_families import FamilyObservation, source_group
from .cognition.cross_domain_discovery import MAX_WORK

def paired(candidate, baseline):
    if set(candidate)!=set(baseline):
        raise ValueError("unpaired task identities")
    return {"candidate_only":sum(candidate[k] and not baseline[k] for k in candidate),
            "baseline_only":sum(baseline[k] and not candidate[k] for k in candidate),
            "both":sum(candidate[k] and baseline[k] for k in candidate),
            "neither":sum(not candidate[k] and not baseline[k] for k in candidate)}

def compare(development, locked, *, root):
    development,locked=tuple(development),tuple(locked)
    ids=[t.view.task_id for t in development+locked]
    if len(development)!=24 or len(locked)<36 or len(ids)!=len(set(ids)):
        raise ValueError("disjoint 24 development and >=36 locked tasks required")
    if any(t.split!="exploratory" for t in development) or any(t.split!="locked" for t in locked):
        raise ValueError("split mismatch")
    groups={source_group(t.view.demonstrations) for t in development}
    if any(source_group(t.view.demonstrations) in groups for t in locked):
        raise ValueError("overlapping demonstration group")
    start,cpu=perf_counter_ns(),process_time_ns()
    old,details=historical(development,locked,root=root)
    bank,families,acquisition,induction,status=acquire(development,root)
    qualified,probes=family_calibration(development[12:],families)
    observations=tuple(FamilyObservation(p["family_digest"],p["group"],p["success"]) for p in probes if "group" in p)
    rows={a:[] for a in ARMS}
    for task in locked:
        for row in evaluate_native(task.view,budget=MAX_WORK,bank=bank,families=families,observations=observations):
            rows[row.arm].append({"task_id":task.view.task_id,"solved":score_native(row,task.answers),"result":asdict(row)})
    outcomes={a:{r["task_id"]:r["solved"] for r in rr} for a,rr in rows.items()}
    outcomes.update({a:{r["task_id"]:r["solved"] for r in rr if r["split"]=="locked"} for a,rr in old.items()})
    comparisons={a:paired(outcomes["hierarchical_reuse"],v) for a,v in outcomes.items() if a!="hierarchical_reuse"}
    report={"native":rows,"historical":old,"historical_acquisition":details,"native_acquisition":acquisition,
            "native_induction_work":induction,"native_induction_status":status,"qualification":probes,
            "qualified":qualified,"paired":comparisons,"gate":admission(),"provider_calls":0,
            "elapsed_ns":perf_counter_ns()-start,"cpu_ns":process_time_ns()-cpu}
    report["evidence_digest"]=digest({k:v for k,v in report.items() if k not in ("elapsed_ns","cpu_ns")})
    return report
