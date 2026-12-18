# M3 — Evidence-driven evaluation development report

**AGI-G0 / TRINOESIS-369 — By PromptWorks**

Base: development branch M2 commit
`17412573f12ec595284185ad5feef02a20092c26`
(tree `afa700aa61300a8abe88457993d6349c93a59901`).

## Delivered

- Immutable group-aware text task datasets and evaluation policies.
- M2 proposal lineage reproduction and duplicate rejection.
- Preflight call/work ceilings, paired repeat seeds, development ranking,
  validation shortlist selection, and a final held-out comparison.
- Group-macro accuracy, task consistency, work proxy, paired-bootstrap
  intervals, full trial evidence, deterministic report digest and explicit
  review eligibility with retained failure reasons.
- Synthetic canonicalization corpus and strong direct baseline, with five
  M2 recomposition candidates and one static incumbent. No runtime edits.
- 20 additional tests (93 total). See [evaluation specification](EVIDENCE_EVALUATION.md).

## Local verification

Python 3.12.16; Node.js v24.24.0; no additional dependencies.

| Verification | Result |
|---|---|
| M0–M2 existing tests | 73/73 |
| M3 tests | 20/20 |
| Total unittest cases | 93/93 |
| Architecture diagnostic | Pass |
| Node bridge example | Pass |
| Existing offline transfer smoke | Pass |

New tests cover group and duplicate leakage, label-sensitive dataset
hashes, deterministic report reproduction, no test-set selection,
paired seeds, exact preflight call budgets, malformed/over-budget/failing
results, output inconsistency, review-only gate pass path, forged M2
proposal records, duplicate proposals, invalid policies, group weighting
and paired interval computation.

## Seed 369: synthetic held-out result

60 tasks in 30 artificial families (36 development tasks, 12 validation
tasks, 12 test tasks). Two repeats. Five recompositions, two controls,
two validation finalists. Exactly 672 adapter calls (504 development,
96 validation, 72 held-out). Selected route: planning → rag → reflection.
Strongest validation control: direct canonicalization.

| Test arm | Correct trials | Group-macro accuracy | Repeat consistency | Mean field inspections | Total work units |
|---|---:|---:|---:|---:|---:|
| Static incumbent | 0/24 | 0% | 100% | 9.5 | 228 |
| Selected Rotor recomposition | 24/24 | 100% | 100% | 10.5 | 252 |
| Conventional direct solution | 24/24 | 100% | 100% | 3.5 | 84 |

Paired gain vs static incumbent: +1.0, descriptive interval [1.0, 1.0];
work ratio 1.1053. Vs conventional: 0.0, interval [0.0, 0.0]; work ratio
3.0. No failed adapter trials. Those degenerate intervals reflect a
small highly repetitive synthetic fixture, not population certainty.

**Gate: not eligible.** Four retained reasons: insufficient test groups
(6 vs 20), no accuracy improvement against conventional, excessive
work vs conventional, excessive work vs static. The winner of the
candidate search is not a winner against the strongest baseline.
The static incumbent is intentionally poor; its improvement is not
evidence of superiority over ordinary software.

This negative result is the intended evidence-driven behavior.
It does not establish improved intelligence or neural weights, real
cost savings, transfer, or a new model capability. No execution
approval or automatic promotion.

## Reproduction

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 examples/evidence-evaluation-demo.py --seed 369
PYTHONPATH=src python3 -m pwagig0.cli doctor
PYTHONPATH=src node examples/node-bridge-demo.mjs
PYTHONPATH=src python3 -m pwagig0.cli demo-transfer --workspace ./demo-output/m3-fresh-run
```

Default fixture-version code ref report digest (Python 3.12.16,
seed 369):
`95ac3e141353ec134d7996c45f0dfec678ea336a1701a07c391a2fa1b84203d9`.
For a commit-pinned evidence artifact, specify actual commit with
`--code-ref` and an unused `--report` path. The digest includes the
code ref and Python version; those changes alter the digest.
Use a fresh offline transfer workspace on every run.

## Next steps

M4 should implement bounded evidence-linked graph weight proposals
without mutating the incumbent, begin with a fixture where graph weights
actually influence measured behavior and use a separate evaluation
dataset. A rejected or fixture-only score must not become production
evidence. M5 model integration, equal-budget search controls,
independent test stewardship, real costs and M6 target-domain transfer
remain future research.
