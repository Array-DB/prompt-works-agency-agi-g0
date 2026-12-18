"""Isolated scalar constraint analysis; conservative intervals, not ARC inference."""
from .m17_discovery import predict

def _walk(expr, bounds, magnitude, depth=1):
    if depth > 3 or type(expr) is not tuple or not expr:
        raise ValueError("invalid expression or depth")
    op = expr[0]
    if op == "x" and len(expr) == 1:
        result = bounds
    elif op == "const" and len(expr) == 2 and type(expr[1]) is int:
        result = (expr[1], expr[1])
    elif op in ("sum", "difference", "product") and len(expr) == 3:
        a, b = _walk(expr[1], bounds, magnitude, depth+1)
        c, d = _walk(expr[2], bounds, magnitude, depth+1)
        if op == "sum":
            result = (a+c, b+d)
        elif op == "difference":
            result = (a-d, b-c)
        else:
            values = (a*c, a*d, b*c, b*d)
            result = (min(values), max(values))
    else:
        raise ValueError("invalid expression")
    if max(map(abs, result)) > magnitude:
        raise ValueError("intermediate bound exceeded")
    return result

def interval(expr, bounds, *, magnitude=1000000):
    if type(bounds) is not tuple or len(bounds) != 2 or any(type(v) is not int for v in bounds) or bounds[0] > bounds[1]:
        raise ValueError("invalid interval")
    if type(magnitude) is not int or magnitude < 1:
        raise ValueError("invalid magnitude")
    return _walk(expr, bounds, magnitude)

def checked_predict(expr, x, *, magnitude=1000000):
    """Cross-check evaluator against singleton interval semantics."""
    low, high = interval(expr, (x, x), magnitude=magnitude)
    actual = predict(expr, x)
    if type(actual) is not int or low != high or actual != low:
        raise ValueError("semantic replay mismatch")
    return actual
