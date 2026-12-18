# M0 — Mathematical foundation development report

**AGI-G0 / TRINOESIS-369 — By PromptWorks**

## Scope and reproducibility

- Repository: Array-DB/prompt-works-agency-agi-g0.
- Upstream source snapshot: `eb8beb2d66c3006d7b6a345e40547e68d7b7b234`.
- Development branch: `develop/m0-mathematical-foundations`.
- The previously delivered local source package was unavailable when the workspace restarted for publication. The 28-file baseline was rebuilt through the GitHub connector, pinned to the above commit, and every Git blob hash matched. M0 code and tests were reconstructed from the reviewed implementation and rerun. The development roadmap and master prompt are compact reconstitutions of the earlier documents, not byte-identical copies.
- Python 3.12.16; Node.js v24.24.0. Tests used the documented PYTHONPATH=src method without installing dependencies. The repository's Python 3.11–3.13 and Node.js 22 CI matrix was not run locally.

## Delivered

- `src/pwagig0/transforms/symmetry.py`: immutable signed permutation matrix, determinant, application, inverse, composition, deterministic enumeration.
- `src/pwagig0/transforms/opposition.py`: G0 reflection, 13 unique opposing pairs, independent A1–A4 anchor namespace.
- `src/pwagig0/transforms/compatibility.py`: conservative role-preserving candidate mapping checks, explicitly without execution authority.
- `src/pwagig0/transforms/__init__.py`: public pure geometry exports.
- `tests/test_mathematical_foundations.py`: 14 new unit/property tests.
- Mathematical foundations, development plan, master prompt and this report in docs; conservative terminology and documentation links added to README and ARCHITECTURE.

Existing runtime code, canonical patterns, evidence, registry, approval checks, bridge, dependencies, original tests and design artwork are unchanged.

## Measured local results

| Check | Baseline | Updated |
|---|---:|---:|
| Python unittest test cases | 23/23 pass | 37/37 pass |
| Distinct cube coordinates | 27 | 27 |
| Architecture diagnostic | Pass in prior baseline run | Pass |
| Construct Cube inspection | Pass in prior baseline run | Pass |
| Node bridge example | Pass in prior baseline run | Pass |
| Offline transfer smoke test | Covered in baseline tests | Pass |

New exhaustive checks:

| Invariant | Checked result |
|---|---:|
| Central opposite pairs | 13 |
| Signed permutation symmetries | 48 |
| Proper rotations | 24 |
| Ordered symmetry compositions | 2,304 |
| Coordinate evaluations for composition semantics | 62,208 triples |
| Actual runtime endpoint pairs routed through G0 | 729 |
| Undirected local axis / face diagonal / body diagonal edges | 54 / 72 / 32 |

The existing synthetic transfer demo produced illustrative transfer validated, 36 host operations, nine compiler passes, nine factory stages, source demo baseline accuracy 2/3 for each baseline and candidate/target fixture accuracy 1.0. These tiny synthetic fixture results are not new M0 intelligence gains or independently verified real-world improvement.

Reproduce:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m pwagig0.cli doctor
PYTHONPATH=src python3 -m pwagig0.cli inspect-cube
PYTHONPATH=src node examples/node-bridge-demo.mjs
PYTHONPATH=src python3 -m pwagig0.cli demo-transfer --workspace ./demo-output/m0-fresh-run
# Choose a new demo workspace for subsequent runs.
```

## Limitations and next milestone

M0 establishes finite geometric correctness, not a learned cognitive graph or new system-level capability. The compatibility guard is conservative and pure: preserving coordinate roles does not confer actual execution permission. The existing router remains Manhattan-axis via G0; diagonal graph links and adaptive weights are not active. No foundation model, model API, training workload or independent cognitive benchmark was executed.

M1 should focus on a versioned typed weighted matrix in a restricted offline research harness, preserving all of the current routing, permission and evidence contracts. Do not treat M0 property tests as cognitive performance evidence.

This milestone is deliberately isolated from speculative behavioral changes. Publication is on a separate development branch for review only; merging and deployment require owner approval.
