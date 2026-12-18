# M11 — Independent Capability Discovery and Cross-Domain Generalization

**AGI-G0 / TRINOESIS-369 — By PromptWorks**

## Baseline and deliverables

M9–M10 PR #6 was merged before M11. Main commit
`91e36500aebec865af483d376a386d5458ed83a7` and previous development
commit `0ea791e1e6fc27786f6527b5bc0103329fb9ceaa` shared verified tree
`0d44a291d57d5f8bfc1be8fb70a30e1a8ba84cd9`.
All 251 preexisting tests passed; the first M11 tests were authored before
implementation and initially failed on the missing module. No prior
runtime source, tests, provider contract or benchmark evidence is changed.

- `cognition/cross_domain_discovery.py` — source recipe discovery, existing M9
  admission and M10 persistent snapshot reuse, target-axis compatibility
  proof, bounded data-only grid DSL, training-only proposal search,
  original external output scoring and rejection record.
- [Pinned ARC subset](../research/data/arc-agi-m11/README.md) (48 original
  independently authored task files with Apache-2.0 license and raw integrity
  manifest, no generated labels).
- Offline example runner, 10 new tests, reproducible evidence, technical
  specification and documentation.

## Controlled source and target compatibility

The source equal-ceiling one-operation search found the reversal recipe at
candidate 3, using three explicit local sequence demonstrations. M9 audit
and admission replay passed; the M10 frozen source artifact was preserved.
The two axis lifts each pass two independent-label local grid challenges
(4/4). Source discovery/audit/admission modeled work: 604. Target challenge
grid work: 48, plus 24 source-lane work units. Snapshot replay overhead is
excluded; these work kinds are not physical compute or monetary costs.

Separate **exploratory local axis probe** (added after the initial ARC run,
not part of external evaluation):

| Arm | Exact test result | Candidates | Modeled grid work |
|---|---|---:|---:|
| Cold search | 1/1 | 3 | 132 |
| Transfer prior | 1/1 | 2 | 96 |

This demonstrates compatible reuse and one fewer hypothesis on an intentionally
supported local transformation. It does not demonstrate external generalization
or end-to-end cost superiority after counting source acquisition/replay.

## Independent-label external results — rejected

48 original ARC tasks, 12 exploratory training-directory tasks and 36 locked
evaluation-directory tasks (37 test pairs). No task cherry-picking or hidden
labels supplied to the solver. Each task's own train examples are visible,
as required by ARC; the original test outputs remain scorer-only.

All five arms abstained on all 48 tasks: **zero training-consistent plans and
zero exact external test solves, including the 91-candidate wide control**.
No new target capability can be admitted on this evidence.

| Locked arm | Exact tasks / 36 | Candidate attempts | Modeled grid work |
|---|---:|---:|---:|
| Direct palette | 0 | 36 | 10,338 |
| Cold search | 0 | 1,728 | 1,896,988 |
| Seeded random search | 0 | 1,728 | 1,701,416 |
| **Transfer search** | **0** | **1,728** | **1,833,148** |
| Wide exhaustive control | 0 | 3,276 | 3,370,714 |

The explicit transfer gate records **rejected: zero-external-target-solves**.
The lower modeled cost than cold ordering is immaterial when neither solves
anything, and random search uses less work than the transfer prior. Retain
this rejection. The first search implementation put reversal last in the
cold order; this was corrected to unprivileged lexicographic order after
the initial locked run, to avoid handicapping the comparator. The data,
primitive family and ceilings were unchanged; both runs gave zero solves
in all arms. The local probe and explicit post-run gate are exploratory
additions, not a preregistered external validation.

This is the most informative negative outcome: limited structural symmetry
and pointwise palettes are not adequate for these tasks. The experiment
cannot establish ARC ability or generalization. Broader object representations,
relational rules and constrained scene transformations require new development
tasks and a fresh evaluation subset; do not tune on this locked sample.

## Verification and reproducibility

CPython 3.12.16; no additional dependencies and no live LLM calls.
The existing 251 tests plus 10 new tests ran successfully (261 total).
Original doctor, Node bridge, offline transfer smoke, M8, M9 and M10
evidence replays passed; M11 full evidence is reproducible with a retained
source snapshot pin.

- Source ARC commit: `399030444e0ab0cc8b4e199870fb20b863846f34`
- Manifest SHA-256: `67c08c4f9ccee985123fb35455a830c00e1bf344f1581ef52731bd59d2e68030`
- Source snapshot: `1ca4a09a4ca0a1c1e926d33ad4d3af62a232ffb17beb383ae0810a710c7e53ab`
- Source record: `92dcddff10f02f6e57bf27d7ca0df7a5fc146fcca6503d944f78786a13ec5278`
- Transfer proof: `226c328a41ba785794f930d09bab658cd1083714bd9509535ebfe19bfcb326b8`
- M11 evidence SHA-256: `2b18f9302843245a823ec8da37d1f29e79c7e3c6c847ee7e9eae4a6c3c1b374c`

See [technical specification](CROSS_DOMAIN_DISCOVERY.md) for reproduction,
[reference summary](../research/results/m11-reference-summary.json) for all
metrics and [source manifest](../research/data/arc-agi-m11/manifest.json)
for exact independently authored target files.

Independent benchmark authorship is not the same as independent review:
the public subset and local experiment remain internally run, small and
nonrepresentative of the full ARC corpus. No live costs, production promotion,
or architectural superiority are claimed.
