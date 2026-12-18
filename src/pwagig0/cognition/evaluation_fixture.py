"""Closed-world M3 example: canonicalize text records.

Pattern labels here stand for explicitly documented local fixture operations;
this is NOT production PatternEngine execution or an LLM benchmark.
"""
from __future__ import annotations

from itertools import permutations

from .configuration import (
    CapabilityAssignment, CapabilityContract, CognitiveConfiguration, ConfigurationPolicy,
)
from .evaluation import AdapterResult, EvaluationArm, EvaluationDataset, EvaluationTask
from .rotor_dynamics import ProposalStatus, RotorDynamics, RotorTransform, TransformKind
from .weighted_matrix import RouteConstraints, SpatialKind, WeightedCapabilityMatrix
from ..transforms import AXIAL_ANCHORS


def fixture_dataset(seed: int = 369) -> EvaluationDataset:
    """Thirty synthetic related groups, two explicitly labelled tasks each."""
    rows = []
    for i in range(30):
        key = f"record-{i:02d}"
        group = f"family-{i:02d}"
        rows.extend((
            EvaluationTask(f"{group}-a", group, (f" {key.upper()} ", key, f"z{i:02d}"),
                           (key, f"z{i:02d}")),
            EvaluationTask(f"{group}-b", group, (f" B{i:02d}", f"b{i:02d} ", key, ""),
                           (f"b{i:02d}", key)),
        ))
    return EvaluationDataset.grouped(tuple(rows), seed=seed)


def fixture_arms(seed: int = 369) -> tuple[EvaluationArm, ...]:
    matrix = WeightedCapabilityMatrix.construct()
    a4, a1 = AXIAL_ANCHORS["A4"], AXIAL_ANCHORS["A1"]
    patterns = ("reflection", "planning", "rag")
    policy = ConfigurationPolicy(
        routing=RouteConstraints(frozenset(matrix.nodes), frozenset({SpatialKind.AXIS}), 6, 6),
        contracts=(CapabilityContract("text-fixture@1", frozenset({a4})),),
        allowed_patterns=frozenset(patterns), max_pattern_operations=18,
    )
    source = CognitiveConfiguration(matrix, (CapabilityAssignment("text-fixture@1", a4),),
                                    patterns, a4, a1, policy)
    arms = [EvaluationArm("static-cube", "incumbent", source),
            EvaluationArm("direct-canonicalization", "conventional")]
    for order in permutations(sorted(patterns)):
        proposal = RotorDynamics.propose(
            source, RotorTransform(TransformKind.RECOMPOSE, pattern_route=order),
            expected_digest=source.digest, seed=seed,
        )
        if proposal.status is ProposalStatus.COMPATIBLE:
            arms.append(EvaluationArm("rotor-" + "-".join(order), "candidate", proposal.candidate, proposal))
    return tuple(arms)


def canonicalization_adapter(arm: EvaluationArm, inputs: tuple[str, ...],
                             seed: int, max_work: int) -> AdapterResult:
    """One bounded work unit per field inspection by each explicit pass.

    Sorting/hashing overhead and model costs are NOT captured by this proxy.
    No untrusted code, filesystem, network, or runtime handlers are invoked.
    """
    units = 0

    def charge(n: int) -> None:
        nonlocal units
        if units + n > max_work:
            raise ValueError("Fixture work allowance exhausted")
        units += n

    if arm.kind == "conventional":
        # Strong ordinary direct solution uses same primitives, fused into one pass.
        charge(len(inputs))
        normalized = {s.strip().casefold() for s in inputs}
        normalized.discard("")
        return AdapterResult(tuple(sorted(normalized)), units)
    values = inputs
    for pattern in arm.configuration.pattern_route:
        charge(len(values))
        if pattern == "planning":
            values = tuple(s.strip() for s in values)
        elif pattern == "rag":
            values = tuple(s.casefold() for s in values)
        elif pattern == "reflection":
            values = tuple(sorted({s for s in values if s}))
        else:
            raise ValueError("Pattern not implemented in the fixture")
    return AdapterResult(values, max(1, units))
