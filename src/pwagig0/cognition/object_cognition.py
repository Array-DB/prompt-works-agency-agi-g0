"""M12: bounded object-centric representations and data-only grid synthesis.

This is a research-only ARC domain. No arbitrary code, model tool calls,
registry writes, or modification of M0–M11 contracts. Demonstration outputs
are available only to the fitted program search, not held-out outputs.
"""
from __future__ import annotations

from collections import Counter, deque
from dataclasses import asdict, dataclass
from enum import Enum

from .cross_domain_discovery import (
    CandidateRejected, Grid, GridBudgetExceeded, GridMeter, GridOp,
    GridPlan, MAX_WORK, TrainingView, _cells, _grid, transform,
)
from .skill_first import digest

CANDIDATE_CEILING = 320
PREFIX = 160
BEAM = 6
OBJECT_CEILING = 64
Coord = tuple[int, int]
Cell = tuple[int, int, int]
_FOUR = ((-1,0),(0,-1),(0,1),(1,0))
_EIGHT = tuple((dy,dx) for dy in (-1,0,1) for dx in (-1,0,1) if dy or dx)


class View(str, Enum):
    ZERO4 = "zero4"
    ZERO8 = "zero8"
    MODE4 = "mode4"
    MULTI4 = "multi4"


@dataclass(frozen=True)
class Object:
    object_id: int
    cells: tuple[Cell, ...]
    bbox: tuple[int, int, int, int]  # y0, x0, y1 exclusive, x1 exclusive
    primary_color: int
    shape: tuple[Coord, ...]        # translation-normalized occupancy
    holes: tuple[Coord, ...]        # complement enclosed inside mask bbox

    @property
    def area(self) -> int:
        return len(self.cells)

    @property
    def rectangle(self) -> bool:
        y0,x0,y1,x1 = self.bbox
        return self.area == (y1-y0)*(x1-x0)


@dataclass(frozen=True)
class Relation:
    a: int
    b: int
    row_overlap: bool
    column_overlap: bool
    a_left_of_b: bool
    a_above_b: bool
    touching: bool
    a_contains_bbox_b: bool
    b_contains_bbox_a: bool


@dataclass(frozen=True)
class Scene:
    grid: Grid
    view: View
    background: int
    objects: tuple[Object, ...]
    relations: tuple[Relation, ...]


def _inside(grid: Grid, y: int, x: int) -> bool:
    return 0 <= y < len(grid) and 0 <= x < len(grid[0])


def _holes(coords: set[Coord], bbox: tuple[int,int,int,int], meter: GridMeter) -> tuple[Coord,...]:
    y0,x0,y1,x1 = bbox
    meter.charge((y1-y0)*(x1-x0))
    missing = {(y,x) for y in range(y0,y1) for x in range(x0,x1) if (y,x) not in coords}
    perimeter = {p for p in missing if p[0] in (y0,y1-1) or p[1] in (x0,x1-1)}
    outside = set(perimeter)
    queue = deque(sorted(perimeter))
    while queue:
        y,x = queue.popleft()
        meter.charge(4)
        for dy,dx in _FOUR:
            p = y+dy,x+dx
            if p in missing and p not in outside:
                outside.add(p); queue.append(p)
    return tuple(sorted(missing - outside))


def _contains(a: tuple[int,int,int,int], b: tuple[int,int,int,int]) -> bool:
    return a != b and a[0] <= b[0] and a[1] <= b[1] and a[2] >= b[2] and a[3] >= b[3]


