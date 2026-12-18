"""M16 — typed, bounded anti-unification and evidence-governed family reuse.

Only the offline scale/replication and binary panel-mask DSLs are generalized. Structural certificates
prove replay on recorded demonstrations, not equivalence on arbitrary inputs.
No provider, mutable runtime registry, or executable model-generated code.
"""
from __future__ import annotations

from dataclasses import dataclass
import re

from .cross_domain_discovery import (
    ArcPair, TrainingView, GridMeter, GridOp, GridPlan, GridBudgetExceeded,
    CandidateRejected, MAX_WORK, _cells, _grid,
)
from .relational_induction import RelationalProgram, ScaleRule, ScaleMode, Factor, FactorKind, PanelRule, PanelAxis, PanelSplit, PanelLogic
from .object_cognition import _SceneCache
from .skill_graphs import (
    SkillGraph, SkillNode, VerifiedTalent, BANK_CEILING, CANDIDATE_CEILING,
    graph_data, execute_graph, _execute, _verify, _certify,
)
from .adaptive_eligibility import (
    Mode, Calibration, Arbitration, NegativeMemory, target_digest, select,
)
from .skill_first import digest

FAMILY_CEILING = 8
MIN_GROUPS = 3
SUPPORTED_MODES = (ScaleMode.TILE, ScaleMode.STRETCH, ScaleMode.MIRROR_TILE)
# Exclude color-equality and directional first/second (different semantics).
_PANEL_LOGIC = (PanelLogic.AND,PanelLogic.OR,PanelLogic.XOR,PanelLogic.LEFT_ONLY,PanelLogic.RIGHT_ONLY)
_REPLICATION = {
    GridOp.REPEAT_Y:(ScaleMode.TILE,0), GridOp.REPEAT_X:(ScaleMode.TILE,1),
    GridOp.STRETCH_Y:(ScaleMode.STRETCH,0), GridOp.STRETCH_X:(ScaleMode.STRETCH,1),
}


def source_group(pairs: tuple[ArcPair,...]) -> str:
    """Canonical group identity: duplicate/reordered demonstration sets cannot vote twice."""
    if type(pairs) is not tuple or not 1<=len(pairs)<=16 or any(type(p) is not ArcPair for p in pairs):
        raise ValueError("Typed demonstration group required")
    return digest(sorted({digest([p.inputs,p.outputs]) for p in pairs}))


def _graph(prefix, mode, params):
    program=RelationalProgram(ScaleRule(mode,Factor(FactorKind.CONSTANT,params[0]),Factor(FactorKind.CONSTANT,params[1])))
    return SkillGraph(prefix+(SkillNode((len(prefix),),program),))


def _normalize(graph):
    """Recognize exact typed replication semantics, never infer from task names.

    A restricted identity palette is relaxed only as a hypothesis; normalized
    replay on every source is mandatory. Nonidentity and branch maps rejected.
    """
    if any(a!=b for a,b in graph.palette):
        return None
    if any(len(n.inputs)!=1 or n.inputs!=(i,) for i,n in enumerate(graph.nodes)):
        return None
    prefix=graph.nodes[:-1];skill=graph.nodes[-1].skill
    if type(skill) is RelationalProgram and type(skill.rule) is ScaleRule:
        r=skill.rule
        if (r.mode not in SUPPORTED_MODES or r.y_factor.kind is not FactorKind.CONSTANT
                or r.x_factor.kind is not FactorKind.CONSTANT
                or any(tag!=0 or base!=target for base,tag,target in skill.palette)):
            return None
        return prefix,r.mode,(r.y_factor.value,r.x_factor.value)
    if type(skill) is GridPlan and skill.ops and all(op in _REPLICATION for op in skill.ops):
        if any(a!=b for a,b in skill.palette):return None
        modes={_REPLICATION[op][0] for op in skill.ops}
        if len(modes)!=1:return None
        sizes=[1,1]
        for op in skill.ops:sizes[_REPLICATION[op][1]]*=2
        if max(sizes)>30:return None
        return prefix,next(iter(modes)),tuple(sizes)
    return None


