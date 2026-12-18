"""Development comparison only. Independent provenance requires external review."""
from dataclasses import asdict
from math import comb
from time import perf_counter_ns, process_time_ns
from .m17_native_evaluation import evaluate_native, score_native, ARMS
from .m17_arc_bridge import admission
from .cognition.family_benchmark import (_calibration, ACQUISITION_TASKS, ARM_NAMES, _episode, candidate_order, _object_episode, _relational_episode, _graph_episode, _adaptive_episode, Mode, _family_episode, graph_data, _family_record)
from .m17_decomposition import digest
from .m17_accounting import account
from .m17_telemetry import measure, peak_rss_bytes
from .cognition.adaptive_eligibility import Calibration, Arbitration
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

def paired_summary(candidate, baseline):
    """Matched task counts and exact two-sided McNemar/binomial p-value.
    Descriptive comparison, not a multiple-testing-corrected promotion decision.
    """
    counts=paired(candidate,baseline)
    wins,losses=counts["candidate_only"],counts["baseline_only"]
    discordant=wins+losses
    p=min(1.,2*sum(comb(discordant,k) for k in range(min(wins,losses)+1))/(2**discordant)) if discordant else 1.
    return dict(counts,tasks=len(candidate),candidate_solved=wins+counts["both"],
                baseline_solved=losses+counts["both"],net_solves=wins-losses,exact_two_sided_p=p)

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
    acquired=acquire(development,root)
    acquisition_timing={"elapsed_ns":perf_counter_ns()-start,"cpu_ns":process_time_ns()-cpu,"process_peak_rss_bytes":peak_rss_bytes()}
    bank,families,acquisition,induction,status=acquired
    historical_timing=[]
    old,details=_shared_historical(development,locked,acquired=acquired,telemetry=historical_timing)
    qualified,probes=details['qualified_families'],details['family_calibration']
    observations=tuple(FamilyObservation(p["family_digest"],source_group(next(t.view.demonstrations for t in development if t.view.task_id==p["task_id"])),p["success"]) for p in probes)
    calibration=Calibration(**details["m15_calibration"])
    arbitration=Arbitration(**details["m15_arbitration"])
    rows={a:[] for a in ARMS}
    telemetry=[]
    for task in locked:
        task_timing=[]
        for row in evaluate_native(task.view,budget=MAX_WORK,bank=bank,families=families,observations=observations,telemetry=task_timing,calibration=calibration,arbitration=arbitration):
            rows[row.arm].append({"task_id":task.view.task_id,"solved":score_native(row,task.answers,view=task.view),"result":asdict(row)})
        telemetry.extend(dict(t,task_id=task.view.task_id) for t in task_timing)
    outcomes={a:{r["task_id"]:r["solved"] for r in rr} for a,rr in rows.items()}
    outcomes.update({a:{r["task_id"]:r["solved"] for r in rr if r["split"]=="locked"} for a,rr in old.items()})
    comparisons={a:paired(outcomes["hierarchical_reuse"],v) for a,v in outcomes.items() if a!="hierarchical_reuse"}
    report={"native":rows,"historical":old,"historical_acquisition":details,"native_acquisition":acquisition,
            "native_induction_work":induction,"native_induction_status":status,"qualification":probes,
            "qualified":qualified,"paired":comparisons,"paired_summary":{a:paired_summary(outcomes["hierarchical_reuse"],v) for a,v in outcomes.items() if a!="hierarchical_reuse"},
            "solve_counts":{a:{"solved":sum(v.values()),"tasks":len(v)} for a,v in outcomes.items()},"gate":admission(),"provider_calls":0,
            "elapsed_ns":perf_counter_ns()-start,"cpu_ns":process_time_ns()-cpu}
    work={a:sum(r["result"]["work"] for r in rr) for a,rr in rows.items()}
    work.update({a:sum(r["work"] for r in rr if r["split"]=="locked") for a,rr in old.items()})
    warm={"adaptive","family","hierarchical_reuse","m14-reuse"} | {a for a in old if a.startswith(("m15-","m16-"))}
    report["standalone_costs"]=account(details,work,warm)
    report["cost_policy"]="Full shared setup charged to each warm arm independently; modeled work only"
    report["evidence_digest"]=digest({k:v for k,v in report.items() if k not in ("elapsed_ns","cpu_ns")})
    report["physical_telemetry"]={"acquisition":acquisition_timing,"native":telemetry,"historical":historical_timing}
    return report


