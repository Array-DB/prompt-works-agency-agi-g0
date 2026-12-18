# M1 — Neural Capability Matrix v2 development report

**AGI-G0 / TRINOESIS-369 — By PromptWorks**

## Scope

Base: development branch commit `442ca24fba88695b39bc119c24fa4bcb24321cd7`, local tree `13625def6602a90c21325e7ccc9528e4972f2b48`. M0 and existing runtime preserved; new offline graph planner isolated.

Delivered:

- `src/pwagig0/cognition/weighted_matrix.py`: immutable typed spatial edges and descriptive relationships, bounded canonical snapshots, SHA-256 integrity, immutable candidate revision creation with stale-digest rejection, deterministic search requiring explicit constraints.
- `src/pwagig0/cognition/__init__.py`: public research API.
- `tests/test_weighted_matrix.py`: 18 additional tests, including all axis endpoint pairs, independently enumerated weighted walks under 450 combinations of endpoints, budgets and G0 requirements, and negative constraints/serialization tests.
- `examples/weighted-matrix-demo.py`: reproducible geometric comparison.
- `docs/NEURAL_CAPABILITY_MATRIX.md`: API and constraints; documentation links updated.

## Measurements

Python 3.12.16; Node.js v24.24.0. Used documented source execution mode `PYTHONPATH=src` without new dependencies.

| Local check | Baseline M0 | M1 |
|---|---:|---:|
| Unittest cases | 37/37 | 55/55 |
| Architecture diagnostic | Previously passed | Passed |
| Node bridge example | Previously passed | Passed |
| Existing synthetic transfer demo | Previously passed | Passed |

All 729 axis-only candidate route hop counts match the original G0 router under unit edge costs; route paths may differ because the new planner uses a deterministic tie-breaker. The existing router itself is not modified.

### Geometric comparison

With equal declared preferences, unit edge costs, all 27 positions, G0 required, six-hop/cost budgets and 50,000 state submissions per search, independently run all 729 ordered endpoint pairs (including self-pairs).

| Topology | Undirected links | Pairs planned | Mean hops | Max hops | Mean states enqueued |
|---|---:|---:|---:|---:|---:|
| Axis only | 54 | 729 | 4.0000 | 6 | 75.8999 |
| Axis + face diagonals | 126 | 729 | 2.5185 | 4 | 121.0274 |
| All local neighbors | 158 | 729 | 1.9259 | 2 | 111.1015 |

For the opposite corner example, axis routing takes six hops; with all diagonal links, two hops through G0. The mean hop count of all local links is 51.85% lower than the axis baseline, but state submissions increase. This is a finite geometry experiment, not evidence of faster computation, lower monetary cost, or better cognitive performance.

The weighted route fixture shows that declared preference changes a candidate choice; a separate raw-cost budget fixture verifies that a higher-scoring feasible path is retained if a lower-score path exceeds the budget. The independent brute-force oracle compares planner outputs over small weighted graphs with varying hop/cost limits and G0 requirements.

## Reproduce

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m pwagig0.cli doctor
PYTHONPATH=src node examples/node-bridge-demo.mjs
PYTHONPATH=src python3 examples/weighted-matrix-demo.py
PYTHONPATH=src python3 -m pwagig0.cli demo-transfer --workspace ./demo-output/m1-new-run
# Choose a fresh workspace for every demo run.
```

## Limitations and next milestone

Weights are declared, not learned. Cost units are abstract, not real provider usage. Node positions refer to the root cube, not fully bound executable capability schemas; M1 candidate plans are not authorized execution. Digests provide snapshot integrity and optimistic candidate revision tracking, not independent review or authentication. Descriptive links cannot route. The planner intentionally fails closed when any required scope/budget is unavailable. No runtime is overwritten and no autonomous candidate activation or deployment occurs. GitHub CI is separate from local tests.

M2: bounded Rotor configuration proposals using these immutable snapshots and M0 transforms, with explicit semantic compatibility and rejection records; compare before activation in later approved research. M3/M4 retain evaluation and evidence-driven adaptation as separate research tasks.
