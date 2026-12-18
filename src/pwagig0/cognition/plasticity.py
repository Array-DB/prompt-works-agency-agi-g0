"""M4: bounded development-evidence graph preferences and offline review.

The adapter is an explicitly trusted synthetic identity-transport interface.
Neither graph revisions nor genome lineage are execution permissions.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
from fractions import Fraction
import json
import platform
from typing import Callable

from ..geometry import Position
from .configuration import CognitiveConfiguration, _canonical, _digest, _id, _point
from .evaluation import (
    AdapterResult, EvaluationDataset, EvaluationPolicy, EvaluationReport, Trial,
    _hash, paired_group_interval, summarize,
)
from .weighted_matrix import SCALE, SpatialEdge

EdgeKey = tuple[Position, Position]
# Undirected synthetic hop; no runtime handler, capability registry, or code loader.
TransportAdapter = Callable[[EdgeKey, tuple[str, ...], int, int], AdapterResult]


def _edge_payload(key: EdgeKey) -> list:
    return [p.address for p in key]


def _bounded_int(name: str, value: int, low: int, high: int) -> None:
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{name} must be in [{low}, {high}]")


@dataclass(frozen=True)
class PlasticityPolicy:
    allowed_edges: frozenset[EdgeKey]
    evaluation: EvaluationPolicy = field(default_factory=EvaluationPolicy)
    learning_rate_bp: int = 5000
    max_step_bp: int = 2000
    max_total_delta_bp: int = 8000
    min_development_groups: int = 3

    def __post_init__(self) -> None:
        if not isinstance(self.allowed_edges, frozenset) or not 1 <= len(self.allowed_edges) <= 16:
            raise ValueError("Explicit 1..16 immutable adaptive edge keys required")
        for key in self.allowed_edges:
            if not isinstance(key, tuple) or len(key) != 2:
                raise ValueError("Expected canonical edge key")
            _point(key[0])
            _point(key[1])
            if not key[0] < key[1]:
                raise ValueError("Expected canonical edge order")
        if not isinstance(self.evaluation, EvaluationPolicy):
            raise TypeError("Explicit EvaluationPolicy required")
        _bounded_int("learning_rate_bp", self.learning_rate_bp, 1, SCALE)
        _bounded_int("max_step_bp", self.max_step_bp, 1, SCALE)
        _bounded_int("max_total_delta_bp", self.max_total_delta_bp, 1, 16*SCALE)
        _bounded_int("min_development_groups", self.min_development_groups, 2, 2000)

    def payload(self) -> dict:
        return {"allowed_edges": [_edge_payload(k) for k in sorted(self.allowed_edges)],
                "evaluation": asdict(self.evaluation), "learning_rate_bp": self.learning_rate_bp,
                "max_step_bp": self.max_step_bp, "max_total_delta_bp": self.max_total_delta_bp,
                "min_development_groups": self.min_development_groups}


@dataclass(frozen=True)
class ProbeRecord:
    edge: EdgeKey
    task_id: str
    group: str
    seed: int
    output: tuple[str, ...] | None
    correct: bool
    charged_work_units: int
    failure: str | None

    def payload(self) -> dict:
        return {**asdict(self), "edge": _edge_payload(self.edge)}


@dataclass(frozen=True)
class WeightChange:
    edge: EdgeKey
    previous_bp: int
    observed_bp: int
    proposed_bp: int
    evidence_ref: str

    def __post_init__(self) -> None:
        if not isinstance(self.edge, tuple) or len(self.edge) != 2:
            raise ValueError("Expected edge key")
        _point(self.edge[0])
        _point(self.edge[1])
        if not self.edge[0] < self.edge[1]:
            raise ValueError("Expected canonical edge order")
        for field_name in ("previous_bp", "observed_bp", "proposed_bp"):
            _bounded_int(field_name, getattr(self, field_name), 0, SCALE)
        if (self.previous_bp == self.proposed_bp or not isinstance(self.evidence_ref, str)
                or not self.evidence_ref.startswith("research:m4:")):
            raise ValueError("Expected changed weight and research evidence")
        _digest(self.evidence_ref.removeprefix("research:m4:"))

    def payload(self) -> dict:
        return {**asdict(self), "edge": _edge_payload(self.edge)}


@dataclass(frozen=True)
class PlasticityProposal:
    source: CognitiveConfiguration
    candidate: CognitiveConfiguration | None
    policy: PlasticityPolicy
    development_digest: str
    evidence_digest: str
    changes: tuple[WeightChange, ...]
    status: str
    reason: str | None
    execution_approved: bool = field(default=False, init=False)

    def payload(self) -> dict:
        return {"schema": "tcna-plasticity-proposal-v1", "source_digest": self.source.digest,
                "candidate_digest": self.candidate.digest if self.candidate else None,
                "policy": self.policy.payload(),
                "development_digest": self.development_digest, "evidence_digest": self.evidence_digest,
                "changes": [c.payload() for c in self.changes], "status": self.status,
                "reason": self.reason, "research_only": True, "execution_approved": False}

    @property
    def digest(self) -> str:
        return _hash(self.payload())


@dataclass(frozen=True)
class PlasticityResult:
    proposal: PlasticityProposal
    report: EvaluationReport


def _check_scope(source: CognitiveConfiguration, policy: PlasticityPolicy) -> dict[EdgeKey, SpatialEdge]:
    routing = source.policy.routing
    edges = {e.key: e for e in source.matrix.spatial_edges}
    for key in policy.allowed_edges:
        edge = edges.get(key)
        if (edge is None or edge.kind not in routing.allowed_kinds
                or not set(key) <= routing.allowed_positions
                or (routing.allowed_edges is not None and key not in routing.allowed_edges)):
            raise ValueError("Adaptive edge outside incumbent planning scope")
    if not source.spatial_route.edges:
        raise ValueError("Identity-transport experiment requires a nonempty route")
    return edges


def _seed_for(seed: int, task_id: str, repeat: int, key: EdgeKey) -> int:
    return int(_hash([seed, task_id, repeat, _edge_payload(key)])[:16], 16)


def _call(adapter: TransportAdapter, edge: EdgeKey, inputs: tuple[str, ...],
          seed: int, allowance: int) -> AdapterResult:
    if allowance < 1:
        raise ValueError("Transport work allowance exhausted")
    result = adapter(edge, inputs, seed, allowance)
    if (not isinstance(result, AdapterResult) or result.work_units > allowance
            or len(_canonical(result.output)) > 4096):
        raise ValueError("Invalid or over-budget transport result")
    return result


def _group_success(records: tuple[ProbeRecord, ...]) -> int:
    groups: dict[str, list[bool]] = {}
    for record in records:
        groups.setdefault(record.group, []).append(record.correct)
    rate = sum((Fraction(sum(flags), len(flags)) for flags in groups.values()), Fraction()) / len(groups)
    return int(rate * SCALE)


def _bounded_delta(previous: int, target: int, policy: PlasticityPolicy) -> int:
    delta = int(Fraction((target-previous)*policy.learning_rate_bp, SCALE))
    return max(-policy.max_step_bp, min(policy.max_step_bp, delta))


def _weights(source: CognitiveConfiguration, values: dict[EdgeKey, int],
             refs: dict[EdgeKey, str]) -> CognitiveConfiguration:
    edges = tuple(replace(e, weight_bp=values[e.key],
                          evidence_refs=tuple(sorted(set(e.evidence_refs) | {refs[e.key]}))
                          if e.key in refs else e.evidence_refs)
                  if e.key in values and values[e.key] != e.weight_bp else e
                  for e in source.matrix.spatial_edges)
    if edges == source.matrix.spatial_edges:
        return source
    matrix = source.matrix.propose_revision(expected_digest=source.matrix.digest, spatial_edges=edges,
                                            relationships=source.matrix.relationships)
    return replace(source, matrix=matrix, revision=source.revision+1, parent_digest=source.digest)


def _verify_candidate(proposal: PlasticityProposal) -> None:
    """Reconstruct the only allowed graph edit and exact candidate lineage."""
    if (not isinstance(proposal, PlasticityProposal) or proposal.status != "candidate"
            or proposal.reason is not None or not isinstance(proposal.candidate, CognitiveConfiguration)
            or not isinstance(proposal.source, CognitiveConfiguration)
            or not isinstance(proposal.policy, PlasticityPolicy)
            or not isinstance(proposal.changes, tuple) or not proposal.changes
            or any(not isinstance(c, WeightChange) for c in proposal.changes)):
        raise ValueError("No compatible plasticity candidate")
    _digest(proposal.development_digest)
    _digest(proposal.evidence_digest)
    source = proposal.source
    changes = {c.edge: c for c in proposal.changes}
    if len(changes) != len(proposal.changes):
        raise ValueError("Duplicate weight changes")
    by_key = _check_scope(source, proposal.policy)
    if sum(abs(c.proposed_bp-c.previous_bp) for c in changes.values()) > proposal.policy.max_total_delta_bp:
        raise ValueError("Total delta budget exceeded")
    for key, c in changes.items():
        if (key not in proposal.policy.allowed_edges or by_key[key].weight_bp != c.previous_bp
                or c.proposed_bp-c.previous_bp != _bounded_delta(c.previous_bp, c.observed_bp, proposal.policy)
                or c.evidence_ref != "research:m4:" + _hash([proposal.evidence_digest, _edge_payload(key)])):
            raise ValueError("Invalid weight change or evidence linkage")
    expected = _weights(source, {k: c.proposed_bp for k, c in changes.items()},
                        {k: c.evidence_ref for k, c in changes.items()})
    if expected.digest != proposal.candidate.digest:
        raise ValueError("Candidate content or lineage mismatch")


class CognitivePlasticity:
    """One bounded development-only preference update; no autonomous loop."""

    @staticmethod
    def evaluate(source: CognitiveConfiguration, dataset: EvaluationDataset,
                 policy: PlasticityPolicy, adapter: TransportAdapter, *,
                 expected_digest: str, adapter_id: str, code_ref: str) -> PlasticityResult:
        if not isinstance(source, CognitiveConfiguration) or not isinstance(dataset, EvaluationDataset):
            raise TypeError("Immutable configuration and grouped dataset required")
        if not isinstance(policy, PlasticityPolicy) or not callable(adapter):
            raise TypeError("Explicit plasticity policy and trusted adapter required")
        _digest(expected_digest)
        _id(adapter_id)
        _id(code_ref)
        if expected_digest != source.digest:
            raise ValueError("Stale configuration digest")
        by_key = _check_scope(source, policy)
        ev = policy.evaluation
        all_rows = dataset.development + dataset.validation + dataset.test
        if any(r.inputs != r.expected or len(_canonical(r.inputs)) > 4096 for r in all_rows):
            raise ValueError("M4 probes require bounded identity-transport tasks with exact input answers")
        dev_groups = len({r.group for r in dataset.development})
        if dev_groups < policy.min_development_groups:
            raise ValueError("Insufficient development groups")
        probe_count = len(policy.allowed_edges) * len(dataset.development)
        # Three route arms, bounded by the existing M1 hop ceiling per trial.
        call_ceiling = probe_count + 3 * (len(dataset.validation) + len(dataset.test)) * ev.repeats * source.policy.routing.max_hops
        if call_ceiling > min(ev.max_calls, 10000):
            raise ValueError("Transport call budget exceeded before execution")
        if 2 * len({r.group for r in dataset.test}) * ev.bootstrap_samples > 5_000_000:
            raise ValueError("Bootstrap work limit exceeded before execution")

        plan = {"dataset_digest": dataset.digest, "source_digest": source.digest,
                "policy": policy.payload(), "adapter_id": adapter_id, "code_ref": code_ref,
                "max_planned_adapter_calls": call_ceiling}
        plan_digest = _hash(plan)
        development_digest = _hash([asdict(r) for r in dataset.development])
        probes: list[ProbeRecord] = []
        calls = 0
        # Probe each explicitly scoped *undirected* edge independently, with
        # original development input. Never infer edge credit from final output.
        for key in sorted(policy.allowed_edges):
            for row in dataset.development:
                seed = _seed_for(ev.seed, row.task_id, 0, key)
                output, failure, work = None, None, ev.max_work_units
                calls += 1
                try:
                    result = _call(adapter, key, row.inputs, seed, ev.max_work_units)
                    output, work = result.output, result.work_units
                except Exception as exc:
                    failure = type(exc).__name__
                probes.append(ProbeRecord(key, row.task_id, row.group, seed, output,
                                          failure is None and output == row.expected, work, failure))
        evidence = {"schema": "tcna-plasticity-development-v1", "source_digest": source.digest,
                    "development_digest": development_digest, "policy": policy.payload(),
                    "adapter_id": adapter_id, "code_ref": code_ref,
                    "probes": [p.payload() for p in probes]}
        evidence_digest = _hash(evidence)
        observed = {key: _group_success(tuple(p for p in probes if p.edge == key))
                    for key in sorted(policy.allowed_edges)}
        refs = {key: "research:m4:" + _hash([evidence_digest, _edge_payload(key)]) for key in observed}
        changes = []
        for key, target in observed.items():
            previous = by_key[key].weight_bp
            # Integer truncation toward zero, bounded trust-region step.
            delta = _bounded_delta(previous, target, policy)
            if delta:
                changes.append(WeightChange(key, previous, target, previous+delta, refs[key]))

        reason = None
        candidate = None
        if any(p.failure is not None for p in probes):
            reason = "development_probe_failure"
        elif not changes:
            reason = "no_weight_change"
        elif sum(abs(c.proposed_bp-c.previous_bp) for c in changes) > policy.max_total_delta_bp:
            reason = "total_delta_budget"
        else:
            try:
                candidate = _weights(source, {c.edge: c.proposed_bp for c in changes},
                                     {c.edge: c.evidence_ref for c in changes})
            except (ValueError, TypeError):
                reason = "candidate_revision_rejected"
        proposal = PlasticityProposal(source, candidate, policy, development_digest, evidence_digest,
                                      tuple(changes), "candidate" if candidate is not None else "rejected", reason)
        metrics, comparisons, trial_rows, routes, hop_trace = {}, {}, [], {}, []
        gate_reasons = []
        if candidate is None:
            gate_reasons.append(reason)
        else:
            _verify_candidate(proposal)
            # Conventional control: direct empirical edge weights, same probe
            # data, same topology/constraints/search. No extra probes. It is
            # research-only and not subject to the candidate trust-region.
            try:
                conventional = _weights(source, observed, {})
            except (ValueError, TypeError):
                conventional = None
                gate_reasons.append("conventional_control_unavailable")
            if conventional is not None:
                arms = (("incumbent", source), ("plasticity", candidate), ("empirical_control", conventional))
                routes = {name: {"configuration_digest": conf.digest,
                                 "matrix_digest": conf.matrix.digest,
                                 "nodes": [p.address for p in conf.spatial_route.nodes],
                                 "planner_score": conf.spatial_route.score,
                                 "planner_cost_units": conf.spatial_route.total_cost_units,
                                 "states_enqueued": conf.spatial_route.states_enqueued}
                          for name, conf in arms}
                # Freeze both before validation/test; no reweighting or selection.
                for split in ("validation", "test"):
                    metrics[split] = {}
                    for arm, conf in arms:
                        rows = []
                        for row in getattr(dataset, split):
                            for repeat in range(ev.repeats):
                                value, work, failure = row.inputs, 0, None
                                trial_seed = int(_hash([ev.seed, row.task_id, repeat])[:16], 16)
                                for edge in conf.spatial_route.edges:
                                    if work >= ev.max_work_units:
                                        failure = "WorkBudgetExceeded"
                                        break
                                    seed = _seed_for(ev.seed, row.task_id, repeat, edge.key)
                                    calls += 1
                                    try:
                                        result = _call(adapter, edge.key, value, seed, ev.max_work_units-work)
                                        value, work = result.output, work+result.work_units
                                        hop_trace.append({"split": split, "arm_id": arm, "task_id": row.task_id,
                                                          "repeat": repeat, "edge": _edge_payload(edge.key),
                                                          "seed": seed, "output": value,
                                                          "work_units": result.work_units, "failure": None})
                                    except Exception as exc:
                                        failure = type(exc).__name__
                                        hop_trace.append({"split": split, "arm_id": arm, "task_id": row.task_id,
                                                          "repeat": repeat, "edge": _edge_payload(edge.key),
                                                          "seed": seed, "output": None,
                                                          "work_units": None, "failure": failure})
                                        break
                                rows.append(Trial(split, arm, row.task_id, row.group, repeat, trial_seed,
                                                  value if failure is None else None,
                                                  failure is None and value == row.expected,
                                                  work if failure is None else ev.max_work_units, failure))
                        trial_rows.extend(rows)
                        metrics[split][arm] = summarize(tuple(rows))
                test = metrics["test"]["plasticity"]
                if test["groups"] < ev.min_test_groups:
                    gate_reasons.append("insufficient_test_groups")
                for name, group in metrics["test"].items():
                    if group["failures"] or group["reliability"] < ev.min_reliability:
                        gate_reasons.append("unreliable_or_failed:" + name)
                for name in ("incumbent", "empirical_control"):
                    baseline = metrics["test"][name]
                    comp = paired_group_interval(test, baseline, seed=ev.seed, samples=ev.bootstrap_samples)
                    comp["cost_ratio"] = test["mean_work_units"] / baseline["mean_work_units"]
                    comparisons[name] = comp
                    if comp["accuracy_gain"] < ev.min_accuracy_gain or comp["lower_95"] <= 0:
                        gate_reasons.append("accuracy_evidence:" + name)
                    if comp["cost_ratio"] > ev.max_cost_ratio:
                        gate_reasons.append("work_budget:" + name)

        report = EvaluationReport(_canonical({
            "schema": "tcna-plasticity-evaluation-v1", "plan": plan, "plan_digest": plan_digest,
            "environment": {"python": platform.python_version(), "implementation": platform.python_implementation()},
            "development_evidence": evidence, "evidence_digest": evidence_digest,
            "proposal": proposal.payload(), "proposal_digest": proposal.digest,
            "observed_bp": [{"edge": _edge_payload(k), "weight_bp": v} for k, v in observed.items()],
            "routes": routes, "metrics": metrics, "comparisons": comparisons,
            "trials": [asdict(t) for t in trial_rows], "hop_trace": hop_trace,
            "adapter_calls": calls, "probe_calls": len(probes),
            "probe_work_units": sum(p.charged_work_units for p in probes),
            "gate": "not_eligible" if gate_reasons else "review_eligible", "gate_reasons": gate_reasons,
            "execution_approved": False, "research_only": True, "transfer_evaluated": False,
            "model_training_performed": False,
            "cost_unit": "adapter-reported work units; failures charged full allowance",
        }))
        return PlasticityResult(proposal, report)


@dataclass(frozen=True)
class RollbackRecord:
    restored: CognitiveConfiguration
    source_digest: str
    reverted_proposal_digest: str
    execution_approved: bool = field(default=False, init=False)

    @property
    def digest(self) -> str:
        return _hash({"schema": "tcna-plasticity-rollback-v1", "restored_digest": self.restored.digest,
                      "source_digest": self.source_digest, "reverted_proposal_digest": self.reverted_proposal_digest,
                      "execution_approved": False})


def rollback_candidate(proposal: PlasticityProposal, *, expected_digest: str) -> RollbackRecord:
    """Create a new child revision restoring exact pre-proposal graph content."""
    _verify_candidate(proposal)
    _digest(expected_digest)
    current = proposal.candidate
    if current.digest != expected_digest:
        raise ValueError("Stale rollback digest")
    matrix = current.matrix.propose_revision(expected_digest=current.matrix.digest,
                                             spatial_edges=proposal.source.matrix.spatial_edges,
                                             relationships=proposal.source.matrix.relationships)
    restored = replace(current, matrix=matrix, revision=current.revision+1, parent_digest=current.digest)
    return RollbackRecord(restored, proposal.source.digest, proposal.digest)


@dataclass(frozen=True)
class ResearchTalentRevision:
    """Versioned companion to legacy TalentGenome; no registry mutation."""
    capability_ref: str
    revision: int
    parent_digest: str | None
    configuration_digest: str
    matrix_digest: str
    evidence_digest: str | None
    evaluation_digest: str | None
    status: str
    weight_changes: tuple[WeightChange, ...] = ()
    execution_approved: bool = field(default=False, init=False)

    def __post_init__(self) -> None:
        _id(self.capability_ref)
        _bounded_int("revision", self.revision, 1, 2**31-1)
        _digest(self.configuration_digest)
        _digest(self.matrix_digest)
        if not isinstance(self.weight_changes, tuple):
            raise ValueError("Weight changes must be immutable")
        if self.revision == 1:
            if (self.parent_digest is not None or self.evidence_digest is not None
                    or self.evaluation_digest is not None or self.status != "incumbent" or self.weight_changes):
                raise ValueError("Invalid initial research genome")
        else:
            for d in (self.parent_digest, self.evidence_digest, self.evaluation_digest):
                _digest(d)
            if (self.status not in {"not_eligible", "review_eligible"}
                    or not isinstance(self.weight_changes, tuple) or not self.weight_changes
                    or any(not isinstance(c, WeightChange) for c in self.weight_changes)):
                raise ValueError("Invalid proposed genome revision")

    @property
    def digest(self) -> str:
        return _hash(self.payload())

    def payload(self) -> dict:
        return {**asdict(self), "schema": "tcna-research-talent-revision-v1",
                "weight_changes": [c.payload() for c in self.weight_changes], "research_only": True}

    @classmethod
    def initial(cls, configuration: CognitiveConfiguration, capability_ref: str) -> ResearchTalentRevision:
        if not isinstance(configuration, CognitiveConfiguration):
            raise TypeError("Immutable configuration required")
        if capability_ref not in {a.capability_ref for a in configuration.assignments}:
            raise ValueError("Capability not assigned in configuration")
        return cls(capability_ref, 1, None, configuration.digest, configuration.matrix.digest,
                   None, None, "incumbent")

    def evolve(self, result: PlasticityResult) -> ResearchTalentRevision:
        if self.status == "not_eligible":
            raise ValueError("Rejected research record cannot be evolved")
        proposal = result.proposal
        _verify_candidate(proposal)
        payload = json.loads(result.report.to_json())
        if (self.configuration_digest != proposal.source.digest or self.matrix_digest != proposal.source.matrix.digest
                or self.capability_ref not in {a.capability_ref for a in proposal.candidate.assignments}
                or payload.get("schema") != "tcna-plasticity-evaluation-v1"
                or payload.get("proposal_digest") != proposal.digest
                or _hash(payload.get("proposal")) != proposal.digest
                or payload.get("evidence_digest") != proposal.evidence_digest
                or _hash(payload.get("development_evidence")) != proposal.evidence_digest
                or payload.get("research_only") is not True or payload.get("execution_approved") is not False
                or payload.get("gate") != ("not_eligible" if payload.get("gate_reasons") else "review_eligible")):
            raise ValueError("Research genome lineage or evidence mismatch")
        return ResearchTalentRevision(self.capability_ref, self.revision+1, self.digest,
                                      proposal.candidate.digest, proposal.candidate.matrix.digest,
                                      proposal.evidence_digest, result.report.digest,
                                      payload["gate"], proposal.changes)
