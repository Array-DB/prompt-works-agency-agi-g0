"""Canonical AGI-G0 pattern identities and enforced 3/6/9 route engine.

Execution is deliberately host-driven. Unlike placeholder pattern execution,
this engine fails closed if any operation has no actual registered handler.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

PATTERN_FAMILIES = {
    "foundation": (
        "planning", "chain_of_thought", "rag", "react", "tool_use",
        "reflection", "self_consistency", "tree_of_thoughts",
    ),
    "coordination": (
        "multi_agent", "agentic_patterns", "critic_reviewer", "least_privilege",
        "prompt_chaining", "sam_protocol", "real_engineer_mode", "autonomous_coding",
    ),
    "evolution": (
        "automated_prompt_engineering", "ape_reflection", "expanded_ape_loop",
        "hybrid_rag_cot", "self_assemble", "self_evolving_source",
        "self_evolving_source_alt", "effecto_motor",
    ),
}

# Every pattern is an explicit six-operation procedure, preserving the original
# AGI-G0 six-operation pattern contract, not claiming hidden model reasoning.
STRATEGIES = {
    "planning": ("observe", "decompose", "prioritize", "sequence", "constrain", "verify"),
    "chain_of_thought": ("observe", "decompose", "derive", "check", "summarize", "verify"),
    "rag": ("query", "retrieve", "attribute", "select", "synthesize", "verify"),
    "react": ("observe", "select", "authorize", "act", "inspect", "verify"),
    "tool_use": ("inspect", "select", "authorize", "invoke", "validate", "record"),
    "reflection": ("observe", "review", "identify_gaps", "propose", "compare", "verify"),
    "self_consistency": ("branch", "compare", "aggregate", "check", "rank", "verify"),
    "tree_of_thoughts": ("decompose", "branch", "score", "prune", "select", "verify"),
    "multi_agent": ("identify_roles", "assign", "constrain", "coordinate", "merge", "verify"),
    "agentic_patterns": ("discover", "select", "compose", "execute", "evaluate", "record"),
    "critic_reviewer": ("inspect", "challenge", "check", "score", "report", "verify"),
    "least_privilege": ("enumerate_tools", "constrain", "authorize", "audit", "revoke", "verify"),
    "prompt_chaining": ("decompose", "sequence", "bind", "execute", "validate", "report"),
    "sam_protocol": ("sense", "analyze", "map", "decide", "act", "verify"),
    "real_engineer_mode": ("inspect", "plan", "implement", "test", "review", "report"),
    "autonomous_coding": ("inspect", "plan", "implement", "test", "repair", "verify"),
    "automated_prompt_engineering": ("inspect", "generate", "score", "compare", "select", "verify"),
    "ape_reflection": ("generate", "evaluate", "reflect", "revise", "compare", "verify"),
    "expanded_ape_loop": ("generate", "branch", "evaluate", "revise", "benchmark", "verify"),
    "hybrid_rag_cot": ("query", "retrieve", "attribute", "decompose", "synthesize", "verify"),
    "self_assemble": ("discover", "identify_gaps", "compose", "constrain", "test", "verify"),
    "self_evolving_source": ("inspect", "identify_gaps", "propose", "test", "compare", "verify"),
    "self_evolving_source_alt": ("inspect", "branch", "compare", "test", "review", "verify"),
    "effecto_motor": ("observe", "navigate", "reason", "challenge", "store", "recompose"),
}
VALID_ROUTE_LENGTHS = frozenset((3, 6, 9))
CANONICAL = tuple(k for group in PATTERN_FAMILIES.values() for k in group)
assert len(CANONICAL) == len(set(CANONICAL)) == len(STRATEGIES) == 24
assert all(len(strategy) == 6 for strategy in STRATEGIES.values())


@dataclass(frozen=True)
class PatternResult:
    id: str
    outputs: tuple[Any, ...]
    validated: bool


@dataclass(frozen=True)
class RouteResult:
    patterns: tuple[str, ...]
    results: tuple[PatternResult, ...]
    executed_operations: int
    completed: bool


class PatternEngine:
    """24 canonical patterns; routes of precisely 3, 6 or 9; six steps each."""

    def __init__(self) -> None:
        self.strategies = dict(STRATEGIES)

    def compose(self, ids: list[str] | tuple[str, ...]) -> tuple[str, ...]:
        if len(ids) not in VALID_ROUTE_LENGTHS:
            raise ValueError("The 3-6-9 law requires exactly 3, 6 or 9 patterns")
        if len(set(ids)) != len(ids):
            raise ValueError("A route cannot repeat a canonical pattern")
        if unknown := set(ids) - set(CANONICAL):
            raise ValueError(f"Unknown canonical patterns: {sorted(unknown)}")
        return tuple(ids)

    def execute(
        self,
        ids: list[str] | tuple[str, ...],
        context: dict[str, Any],
        handlers: dict[str, Callable[[dict[str, Any], str], Any]],
        verify: Callable[[str, tuple[Any, ...]], bool],
    ) -> RouteResult:
        route = self.compose(ids)
        operations = {op for pattern_id in route for op in self.strategies[pattern_id]}
        if not operations.issubset(handlers):
            raise PermissionError(f"Missing governed operation handlers: {sorted(operations - handlers.keys())}")
        if not callable(verify):
            raise TypeError("A host-provided validator is required")
        state = dict(context)
        results = []
        for pattern_id in route:
            outputs = []
            for operation in self.strategies[pattern_id]:
                artifact = handlers[operation](dict(state), pattern_id)
                if artifact is None:
                    raise ValueError(f"Handler {operation} produced no artifact")
                state[operation] = artifact
                outputs.append(artifact)
            valid = verify(pattern_id, tuple(outputs)) is True
            results.append(PatternResult(pattern_id, tuple(outputs), valid))
            if not valid:
                break
        return RouteResult(route, tuple(results), sum(len(r.outputs) for r in results),
                           len(results) == len(route) and all(r.validated for r in results))


def inspect_patterns() -> dict:
    return {"total": 24, "required_route_lengths": [3, 6, 9],
            "six_operations_per_pattern": True,
            "families": {key: list(ids) for key, ids in PATTERN_FAMILIES.items()},
            "strategies": {key: list(value) for key, value in STRATEGIES.items()}}
