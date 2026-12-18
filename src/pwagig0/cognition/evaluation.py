"""M3 offline, group-separated evaluation of immutable M2 research proposals.

This module calls an explicitly trusted *research adapter*, not model-provided
code, capability handlers, or the runtime. It never grants execution authority.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import math
import platform
import random
from typing import Callable
import unicodedata

from .configuration import CognitiveConfiguration, _canonical, _id
from .rotor_dynamics import ProposalStatus, RotorDynamics, RotorProposal, _seed


def _hash(value: object) -> str:
    return sha256(_canonical(value).encode()).hexdigest()


def _strings(value: tuple[str, ...]) -> None:
    if (not isinstance(value, tuple) or len(value) > 128
            or any(not isinstance(s, str) or len(s) > 512 for s in value)):
        raise ValueError("Expected bounded immutable tuple of text fields")


@dataclass(frozen=True)
class EvaluationTask:
    task_id: str
    group: str
    inputs: tuple[str, ...]
    expected: tuple[str, ...]

    def __post_init__(self) -> None:
        _id(self.task_id)
        _id(self.group)
        _strings(self.inputs)
        _strings(self.expected)
        if not self.inputs:
            raise ValueError("Empty evaluation input")

    @property
    def fingerprint(self) -> str:
        # Conservative collision screen for this text-task family. Not a
        # universal near-duplicate detector; group provenance is caller-supplied.
        return _hash(sorted(unicodedata.normalize("NFC", s).strip().casefold() for s in self.inputs))


@dataclass(frozen=True)
class EvaluationDataset:
    development: tuple[EvaluationTask, ...]
    validation: tuple[EvaluationTask, ...]
    test: tuple[EvaluationTask, ...]

    def __post_init__(self) -> None:
        seen_ids, seen_inputs, groups, fingerprints = set(), set(), {}, {}
        total = 0
        for split in ("development", "validation", "test"):
            rows = getattr(self, split)
            if (not isinstance(rows, tuple) or not rows
                    or any(not isinstance(r, EvaluationTask) for r in rows)):
                raise ValueError("Three nonempty immutable task partitions required")
            total += len(rows)
            if total > 2000:
                raise ValueError("At most 2000 evaluation tasks")
            if len({r.group for r in rows}) < 2:
                raise ValueError("Each partition needs at least two groups")
            for row in rows:
                exact_input = _hash(row.inputs)
                if row.task_id in seen_ids or exact_input in seen_inputs:
                    raise ValueError("Duplicate task ID or exact input")
                seen_ids.add(row.task_id)
                seen_inputs.add(exact_input)
                if groups.setdefault(row.group, split) != split:
                    raise ValueError("Group leakage across partitions")
                if fingerprints.setdefault(row.fingerprint, row.group) != row.group:
                    raise ValueError("Normalized input collision across groups")
            object.__setattr__(self, split, tuple(sorted(rows, key=lambda r: r.task_id)))

    @classmethod
    def grouped(cls, rows: tuple[EvaluationTask, ...], *, seed: int) -> EvaluationDataset:
        """60/20/20 approximate GROUP split, independent of labels and row order."""
        _seed(seed)
        if (not isinstance(rows, tuple) or not 1 <= len(rows) <= 2000
                or any(not isinstance(r, EvaluationTask) for r in rows)):
            raise ValueError("Provide 1..2000 immutable tasks")
        groups = sorted({r.group for r in rows}, key=lambda g: (_hash([seed, g]), g))
        if len(groups) < 10:
            raise ValueError("At least ten groups required for a 60/20/20 split")
        fifth = len(groups) // 5
        partitions = (set(groups[:-2*fifth]), set(groups[-2*fifth:-fifth]), set(groups[-fifth:]))
        return cls(*(tuple(r for r in rows if r.group in p) for p in partitions))

    @property
    def digest(self) -> str:
        return _hash(asdict(self))


@dataclass(frozen=True)
class EvaluationArm:
    arm_id: str
    kind: str
    configuration: CognitiveConfiguration | None = None
    proposal: RotorProposal | None = None

    def __post_init__(self) -> None:
        _id(self.arm_id)
        if self.kind == "candidate":
            if (not isinstance(self.proposal, RotorProposal)
                    or self.proposal.status is not ProposalStatus.COMPATIBLE
                    or self.configuration != self.proposal.candidate):
                raise ValueError("Candidate arm requires a compatible M2 proposal")
        elif self.kind == "incumbent":
            if not isinstance(self.configuration, CognitiveConfiguration) or self.proposal is not None:
                raise ValueError("Incumbent arm requires its configuration only")
        elif self.kind == "conventional":
            if self.configuration is not None or self.proposal is not None:
                raise ValueError("Conventional control cannot contain a candidate")
        else:
            raise ValueError("Unknown evaluation arm kind")

    def payload(self) -> dict:
        return {"arm_id": self.arm_id, "kind": self.kind,
                "configuration_digest": self.configuration.digest if self.configuration else None,
                "proposal_digest": self.proposal.digest if self.proposal else None}


@dataclass(frozen=True)
class EvaluationPolicy:
    seed: int = 369
    repeats: int = 2
    shortlist: int = 2
    max_calls: int = 10000
    max_work_units: int = 4096
    min_test_groups: int = 20
    min_accuracy_gain: float = 0.05
    min_reliability: float = 1.0
    max_cost_ratio: float = 1.0
    bootstrap_samples: int = 2000

    def __post_init__(self) -> None:
        _seed(self.seed)
        for name, lo, hi in (("repeats", 2, 5), ("shortlist", 1, 8),
                             ("max_calls", 1, 100000), ("max_work_units", 1, 1000000),
                             ("min_test_groups", 2, 2000), ("bootstrap_samples", 100, 10000)):
            n = getattr(self, name)
            if type(n) is not int or not lo <= n <= hi:
                raise ValueError(f"{name} must be in [{lo}, {hi}]")
        for name, lo, hi in (("min_accuracy_gain", 0.0, 1.0),
                             ("min_reliability", 0.0, 1.0), ("max_cost_ratio", 0.0, 10.0)):
            n = getattr(self, name)
            if type(n) not in (int, float) or not math.isfinite(n) or not lo < n <= hi:
                raise ValueError(f"{name} must be in ({lo}, {hi}]")


@dataclass(frozen=True)
class AdapterResult:
    output: tuple[str, ...]
    work_units: int

    def __post_init__(self) -> None:
        _strings(self.output)
        if type(self.work_units) is not int or self.work_units < 1:
            raise ValueError("Report a positive work-unit count")


# Trusted adapter sees only arm, input, shared trial seed and work allowance.
# It must not access the dataset labels/partitions or call the production runtime.
ResearchAdapter = Callable[[EvaluationArm, tuple[str, ...], int, int], AdapterResult]


@dataclass(frozen=True)
class Trial:
    split: str
    arm_id: str
    task_id: str
    group: str
    repeat: int
    seed: int
    output: tuple[str, ...] | None
    correct: bool
    charged_work_units: int
    failure: str | None


def _mean(values) -> float:
    return math.fsum(values) / len(values)


def summarize(trials: tuple[Trial, ...]) -> dict:
    """Group-macro accuracy, task repeat consistency, failures and charged work."""
    if not trials or len({(t.split, t.arm_id) for t in trials}) != 1:
        raise ValueError("Summarize one nonempty arm/partition")
    by_group, by_task = {}, {}
    for trial in trials:
        by_group.setdefault(trial.group, []).append(trial)
        by_task.setdefault(trial.task_id, []).append(trial)
    group_scores = {g: _mean([float(t.correct) for t in ts]) for g, ts in sorted(by_group.items())}
    reliable = [all(t.failure is None for t in ts) and len({t.output for t in ts}) == 1
                for ts in by_task.values()]
    return {"groups": len(by_group), "tasks": len(by_task), "trials": len(trials),
            "correct_trials": sum(t.correct for t in trials),
            "accuracy": _mean(list(group_scores.values())),
            "task_accuracy": _mean([float(t.correct) for t in trials]),
            "reliability": _mean([float(x) for x in reliable]),
            "failures": sum(t.failure is not None for t in trials),
            "mean_work_units": _mean([t.charged_work_units for t in trials]),
            "total_work_units": sum(t.charged_work_units for t in trials),
            "group_accuracy": group_scores}


def paired_group_interval(candidate: dict, baseline: dict, *, seed: int, samples: int) -> dict:
    """Descriptive percentile bootstrap of paired group accuracy differences."""
    _seed(seed)
    if type(samples) is not int or not 100 <= samples <= 10000:
        raise ValueError("Bootstrap samples must be in [100, 10000]")
    a, b = candidate["group_accuracy"], baseline["group_accuracy"]
    if set(a) != set(b) or len(a) < 2:
        raise ValueError("Paired comparisons require identical groups")
    if any(type(x) not in (int, float) or not math.isfinite(x) or not 0 <= x <= 1
           for x in (*a.values(), *b.values())):
        raise ValueError("Group accuracies must be finite rates")
    if len(a) * samples > 5_000_000:
        raise ValueError("Paired bootstrap work limit exceeded")
    differences = [a[g] - b[g] for g in sorted(a)]
    rng = random.Random(seed)
    n = len(differences)
    draws = sorted(_mean([differences[rng.randrange(n)] for _ in range(n)]) for _ in range(samples))
    lower = draws[math.floor(0.025 * (samples - 1))]
    upper = draws[math.ceil(0.975 * (samples - 1))]
    return {"accuracy_gain": _mean(differences), "lower_95": lower, "upper_95": upper,
            "bootstrap_samples": samples, "paired_groups": n}


@dataclass(frozen=True)
class EvaluationReport:
    """Canonical JSON evidence snapshot; hash is integrity, not authentication."""
    canonical_json: str

    def to_json(self) -> str:
        return self.canonical_json

    @property
    def digest(self) -> str:
        return sha256(self.canonical_json.encode()).hexdigest()


class EvidenceDrivenEvaluator:
    """Finite dev/validation selection followed by one fixed held-out comparison."""

    @staticmethod
    def evaluate(dataset: EvaluationDataset, arms: tuple[EvaluationArm, ...],
                 policy: EvaluationPolicy, adapter: ResearchAdapter, *,
                 adapter_id: str, code_ref: str) -> EvaluationReport:
        if not isinstance(dataset, EvaluationDataset) or not isinstance(policy, EvaluationPolicy):
            raise TypeError("Explicit dataset and evaluation policy required")
        _id(adapter_id)
        _id(code_ref)
        if (not isinstance(arms, tuple) or not 3 <= len(arms) <= 16
                or any(not isinstance(a, EvaluationArm) for a in arms) or not callable(adapter)):
            raise ValueError("Provide 3..16 typed arms and trusted adapter")
        if len({a.arm_id for a in arms}) != len(arms):
            raise ValueError("Duplicate arm ID")
        arms = tuple(sorted(arms, key=lambda a: a.arm_id))
        incumbents = [a for a in arms if a.kind == "incumbent"]
        controls = tuple(a for a in arms if a.kind != "candidate")
        candidates = tuple(a for a in arms if a.kind == "candidate")
        if len(incumbents) != 1 or len(controls) < 2 or not candidates:
            raise ValueError("One incumbent, a conventional control and at least one candidate required")
        source = incumbents[0].configuration
        seen = {source.content_digest}
        for arm in candidates:
            proposal = arm.proposal
            if (proposal.source_digest != source.digest
                    or RotorDynamics.propose(source, proposal.transform, expected_digest=source.digest,
                                             seed=proposal.seed).digest != proposal.digest):
                raise ValueError("Candidate is not a reproducible proposal from this incumbent")
            if arm.configuration.content_digest in seen:
                raise ValueError("Duplicate candidate content")
            seen.add(arm.configuration.content_digest)
        shortlist_count = min(policy.shortlist, len(candidates))
        planned_calls = policy.repeats * (
            len(dataset.development) * len(arms)
            + len(dataset.validation) * (len(controls) + shortlist_count)
            + len(dataset.test) * (len(controls) + 1))
        if planned_calls > policy.max_calls:
            raise ValueError("Evaluation call budget exceeded before execution")
        if len({r.group for r in dataset.test}) * policy.bootstrap_samples * len(controls) > 5_000_000:
            raise ValueError("Total bootstrap work limit exceeded before execution")

        plan = {"dataset_digest": dataset.digest, "adapter_id": adapter_id, "code_ref": code_ref,
                "policy": asdict(policy), "arms": [a.payload() for a in arms],
                "source_digest": source.digest, "planned_calls": planned_calls}
        plan_digest = _hash(plan)
        trials, metrics = [], {}

        def run(split: str, selected: tuple[EvaluationArm, ...]) -> None:
            rows = getattr(dataset, split)
            metrics[split] = {}
            for arm in selected:
                results = []
                for row in rows:
                    for repeat in range(policy.repeats):
                        trial_seed = int(_hash([policy.seed, row.task_id, repeat])[:16], 16)
                        output, failure, work = None, None, policy.max_work_units
                        try:
                            result = adapter(arm, row.inputs, trial_seed, policy.max_work_units)
                            if not isinstance(result, AdapterResult):
                                raise TypeError("Invalid adapter result")
                            if result.work_units > policy.max_work_units:
                                raise ValueError("Work-unit budget exceeded")
                            output, work = result.output, result.work_units
                        except Exception as exc:
                            # Failures are retained and conservatively charged the full allowance;
                            # no retry, no fabricated answer, no sensitive exception messages.
                            failure = type(exc).__name__
                        results.append(Trial(split, arm.arm_id, row.task_id, row.group, repeat,
                                             trial_seed, output, failure is None and output == row.expected,
                                             work, failure))
                trials.extend(results)
                metrics[split][arm.arm_id] = summarize(tuple(results))

        def ranked(split: str, selected: tuple[EvaluationArm, ...]) -> tuple[EvaluationArm, ...]:
            def key(arm: EvaluationArm) -> tuple:
                m = metrics[split][arm.arm_id]
                return (-m["accuracy"], m["failures"], -m["reliability"], m["mean_work_units"], arm.arm_id)
            return tuple(sorted(selected, key=key))

        run("development", arms)
        shortlist = ranked("development", candidates)[:shortlist_count]
        run("validation", controls + shortlist)
        winner = ranked("validation", shortlist)[0]
        strongest = ranked("validation", controls)[0]
        # Fixed selection before any test adapter call. This run never tunes on test.
        run("test", controls + (winner,))
        candidate = metrics["test"][winner.arm_id]
        reasons = []
        if candidate["groups"] < policy.min_test_groups:
            reasons.append("insufficient_test_groups")
        if candidate["failures"]:
            reasons.append("candidate_failures")
        if candidate["reliability"] < policy.min_reliability:
            reasons.append("candidate_reliability")
        comparisons = {}
        for control in controls:
            baseline = metrics["test"][control.arm_id]
            comparison = paired_group_interval(candidate, baseline, seed=policy.seed,
                                               samples=policy.bootstrap_samples)
            comparison["cost_ratio"] = candidate["mean_work_units"] / baseline["mean_work_units"]
            comparisons[control.arm_id] = comparison
            if baseline["failures"]:
                reasons.append(f"baseline_failures:{control.arm_id}")
            if baseline["reliability"] < policy.min_reliability:
                reasons.append(f"baseline_reliability:{control.arm_id}")
            if comparison["accuracy_gain"] < policy.min_accuracy_gain or comparison["lower_95"] <= 0:
                reasons.append(f"accuracy_evidence:{control.arm_id}")
            if comparison["cost_ratio"] > policy.max_cost_ratio:
                reasons.append(f"work_budget:{control.arm_id}")
        return EvaluationReport(_canonical({
            "schema": "tcna-evaluation-v1", "plan": plan, "plan_digest": plan_digest,
            "environment": {"python": platform.python_version(), "implementation": platform.python_implementation()},
            "split_groups": {s: sorted({r.group for r in getattr(dataset, s)})
                             for s in ("development", "validation", "test")},
            "shortlist": [a.arm_id for a in shortlist], "selected_candidate": winner.arm_id,
            "validation_baseline": strongest.arm_id, "metrics": metrics,
            "comparisons": comparisons, "trials": [asdict(t) for t in trials],
            "actual_calls": len(trials), "gate": "review_eligible" if not reasons else "not_eligible",
            "gate_reasons": reasons, "execution_approved": False,
            "transfer_evaluated": False, "model_training_performed": False,
            "cost_unit": "adapter-reported work units; failures charged full allowance",
        }))
