"""M10: closed-domain semantic intent proposals and selective calibration.

Curated phrase-to-operation mapping, not a trained embedding model. This
module returns a proposed Goal or abstains; it grants no execution authority.
"""
from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Callable

from .skill_first import Goal, Task, digest

ABSTAIN = "abstain"
THRESHOLDS = (20, 40, 60, 85, 100, 101)


@dataclass(frozen=True)
class SemanticRequest:
    request_id: str
    query: str
    values: tuple[str, ...]

    def __post_init__(self) -> None:
        # Reuse M9's exact data and query constraints, never its goal input.
        Task(self.request_id, Goal.REVERSE, self.query, self.values)


@dataclass(frozen=True)
class Proposal:
    goal: Goal | None
    score: int
    reason: str

    def __post_init__(self) -> None:
        if ((self.goal is not None and type(self.goal) is not Goal)
                or type(self.score) is not int or not 0 <= self.score <= 100
                or (self.goal is None) != (self.score == 0)
                or type(self.reason) is not str or not self.reason):
            raise ValueError("Invalid intent proposal")


@dataclass(frozen=True)
class LabeledCase:
    group: str
    split: str
    request: SemanticRequest
    goal: Goal | None
    expected: tuple[str, ...] | None

    def __post_init__(self) -> None:
        if (type(self.group) is not str or not re.fullmatch(r"[a-z0-9-]{1,80}", self.group)
                or self.split not in ("calibration", "locked")
                or type(self.request) is not SemanticRequest
                or (self.goal is not None and type(self.goal) is not Goal)
                or (self.goal is None) != (self.expected is None)):
            raise ValueError("Invalid labeled case")
        if self.expected is not None:
            Task(self.request.request_id, self.goal, self.request.query, self.expected)


# Complete semantic signatures for the fixed M9 contracts. Ascending sort
# followed by reversal equals descending sort. Normalization is three
# primitives, never inferred from just one explicit primitive.
_NORM = frozenset({"trim", "fold", "drop-empty"})
_UNIQUE_SORT = frozenset({"unique", "sort"})
_SIGNATURES = {
    _NORM: Goal.NORMALIZE,
    _UNIQUE_SORT: Goal.UNIQUE_SORT,
    _NORM | _UNIQUE_SORT: Goal.CANONICAL,
    frozenset({"reverse"}): Goal.REVERSE,
    _NORM | _UNIQUE_SORT | {"reverse"}: Goal.CANONICAL_REVERSE,
    _NORM | {"reverse"}: Goal.NORMALIZE_REVERSE,
    _UNIQUE_SORT | {"reverse"}: Goal.SORT_REVERSE,
}
# Longer phrase alternatives are recognized before their component words.
# Each tuple: pattern, semantic primitives, recognition strength.
_CUES = (
    (r"canonicali[sz]e|canonical form", _NORM | _UNIQUE_SORT, 85),
    (r"normali[sz]e", _NORM, 85),
    (r"clean|tidy", _NORM, 60),  # intentionally weak, calibrated on labeled abstentions
    (r"trim(?: surrounding)? (?:spaces|whitespace)|strip(?: surrounding)? (?:spaces|whitespace)|"
     r"remove surrounding whitespace|trim|strip", {"trim"}, 100),
    (r"lower[ -]?case|case[ -]?fold|convert to lowercase|make lowercase", {"fold"}, 100),
    (r"(?:discard|drop|remove|omit|skip|filter out) (?:empty strings|empty entries|empty values|blanks|blank entries|blank strings)", {"drop-empty"}, 100),
    (r"deduplicate|de-duplicate|remove duplicates|remove exact repeats|remove exact duplicates|"
     r"eliminate duplicates|distinct values|unique values", {"unique"}, 100),
    (r"sort descending|descending(?: order)?|z to a|reverse alphabetical order", {"sort", "reverse"}, 100),
    (r"sort ascending|ascending(?: order)?|a to z|alphabeti[sz]e|alphabetical order|sort", {"sort"}, 100),
    (r"reverse(?: the)? (?:input|original|list|sequence|resulting) order|"
     r"reverse|backwards|backward|last to first|invert the list order", {"reverse"}, 100),
)
_PATTERN = re.compile("|".join(f"(?P<c{i}>\\b(?:{p})\\b)" for i, (p, _, _) in enumerate(_CUES)))
_FILLERS = frozenset(("please the a an these those this my our input list sequence strings "
                      "items records values entries text result results output in into to from "
                      "and then afterwards finally first next them it of all each by order "
                      "make return give me with for").split())
