# M2 — Rotor Dynamics development report

**AGI-G0 / TRINOESIS-369 — By PromptWorks**

## Scope and implementation

Base: development branch commit `de002655d63af3c6dd7d941e9fa3407ecb430352`, local tree `652a00c45db297f42290ae74d3ff2f7c41bbeb79`. M0, M1, current runtime and permission/evidence contracts remain intact.

- `src/pwagig0/cognition/configuration.py`: immutable research configurations, typed declared assignment compatibility, policy, budgets, canonical serialization, hash lineage, existing pattern constraint, actual M1 candidate plan.
- `src/pwagig0/cognition/rotor_dynamics.py`: geometric, reassignment and recomposition candidate declarations, structural checks, rejection records, seed-ordered bounded batches, no-op/duplicate detection, no activation.
- Package exports; `tests/test_rotor_dynamics.py`: 18 additional verification tests.
- `examples/rotor-dynamics-demo.py`: deterministic offline fixture experiment.
- [Rotor Dynamics](ROTOR_DYNAMICS.md) specification and updated architecture/roadmap links.

## Local measurements

Python source execution using Python 3.12.16 and Node.js v24.24.0, no new dependencies.

| Verification | Baseline M1 | M2 |
|---|---:|---:|
| Unittest cases | 55/55 | 73/73 |
| Existing geometry + weighted matrix tests | Pass | Pass |
| Architecture diagnostic | Previously passed | Pass |
| Node bridge example | Previously passed | Pass |
| Existing offline synthetic transfer | Previously passed | Pass |

New tests validate reproducible immutable configurations, assignment/catalog collisions, exact 3/6/9 pattern and budget requirements, declared role scope, candidate lineage, all 48 symmetries against explicit compatible slots, neutral topology transforms, rejection of annotated links and out-of-scope edits, preservation of task routing, budget exhaustion, no-ops, stale requests, unknown refs, and deterministic bounded duplicate-filtered exploration.

### 48-transform compatibility experiment

Use the root axis graph (equal declared weights), one synthetic capability reference initially at A4, with only A4 or A1 declared compatible, explicit research role-change opt-in, fixed pattern route of three patterns, and task endpoints A4 to A1. This is a geometric/contract fixture, not a cognitive benchmark.

| Result | Independent proposals | Seeded batch (deduplicated) |
|---|---:|---:|
| Compatible candidate | 8 | 1 |
| Invalid configuration | 32 | 32 |
| No change | 8 | 8 |
| Duplicate | 0 | 7 |
| Total | 48 | 48 |

The eight compatible transformations map A4 to A1 and are equivalent configurations in this symmetric fixture. Eight leave the assignment and graph unchanged. The other 32 land outside its declared compatible positions. This measures structural filtering, not improvement in problem-solving. The source digest remains unchanged; every candidate has execution approval false.

The existing synthetic transfer demo still returns illustrative transfer validated, 36 host operations, nine compiler passes and nine factory stages. Those legacy fixture scores are not new M2 intelligence gains.

## Reproduction

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 examples/rotor-dynamics-demo.py
PYTHONPATH=src python3 -m pwagig0.cli doctor
PYTHONPATH=src node examples/node-bridge-demo.mjs
PYTHONPATH=src python3 -m pwagig0.cli demo-transfer --workspace ./demo-output/m2-fresh-run
```

Use a fresh offline transfer workspace on every run.

## Limitations and next milestone

M2 validates declared configuration structure and root-cube candidate planning; declared compatible slots are not authenticated provider/capability interfaces or tool grants. It does not use a foundation model, alter trained weights, move evidence across spatial edges, optimize utility, learn, select a winner, execute pattern handlers, or activate a configuration. The task trajectory is a candidate route, not a measured action sequence. GitHub CI is independent of local tests.

M3 should introduce a reproducible offline candidate evaluation harness under fixed budgets and explicit evidence rules, meaningful baseline selection, and independently scored task correctness. Effecto pairs, experimental Lazy Eight scheduling and utility evaluation belong to that controlled next milestone. M4 remains the proposed adaptive weight research milestone.
