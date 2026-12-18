"""M9 closed-world G0 routing and governed data-only skill compilation.

Research only. The six permitted operations are fixed local implementations;
no arbitrary code, model-controlled tools, registry writes or production grants.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from hashlib import sha256
import re
from types import MappingProxyType

from .configuration import _canonical, _digest, _id


def digest(value: object) -> str:
    return sha256(_canonical(value).encode("utf-8")).hexdigest()


class Goal(str, Enum):
    NORMALIZE = "normalize"
    UNIQUE_SORT = "unique-sort"
    CANONICAL = "canonical"
    REVERSE = "reverse"
    CANONICAL_REVERSE = "canonical-reverse"
    NORMALIZE_REVERSE = "normalize-reverse"
    SORT_REVERSE = "sort-reverse"


# Declared semantic composition contracts, not arbitrary name matching.
PARTS = MappingProxyType({
    Goal.CANONICAL: (Goal.NORMALIZE, Goal.UNIQUE_SORT),
    Goal.CANONICAL_REVERSE: (Goal.CANONICAL, Goal.REVERSE),
    Goal.NORMALIZE_REVERSE: (Goal.NORMALIZE, Goal.REVERSE),
    Goal.SORT_REVERSE: (Goal.UNIQUE_SORT, Goal.REVERSE),
})
OPERATIONS = frozenset({"trim", "fold", "drop-empty", "unique", "sort", "reverse"})
SCHEMA = "bounded-ascii-string-tuple@1"


def _values(values: tuple[str, ...]) -> None:
    if (type(values) is not tuple or len(values) > 12
            or any(type(v) is not str or len(v) > 48
                   or any(not 32 <= ord(ch) <= 126 for ch in v) for v in values)):
        raise ValueError("Invalid bounded ASCII sequence")


def _terms(query: str) -> frozenset[str]:
    return frozenset(re.findall(r"[a-z0-9]+", query.lower()))


@dataclass(frozen=True)
class Task:
    task_id: str
    goal: Goal
    query: str
    values: tuple[str, ...]
    schema: str = SCHEMA

    def __post_init__(self) -> None:
        _id(self.task_id)
        if self.schema != SCHEMA:
            raise ValueError("Incompatible task schema")
        if (type(self.goal) is not Goal or type(self.query) is not str or not self.query.strip()
                or len(self.query) > 160 or not self.query.isascii() or not self.query.isprintable()):
            raise ValueError("Invalid typed task")
        _values(self.values)

    @property
    def fingerprint(self) -> str:
        # IDs and wording must not conceal duplicate goal/input records.
        return digest([self.schema, self.goal, self.values])


@dataclass(frozen=True)
class Budget:
    """Common per-episode ceilings; live whole-run cap is separate."""
    max_work: int = 4096
    max_calls: int = 3
    max_request_bytes: int = 4096
    max_output_units: int = 256

    def __post_init__(self) -> None:
        for name, lo, hi in (("max_work", 1, 100000), ("max_calls", 1, 3),
                             ("max_request_bytes", 256, 16384), ("max_output_units", 16, 1024)):
            value = getattr(self, name)
            if type(value) is not int or not lo <= value <= hi:
                raise ValueError(f"{name} outside bound")


class BudgetExceeded(ValueError):
    pass


class Meter:
    """Charge work before doing it; keep proxy physical dimensions separate."""
    def __init__(self, budget: Budget):
        if type(budget) is not Budget:
            raise ValueError("Explicit budget required")
        self.budget = budget
        self.work = {"routing": 0, "execution": 0, "verification": 0, "admission": 0}
        self.calls = 0
        self.input_units = 0
        self.output_units = 0
        self.request_bytes = 0

    @property
    def total_work(self) -> int:
        return sum(self.work.values())

    def charge(self, category: str, units: int) -> None:
        if category not in self.work or type(units) is not int or units < 0:
            raise ValueError("Invalid work charge")
        if self.total_work + units > self.budget.max_work:
            raise BudgetExceeded("Episode work ceiling")
        self.work[category] += units

    def begin_call(self, size: int) -> None:
        if type(size) is not int or size < 1:
            raise ValueError("Invalid request byte charge")
        if (self.calls >= self.budget.max_calls or self.request_bytes + size > self.budget.max_request_bytes):
            raise BudgetExceeded("Episode provider ceiling")
        self.calls += 1
        self.request_bytes += size

    def usage(self, incoming: int, outgoing: int) -> None:
        if (type(incoming) is not int or type(outgoing) is not int
                or min(incoming, outgoing) < 0):
            raise ValueError("Unknown or invalid usage")
        self.input_units += incoming
        self.output_units += outgoing
        if outgoing > self.budget.max_output_units:
            raise BudgetExceeded("Provider exceeded requested output allowance")

    def payload(self) -> dict:
        return {"work": dict(self.work), "total_work": self.total_work, "calls": self.calls,
                "request_bytes": self.request_bytes, "input_units": self.input_units,
                "output_units": self.output_units}


@dataclass(frozen=True)
class Recipe:
    operations: tuple[str, ...]

    def __post_init__(self) -> None:
        if (type(self.operations) is not tuple or not 1 <= len(self.operations) <= 6
                or any(type(op) is not str or op not in OPERATIONS for op in self.operations)):
            raise ValueError("Only bounded allowlisted operations")

    @property
    def digest(self) -> str:
        return digest(self.operations)


def execute_recipe(recipe: Recipe, values: tuple[str, ...], meter: Meter,
                   *, category: str = "execution") -> tuple[str, ...]:
    """One modeled visit per field per primitive (at least one per operation)."""
    if type(recipe) is not Recipe:
        raise ValueError("Typed recipe required")
    _values(values)
    for op in recipe.operations:
        meter.charge(category, max(1, len(values)))
        if op == "trim":
            values = tuple(s.strip() for s in values)
        elif op == "fold":
            values = tuple(s.casefold() for s in values)
        elif op == "drop-empty":
            values = tuple(s for s in values if s)
        elif op == "unique":
            values = tuple(dict.fromkeys(values))
        elif op == "sort":
            values = tuple(sorted(values))
        elif op == "reverse":
            values = values[::-1]
    return values


def reference(goal: Goal, values: tuple[str, ...]) -> tuple[str, ...]:
    """Independent host-owned, closed-world specification, not candidate code."""
    _values(values)
    if type(goal) is not Goal:
        raise ValueError("Unknown goal")
    if goal is Goal.REVERSE:
        return tuple(reversed(values))
    if goal in (Goal.UNIQUE_SORT, Goal.SORT_REVERSE):
        result = tuple(sorted(set(values)))
        return tuple(reversed(result)) if goal is Goal.SORT_REVERSE else result
    normalized = tuple(v for s in values if (v := s.strip().lower()))
    if goal is Goal.NORMALIZE:
        return normalized
    if goal is Goal.NORMALIZE_REVERSE:
        return tuple(reversed(normalized))
    canonical = tuple(sorted(set(normalized)))
    return tuple(reversed(canonical)) if goal is Goal.CANONICAL_REVERSE else canonical


def direct_reference(task: Task, meter: Meter) -> tuple[str, ...]:
    """Prebuilt oracle/reference control, not a discovery arm."""
    meter.charge("execution", max(1, len(task.values)))
    return reference(task.goal, task.values)


class Check(str, Enum):
    EXACT = "exact-reference"
    LENGTH = "reference-length"
    NORMALIZED = "normalized-text"
    UNIQUE = "unique-output"
    ASCENDING = "ascending-order"
    DESCENDING = "descending-order"
    MULTISET = "input-multiset"


@dataclass(frozen=True)
class VerifierPlan:
    goal: Goal
    checks: tuple[Check, ...]

    def __post_init__(self) -> None:
        if (type(self.goal) is not Goal or type(self.checks) is not tuple
                or not self.checks or any(type(c) is not Check for c in self.checks)
                or len(set(self.checks)) != len(self.checks) or Check.EXACT not in self.checks):
            raise ValueError("Independent exact oracle is mandatory")


def verify(plan: VerifierPlan, values: tuple[str, ...], output: tuple[str, ...], meter: Meter) -> bool:
    _values(values)
    _values(output)
    # Charge oracle evaluation and each check, even on failure; no short-circuit.
    meter.charge("verification", max(1, len(values)))
    expected = reference(plan.goal, values)
    results = []
    for check in plan.checks:
        meter.charge("verification", max(1, len(expected), len(output)))
        if check is Check.EXACT:
            valid = output == expected
        elif check is Check.LENGTH:
            valid = len(output) == len(expected)
        elif check is Check.NORMALIZED:
            valid = all(s and s == s.strip().lower() for s in output)
        elif check is Check.UNIQUE:
            valid = len(output) == len(set(output))
        elif check is Check.ASCENDING:
            valid = output == tuple(sorted(output))
        elif check is Check.DESCENDING:
            valid = output == tuple(sorted(output, reverse=True))
        else:
            meter.charge("verification", max(1, len(values)))
            valid = sorted(output) == sorted(values)
        results.append(valid)
    return all(results)


# Separate from episodic benchmark inputs. These are fixed host-authored
# verifier challenges and acquisition checks, not the locked test stream.
_CHALLENGES = (("  A", "a", "", " B "), ("z", "A", "z"), ())
_DEV = (("  B ", "a", " B", "", "C"), ("x", "X", "  ", "y"))
_VALIDATION = ((" Z ", "", "a", "Z", " b "), ("99", "  01", "99"), ("", " "))


def verification_bank_inputs() -> frozenset[tuple[str, ...]]:
    return frozenset((*_CHALLENGES, *_DEV, *_VALIDATION))


def propose_verifier(goal: Goal) -> tuple[Check, ...]:
    """Trusted goal-directed verifier synthesis over a closed check DSL."""
    if type(goal) is not Goal:
        raise ValueError("Typed goal required")
    checks = [Check.EXACT, Check.LENGTH]
    if goal in (Goal.NORMALIZE, Goal.CANONICAL, Goal.CANONICAL_REVERSE, Goal.NORMALIZE_REVERSE):
        checks.append(Check.NORMALIZED)
    if goal in (Goal.UNIQUE_SORT, Goal.CANONICAL, Goal.CANONICAL_REVERSE, Goal.SORT_REVERSE):
        checks.append(Check.UNIQUE)
    if goal in (Goal.UNIQUE_SORT, Goal.CANONICAL):
        checks.append(Check.ASCENDING)
    if goal in (Goal.CANONICAL_REVERSE, Goal.SORT_REVERSE):
        checks.append(Check.DESCENDING)
    if goal is Goal.REVERSE:
        checks.append(Check.MULTISET)
    return tuple(checks)


def synthesize_verifier(goal: Goal, proposed: tuple[Check, ...], meter: Meter) -> VerifierPlan:
    """Compile a fixed verifier DSL and challenge it with independent mutants.

    A task/model may propose check names, never answer keys or executable
    code. Exact-reference is mandatory; the test bank is host authored.
    """
    plan = VerifierPlan(goal, proposed)
    for values in _CHALLENGES:
        meter.charge("verification", max(1, len(values)))
        expected = reference(goal, values)
        if not verify(plan, values, expected, meter):
            raise ValueError("Verifier rejected known-good output")
        mutants = {("MUTATION",), expected[:-1], tuple(reversed(expected)),
                   tuple(s.upper() for s in expected), values}
        for mutant in sorted(mutants - {expected}):
            if verify(plan, values, mutant, meter):
                raise ValueError("Verifier missed known-bad output")
    return plan


@dataclass(frozen=True)
class SkillCandidate:
    goal: Goal
    recipe: Recipe
    aliases: tuple[str, ...]
    schema: str = SCHEMA

    def __post_init__(self) -> None:
        if (self.schema != SCHEMA or type(self.goal) is not Goal or type(self.recipe) is not Recipe
                or type(self.aliases) is not tuple or not 1 <= len(self.aliases) <= 12
                or any(type(t) is not str or not re.fullmatch(r"[a-z0-9]{1,32}", t)
                       for t in self.aliases) or len(set(self.aliases)) != len(self.aliases)):
            raise ValueError("Invalid candidate metadata")

    @property
    def digest(self) -> str:
        return digest(asdict(self))


@dataclass(frozen=True)
class Audit:
    candidate_digest: str
    verifier_digest: str
    development: tuple[bool, ...]
    validation: tuple[bool, ...]

    @property
    def eligible(self) -> bool:
        return (len(self.development) == len(_DEV) and len(self.validation) == len(_VALIDATION)
                and all(v is True for v in (*self.development, *self.validation)))

    @property
    def digest(self) -> str:
        return digest(asdict(self))


def audit_candidate(candidate: SkillCandidate, meter: Meter) -> Audit:
    plan = synthesize_verifier(candidate.goal, propose_verifier(candidate.goal), meter)
    dev = tuple(verify(plan, v, execute_recipe(candidate.recipe, v, meter,
                                               category="admission"), meter) for v in _DEV)
    val = tuple(verify(plan, v, execute_recipe(candidate.recipe, v, meter,
                                               category="admission"), meter) for v in _VALIDATION)
    return Audit(candidate.digest, digest({"plan": asdict(plan), "challenges": _CHALLENGES,
                                           "development": _DEV, "validation": _VALIDATION}), dev, val)


@dataclass(frozen=True)
class ReviewApproval:
    """Declared fixture review, not reviewer identity authentication."""
    candidate_digest: str
    audit_digest: str
    reviewer_id: str

    def __post_init__(self) -> None:
        _digest(self.candidate_digest)
        _digest(self.audit_digest)
        _id(self.reviewer_id)


@dataclass(frozen=True)
class SkillRecord:
    candidate: SkillCandidate
    audit: Audit
    approval: ReviewApproval
    parent_library_digest: str

    @property
    def digest(self) -> str:
        return digest(asdict(self))


class VerifiedSkillLibrary:
    """In-process isolated research store. All additions undergo replay review."""
    def __init__(self) -> None:
        self._records: tuple[SkillRecord, ...] = ()
        self._sealed = False

    @property
    def records(self) -> tuple[SkillRecord, ...]:
        return self._records

    @property
    def digest(self) -> str:
        return digest([r.digest for r in self._records])

    @property
    def sealed(self) -> bool:
        return self._sealed

    def freeze(self) -> None:
        self._sealed = True

    def rollback(self, *, expected_current_digest: str, target_digest: str, meter: Meter) -> dict:
        """Explicit development-only rollback to a verified prefix."""
        _digest(expected_current_digest)
        _digest(target_digest)
        if self._sealed or self.digest != expected_current_digest:
            raise ValueError("Library sealed or stale current digest")
        for size in range(len(self._records) + 1):
            meter.charge("admission", 1)
            prefix = self._records[:size]
            if digest([r.digest for r in prefix]) == target_digest:
                removed = tuple(r.digest for r in self._records[size:])
                self._records = prefix
                return {"source_digest": expected_current_digest, "target_digest": target_digest,
                        "removed": removed, "execution_approved": False}
        raise ValueError("Target is not an ancestor snapshot")

    def admit(self, candidate: SkillCandidate, audit: Audit, approval: ReviewApproval,
              meter: Meter) -> SkillRecord:
        if self._sealed:
            raise ValueError("Locked evaluation library cannot mutate")
        if (type(candidate) is not SkillCandidate or type(audit) is not Audit
                or type(approval) is not ReviewApproval or not audit.eligible
                or approval.candidate_digest != candidate.digest
                or approval.audit_digest != audit.digest or audit.candidate_digest != candidate.digest):
            raise ValueError("Unbound or ineligible review")
        # No duplicates; no hidden admission/replay work.
        if len(self._records) >= 32 or any(r.candidate.digest == candidate.digest for r in self._records):
            raise ValueError("Library capacity or duplicate candidate")
        replay = audit_candidate(candidate, meter)
        if replay != audit or not replay.eligible:
            raise ValueError("Independent audit replay mismatch")
        meter.charge("admission", 1)
        record = SkillRecord(candidate, audit, approval, self.digest)
        self._records = (*self._records, record)
        return record


class Path(str, Enum):
    DIRECT = "A-direct-skill"
    COMPOSE = "B-compose"
    ROTOR = "C-discover"


@dataclass(frozen=True)
class Selection:
    path: Path
    recipe: Recipe | None
    skill_digests: tuple[str, ...] = ()


class G0CapabilitySelector:
    """Lexical ranking only within exact compatible goal/schema contracts."""
    @staticmethod
    def _find(goal: Goal, query: str, library: VerifiedSkillLibrary, meter: Meter) -> SkillRecord | None:
        terms = _terms(query)
        records = []
        for record in library.records:
            meter.charge("routing", 1)
            if record.candidate.goal is goal:
                aliases = set(record.candidate.aliases)
                overlap = len(terms & aliases)
                union = len(terms | aliases)
                # Hard goal compatibility is not inferred from fuzzy similarity.
                # Quantized cost-first ranking, then lexical overlap and digest.
                records.append((len(record.candidate.recipe.operations),
                                -(1000 * overlap // max(1, union)), record.digest, record))
        return min(records, key=lambda x: x[:3])[3] if records else None

    @classmethod
    def select(cls, task: Task, library: VerifiedSkillLibrary, meter: Meter,
               *, allow_compose: bool = True) -> Selection:
        if type(task) is not Task or type(library) is not VerifiedSkillLibrary:
            raise ValueError("Typed task and library required")
        meter.charge("routing", 1)
        direct = cls._find(task.goal, task.query, library, meter)
        if direct:
            return Selection(Path.DIRECT, direct.candidate.recipe, (direct.digest,))
        if allow_compose and task.goal in PARTS:
            records = tuple(cls._find(g, task.query, library, meter) for g in PARTS[task.goal])
            if all(r is not None for r in records):
                ops = tuple(op for r in records for op in r.candidate.recipe.operations)
                if len(ops) <= 6:
                    return Selection(Path.COMPOSE, Recipe(ops), tuple(r.digest for r in records))
        return Selection(Path.ROTOR, None)
