"""M6 governed, offline, data-only capability inheritance research.

Only three fixed local text operations are supported. No dynamic code, model
calls, registry writes, permission grants, or runtime activation.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from itertools import permutations
import json
import math
import platform
import unicodedata

from ..capabilities import REF
from ..patterns import PatternEngine
from .configuration import _canonical, _digest, _id
from .evaluation import (
    EvaluationPolicy, EvaluationReport, EvaluationTask, Trial, _hash, _strings,
    paired_group_interval, summarize,
)

_SCHEMA = "tcna-portable-research-capability-v1"
_INTERFACE = "active-records-to-canonical-identifiers-v1"
_MAX_ARTIFACT_CHARS = 1_000_000


class Primitive(str, Enum):
    SELECT_ACTIVE = "select_active"
    NORMALIZE = "normalize"
    UNIQUE_SORT = "unique_sort"


@dataclass(frozen=True)
class Recipe:
    operations: tuple[Primitive, ...]

    def __post_init__(self) -> None:
        if (not isinstance(self.operations, tuple) or len(self.operations) > len(Primitive)
                or any(not isinstance(p, Primitive) for p in self.operations)
                or len(set(self.operations)) != len(self.operations)):
            raise ValueError("Only a bounded unique sequence of fixed primitives is allowed")

    @property
    def digest(self) -> str:
        return _hash(self.payload())

    def payload(self) -> list[str]:
        return [p.value for p in self.operations]

    @property
    def full(self) -> bool:
        return set(self.operations) == set(Primitive)


DIRECT_RECIPE = Recipe((Primitive.SELECT_ACTIVE, Primitive.NORMALIZE, Primitive.UNIQUE_SORT))


@dataclass(frozen=True)
class PartitionStamp:
    dataset_id: str
    domain: str
    author: str
    reviewer: str
    dataset_digest: str
    task_ids: tuple[str, ...]
    groups: tuple[str, ...]
    exact_inputs: tuple[str, ...]
    normalized_inputs: tuple[str, ...]

    def __post_init__(self) -> None:
        for value in (self.dataset_id, self.domain, self.author, self.reviewer):
            _id(value)
        if self.author == self.reviewer:
            raise ValueError("Distinct declared author and reviewer required")
        _digest(self.dataset_digest)
        for name in ("task_ids", "groups", "exact_inputs", "normalized_inputs"):
            values = getattr(self, name)
            if (not isinstance(values, tuple) or not 1 <= len(values) <= 500
                    or any(not isinstance(v, str) for v in values)
                    or tuple(sorted(set(values))) != values):
                raise ValueError("Expected bounded canonical unique stamp fields")
            for value in values:
                (_digest if name.endswith("inputs") else _id)(value)
        if (len(self.groups) < 2 or len(self.exact_inputs) != len(self.task_ids)
                or len(self.groups) > len(self.task_ids) or len(self.normalized_inputs) > len(self.task_ids)):
            raise ValueError("Invalid partition stamp counts")


@dataclass(frozen=True)
class TaskPartition:
    dataset_id: str
    domain: str
    author: str
    reviewer: str
    rows: tuple[EvaluationTask, ...]

    def __post_init__(self) -> None:
        if (not isinstance(self.rows, tuple) or not 2 <= len(self.rows) <= 500
                or any(not isinstance(r, EvaluationTask) for r in self.rows)):
            raise ValueError("Provide 2..500 immutable tasks")
        seen_ids, seen_inputs, fingerprints = set(), set(), {}
        for row in self.rows:
            if len(_canonical(row.inputs).encode()) > 4096 or len(_canonical(row.expected).encode()) > 4096:
                raise ValueError("Task input or answer exceeds text budget")
            key = _hash(row.inputs)
            if row.task_id in seen_ids or key in seen_inputs:
                raise ValueError("Duplicate task ID or exact input")
            if fingerprints.setdefault(row.fingerprint, row.group) != row.group:
                raise ValueError("Normalized input collision across groups")
            seen_ids.add(row.task_id)
            seen_inputs.add(key)
        object.__setattr__(self, "rows", tuple(sorted(self.rows, key=lambda r: r.task_id)))
        # Validate declared identities, digest fields and group count.
        self.stamp

    @property
    def stamp(self) -> PartitionStamp:
        return PartitionStamp(self.dataset_id, self.domain, self.author, self.reviewer,
                              _hash(asdict(self)), tuple(sorted(r.task_id for r in self.rows)),
                              tuple(sorted({r.group for r in self.rows})),
                              tuple(sorted(_hash(r.inputs) for r in self.rows)),
                              tuple(sorted({r.fingerprint for r in self.rows})))


def _assert_disjoint(*stamps: PartitionStamp) -> None:
    for i, current in enumerate(stamps):
        for other in stamps[:i]:
            if current.dataset_id == other.dataset_id or current.dataset_digest == other.dataset_digest:
                raise ValueError("Dataset identity or content reused")
            if {current.author, current.reviewer} & {other.author, other.reviewer}:
                raise ValueError("Declared author/reviewer identities overlap")
            for field_name in ("task_ids", "groups", "exact_inputs", "normalized_inputs"):
                if set(getattr(current, field_name)) & set(getattr(other, field_name)):
                    raise ValueError("Partition leakage: " + field_name)


@dataclass(frozen=True)
class SourceCorpus:
    development: TaskPartition
    validation: TaskPartition

    def __post_init__(self) -> None:
        if (not isinstance(self.development, TaskPartition) or not isinstance(self.validation, TaskPartition)
                or self.development.domain != self.validation.domain):
            raise ValueError("Two source partitions in the same declared domain required")
        _assert_disjoint(self.development.stamp, self.validation.stamp)


@dataclass(frozen=True)
class InheritancePolicy:
    evaluation: EvaluationPolicy = field(default_factory=EvaluationPolicy)
    min_source_validation_groups: int = 6
    min_source_accuracy: float = 0.95
    min_target_accuracy: float = 0.95
    direct_accuracy_tolerance: float = 0.0

    def __post_init__(self) -> None:
        if not isinstance(self.evaluation, EvaluationPolicy):
            raise TypeError("Explicit evaluation policy required")
        if type(self.min_source_validation_groups) is not int or not 2 <= self.min_source_validation_groups <= 500:
            raise ValueError("Invalid source validation group threshold")
        for value in (self.min_source_accuracy, self.min_target_accuracy):
            if type(value) not in (int, float) or not math.isfinite(value) or not 0 < value <= 1:
                raise ValueError("Invalid accuracy threshold")
        tol = self.direct_accuracy_tolerance
        if type(tol) not in (float, int) or not math.isfinite(tol) or not 0 <= tol <= 0.1:
            raise ValueError("Invalid direct-control accuracy tolerance")

    @property
    def digest(self) -> str:
        return _hash(asdict(self))


def _primitive(op: Primitive, values: tuple[str, ...]) -> tuple[str, ...]:
    if op is Primitive.SELECT_ACTIVE:
        output = []
        for record in values:
            if record.count("|") == 1:
                status, identifier = record.split("|", 1)
                if status.strip().casefold() == "active":
                    output.append(identifier)
        return tuple(output)
    if op is Primitive.NORMALIZE:
        normalized = (unicodedata.normalize("NFC", value).strip().casefold() for value in values)
        return tuple(value for value in normalized if value)
    if op is Primitive.UNIQUE_SORT:
        return tuple(sorted(set(values)))
    raise ValueError("Unknown primitive")


class _Runner:
    """Bounded, local-only interpreter of declared enum operations."""
    def __init__(self, policy: InheritancePolicy):
        self.policy = policy.evaluation
        self.calls = 0
        self.trials: list[Trial] = []
        self.steps: list[dict] = []

    def run(self, partition: TaskPartition, split: str, arm: str, recipe: Recipe) -> dict:
        rows = []
        for task in partition.rows:
            for repeat in range(self.policy.repeats):
                seed = int(_hash([self.policy.seed, task.task_id, repeat])[:16], 16)
                work, value, failure = 0, task.inputs, None
                for index, op in enumerate(recipe.operations):
                    charge = max(1, len(value))
                    if (work + charge > self.policy.max_work_units
                            or self.calls >= min(self.policy.max_calls, 10000)):
                        failure = "work_or_call_budget"
                        break
                    self.calls += 1
                    try:
                        value = _primitive(op, value)
                        _strings(value)
                        if len(_canonical(value).encode()) > 4096:
                            raise ValueError("Output exceeds text budget")
                        work += charge
                        self.steps.append({"split": split, "arm_id": arm, "task_id": task.task_id,
                                           "repeat": repeat, "step": index+1, "primitive": op.value,
                                           "output": value, "work_units": charge, "failure": None})
                    except Exception as exc:
                        failure = type(exc).__name__
                        self.steps.append({"split": split, "arm_id": arm, "task_id": task.task_id,
                                           "repeat": repeat, "step": index+1, "primitive": op.value,
                                           "output": None, "work_units": None, "failure": failure})
                        break
                rows.append(Trial(split, arm, task.task_id, task.group, repeat, seed,
                                  value if failure is None else None, failure is None and value == task.expected,
                                  max(1, work) if failure is None else self.policy.max_work_units, failure))
        self.trials.extend(rows)
        return summarize(tuple(rows))

    def evidence(self) -> dict:
        return {"actual_primitive_calls": self.calls, "trials": [asdict(t) for t in self.trials],
                "step_trace": self.steps, "work_unit": "field visits per pass (minimum one); failures charged allowance"}


@dataclass(frozen=True)
class SourceDiscovery:
    capability_ref: str
    corpus: SourceCorpus
    policy: InheritancePolicy
    code_ref: str
    selected_recipe: Recipe
    report: EvaluationReport


def _select_recipe(recipes: tuple[Recipe, ...], dev: dict) -> Recipe:
    def rank(recipe: Recipe) -> tuple:
        m = dev[recipe.digest]
        return (-m["accuracy"], m["failures"], -m["reliability"], m["mean_work_units"], recipe.digest)
    return min(recipes, key=rank)


def _source_reasons(policy: InheritancePolicy, developed: dict, validated: dict, direct: dict) -> list[str]:
    reasons = []
    ev = policy.evaluation
    if validated["groups"] < policy.min_source_validation_groups:
        reasons.append("insufficient_source_validation_groups")
    for name, metrics in (("development_selected", developed), ("validation_selected", validated), ("validation_direct", direct)):
        if metrics["failures"] or metrics["reliability"] < ev.min_reliability or metrics["accuracy"] < policy.min_source_accuracy:
            reasons.append("source_quality:" + name)
    if (validated["accuracy"] < direct["accuracy"]-policy.direct_accuracy_tolerance
            or validated["mean_work_units"] > ev.max_cost_ratio*direct["mean_work_units"]):
        reasons.append("source_direct_comparison")
    return reasons


def discover_source(corpus: SourceCorpus, policy: InheritancePolicy, *,
                    capability_ref: str, code_ref: str) -> SourceDiscovery:
    """Search the six explicit permutations on source development only."""
    if not isinstance(corpus, SourceCorpus) or not isinstance(policy, InheritancePolicy):
        raise TypeError("Explicit source corpus and policy required")
    if not isinstance(capability_ref, str) or not REF.fullmatch(capability_ref):
        raise ValueError("Versioned capability reference required")
    _id(code_ref)
    recipes = tuple(Recipe(p) for p in permutations(tuple(Primitive)))
    ev = policy.evaluation
    planned = ev.repeats * (len(corpus.development.rows)*len(recipes)*3 + len(corpus.validation.rows)*2*3)
    if planned > min(ev.max_calls, 10000):
        raise ValueError("Source primitive call budget exceeded before execution")
    plan = {"capability_ref": capability_ref, "source_development": asdict(corpus.development.stamp),
            "source_validation": asdict(corpus.validation.stamp), "policy": asdict(policy),
            "code_ref": code_ref, "recipes": [r.payload() for r in recipes], "direct_recipe": DIRECT_RECIPE.payload(),
            "planned_primitive_calls": planned, "interface": _INTERFACE}
    runner = _Runner(policy)
    dev = {r.digest: runner.run(corpus.development, "source_development", r.digest, r) for r in recipes}
    winner = _select_recipe(recipes, dev)
    # No validation search, target data, or model-generated operation selection.
    validated = runner.run(corpus.validation, "source_validation", "selected", winner)
    direct = runner.run(corpus.validation, "source_validation", "direct", DIRECT_RECIPE)
    reasons = _source_reasons(policy, dev[winner.digest], validated, direct)
    report = EvaluationReport(_canonical({
        "schema": "tcna-source-discovery-v1", "plan": plan, "plan_digest": _hash(plan),
        "environment": {"python": platform.python_version(), "implementation": platform.python_implementation()},
        "selected_recipe": winner.payload(), "selected_recipe_digest": winner.digest,
        "metrics": {"source_development": dev, "source_validation": {"selected": validated, "direct": direct}},
        **runner.evidence(), "gate": "source_not_eligible" if reasons else "source_review_eligible",
        "gate_reasons": reasons, "research_only": True, "execution_approved": False,
    }))
    return SourceDiscovery(capability_ref, corpus, policy, code_ref, winner, report)


def _scope_digest(capability_ref: str, recipe_digest: str, compatible_roles: tuple[str, ...],
                  patterns: tuple[str, ...], source_code_ref: str) -> str:
    if (not isinstance(compatible_roles, tuple) or not 1 <= len(compatible_roles) <= 16
            or any(not isinstance(role, str) or not role.strip() or len(role) > 160 for role in compatible_roles)
            or len(set(compatible_roles)) != len(compatible_roles)):
        raise ValueError("Explicit immutable compatible roles required")
    if not isinstance(patterns, tuple) or len(patterns) != 3:
        raise ValueError("Explicit three-pattern metadata required")
    PatternEngine().compose(patterns)
    return _hash({"capability_ref": capability_ref, "recipe_digest": recipe_digest, "interface": _INTERFACE,
                  "compatible_roles": sorted(compatible_roles), "patterns": patterns, "source_code_ref": source_code_ref})


def source_review_scope(discovery: SourceDiscovery, *, compatible_roles: tuple[str, ...],
                        patterns: tuple[str, ...]) -> str:
    """Bind the host-reviewed role/interface/pattern contract, not just the recipe."""
    return _scope_digest(discovery.capability_ref, discovery.selected_recipe.digest,
                         compatible_roles, patterns, discovery.code_ref)


@dataclass(frozen=True)
class SourceReview:
    capability_ref: str
    recipe_digest: str
    evidence_digest: str
    contract_digest: str
    reviewed_by: str
    approved_for_research: bool

    def __post_init__(self) -> None:
        if not isinstance(self.capability_ref, str) or not REF.fullmatch(self.capability_ref):
            raise ValueError("Invalid reviewed capability ref")
        _digest(self.recipe_digest)
        _digest(self.evidence_digest)
        _digest(self.contract_digest)
        _id(self.reviewed_by)
        if type(self.approved_for_research) is not bool:
            raise ValueError("Explicit review decision required")


@dataclass(frozen=True)
class PortableResearchCapability:
    capability_ref: str
    recipe: Recipe
    compatible_roles: tuple[str, ...]
    patterns: tuple[str, ...]
    development: PartitionStamp
    validation: PartitionStamp
    review: SourceReview
    source_code_ref: str

    def __post_init__(self) -> None:
        if not isinstance(self.capability_ref, str) or not REF.fullmatch(self.capability_ref):
            raise ValueError("Invalid capability reference")
        if int(self.capability_ref.rsplit("@", 1)[1]) >= 999_999_999:
            raise ValueError("No version headroom for target lineage")
        if not isinstance(self.recipe, Recipe) or not self.recipe.full:
            raise ValueError("Portable artifact requires a complete enumerated recipe")
        if (not isinstance(self.compatible_roles, tuple) or not 1 <= len(self.compatible_roles) <= 16
                or any(not isinstance(role, str) for role in self.compatible_roles)
                or len(set(self.compatible_roles)) != len(self.compatible_roles)):
            raise ValueError("Explicit immutable compatible roles required")
        for role in self.compatible_roles:
            _id(role)
        object.__setattr__(self, "compatible_roles", tuple(sorted(self.compatible_roles)))
        if not isinstance(self.patterns, tuple) or len(self.patterns) != 3:
            raise ValueError("Explicit three-pattern metadata required")
        PatternEngine().compose(self.patterns)
        if (not isinstance(self.development, PartitionStamp) or not isinstance(self.validation, PartitionStamp)
                or self.development.domain != self.validation.domain):
            raise ValueError("Invalid source partition stamps")
        _assert_disjoint(self.development, self.validation)
        if (not isinstance(self.review, SourceReview) or not self.review.approved_for_research
                or self.review.capability_ref != self.capability_ref or self.review.recipe_digest != self.recipe.digest
                or self.review.contract_digest != _scope_digest(self.capability_ref, self.recipe.digest,
                                                               self.compatible_roles, self.patterns, self.source_code_ref)
                or self.review.reviewed_by in {self.development.author, self.development.reviewer,
                                                self.validation.author, self.validation.reviewer}):
            raise ValueError("Distinct affirmative source review bound to the recipe required")
        _id(self.source_code_ref)

    def payload(self) -> dict:
        return {"schema": _SCHEMA, "interface": _INTERFACE, "capability_ref": self.capability_ref,
                "recipe": self.recipe.payload(), "compatible_roles": self.compatible_roles, "patterns": self.patterns,
                "development": asdict(self.development), "validation": asdict(self.validation),
                "review": asdict(self.review), "source_code_ref": self.source_code_ref,
                "research_only": True, "execution_approved": False}

    def to_json(self) -> str:
        return _canonical(self.payload())

    @property
    def digest(self) -> str:
        return _hash(self.payload())

    @classmethod
    def from_json(cls, text: str, *, expected_digest: str) -> PortableResearchCapability:
        """Strict canonical data import; no code loading or runtime registration."""
        _digest(expected_digest)
        if not isinstance(text, str) or len(text) > _MAX_ARTIFACT_CHARS:
            raise ValueError("Capability artifact is not bounded JSON")
        def unique_keys(pairs):
            obj = {}
            for key, value in pairs:
                if key in obj:
                    raise ValueError("Duplicate JSON field")
                obj[key] = value
            return obj
        def stamp(value):
            if not isinstance(value, dict):
                raise ValueError("Malformed stamp")
            return PartitionStamp(**{k: tuple(v) if k in {"task_ids", "groups", "exact_inputs", "normalized_inputs"}
                                    and isinstance(v, list) else v for k,v in value.items()})
        try:
            p = json.loads(text, object_pairs_hook=unique_keys)
            if (not isinstance(p, dict) or set(p) != {"schema", "interface", "capability_ref", "recipe",
                "compatible_roles", "patterns", "development", "validation", "review", "source_code_ref",
                "research_only", "execution_approved"} or p["schema"] != _SCHEMA or p["interface"] != _INTERFACE
                    or p["research_only"] is not True or p["execution_approved"] is not False
                    or any(not isinstance(p[k], list) for k in ("recipe", "compatible_roles", "patterns"))):
                raise ValueError("Unsupported capability schema")
            artifact = cls(p["capability_ref"], Recipe(tuple(Primitive(v) for v in p["recipe"])),
                           tuple(p["compatible_roles"]), tuple(p["patterns"]), stamp(p["development"]),
                           stamp(p["validation"]), SourceReview(**p["review"]), p["source_code_ref"])
        except (TypeError, KeyError, RecursionError, OverflowError) as exc:
            raise ValueError("Malformed capability artifact") from exc
        if artifact.digest != expected_digest or artifact.to_json() != text:
            raise ValueError("Capability artifact digest or canonical encoding mismatch")
        return artifact


def freeze_source(discovery: SourceDiscovery, review: SourceReview, *,
                  compatible_roles: tuple[str, ...], patterns: tuple[str, ...]) -> PortableResearchCapability:
    """Replay the actual source experiment before creating a reviewed research artifact."""
    if not isinstance(discovery, SourceDiscovery) or not isinstance(review, SourceReview):
        raise TypeError("Source discovery and separate review required")
    if (not review.approved_for_research or review.capability_ref != discovery.capability_ref
            or review.recipe_digest != discovery.selected_recipe.digest or review.evidence_digest != discovery.report.digest):
        raise PermissionError("Source review must bind the exact discovery evidence and recipe")
    if json.loads(discovery.report.to_json()).get("gate") != "source_review_eligible":
        raise ValueError("Source experiment not eligible for research review")
    artifact = PortableResearchCapability(discovery.capability_ref, discovery.selected_recipe, compatible_roles, patterns,
                                          discovery.corpus.development.stamp, discovery.corpus.validation.stamp,
                                          review, discovery.code_ref)
    if len(artifact.to_json()) > _MAX_ARTIFACT_CHARS:
        raise ValueError("Capability artifact exceeds size bound")
    # Replay under the same independent call/work ceiling. No target data supplied.
    reproduced = discover_source(discovery.corpus, discovery.policy, capability_ref=discovery.capability_ref,
                                 code_ref=discovery.code_ref)
    if reproduced.report.digest != discovery.report.digest or reproduced.selected_recipe != discovery.selected_recipe:
        raise ValueError("Source evidence did not reproduce")
    return artifact


@dataclass(frozen=True)
class ResearchTargetHost:
    host_id: str
    domain: str
    role: str
    interface: str
    granted_primitives: frozenset[Primitive]
    prior_recipe: Recipe

    def __post_init__(self) -> None:
        for v in (self.host_id, self.domain, self.role, self.interface):
            _id(v)
        if (not isinstance(self.granted_primitives, frozenset) or not self.granted_primitives
                or any(not isinstance(p, Primitive) for p in self.granted_primitives)
                or not isinstance(self.prior_recipe, Recipe)
                or not set(self.prior_recipe.operations) <= self.granted_primitives):
            raise ValueError("Explicit grants covering existing recipe required")

    @property
    def digest(self) -> str:
        return _hash({"host_id": self.host_id, "domain": self.domain, "role": self.role,
                      "interface": self.interface, "granted_primitives": sorted(p.value for p in self.granted_primitives),
                      "prior_recipe": self.prior_recipe.payload()})


@dataclass(frozen=True)
class TargetApproval:
    artifact_digest: str
    host_digest: str
    target_dataset_digest: str
    policy_digest: str
    execution_code_ref: str
    approved_by: str
    approved_for_research: bool

    def __post_init__(self) -> None:
        for d in (self.artifact_digest, self.host_digest, self.target_dataset_digest, self.policy_digest):
            _digest(d)
        _id(self.execution_code_ref)
        _id(self.approved_by)
        if type(self.approved_for_research) is not bool:
            raise ValueError("Explicit target approval decision required")


@dataclass(frozen=True)
class ResearchInheritanceRevision:
    source_ref: str
    target_ref: str
    artifact_digest: str
    source_evidence_digest: str
    target_evidence_digest: str
    target_domain: str
    host_digest: str
    execution_approved: bool = field(default=False, init=False)
    status: str = field(default="research_transfer_observed", init=False)

    def __post_init__(self) -> None:
        if (not isinstance(self.source_ref, str) or not isinstance(self.target_ref, str)
                or not REF.fullmatch(self.source_ref) or not REF.fullmatch(self.target_ref)):
            raise ValueError("Invalid versioned lineage")
        prefix, version = self.source_ref.rsplit("@", 1)
        if self.target_ref != f"{prefix}@{int(version)+1}":
            raise ValueError("Target must be the next source version")
        for d in (self.artifact_digest, self.source_evidence_digest, self.target_evidence_digest, self.host_digest):
            _digest(d)
        _id(self.target_domain)

    @property
    def digest(self) -> str:
        return _hash(asdict(self))


@dataclass(frozen=True)
class InheritanceResult:
    report: EvaluationReport
    revision: ResearchInheritanceRevision | None


def _verify_source_evidence(artifact: PortableResearchCapability, source_report: EvaluationReport) -> None:
    if (not isinstance(source_report, EvaluationReport) or not isinstance(source_report.to_json(), str)
            or len(source_report.to_json()) > 64_000_000 or source_report.digest != artifact.review.evidence_digest):
        raise ValueError("Source evidence digest or size mismatch")
    d = json.loads(source_report.to_json())
    if not isinstance(d, dict) or _canonical(d) != source_report.to_json() or not isinstance(d.get("plan"), dict):
        raise ValueError("Source evidence must be canonical JSON with a plan")
    plan = d["plan"]
    if (d.get("schema") != "tcna-source-discovery-v1" or d.get("gate") != "source_review_eligible"
            or d.get("gate_reasons") != [] or d.get("plan_digest") != _hash(plan)
            or d.get("execution_approved") is not False or d.get("research_only") is not True
            or d.get("selected_recipe") != artifact.recipe.payload() or d.get("selected_recipe_digest") != artifact.recipe.digest
            or plan.get("capability_ref") != artifact.capability_ref or plan.get("interface") != _INTERFACE
            or plan.get("code_ref") != artifact.source_code_ref
            or _hash(plan.get("source_development")) != _hash(asdict(artifact.development))
            or _hash(plan.get("source_validation")) != _hash(asdict(artifact.validation))):
        raise ValueError("Source evidence does not match frozen reviewed recipe and partition stamps")
    # Cross-check imported summary against full source trial records. This is
    # integrity verification, not authentication or a substitute for source replay
    # with the original answer keys. It does reject self-inconsistent gate claims.
    try:
        raw_policy = plan["policy"]
        policy = InheritancePolicy(**{**raw_policy, "evaluation": EvaluationPolicy(**raw_policy["evaluation"])})
        ev = policy.evaluation
        recipes = tuple(Recipe(p) for p in permutations(tuple(Primitive)))
        expected_arms = {("source_development", r.digest): artifact.development for r in recipes}
        expected_arms.update({("source_validation", k): artifact.validation for k in ("selected", "direct")})
        planned = ev.repeats*(len(artifact.development.task_ids)*len(recipes)*3+len(artifact.validation.task_ids)*2*3)
        if (plan["recipes"] != [r.payload() for r in recipes] or plan["direct_recipe"] != DIRECT_RECIPE.payload()
                or plan["planned_primitive_calls"] != planned or planned > min(ev.max_calls, 10000)
                or type(d["actual_primitive_calls"]) is not int or not 0 <= d["actual_primitive_calls"] <= planned
                or len(d["step_trace"]) != d["actual_primitive_calls"]):
            raise ValueError("Source plan or call evidence mismatch")
        trial_count = sum(len(stamp.task_ids)*ev.repeats for stamp in expected_arms.values())
        if not isinstance(d["trials"], list) or len(d["trials"]) != trial_count:
            raise ValueError("Source trial count mismatch")
        records = {key: {} for key in expected_arms}
        group_by_task = {}
        for row in d["trials"]:
            t = Trial(**{**row, "output": tuple(row["output"]) if isinstance(row["output"], list) else row["output"]})
            key = t.split, t.arm_id
            stamp = expected_arms.get(key)
            if (stamp is None or t.task_id not in stamp.task_ids or t.group not in stamp.groups
                    or group_by_task.setdefault(t.task_id, t.group) != t.group
                    or type(t.repeat) is not int or not 0 <= t.repeat < ev.repeats
                    or type(t.seed) is not int or t.seed != int(_hash([ev.seed, t.task_id, t.repeat])[:16], 16)
                    or type(t.correct) is not bool or type(t.charged_work_units) is not int
                    or not 1 <= t.charged_work_units <= ev.max_work_units
                    or (t.task_id, t.repeat) in records[key]):
                raise ValueError("Invalid source trial identity or charge")
            if t.failure is None:
                _strings(t.output)
            elif not isinstance(t.failure, str) or t.output is not None or t.correct:
                raise ValueError("Invalid source failure record")
            records[key][t.task_id, t.repeat] = t
        measured = {"source_development": {}, "source_validation": {}}
        for (split, arm), rows in records.items():
            stamp = expected_arms[split, arm]
            if (len(rows) != len(stamp.task_ids)*ev.repeats
                    or {t.group for t in rows.values()} != set(stamp.groups)):
                raise ValueError("Incomplete source arm")
            measured[split][arm] = summarize(tuple(rows.values()))
        if _hash(measured) != _hash(d["metrics"]):
            raise ValueError("Source trial summaries mismatch")
        winner = _select_recipe(recipes, measured["source_development"])
        if (winner != artifact.recipe or _source_reasons(
                policy, measured["source_development"][winner.digest],
                measured["source_validation"]["selected"], measured["source_validation"]["direct"])):
            raise ValueError("Imported source evidence does not satisfy review gate")
    except (TypeError, KeyError, AttributeError, RecursionError, OverflowError) as exc:
        raise ValueError("Malformed source evidence") from exc


class CognitiveInheritance:
    @staticmethod
    def evaluate(artifact: PortableResearchCapability, source_report: EvaluationReport,
                 target: TaskPartition, host: ResearchTargetHost, approval: TargetApproval,
                 policy: InheritancePolicy, *, code_ref: str) -> InheritanceResult:
        """Compare pre/post/direct target arms; never mutate source or target host."""
        if (not isinstance(artifact, PortableResearchCapability) or not isinstance(target, TaskPartition)
                or not isinstance(host, ResearchTargetHost) or not isinstance(approval, TargetApproval)
                or not isinstance(policy, InheritancePolicy)):
            raise TypeError("Typed artifact, target, host, approval and policy required")
        _id(code_ref)
        _verify_source_evidence(artifact, source_report)
        if len(artifact.to_json()) > _MAX_ARTIFACT_CHARS:
            raise ValueError("Capability artifact exceeds size bound")
        if (not approval.approved_for_research or approval.approved_by != host.host_id
                or approval.artifact_digest != artifact.digest or approval.host_digest != host.digest
                or approval.target_dataset_digest != target.stamp.dataset_digest or approval.policy_digest != policy.digest
                or approval.execution_code_ref != code_ref):
            raise PermissionError("Exact explicit target research approval required")
        if host.domain != target.domain or host.domain == artifact.development.domain:
            raise ValueError("Distinct matching target domain required")
        if host.role not in artifact.compatible_roles or host.interface != _INTERFACE:
            raise PermissionError("Target role or interface incompatible")
        if not set(artifact.recipe.operations + DIRECT_RECIPE.operations) <= host.granted_primitives:
            raise PermissionError("Target host lacks required primitive grants")
        _assert_disjoint(artifact.development, artifact.validation, target.stamp)
        if ({target.author, target.reviewer, host.host_id} & {artifact.review.reviewed_by,
            artifact.development.author, artifact.development.reviewer, artifact.validation.author, artifact.validation.reviewer}
                or host.host_id in {target.author, target.reviewer}):
            raise ValueError("Distinct declared target host and reviewer identities required")
        ev = policy.evaluation
        arms = {"target_before": host.prior_recipe, "target_after": artifact.recipe, "direct_access": DIRECT_RECIPE}
        planned = len(target.rows)*ev.repeats*sum(len(r.operations) for r in arms.values())
        if planned > min(ev.max_calls, 10000):
            raise ValueError("Target primitive call budget exceeded before execution")
        if 2*len(target.stamp.groups)*ev.bootstrap_samples > 5_000_000:
            raise ValueError("Paired bootstrap bound exceeded")
        plan = {"artifact_digest": artifact.digest, "source_evidence_digest": source_report.digest,
                "target": asdict(target.stamp), "host_digest": host.digest, "host_domain": host.domain,
                "host_role": host.role, "granted_primitives": sorted(p.value for p in host.granted_primitives),
                "approval": asdict(approval), "policy": asdict(policy), "code_ref": code_ref,
                "arms": {name: r.payload() for name,r in arms.items()}, "planned_primitive_calls": planned}
        runner = _Runner(policy)
        metrics = {name: runner.run(target, "target", name, recipe) for name, recipe in arms.items()}
        after = metrics["target_after"]
        direct = metrics["direct_access"]
        comparisons = {}
        for name in ("target_before", "direct_access"):
            comp = paired_group_interval(after, metrics[name], seed=ev.seed, samples=ev.bootstrap_samples)
            comp["charged_work_ratio"] = after["mean_work_units"]/metrics[name]["mean_work_units"]
            comparisons[name] = comp
        reasons = []
        if after["groups"] < ev.min_test_groups:
            reasons.append("insufficient_target_groups")
        if host.prior_recipe == artifact.recipe:
            reasons.append("recipe_already_present")
        for name, m in metrics.items():
            if m["failures"] or m["reliability"] < ev.min_reliability:
                reasons.append("unreliable_or_failed:" + name)
        if after["accuracy"] < policy.min_target_accuracy or direct["accuracy"] < policy.min_target_accuracy:
            reasons.append("target_accuracy_threshold")
        before_comp, direct_comp = comparisons["target_before"], comparisons["direct_access"]
        if before_comp["accuracy_gain"] < ev.min_accuracy_gain or before_comp["lower_95"] <= 0:
            reasons.append("insufficient_acquisition_gain")
        if (direct_comp["accuracy_gain"] < -policy.direct_accuracy_tolerance
                or direct_comp["lower_95"] < -policy.direct_accuracy_tolerance):
            reasons.append("direct_access_accuracy_regression")
        if direct_comp["charged_work_ratio"] > ev.max_cost_ratio:
            reasons.append("direct_access_work_regression")
        status = "research_transfer_not_observed" if reasons else "research_transfer_observed"
        report = EvaluationReport(_canonical({
            "schema": "tcna-inheritance-evaluation-v1", "plan": plan, "plan_digest": _hash(plan),
            "environment": {"python": platform.python_version(), "implementation": platform.python_implementation()},
            "metrics": metrics, "comparisons": comparisons, **runner.evidence(),
            "gate": status, "gate_reasons": reasons, "research_only": True, "execution_approved": False,
            "production_eligible": False, "independence_verified": False, "model_training_performed": False,
        }))
        revision = None
        if not reasons:
            prefix, version = artifact.capability_ref.rsplit("@", 1)
            revision = ResearchInheritanceRevision(artifact.capability_ref, f"{prefix}@{int(version)+1}",
                                                   artifact.digest, source_report.digest, report.digest,
                                                   target.domain, host.digest)
        return InheritanceResult(report, revision)
