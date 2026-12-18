"""Controlled scalar research extension; no runtime admission."""
from dataclasses import dataclass
from .m17_discovery import candidates, size
from .m17_constraints import checked_predict
from .m17_decomposition import Evidence, digest

@dataclass(frozen=True)
class Result:
    expression: tuple | None
    work: int
    evidence: tuple

def search(examples, *, budget=20000, proposals=None, magnitude=1000000):
    examples=tuple(examples)
    if not examples or type(budget) is not int or budget<0:
        raise ValueError("invalid search")
    records=[]
    Evidence.append(records,"start",{"examples":examples,"budget":budget,"magnitude":magnitude},True)
    work=0
    seen=set()
    if proposals is None:
        proposals=(e for depth in (1,2,3) for e in candidates(depth))
    for expr in proposals:
        if work>=budget:
            break
        work+=1
        if expr in seen:
            continue
        seen.add(expr)
        for x,y in examples:
            cost=2*size(expr)+1
            if work+cost>budget:
                Evidence.append(records,"exhausted",work,False)
                return Result(None,work,tuple(records))
            work+=cost
            try:
                actual=checked_predict(expr,x,magnitude=magnitude)
                accepted=actual==y
            except ValueError:
                actual=None
                accepted=False
            if not accepted:
                Evidence.append(records,"counterexample",{"expr":expr,"x":x,"actual":actual,"expected":y},False)
                break
        else:
            Evidence.append(records,"verified",expr,True)
            return Result(expr,work,tuple(records))
    Evidence.append(records,"abstain",work,False)
    return Result(None,work,tuple(records))

@dataclass(frozen=True)
class Certificate:
    expression: tuple
    source: tuple
    qualification: tuple
    lineage: str
    work: int

def qualify(expr, source, qualification, *, budget=20000):
    source,qualification=tuple(source),tuple(qualification)
    if len({x for x,y in source})<2 or len({x for x,y in qualification})<2 or {x for x,y in source}&{x for x,y in qualification}:
        return None
    a=search(source,budget=budget,proposals=(expr,))
    if a.expression is None:
        return None
    b=search(qualification,budget=budget-a.work,proposals=(expr,))
    if b.expression is None:
        return None
    return Certificate(expr,source,qualification,digest((a.evidence[-1].hash,b.evidence[-1].hash)),a.work+b.work)

def inherit(certificate, target, *, budget=20000):
    """Revalidate certificate and target demonstrations; charge replay."""
    if not isinstance(certificate,Certificate):
        raise ValueError("invalid certificate")
    replay=qualify(certificate.expression,certificate.source,certificate.qualification,budget=budget)
    if replay!=certificate:
        return Result(None,budget,())
    result=search(target,budget=budget-replay.work,proposals=(certificate.expression,))
    return Result(result.expression,replay.work+result.work,result.evidence)

def _paths(expr,path=()):
    if len(expr)==3:
        for i in (1,2):
            yield path+(i,)
            yield from _paths(expr[i],path+(i,))

def _replace(expr,path,replacement):
    if not path:
        return replacement
    parts=list(expr)
    parts[path[0]]=_replace(parts[path[0]],path[1:],replacement)
    return tuple(parts)

def repair(root, examples, *, budget=20000):
    """Try local edits after replaying the original counterexample."""
    examples=tuple(examples)
    initial=search(examples,budget=budget,proposals=(root,))
    if initial.expression is not None:
        return initial
    # Prefer shallow edits and atomic replacements before larger trees.
    paths=tuple(_paths(root))
    proposals=(_replace(root,path,replacement) for depth in (1,2) for replacement in candidates(depth) for path in paths)
    revised=search(examples,budget=budget-initial.work,proposals=proposals)
    records=list(initial.evidence)
    for event in revised.evidence:
        Evidence.append(records,event.event,event.payload,event.accepted)
    return Result(revised.expression,initial.work+revised.work,tuple(records))