@dataclass(frozen=True)
class VerifiedFamily:
    prefix: tuple[SkillNode,...]
    mode: ScaleMode
    fixed_axes: tuple[int|None,int|None]
    observed: tuple[tuple[int,int],...]
    sources: tuple[VerifiedTalent,...]
    source_groups: tuple[str,...]
    evidence_digest: str


@dataclass(frozen=True)
class VerifiedPanelFamily:
    prefix: tuple[SkillNode,...]
    split: PanelSplit
    fixed_axis: PanelAxis|None
    logics: tuple[PanelLogic,...]
    observed: tuple[tuple[str,str],...]
    sources: tuple[VerifiedTalent,...]
    source_groups: tuple[str,...]
    evidence_digest: str


Family = VerifiedFamily|VerifiedPanelFamily
_FAMILY_TYPES=(VerifiedFamily,VerifiedPanelFamily)


def _panel_graph(prefix,axis,split,logic,palette=()):
    return SkillGraph(prefix+(SkillNode((len(prefix),),RelationalProgram(PanelRule(axis,split,logic,True),palette)),))


def _normalize_panel(graph):
    if (any(a!=b for a,b in graph.palette)
            or any(n.inputs!=(i,) for i,n in enumerate(graph.nodes))):
        return None
    skill=graph.nodes[-1].skill
    if type(skill) is not RelationalProgram or type(skill.rule) is not PanelRule:return None
    r=skill.rule
    if not r.mask or r.logic not in _PANEL_LOGIC:return None
    if skill.palette and ({(a,b) for a,b,_ in skill.palette}!={(0,0),(1,0)}
                          or len({c for _,_,c in skill.palette})!=2):return None
    return graph.nodes[:-1],r.split,r.axis,r.logic,skill.palette


def _panel_family(sources,meter):
    members=[];groups=set();ids=set()
    for source in sorted(sources,key=lambda x:x.evidence_digest):
        _verify(source,meter)
        n=_normalize_panel(source.graph)
        if n is None:raise ValueError("Unsupported panel member")
        group=source_group(source.source_demonstrations)
        if group in groups or source.source_task_id in ids:raise ValueError("Repeated source group")
        groups.add(group);ids.add(source.source_task_id)
        prefix,split,axis,logic,palette=n
        for p in source.source_demonstrations:
            if execute_graph(_panel_graph(prefix,axis,split,logic,palette),p.inputs,meter)!=p.outputs:
                raise ValueError("Normalized panel member failed replay")
        members.append((source,group,prefix,split,axis,logic))
    if len(members)<2:raise ValueError("Two independent verified sources required")
    _,_,prefix,split,_,_=members[0]
    if any(p!=prefix or s is not split for _,_,p,s,_,_ in members):raise ValueError("Incompatible panel template")
    observed=tuple(sorted({(a.value,l.value) for _,_,_,_,a,l in members}))
    if len(observed)<2:raise ValueError("No observed panel variation")
    axes={a for _,_,_,_,a,_ in members}
    fixed=next(iter(axes)) if len(axes)==1 else None
    logics=tuple(sorted({l for *_,l in members},key=lambda l:l.value))
    sources=tuple(x[0] for x in members);group_ids=tuple(x[1] for x in members)
    body={"schema":"tcna-m16-panel-family@1","template":graph_data(_panel_graph(prefix,PanelAxis.X,split,PanelLogic.AND)),
          "split":split.value,"fixed_axis":fixed.value if fixed else None,"logics":[l.value for l in logics],
          "observed":observed,"sources":[s.evidence_digest for s in sources],"source_groups":group_ids}
    return VerifiedPanelFamily(prefix,split,fixed,logics,observed,sources,group_ids,digest(body))


