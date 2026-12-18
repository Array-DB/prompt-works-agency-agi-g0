"""M13 — bounded, data-only relational programs and demonstration-driven CEGIS.

No provider, arbitrary code execution, live runtime mutation or automatic admission.
All geometry is on abstract ARC grids. The meter models primitive work, not time.
"""
from __future__ import annotations

from dataclasses import dataclass, fields, asdict
from enum import Enum
from hashlib import sha256
from pathlib import Path
import json
import os
import re
import tempfile

from .cross_domain_discovery import (
    ArcPair, TrainingView, Grid, GridMeter, CandidateRejected, GridBudgetExceeded,
    MAX_WORK, _grid, _cells, _json, _read, _parse_pair,
)
from .object_cognition import View, Selector, _SceneCache, selected_objects
from .skill_first import digest

CANDIDATE_CEILING = 320
CATALOGUE_CEILING = 2048
FRAGMENT_BYTES = 512 * 1024


def _integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError("Invalid bounded integer")


def _typed(value, cls):
    if type(value) is not cls:
        raise ValueError("Unexpected rule field type")


class FactorKind(str, Enum):
    CONSTANT = "constant"
    INPUT_HEIGHT = "input-height"
    INPUT_WIDTH = "input-width"
    COLOR_COUNT = "color-count"
    OBJECT_COUNT = "object-count"


@dataclass(frozen=True)
class Factor:
    kind: FactorKind
    value: int = 0

    def __post_init__(self):
        _typed(self.kind, FactorKind)
        _integer(self.value, 1, 30) if self.kind is FactorKind.CONSTANT else _integer(self.value, 0, 0)


class ScaleMode(str, Enum):
    TILE = "tile"
    STRETCH = "stretch"
    MIRROR_TILE = "mirror-tile"
    MASK_TILE = "mask-tile"


@dataclass(frozen=True)
class ScaleRule:
    mode: ScaleMode
    y_factor: Factor
    x_factor: Factor

    def __post_init__(self):
        _typed(self.mode, ScaleMode)
        _typed(self.y_factor, Factor)
        _typed(self.x_factor, Factor)


class PanelAxis(str, Enum):
    X = "x"
    Y = "y"


class PanelSplit(str, Enum):
    CENTER = "center"
    DIVIDER = "divider"


class PanelLogic(str, Enum):
    OR = "or"
    AND = "and"
    XOR = "xor"
    LEFT_ONLY = "left-only"
    RIGHT_ONLY = "right-only"
    EQUAL = "equal"
    FIRST = "first"
    SECOND = "second"


@dataclass(frozen=True)
class PanelRule:
    axis: PanelAxis
    split: PanelSplit
    logic: PanelLogic
    mask: bool

    def __post_init__(self):
        _typed(self.axis, PanelAxis)
        _typed(self.split, PanelSplit)
        _typed(self.logic, PanelLogic)
        _typed(self.mask, bool)


class PredicateKind(str, Enum):
    ALL = "all"
    LARGEST = "largest"
    SMALLEST = "smallest"
    SINGLETON = "singleton"
    RECTANGLE = "rectangle"
    NON_RECTANGLE = "non-rectangle"
    HOLES = "holes"
    RARE_COLOR = "rare-color"
    UNIQUE_SHAPE = "unique-shape"
    REPEATED_SHAPE = "repeated-shape"
    TOUCHING = "touching"
    ALIGNED = "aligned"
    ENCLOSED = "enclosed-bbox"
    AREA_ODD = "area-odd"
    AREA_EVEN = "area-even"
    AREA_EQ = "area-eq"
    AREA_GE = "area-ge"
    WIDTH_EQ = "width-eq"
    HEIGHT_EQ = "height-eq"
    COLOR_EQ = "color-eq"
    HOLES_EQ = "holes-eq"


_PARAMS = {PredicateKind.AREA_EQ:(1,900), PredicateKind.AREA_GE:(1,900),
           PredicateKind.WIDTH_EQ:(1,30), PredicateKind.HEIGHT_EQ:(1,30),
           PredicateKind.COLOR_EQ:(0,9), PredicateKind.HOLES_EQ:(0,900)}


