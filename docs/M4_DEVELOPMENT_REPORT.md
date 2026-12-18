# M4 — Evidence-Driven Cognitive Plasticity development report

**AGI-G0 / TRINOESIS-369 — By PromptWorks**

Base: M3 development commit `13ace9d58a5d8f129f2b8d8b58f9f29f5c1e87fb`,
tree `9a30d0804e6609285ff2a4889d279b1cef21ba2d`. All 55 base files
were retrieved and blob-hash verified; the local tree matched GitHub.

## Implemented

- `cognition/plasticity.py`: development-only edge probes, integer
  bounded preference rule, immutable evidence-linked configuration
  and matrix revisions, strict group-aware comparisons, full trial
  and per-hop traces, review-only gate and explicit rejection reasons.
- `cognition/plasticity_fixture.py`: synthetic equal-cost identity
  transport benchmark where graph preferences actually affect output.
- Versioned research Talent Genome companion and exact graph-content
  restoration in a new rollback revision; legacy TalentGenome unchanged.
- 18 new tests covering the update formula, directional preference
  changes, snapshot preservation, declared scope, preflight budgets,
  no-op/aggregate rejection, malformed and failed probes, held-out
  isolation, deterministic evidence, paired seeds, routing results,
  genome lineage and rollback.
- [Cognitive Plasticity specification](COGNITIVE_PLASTICITY.md).

## Verification

Python 3.12.16; Node.js v24.24.0; no new dependencies.

| Verification | Result |
|---|---|
| M0–M3 tests | 93/93 |
| M4 tests | 18/18 |
| Total unittest cases | 111/111 |
| Architecture diagnostic | Pass |
| Node bridge example | Pass |
| Existing offline transfer smoke | Pass |

## Synthetic experiment (seed 369)

60 synthetic text records in 30 artificial group families; one fragile
and one stable record per group. 36 development, 12 validation and 12
test tasks. Each of five scoped edges is probed on all development tasks:
180 adapter calls, 360 counted field inspections. There are two repeats
per validation/test task for each of three arms.

Development observations: four edges 10000 bp (all probes correct),
one edge 5000 bp (half correct). All source weights 10000 bp.
At rate 5000 bp with step cap 2000 bp, the vulnerable edge's computed
update of -2500 bp is clamped to -2000 bp, yielding 8000 bp. The route
changes from (0,0,1) → (0,1,1) → G0 → (2,1,1) to
(0,0,1) → (1,0,1) → G0 → (2,1,1). The conventional control uses
5000 bp on that edge and chooses the same new route.

Both routes have three hops, raw planner cost 3, chosen planner score
30000 and ten enqueued states. Source digest and all 54 edge keys,
costs, relationships, pattern and capability-role contracts are retained.

| Held-out arm | Correct trials | Group-macro accuracy | Repeat consistency | Mean field inspections | Total work |
|---|---:|---:|---:|---:|---:|
| Unweighted incumbent | 12/24 | 50% | 100% | 6 | 144 |
| Bounded adaptive plasticity | 24/24 | 100% | 100% | 6 | 144 |
| Conventional empirical control | 24/24 | 100% | 100% | 6 | 144 |

Validation/test together used 432 hop calls; total including development
was 612 calls. Learning probe cost is reported separately and shared
with the empirical control, not charged to the static incumbent.
Paired gain vs incumbent +0.50 (descriptive percentile interval
[0.50, 0.50]); vs empirical control 0.00 (interval [0.00, 0.00]).
Both per-trial work ratios 1.0; no failed adapter calls. Intervals
are degenerate because every artificial group has the same outcome
pattern; this is neither uncertainty-free nor independent evidence.

**Review gate: not eligible.** Two reasons: only six test groups
versus the preregistered default threshold of 20, and no gain over
the conventional empirical control. The graph changes are real within
the synthetic planner, but the result does not demonstrate a superior
algorithm, general intelligence, successful transfer or actual token,
latency or monetary savings.

The research genome child records the rejected outcome at revision 2.
Rollback creates revision 3 with exactly the original graph content
and route; both original and candidate snapshots remain unchanged.
No approval or registry activation occurs.

## Reproduce

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 examples/cognitive-plasticity-demo.py --seed 369
PYTHONPATH=src python3 -m pwagig0.cli doctor
PYTHONPATH=src node examples/node-bridge-demo.mjs
PYTHONPATH=src python3 -m pwagig0.cli demo-transfer --workspace ./demo-output/m4-fresh-run
```

Use a new workspace for the existing transfer smoke. Use
`--code-ref "$(git rev-parse HEAD)" --report m4-evidence.json` for
a commit-pinned canonical evidence report. Evidence digests depend on
declared code reference and Python version.

Default fixture-version report SHA-256 (Python 3.12.16, seed 369):
`f8c23aba73e208d42a282296e0b8372a403b8dcab77bd31b87c06827fccca662`.
Development evidence SHA-256:
`2674754013740ad8b3511fb4920412b449327f4245f653bb9fa9903c90ba4826`.

## Next milestone

M5 should design a restricted provider interface and controlled
augmented-LLM comparisons, preserving host execution/permission
contracts. Compare a model alone, a conventional pipeline and the
TCNA research layer under identical provider limits, actual costs and
independently stewarded tasks. No production adaptive deployment
is justified by this fixture.