# Historical arm dispatch preserved from pinned M16; only acquisition injection differs.
def _shared_historical(development,locked,*,acquired,telemetry=None):
    if telemetry is None:
        telemetry=[]
    bank,families,acquisition,induction_work,induction_status=acquired
    cal,arb,m15probes,m15costs=measure(telemetry,"m15-calibration",lambda:_calibration(development,bank))
    qualified,probes=measure(telemetry,"m16-calibration",lambda:family_calibration(development[ACQUISITION_TASKS:],families))
    rows={name:[] for name in ARM_NAMES}
    for task in development+locked:
        group=source_group(task.view.demonstrations)
        eligible=tuple(t for t in bank if t.source_task_id!=task.view.task_id and source_group(t.source_demonstrations)!=group)
        candidates=tuple(f for f in families if task.view.task_id not in {t.source_task_id for t in f.sources} and group not in f.source_groups)
        qualified_here=tuple(f.evidence_digest for f in candidates if f.evidence_digest in qualified)
        rows["m11-wide"].append(measure(telemetry,"m11-wide",lambda:_episode(task,candidate_order("cold",task.view.task_id),91),task_id=task.view.task_id))
        rows["m12-single"].append(measure(telemetry,"m12-single",lambda:_object_episode(task,False),task_id=task.view.task_id));rows["m12-compose"].append(measure(telemetry,"m12-compose",lambda:_object_episode(task,True),task_id=task.view.task_id))
        rows["m13-full"].append(measure(telemetry,"m13-full",lambda:_relational_episode(task,False),task_id=task.view.task_id));rows["m13-cegis"].append(measure(telemetry,"m13-cegis",lambda:_relational_episode(task,True),task_id=task.view.task_id))
        rows["m14-direct"].append(measure(telemetry,"m14-direct",lambda:_graph_episode(task,compose=False)[0],task_id=task.view.task_id));rows["m14-compose"].append(measure(telemetry,"m14-compose",lambda:_graph_episode(task,compose=True)[0],task_id=task.view.task_id))
        rows["m14-reuse"].append(measure(telemetry,"m14-reuse",lambda:_graph_episode(task,compose=True,bank=eligible)[0],task_id=task.view.task_id))
        for name,mode in (("m15-static",Mode.STATIC),("m15-adaptive",Mode.ADAPTIVE),("m15-selective",Mode.SELECTIVE),("m15-ungated-reference",Mode.UNGATED_REFERENCE)):
            rows[name].append(measure(telemetry,name,lambda:_adaptive_episode(task,eligible,mode,cal,arb),task_id=task.view.task_id))
        rows["m16-qualified-family"].append(measure(telemetry,"m16-qualified-family",lambda:_family_episode(task,eligible,candidates,qualified_here,cal,arb),task_id=task.view.task_id))
        rows["m16-ungated-family"].append(measure(telemetry,"m16-ungated-family",lambda:_family_episode(task,eligible,candidates,tuple(f.evidence_digest for f in candidates),cal,arb),task_id=task.view.task_id))
    return rows,{"acquisition":acquisition,"acquisition_work":sum(r["work"] for r in acquisition),
                 "bank":[{"task_id":t.source_task_id,"evidence_digest":t.evidence_digest,"graph":graph_data(t.graph)} for t in bank],
                 "family_induction_work":induction_work,"family_induction_status":induction_status,
                 "families":[_family_record(f) for f in families],"qualified_families":qualified,"family_calibration":probes,
                 "family_calibration_work":sum(r["work"] for r in probes),
                 "calibration_task_ids":[t.view.task_id for t in development[ACQUISITION_TASKS:]],
                 "m15_calibration":asdict(cal),"m15_arbitration":asdict(arb),"m15_calibration_probes":m15probes,"m15_calibration_costs":m15costs}

