# M14 — Compositional Skill Graphs and Evidence-Driven Cognitive Program Composition

**AGI-G0 / TRINOESIS-369 — By PromptWorks**

## Baseline and deliverables

M13 PR #9 was merged. Main commit `a918d47e2bbab05c028a9ba6cc4161ca54476f3a`
and previous development commit `d83f6891318902de63f176c873de6dbf1414ef3e`
shared the tested tree `0c0be8041deb0f53ad0f449f8bd6b10c3b0f688b`.
All 286 previous tests passed before coding. M14 acceptance tests were
written first and initially failed on the missing source module.
No earlier runtime source, tests, provider permissions, approval or
previous evidence artifact changed.

- [Graph engine](../src/pwagig0/cognition/skill_graphs.py): immutable
  typed DAGs over the M11/M12/M13 primitives, bounded binary joins,
  demonstration-ranked interleaving and beam composition.
- Replay-verified composite talents, strict content-addressed artifact
  store, M13 fragment import, source lineage and target re-verification.
- [Benchmark](../src/pwagig0/cognition/skill_graph_benchmark.py):
  five unchanged prior controls and three matched M14 arms;
  frozen development-only bank and separate research gates.
- [Fresh original ARC subset](../research/data/arc-agi-m14/README.md):
  60 additional, independently authored, unmodified task files with
  original Apache-2.0 license and exact upstream provenance.
- Offline CLI, eleven M14 tests, reference summary and specification.

## Controlled local evidence

Local engineering fixtures specified before locked retrieval:

| Task and arm | Exact held-out example | Attempts | Modeled synthesis work |
|---|---:|---:|---:|
| Crop and triple tile — direct only | No | 320 | 35,541 |
| Crop and triple tile — composed M11 crop → M13 tile | Yes | 191 | 31,109 |
| Mirror XOR — direct only | No | 320 | 29,901 |
| Mirror XOR — graph fork/join | Yes | 286 | 25,225 |
| New crop-and-tile target — cold composition | Yes | 233 | 5,371 |
| New crop-and-tile target — replayed source talent | Yes | 1 | 143 |

The mirror graph actually uses the raw input and the flipped input as two
parents of the XOR node. Source reuse includes source evidence replay and
new demonstration verification. These counts are synthesis work only
(exclude subsequent query execution), not elapsed time or real costs.
The warm comparison excludes prior source discovery; the fixture was
deliberately compatible, not independent generalization.
Tests also verify M12 extract feeding M13 scale, cyclic/orphan graph
rejection, invalid shapes/collisions, resource bounds, M13 fragment
import, persistent restore, source/target replay and tamper rejection.

## Development evidence (not locked)

24 original ARC training-directory tasks, 25 test pairs, selected by
fixed filename offsets. Initial M14 direct, composition and reuse arms
each solved 3/24; initial composition work was 19,249,582.
Development-only adjustment: avoid repeatedly building complete
same-shape relational tail catalogues; reuse original inferred templates
plus bounded generic tails. Interleave merge operators per join and
consider raw-input branches. Warm gain gate tightened to require no
cold-only losses. Candidate ceiling unchanged.

Final pre-lock development results:

| Arm | Exact tasks / 24 | Candidate attempts | Modeled work |
|---|---:|---:|---:|
| M11 wide | 0 | 2,184 | 1,713,783 |
| M12 single | 1 | 7,396 | 5,335,310 |
| M12 compose | 1 | 7,396 | 6,637,084 |
| M13 full | 2 | 5,351 | 4,070,133 |
| M13 CEGIS | 2 | 5,351 | 4,070,397 |
| M14 direct | 3 | 6,822 | 13,999,110 |
| M14 compose | 3 | 6,711 | 15,432,596 |
| M14 reuse (empty bank on development) | 3 | 6,711 | 15,432,596 |

The initial-to-final reduction in modeled composition work was 19.83%
with no loss of development task accuracy. The three M14 development
solves equal the union of M12 and M13 solves on this slice:
`3428a4f5` (panel XOR), `3aa6fb7a` (object box fill),
and `3af2c5a8` (mirror tile). All were single-node graphs.
The three replay-verified development graphs constituted the frozen
warm bank. Bank membership was based on demonstration replay, not
query scores.

## Frozen fresh locked evidence — all promotion gates rejected