def _family(sources,meter):
    """Canonical replay and anti-unification of distinct parameterized members."""
    normalized=[];groups=set();ids=set()
    for source in sorted(sources,key=lambda x:x.evidence_digest):
        _verify(source,meter)
        n=_normalize(source.graph)
        if n is None:raise ValueError("Unsupported family member")
        group=source_group(source.source_demonstrations)
        if group in groups or source.source_task_id in ids:raise ValueError("Repeated source group")
        groups.add(group);ids.add(source.source_task_id)
        prefix,mode,params=n
        for p in source.source_demonstrations:
            if execute_graph(_graph(prefix,mode,params),p.inputs,meter)!=p.outputs:
                raise ValueError("Normalized member failed replay")
        normalized.append((source,group,prefix,mode,params))
    if len(normalized)<2:raise ValueError("Two independent verified sources required")
    _,_,prefix,mode,_=normalized[0]
    if any(p!=prefix or m is not mode for _,_,p,m,_ in normalized):
        raise ValueError("Incompatible structural skeleton")
    observed=tuple(sorted({params for *_,params in normalized}))
    if len(observed)<2:raise ValueError("No observed parameter variation")
    fixed=tuple(observed[0][i] if len({v[i] for v in observed})==1 else None for i in range(2))
    members=tuple(s for s,*_ in normalized);group_ids=tuple(g for _,g,*_ in normalized)
    body={"schema":"tcna-m16-family@1","mode":mode.value,"template":graph_data(_graph(prefix,mode,(1,1))),
          "fixed_axes":fixed,"observed":observed,"sources":[s.evidence_digest for s in members],"source_groups":group_ids}
    return VerifiedFamily(prefix,mode,fixed,observed,members,group_ids,digest(body))


def discover_families(bank: tuple[VerifiedTalent,...],meter: GridMeter)->tuple[Family,...]:
    if (type(bank) is not tuple or len(bank)>BANK_CEILING or any(type(s) is not VerifiedTalent for s in bank)
            or type(meter) is not GridMeter):
        raise ValueError("Bounded typed family bank required")
    groups={}
    for source in sorted(bank,key=lambda t:str(t.evidence_digest)):
        try:
            _verify(source,meter)
            n=_normalize(source.graph);panel=_normalize_panel(source.graph)
            if n is not None:
                prefix,mode,_=n
                key=("scale",digest(graph_data(_graph(prefix,mode,(1,1)))))
            elif panel is not None:
                prefix,split,*_=panel
                key=("panel",digest(graph_data(_panel_graph(prefix,PanelAxis.X,split,PanelLogic.AND))))
            else:continue
            group=groups.setdefault(key,[])
            if not any(t.source_task_id==source.source_task_id or source_group(t.source_demonstrations)==source_group(source.source_demonstrations) for t in group):
                group.append(source)
        except GridBudgetExceeded:raise
        except ValueError:continue
    result=[]
    for (kind,_),members in sorted(groups.items()):
        try:result.append((_panel_family if kind=="panel" else _family)(tuple(members),meter))
        except GridBudgetExceeded:raise
        except ValueError:continue
        if len(result)==FAMILY_CEILING:break
    return tuple(result)


def verify_family(family: Family,meter: GridMeter)->None:
    if (type(family) not in _FAMILY_TYPES or type(meter) is not GridMeter
            or type(family.sources) is not tuple or not 2<=len(family.sources)<=BANK_CEILING
            or any(type(s) is not VerifiedTalent for s in family.sources)):
        raise ValueError("Typed bounded family evidence required")
    rebuild=_panel_family if type(family) is VerifiedPanelFamily else _family
    if rebuild(family.sources,meter)!=family:raise ValueError("Family evidence mismatch")


@dataclass(frozen=True)
class FamilyFit:
    talent: VerifiedTalent
    parameters: tuple[int,int]|tuple[str,str]
    novel_parameters: bool


def _panel_truth(logic,a,b):
    return {PanelLogic.AND:a and b,PanelLogic.OR:a or b,PanelLogic.XOR:a!=b,
            PanelLogic.LEFT_ONLY:a and not b,PanelLogic.RIGHT_ONLY:b and not a}[logic]


