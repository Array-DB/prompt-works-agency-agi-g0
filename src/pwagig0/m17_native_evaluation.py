"""Native ARC development ablation; not independent evidence or runtime admission."""
from dataclasses import dataclass, asdict
import json
from time import perf_counter_ns, process_time_ns
from .cognition.cognitive_families import source_group
from .cognition.cross_domain_discovery import TrainingView, ArcPair, GridMeter, GridBudgetExceeded, CandidateRejected, MAX_WORK
from .cognition.skill_graphs import SkillGraph, SkillNode, synthesize, execute_graph, reuse_talent, graph_data, _verify
from .m17_arc_bridge import fit_native, prefixes
from .cognition.adaptive_eligibility import Mode, select, calibrate, calibrate_arbitration
from .m17_decomposition import Evidence, digest
from .m17_telemetry import peak_rss_bytes
from .m17_prefix_qualification import PrefixCertificate, verify_prefix_certificate

ARMS=("direct","flat","adaptive","family","hierarchical","hierarchical_reuse")

@dataclass(frozen=True)
class NativeRow:
    arm: str
    predictions: tuple
    work: int
    evidence: tuple
    anchor: str

def repair_native(talent, view, meter, records, *, prefix_certificates=None):
    """Replay the source, locate a target counterexample, then replace only a
    failed suffix while preserving a certified ancestor closure. Intermediate
    values are source-derived hypotheses, not separately labeled ground truth.
    """
    try:
        _verify(talent,meter)
    except GridBudgetExceeded:
        raise
    except (CandidateRejected,ValueError):
        Evidence.append(records,"source-rejected",getattr(talent,"evidence_digest",None),False)
        return None
    if (talent.source_task_id==view.task_id
            or source_group(talent.source_demonstrations)==source_group(view.demonstrations)):
        Evidence.append(records,"source-overlap",talent.evidence_digest,False)
        return None
    Evidence.append(records,"source-replayed",talent.evidence_digest,True)
    for index,pair in enumerate(view.demonstrations):
        try:
            actual=execute_graph(talent.graph,pair.inputs,meter)
        except CandidateRejected:
            actual=None
        if actual!=pair.outputs:
            Evidence.append(records,"native-counterexample",{"source":talent.evidence_digest,
                            "demonstration":index,"actual":actual,"expected":pair.outputs},False)
            break
    else:
        Evidence.append(records,"native-reuse",{"source":talent.evidence_digest,
                        "graph":graph_data(talent.graph)},True)
        return talent.graph

    # Try the largest ancestor closure first; residual discovery sees only
    # transformed training examples, never the locked query answers.
    if prefix_certificates is not None and type(prefix_certificates) is not tuple:
        raise ValueError("invalid prefix certificate collection")
    for prefix in reversed(prefixes(talent.graph)):
        lineage={"source":talent.evidence_digest,"prefix":graph_data(prefix)}
        try:
            if prefix_certificates is not None:
                qualification_start=meter.work
                certificate=next((c for c in prefix_certificates
                                  if type(c) is PrefixCertificate and c.prefix==prefix
                                  and verify_prefix_certificate(c,talent,view,meter)),None)
                if certificate is None:
                    Evidence.append(records,"prefix-unqualified",lineage,False)
                    continue
                Evidence.append(records,"prefix-qualified",dict(lineage,certificate=certificate.anchor,
                                qualification_work=meter.work-qualification_start),True)
            pairs=tuple(ArcPair(execute_graph(prefix,p.inputs,meter),p.outputs)
                        for p in view.demonstrations)
            lineage["intermediate_digest"]=digest([asdict(p) for p in pairs])
            remaining=meter.max_work-meter.work
            if remaining<=0:
                break
            intermediate=TrainingView(view.task_id,pairs,(pairs[0].inputs,))
            tail=synthesize(intermediate,compose=False,max_work=remaining)
            meter.charge(tail.work)
            lineage["residual_status"]=tail.status
            lineage["residual_work"]=tail.work
            if tail.graph is None or len(prefix.nodes)+len(tail.graph.nodes)>3:
                Evidence.append(records,"prefix-rejected",lineage,False)
                continue
            offset=len(prefix.nodes)
            combined=SkillGraph(prefix.nodes+tuple(SkillNode(tuple(offset+j for j in n.inputs),n.skill)
                                                   for n in tail.graph.nodes),tail.graph.palette)
            if all(execute_graph(combined,p.inputs,meter)==p.outputs for p in view.demonstrations):
                Evidence.append(records,"prefix-transfer",dict(lineage,graph=graph_data(combined)),True)
                return combined
            Evidence.append(records,"prefix-rejected",lineage,False)
        except GridBudgetExceeded:
            raise
        except (CandidateRejected,ValueError):
            Evidence.append(records,"prefix-rejected",lineage,False)
    return None