def build_scene(grid: Grid, view: View, meter: GridMeter) -> Scene:
    _grid(grid)
    if type(view) is not View or type(meter) is not GridMeter:
        raise ValueError("Typed scene and meter required")
    h,w = len(grid),len(grid[0])
    meter.charge(h*w)
    bg = min(Counter(c for row in grid for c in row).items(), key=lambda t:(-t[1],t[0]))[0] if view is View.MODE4 else 0
    neighbors = _EIGHT if view is View.ZERO8 else _FOUR
    seen: set[Coord] = set()
    objects: list[Object] = []
    owner: dict[Coord,int] = {}
    for y,row in enumerate(grid):
        for x,color in enumerate(row):
            if color == bg or (y,x) in seen:
                continue
            if len(objects) >= OBJECT_CEILING:
                raise CandidateRejected("Scene object ceiling")
            queue = deque([(y,x)]); seen.add((y,x))
            cells: list[Cell] = []
            while queue:
                cy,cx = queue.popleft()
                c = grid[cy][cx]
                cells.append((cy,cx,c)); owner[(cy,cx)] = len(objects)
                meter.charge(len(neighbors)+1)
                for dy,dx in neighbors:
                    ny,nx = cy+dy,cx+dx
                    if (_inside(grid,ny,nx) and (ny,nx) not in seen and grid[ny][nx] != bg
                            and (view is View.MULTI4 or grid[ny][nx] == color)):
                        seen.add((ny,nx)); queue.append((ny,nx))
            y0,x0 = min(p[0] for p in cells),min(p[1] for p in cells)
            y1,x1 = max(p[0] for p in cells)+1,max(p[1] for p in cells)+1
            bbox = (y0,x0,y1,x1)
            coords = {(p[0],p[1]) for p in cells}
            primary = min(Counter(p[2] for p in cells).items(), key=lambda t:(-t[1],t[0]))[0]
            objects.append(Object(len(objects),tuple(sorted(cells)),bbox,primary,
                                  tuple(sorted((r-y0,c-x0) for r,c in coords)),_holes(coords,bbox,meter)))
    touches = set()
    meter.charge(4*len(owner))
    for (y,x),a in owner.items():
        for dy,dx in _FOUR:
            b = owner.get((y+dy,x+dx))
            if b is not None and b != a:
                touches.add(tuple(sorted((a,b))))
    relations = []
    meter.charge(len(objects)*(len(objects)-1)//2)
    for i,a in enumerate(objects):
        for b in objects[i+1:]:
            ay0,ax0,ay1,ax1 = a.bbox
            by0,bx0,by1,bx1 = b.bbox
            relations.append(Relation(a.object_id,b.object_id,max(ay0,by0)<min(ay1,by1),
                max(ax0,bx0)<min(ax1,bx1),ax1<=bx0,ay1<=by0,
                (a.object_id,b.object_id) in touches,_contains(a.bbox,b.bbox),_contains(b.bbox,a.bbox)))
    return Scene(grid,view,bg,tuple(objects),tuple(relations))


class Selector(str, Enum):
    ALL = "all"
    LARGEST = "largest"
    SMALLEST = "smallest"
    SINGLETON = "singleton"
    NON_SINGLETON = "non-singleton"
    RARE_COLOR = "rare-color"
    UNIQUE_SHAPE = "unique-shape"
    REPEATED_SHAPE = "repeated-shape"
    RECTANGLE = "rectangle"
    NON_RECTANGLE = "non-rectangle"
    TOP = "top"
    BOTTOM = "bottom"
    LEFT = "left"
    RIGHT = "right"
    ENCLOSED = "enclosed-bbox"
    TOUCHING = "touching"
    ALIGNED = "aligned"


def selected_objects(scene: Scene, selector: Selector) -> tuple[Object,...]:
    if type(scene) is not Scene or type(selector) is not Selector:
        raise ValueError("Typed scene and selector required")
    objs = scene.objects
    if not objs or selector is Selector.ALL:
        return objs
    if selector in (Selector.LARGEST,Selector.SMALLEST):
        extreme = (max if selector is Selector.LARGEST else min)(o.area for o in objs)
        return tuple(o for o in objs if o.area == extreme)
    if selector in (Selector.SINGLETON,Selector.NON_SINGLETON):
        return tuple(o for o in objs if (o.area == 1) == (selector is Selector.SINGLETON))
    if selector is Selector.RARE_COLOR:
        counts = Counter(o.primary_color for o in objs)
        return tuple(o for o in objs if counts[o.primary_color] == min(counts.values()))
    if selector in (Selector.UNIQUE_SHAPE,Selector.REPEATED_SHAPE):
        counts = Counter(o.shape for o in objs)
        return tuple(o for o in objs if (counts[o.shape] == 1) == (selector is Selector.UNIQUE_SHAPE))
    if selector in (Selector.RECTANGLE,Selector.NON_RECTANGLE):
        return tuple(o for o in objs if o.rectangle == (selector is Selector.RECTANGLE))
    indices = {Selector.TOP:(0,min),Selector.BOTTOM:(2,max),Selector.LEFT:(1,min),Selector.RIGHT:(3,max)}
    if selector in indices:
        dim,fn = indices[selector]; bound=fn(o.bbox[dim] for o in objs)
        return tuple(o for o in objs if o.bbox[dim] == bound)
    ids = set()
    for r in scene.relations:
        if selector is Selector.ENCLOSED:
            if r.a_contains_bbox_b: ids.add(r.b)
            if r.b_contains_bbox_a: ids.add(r.a)
        elif selector is Selector.TOUCHING and r.touching:
            ids.update((r.a,r.b))
        elif selector is Selector.ALIGNED and (r.row_overlap != r.column_overlap):
            ids.update((r.a,r.b))
    return tuple(o for o in objs if o.object_id in ids)


class Action(str, Enum):
    EXTRACT = "extract"
    KEEP = "keep"
    REMOVE = "remove"
    FILL_BOX = "fill-box"
    OUTLINE = "outline"
    FILL_HOLES = "fill-holes"
    CONNECT = "connect"
    COUNT_H = "count-h"
    COUNT_V = "count-v"
    RECOLOR = "recolor"
    MIRROR_X = "mirror-x"
    GRAVITY_DOWN = "gravity-down"
    BOX_MASK = "box-mask"


_PAINT = frozenset((Action.FILL_BOX,Action.OUTLINE,Action.FILL_HOLES,Action.CONNECT,Action.RECOLOR))


@dataclass(frozen=True)
class ObjectRule:
    view: View
    selector: Selector
    action: Action
    paint: int | None = None

    def __post_init__(self) -> None:
        if (type(self.view) is not View or type(self.selector) is not Selector or type(self.action) is not Action
                or (self.paint is not None and (type(self.paint) is not int or not 1<=self.paint<=9 or self.action not in _PAINT))
                or (self.action is Action.RECOLOR and self.paint is None)):
            raise ValueError("Invalid closed object rule")


@dataclass(frozen=True)
class ObjectProgram:
    rule: ObjectRule
    post: GridOp | None = None
    palette: tuple[tuple[int,int],...] = ()

    def __post_init__(self) -> None:
        if type(self.rule) is not ObjectRule or (self.post is not None and type(self.post) is not GridOp):
            raise ValueError("Invalid bounded object program")
        GridPlan((),self.palette)  # unchanged M11 palette constraints


class _SceneCache:
    def __init__(self):
        self.values: dict[tuple[Grid,View],Scene | None] = {}

    def scene(self,grid: Grid,view: View,meter: GridMeter) -> Scene:
        key=grid,view
        if key not in self.values:
            try: self.values[key]=build_scene(grid,view,meter)
            except CandidateRejected: self.values[key]=None
        if self.values[key] is None: raise CandidateRejected("Scene exceeds bound")
        return self.values[key]


def _render(rule: ObjectRule, grid: Grid, meter: GridMeter, cache: _SceneCache) -> Grid:
    scene = cache.scene(grid,rule.view,meter)
    meter.charge(len(scene.objects)+len(scene.relations)+1)
    objs = selected_objects(scene,rule.selector)
    if not objs: raise CandidateRejected("No selected object")
    action,bg = rule.action,scene.background
    selected={ (y,x):c for o in objs for y,x,c in o.cells }
    # A marker color is a data-only parameter inferred from a missing training
    # input color. If it occurs on an unseen grid, refuse ambiguous semantics.
    if rule.paint is not None and any(rule.paint == c for row in grid for c in row):
        raise CandidateRejected("Marker already present")
    if action in (Action.COUNT_H,Action.COUNT_V):
        if len(objs)>30: raise CandidateRejected("Count grid bound")
        meter.charge(len(objs))
        colors=tuple(o.primary_color for o in objs)
        return (colors,) if action is Action.COUNT_H else tuple((c,) for c in colors)
    if action in (Action.EXTRACT,Action.BOX_MASK):
        y0=min(o.bbox[0] for o in objs);x0=min(o.bbox[1] for o in objs)
        y1=max(o.bbox[2] for o in objs);x1=max(o.bbox[3] for o in objs)
        meter.charge((y1-y0)*(x1-x0))
        out=[[bg]*(x1-x0) for _ in range(y1-y0)]
        if action is Action.EXTRACT:
            for (y,x),c in selected.items(): out[y-y0][x-x0]=c
        else:
            for o in objs:
                a,b,c,d=o.bbox
                meter.charge((c-a)*(d-b))
                for y in range(a,c):
                    for x in range(b,d):
                        old=out[y-y0][x-x0]
                        if old not in (bg,o.primary_color): raise CandidateRejected("Overlapping boxes")
                        out[y-y0][x-x0]=o.primary_color
        return tuple(tuple(r) for r in out)
    meter.charge(_cells(grid))
    out=[list(row) for row in grid]
    if action is Action.KEEP:
        return tuple(tuple(selected.get((y,x),bg) for x in range(len(row))) for y,row in enumerate(grid))
    if action in (Action.REMOVE,Action.RECOLOR):
        meter.charge(len(selected))
        for y,x in selected: out[y][x]=bg if action is Action.REMOVE else rule.paint
        return tuple(tuple(r) for r in out)

    if action in (Action.MIRROR_X,Action.GRAVITY_DOWN):
        meter.charge(len(selected))
        for y,x in selected: out[y][x]=bg
        for o in sorted(objs,key=lambda o:(-o.bbox[2],o.object_id)):
            if action is Action.MIRROR_X:
                _,x0,_,x1=o.bbox
                new=tuple((y,x0+x1-1-x,c) for y,x,c in o.cells)
            else:
                delta=0
                while True:
                    meter.charge(o.area)
                    if any(y+delta+1>=len(grid) or out[y+delta+1][x]!=bg for y,x,c in o.cells):break
                    delta+=1
                new=tuple((y+delta,x,c) for y,x,c in o.cells)
            meter.charge(len(new))
            if any(out[y][x]!=bg for y,x,c in new):raise CandidateRejected("Moved object collision")
            for y,x,c in new:out[y][x]=c
        return tuple(tuple(r) for r in out)

    # Paint only background, preserving all object pixels and refusing collisions.
    additions: dict[Coord,int] = {}
    def propose_pixel(y:int,x:int,color:int) -> None:
        meter.charge(1)
        if (y,x) in selected: return
        if grid[y][x]!=bg or ((y,x) in additions and additions[(y,x)]!=color):
            raise CandidateRejected("Paint collision")
        additions[(y,x)]=color
    if action is Action.CONNECT:
        # Same-color components with horizontally or vertically aligned actual
        # occupied cells; choose closest unobstructed straight gap on each axis.
        for i,a in enumerate(objs):
            for b in objs[i+1:]:
                meter.charge(1)
                if a.primary_color!=b.primary_color:continue
                ar={};br={};ac={};bc={}
                meter.charge(a.area+b.area)
                for y,x,c in a.cells:ar.setdefault(y,[]).append(x);ac.setdefault(x,[]).append(y)
                for y,x,c in b.cells:br.setdefault(y,[]).append(x);bc.setdefault(x,[]).append(y)
                color=a.primary_color if rule.paint is None else rule.paint
                for rows,one,two in ((True,ar,br),(False,ac,bc)):
                    choices=[]
                    for axis in sorted(one.keys() & two.keys()):
                        meter.charge(len(one[axis])+len(two[axis]))
                        if max(one[axis])<min(two[axis]):lo,hi=max(one[axis]),min(two[axis])
                        elif max(two[axis])<min(one[axis]):lo,hi=max(two[axis]),min(one[axis])
                        else:continue
                        if hi-lo>1:choices.append((hi-lo,axis,lo,hi))
                    if choices:
                        _,axis,lo,hi=min(choices)
                        for pos in range(lo+1,hi):
                            y,x=(axis,pos) if rows else (pos,axis)
                            propose_pixel(y,x,color)
    else:
        for o in objs:
            color=o.primary_color if rule.paint is None else rule.paint
            y0,x0,y1,x1=o.bbox
            if action is Action.FILL_HOLES:
                coords=o.holes
            else:
                meter.charge((y1-y0)*(x1-x0))
                coords=tuple((y,x) for y in range(y0,y1) for x in range(x0,x1)
                             if action is Action.FILL_BOX or y in (y0,y1-1) or x in (x0,x1-1))
            for y,x in coords:propose_pixel(y,x,color)
    if not additions:raise CandidateRejected("No paint operation")
    meter.charge(len(additions))
    for (y,x),color in additions.items():out[y][x]=color
    return tuple(tuple(r) for r in out)


def _structural(program:ObjectProgram,grid:Grid,meter:GridMeter,cache:_SceneCache)->Grid:
    value=_render(program.rule,grid,meter,cache)
    if program.post is not None:value=transform(value,program.post,meter)
    return value


def _apply_palette(grid:Grid,palette:tuple[tuple[int,int],...],meter:GridMeter)->Grid:
    meter.charge(_cells(grid))
    if not palette:return grid
    mapping=dict(palette)
    if any(c not in mapping for r in grid for c in r):raise CandidateRejected("Unseen learned palette color")
    return tuple(tuple(mapping[c] for c in r) for r in grid)


def execute_program(program:ObjectProgram,grid:Grid,meter:GridMeter)->Grid:
    if type(program) is not ObjectProgram:raise ValueError("Typed object program required")
    _grid(grid)
    return _apply_palette(_structural(program,grid,meter,_SceneCache()),program.palette,meter)


def candidate_rules(view:TrainingView)->tuple[ObjectRule,...]:
    """Diagonal enumeration of selector, operation and view; no test outputs."""
    if type(view) is not TrainingView:raise ValueError("Training view required")
    present={c for pair in view.demonstrations for r in pair.inputs for c in r}
    marker=next((c for c in range(1,10) if c not in present),None)
    rules=[]
    # Enumerate expression complexity without granting priority to labels.
    for i,sel in enumerate(Selector):
        for j,act in enumerate(Action):
            for k,representation in enumerate(View):
                if act is not Action.RECOLOR:
                    rules.append(((i+j+k,i,j,k,0),ObjectRule(representation,sel,act)))
                if marker is not None and act in _PAINT:
                    rules.append(((i+j+k+2,i,j,k,1),ObjectRule(representation,sel,act,marker)))
    return tuple(rule for _,rule in sorted(rules,key=lambda r:r[0]))


def _fit(program:ObjectProgram,view:TrainingView,meter:GridMeter,cache:_SceneCache
         )->tuple[ObjectProgram|None,tuple[int,int,int],str]:
    # Shape matches, pointwise majority votes, and shape distance rank
    # intermediate proposals. Exact consistency across all demonstrations
    # is mandatory for admission as a task-local hypothesis.
    votes:dict[int,Counter]={}
    shape=distance=total=0
    outputs=[]
    for pair in view.demonstrations:
        result=_structural(program,pair.inputs,meter,cache)
        target=pair.outputs
        outputs.append(result);total+=_cells(target)
        distance+=abs(len(result)-len(target))+abs(len(result[0])-len(target[0]))
        if len(result)!=len(target) or len(result[0])!=len(target[0]):continue
        shape+=1;meter.charge(_cells(result))
        for r,t in zip(result,target):
            for c,d in zip(r,t):votes.setdefault(c,Counter())[d]+=1
    agreement=sum(max(counts.values()) for counts in votes.values())
    score=(shape,1000*agreement//max(1,total),-distance)
    behavior=digest(outputs)
    if shape!=len(view.demonstrations) or any(len(counts)!=1 for counts in votes.values()):return None,score,behavior
    mapping=tuple(sorted((c,next(iter(counts))) for c,counts in votes.items()))
    if all(c==d for c,d in mapping):mapping=()
    fitted=ObjectProgram(program.rule,program.post,mapping)
    # Independent original outputs, not the optimization score, arbitrate.
    for out,pair in zip(outputs,view.demonstrations):
        if _apply_palette(out,mapping,meter)!=pair.outputs:return None,score,behavior
    return fitted,score,behavior


@dataclass(frozen=True)
class SynthesisResult:
    program:ObjectProgram|None
    attempts:int
    composition_attempts:int
    work:int
    status:str
    training_digest:str
    catalogue_size:int


def synthesize(view:TrainingView,*,compose:bool,ceiling:int=CANDIDATE_CEILING,max_work:int=MAX_WORK)->SynthesisResult:
    if (type(view) is not TrainingView or type(compose) is not bool or type(ceiling) is not int
            or not 1<=ceiling<=CANDIDATE_CEILING):raise ValueError("Bounded synthesis required")
    rules=candidate_rules(view)
    meter=GridMeter(max_work)
    cache=_SceneCache()
    attempts=composed=0
    digest_train=digest([view.task_id,[asdict(p) for p in view.demonstrations]])
    scored:dict[str,tuple]={}
    def finish(p,status):
        return SynthesisResult(p,attempts,composed,meter.work,status,digest_train,len(rules))
    def attempt(program):
        nonlocal attempts,composed
        attempts+=1
        composed+=int(program.post is not None)
        try:return _fit(program,view,meter,cache)
        except CandidateRejected:return None,None,None
    try:
        # Same direct prefixes under both arms. The composition arm spends
        # part of its equal proposal budget on nine post-operations per top
        # six distinct development-ranked object behaviors.
        prefix=min(PREFIX,ceiling,len(rules)) if compose else min(ceiling,len(rules))
        for i,rule in enumerate(rules[:prefix]):
            fit,score,behavior=attempt(ObjectProgram(rule))
            if fit is not None:return finish(fit,"train-fit")
            if score is not None and behavior not in scored:
                scored[behavior]=(score,-i,rule)
        if compose and attempts<ceiling:
            top=sorted(scored.values(),key=lambda x:(x[0],x[1]),reverse=True)[:BEAM]
            for _,_,rule in top:
                for op in sorted(GridOp,key=lambda o:o.value):
                    if attempts>=ceiling:break
                    fit,_,_=attempt(ObjectProgram(rule,op))
                    if fit is not None:return finish(fit,"train-fit")
                if attempts>=ceiling:break
            for rule in rules[prefix:]:
                if attempts>=ceiling:break
                fit,_,_=attempt(ObjectProgram(rule))
                if fit is not None:return finish(fit,"train-fit")
    except GridBudgetExceeded:return finish(None,"work-ceiling")
    return finish(None,"no-train-fit")
