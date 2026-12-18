"""M17 experimental offline integer-tree kernel, not runtime admitted."""
from dataclasses import dataclass, asdict
import hashlib
import json

@dataclass(frozen=True)
class Node:
    op: str
    children: tuple["Node", ...] = ()
    value: int | None = None

@dataclass(frozen=True)
class Limits:
    depth: int = 4
    nodes: int = 32
    magnitude: int = 1000000

def validate(root: Node, limits: Limits) -> None:
    if min(limits.depth, limits.nodes, limits.magnitude) < 1:
        raise ValueError("invalid limits")
    count = 0
    active = set()
    def visit(node, depth):
        nonlocal count
        count += 1
        if depth > limits.depth or count > limits.nodes or id(node) in active:
            raise ValueError("tree bound or cycle")
        if not isinstance(node, Node) or type(node.children) is not tuple:
            raise ValueError("invalid node")
        active.add(id(node))
        if node.op == "literal":
            if node.children or type(node.value) is not int or abs(node.value) > limits.magnitude:
                raise ValueError("invalid literal")
        elif node.op in ("sum", "product", "difference"):
            if len(node.children) != 2 or node.value is not None:
                raise ValueError("invalid binary node")
            for child in node.children:
                visit(child, depth + 1)
        else:
            raise ValueError("unknown operation")
        active.remove(id(node))
    visit(root, 1)

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()

@dataclass(frozen=True)
class Evidence:
    parent: str
    event: str
    payload: str
    accepted: bool
    hash: str

    @staticmethod
    def append(records, event, payload, accepted):
        parent = records[-1].hash if records else "0" * 64
        body = dict(parent=parent, event=event, payload=json.dumps(payload, sort_keys=True, separators=(",", ":")), accepted=accepted)
        records.append(Evidence(**body, hash=digest(body)))

    @staticmethod
    def verify(records):
        parent = "0" * 64
        for record in records:
            body = asdict(record)
            claimed = body.pop("hash")
            if body["parent"] != parent or digest(body) != claimed:
                return False
            parent = claimed
        return bool(records)

def solve(root: Node, *, expected: int, limits: Limits = Limits()):
    """Evaluate an explicitly supplied tree; expected is an offline oracle only."""
    validate(root, limits)
    if type(expected) is not int:
        raise ValueError("invalid expected result")
    records = []
    Evidence.append(records, "start", {"tree": asdict(root), "limits": asdict(limits)}, True)
    def visit(node):
        if node.op == "literal":
            result = node.value
        else:
            a, b = map(visit, node.children)
            if node.op == "sum":
                result = a + b
            elif node.op == "product":
                result = a * b
            else:
                result = a - b
        accepted = type(result) is int and abs(result) <= limits.magnitude
        Evidence.append(records, "intermediate", {"node": asdict(node), "result": result}, accepted)
        if not accepted:
            raise ValueError("intermediate magnitude exceeded")
        return result
    try:
        result = visit(root)
    except ValueError as exc:
        Evidence.append(records, "failure", str(exc), False)
        return None, tuple(records)
    accepted = result == expected
    Evidence.append(records, "end", {"actual": result, "expected": expected}, accepted)
    return (result if accepted else None), tuple(records)
