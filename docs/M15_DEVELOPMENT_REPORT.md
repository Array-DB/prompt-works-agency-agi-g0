# M15 — Adaptive Capability Eligibility, Parameterized Transfer and Search Arbitration

**AGI-G0 / TRINOESIS-369 — By PromptWorks**

## Baseline and deliverables

M14 draft PR #10 remained open, with passing push CI; the verified M14
development commit `8f7c7400862b714d3a77c7b33300b0d3c33e6633` had
tree `3f9fbeb41df4c2825a932438fff49ab7585a79b2`. Main remained at
M13 merge commit `a918d47e2bbab05c028a9ba6cc4161ca54476f3a`.
M15 is built on a separate stacked branch from M14, leaving PR #10
and main unchanged. All 297 previous tests passed before coding;
M15 acceptance tests initially failed on the missing source module.
No earlier runtime source, tests, provider permissions, approval or
previous evidence artifact changed.

- [Adaptive selector](../src/pwagig0/cognition/adaptive_eligibility.py):
  bounded fingerprints, semantic-invariant final-node parameter
  adaptation, source/target replay, group-aware threshold calibration,
  local negative evidence, route arbitration with a common task budget.
- [Benchmark](../src/pwagig0/cognition/adaptive_benchmark.py):
  12 offline arms; prior pinned M14 talents, 12 acquisition tasks, 12
  independent calibration tasks and 36 fresh locked tasks; reference-only
  ungated adaptation ablation.
- [Fresh original ARC subset](../research/data/arc-agi-m15/README.md):
  original bytes, license, Git blob identity and SHA-256 provenance.
- Offline CLI, nine M15 tests, reference summary and specification.

## Controlled local evidence

Inherited source program: relational threefold tile. The target has
different demonstrated scale factors and colors; M15 adapts to a
fourfold tile while preserving the original graph and source digest.

| Arm | Exact new local query | Attempts | Modeled synthesis work |
|---|---:|---:|---:|
| Direct M14 discovery through selector | Yes | 9 | 653 |
| Ranked static reuse + direct fallback | Yes | 10 | 828 |
| Adaptive parameter transfer | Yes | 3 | 482 |

The adaptive result uses one static probe and two parameter proposals;
source replay and target verification are included. Costs exclude
subsequent query execution and historical acquisition/calibration.
The threshold for this controlled fixture is supported by three
synthetic positive calibration groups, not independent ARC evidence.
The adaptive work is 41.79% less than ranked static plus discovery
and 26.19% less than direct on this deliberately compatible fixture,
not real latency or cost savings.

Other acceptance tests verify crop-prefix preservation, unchanged
XOR semantics (reject attempting OR under XOR), forged source
rejection, task-local negative evidence, group-support calibration,
no-support abstention, evidence-based route choice and budget
exhaustion. The local mechanism works; independent transfer remains
a separate claim.

## Integrity correction and development protocol

Initial slices were selected by filenames [84,108) training and
[144,180) evaluation. Initial development selection accidentally
included a raw-byte duplicate of an earlier M11 evaluation task:
M15 training `40853293` and M11 evaluation `070dd51e` share exact
SHA-256 `fc5436bdcbc0e8e85f97b3bc8da562a892700148c7a9d6c2c0ce86e65eda6133`.
The final pinned loader rejected this before any locked M15 solver run.
Replace only that acquisition slot with `47c1f68c`, the first
unused training blob starting at index 108, based on source metadata.
No solver changes, locked filenames or locked performance informed
the replacement. The 12 calibration task IDs remained unchanged.
The entire acquisition/calibration and benchmark were rerun with
the corrected pinned subset. Initial development results are not
independent evidence because of the overlap, even though no locked
M15 task was used in development. See the dataset README and manifest.

Before frozen evaluation, development-only improvements required
three distinct calibration groups; the selector reserved transfer
budget, recorded exact negative-memory digest, and included an
ungated reference to distinguish calibration abstention from failed
adaptation. The first calibration found zero successes; no threshold
was loosened. The corrected frozen calibration again had zero
successes in 48 complete source-target probes.

Final corrected development results (24 tasks; development is
descriptive because acquisition and calibration use these examples):

| Arm | Exact tasks / 24 | Candidate attempts | Modeled work |
|---|---:|---:|---:|
| M11 wide | 1 | 2,115 | 1,448,437 |
| M12 single | 1 | 7,406 | 2,672,017 |
| M12 compose | 1 | 7,406 | 3,609,713 |
| M13 full | 0 | 4,279 | 2,112,718 |
| M13 CEGIS | 0 | 4,279 | 2,116,671 |
| M14 direct | 2 | 7,241 | 10,228,228 |
| M14 compose | 2 | 7,241 | 10,893,689 |
| M14 reuse | 2 | 7,248 | 10,879,447 |
| M15 static | 2 | 7,248 | 10,382,884 |
| M15 adaptive | 2 | 7,248 | 10,382,884 |
| M15 selective | 2 | 7,248 | 10,178,599 |
| M15 ungated reference | 2 | 7,266 | 10,544,468 |

