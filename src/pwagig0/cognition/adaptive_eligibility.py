"""M15 offline structural retrieval, bounded parameter transfer and arbitration.

A fingerprint is a heuristic, not verification. Every reused or adapted graph
must replay its source and target evidence. No runtime or provider permissions.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from math import gcd
import re

from .cross_domain_discovery import (
    ArcPair, TrainingView, GridMeter, GridPlan, GridBudgetExceeded, CandidateRejected, MAX_WORK, _cells,
)
from .object_cognition import ObjectProgram, _SceneCache
from .relational_induction import (
    RelationalProgram, ScaleRule, PanelRule, PanelAxis, PanelSplit, ConditionalRule, ShiftRule,
    AlignRule, RayRule, Direction, PeriodicRule, Factor, FactorKind, _factor, infer_candidates,
)
from .skill_graphs import (
    SkillGraph, SkillNode, VerifiedTalent, BANK_CEILING, CANDIDATE_CEILING, graph_data,
    execute_graph, reuse_talent, certify_talent, _verify, _source_view, _certify, _execute, _attempt,
    synthesize as graph_synthesize,
)
from .skill_first import digest

VARIANT_CEILING = 8
TRANSFER_CEILING = 32
NEGATIVE_CEILING = 128
MIN_CALIBRATION_SUPPORT = 3
MIN_ARBITRATION_SUPPORT = 2


class ShapeClass(str,Enum):
    SAME="same"
    EXPAND="expand"
    PANEL="panel"
    CROP="crop"
    MIXED="mixed"


class Mode(str,Enum):
    DIRECT="direct"
    STATIC="static"
    ADAPTIVE="adaptive"
    SELECTIVE="selective"
    UNGATED_REFERENCE="ungated-reference"  # offline ablation only


@dataclass(frozen=True)
class Fingerprint:
    shape: ShapeClass
    ratios: tuple[tuple[int,int,int,int],...]
    input_colors: int
    output_colors: int
    density: int
    components: int
    symmetry: tuple[bool,bool]


def target_digest(view: TrainingView) -> str:
    if type(view) is not TrainingView:raise ValueError("Typed training view required")
    # Exact demonstration content, independent of task name and query inputs.
    return digest([asdict(p) for p in view.demonstrations])


def _shape(a,b):
    h,w=len(a),len(a[0]);y,x=len(b),len(b[0])
    if (h,w)==(y,x):return ShapeClass.SAME
    if y>=h and x>=w and y%h==0 and x%w==0:return ShapeClass.EXPAND
    if (h==y and w in (2*x,2*x+1)) or (w==x and h in (2*y,2*y+1)):return ShapeClass.PANEL
    if y<=h and x<=w:return ShapeClass.CROP
    return ShapeClass.MIXED


def fingerprint(view: TrainingView,meter: GridMeter) -> Fingerprint:
    if type(view) is not TrainingView or type(meter) is not GridMeter:raise ValueError("Typed fingerprint input")
    shapes=set();ratios=set();inc=[];outc=[];density=[];components=[];sym=[]
    for p in view.demonstrations:
        a,b=p.inputs,p.outputs;h,w=len(a),len(a[0]);y,x=len(b),len(b[0])
        meter.charge(3*_cells(a)+_cells(b))
        shapes.add(_shape(a,b))
        g1,g2=gcd(h,y),gcd(w,x);ratios.add((y//g1,h//g1,x//g2,w//g2))
        inc.append(len({c for r in a for c in r if c}))
        outc.append(len({c for r in b for c in r if c}))
        foreground={(i,j) for i,r in enumerate(a) for j,c in enumerate(r) if c}
        density.append(1000*len(foreground)//(h*w))
        count=0
        # Occupancy components (not a semantic segmentation claim).
        while foreground:
            count+=1;todo=[foreground.pop()]
            while todo:
                i,j=todo.pop();meter.charge(4)
                for k in ((i-1,j),(i+1,j),(i,j-1),(i,j+1)):
                    if k in foreground:foreground.remove(k);todo.append(k)
        components.append(min(count,16))
        sym.append((all(r==r[::-1] for r in a),a==a[::-1]))
    n=len(inc)
    return Fingerprint(next(iter(shapes)) if len(shapes)==1 else ShapeClass.MIXED,tuple(sorted(ratios)),
                       sum(inc)//n,sum(outc)//n,sum(density)//n,sum(components)//n,
                       (all(s[0] for s in sym),all(s[1] for s in sym)))


def similarity(a: Fingerprint,b: Fingerprint) -> int:
    if type(a) is not Fingerprint or type(b) is not Fingerprint:raise ValueError("Typed fingerprints required")
    ratio=len(set(a.ratios)&set(b.ratios))*100//len(set(a.ratios)|set(b.ratios))
    def near(x,y,maximum,weight):return weight*(maximum-min(maximum,abs(x-y)))//maximum
    return (400*int(a.shape is b.shape)+ratio+near(a.input_colors,b.input_colors,9,100)
            +near(a.output_colors,b.output_colors,9,100)+near(a.density,b.density,1000,80)
            +near(a.components,b.components,16,120)+50*sum(x==y for x,y in zip(a.symmetry,b.symmetry)))


@dataclass(frozen=True)
class CalibrationSample:
    score: int
    success: bool
    group: str

    def __post_init__(self):
        if (type(self.score) is not int or not 0<=self.score<=1000 or type(self.success) is not bool
                or type(self.group) is not str or re.fullmatch(r"[a-z0-9-]{1,80}",self.group) is None):
            raise ValueError("Invalid calibration observation")


@dataclass(frozen=True)
class Calibration:
    threshold: int
    support: int
    successes: int
    total: int
    total_successes: int
    groups: int

    def __post_init__(self):
        if (any(type(x) is not int for x in (self.threshold,self.support,self.successes,self.total,self.total_successes,self.groups))
                or not 0<=self.threshold<=1001 or not 0<=self.successes<=self.support<=self.total
                or not 0<=self.total_successes<=self.total or self.successes>self.total_successes
                or not 0<=self.groups<=self.support
                or (self.threshold==1001 and (self.support or self.successes or self.groups))
                or (self.threshold<=1000 and (self.groups<MIN_CALIBRATION_SUPPORT or 5*self.successes<4*self.support))):
            raise ValueError("Invalid calibration evidence summary")

    def eligible(self,score:int)->bool:
        if type(score) is not int or not 0<=score<=1000:raise ValueError("Invalid score")
        return score>=self.threshold


def calibrate(samples: tuple[CalibrationSample,...])->Calibration:
    if type(samples) is not tuple or len(samples)>4096 or any(type(s) is not CalibrationSample for s in samples):
        raise ValueError("Bounded typed calibration data required")
    valid=[]
    for threshold in sorted({s.score for s in samples}):
        accepted=[s for s in samples if s.score>=threshold]
        n=len(accepted);success=sum(s.success for s in accepted);groups=len({s.group for s in accepted})
        if groups>=MIN_CALIBRATION_SUPPORT and 5*success>=4*n:
            valid.append((n,success,-threshold,groups))
    if not valid:return Calibration(1001,0,0,len(samples),sum(s.success for s in samples),0)
    n,success,negative,groups=max(valid)
    return Calibration(-negative,n,success,len(samples),sum(s.success for s in samples),groups)


@dataclass(frozen=True)
class RouteObservation:
    shape: ShapeClass
    direct_solved: bool
    compose_solved: bool
    direct_work: int
    compose_work: int

    def __post_init__(self):
        if (type(self.shape) is not ShapeClass or type(self.direct_solved) is not bool or type(self.compose_solved) is not bool
                or any(type(w) is not int or not 0<=w<=MAX_WORK for w in (self.direct_work,self.compose_work))):
            raise ValueError("Invalid arbitration example")


@dataclass(frozen=True)
class Arbitration:
    compose_shapes: tuple[ShapeClass,...]
    evidence: tuple[tuple[str,int,int,int,int,int,int],...]

    def __post_init__(self):
        if (type(self.compose_shapes) is not tuple or any(type(s) is not ShapeClass for s in self.compose_shapes)
                or len(set(self.compose_shapes))!=len(self.compose_shapes) or type(self.evidence) is not tuple):
            raise ValueError("Invalid route policy")

    def compose(self,shape:ShapeClass)->bool:
        if type(shape) is not ShapeClass:raise ValueError("Typed shape class required")
        return shape in self.compose_shapes


def calibrate_arbitration(observations: tuple[RouteObservation,...])->Arbitration:
    if type(observations) is not tuple or len(observations)>4096 or any(type(o) is not RouteObservation for o in observations):
        raise ValueError("Bounded arbitration observations required")
    chosen=[];evidence=[]
    for k in ShapeClass:
        rows=[r for r in observations if r.shape is k]
        direct=sum(r.direct_solved for r in rows);compose=sum(r.compose_solved for r in rows)
        lost=sum(r.direct_solved and not r.compose_solved for r in rows)
        dw=sum(r.direct_work for r in rows);cw=sum(r.compose_work for r in rows)
        evidence.append((k.value,len(rows),direct,compose,lost,dw,cw))
        if len(rows)>=MIN_ARBITRATION_SUPPORT and not lost and (compose>direct or (compose==direct and compose>0 and cw<dw)):
            chosen.append(k)
    return Arbitration(tuple(chosen),tuple(evidence))


class NegativeMemory:
    """Bounded FIFO of deterministic failures on exact target demonstrations.

    No budget failure, query label, or coarse signature is used to blacklist
    a capability across unrelated tasks.
    """
    def __init__(self,capacity:int=NEGATIVE_CEILING):
        if type(capacity) is not int or not 1<=capacity<=NEGATIVE_CEILING:raise ValueError("Invalid memory capacity")
        self.capacity=capacity;self._entries={}

    @property
    def entries(self):return tuple(self._entries)

    @staticmethod
    def _key(target,hypothesis):
        if any(type(s) is not str or re.fullmatch(r"[a-f0-9]{64}",s) is None for s in (target,hypothesis)):
            raise ValueError("Exact evidence digest required")
        return target,hypothesis

    def contains(self,target,hypothesis):return self._key(target,hypothesis) in self._entries

    def record(self,target,hypothesis):
        key=self._key(target,hypothesis)
        if key in self._entries:return
        if len(self._entries)>=self.capacity:self._entries.pop(next(iter(self._entries)))
        self._entries[key]=None


@dataclass(frozen=True)
class TransferResult:
    talent: VerifiedTalent | None
    attempts: int
    skipped: int
    status: str


def _same_semantics(old,new):
    if type(old) is not type(new):return False
    if type(old) is ScaleRule:return old.mode is new.mode
    if type(old) is PanelRule:return old.logic is new.logic and old.mask==new.mask
    if type(old) is ConditionalRule:return old.view is new.view and old.predicate.kind is new.predicate.kind
    if type(old) is ShiftRule:return old.view is new.view and old.selector is new.selector and old.relative==new.relative
    if type(old) is AlignRule:return old.view is new.view and old.moving is new.moving and old.anchor is new.anchor and old.placement is new.placement
    if type(old) is RayRule:return old.view is new.view and old.selector is new.selector
    return type(old) is PeriodicRule


def _scale_variants(rule,view,meter,cache):
    ratios=[(len(p.outputs)//len(p.inputs) if len(p.outputs)%len(p.inputs)==0 else 0,
             len(p.outputs[0])//len(p.inputs[0]) if len(p.outputs[0])%len(p.inputs[0])==0 else 0) for p in view.demonstrations]
    if not all(y and x for y,x in ratios):return ()
    def factors(axis):
        vals=[r[axis] for r in ratios];result=[]
        if len(set(vals))==1 and 1<=vals[0]<=30:result.append(Factor(FactorKind.CONSTANT,vals[0]))
        for k in (FactorKind.INPUT_HEIGHT,FactorKind.INPUT_WIDTH,FactorKind.COLOR_COUNT,FactorKind.OBJECT_COUNT):
            f=Factor(k)
            try:
                if all(_factor(f,p.inputs,meter,cache)==v for p,v in zip(view.demonstrations,vals)):result.append(f)
            except CandidateRejected:pass
        return result
    y,x=factors(0),factors(1)
    return tuple(ScaleRule(rule.mode,a,b) for a in y for b in x)


def _variants(skill,intermediate,meter,cache):
    if type(skill) is GridPlan:return (GridPlan(skill.ops,()),)
    if type(skill) is ObjectProgram:return (ObjectProgram(skill.rule,skill.post,()),)
    if type(skill) is not RelationalProgram:return (skill,)
    old=skill.rule
    if type(old) is ScaleRule:proposed=_scale_variants(old,intermediate,meter,cache)
    elif type(old) is PanelRule:
        proposed=tuple(PanelRule(a,s,old.logic,old.mask) for a in PanelAxis for s in PanelSplit)
    elif type(old) is RayRule:proposed=tuple(RayRule(old.view,old.selector,d) for d in Direction)
    else:proposed=tuple(r for r in infer_candidates(intermediate,meter,cache) if _same_semantics(old,r))
    return tuple(RelationalProgram(r) for r in dict.fromkeys((old,*proposed)))[:VARIANT_CEILING]


def adapt_talent(source: VerifiedTalent,view: TrainingView,meter: GridMeter,*,limit:int=VARIANT_CEILING,
                 negatives: NegativeMemory|None=None)->TransferResult:
    if (type(source) is not VerifiedTalent or type(view) is not TrainingView or type(meter) is not GridMeter
            or type(limit) is not int or not 1<=limit<=VARIANT_CEILING
            or (negatives is not None and type(negatives) is not NegativeMemory)):
        raise ValueError("Typed bounded adaptation required")
    memory=negatives if negatives is not None else NegativeMemory()
    attempts=skipped=0;key=target_digest(view)
    cache=_SceneCache()
    try:
        # Integrity and source behavior are reverified, never assumed.
        _verify(source,meter)
        prefix=source.graph.nodes[:-1];last=source.graph.nodes[-1]
        vectors=[]
        for pair in view.demonstrations:
            values=[pair.inputs]
            for node in prefix:values.append(_execute(node.skill,tuple(values[i] for i in node.inputs),meter,cache))
            vectors.append(tuple(values[i] for i in last.inputs))
        targets=tuple(p.outputs for p in view.demonstrations)
        intermediate=TrainingView(view.task_id,tuple(ArcPair(g[0],t) for g,t in zip(vectors,targets)),(vectors[0][0],))
        for skill in _variants(last.skill,intermediate,meter,cache)[:limit]:
            template=SkillGraph(prefix+(SkillNode(last.inputs,skill),))
            hypothesis=digest(["adaptive-template",graph_data(template)])
            if memory.contains(key,hypothesis):skipped+=1;continue
            attempts+=1
            try:
                graph,_,_,_=_attempt(prefix,skill,tuple(vectors),view,targets,meter,cache,refs=last.inputs)
                if graph is None:memory.record(key,hypothesis);continue
                if graph==source.graph:continue  # unchanged replay is not adaptation
                return TransferResult(_certify(graph,view,meter,source.evidence_digest),attempts,skipped,"adapted-train-verified")
            except GridBudgetExceeded:raise
            except CandidateRejected:memory.record(key,hypothesis)
        return TransferResult(None,attempts,skipped,"no-adaptation")
    except GridBudgetExceeded:return TransferResult(None,attempts,skipped,"work-ceiling")
    except CandidateRejected:return TransferResult(None,attempts,skipped,"incompatible-prefix")


@dataclass(frozen=True)
class SelectionResult:
    talent: VerifiedTalent | None
    status: str
    attempts: int
    static_attempts: int
    adaptation_attempts: int
    composition_attempts: int
    work: int
    negative_count: int
    negative_skips: int
    negative_digest: str
    calibration_rejections: int
    confidence_score: int | None
    fallback_route: str | None


def select(view: TrainingView,bank: tuple[VerifiedTalent,...],mode: Mode,calibration: Calibration,arbitration: Arbitration,
           *,ceiling:int=CANDIDATE_CEILING,max_work:int=MAX_WORK)->SelectionResult:
    if (type(view) is not TrainingView or type(bank) is not tuple or len(bank)>BANK_CEILING
            or any(type(t) is not VerifiedTalent for t in bank) or type(mode) is not Mode
            or type(calibration) is not Calibration or type(arbitration) is not Arbitration
            or type(ceiling) is not int or not 1<=ceiling<=CANDIDATE_CEILING):
        raise ValueError("Typed selector and common budget required")
    meter=GridMeter(max_work)
    memory=NegativeMemory();attempts=static=adaptive=composition=skips=rejects=0
    score=None;route=None;fp=None
    def finish(talent,status):
        return SelectionResult(talent,status,attempts,static,adaptive,composition,meter.work,len(memory.entries),skips,digest(memory.entries),rejects,score,route)
    # Reserve at least three quarters of work/candidate capacity for discovery
    # when transfer is unproductive. The same full budget applies to all arms.
    transfer_limit=min(TRANSFER_CEILING,max(1,ceiling//4))
    if mode is not Mode.DIRECT and bank:
        tm=GridMeter(max(1,max_work//4))
        key=target_digest(view);ranked=[]
        try:
            fp=fingerprint(view,tm)
            for t in bank:
                if t.source_task_id==view.task_id:continue
                try:
                    if type(t.graph) is not SkillGraph:continue
                    profile=fingerprint(_source_view(t),tm)
                except GridBudgetExceeded:raise
                except ValueError:continue
                ranked.append((similarity(profile,fp),t))
            ranked.sort(key=lambda t:(-t[0],str(t[1].evidence_digest)))
            for confidence,source in ranked:
                if attempts>=transfer_limit:break
                hypothesis=digest(["static",graph_data(source.graph)])
                if memory.contains(key,hypothesis):skips+=1;continue
                attempts+=1;static+=1
                try:
                    # Only record target failure after the source itself
                    # has been verified; bad source provenance cannot poison
                    # an equivalent graph from another source.
                    _verify(source,tm)
                except GridBudgetExceeded:raise
                except ValueError:continue
                try:
                    talent=_certify(source.graph,view,tm,source.evidence_digest)
                    score=confidence;meter.charge(tm.work);return finish(talent,"reused-train-verified")
                except GridBudgetExceeded:raise
                except ValueError:memory.record(key,hypothesis)
            if mode in (Mode.ADAPTIVE,Mode.SELECTIVE,Mode.UNGATED_REFERENCE):
                for confidence,source in ranked:
                    if attempts>=transfer_limit:break
                    if mode is not Mode.UNGATED_REFERENCE and not calibration.eligible(confidence):rejects+=1;continue
                    try:
                        result=adapt_talent(source,view,tm,limit=min(VARIANT_CEILING,transfer_limit-attempts),negatives=memory)
                    except GridBudgetExceeded:raise
                    except ValueError:continue
                    attempts+=result.attempts;adaptive+=result.attempts;skips+=result.skipped
                    if result.talent is not None:
                        score=confidence;meter.charge(tm.work);return finish(result.talent,result.status)
                    if result.status=="work-ceiling":break
        except GridBudgetExceeded:pass
        meter.charge(tm.work)
    try:
        if mode is Mode.SELECTIVE:
            if fp is None:fp=fingerprint(view,meter)
            route="compose" if arbitration.compose(fp.shape) else "direct"
        else:route="direct"
        left=ceiling-attempts;remaining=meter.max_work-meter.work
        if left<=0:return finish(None,"candidate-ceiling")
        if remaining<=0:return finish(None,"work-ceiling")
        result=graph_synthesize(view,compose=(route=="compose"),ceiling=left,max_work=remaining)
        meter.charge(result.work);attempts+=result.attempts;composition+=result.composition_attempts
        if result.graph is None:return finish(None,result.status)
        return finish(certify_talent(result.graph,view,meter),result.status)
    except GridBudgetExceeded:return finish(None,"work-ceiling")
    except ValueError:return finish(None,"talent-replay-rejected")
