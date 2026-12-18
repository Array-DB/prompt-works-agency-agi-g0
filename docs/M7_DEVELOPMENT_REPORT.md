# M7 — Recursive Multimodal Cognitive Assemblies development report

**AGI-G0 / TRINOESIS-369 — By PromptWorks**

Base: M6 development commit `672de2a209a9e60b23e6212e69b9317e3d15ce71`,
tree `345c1b0f58509c98ecaca6d470f247b9d5e52c6f`. M6 CI succeeded;
the exact recovered baseline passed all 154 tests.

## Delivered

- `cognition/assemblies.py`: immutable typed text/raster/PCM data,
  canonical sparse subcube topology, fixed depth, selective expansion,
  bounded logical epoch plans, typed envelopes, one-use child barriers,
  canonical fusion, seed-reproducible delivery traces and resource preflight.
- `cognition/assembly_evaluation.py`: M3 group-separated task dataset,
  direct flat and shallow controls, fixed recursive arm, paired intervals,
  repeat reliability, explicit coordination cost and canonical evidence.
- `examples/recursive-assemblies-demo.py`: offline reproducible experiment
  with optional full trace output.
- [Assembly specification](RECURSIVE_MULTIMODAL_ASSEMBLIES.md).
- 27 additional tests, preserving the original 154.

## Local verification

Python 3.12.16; Node.js v24.24.0; no new dependencies.

| Verification | Result |
|---|---|
| Preserved M0–M6 tests | 154/154 |
| New M7 tests | 27/27 |
| Total unittest cases | 181/181 |
| Architecture diagnostic | Pass |
| Node bridge example (PYTHONPATH=src) | Pass |
| Existing offline transfer smoke | Pass |
| Provider calls / registry writes by M7 | 0 |

Tests cover all seven nonempty modality subsets, numeric boundaries,
invalid and noncanonical input, sparse coordinates, shape and digest
constraints, all six root delivery permutations, stale/future epochs,
foreign task/plan, unexpected/duplicate producers, wrong modality,
incomplete/sealed barriers, exact budget and independent limits, seeded
replay, all fixed-arm outputs, group separation, failed-trial charging,
call-budget preflight and reproducible evidence.

## Frozen synthetic comparison

Seed 369, 100 synthetic item groups, three tasks each, grouped 60/20/20.
No search or tuning. Three fixed arms, two repeats: 1,800 total trials.
Held-out test: 20 groups, 60 distinct tasks, 120 trials per arm.

| Held-out metric | Flat | Shallow | Recursive |
|---|---:|---:|---:|
| Correct trials | 120/120 | 120/120 | 120/120 |
| Group-macro accuracy | 100% | 100% | 100% |
| Repeat reliability | 100% | 100% | 100% |
| Failures | 0 | 0 | 0 |
| Mean input/fusion work units | 16 | 16 | 16 |
| Mean synchronization/coordination units | 0 | 6 | 12 |
| Mean total charged units | 16 | 22 | 28 |
| Mean active cube nodes | 0 | 3 | 5 |
| Mean expanded assemblies | 0 | 1 | 3 |
| Mean envelopes delivered | 0 | 2 | 4 |
| Total charged work units | 1,920 | 2,640 | 3,360 |

Paired group accuracy gain versus both controls: 0 percentage points;
descriptive 95% bootstrap interval [0, 0] (2,000 resamples).
Recursive work ratio 1.75 versus flat and approximately 1.273 versus
shallow. **Research promotion gate rejected**: neither positive supported
accuracy gain nor cost advantage. Repeat reliability is agreement of
outputs without failures, not robustness to real-world noise.

Dataset digest:
`8f315eb1b22cd38d6b366972510003b3efaeda0493e1319bc66c2d6b40b8f738`

Complete canonical report digest (demo default code ref `m7-fixture@1`,
Python 3.12.16):
`11a71ac3dab066577831820344d805621b96e953a07f7120e8698509342c8613`

Run from the root:

```sh
PYTHONPATH=src python examples/recursive-assemblies-demo.py --full --code-ref m7-fixture@1 > m7-evidence.json
```

## Interpretation and limitations

M7 establishes a bounded composition and synchronization contract: real
numeric raster and PCM values and text flow through a deterministic sparse
recursive assembly. The benchmark is intentionally small, synthetic and
rule-based. It demonstrates no superiority of recursion, LLM adaptation,
learned feature extraction, true concurrency, real cost reduction, transfer
of a multimodal learned capability, autonomous learning or general
intelligence. Hashes are not authentication. Proxy work is not wall time.
M0–M6 contracts and the production runtime are unchanged.

**Next: M8 independent research validation.** Freeze hypotheses and assess
realistic task suites, fair cost budgets, independent holdout, external
review and reproducibility. Retain null and negative outcomes.