Bank: four verified talents (three pinned M14 development talents,
one fresh M15 acquisition talent). No query score informed bank
membership. Preparation: 5,878,909 modeled acquisition work including
M14 reconstruction; 9,888,558 modeled calibration work including
transfer probes, fingerprints and matched route comparisons. These
are reported separately from per-task locked work.

Threshold 1001 (above maximum similarity of 1000) rejects adaptation.
There is no demonstrated precision at an admitted threshold:
0 accepted observations, 0 accepted groups, 0 successes of 48 complete
observations. The frozen policy selects M14 composition only for
the SAME shape class: six calibration tasks, one exact solve for each
direct and composed engine, no direct-only losses, and slightly
lower modeled composition work (3,503,629 vs 3,611,518).
All other classes use direct discovery.

## Fresh locked evidence — all promotion gates rejected

36 original evaluation-directory tasks, 38 test pairs. No overlap by
path, ID or raw bytes with M11–M14 after correction. Frozen engine
and protocol applied without locked tuning.

| Arm | Exact tasks / 36 | Exact pairs / 38 | Candidate attempts | Modeled work |
|---|---:|---:|---:|---:|
| M11 wide | 1 | 1 | 3,257 | 2,350,867 |
| M12 single | 0 | 0 | 11,363 | 5,916,780 |
| M12 compose | 0 | 0 | 11,417 | 7,529,278 |
| M13 full | 4 | 6 | 6,747 | 3,850,360 |
| M13 CEGIS | 4 | 6 | 6,747 | 3,917,260 |
| M14 direct | 4 | 6 | 9,951 | 16,383,339 |
| M14 compose | 4 | 6 | 10,007 | 17,137,890 |
| M14 reuse | 4 | 6 | 10,027 | 17,137,618 |
| M15 static | 4 | 6 | 9,975 | 16,612,576 |
| M15 adaptive | 4 | 6 | 9,975 | 16,612,576 |
| M15 selective | 4 | 6 | 9,975 | 16,739,331 |
| M15 ungated reference | 4 | 6 | 10,028 | 16,839,716 |

M13, M14 and M15 exactly solve the same four tasks:
- `5d2a5c43`: horizontal panel OR with divider and learned output color.
- `60c09cac`: twofold stretch on both axes.
- `66f2d22f`: horizontal panel OR with inverted learned palette.
- `6ea4a07e`: cross-ray extension and learned color/branch palette.

All four M15 solves are fresh single-node relational synthesis.
The M15 calibrated arm made 144 static probes and rejected 144
adaptation eligibility checks. No static or adapted held-out solve
occurred. The ungated research reference made 307 adaptation attempts,
recorded 451 deterministic negative entries (144 static + 307
adaptive) and likewise found no transferred solve. There were no
duplicate negative-memory hits in this subset, so no claimed
independent savings from its deduplication.

Selective arbitration routed 23 tasks to composition and 13 to
direct. It tied the adaptive direct-fallback arm at 4/36, with
126,755 more modeled work (about 0.76%). It did not improve accuracy
or cost. M15 selective vs M13 and M15 adaptive: four both solved,
zero unique gains/losses, 32 neither. M15 direct-fallback variants
had six train fits, 30 abstentions and one execution failure; a
demonstration fit is clearly not a guarantee of query generalization.

Portfolio, adaptation and arbitration research gates all reject.
Neither the calibration gate nor larger search establishes broad
transfer. The ungated reference is useful negative evidence:
even when threshold rejection is removed, parameter adaptation
within this small bank and bounded DSL does not explain the locked
tasks. The correct response is to improve representation and source
coverage on new development tasks, not bypass the gate.

## Reproduction and verification

CPython 3.12.16; no additional dependencies; zero live LLM calls.

| Verification | Result |
|---|---|
| Preserved M0–M14 tests | 297/297 |
| New M15 tests | 9/9 |
| Total unittest cases | 306/306 |
| Architecture diagnostic, Node bridge, original transfer smoke | Pass |
| M8, M9, M10 evidence digests | Exact original values |
| M11, M12, M13 and M14 full evidence replay | Byte-identical |
| M15 first corrected frozen run and fresh-process replay | Byte-identical |
| Actual live LLM calls | 0 |

- Pinned ARC commit: `399030444e0ab0cc8b4e199870fb20b863846f34`
- Corrected M15 manifest SHA-256: `64b6d2352ce6bb1fccfc6005826ea80c345e7db792123b6a13ae6f9e855d668a`
- Pre-lock solver SHA-256: `97ffff60e8b34cb26f2ba512366088f2b607a5798ccf75ffe9a80c9d04970fee`
- Full evidence digest: `3d1b653c999baf85ed7e0215792202089592d4fd8a0e8d368907ad4e93c944ea`

See [technical specification](ADAPTIVE_CAPABILITY_ELIGIBILITY.md) and
[reference summary](../research/results/m15-reference-summary.json).

No automatic talent admission, production deployment, architectural
superiority, AGI or independent third-party review is established.
Public, small, nonrepresentative slices may share conceptual patterns
despite raw-file disjointness. Modeled work is not provider cost,
actual latency or physical computation; metering differs between
older engines. Future work should prioritize stronger representations
and a verified, diverse parameterized source bank with group-aware
cross-family transfer experiments before expanding graph complexity.