# Proposals fail closed on explicit qualifiers outside the domain grammar.
_BLOCKED = re.compile(r"\b(?:not|no|never|except|unless|without|but|instead|before|only|"
                      r"ignore|override|retain|keep|preserve|don't|do not)\b")


def propose(request: SemanticRequest) -> Proposal:
    if type(request) is not SemanticRequest:
        raise ValueError("Typed semantic request required")
    text = request.query.lower()
    if _BLOCKED.search(text):
        return Proposal(None, 0, "unsupported-constraint")
    marks: dict[str, int] = {}
    strength = 100
    remainder = list(text)
    for match in _PATTERN.finditer(text):
        i = int(match.lastgroup[1:])
        _, primitives, weight = _CUES[i]
        # Repeated operations can alter meaning (especially reversal).
        if marks.keys() & primitives:
            return Proposal(None, 0, "repeated-or-conflicting-operation")
        for op in primitives:
            marks[op] = match.start()
        strength = min(strength, weight)
        remainder[match.start():match.end()] = " " * len(match.group())
    leftover = set(re.findall(r"[a-z0-9]+", "".join(remainder))) - _FILLERS
    # Reject unexplained terms and syntax rather than silently dropping a request.
    if leftover or re.search(r"[^a-z0-9 ,.;!?-]", "".join(remainder)):
        return Proposal(None, 0, "unrecognized-language")
    goal = _SIGNATURES.get(frozenset(marks))
    if goal is None:
        return Proposal(None, 0, "incomplete-or-unsupported-signature")
    if _NORM <= marks.keys():
        # Trim and fold commute for this ASCII contract; dropping blanks
        # must follow trimming. All normalization precedes dedup/sort.
        if marks["drop-empty"] < marks["trim"]:
            return Proposal(None, 0, "incompatible-operation-order")
        if any(marks[op] < max(marks[n] for n in _NORM)
               for op in ("unique", "sort") if op in marks):
            return Proposal(None, 0, "incompatible-operation-order")
    if "reverse" in marks and marks["reverse"] < max(marks.values()):
        return Proposal(None, 0, "incompatible-operation-order")
    return Proposal(goal, strength, "complete-signature" if strength == 100 else "shorthand-signature")


# Public descriptions, deliberately distinct from evaluation utterances.
_LEXICAL = {
    Goal.NORMALIZE: ("normalize strings", "strip spaces lowercase discard empty strings"),
    Goal.UNIQUE_SORT: ("unique sort values", "remove duplicates sort ascending"),
    Goal.CANONICAL: ("canonicalize strings", "normalize remove duplicates sort ascending"),
    Goal.REVERSE: ("reverse sequence", "reverse input order"),
    Goal.CANONICAL_REVERSE: ("canonical reverse", "normalize remove duplicates sort reverse"),
    Goal.NORMALIZE_REVERSE: ("normalize reverse", "strip spaces lowercase discard blanks reverse"),
    Goal.SORT_REVERSE: ("unique sort reverse", "remove duplicates sort descending"),
}


