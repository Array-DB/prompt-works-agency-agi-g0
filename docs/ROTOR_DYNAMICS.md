# Rotor Dynamics — Cognitive Configuration Composition Mechanism (M2)

**TRINOESIS-369 · AGI-G0 · By PromptWorks**

## Scope

M2 adds an isolated research proposal engine to the M0 geometry and M1 weighted candidate planner. It does not change the existing four-phase Rotor/Effecto runtime, Pattern Engine, model weights, graph registry, host grants, bridge, evidence rules or capability transfer. It does not evaluate cognitive task performance, activate a candidate or execute a tool.

## Configuration representation

A configuration is an immutable tuple of the M1 graph snapshot; one declared assignment per occupied slot, with explicit capability references; a distinct 3/6/9 canonical pattern route; fixed task endpoints; a declared research policy; revision and optional parent digest. The policy includes the M1 route constraints, a bounded catalog of references with explicitly compatible canonical positions, allowed canonical patterns, a cap on declared pattern operations (18–54), and an explicit opt-in to research-only coordinate role changes (default false).

The configuration validates assignments against the declared catalog, excludes collisions and duplicate refs, validates the pattern route with the existing Pattern Engine.compose (no handlers are executed), and obtains a candidate route from the M1 pure planner. Invalid or infeasible configurations cannot be constructed. Assignment compatibility is not a trusted registry lookup, production schema compatibility or host execution authorization.

The configuration exports canonical, deterministic JSON and its SHA-256 digest. The content digest excludes configuration revision lineage so no-ops and equivalent candidates in one batch can be distinguished. The embedded matrix retains its own version and parent digest. Serialization is provided for audit/reproduction; a configuration JSON importer and authenticated lineage persistence are not delivered in M2.

## The four phases

The engine records the existing phase names Discover, Contrast, Synthesize and Validate (or their prefix on rejection). These are structural proposal/check milestones, not model reasoning traces or independent scientific validation.

- Discover: accept an explicit immutable source, transform declaration and expected digest.
- Contrast: distinguish the requested geometric, reassignment or pattern operation.
- Synthesize: construct a new candidate with parent digest and incremented configuration revision.
- Validate: check declared slot compatibility, canonical pattern limits, planning constraints, route feasibility and no-op status.

A successful structural check yields **compatible_candidate**, never permission to execute, promote, or register anything. A rejected record contains a typed rejection code and no candidate.

## Transformation types

| Type | Operation | Limits |
|---|---|---|
| Geometric | Apply one M0 signed-permutation symmetry to spatial topology and occupied slots | No moving annotated or non-neutral edges; changed spatial links stay within declared scope, assignments remain compatible |
| Reassign | Move one already assigned capability reference to a compatible, unoccupied slot | No new reference, no implicit role change, no grant |
| Recompose | Propose a supplied ordered pattern tuple | Existing 3/6/9 contract, canonical IDs, policy allowlist and operation budget |

Geometry may be a proper rotation or an orientation-reversing symmetry; central opposition is represented by minus identity. Each type is a pure candidate change. Task source, target, policy, budget and unrelated references do not rotate. The strict role-preservation guard checks occupied positions by default; any role-changing research proposal requires both explicit opt-in and exact destination declaration in the reference contract.

Descriptive relationships remain attached to their original coordinates, not silently rewritten as new provenance. M2 does not move graph weights or evidence attached to a link onto a different pair: a relocation involving evidence references, nondefault preference or nonunit cost is rejected. Neutral topology edits may generate a new immutable M1 revision; affected links must lie within the declared position, kind and optional edge scope. Future M3/M4 experiments must independently evaluate and validate any proposed new weighted link. No graph mutation occurs when geometry changes only an assignment.

## Example: cross-axis 4 → 1 through G0

In the root structural plane, A4=(1,1,0) and A1=(1,0,1). The centered matrix M with rows (1,0,0), (0,0,1), (0,-1,0) maps A4 to A1.

```python
from pwagig0.cognition import (
    CapabilityAssignment, CapabilityContract, CognitiveConfiguration, ConfigurationPolicy,
    RotorDynamics, RotorTransform, RouteConstraints, SpatialKind, TransformKind,
    WeightedCapabilityMatrix,
)
from pwagig0.transforms import AXIAL_ANCHORS, CubeSymmetry

a4,a1 = AXIAL_ANCHORS["A4"],AXIAL_ANCHORS["A1"]
matrix = WeightedCapabilityMatrix.construct()
policy = ConfigurationPolicy(
    RouteConstraints(frozenset(matrix.nodes), frozenset({SpatialKind.AXIS}), 6, 6),
    (CapabilityContract("fixture@1", frozenset({a4,a1})),),
    frozenset({"planning","rag","reflection"}), 18,
    allow_role_change=True,
)
source = CognitiveConfiguration(
    matrix, (CapabilityAssignment("fixture@1",a4),),
    ("planning","rag","reflection"), a4, a1, policy,
)
turn = RotorTransform(TransformKind.GEOMETRIC,
                      symmetry=CubeSymmetry(((1,0,0),(0,0,1),(0,-1,0))))
record = RotorDynamics.propose(source,turn,expected_digest=source.digest,seed=369)
assert record.candidate.assignments[0].position == a1
assert record.candidate.spatial_route.through_g0
assert not record.execution_approved
assert source.assignments[0].position == a4
```

The proposed reassignment and M1 route are separate concepts: the route is the fixed task planning path; it is not a measured neural transfer or execution of the capability.

## Bounded batch exploration

`RotorDynamics.explore` requires a tuple of 1–64 explicit transforms, an unsigned 64-bit seed, source digest, and proposal limit 1–48. Seeded shuffling chooses the order; each attempted transform uses the same incumbent. There is no recursive or autonomous continuation or selection of a winner. M1 bounds per-candidate route search; the batch therefore bounds the number of such searches. Equivalent compatible candidates within the batch are explicitly rejected as duplicates and record the earlier candidate hash. No-op transformations, stale digests, out-of-scope edits, incompatible roles, annotated link relocations, unavailable routes and exhausted search budgets also fail closed. No candidate is automatically activated.

Reports serialize source digest, explicit transform, seed, observed phase prefix, candidate digest and content digest, candidate planning trajectory, status, rejection detail, duplicate reference when applicable, and a fixed false execution approval indicator.

## Reproduction

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 examples/rotor-dynamics-demo.py
```

The demonstration uses one synthetic reference with two declared compatible slots and an unchanged task route via G0. The independent enumeration checks 48 geometric transforms; batch exploration deduplicates results. Neither experiment measures cognition. For actual local outcomes see [M2 report](M2_DEVELOPMENT_REPORT.md).

M3 is the staged research evaluation mechanism: test explicit candidate composition against meaningful controlled baselines, with reproducible offline evidence and review gates.
