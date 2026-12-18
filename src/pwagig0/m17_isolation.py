"""Offline scalar prediction boundary; callers must enforce process isolation."""
from dataclasses import dataclass
from .m17_constraints import checked_predict, interval
from .m17_discovery import size
from .m17_decomposition import digest

def subproblems(root):
    interval(root,(0,0))
    seen=set()
    result=[]
    def visit(expr):
        if len(expr)==3:
            if expr not in seen:
                seen.add(expr)
                result.append(expr)
            visit(expr[1])
            visit(expr[2])
    if len(root)==3:
        visit(root[1])
        visit(root[2])
    return tuple(result)

@dataclass(frozen=True)
class Predictions:
    pairs: tuple
    work: int
    anchor: str

def predict_locked(expr, inputs, *, budget):
    if type(budget) is not int or budget<0:
        raise ValueError("invalid budget")
    inputs=tuple(inputs)
    if expr is None:
        return None
    interval(expr,(0,0))
    cost=(2*size(expr)+1)*len(inputs)
    if cost>budget:
        return None
    try:
        pairs=tuple((x,checked_predict(expr,x)) for x in inputs)
    except ValueError:
        return None
    return Predictions(pairs,cost,digest((pairs,cost)))

def score_locked(predictions, expected):
    if not isinstance(predictions,Predictions):
        return False
    return predictions.anchor==digest((predictions.pairs,predictions.work)) and bool(predictions.pairs) and predictions.pairs==tuple(expected)
