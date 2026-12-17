"""Restricted JSON-over-stdio bridge for the JavaScript PromptWorks Agency host.

Read-only validation/evaluation operations; execution and permissions remain
controlled by the host. Input is bounded; no model, shell, or filesystem tools.
"""
from __future__ import annotations

from dataclasses import asdict
import json
import sys

from .geometry import ConstructCube
from .matrix import NeuralCapabilityMatrix, Position
from .patterns import PatternEngine, inspect_patterns
from .rotor import Case, EffectoMotor

MAX_INPUT = 256_000


def dispatch(request: dict) -> dict:
    if not isinstance(request, dict):
        raise ValueError("JSON object required")
    action = request.get("action")
    if action == "inspect":
        return {"cube": ConstructCube().inspect(), "matrix": NeuralCapabilityMatrix().explain(),
                "patterns": {"total": inspect_patterns()["total"], "allowed_routes": [3,6,9]}}
    if action == "compose":
        ids = request.get("patterns", [])
        if not isinstance(ids, list):
            raise ValueError("patterns must be an array")
        return {"patterns": PatternEngine().compose(ids), "operations": 6 * len(ids),
                "status": "composition-only", "execution_approved": False}
    if action == "route":
        source, target = request.get("source"), request.get("target")
        if not all(isinstance(x, list) and len(x) == 3 for x in (source, target)):
            raise ValueError("source/target must be [layer,stage,lane]")
        r = NeuralCapabilityMatrix().route(Position(*source), Position(*target))
        return {"nodes": [p.label for p in r.nodes], "hops": r.hops, "through_g0": r.through_g0}
    if action == "evaluate_rotor":
        def cases(key: str) -> list[Case]:
            raw = request.get(key)
            if not isinstance(raw, list):
                raise ValueError(f"{key} must be an array")
            return [Case(**item) for item in raw]
        report = EffectoMotor().evaluate(cases("development"), cases("validation"))
        return {"report": asdict(report), "automatic_promotion": False}
    raise ValueError("Unknown bridge action")


def main() -> int:
    data = sys.stdin.buffer.read(MAX_INPUT + 1)
    if len(data) > MAX_INPUT:
        print(json.dumps({"ok": False, "error": "Request too large"}))
        return 2
    try:
        answer = dispatch(json.loads(data))
    except (ValueError, KeyError, TypeError) as error:
        print(json.dumps({"ok": False, "error": str(error)}))
        return 2
    print(json.dumps({"ok": True, "result": answer}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