@dataclass(frozen=True)
class Predicate:
    kind: PredicateKind
    value: int = 0

    def __post_init__(self):
        _typed(self.kind, PredicateKind)
        _integer(self.value, *_PARAMS.get(self.kind, (0,0)))


@dataclass(frozen=True)
class ConditionalRule:
    view: View
    predicate: Predicate

    def __post_init__(self):
        _typed(self.view, View)
        _typed(self.predicate, Predicate)


@dataclass(frozen=True)
class ShiftRule:
    view: View
    selector: Selector
    dy: int
    dx: int
    relative: bool

    def __post_init__(self):
        _typed(self.view, View)
        _typed(self.selector, Selector)
        _typed(self.relative, bool)
        bound = 2 if self.relative else 29
        _integer(self.dy, -bound, bound)
        _integer(self.dx, -bound, bound)
        if not (self.dy or self.dx):
            raise ValueError("Zero displacement")


class Placement(str, Enum):
    LEFT = "left"
    RIGHT = "right"
    ABOVE = "above"
    BELOW = "below"


@dataclass(frozen=True)
class AlignRule:
    view: View
    moving: Selector
    anchor: Selector
    placement: Placement
    gap: int

    def __post_init__(self):
        _typed(self.view, View)
        _typed(self.moving, Selector)
        _typed(self.anchor, Selector)
        _typed(self.placement, Placement)
        _integer(self.gap, 0, 5)
        if self.moving is self.anchor:
            raise ValueError("Distinct selectors required")


class Direction(str, Enum):
    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"
    BOTH_X = "both-x"
    BOTH_Y = "both-y"
    CROSS = "cross"


_DIRECTIONS = {Direction.UP:((-1,0),), Direction.DOWN:((1,0),),
               Direction.LEFT:((0,-1),), Direction.RIGHT:((0,1),),
               Direction.BOTH_X:((0,-1),(0,1)), Direction.BOTH_Y:((-1,0),(1,0)),
               Direction.CROSS:((-1,0),(1,0),(0,-1),(0,1))}


@dataclass(frozen=True)
class RayRule:
    view: View
    selector: Selector
    direction: Direction

    def __post_init__(self):
        _typed(self.view, View)
        _typed(self.selector, Selector)
        _typed(self.direction, Direction)


@dataclass(frozen=True)
class PeriodicRule:
    period_y: int
    period_x: int

    def __post_init__(self):
        _integer(self.period_y, 1, 10)
        _integer(self.period_x, 1, 10)


_RULES = (ScaleRule, PanelRule, ConditionalRule, ShiftRule, AlignRule, RayRule, PeriodicRule)
Rule = ScaleRule | PanelRule | ConditionalRule | ShiftRule | AlignRule | RayRule | PeriodicRule
Token = tuple[int, int]


@dataclass(frozen=True)
class RelationalProgram:
    rule: Rule
    palette: tuple[tuple[int,int,int], ...] = ()

    def __post_init__(self):
        if type(self.rule) not in _RULES or type(self.palette) is not tuple or len(self.palette)>40:
            raise ValueError("Invalid typed program")
        keys = set()
        for entry in self.palette:
            if type(entry) is not tuple or len(entry)!=3:
                raise ValueError("Invalid palette entry")
            base, branch, color = entry
            _integer(base,0,9); _integer(branch,0,3); _integer(color,0,9)
            if (base,branch) in keys:
                raise ValueError("Duplicate palette token")
            keys.add((base,branch))
        if tuple(sorted(self.palette)) != self.palette:
            raise ValueError("Canonical palette order required")


def _factor(factor: Factor, grid: Grid, meter: GridMeter, cache: _SceneCache) -> int:
    if factor.kind is FactorKind.CONSTANT: return factor.value
    if factor.kind is FactorKind.INPUT_HEIGHT: return len(grid)
    if factor.kind is FactorKind.INPUT_WIDTH: return len(grid[0])
    if factor.kind is FactorKind.COLOR_COUNT:
        meter.charge(_cells(grid))
        return len({c for row in grid for c in row if c})
    return len(cache.scene(grid,View.ZERO4,meter).objects)