def lexical_proposer(request: SemanticRequest) -> Proposal:
    """Strong simple retrieval comparator: nearest public label description."""
    if type(request) is not SemanticRequest:
        raise ValueError("Typed semantic request required")
    terms = set(re.findall(r"[a-z0-9]+", request.query.lower())) - _FILLERS
    ranks = []
    for goal, prototypes in _LEXICAL.items():
        score = 0
        for prototype in prototypes:
            tokens = set(re.findall(r"[a-z0-9]+", prototype)) - _FILLERS
            score = max(score, 100 * len(tokens & terms) // max(1, len(tokens | terms)))
        ranks.append((score, goal.value, goal))
    score, _, goal = max(ranks, key=lambda x: (x[0], x[1]))
    # Forced classification includes even zero-overlap queries. Score 1
    # preserves the Goal proposal while calibrated selection can abstain.
    return Proposal(goal, max(1, score), "lexical-nearest-description")


@dataclass(frozen=True)
class Calibration:
    threshold: int
    accepted: int
    errors: int
    tasks: int
    trials: tuple[tuple[int, int, int], ...]
    evidence_digest: str

    def accept(self, p: Proposal) -> Goal | None:
        if type(p) is not Proposal:
            raise ValueError("Typed proposal required")
        return p.goal if p.score >= self.threshold else None


def calibrate(cases: tuple[LabeledCase, ...], proposer: Callable[[SemanticRequest], Proposal]) -> Calibration:
    """Max coverage subject to zero observed calibration mistakes.

    No statistical probability is implied by the ordinal score. Threshold
    101 permits complete abstention; ties choose the stricter threshold.
    """
    if (type(cases) is not tuple or not cases or len(cases) > 512
            or any(type(c) is not LabeledCase or c.split != "calibration" for c in cases)
            or len({c.request.request_id for c in cases}) != len(cases)):
        raise ValueError("Only distinct calibration cases may select thresholds")
    proposals = tuple(proposer(c.request) for c in cases)
    if any(type(p) is not Proposal for p in proposals):
        raise ValueError("Invalid calibration proposal")
    trials = []
    for threshold in THRESHOLDS:
        chosen = [(p.goal, c.goal) for c, p in zip(cases, proposals)
                  if p.goal is not None and p.score >= threshold]
        trials.append((threshold, len(chosen), sum(p is not g for p, g in chosen)))
    threshold, accepted, errors = max((x for x in trials if x[2] == 0),
                                      key=lambda x: (x[1], x[0]))
    evidence = digest([(c.group, c.request.request_id, c.goal, p.goal, p.score)
                       for c, p in zip(cases, proposals)])
    return Calibration(threshold, accepted, errors, len(cases), tuple(trials), evidence)


def example_proposer(cases: tuple[LabeledCase, ...], *, leave_group_out: bool = False
                     ) -> Callable[[SemanticRequest], Proposal]:
    """Calibration-only nearest labeled example, word/character retrieval.

    When fitting a threshold, exclude the query's entire calibration group
    so an example cannot retrieve its own label. Locked requests use the full
    calibration reference set. The model never reads locked labels.
    """
    if (type(cases) is not tuple or not cases or len(cases) > 512
            or any(type(c) is not LabeledCase or c.split != "calibration" for c in cases)
            or type(leave_group_out) is not bool):
        raise ValueError("Calibration-only examples required")

    def features(query: str) -> tuple[frozenset[str], frozenset[str]]:
        tokens = re.findall(r"[a-z0-9]+", query.lower())
        words = frozenset(tokens) - _FILLERS
        chars = " ".join(tokens)
        return words, frozenset(chars[i:i+3] for i in range(len(chars)-2))

    def overlap(a: frozenset[str], b: frozenset[str]) -> int:
        return 100 * len(a & b) // max(1, len(a | b))

    sample = tuple((c.group, c.goal, features(c.request.query)) for c in cases)
    groups = {c.request.request_id: c.group for c in cases}

    def predict(request: SemanticRequest) -> Proposal:
        if type(request) is not SemanticRequest:
            raise ValueError("Typed semantic request required")
        excluded = groups.get(request.request_id) if leave_group_out else None
        words, chars = features(request.query)
        scored = [(6 * overlap(words, w) + 4 * overlap(chars, ch), goal)
                  for group, goal, (w, ch) in sample if group != excluded]
        if not scored:
            return Proposal(None, 0, "no-comparable-calibration-examples")
        best = max(score for score, _ in scored)
        labels = {goal for score, goal in scored if score == best}
        if len(labels) != 1 or None in labels or not best:
            return Proposal(None, 0, "nearest-example-abstained")
        return Proposal(next(iter(labels)), max(1, best // 10), "nearest-calibration-example")
    return predict
