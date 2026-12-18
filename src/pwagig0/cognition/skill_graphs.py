"""M14: bounded, data-only skill graphs over the unchanged M11–M13 DSLs.

Graphs are task-local research artifacts. Neither synthesis nor replay grants
runtime authorization, mutates a provider, or changes the existing libraries.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass
from enum import Enum
from hashlib import sha256
from pathlib import Path
import json
import os
import re
import tempfile

from .cross_domain_discovery import (
    ArcPair, TrainingView, Grid, GridMeter, GridOp, GridPlan, CandidateRejected,
    GridBudgetExceeded, MAX_WORK, execute_plan, candidate_order, _grid, _cells,
    _read, _json, _parse_pair,
)
from .object_cognition import (
    View, Selector, Action, ObjectRule, ObjectProgram, _SceneCache,
    candidate_rules, _structural, _apply_palette,
)
from .relational_induction import (
    RelationalProgram, PanelRule, PanelAxis, PanelSplit, PanelLogic,
    ConditionalRule, Predicate, PredicateKind, RayRule, Direction, ShiftRule,
    infer_candidates, program_data, _decode_program, _render, _paint,
    _palette, VerifiedFragment, reuse_fragment,
)
from .skill_first import digest

CANDIDATE_CEILING = 320
DIRECT_PREFIX = 160
BEAM = 9
BANK_CEILING = 16
NODE_CEILING = 3
TALENT_BYTES = 512 * 1024


class MergeOp(str, Enum):
    OVERLAY = "overlay"
    XOR = "xor"
    AND = "and"
    CONCAT_X = "concat-x"
    CONCAT_Y = "concat-y"


Skill = GridPlan | ObjectProgram | RelationalProgram | MergeOp
_TYPES = (GridPlan,ObjectProgram,RelationalProgram,MergeOp)


def _family(skill: Skill) -> str:
    return {GridPlan:"spatial",ObjectProgram:"object",RelationalProgram:"relational",MergeOp:"merge"}[type(skill)]


@dataclass(frozen=True)
class SkillNode:
    inputs: tuple[int,...]
    skill: Skill

    def __post_init__(self):
        if (type(self.skill) not in _TYPES or type(self.inputs) is not tuple
                or len(self.inputs)!=(2 if type(self.skill) is MergeOp else 1)
                or any(type(i) is not int or not 0<=i<=NODE_CEILING for i in self.inputs)
                or len(set(self.inputs))!=len(self.inputs)):
            raise ValueError("Invalid skill node or arity")


@dataclass(frozen=True)
class SkillGraph:
    nodes: tuple[SkillNode,...]
    palette: tuple[tuple[int,int],...] = ()

    def __post_init__(self):
        if (type(self.nodes) is not tuple or not 1<=len(self.nodes)<=NODE_CEILING
                or any(type(n) is not SkillNode for n in self.nodes)):
            raise ValueError("Invalid bounded skill graph")
        GridPlan((),self.palette)
        for i,node in enumerate(self.nodes,1):
            if any(j>=i for j in node.inputs):
                raise ValueError("Forward reference or cycle")
        # Every node must contribute to the output, including shared branches.
        seen={len(self.nodes)}
        for i in range(len(self.nodes),0,-1):
            if i in seen:seen.update(self.nodes[i-1].inputs)
        if seen!=set(range(len(self.nodes)+1)):
            raise ValueError("Dead or disconnected node")


def _merge(op: MergeOp, a: Grid, b: Grid, meter: GridMeter) -> Grid:
    h,w=len(a),len(a[0]);y,x=len(b),len(b[0])
    if op is MergeOp.CONCAT_X:
        if h!=y or w+x>30:raise CandidateRejected("Horizontal join shape")
        meter.charge(h*(w+x));return tuple(p+q for p,q in zip(a,b))
    if op is MergeOp.CONCAT_Y:
        if w!=x or h+y>30:raise CandidateRejected("Vertical join shape")
        meter.charge((h+y)*w);return a+b
    if (h,w)!=(y,x):raise CandidateRejected("Merge shape mismatch")
    meter.charge(h*w)
    def cell(p,q):
        if op is MergeOp.XOR:return int(bool(p)!=bool(q))
        if op is MergeOp.AND:return int(bool(p) and bool(q))
        if p and q and p!=q:raise CandidateRejected("Conflicting overlay")
        return p or q
    return tuple(tuple(cell(p,q) for p,q in zip(r,s)) for r,s in zip(a,b))


def _execute(skill: Skill, inputs: tuple[Grid,...], meter: GridMeter, cache: _SceneCache) -> Grid:
    if type(skill) is GridPlan:return execute_plan(skill,inputs[0],meter)
    if type(skill) is ObjectProgram:return _apply_palette(_structural(skill,inputs[0],meter,cache),skill.palette,meter)
    if type(skill) is RelationalProgram:return _paint(_render(skill.rule,inputs[0],meter,cache),skill.palette,meter)
    return _merge(skill,*inputs,meter)


def execute_graph(graph: SkillGraph, grid: Grid, meter: GridMeter) -> Grid:
    if type(graph) is not SkillGraph or type(meter) is not GridMeter:raise ValueError("Typed graph and meter required")
    _grid(grid)
    values=[grid];cache=_SceneCache()
    for node in graph.nodes:
        values.append(_execute(node.skill,tuple(values[i] for i in node.inputs),meter,cache))
    return _apply_palette(values[-1],graph.palette,meter)


def graph_data(graph: SkillGraph) -> dict:
    if type(graph) is not SkillGraph:raise ValueError("Typed graph required")
    return {"nodes":[{"inputs":n.inputs,"family":_family(n.skill),
                      "program":program_data(n.skill) if type(n.skill) is RelationalProgram else
                      n.skill.value if type(n.skill) is MergeOp else asdict(n.skill)} for n in graph.nodes],
            "palette":graph.palette}


def _pairs(value):
    if type(value) is not list or any(type(p) is not list for p in value):raise ValueError("Expected palette array")
    return tuple(tuple(p) for p in value)


def _decode_graph(data):
    if type(data) is not dict or set(data)!={"nodes","palette"} or type(data["nodes"]) is not list or not 1<=len(data["nodes"])<=NODE_CEILING:
        raise ValueError("Invalid graph document")
    nodes=[]
    for n in data["nodes"]:
        if type(n) is not dict or set(n)!={"inputs","family","program"} or type(n["inputs"]) is not list:
            raise ValueError("Invalid graph node")
        f,p=n["family"],n["program"]
        if f=="spatial":
            if type(p) is not dict or set(p)!={"ops","palette"} or type(p["ops"]) is not list:raise ValueError("Invalid spatial program")
            skill=GridPlan(tuple(GridOp(o) for o in p["ops"]),_pairs(p["palette"]))
        elif f=="object":
            if type(p) is not dict or set(p)!={"rule","post","palette"} or type(p["rule"]) is not dict or set(p["rule"])!={"view","selector","action","paint"}:
                raise ValueError("Invalid object program")
            r=p["rule"];skill=ObjectProgram(ObjectRule(View(r["view"]),Selector(r["selector"]),Action(r["action"]),r["paint"]),
                                           GridOp(p["post"]) if p["post"] is not None else None,_pairs(p["palette"]))
        elif f=="relational":skill=_decode_program(p)
        elif f=="merge":skill=MergeOp(p)
        else:raise ValueError("Unknown skill family")
        nodes.append(SkillNode(tuple(n["inputs"]),skill))
    return SkillGraph(tuple(nodes),_pairs(data["palette"]))


@dataclass(frozen=True)
class VerifiedTalent:
    graph: SkillGraph
    source_task_id: str
    source_demonstrations: tuple[ArcPair,...]
    parent_digest: str | None
    evidence_digest: str


def _body(graph,task_id,demonstrations,parent):
    return {"schema":"tcna-m14-talent@1","graph":graph_data(graph),"source_task_id":task_id,
            "demonstrations":[{"input":p.inputs,"output":p.outputs} for p in demonstrations],
            "parent_digest":parent}


def _certify(graph,view,meter,parent):
    if type(view) is not TrainingView or type(graph) is not SkillGraph or type(meter) is not GridMeter:
        raise ValueError("Typed talent evidence required")
    if parent is not None and (type(parent) is not str or re.fullmatch(r"[a-f0-9]{64}",parent) is None):
        raise ValueError("Invalid lineage pin")
    for p in view.demonstrations:
        if execute_graph(graph,p.inputs,meter)!=p.outputs:raise ValueError("Talent demonstration failed")
    return VerifiedTalent(graph,view.task_id,view.demonstrations,parent,
                          digest(_body(graph,view.task_id,view.demonstrations,parent)))


def certify_talent(graph: SkillGraph, view: TrainingView, meter: GridMeter) -> VerifiedTalent:
    return _certify(graph,view,meter,None)


def _source_view(talent):
    if (type(talent) is not VerifiedTalent or type(talent.source_demonstrations) is not tuple
            or not 1<=len(talent.source_demonstrations)<=16 or any(type(p) is not ArcPair for p in talent.source_demonstrations)):
        raise ValueError("Invalid talent source")
    return TrainingView(talent.source_task_id,talent.source_demonstrations,(talent.source_demonstrations[0].inputs,))


def _verify(talent,meter):
    view=_source_view(talent)
    if _certify(talent.graph,view,meter,talent.parent_digest)!=talent:raise ValueError("Talent evidence mismatch")


def reuse_talent(talent: VerifiedTalent, target: TrainingView, meter: GridMeter) -> VerifiedTalent:
    _verify(talent,meter)
    return _certify(talent.graph,target,meter,talent.evidence_digest)


def import_fragment(fragment: VerifiedFragment,meter: GridMeter) -> VerifiedTalent:
    if (type(fragment) is not VerifiedFragment or type(fragment.source_demonstrations) is not tuple
            or not 1<=len(fragment.source_demonstrations)<=16 or any(type(p) is not ArcPair for p in fragment.source_demonstrations)):
        raise ValueError("Invalid M13 fragment")
    view=TrainingView(fragment.source_task_id,fragment.source_demonstrations,(fragment.source_demonstrations[0].inputs,))
    reuse_fragment(fragment,view,meter)
    graph=SkillGraph((SkillNode((0,),fragment.program),))
    return _certify(graph,view,meter,fragment.evidence_digest)


class TalentStore:
    """Atomic content-addressed artifacts; replay proves examples, not permissions."""
    def __init__(self,directory: str|Path):self.directory=Path(directory)

    def save(self,talent: VerifiedTalent) -> str:
        _verify(talent,GridMeter())
        raw=json.dumps(_body(talent.graph,talent.source_task_id,talent.source_demonstrations,talent.parent_digest),
                       sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
        if len(raw)>TALENT_BYTES:raise ValueError("Talent too large")
        pin=sha256(raw).hexdigest();self.directory.mkdir(parents=True,exist_ok=True)
        dst=self.directory/(pin+".json");fd,temp=tempfile.mkstemp(dir=self.directory)
        try:
            with os.fdopen(fd,"wb") as file:file.write(raw);file.flush();os.fsync(file.fileno())
            try:os.link(temp,dst)
            except FileExistsError:
                if self.load(pin)!=talent:raise ValueError("Talent collision")
        finally:os.unlink(temp)
        return pin

    def load(self,pin: str) -> VerifiedTalent:
        if type(pin) is not str or re.fullmatch(r"[a-f0-9]{64}",pin) is None:raise ValueError("Invalid talent pin")
        raw=_read(self.directory/(pin+".json"),TALENT_BYTES)
        if sha256(raw).hexdigest()!=pin:raise ValueError("Talent hash mismatch")
        try:
            obj=_json(raw)
            if (type(obj) is not dict or set(obj)!={"schema","graph","source_task_id","demonstrations","parent_digest"}
                    or obj["schema"]!="tcna-m14-talent@1" or type(obj["demonstrations"]) is not list
                    or not 1<=len(obj["demonstrations"])<=16
                    or json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()!=raw):
                raise ValueError("Invalid talent document")
            pairs=tuple(_parse_pair(p) for p in obj["demonstrations"])
            view=TrainingView(obj["source_task_id"],pairs,(pairs[0].inputs,))
            return _certify(_decode_graph(obj["graph"]),view,GridMeter(),obj["parent_digest"])
        except (ValueError,TypeError,KeyError,IndexError,RecursionError) as exc:raise ValueError("Invalid talent") from exc


@dataclass(frozen=True)
class SynthesisResult:
    graph: SkillGraph | None
    attempts: int
    composition_attempts: int
    reuse_attempts: int
    reused_digest: str | None
    work: int
    status: str
    training_digest: str


def _interleave(*families):
    for i in range(max(map(len,families),default=0)):
        for f in families:
            if i<len(f):yield f[i]


def _catalogue(view,meter,cache,*,tail=False,prior=()):
    meter.charge(sum(_cells(p.inputs)+_cells(p.outputs) for p in view.demonstrations))
    ops=candidate_order("cold",view.task_id)
    spatial=tuple(GridPlan(o,()) for o in (ops[1:10] if tail else ops))
    objects=tuple(ObjectProgram(r) for r in candidate_rules(view)[:24 if tail else CANDIDATE_CEILING])
    # Reuse M13's exact demonstration-constrained rule inference. Add
    # shape-valid panel prefixes even when the final answer is not half-sized.
    same_shape=all((len(p.inputs),len(p.inputs[0]))==(len(p.outputs),len(p.outputs[0])) for p in view.demonstrations)
    if tail and same_shape:
        # Keep the original demonstration-derived relational templates as a
        # reusable prior instead of rebuilding expensive scene catalogues on
        # every beam. Add compact generic conditional/ray/movement tails.
        generic_tail=(
            *(ConditionalRule(View.ZERO4,Predicate(k)) for k in (PredicateKind.LARGEST,PredicateKind.SMALLEST,
                PredicateKind.SINGLETON,PredicateKind.HOLES,PredicateKind.RECTANGLE,PredicateKind.AREA_ODD)),
            *(RayRule(View.ZERO4,Selector.SINGLETON,d) for d in Direction),
            *(ShiftRule(View.ZERO4,Selector.ALL,y,x,False) for y,x in ((1,0),(-1,0),(0,1),(0,-1))),
        )
        inferred=tuple(dict.fromkeys(_interleave(tuple(generic_tail),tuple(prior))))[:40]
    else:
        inferred=infer_candidates(view,meter,cache)
    generic=[]
    if not tail:
        for axis in PanelAxis:
            for split in PanelSplit:
                gap=int(split is PanelSplit.DIVIDER)
                if all((len(p.inputs[0]) if axis is PanelAxis.X else len(p.inputs))>gap and
                       (len(p.inputs[0]) if axis is PanelAxis.X else len(p.inputs))%2==gap
                       for p in view.demonstrations):
                    generic.extend(PanelRule(axis,split,k,True) for k in (PanelLogic.XOR,PanelLogic.OR,PanelLogic.AND,PanelLogic.FIRST,PanelLogic.SECOND))
    relational=tuple(RelationalProgram(r) for r in dict.fromkeys((*inferred[:40 if tail else CANDIDATE_CEILING],*generic)))
    # Place prefix-only panel candidates near the front, not after hundreds of rules.
    if generic:
        relational=tuple(dict.fromkeys(_interleave(tuple(RelationalProgram(r) for r in inferred[:CANDIDATE_CEILING]),
                                                   tuple(RelationalProgram(r) for r in generic))))
    return tuple(_interleave(spatial,objects,relational))


def _score(tokens,targets,meter):
    """Deterministic demonstration-only ranking and exact token constraints."""
    votes={};matches=distance=total=0
    ratios=[];valid_ratio=True
    for value,target in zip(tokens,targets):
        h,w=len(value),len(value[0]);y,x=len(target),len(target[0])
        distance+=abs(h-y)+abs(w-x);total+=y*x
        if y%h or x%w:valid_ratio=False
        else:ratios.append((y//h,x//w))
        if (h,w)!=(y,x):continue
        matches+=1;meter.charge(h*w)
        for row,gold in zip(value,target):
            for token,c in zip(row,gold):votes.setdefault(token,Counter())[c]+=1
    agreement=sum(max(v.values()) for v in votes.values())
    mapping={k:next(iter(v)) for k,v in votes.items()} if matches==len(targets) and all(len(v)==1 for v in votes.values()) else None
    scale_ok=valid_ratio and len(set(ratios))==1 and bool(ratios) and ratios[0]!=(1,1)
    return mapping,(matches,1000*agreement//max(1,total),-distance),scale_ok


def _attempt(nodes,skill,inputs,view,targets,meter,cache,*,refs=None):
    """Fit the final palette only; intermediate skills remain fixed data."""
    if refs is None:refs=(len(nodes),)
    node=SkillNode(refs,skill);base=nodes+(node,)
    relational=type(skill) is RelationalProgram
    if relational:
        tokens=tuple(_render(skill.rule,p[0],meter,cache) for p in inputs)
        values=tuple(_paint(t,(),meter) for t in tokens)
    else:
        values=tuple(_execute(skill,p,meter,cache) for p in inputs)
        tokens=tuple(tuple(tuple((c,0) for c in row) for row in g) for g in values)
        meter.charge(sum(_cells(g) for g in values))
    mapping,score,ratio=_score(tokens,targets,meter)
    fit=None
    if mapping is not None:
        if relational:
            fitted=RelationalProgram(skill.rule,_palette(mapping))
            fit=SkillGraph(nodes+(SkillNode(refs,fitted),))
        else:
            palette=tuple(sorted((a,c) for (a,_),c in mapping.items()))
            fit=SkillGraph(base,() if all(a==c for a,c in palette) else palette)
        # Re-execute the actual graph on every example before returning it.
        if any(execute_graph(fit,p.inputs,meter)!=p.outputs for p in view.demonstrations):
            fit=None
    return fit,values,score,ratio


def synthesize(view: TrainingView,*,compose: bool,bank: tuple[VerifiedTalent,...]=(),
               ceiling: int=CANDIDATE_CEILING,max_work: int=MAX_WORK) -> SynthesisResult:
    if (type(view) is not TrainingView or type(compose) is not bool or type(bank) is not tuple
            or len(bank)>BANK_CEILING or any(type(t) is not VerifiedTalent for t in bank)
            or (bank and not compose) or type(ceiling) is not int or not 1<=ceiling<=CANDIDATE_CEILING):
        raise ValueError("Bounded typed portfolio required")
    meter=GridMeter(max_work);cache=_SceneCache();attempts=composition_attempts=reuse_attempts=0
    training_digest=digest([view.task_id,[asdict(p) for p in view.demonstrations]])
    targets=tuple(p.outputs for p in view.demonstrations);original=tuple((p.inputs,) for p in view.demonstrations)
    ranked={}
    def finish(graph,status,reused=None):
        return SynthesisResult(graph,attempts,composition_attempts,reuse_attempts,reused,meter.work,status,training_digest)
    def attempt(nodes,skill,inputs,refs=None):
        nonlocal attempts,composition_attempts
        attempts+=1;composition_attempts+=int(bool(nodes))
        try:return _attempt(nodes,skill,inputs,view,targets,meter,cache,refs=refs)
        except CandidateRejected:return None,None,None,False
    try:
        # Source evidence is replayed before attempting a reused graph on target
        # demonstrations; sorting uses no target labels or query outputs.
        for talent in bank:
            if attempts>=ceiling:break
            attempts+=1;reuse_attempts+=1
            try:
                reused=reuse_talent(talent,view,meter)
                return finish(reused.graph,"reused-train-verified",talent.evidence_digest)
            except GridBudgetExceeded:raise
            except ValueError:continue
        catalogue=_catalogue(view,meter,cache)
        prefix=min(DIRECT_PREFIX if compose else ceiling,ceiling-attempts,len(catalogue))
        for i,skill in enumerate(catalogue[:prefix]):
            fit,values,score,ratio=attempt((),skill,original)
            if fit is not None:return finish(fit,"direct-train-verified")
            if values is not None:
                key=(_family(skill),digest(values))
                if key not in ranked:ranked[key]=(skill,values,score,ratio,i)
        if compose and attempts<ceiling:
            # Diversify the beam by skill family and by scale-compatibility
            # as well as direct demonstration agreement. Behavior deduplication
            # is a heuristic, not a proof of equivalence on future inputs.
            beam=[]
            for f in ("spatial","object","relational"):
                group=[v for k,v in ranked.items() if k[0]==f]
                best=sorted(group,key=lambda v:(v[2],-v[4]),reverse=True)
                scale=sorted((v for v in group if v[3]),key=lambda v:(v[2],-v[4]),reverse=True)
                for v in (*scale[:1],*best[:3]):
                    if v not in beam and sum(_family(b[0])==f for b in beam)<BEAM//3:beam.append(v)
            tails=[]
            prior=tuple(s.rule for s in catalogue if type(s) is RelationalProgram)[:40]
            for skill,values,_,_,_ in beam:
                intermediate=TrainingView(view.task_id,tuple(ArcPair(g,t) for g,t in zip(values,targets)),(values[0],))
                tails.append(_catalogue(intermediate,meter,cache,tail=True,prior=prior))
            # Reserve a portion of the remaining budget for real fork/join
            # graphs. Linear candidates are advanced round-robin across beams.
            available=ceiling-attempts
            linear_limit=attempts+(3*available//4 if len(beam)>1 else available)
            for i in range(max(map(len,tails),default=0)):
                for entry,tail in zip(beam,tails):
                    if attempts>=linear_limit:break
                    if i>=len(tail):continue
                    skill,values,_,_,_=entry
                    fit,_,_,_=attempt((SkillNode((0,),skill),),tail[i],tuple((g,) for g in values))
                    if fit is not None:return finish(fit,"composed-train-verified")
                if attempts>=linear_limit:break
            # Explicit DAG joins: original plus a transformation, or two
            # independent transformations. Interleave operators per pair so
            # one merge kind cannot exhaust the remaining proposal budget.
            joins=[]
            for a,av,*_ in beam:
                joins.append(((SkillNode((0,),a),),(0,1),tuple(zip((p[0] for p in original),av))))
            for i,(a,av,*_) in enumerate(beam):
                for b,bv,*_ in beam[i+1:]:
                    joins.append(((SkillNode((0,),a),SkillNode((0,),b)),(1,2),tuple(zip(av,bv))))
            # Prefer compatible input/output dimensions for zero-label-leakage
            # ranking. Exact branch evidence is still mandatory afterwards.
            def join_score(entry):
                _,_,values=entry
                return sum((len(a),len(a[0]))==(len(b),len(b[0]))==(len(t),len(t[0]))
                           for (a,b),t in zip(values,targets))
            joins.sort(key=join_score,reverse=True)
            for nodes,refs,values in joins:
                for op in (MergeOp.XOR,MergeOp.OVERLAY,MergeOp.AND,MergeOp.CONCAT_X,MergeOp.CONCAT_Y):
                    if attempts>=ceiling:break
                    fit,_,_,_=attempt(nodes,op,values,refs=refs)
                    if fit is not None:return finish(fit,"composed-train-verified")
                if attempts>=ceiling:break
            # If no joins are available, spend any remainder on later direct
            # candidates, preserving the common total budget.
            for skill in catalogue[prefix:]:
                if attempts>=ceiling:break
                fit,_,_,_=attempt((),skill,original)
                if fit is not None:return finish(fit,"direct-train-verified")
        return finish(None,"candidate-ceiling" if attempts>=ceiling else "no-fit")
    except GridBudgetExceeded:return finish(None,"work-ceiling")
