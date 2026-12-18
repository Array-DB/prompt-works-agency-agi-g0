"""Native M16 interoperability; experimental, no runtime admission."""
from dataclasses import dataclass
from time import perf_counter_ns, process_time_ns
from .cognition.skill_graphs import SkillGraph, SkillNode, execute_graph, graph_data, certify_talent, reuse_talent
from .cognition.cross_domain_discovery import TrainingView, GridMeter, GridBudgetExceeded, CandidateRejected, MAX_WORK
from .cognition.cognitive_families import fit_family, qualify, source_group
from .cognition.family_benchmark import evaluate_arms
from .m17_decomposition import Evidence

def prefixes(graph):
    if type(graph) is not SkillGraph:
        raise ValueError("typed graph required")
    result=[]
    for endpoint in range(1,len(graph.nodes)):
        needed={endpoint}
        for i in range(endpoint,0,-1):
            if i in needed:
                needed.update(graph.nodes[i-1].inputs)
        mapping={old:new for new,old in enumerate(sorted(needed))}
        nodes=tuple(SkillNode(tuple(mapping[j] for j in graph.nodes[i-1].inputs),graph.nodes[i-1].skill) for i in sorted(needed) if i)
        result.append(SkillGraph(nodes))
    return tuple(result)

@dataclass(frozen=True)
class Fit:
    talent: object
    fragments: tuple
    work: int
    evidence: tuple
    elapsed_ns: int
    cpu_ns: int

def fit_native(view, families, observations, *, budget=MAX_WORK):
    if type(view) is not TrainingView or type(budget) is not int or not 1<=budget<=MAX_WORK:
        raise ValueError("invalid native fit")
    start,cpu=perf_counter_ns(),process_time_ns()
    meter=GridMeter(budget)
    records=[]
    eligible=qualify(families,observations)
    group=source_group(view.demonstrations)
    Evidence.append(records,"native-start",{"task":view.task_id,"eligible":eligible,"budget":budget},True)
    for family in families:
        if family.evidence_digest not in eligible or group in family.source_groups or view.task_id in {t.source_task_id for t in family.sources}:
            continue
        try:
            fit=fit_family(family,view,meter)
            fragments=prefixes(fit.talent.graph)
            Evidence.append(records,"native-fit",{"family":family.evidence_digest,"talent":fit.talent.evidence_digest,"fragments":[graph_data(g) for g in fragments]},True)
            return Fit(fit.talent,fragments,meter.work,tuple(records),perf_counter_ns()-start,process_time_ns()-cpu)
        except GridBudgetExceeded:
            Evidence.append(records,"budget",family.evidence_digest,False)
            break
        except (ValueError,CandidateRejected):
            Evidence.append(records,"rejected",family.evidence_digest,False)
    Evidence.append(records,"abstain",meter.work,False)
    return Fit(None,(),meter.work,tuple(records),perf_counter_ns()-start,process_time_ns()-cpu)

def inherit_native(talent, target, meter):
    """Only replay-certified native talents; extracted graphs alone are not evidence."""
    return reuse_talent(talent,target,meter)

def historical(development,locked,*,root):
    """Existing M11–M16 adapters; caller must independently validate split provenance."""
    return evaluate_arms(development,locked,root=root)

def admission():
    return {"verdict":"rejected","reason":"Independent M17 paired evidence and net cost not established"}