36 original evaluation-directory tasks, 38 test pairs. Disjoint paths,
task IDs and SHA-256 hashes from M11–M13. Evaluation files were
retrieved after solver freeze; no locked result informed search
parameters or graph grammar. Post-lock tests assert the frozen observed
benchmark judgments without updating the solver.

| Arm | Exact tasks / 36 | Exact pairs / 38 | Candidate attempts | Modeled work |
|---|---:|---:|---:|---:|
| M11 wide | 0 | 0 | 3,276 | 2,701,427 |
| M12 single | 0 | 0 | 11,520 | 9,478,787 |
| M12 compose | 0 | 0 | 11,520 | 12,395,249 |
| M13 full | 2 | 2 | 7,140 | 7,150,693 |
| M13 CEGIS | 2 | 2 | 7,140 | 7,152,555 |
| M14 direct | 2 | 2 | 10,997 | 25,097,548 |
| M14 compose | 2 | 2 | 10,931 | 27,641,152 |
| M14 reuse | 2 | 2 | 10,936 | 27,517,823 |

The same two exact tasks were solved by both M13 and all M14 arms:
- `506d28a5`: vertically arranged panels with divider, foreground-mask
  OR, learned output palette 0 → 0 and 1 → 3.
- `5b6cbef5`: four-by-four mask tile construction.

Every other task abstained in each M14 arm. Both M14 solutions were
single-node relational programs. No independent cross-family composition
or transfer solve occurred. The matched composition arm tried
5,374 composed proposals, yet gained no solve over the direct portfolio
and spent about 10.13% more modeled work. The three-item frozen bank
was tried on 36 tasks (108 reuse attempts); none re-verified on
the target demonstrations. The warm arm still solved the same two
tasks by fresh synthesis. Its slightly lower work relative to cold
composition is not evidence of successful reuse; probes shift how
the fixed candidate budget is spent.

Paired results versus M11/M12: 2 M14-only, 0 control-only, 0 both,
34 neither. Versus M13, matched direct and cold/warm controls:
0 additional solves, 0 losses, 2 both, 34 neither.

All three gates reject:
- Portfolio: no exact gain over strongest prior control.
- Composition: no exact gain over matched direct control.
- Reuse: no verified warm gain.

These are negative **independent-task** findings, not failures of the
tested local mechanism. M14 consolidated distinct development
capabilities, but enlarging the program space and search pressure did not
produce broader locked generalization. Narrow replay is not a guarantee
of transfer; shape/palette mismatches and limited semantic eligibility
remain bottlenecks. The prior engines meter different primitives and
M14 includes graph/talent replay overhead. There are no measured token
costs, actual latency comparisons or live provider results.

## Reproduction and verification

CPython 3.12.16; no additional dependencies; no live provider calls.

| Verification | Result |
|---|---|
| Preserved M0–M13 tests | 286/286 |
| New M14 tests | 11/11 |
| Total unittest cases | 297/297 |
| Architecture diagnostic, Node bridge, original transfer smoke | Pass |
| M8, M9, M10 evidence digests | Exact original values |
| M11, M12 and M13 full evidence replay | Byte-identical |
| M14 first frozen run and fresh-process replay | Byte-identical |
| Actual live LLM calls | 0 |

- Pinned ARC commit: `399030444e0ab0cc8b4e199870fb20b863846f34`
- Raw M14 manifest SHA-256: `f59624f9a9c27fe3bd4ebac021ce69a3b66884ba3abe86fa9806deff4433108a`
- Pre-lock solver SHA-256: `b282a47e209f8051201f64c6d1ff1ff4fcf4f76b319e81d57c009fc2bf63d941`
- Full evidence digest: `d5ecbf8ccafe00ca254adb30c5926614efab3e24ce433dbc5cca6110ac5289c6`

See [technical specification](COMPOSITIONAL_SKILL_GRAPHS.md) and
[reference summary](../research/results/m14-reference-summary.json).

No automatic talent admission, production deployment, architectural
superiority, AGI or independent third-party review is established.
Public, small, nonrepresentative slices may share conceptual patterns
despite raw-file disjointness. Next research should prioritize
demonstration-conditioned capability eligibility, reusable parameter
adaptation and efficient search arbitration on new development tasks,
with a fresh held-out evaluation and matched controls, rather than
indiscriminately expanding graph depth.
