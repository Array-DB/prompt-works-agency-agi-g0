# M11 — Bounded cross-domain discovery and external evaluation

**AGI-G0 / TRINOESIS-369 — By PromptWorks**

## Research question

Can a verified source capability guide configuration discovery in a distinct
typed domain, without increasing the candidate space, using held-out labels
as feedback, or granting execution privileges?

This experiment lifts a sequence-reversal skill from M9 into operations on
two-dimensional integer grids. It is intentionally narrow. It is neither
a general ARC solver nor a general-purpose learning agent.

## Source discovery and typed transfer

1. Search the six M9 allowed one-operation string recipes against three
   explicitly specified local sequence demonstrations for the typed reversal
   contract. The first matching candidate is audited using M9's existing
   verifier challenges and development/validation banks.
2. Admit it under local fixture review, freeze the library and publish an
   M10 immutable SHA-256 snapshot. Replay its audit and lineage when loading.
3. Lift the exact reversal recipe along horizontal and vertical grid lanes.
   Two non-square, locally specified target challenge grids have explicit
   output labels for both axis operations. Check both the lifted source
   execution and the native bounded grid operation against those labels.
4. Bind the target mapping and challenge evidence to the exact source
   snapshot and record digest. Use the proof only to **prioritize search
   candidates**, not to expand the set or bypass verification.

No general semantic transfer is inferred from geometry alone. The fixture
review is not an authenticated principal; the source contract is known
rather than inferred from unstructured instructions.

## Target discovery and verification

Grid values are integer colors 0–9, immutable rectangular arrays, each
dimension at most 30. A plan contains zero to two operations from nine:

| Operation | Meaning |
|---|---|
| flip-x | Reverse horizontal lanes |
| flip-y | Reverse vertical lanes |
| transpose | Exchange axes |
| crop-nonzero | Crop to the nonzero bounding rectangle |
| repeat-x / repeat-y | Repeat the whole grid along an axis |
| stretch-x / stretch-y | Duplicate each pixel or row along an axis |
| nonzero-mask | Pointwise map nonzero colors to 1 |

Every structural candidate can fit one consistent pointwise palette mapping
using all demonstration pairs. Conflicting color mappings, shape mismatches,
empty crops, excessive dimensions and unknown colors under a nonidentity
learned palette are rejected. No arbitrary Python program generation or
external tool execution is permitted.

The common space is 1 + 9 + 9² = 91 structural plans. Palette fitting is a
deterministic constrained subproblem, not an unrestricted program search.
The search API only accepts a typed `TrainingView` containing original train
pairs and test inputs. A candidate must reproduce every demonstration's
external output before it may be evaluated on test inputs. The held-out
outputs are held separately by the scorer, and no search state or priors
change after scoring. Failure to find a train-consistent plan is abstention,
not a correct answer or implicit fallback.

## External benchmark and controls

The fixed subset comes from François Chollet's original ARC-AGI dataset,
commit `399030444e0ab0cc8b4e199870fb20b863846f34` under Apache-2.0. See
[the original repository](https://github.com/fchollet/ARC-AGI) and
[local source provenance/license](../research/data/arc-agi-m11/README.md).
The first 12 training filenames and first 36 evaluation filenames were
selected lexicographically from their 400-file directories before task
labels were inspected. No tasks are dropped or replaced after results.
The manifest pins original raw bytes, Git blob IDs and SHA-256 hashes.
Original evaluation outputs are public; no secret evaluation or competition
score is claimed. The optional task name metadata is ignored.

| Arm | Candidate ordering | Maximum candidates/task |
|---|---|---:|
| Direct palette | Identity structure plus fitted color mapping | 1 |
| Cold | Length then lexicographic operation sequence | 48 |
| Random | Length then seeded SHA-256 order, seed 369 | 48 |
| Transfer | Length, most transferred axis operations, then lexicographic | 48 |
| Wide exhaustive control | Cold ordering through the entire 91-plan space | 91 |

All arms stop at the first demonstration-consistent plan; the wide control
is not an oracle over alternate test outputs. The shared per-task work
ceiling is 2,000,000 modeled grid cell visits/writes, including rejected
candidate work and held-out execution. Source discovery/audit work and
compatibility work are reported separately and are not directly comparable
with grid cell counts. Snapshot serialization/replay, Python control flow
and actual elapsed time are not included. No model, network, money or token
cost is measured.

Score a task correct only if every original test output is reconstructed
exactly. Count abstentions as unsolved; report candidate attempts, train
fit, work, per-test correctness, task accuracy and paired transfer comparison.
An explicit research rejection gate refuses a candidate with zero external
solves, worse accuracy than an equal-ceiling baseline, or no decisive
advantage over both equal-ceiling baselines. Even passing evidence means
review only, never production activation or architecture superiority.

## Reproduction

Run offline:

```sh
PYTHONPATH=src python examples/cross-domain-discovery-demo.py \
  --snapshot-dir ./m11-skills --report ./m11-evidence.json
```

Replay the exact source artifact in a fresh process:

```sh
PYTHONPATH=src python examples/cross-domain-discovery-demo.py \
  --snapshot-dir ./m11-skills \
  --source-pin 1ca4a09a4ca0a1c1e926d33ad4d3af62a232ffb17beb383ae0810a710c7e53ab \
  --report ./m11-evidence-replay.json
```

M11 is entirely offline and does not create a new live provider interface.
Earlier opt-in-only M5/M9/M10 provider contracts remain unchanged.

## Boundary

The separate local axis probe illustrates the effect of the source prior
on an intentionally supported transform. It is not part of the ARC score
and was added after the initial zero-solve external result. See the M11
report for the actual negative external result and limitations. No held-out
ARC failure may be retroactively erased by modifying the task list or
candidate space.
