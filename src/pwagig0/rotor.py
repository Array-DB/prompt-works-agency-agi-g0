"""Four Rotor experimental phases and six complementary Effecto operations."""
from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Callable, Sequence
from hashlib import sha256
import json
import unicodedata

ROTOR_PHASES = ("discover", "contrast", "synthesize", "validate")
EFFECTO_PAIRS = (("observe", "navigate"), ("reason", "verify"), ("store", "recompose"))
NINE_AXLE_PHASES = ("orient", "interpret", "constrain", "ingress", "transform", "consult", "execute", "navigate", "integrate")


def exact(a: str, b: str, context: str) -> bool:
    return a.strip().casefold() == b.strip().casefold()


def folded(a: str, b: str, context: str) -> bool:
    def norm(x: str) -> str:
        return "".join(ch for ch in unicodedata.normalize("NFD", x) if unicodedata.category(ch) != "Mn").strip().casefold()
    return norm(a) == norm(b)


def contextual(a: str, b: str, context: str) -> bool:
    if context not in ("strict", "loose"):
        raise ValueError("Expected strict or loose context")
    return (exact if context == "strict" else folded)(a, b, context)


@dataclass(frozen=True)
class Case:
    a: str
    b: str
    context: str
    expected: bool

    def __post_init__(self) -> None:
        if not isinstance(self.a, str) or not isinstance(self.b, str) or self.context not in ("strict", "loose") or type(self.expected) is not bool:
            raise ValueError("Invalid case")

    @property
    def key(self) -> str:
        return sha256(json.dumps([sorted([self.a.strip().casefold(), self.b.strip().casefold()]), self.context], ensure_ascii=False).encode()).hexdigest()


def validate_split(rows: Sequence[Case]) -> set[str]:
    if len(rows) < 4 or len(rows) > 10_000:
        raise ValueError("Each evaluation split must contain 4..10000 cases")
    if {r.expected for r in rows} != {False, True}:
        raise ValueError("Both labels are required")
    keys = [r.key for r in rows]
    if len(keys) != len(set(keys)):
        raise ValueError("Duplicate case")
    return set(keys)


def measure(rows: Sequence[Case], classifier: Callable[[str, str, str], bool]) -> dict:
    count = {"tp": 0, "tn": 0, "fp": 0, "fn": 0}
    for case in rows:
        actual = classifier(case.a, case.b, case.context)
        if type(actual) is not bool:
            raise TypeError("Classifier must return a Boolean")
        key = "tp" if actual and case.expected else "fp" if actual else "fn" if case.expected else "tn"
        count[key] += 1
    p = count["tp"] + count["fp"]
    r = count["tp"] + count["fn"]
    total = len(rows)
    return {**count, "total": total, "accuracy": (count["tp"] + count["tn"]) / total,
            "precision": count["tp"] / p if p else 0., "recall": count["tp"] / r if r else 0.}


@dataclass(frozen=True)
class RotorReport:
    candidate: str
    phases: tuple[str, ...]
    baselines: dict[str, dict]
    candidate_metrics: dict
    gain: float
    status: str
    evidence_id: str
    lineage: tuple[str, ...]


class EffectoMotor:
    """Compare a candidate against its strongest predecessor on held-out cases."""

    def evaluate(self, development: Sequence[Case], validation: Sequence[Case],
                 candidate: Callable[[str, str, str], bool] = contextual,
                 min_gain: float = 0.05) -> RotorReport:
        a, b = validate_split(development), validate_split(validation)
        if a & b:
            raise ValueError("Development/validation case overlap")
        if not 0 < min_gain <= 1:
            raise ValueError("min_gain must be in (0,1]")
        # Candidate rule is chosen before observing validation performance.
        development_metrics = measure(development, candidate)
        baselines = {name: measure(validation, fn) for name, fn in (("exact@1", exact), ("folded@1", folded))}
        metrics = measure(validation, candidate)
        gain = metrics["accuracy"] - max(row["accuracy"] for row in baselines.values())
        fingerprint = sha256("|".join(sorted(b)).encode()).hexdigest()
        return RotorReport("contextual-normalization@1", ROTOR_PHASES,
                           baselines, {**metrics, "development_accuracy": development_metrics["accuracy"]},
                           gain, "candidate" if gain >= min_gain else "rejected", fingerprint,
                           ("exact@1", "folded@1"))


@dataclass(frozen=True)
class TalentGenome:
    """Nine-field proposed talent lineage (descriptive; never self-authorizing)."""
    parent_talent: str
    starting_node: int
    opposite_pair: tuple[int, int]
    cross_pair_route: tuple[int, ...]
    tool_preferences: tuple[str, ...]
    learned_weights: tuple[float, ...]
    evidence: tuple[str, ...]
    fitness_score: float
    verification_status: str


def assemble_talent_genome(parent_talent: str, *, evidence: tuple[str, ...],
                           fitness_score: float, tools: tuple[str, ...] = ()) -> TalentGenome:
    """Generate a candidate lineage record. Score is not a certification.

    Node pairs are (1,2), (3,4), (5,6) corresponding to the Effecto pairs.
    Fixed weights are declared defaults, NOT empirically learned weights.
    """
    if not parent_talent.strip() or not 0 <= fitness_score <= 1:
        raise ValueError("Invalid talent lineage or score")
    if len(set(evidence)) != len(evidence):
        raise ValueError("Evidence references must be distinct")
    return TalentGenome(parent_talent=parent_talent, starting_node=1,
        opposite_pair=(1, 2), cross_pair_route=(1, 2, 3, 4, 5, 6),
        tool_preferences=tools, learned_weights=(0.34, 0.33, 0.33), evidence=evidence,
        fitness_score=fitness_score, verification_status="candidate_review_required")