def _fit_panel(family,view,meter):
    # Derive the entire occupancy relation from target demos; this is one
    # constraint-solving hypothesis, not a free enumeration of executable graphs.
    tables={}
    gap=int(family.split is PanelSplit.DIVIDER)
    allowed=(family.fixed_axis,) if family.fixed_axis is not None else (PanelAxis.X,PanelAxis.Y)
    for axis in allowed:
        table={};valid=True
        for p in view.demonstrations:
            x=p.inputs;cache=_SceneCache()
            for node in family.prefix:x=_execute(node.skill,(x,),meter,cache)
            h,w=len(x),len(x[0]);y,z=len(p.outputs),len(p.outputs[0])
            meter.charge(_cells(x)+_cells(p.outputs))
            if ((h,w)!=(y,2*z+gap) if axis is PanelAxis.X else (h,w)!=(2*y+gap,z)):
                valid=False;break
            if gap:
                divider=tuple(row[z] for row in x) if axis is PanelAxis.X else x[y]
                if len(set(divider))!=1:valid=False;break
            for i,row in enumerate(p.outputs):
                for j,color in enumerate(row):
                    a=x[i][j];b=x[i][j+z+gap] if axis is PanelAxis.X else x[i+y+gap][j]
                    key=(bool(a),bool(b))
                    if key in table and table[key]!=color:valid=False;break
                    table[key]=color
                if not valid:break
            if not valid:break
        # All four truth states and two distinct labels must be observed.
        if valid and len(table)==4 and len(set(table.values()))==2:tables[axis]=table
    matches=[]
    for axis,table in tables.items():
        for logic in family.logics:
            meter.charge(4)
            labels={}
            for (a,b),color in sorted(table.items()):
                truth=int(_panel_truth(logic,a,b))
                if truth in labels and labels[truth]!=color:break
                labels[truth]=color
            else:
                if set(labels)=={0,1} and labels[0]!=labels[1]:
                    matches.append((axis,logic,((0,0,labels[0]),(1,0,labels[1]))))
    if len(matches)!=1:raise CandidateRejected("Inconsistent or ambiguous binary panel relation")
    axis,logic,palette=matches[0]
    params=(axis.value,logic.value)
    talent=_certify(_panel_graph(family.prefix,axis,family.split,logic,palette),view,meter,family.evidence_digest)
    return FamilyFit(talent,params,params not in family.observed)


