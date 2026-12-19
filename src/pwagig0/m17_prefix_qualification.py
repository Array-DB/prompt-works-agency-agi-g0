"""Labeled intermediate replay for M17. Authorship independence is external."""
from dataclasses import asdict, dataclass
from .cognition.cross_domain_discovery import TrainingView, GridMeter, GridBudgetExceeded, CandidateRejected
from .cognition.skill_graphs import SkillGraph, VerifiedTalent, graph_data, execute_graph, _verify
from .m17_arc_bridge import prefixes
from .m17_decomposition import Evidence

MIN_LABEL_GROUPS=3

@dataclass(frozen=True)
class PrefixCertificate:
    source_digest: str
    prefix: SkillGraph
    observations: tuple
    anchor: str

@dataclass(frozen=True)
class Qualification:
    certificate: PrefixCertificate | None
    evidence: tuple
    work: int

def qualify_prefix(source, prefix, observations, meter):
    """Require disjoint labeled intermediate examples and source replay.

    Exact input disjointness and successful replay are mechanical checks, not
    proof that an external author supplied these intermediate labels.
    """
    if (type(source) is not VerifiedTalent or type(prefix) is not SkillGraph
            or type(observations) is not tuple or len(observations)>64 or type(meter) is not GridMeter
            or any(type(v) is not TrainingView for v in observations)):
        raise ValueError("invalid prefix qualification")
    start=meter.work
    records=[]
    Evidence.append(records,"prefix-qualification-start",{
        "source":source.evidence_digest,"prefix":graph_data(prefix),
        "observations":[asdict(v) for v in observations]},True)
    def reject(reason):
        Evidence.append(records,"prefix-qualification-rejected",reason,False)
        return Qualification(None,tuple(records),meter.work-start)
    try:
        _verify(source,meter)
    except GridBudgetExceeded:
        raise
    except (CandidateRejected,ValueError):
        return reject("source replay failed")
    if prefix not in prefixes(source.graph):
        return reject("not a source ancestor closure")
    if len(observations)<MIN_LABEL_GROUPS:
        return reject("insufficient label groups")
    ids={source.source_task_id}
    inputs={p.inputs for p in source.source_demonstrations}
    for view in observations:
        current={p.inputs for p in view.demonstrations}
        if view.task_id in ids or current & inputs or len(current)!=len(view.demonstrations):
            return reject("overlapping label identities or demonstration inputs")
        ids.add(view.task_id)
        inputs.update(current)
        try:
            for index,pair in enumerate(view.demonstrations):
                actual=execute_graph(prefix,pair.inputs,meter)
                accepted=actual==pair.outputs
                Evidence.append(records,"prefix-label-replay",{"task":view.task_id,"index":index,
                                "actual":actual,"expected":pair.outputs},accepted)
                if not accepted:
                    return reject("labeled intermediate mismatch")
        except GridBudgetExceeded:
            raise
        except (CandidateRejected,ValueError):
            return reject("labeled intermediate execution rejected")
    Evidence.append(records,"prefix-qualification-accepted",{"groups":len(observations),"work":meter.work-start},True)
    certificate=PrefixCertificate(source.evidence_digest,prefix,observations,records[-1].hash)
    return Qualification(certificate,tuple(records),meter.work-start)

def verify_prefix_certificate(certificate,source,target,meter):
    """Rebuild the chain from original labeled observations; exclude target overlap."""
    if (type(certificate) is not PrefixCertificate or type(target) is not TrainingView
            or type(source) is not VerifiedTalent or type(meter) is not GridMeter
            or type(certificate.prefix) is not SkillGraph or type(certificate.observations) is not tuple
            or len(certificate.observations)>64
            or any(type(v) is not TrainingView for v in certificate.observations)):
        return False
    if certificate.source_digest!=source.evidence_digest:
        return False
    target_inputs={p.inputs for p in target.demonstrations}|set(target.queries)
    if any(v.task_id==target.task_id or any(p.inputs in target_inputs for p in v.demonstrations)
           for v in certificate.observations):
        return False
    replay=qualify_prefix(source,certificate.prefix,certificate.observations,meter)
    return replay.certificate==certificate
