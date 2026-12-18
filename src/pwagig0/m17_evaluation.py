"""Development-only ablation. Work is modeled, not wall-clock equivalence."""
from dataclasses import dataclass, asdict
from .m17_discovery import ATOMS, candidates, size
from .m17_constraints import checked_predict
from .m17_recomposition import search, qualify, repair
from .m17_decomposition import Evidence, digest

ARMS=("direct","flat","adaptive","family","hierarchical","hierarchical_reuse")

@dataclass(frozen=True)
class Row:
    arm: str
    expression: tuple | None
    work: int
    solved: bool
    evidence: tuple
    anchor: str

def evaluate(train, heldout, *, budget=20000, source=(), qualification=(), seed=None):
    train,heldout,source,qualification=map(tuple,(train,heldout,source,qualification))
    if type(budget) is not int or budget<0 or not train or not heldout:
        raise ValueError("invalid evaluation")
    locked={x for x,y in heldout}
    if locked & {x for group in (train,source,qualification) for x,y in group}:
        raise ValueError("overlapping inputs")
    rows=[]
    # Reserve worst-case scoring work for a depth-three tree.
    reserve=15*len(heldout)
    for arm in ARMS:
        records=[]
        Evidence.append(records,"protocol",{"arm":arm,"budget":budget,"train":train,"source":source,"qualification":qualification,"seed":seed},True)
        available=max(0,budget-reserve)
        spent=0
        prefix=()
        if arm in ("adaptive","family","hierarchical_reuse") and seed is not None and source:
            acquisition=search(source,budget=available,proposals=(seed,))
            spent+=acquisition.work
            for event in acquisition.evidence:
                Evidence.append(records,"acquisition",asdict(event),event.accepted)
            if acquisition.expression is not None:
                if arm=="adaptive":
                    prefix=(seed,)
                elif qualification:
                    # Charge qualification even if it fails.
                    q=search(qualification,budget=available-spent,proposals=(seed,))
                    spent+=q.work
                    for event in q.evidence:
                        Evidence.append(records,"qualification",asdict(event),event.accepted)
                    if q.expression is not None and len({x for x,y in source})>=2 and len({x for x,y in qualification})>=2 and not ({x for x,y in source}&{x for x,y in qualification}):
                        prefix=(seed,)
        if arm=="direct":
            proposals=ATOMS
        elif arm in ("flat","adaptive","family"):
            from itertools import chain
            proposals=chain(prefix,candidates(2))
        else:
            from itertools import chain
            proposals=chain(prefix,*(candidates(d) for d in (1,2,3)))
        result=search(train,budget=available-spent,proposals=proposals)
        spent+=result.work
        for event in result.evidence:
            Evidence.append(records,"search",asdict(event),event.accepted)
        expr=result.expression
        solved=expr is not None
        if expr is not None:
            for x,y in heldout:
                cost=2*size(expr)+1
                if spent+cost>budget:
                    solved=False
                    break
                spent+=cost
                try:
                    actual=checked_predict(expr,x)
                except ValueError:
                    actual=None
                accepted=actual==y
                solved=solved and accepted
                Evidence.append(records,"locked-score",{"x":x,"expected":y,"actual":actual},accepted)
        Evidence.append(records,"end",{"work":spent,"solved":solved,"expression":expr},solved)
        rows.append(Row(arm,expr,spent,solved,tuple(records),records[-1].hash))
    return tuple(rows)