def _select(scene, pred: Predicate, meter: GridMeter):
    meter.charge(len(scene.objects)+len(scene.relations))
    k,v = pred.kind,pred.value
    if k.value in Selector._value2member_map_:
        return selected_objects(scene,Selector(k.value))
    def matches(o):
        if k is PredicateKind.HOLES: return bool(o.holes)
        if k is PredicateKind.AREA_ODD: return o.area%2==1
        if k is PredicateKind.AREA_EVEN: return o.area%2==0
        if k is PredicateKind.AREA_EQ: return o.area==v
        if k is PredicateKind.AREA_GE: return o.area>=v
        if k is PredicateKind.WIDTH_EQ: return o.bbox[3]-o.bbox[1]==v
        if k is PredicateKind.HEIGHT_EQ: return o.bbox[2]-o.bbox[0]==v
        if k is PredicateKind.COLOR_EQ: return o.primary_color==v
        return len(o.holes)==v
    return tuple(o for o in scene.objects if matches(o))


def _position(moving, anchor, placement, gap):
    y,x,y1,x1 = moving.bbox
    a,b,c,d = anchor.bbox
    target = {Placement.LEFT:(a,b-(x1-x)-gap), Placement.RIGHT:(a,d+gap),
              Placement.ABOVE:(a-(y1-y)-gap,b), Placement.BELOW:(c+gap,b)}[placement]
    return target[0]-y, target[1]-x