def evaluate_native(view, *, budget=MAX_WORK, bank=(), families=(), observations=(), telemetry=None, calibration=None, arbitration=None, arms=ARMS, prefix_certificates=None):
    if type(view) is not TrainingView or type(budget) is not int or not 1<=budget<=MAX_WORK:
        raise ValueError("invalid native evaluation")
    if type(arms) is not tuple or not arms or len(set(arms))!=len(arms) or any(a not in ARMS for a in arms):
        raise ValueError("invalid arm selection")
    rows=[]
    calibration=calibrate(()) if calibration is None else calibration
    arbitration=calibrate_arbitration(()) if arbitration is None else arbitration
    for arm in arms:
        start,cpu=perf_counter_ns(),process_time_ns()
        records=[]
        Evidence.append(records,"start",{"arm":arm,"view":asdict(view),"budget":budget},True)
        graph=None
        meter=GridMeter(budget)
        try:
            if arm=="adaptive":
                eligible=tuple(t for t in bank if t.source_task_id!=view.task_id
                               and source_group(t.source_demonstrations)!=source_group(view.demonstrations))
                selected=select(view,eligible,Mode.ADAPTIVE,calibration,arbitration,max_work=budget)
                meter.charge(selected.work)
                graph=selected.talent.graph if selected.talent else None
                Evidence.append(records,"adaptive-selection",asdict(selected),graph is not None)
            if arm in ("family","hierarchical_reuse") and families:
                fit=fit_native(view,families,observations,budget=budget)
                meter.charge(fit.work)
                for event in fit.evidence:
                    Evidence.append(records,"family",asdict(event),event.accepted)
                if fit.talent:
                    graph=fit.talent.graph
            if graph is None and arm=="hierarchical_reuse":
                for talent in bank:
                    if talent.source_task_id==view.task_id or source_group(talent.source_demonstrations)==source_group(view.demonstrations):
                        continue
                    graph=repair_native(talent,view,meter,records,prefix_certificates=prefix_certificates)
                    if graph is not None:
                        break
            if graph is None and arm!="adaptive" and budget>meter.work:
                result=synthesize(view,compose=arm in ("hierarchical","hierarchical_reuse"),max_work=budget-meter.work,ceiling=1 if arm=="direct" else 320)
                meter.charge(result.work)
                graph=result.graph
                Evidence.append(records,"synthesis",{"status":result.status,"work":result.work},graph is not None)
            predictions=tuple(execute_graph(graph,q,meter) for q in view.queries) if graph is not None else ()
        except (GridBudgetExceeded,CandidateRejected,ValueError) as exc:
            predictions=()
            Evidence.append(records,"failure",type(exc).__name__,False)
        Evidence.append(records,"predictions",{"predictions":predictions,"work":meter.work},bool(predictions))
        rows.append(NativeRow(arm,predictions,meter.work,tuple(records),records[-1].hash))
        if telemetry is not None:
            telemetry.append({"arm":arm,"elapsed_ns":perf_counter_ns()-start,"cpu_ns":process_time_ns()-cpu,"process_peak_rss_bytes":peak_rss_bytes()})
    return tuple(rows)

def score_native(row, answers, *, view=None, anchor=None):
    """Fail closed on invalid evidence. Supply the original view and externally
    committed anchor when scoring a frozen prediction; legacy callers may omit them.
    """
    try:
        if (type(row) is not NativeRow or not row.predictions
                or type(row.evidence) is not tuple
                or any(type(e) is not Evidence for e in row.evidence)
                or not Evidence.verify(row.evidence)):
            return False
        first,last=row.evidence[0],row.evidence[-1]
        if (first.event!="start" or last.event!="predictions"
                or first.accepted is not True or last.accepted is not True
                or row.anchor!=last.hash or (anchor is not None and row.anchor!=anchor)):
            return False
        start=json.loads(first.payload)
        terminal=json.loads(last.payload)
        if type(start) is not dict or type(terminal) is not dict:
            return False
        budget=start.get("budget")
        if view is not None and (type(view) is not TrainingView
                or digest(start.get("view"))!=digest(asdict(view))
                or len(row.predictions)!=len(view.queries)):
            return False
        return (row.arm in ARMS and start.get("arm")==row.arm
                and type(budget) is int and 1<=budget<=MAX_WORK
                and type(row.work) is int and 0<=row.work<=budget
                and digest(terminal)==digest({"predictions":row.predictions,"work":row.work})
                and row.predictions==tuple(answers))
    except (TypeError, ValueError, AttributeError, IndexError, KeyError, OverflowError):
        return False
