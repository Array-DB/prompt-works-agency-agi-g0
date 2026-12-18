# M15 — Adaptive Capability Eligibility and Search Arbitration

**AGI-G0 / TRINOESIS-369 — By PromptWorks**

## 1. Scope

M15 is an isolated offline research selector over M14's typed skill
graphs. It does not replace the original G0 router, Rotor, runtime,
foundation weights, provider configuration, M9/M10 libraries or
production approval system. M11–M14 engines remain unchanged.
There is no live provider implementation in M15; existing explicit
opt-in contracts remain in place.

## 2. Structural fingerprints and selection

Extract a typed, demonstration-only structural fingerprint per task:
shape relation (same, expand, panel-like, crop, mixed), reduced
output/input ratios, nonzero input/output color counts, average
foreground density, bounded occupancy component count and horizontal/
vertical symmetry. A panel-like shape is a dimensional heuristic;
it is not proof of correct panel semantics.

A deterministic similarity score from 0 to 1000 weights:
- shape class (400);
- exact ratio-set overlap (100);
- input and output color-count proximity (100 each);
- density (80), component-count proximity (120);
- symmetry agreement (100).

Source graphs are ranked by this score and deterministic content
digest. The score is a structural retrieval heuristic, **not** a
probability of correctness, not a model weight and not sufficient
for runtime execution. Query inputs and labels are excluded from
fingerprint calculation and task-local selection.

## 3. Parameterized transfer

Exact static reuse replays the source graph and target demonstrations
without modification. Adaptive reuse first verifies source evidence,
then keeps all graph node connections, earlier nodes, rule family and
defined semantic invariants intact. It only changes a final node's
allowed parameters and/or final palette.

| Existing final skill | Allowed variation |
|---|---|
| M11 spatial | Same operations; fit output palette |
| M12 object | Same rule/post-operation; fit output palette |
| Scale | Same mode; derive constant or dimension/count-dependent factors |
| Panel | Same Boolean operation and mask setting; adapt axis/divider |
| Conditional | Same view/predicate kind; adapt numeric parameter |
| Shift | Same view, selector and absolute/relative mode; adapt displacement |
| Align | Same view, source/anchor selectors and placement; adapt gap |
| Ray | Same view/selector; adapt direction |
| Periodic | Same rule family; adapt periods |
| Binary join | Same operator; fit output palette |

For a composed graph, freeze and run the prefix on demonstrations,
then derive final-node variants from those intermediate grids and
target outputs. Reuse earlier typed validators and interpreters.
Rebind final palettes against exact target demonstrations, preserving
M13 token branch semantics. A graph with unchanged parameters is not
counted as adaptation. At most eight variants per source are tried.

Replay the entire adapted graph on every target demonstration and
create separate target talent evidence linked to the original source
digest. The source artifact is never rewritten. Replay verifies
examples, not universal claims; no automatic production skill
admission is implied.

## 4. Confidence calibration and negative evidence

Build a source bank from the three externally pinned M14 development
talents and the first 12 fresh M15 development tasks. Admit only exact
demonstration-replayed graphs, deduplicate by graph fingerprint,
cap at 16. The remaining 12 development tasks are reserved for
calibration, without their programs entering the bank.

For each source/target pair, exclude unchanged static-compatible
cases, try bounded parameter adaptation, and compare the fixed
prediction vector to the independent development query labels.
A complete sample records structural score, binary exact success
and target-task group; incomplete budget-exhausted probes are not
used for fitting. The threshold is chosen to maximize observed
accepted support subject to at least 80% empirical precision and
at least three distinct calibration task groups. No qualifying
threshold means reject all adaptations (sentinel 1001).
This small-sample selective rule is an empirical threshold, not a
guarantee that the same precision holds on new tasks.

A separately labeled **ungated reference** tests adaptation without
the empirical score threshold, strictly offline and with mandatory
source/target replay and the same bounds. It is not a deployable arm
and cannot confer admission. This ablation distinguishes a gate that
correctly abstains from a transfer mechanism that actually works
on the new distribution.

Negative memory is an episode-local bounded FIFO (128 entries) of
exact demonstration digest and hypothesis digest pairs. Record static
target mismatch after successful source replay, or rejected adapted
templates. Skip a repeated exact rejected hypothesis. Do not blacklist
by coarse similarity, bad source provenance, budget exhaustion or
gold query labels. New target demonstrations have a different digest.
Report counts, skips and the negative-memory digest. No persistent
cross-task suppression follows from local failures.

## 5. Evidence-driven arbitration and shared budget

The M15 static arm ranks and probes unchanged talents, then uses
M14 direct discovery. The adaptive arm has the same behavior plus
eligible parameter adaptation. Selective search adds a routing policy
fitted only on the 12 calibration tasks.

For each shape class, compare the unchanged M14 direct and composed
engines on calibration task labels. Choose composition only with at
least two examples, no direct-only losses, and either more exact
solves or equal positive solves with lower modeled work. Otherwise
default to direct. There is no inference-time access to the query
labels or any cross-task policy update.

Every episode has the same 320-candidate and 2,000,000-work ceiling
as M12–M14 (M11 retains its original 91 candidates). Transfer is
limited to 32 proposals and one quarter of work; fingerprinting,
source replay and target replay consume that budget. Fall back to
the selected unchanged M14 engine with the leftover candidates and
work. Replay-certify the resulting graph before query execution.
No physical timing or actual model cost claim follows from these
primitive counters. Different baseline engines meter different
primitives. Preparation costs are recorded separately and are not
included in warm locked comparisons.

## 6. Fresh evaluation

The pinned original ARC dataset is disjoint by path, task ID and raw
SHA-256 from M11–M14 after a documented raw-duplicate correction.
There are 24 development tasks split into acquisition/calibration,
and 36 locked tasks. Use identical input demonstrations across all
12 arms:

- M11 wide; M12 single/compose; M13 full/CEGIS.
- M14 direct/compose/reuse, with M14 reuse given the same frozen bank
  as M15 to avoid different source access.
- M15 ranked static, calibrated adaptation, selective arbitration
  and ungated offline reference.

Self-source reuse is excluded on descriptive development evaluation.
Measure exact task solves (all query pairs), pair solves, abstention,
execution failure, work, attempts, transferred/ adapted/composed
solves and paired outcomes. Gate portfolio only for a strict exact
gain over every prior arm. Gate adaptation only for verified adapted
solves without static-only losses and increased solves or equal
solves with less work. Gate arbitration only for no adaptive-only
losses and extra solves or equal positive solves with lower work.
The ungated reference cannot trigger promotion. Passing a gate
permits review only.

## 7. Reproduction

Run from the repository root with Python 3.11+:

```bash
PYTHONPATH=src python -m unittest discover -s tests -q
PYTHONPATH=src python examples/adaptive-eligibility-demo.py --report m15-evidence.json
```

See [development report](M15_DEVELOPMENT_REPORT.md), [pinned source
subset](../research/data/arc-agi-m15/README.md) and
[reference results](../research/results/m15-reference-summary.json).