def _render(rule: Rule, grid: Grid, meter: GridMeter, cache: _SceneCache):
    """Produce base colors and relational branch tags; no gold output access."""
    _grid(grid)
    h,w=len(grid),len(grid[0])
    meter.charge(h*w)
    if type(rule) is ScaleRule:
        fy,fx=_factor(rule.y_factor,grid,meter,cache),_factor(rule.x_factor,grid,meter,cache)
        if not (1<=fy and 1<=fx and h*fy<=30 and w*fx<=30):
            raise CandidateRejected("Scale dimensions")
        if rule.mode is ScaleMode.MASK_TILE and (fy,fx)!=(h,w):
            raise CandidateRejected("Mask tile dimensions")
        meter.charge(h*w*fy*fx)
        def pixel(y,x):
            if rule.mode is ScaleMode.STRETCH: return grid[y//fy][x//fx]
            if rule.mode is ScaleMode.MIRROR_TILE:
                return grid[h-1-y%h if y//h%2 else y%h][w-1-x%w if x//w%2 else x%w]
            if rule.mode is ScaleMode.MASK_TILE and not grid[y//h][x//w]: return 0
            return grid[y%h][x%w]
        return tuple(tuple((pixel(y,x),0) for x in range(w*fx)) for y in range(h*fy))
    if type(rule) is PanelRule:
        size=w if rule.axis is PanelAxis.X else h
        n=size//2; gap=int(rule.split is PanelSplit.DIVIDER)
        if not n or size!=2*n+gap: raise CandidateRejected("Unequal panels")
        if gap:
            line=[grid[y][n] for y in range(h)] if rule.axis is PanelAxis.X else list(grid[n])
            if len(set(line))!=1: raise CandidateRejected("Nonuniform panel divider")
        oh,ow=(h,n) if rule.axis is PanelAxis.X else (n,w)
        meter.charge(oh*ow)
        rows=[]
        for y in range(oh):
            row=[]
            for x in range(ow):
                a=grid[y][x]
                b=grid[y][x+n+gap] if rule.axis is PanelAxis.X else grid[y+n+gap][x]
                u,v=bool(a),bool(b)
                keep={PanelLogic.OR:u or v,PanelLogic.AND:u and v,PanelLogic.XOR:u!=v,
                      PanelLogic.LEFT_ONLY:u and not v,PanelLogic.RIGHT_ONLY:v and not u,
                      PanelLogic.EQUAL:a==b,PanelLogic.FIRST:u,PanelLogic.SECOND:v}[rule.logic]
                color=(b if rule.logic in (PanelLogic.SECOND,PanelLogic.RIGHT_ONLY) else a or b) if keep else 0
                row.append((int(keep) if rule.mask else color,0))
            rows.append(tuple(row))
        return tuple(rows)
    if type(rule) is PeriodicRule:
        residues={}
        for y,row in enumerate(grid):
            for x,c in enumerate(row):
                if not c: continue
                key=(y%rule.period_y,x%rule.period_x)
                if key in residues and residues[key]!=c: raise CandidateRejected("Conflicting periodic residue")
                residues[key]=c
        meter.charge(h*w)
        return tuple(tuple((residues.get((y%rule.period_y,x%rule.period_x),0),0) for x in range(w)) for y in range(h))
    scene=cache.scene(grid,rule.view,meter)
    if type(rule) is ConditionalRule:
        ids={o.object_id for o in _select(scene,rule.predicate,meter)}
        out=[[(c,0) for c in row] for row in grid]
        for o in scene.objects:
            meter.charge(o.area)
            for y,x,c in o.cells: out[y][x]=(c,1 if o.object_id in ids else 2)
        return tuple(map(tuple,out))
    if type(rule) is AlignRule:
        moving=selected_objects(scene,rule.moving); anchor=selected_objects(scene,rule.anchor)
        meter.charge(2*(len(scene.objects)+len(scene.relations)))
        if len(moving)!=1 or len(anchor)!=1 or moving==anchor: raise CandidateRejected("Ambiguous alignment")
        shifts=[(moving[0],*_position(moving[0],anchor[0],rule.placement,rule.gap))]
    elif type(rule) is ShiftRule:
        meter.charge(len(scene.objects)+len(scene.relations))
        shifts=[(o,rule.dy*(o.bbox[2]-o.bbox[0] if rule.relative else 1),
                 rule.dx*(o.bbox[3]-o.bbox[1] if rule.relative else 1)) for o in selected_objects(scene,rule.selector)]
    else:
        meter.charge(len(scene.objects)+len(scene.relations))
        objs=selected_objects(scene,rule.selector)
        if not objs: raise CandidateRejected("No ray origin")
        proposed={}
        for o in objs:
            for y,x,c in o.cells:
                for dy,dx in _DIRECTIONS[rule.direction]:
                    yy,xx=y+dy,x+dx
                    while 0<=yy<h and 0<=xx<w:
                        meter.charge(1)
                        if grid[yy][xx]!=scene.background: break
                        if (yy,xx) in proposed and proposed[yy,xx]!=c: raise CandidateRejected("Conflicting ray colors")
                        proposed[yy,xx]=c
                        yy+=dy;xx+=dx
        out=[[(c,0) for c in row] for row in grid]
        for (y,x),c in proposed.items():out[y][x]=(c,1)
        return tuple(map(tuple,out))
    if not shifts: raise CandidateRejected("No moved objects")
    out=[[(c,0) for c in row] for row in grid]
    for o,_,_ in shifts:
        meter.charge(o.area)
        for y,x,_ in o.cells: out[y][x]=(scene.background,0)
    occupied=set()
    for o,dy,dx in shifts:
        meter.charge(o.area)
        for y,x,c in o.cells:
            yy,xx=y+dy,x+dx
            if not (0<=yy<h and 0<=xx<w) or (yy,xx) in occupied or out[yy][xx][0]!=scene.background:
                raise CandidateRejected("Movement collision or bounds")
            occupied.add((yy,xx));out[yy][xx]=(c,1)
    return tuple(map(tuple,out))


def _paint(tokens, palette, meter):
    lookup={(a,b):c for a,b,c in palette}
    meter.charge(len(tokens)*len(tokens[0]))
    try:
        return tuple(tuple(lookup[t] if palette else t[0] for t in row) for row in tokens)
    except KeyError as exc:
        raise CandidateRejected("Unseen learned palette token") from exc


def execute_program(program: RelationalProgram, grid: Grid, meter: GridMeter) -> Grid:
    _typed(program,RelationalProgram);_typed(meter,GridMeter)
    return _paint(_render(program.rule,grid,meter,_SceneCache()),program.palette,meter)


def _constraints(tokens, output, meter):
    if (len(tokens),len(tokens[0]))!=(len(output),len(output[0])):
        raise CandidateRejected("Output shape mismatch")
    meter.charge(_cells(output))
    result={}
    for row,gold in zip(tokens,output):
        for token,color in zip(row,gold):
            if token in result and result[token]!=color:
                raise CandidateRejected("Inconsistent branch color")
            result[token]=color
    return result


def _merge(target, update):
    for key,color in update.items():
        if key in target and target[key]!=color:
            raise CandidateRejected("Conflicting demonstrations")
        target[key]=color


def _palette(mapping):
    return () if all(k[0]==v for k,v in mapping.items()) else tuple(sorted((a,b,c) for (a,b),c in mapping.items()))


@dataclass(frozen=True)
class FitResult:
    program: RelationalProgram | None
    counterexamples: tuple[int,...]
    status: str


def fit_rule(rule: Rule, view: TrainingView, meter: GridMeter, *, cegis: bool, _cache=None) -> FitResult:
    """Full constraints vs CEGIS on identical templates. No query labels."""
    if type(rule) not in _RULES: raise ValueError("Unknown rule")
    _typed(view,TrainingView);_typed(meter,GridMeter);_typed(cegis,bool)
    cache=_cache if _cache is not None else _SceneCache()
    tokens={};mapping={};counterexamples=[]
    def render(i):
        if i not in tokens: tokens[i]=_render(rule,view.demonstrations[i].inputs,meter,cache)
        return tokens[i]
    def bind(i):
        _merge(mapping,_constraints(render(i),view.demonstrations[i].outputs,meter))
    try:
        if not cegis:
            for i in range(len(view.demonstrations)): bind(i)
        else:
            # Begin with a single active example. An external demonstration,
            # not a model's opinion, is the counterexample oracle. After each
            # refinement restart the check because a newly nonidentity palette
            # can invalidate an earlier apparently successful identity mapping.
            bind(0)
            active={0}
            while True:
                bad=None
                candidate_palette=_palette(mapping)
                for i,pair in enumerate(view.demonstrations):
                    try:
                        valid=_paint(render(i),candidate_palette,meter)==pair.outputs
                    except CandidateRejected:
                        valid=False
                    if not valid:
                        bad=i;break
                if bad is None:break
                counterexamples.append(bad)
                if bad in active:raise CandidateRejected("Active constraint contradiction")
                bind(bad);active.add(bad)
            # Canonicalize on the complete verified set. This keeps the full
            # and CEGIS arms in exactly the same hypothesis space.
            for i in range(len(view.demonstrations)):
                if i not in active:bind(i)
        program=RelationalProgram(rule,_palette(mapping))
        for i,pair in enumerate(view.demonstrations):
            if _paint(render(i),program.palette,meter)!=pair.outputs: raise CandidateRejected("Replay failed")
        return FitResult(program,tuple(counterexamples),"train-verified")
    except CandidateRejected:
        return FitResult(None,tuple(counterexamples),"rejected")


def infer_candidates(view: TrainingView, meter: GridMeter, _cache=None) -> tuple[Rule,...]:
    """Infer dimensions, periods, thresholds and movement deltas from demonstrations."""
    _typed(view,TrainingView);_typed(meter,GridMeter)
    cache=_cache if _cache is not None else _SceneCache()
    pairs=view.demonstrations
    meter.charge(sum(_cells(p.inputs)+_cells(p.outputs) for p in pairs))
    scale=[];panels=[];periods=[];conds=[];shifts=[];aligns=[];rays=[]
    dims=lambda g:(len(g),len(g[0]))
    ratios=[tuple(b//a if b%a==0 else 0 for a,b in zip(dims(p.inputs),dims(p.outputs))) for p in pairs]
    if all(y and x for y,x in ratios) and any((y,x)!=(1,1) for y,x in ratios):
        def factors(axis):
            vals=[r[axis] for r in ratios]
            result=[]
            if len(set(vals))==1 and 1<=vals[0]<=30: result.append(Factor(FactorKind.CONSTANT,vals[0]))
            for k in (FactorKind.INPUT_HEIGHT,FactorKind.INPUT_WIDTH,FactorKind.COLOR_COUNT,FactorKind.OBJECT_COUNT):
                f=Factor(k)
                try:
                    if all(_factor(f,p.inputs,meter,cache)==v for p,v in zip(pairs,vals)):result.append(f)
                except CandidateRejected:pass
            return result
        ys,xs=factors(0),factors(1)
        scale=[ScaleRule(mode,y,x) for mode in (ScaleMode.STRETCH,ScaleMode.TILE,ScaleMode.MIRROR_TILE,ScaleMode.MASK_TILE) for y in ys for x in xs]
    for axis in PanelAxis:
        for split in PanelSplit:
            gap=int(split is PanelSplit.DIVIDER)
            if all(dims(p.inputs)==((len(p.outputs),2*len(p.outputs[0])+gap) if axis is PanelAxis.X else
                                    (2*len(p.outputs)+gap,len(p.outputs[0]))) for p in pairs):
                panels.extend(PanelRule(axis,split,k,mask) for k in PanelLogic for mask in (True,False))
    if all(dims(p.inputs)==dims(p.outputs) for p in pairs):
        for py in range(1,min(10,min(len(p.outputs) for p in pairs))+1):
            for px in range(1,min(10,min(len(p.outputs[0]) for p in pairs))+1):
                if not any(py<len(p.outputs) or px<len(p.outputs[0]) for p in pairs):continue
                ok=True
                for p in pairs:
                    meter.charge(_cells(p.outputs))
                    if any(c!=p.outputs[y%py][x%px] for y,row in enumerate(p.outputs) for x,c in enumerate(row)):
                        ok=False;break
                if ok:periods.append(PeriodicRule(py,px))
        # Prefer compact, recurring representations, then interleave families.
        for v in View:
            try:scenes=[(cache.scene(p.inputs,v,meter),cache.scene(p.outputs,v,meter)) for p in pairs]
            except CandidateRejected:continue
            objs=[o for a,_ in scenes for o in a.objects]
            if not objs:continue
            predicates=[Predicate(k) for k in PredicateKind if k not in _PARAMS]
            values={PredicateKind.AREA_EQ:{o.area for o in objs},PredicateKind.AREA_GE:{o.area for o in objs},
                    PredicateKind.WIDTH_EQ:{o.bbox[3]-o.bbox[1] for o in objs},
                    PredicateKind.HEIGHT_EQ:{o.bbox[2]-o.bbox[0] for o in objs},
                    PredicateKind.COLOR_EQ:{o.primary_color for o in objs},PredicateKind.HOLES_EQ:{len(o.holes) for o in objs}}
            for k,vals in values.items():predicates.extend(Predicate(k,n) for n in sorted(vals)[:8])
            conds.extend(ConditionalRule(v,p) for p in predicates)
            selectors=(Selector.ALL,Selector.LARGEST,Selector.SMALLEST,Selector.SINGLETON,Selector.NON_SINGLETON,
                       Selector.RARE_COLOR,Selector.UNIQUE_SHAPE,Selector.RECTANGLE,Selector.TOP,Selector.BOTTOM,Selector.LEFT,Selector.RIGHT)
            selected=[{s:selected_objects(a,s) for s in selectors} for a,_ in scenes]
            meter.charge(sum(len(selectors)*(len(a.objects)+len(a.relations)) for a,_ in scenes))
            for s in selectors:
                if not all(d[s] for d in selected):continue
                constant=None;relative=None
                for d,(_,out) in zip(selected,scenes):
                    o=d[s][0];dy0,dx0=o.bbox[:2];height,width=o.bbox[2]-dy0,o.bbox[3]-dx0
                    meter.charge(len(out.objects))
                    delta={(b.bbox[0]-dy0,b.bbox[1]-dx0) for b in out.objects if b.shape==o.shape}
                    delta.discard((0,0))
                    rel={(y//height,x//width) for y,x in delta if y%height==0 and x%width==0 and abs(y//height)<=2 and abs(x//width)<=2}
                    constant=delta if constant is None else constant&delta
                    relative=rel if relative is None else relative&rel
                for relative_flag,vals in ((False,constant),(True,relative)):
                    shifts.extend(ShiftRule(v,s,y,x,relative_flag) for y,x in sorted(vals,key=lambda t:(abs(t[0])+abs(t[1]),t))[:8])
                rays.extend(RayRule(v,s,d) for d in Direction)
            for s in selectors[1:]:
                for a in selectors[1:]:
                    if s is a or not all(len(d[s])==len(d[a])==1 and d[s]!=d[a] for d in selected):continue
                    possible=None
                    for d,(_,out) in zip(selected,scenes):
                        o=d[s][0]; anchor=d[a][0]
                        meter.charge(len(out.objects)+24)
                        target={(b.bbox[0]-o.bbox[0],b.bbox[1]-o.bbox[1]) for b in out.objects if b.shape==o.shape}
                        choices={(p,g) for p in Placement for g in range(6) if _position(o,anchor,p,g) in target and _position(o,anchor,p,g)!=(0,0)}
                        possible=choices if possible is None else possible&choices
                    aligns.extend(AlignRule(v,s,a,p,g) for p,g in sorted(possible,key=lambda t:(t[1],t[0].value)))
    families=(scale,panels,periods,conds,shifts,aligns,rays)
    result=[];seen=set()
    for i in range(max(map(len,families),default=0)):
        for family in families:
            if i>=len(family):continue
            meter.charge(1)
            rule=family[i]
            if rule not in seen:
                result.append(rule);seen.add(rule)
                if len(result)==CATALOGUE_CEILING:return tuple(result)
    return tuple(result)


@dataclass(frozen=True)
class SynthesisResult:
    program: RelationalProgram | None
    attempts: int
    work: int
    status: str
    training_digest: str
    catalogue_size: int
    counterexample_count: int
    counterexamples: tuple[tuple[int,tuple[int,...]],...]


def synthesize(view: TrainingView, *, cegis: bool, ceiling: int=CANDIDATE_CEILING, max_work: int=MAX_WORK) -> SynthesisResult:
    _typed(view,TrainingView);_typed(cegis,bool);_integer(ceiling,1,CANDIDATE_CEILING)
    meter=GridMeter(max_work);cache=_SceneCache();attempts=size=0;trace=[]
    training_digest=digest([asdict(p) for p in view.demonstrations])
    def finish(program,status):
        return SynthesisResult(program,attempts,meter.work,status,training_digest,size,sum(len(t[1]) for t in trace),tuple(trace))
    try:
        catalogue=infer_candidates(view,meter,cache);size=len(catalogue)
        for rule in catalogue[:ceiling]:
            attempts+=1
            r=fit_rule(rule,view,meter,cegis=cegis,_cache=cache)
            if r.counterexamples:trace.append((attempts,r.counterexamples))
            if r.program:return finish(r.program,"train-verified")
        return finish(None,"candidate-ceiling" if size>ceiling else "no-fit")
    except GridBudgetExceeded:return finish(None,"work-ceiling")


def program_data(program: RelationalProgram) -> dict:
    _typed(program,RelationalProgram)
    return {"rule_type":type(program.rule).__name__,"rule":asdict(program.rule),"palette":program.palette}


def _decode_program(data):
    if type(data) is not dict or set(data)!={"rule_type","rule","palette"} or type(data["rule"]) is not dict or type(data["palette"]) is not list:
        raise ValueError("Invalid program document")
    cls=next((c for c in _RULES if c.__name__==data["rule_type"]),None)
    if cls is None:raise ValueError("Unregistered rule")
    raw=dict(data["rule"])
    if set(raw)!={f.name for f in fields(cls)}:raise ValueError("Unknown rule fields")
    enums={"view":View,"selector":Selector,"moving":Selector,"anchor":Selector,"mode":ScaleMode,"axis":PanelAxis,
           "split":PanelSplit,"logic":PanelLogic,"placement":Placement,"direction":Direction}
    for key,enum in enums.items():
        if key in raw:raw[key]=enum(raw[key])
    for key,c,enum in (("y_factor",Factor,FactorKind),("x_factor",Factor,FactorKind),("predicate",Predicate,PredicateKind)):
        if key in raw:
            item=raw[key]
            if type(item) is not dict or set(item)!={"kind","value"}:raise ValueError("Invalid parameter")
            raw[key]=c(enum(item["kind"]),item["value"])
    return RelationalProgram(cls(**raw),tuple(tuple(item) for item in data["palette"]))


@dataclass(frozen=True)
class VerifiedFragment:
    program: RelationalProgram
    source_task_id: str
    source_demonstrations: tuple[ArcPair,...]
    evidence_digest: str


def _fragment_body(program,task_id,demonstrations):
    return {"schema":"tcna-m13-fragment@1","program":program_data(program),"source_task_id":task_id,
            "demonstrations":[{"input":p.inputs,"output":p.outputs} for p in demonstrations]}


def certify_fragment(program: RelationalProgram, view: TrainingView, meter: GridMeter) -> VerifiedFragment:
    _typed(program,RelationalProgram);_typed(view,TrainingView);_typed(meter,GridMeter)
    for p in view.demonstrations:
        if execute_program(program,p.inputs,meter)!=p.outputs:raise ValueError("Fragment failed deterministic replay")
    body=_fragment_body(program,view.task_id,view.demonstrations)
    return VerifiedFragment(program,view.task_id,view.demonstrations,digest(body))


def _verify_fragment(fragment, meter):
    _typed(fragment,VerifiedFragment)
    if (type(fragment.source_demonstrations) is not tuple or not 1<=len(fragment.source_demonstrations)<=16
            or any(type(p) is not ArcPair for p in fragment.source_demonstrations)):
        raise ValueError("Invalid fragment training evidence")
    source=TrainingView(fragment.source_task_id,fragment.source_demonstrations,(fragment.source_demonstrations[0].inputs,))
    if certify_fragment(fragment.program,source,meter)!=fragment:raise ValueError("Fragment evidence mismatch")


def reuse_fragment(fragment: VerifiedFragment, target: TrainingView, meter: GridMeter) -> VerifiedFragment:
    _verify_fragment(fragment,meter)
    return certify_fragment(fragment.program,target,meter)


class FragmentStore:
    """Content-addressed, atomic, replay-checked data artifacts; never admission."""
    def __init__(self,directory: str|Path):
        self.directory=Path(directory)

    def save(self,fragment: VerifiedFragment) -> str:
        _verify_fragment(fragment,GridMeter())
        body=_fragment_body(fragment.program,fragment.source_task_id,fragment.source_demonstrations)
        raw=json.dumps(body,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
        if len(raw)>FRAGMENT_BYTES:raise ValueError("Fragment too large")
        pin=sha256(raw).hexdigest()
        self.directory.mkdir(parents=True,exist_ok=True)
        dst=self.directory/(pin+".json")
        fd,temp=tempfile.mkstemp(dir=self.directory)
        try:
            with os.fdopen(fd,"wb") as file:file.write(raw);file.flush();os.fsync(file.fileno())
            try:os.link(temp,dst)
            except FileExistsError:
                if self.load(pin)!=fragment:raise ValueError("Fragment collision")
        finally:os.unlink(temp)
        return pin

    def load(self,pin: str) -> VerifiedFragment:
        if type(pin) is not str or not re.fullmatch(r"[a-f0-9]{64}",pin):raise ValueError("Invalid fragment pin")
        raw=_read(self.directory/(pin+".json"),FRAGMENT_BYTES)
        if sha256(raw).hexdigest()!=pin:raise ValueError("Fragment hash mismatch")
        try:
            obj=_json(raw)
            if type(obj) is not dict or set(obj)!={"schema","program","source_task_id","demonstrations"} or obj["schema"]!="tcna-m13-fragment@1":raise ValueError("Invalid fragment schema")
            if json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()!=raw:raise ValueError("Noncanonical fragment")
            if type(obj["demonstrations"]) is not list or not 1<=len(obj["demonstrations"])<=16:raise ValueError("Invalid fragment demonstrations")
            pairs=tuple(_parse_pair(p) for p in obj["demonstrations"])
            view=TrainingView(obj["source_task_id"],pairs,(pairs[0].inputs,))
            return certify_fragment(_decode_program(obj["program"]),view,GridMeter())
        except (ValueError,TypeError,KeyError,IndexError,RecursionError) as exc:raise ValueError("Invalid fragment") from exc
