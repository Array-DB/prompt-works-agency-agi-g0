"""Talent discovery and repeated-pattern discovery with held-out evidence."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence
from .rotor import Case, validate_split, measure
from .patterns import PatternEngine
from .evidence import digest


@dataclass(frozen=True)
class TalentCandidate:
    parents: tuple[str, str]
    rule: str
    development: dict
    validation: dict
    baselines: dict
    gain: float
    status: str
    evidence_fingerprint: str
    approved: bool = False


def discover_talent(*, tools: dict[str, Callable[[str, str, str], bool]],
                    development: Sequence[Case], validation: Sequence[Case],
                    min_gain: float = 0.05) -> TalentCandidate:
    """Select among four compositions using development only, then score held-out."""
    if len(tools) != 2 or any(not callable(fn) for fn in tools.values()):
        raise ValueError("Exactly two callable parent classifiers required")
    if not 0 < min_gain <= 1:
        raise ValueError("Invalid gain threshold")
    a, b = validate_split(development), validate_split(validation)
    if a & b:
        raise ValueError("Case overlap across splits")
    (id_a, fn_a), (id_b, fn_b) = sorted(tools.items())
    rules = {
        "strict-first": lambda x,y,c: (fn_a if c == "strict" else fn_b)(x,y,c),
        "loose-first": lambda x,y,c: (fn_b if c == "strict" else fn_a)(x,y,c),
        "intersection": lambda x,y,c: fn_a(x,y,c) and fn_b(x,y,c),
        "union": lambda x,y,c: fn_a(x,y,c) or fn_b(x,y,c),
    }
    developed = [(name, measure(development, fn)) for name,fn in rules.items()]
    winner, result = sorted(developed, key=lambda x: (-x[1]["accuracy"], x[0]))[0]
    baselines = {id: measure(validation, fn) for id, fn in tools.items()}
    heldout = measure(validation, rules[winner])
    gain = heldout["accuracy"] - max(item["accuracy"] for item in baselines.values())
    return TalentCandidate((id_a, id_b), winner, result, heldout, baselines, gain,
                           "candidate" if gain >= min_gain else "rejected",
                           digest(sorted(b)), False)


@dataclass(frozen=True)
class PatternTrace:
    route: tuple[str, ...]
    dataset_id: str
    score: float
    passed: bool


@dataclass(frozen=True)
class DerivedPattern:
    id: str
    route: tuple[str, ...]
    supporting_datasets: tuple[str, ...]
    mean_score: float
    status: str = "candidate"


def discover_pattern_routes(traces: Sequence[PatternTrace], *, min_support: int = 3,
                            min_score: float = 0.72) -> list[DerivedPattern]:
    """Recognize repeated routes without modifying the 24 canonical patterns."""
    if min_support < 3 or not 0 <= min_score <= 1:
        raise ValueError("Invalid discovery threshold")
    engine = PatternEngine()
    groups: dict[tuple[str,...], dict[str,PatternTrace]] = {}
    for t in traces:
        route = engine.compose(t.route)
        if not 0 <= t.score <= 1 or not t.dataset_id:
            raise ValueError("Invalid route trace")
        if t.passed:
            # Repeated attempts with one dataset do not count as independence.
            groups.setdefault(route, {}).setdefault(t.dataset_id, t)
    result = []
    for route, datasets in sorted(groups.items()):
        scores = [item.score for item in datasets.values()]
        mean = sum(scores) / len(scores)
        if len(datasets) >= min_support and mean >= min_score:
            result.append(DerivedPattern(f"derived-{digest(route)[:16]}", route,
                                         tuple(sorted(datasets)), round(mean, 6)))
    return result
