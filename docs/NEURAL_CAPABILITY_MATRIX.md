# Neural Capability Matrix v2 — M1

**TRINOESIS-369 · AGI-G0 · By PromptWorks**

## Scope and compatibility

M1 implements a new, isolated offline planning representation under `pwagig0.cognition.weighted_matrix`. The original `NeuralCapabilityMatrix` in `matrix.py` remains unchanged and is authoritative for the existing runtime. The Pattern Engine, compiler, registry, permission and evidence contracts and Node.js bridge are unchanged. M1 does not execute handlers, grant tools, train models, promote capabilities or activate configurations.

The root cube retains its 27 canonical typed coordinates (layer, stage, lane). Existing recursive addresses remain available elsewhere; M1 instantiates only the root cube. Assigning executable handler schemas to nodes or mapping compatible capabilities to recursive subcubes is future work.

## Spatial and descriptive edge types

| Link | Meaning | Undirected local count | Candidate routing? |
|---|---|---:|---|
| axis | A one-step difference along one axis | 54 | Yes, baseline |
| face_diagonal | A one-step difference along exactly two axes | 72 additional | Yes, explicit opt-in |
| body_diagonal | A one-step difference along three axes | 32 additional | Yes, explicit opt-in |
| opposition | Central reflection | — | No |
| dependency | Declared directed relationship | — | No |
| provenance | Declared directed relationship with evidence reference | — | No |
| inheritance | Declared directed relationship with evidence reference | — | No |

The spatial link validates its actual endpoint geometry, uses canonical endpoint ordering, and rejects duplicate links. Descriptive relationships are stored independently, have directional keys, and are never traversed by the planner. Evidence references are bounded identifiers, not independently verified evidence. Actual recursive parent/child links and capability compatibility stay with their respective future contracts.

### Weights and routing score

A spatial edge has `weight_bp` in integer basis points [0,10000], `cost_units` in positive integer units, and immutable declared evidence references. Weight=10000 indicates highest declared preference; 0 indicates lowest preference, **not** a disabled edge. Use planning scope/link selection to prohibit a link. Initial topology uses equal preference and unit cost. Nothing here learns model or graph weights.

The route objective is additive:

```text
edge score = 10000 * cost_units + (10000 - weight_bp)
route score = sum(edge score)
```

This combines declared cost and preference. A larger declared preference can change the selected route. This is a geometric research objective, not measured token, monetary, or runtime cost and not the full Cognitive Pipeline Profit objective proposed for M3. Scores and costs are integers for deterministic arithmetic.

## Immutable graph snapshots and revisions

Snapshots contain all 27 canonical positions, typed edges, directed descriptive relationships, an integer revision and a parent digest (absent only at initial revision). Canonical JSON uses sorted entries and keys; SHA-256 provides a reproducible snapshot fingerprint. Strict loading validates fields, coordinate types, geometry, bounded inputs, duplicate fields/edges, and optionally the expected digest. It does not authenticate the author, reviewer, evidence or parent record.

`propose_revision` requires the full new graph representation and an expected digest, rejects stale or unchanged updates, and creates a new immutable candidate with a parent hash. An application can retain prior snapshots for rollback/review. No active registry, learning loop, or automatic promotion is implemented.

## Candidate planning

The planner uses a bounded priority search with state (position, G0 encounter, hops, raw cost). Keeping raw cost in the state avoids discarding a budget-feasible alternative when a different route has a lower preference-adjusted score but exceeds remaining raw cost.

The result includes nodes, edges, snapshot hash, hop count, raw cost, accumulated preference penalty, score, search submissions and a fixed `execution_approved=False` field. The ordering is deterministic: score, raw cost, hops, then lexicographic path.

Explicit caller constraints require a nonempty immutable position allowlist, allowed spatial kinds, hop budget, raw cost budget and search work cap. An optional canonical edge allowlist can restrict the graph further. G0 is required by default; only the isolated planner can explicitly relax it for ablations. These constraints limit offline planning candidates and are not an execution or host authorization grant. Missing routes or exhausted search work return an explicit error, never a partial or executed route.

## Example

```python
from pwagig0.cognition import RouteConstraints, SpatialKind, WeightedCapabilityMatrix
from pwagig0.geometry import Position

graph = WeightedCapabilityMatrix.construct(face_diagonals=True, body_diagonals=True)
limits = RouteConstraints(
    allowed_positions=frozenset(graph.nodes),
    allowed_kinds=frozenset(SpatialKind),
    max_hops=2,
    max_cost_units=2,
)
route = graph.plan(Position(0, 0, 0), Position(2, 2, 2), limits)
assert [p.address for p in route.nodes] == [(0, 0, 0), (1, 1, 1), (2, 2, 2)]
assert route.hops == 2 and route.through_g0
assert not route.execution_approved
assert WeightedCapabilityMatrix.from_json(
    graph.to_json(), expected_digest=graph.digest
) == graph
```

With only axis links, the same opposite corners require six hops through G0. Diagonal candidate selection is experimental and means no actual cross-role execution.

## Reproduction and limits

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 examples/weighted-matrix-demo.py
```

The example exhaustively compares all 729 endpoint pairs with unit edge costs and equal declared preferences. More edges shorten geometric paths but can increase planner search work. See the [M1 report](M1_DEVELOPMENT_REPORT.md). No foundation model, learned weight update, external API, independent cognitive test or provider benchmark is used. M2 should propose compatible configurations over these immutable snapshots without activating candidates.