def _fit_verified(family,view,meter):
    if (view.task_id in {s.source_task_id for s in family.sources}
            or source_group(view.demonstrations) in family.source_groups):
        raise ValueError("Self-source family transfer")
    if type(family) is VerifiedPanelFamily:return _fit_panel(family,view,meter)
    ratios=set()
    for p in view.demonstrations:
        x=p.inputs;cache=_SceneCache()
        for node in family.prefix:x=_execute(node.skill,(x,),meter,cache)
        h,w=len(x),len(x[0]);y,z=len(p.outputs),len(p.outputs[0])
        meter.charge(_cells(x)+_cells(p.outputs))
        if y%h or z%w:raise CandidateRejected("Nonintegral shape relation")
        ratios.add((y//h,z//w))
    if len(ratios)!=1:raise CandidateRejected("Inconsistent scale relation")
    params=next(iter(ratios))
    if any(not 1<=p<=30 or (slot is not None and slot!=p) for slot,p in zip(family.fixed_axes,params)):
        raise CandidateRejected("Parameter violates family constraint")
    graph=_graph(family.prefix,family.mode,params)
    return FamilyFit(_certify(graph,view,meter,family.evidence_digest),params,params not in family.observed)


def fit_family(family: Family,view: TrainingView,meter: GridMeter)->FamilyFit:
    if type(view) is not TrainingView:raise ValueError("Training-only view required")
    verify_family(family,meter)
    return _fit_verified(family,view,meter)


@dataclass(frozen=True)
class FamilyObservation:
    family_digest: str
    group: str
    success: bool

    def __post_init__(self):
        if (type(self.family_digest) is not str or re.fullmatch(r"[a-f0-9]{64}",self.family_digest) is None
                or type(self.group) is not str or re.fullmatch(r"[a-z0-9-]{1,80}",self.group) is None
                or type(self.success) is not bool):
            raise ValueError("Invalid group observation")


def qualify(families, observations):
    """At least 3 distinct calibration groups and >=80% exact query success."""
    if (type(families) is not tuple or len(families)>FAMILY_CEILING or any(type(f) not in _FAMILY_TYPES for f in families)
            or type(observations) is not tuple or len(observations)>4096
            or any(type(o) is not FamilyObservation for o in observations)):
        raise ValueError("Bounded typed qualification evidence")
    keys={f.evidence_digest for f in families}
    if len(keys)!=len(families):raise ValueError("Duplicate family")
    votes={}
    for o in observations:
        key=(o.family_digest,o.group)
        if o.family_digest not in keys or key in votes:raise ValueError("Duplicate or unknown family vote")
        votes[key]=o.success
    eligible=[]
    for f in families:
        rows=[success for (key,_),success in votes.items() if key==f.evidence_digest]
        if len(rows)>=MIN_GROUPS and 5*sum(rows)>=4*len(rows):eligible.append(f.evidence_digest)
    return tuple(eligible)


@dataclass(frozen=True)
class FamilySelection:
    talent: VerifiedTalent|None
    status: str
    attempts: int
    family_attempts: int
    family_digest: str|None
    novel_parameters: bool
    work: int
    negative_count: int
    negative_digest: str
    static_attempts: int
    adaptation_attempts: int
    composition_attempts: int


def select_family(view,bank,families,eligible,calibration,arbitration,*,ceiling=CANDIDATE_CEILING,max_work=MAX_WORK):
    if (type(view) is not TrainingView or type(bank) is not tuple or len(bank)>BANK_CEILING
            or any(type(t) is not VerifiedTalent for t in bank) or type(families) is not tuple
            or len(families)>FAMILY_CEILING or any(type(f) not in _FAMILY_TYPES for f in families)
            or type(eligible) is not tuple or len(set(eligible))!=len(eligible)
            or not set(eligible)<={f.evidence_digest for f in families}
            or type(calibration) is not Calibration or type(arbitration) is not Arbitration
            or type(ceiling) is not int or not 1<=ceiling<=CANDIDATE_CEILING):
        raise ValueError("Typed frozen family selector required")
    meter=GridMeter(max_work);negative=NegativeMemory()
    attempts=0
    if eligible:
        probe=GridMeter(max(1,max_work//4))
        for f in families:
            if f.evidence_digest not in eligible or attempts>=max(1,ceiling//4):continue
            if negative.contains(target_digest(view),f.evidence_digest):continue
            attempts+=1
            try:verify_family(f,probe)
            except GridBudgetExceeded:break
            except ValueError:continue
            try:r=_fit_verified(f,view,probe)
            except GridBudgetExceeded:break
            except ValueError:
                negative.record(target_digest(view),f.evidence_digest);continue
            meter.charge(probe.work)
            return FamilySelection(r.talent,"family-train-verified",attempts,attempts,f.evidence_digest,
                                   r.novel_parameters,meter.work,len(negative.entries),digest(negative.entries),0,0,0)
        meter.charge(probe.work)
    remaining=max_work-meter.work
    if remaining<=0 or attempts>=ceiling:
        return FamilySelection(None,"work-ceiling" if remaining<=0 else "candidate-ceiling",attempts,attempts,None,
                               False,meter.work,len(negative.entries),digest(negative.entries),0,0,0)
    # Exact M15 selective fallback with the residual budget, no fresh allowance.
    r=select(view,bank,Mode.SELECTIVE,calibration,arbitration,ceiling=ceiling-attempts,max_work=remaining)
    meter.charge(r.work)
    return FamilySelection(r.talent,r.status,attempts+r.attempts,attempts,None,False,meter.work,
                           len(negative.entries)+r.negative_count,digest([negative.entries,r.negative_digest]),
                           r.static_attempts,r.adaptation_attempts,r.composition_attempts)


def _alphabet(alphabet):
    if (type(alphabet) is not tuple or not 1<=len(alphabet)<=9 or any(type(a) is not str or not a or len(a)>32 for a in alphabet)
            or len(set(alphabet))!=len(alphabet)):
        raise ValueError("Explicit unique bounded alphabet required")


def encode_sequence(sequence,alphabet):
    """Lossless bridge for bounded categorical sequences, not arbitrary text."""
    _alphabet(alphabet)
    if type(sequence) is not tuple or not 1<=len(sequence)<=30 or any(type(s) is not str or s not in alphabet for s in sequence):
        raise ValueError("Unrepresentable sequence")
    return (tuple(alphabet.index(s)+1 for s in sequence),)


def decode_sequence(grid,alphabet):
    _alphabet(alphabet);_grid(grid)
    if len(grid)!=1 or any(not 1<=c<=len(alphabet) for c in grid[0]):raise ValueError("Not a represented sequence")
    return tuple(alphabet[c-1] for c in grid[0])
