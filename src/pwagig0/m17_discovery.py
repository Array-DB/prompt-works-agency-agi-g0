"""Offline controlled scalar synthesis; no ARC or runtime integration."""
from dataclasses import dataclass
from itertools import product
from .m17_decomposition import Evidence

# Expressions are immutable prefix tuples.
ATOMS = (("x",), ("const", 0), ("const", 1), ("const", 2))
OPS = ("sum", "product", "difference")

def predict(expr, x):
    op = expr[0]
    if op == "x":
        return x
    if op == "const":
        return expr[1]
    a, b = predict(expr[1], x), predict(expr[2], x)
    if op == "sum":
        return a + b
    if op == "product":
        return a * b
    if op == "difference":
        return a - b
    raise ValueError("unknown expression")

def candidates(depth):
    yield from ATOMS
    if depth > 1:
        for a, b in product(candidates(depth-1), repeat=2):
            for op in OPS:
                yield (op, a, b)

def size(expr):
    return 1 if expr[0] in ("x", "const") else 1 + size(expr[1]) + size(expr[2])

@dataclass(frozen=True)
class Discovery:
    expression: tuple | None
    work: int
    rejected: int
    evidence: tuple[Evidence, ...]

def discover(examples, *, budget=20000, depth=3):
    examples = tuple(examples)
    if not examples or type(budget) is not int or budget < 0 or depth not in (1, 2, 3):
        raise ValueError("invalid discovery configuration")
    seen = {}
    for x, y in examples:
        if type(x) is not int or type(y) is not int or abs(x)>1000 or abs(y)>1000000:
            raise ValueError("invalid demonstration")
        if x in seen and seen[x] != y:
            raise ValueError("conflicting demonstrations")
        seen[x] = y
    records = []
    Evidence.append(records, "discovery-start", {"examples": examples, "budget": budget, "depth": depth}, True)
    work = rejected = 0
    visited = set()
    for level in range(1, depth+1):
        for expr in candidates(level):
            if work >= budget:
                break
            work += 1  # candidate enumeration, including duplicates
            if expr in visited:
                continue
            visited.add(expr)
            for x, y in examples:
                cost = size(expr) + 1  # evaluation nodes plus equality check
                if work + cost > budget:
                    Evidence.append(records, "budget-exhausted", {"work": work}, False)
                    return Discovery(None, work, rejected, tuple(records))
                work += cost
                actual = predict(expr, x)
                if actual != y:
                    rejected += 1
                    Evidence.append(records, "counterexample", {"expression": expr, "input": x, "actual": actual, "expected": y}, False)
                    break
            else:
                Evidence.append(records, "demonstrations-verified", {"expression": expr, "work": work}, True)
                return Discovery(expr, work, rejected, tuple(records))
        if work >= budget:
            break
    Evidence.append(records, "abstain", {"work": work}, False)
    return Discovery(None, work, rejected, tuple(records))
