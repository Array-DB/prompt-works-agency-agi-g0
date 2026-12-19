# M17 development report — initial checkpoint

Status: incomplete experimental kernel; promotion rejected. No runtime admission or live LLM calls.

Parent: f16fb0e092362d74a2a7c7645f864954f4a51824
Test-first commit: 14201776675bb55fcc441c247b8a2a3211a926ed
Kernel commit: 1a66f22ea77551f89bd161fdd9977f957f74b613

Only new files have been added. Historical M16 report records 317 passing tests; neither that suite nor the new seven tests has been executed in this session. Tests were committed before implementation, but a red/green run has not been observed.

The kernel validates bounded integer expression trees, recursively evaluates supplied nodes, checks intermediate magnitude and final oracle equality, and retains hash-linked success/failure evidence. It is not a relational ARC solver, independent intermediate semantic verifier, discovery engine, family transfer engine or CEGIS implementation. The oracle is for offline fixtures only, not a held-out solver input. Hash chains require an externally pinned head for tamper detection against full-chain rewriting.

Reproduction from a local checkout (Python 3.11+):
    PYTHONPATH=src python -m unittest discover -s tests -q
    PYTHONPATH=src python -m unittest discover -s tests -p test_m17_decomposition.py -v

Remaining: baseline execution and historical replay; typed relational decomposition discovery; abstraction and constraint propagation; recursive synthesis; counterexample-guided recomposition; selective qualified family inheritance; shared metering including acquisition and verification; six-arm and historical comparisons; independently authored held-out corpus with frozen manifests and solver; deterministic evidence replay. No evaluation or promotion claim is made. Do not merge into main.


## Verified integration checkpoint — 2026-12-18

Source checkpoint: 943848f086e87d3997e802ac7f5e8c4650dd2b55.
Offline regression run 50353529741, job 155336746686: baseline 317 tests (403.530s), M17 45 tests (2.615s), full 362 tests (407.730s), all OK.
Integration run 50353529892, job 155336746870: success, 20 arms, fixture-only evidence digest 9a37cde33a9b722180689052c9ee21fcf94b4be8f5da59fb46a2af537c11108b.
Shared acquisition, qualification and conservative standalone modeled cost ledger exercised. Historical fixture is not independent held-out evidence.
Outstanding: independently authored task acquisition, final solver freeze, native intermediate qualification and recursive transfer completeness, physical resource accounting, provenance entry positive-path validation and fresh-process reproducibility.
No capability promotion. No merge or live provider calls. M17 remains experimental.

## Consolidated engineering checkpoint — 2026-12-18

This supersedes prior implementation-status descriptions, but preserves the
historical record. M17 remains experimental, with admission rejected.

### Implementation

- Preserved M16 baseline `f16fb0e092362d74a2a7c7645f864954f4a51824`.
  Repository comparison confirms the branch consists exclusively of added M17
  files; no M0–M16 source, test, fixture, runtime contract or existing CI file
  was altered.
- Acceptance tests first: `1a75094229261b7cad1e4f4afdd3059fd17154b6`
  (five reproduced freeze/provenance/scoring/statistics defects);
  implementation `ce7d32494206f01b982ecf1583f0f129e7f113d1`.
- Native residual repair acceptance `6106ee63c3b7aa70b8099b8c8e292dede266b31a`;
  calibrated M15 adaptation acceptance `16c905f7b62f1a488d6f0d6f624cc3f6714d7181`
  with fixture correction `faef07220c920bf2c3fcdb4b083c3a0c9ad73a0e` to
  distinguish spatial adaptation from memorized palettes. Implementation
  `7732e77138fdbdec7b712b52731c9b6117be9dc0`.
- Label-free worker and scoring acceptance `d5c62b86789c9a343622491826d9219a0972c01c`;
  implementation `0a03c049930a251fa81d0651e721dd08deb5602c`. Prediction
  requests exclude locked labels; pinned entry writes an anchored prediction
  artifact before external scoring. Historical adapters retain their exact
  existing contracts; dummy score fields are stripped before real scoring.
- Native source replay, concrete training counterexample, recursive ancestor
  extraction, residual discovery and full target-demo verification are now
  integrated. The adaptive control uses actual calibrated M15 selection;
  qualification uses M16 observations. Native and historical report records
  preserve all 20 controls. RSS high-water marks, wall and CPU time are
  separately reported for acquisition, calibration and evaluation.

### Observed regression results

- CI on `a776304c479b190ba7c2053232b5eb2edf9e562e`: regression
  [50391950499](https://github.com/Array-DB/prompt-works-agency-agi-g0/actions/runs/50391950499),
  actual job log: 317 baseline tests (231.653s), 48 focused M17 (1.661s),
  365 combined (224.985s), all OK. Contracts/transfer matrix
  [50391950514](https://github.com/Array-DB/prompt-works-agency-agi-g0/actions/runs/50391950514)
  passed Python 3.11/3.12/3.13, architecture doctor, Node and transfer smoke.
  Historical benchmark [50391950558](https://github.com/Array-DB/prompt-works-agency-agi-g0/actions/runs/50391950558)
  passed fresh-process replay.
- Local source checkpoint before this turn: 365/365 in 172.983s.
- Local native repair+adapter checkpoint: 373/373 in 179.640s.
- Latest source checkpoint: focused 58/58 in 1.942s; full 375/375 in
  181.207s (Python 3.12.16). Local architecture doctor, Node bridge and
  illustrative transfer smoke also passed. No live provider calls.
- Validated SHA-256 and canonical parser acceptance for all 348 historical
  manifest task files; historical named tasks no longer fail provenance.

### Measured 20-arm historical fixture replay (not independent evidence)

Source: `0a03c049930a251fa81d0651e721dd08deb5602c`. 24 M16 development
tasks, 36 locked M16 tasks, 20 arms, 720 locked arm-task outcomes.
All 20 arms solved **0/36**. All 19 paired comparisons report zero exclusive
wins, zero ties of solved tasks, 36 neither, exact two-sided p=1.0.
No qualified families. No live provider calls. No net-benefit claim.

| Native arm | Exact / 36 | Task work | Setup work | Net modeled work |
|---|---:|---:|---:|---:|
| direct | 0 | 1,779,167 | 0 | 1,779,167 |
| flat | 0 | 23,600,829 | 0 | 23,600,829 |
| adaptive | 0 | 24,839,967 | 66,251,566 | 91,091,533 |
| family | 0 | 23,600,829 | 66,251,566 | 89,852,395 |
| hierarchical | 0 | 26,322,227 | 0 | 26,322,227 |
| hierarchical_reuse | 0 | 46,019,443 | 66,251,566 | 112,271,009 |


Hierarchy with reuse consumed 4.27× the
net modeled work of hierarchy without reuse, with no accuracy improvement.
The conservative setup ledger charges full shared setup to each warm arm.
This is not a physical-cost comparison.

Two independent fresh processes with PYTHONHASHSEED=0 and 1 produced
byte-identical 2,150,643-byte pre-score artifacts and identical deterministic
summaries. The complete 20-arm measured summary is committed at
`research/results/m17-historical-fixture-summary.json`.

- Prediction chain anchor: `75cb9e19192ae60e476b18b47d11126858cb90ac559116a1d01db3b9055c7a98`
- Scored evidence digest: `f9f0029192f3e9375f1907124ca6691105d5001d0846c9e8f8d5c43dc3c8435e`
- Prediction file SHA-256: `867bb285100df947586b7e9ef015f125ea3d22ea9e9a5ba1f43f5ca159c2fee9`
- Summary file SHA-256: `b3b59cf22a81d3d8a4f57338c00f983e8b80ffd719a46cb244b0936070e675a9`

Reproduce using the historical fixture integration recipe in
`.github/workflows/m17-benchmark-smoke.yml`. Physical measurements are
excluded from equality checks.

### Source CI status at documentation snapshot

Latest source commit `0a03c049930a251fa81d0651e721dd08deb5602c` triggered
[50394122222](https://github.com/Array-DB/prompt-works-agency-agi-g0/actions/runs/50394122222)
(offline regression),
[50394122422](https://github.com/Array-DB/prompt-works-agency-agi-g0/actions/runs/50394122422)
(two-process fixture replay), and
[50394122467](https://github.com/Array-DB/prompt-works-agency-agi-g0/actions/runs/50394122467)
(contracts matrix). All were in progress at the documentation snapshot:
local evidence is complete, but these remote results must not be inferred.

The proposed solver content pin including the v2 protocol is
`d280de0dfbd8182e3721179c92db270f09dcbf75670f8273fdd8307541949ea8`.
This is a candidate freeze, not evidence that an external custodian or locked
manifest has been supplied.

### Remaining gates

Independent author/custodian and fresh independently authored 24/36+ corpus
are absent. No external generalization or resource advantage is demonstrated.
Process separation is not filesystem isolation; intermediate outputs are not
independent labels, transformed semantic duplicates need independent review,
and RSS is a process-lifetime peak, not a per-arm isolated peak. Modeled grid
work is not uniform physical compute; hashing/serialization/control overhead
is not fully modeled. Stratum and multiple-comparison preregistration remain
custodian requirements. Do not promote, merge or relax admission.

## 2026-12-19 — Physical metering and labeled intermediate qualification

Prior source `0a03c049930a251fa81d0651e721dd08deb5602c` is now fully
verified in GitHub CI. Actual
[regression 50394122222](https://github.com/Array-DB/prompt-works-agency-agi-g0/actions/runs/50394122222)
job logs reported 317 baseline tests (310.011s), 58 M17 tests (2.285s),
and 375 complete tests (311.779s), all OK.
[Contracts 50394122467](https://github.com/Array-DB/prompt-works-agency-agi-g0/actions/runs/50394122467)
passed on Python 3.11, 3.12 and 3.13, each including architecture, Node and
transfer checks. [Benchmark 50394122422](https://github.com/Array-DB/prompt-works-agency-agi-g0/actions/runs/50394122422)
also passed and matched the local evidence digest.

New acceptance commits:
`faf1f36d7ac553e0e6038073254f2eaaf654a98b`,
`284287dea9135a16e995f93d256d1cdc81b99e0c`,
`1ea4521a7fff8a604f7f198fabdeb82ff888d1e2`. New source:
`d78c5272b732b50c8f91c86b7be45e2c9433f1dc`.
The seven added tests cover isolated child results, wall timeout, deterministic
native arm parity, labeled-prefix replay, rejection of duplicate/incorrect
labels, rejection of missing/tampered certificates, and strict pinned CLI
dispatch. A separate local bounded CPU probe also observed termination at
the one-second kernel CPU limit.

The physical mode executes independent per-arm/task child processes, records
CPU, wall and peak RSS, and enforces 60-second wall and 30-second CPU ceilings
per episode under the existing modeled-work ceiling. Shared setup is separately
measured. The isolated fixture replay covers 720 locked and 336 exploratory
arm-task episodes plus three setup phases (1,059 child episodes total per
run). No independently authored M17 tasks have been obtained or scored.

Labeled intermediate certificates now bind the source ancestor closure and
three or more disjoint labeled demonstration groups; replay against the
original certificate and target-disjointness checks are charged to the work
budget. The pinned CLI disallows unlabeled residual transfer. Explicitly
qualified native API certificates require external provenance; the CLI does
not yet ingest an independent labeled certificate bundle. Historical fixture
replay retains the documented exploratory policy for comparability.

Candidate freeze pin (v3 protocol):
`2c3d8645083c4dbf9401ea5bf0c93a228f61648b8a5cb460b1459d40a8725fdf`.
All 74 pinned source/config/protocol file hashes and local interpreter metadata
are in `research/results/m17-candidate-freeze-v3.json`; this remains a
candidate freeze pending independent custodian/environment attestation.

Local latest-source regression: **382/382** in 172.915 seconds; focused M17
65/65 in 2.016 seconds. Architecture doctor, Node bridge and illustrative
transfer smoke passed. No provider calls.

A separate strict-prefix historical fixture run completed all 20 arms;
all scored 0/36, including hierarchical reuse. Strict hierarchy reuse
consumed 27,578,867 task work + 66,251,566 shared setup = 93,830,433 net
modeled work (versus 112,271,009 for the exploratory policy). Scored
evidence digest:
`769b0531bae2a2e44812387c9a56100c6596dff0706bb98b5cfe2bf9b1fc40ca`.
This shows the strict boundary is operational, not that it improves accuracy.

Latest source CI initiated:
[offline regression 50417826950](https://github.com/Array-DB/prompt-works-agency-agi-g0/actions/runs/50417826950),
[contracts 50417826869](https://github.com/Array-DB/prompt-works-agency-agi-g0/actions/runs/50417826869),
and [isolated benchmark 50417826901](https://github.com/Array-DB/prompt-works-agency-agi-g0/actions/runs/50417826901).

### Final-source isolated fixture measurements

Two fresh local predictor/scorer replays (hash seeds 0 and 1) produced
byte-identical 2,150,643-byte prediction artifacts and deterministic
summaries, matching v2 reference evidence exactly. All 20 arms scored 0/36.
Physical telemetry differs legitimately between runs. Below are measured
locked episode sums, with setup excluded; MiB is the maximum child RSS over
36 locked episodes, not the entire arm's cumulative memory.

| Arm | Seed 0 wall (s) | Seed 0 CPU (s) | Seed 0 peak RSS (MiB) | Seed 1 wall (s) | Seed 1 CPU (s) | Seed 1 peak RSS (MiB) |
|---|---:|---:|---:|---:|---:|---:|
| direct | 0.425 | 0.293 | 27.05 | 0.425 | 0.299 | 27.05 |
| flat | 2.325 | 2.191 | 28.84 | 2.325 | 2.184 | 28.85 |
| adaptive | 2.662 | 2.523 | 28.84 | 2.564 | 2.408 | 28.85 |
| family | 2.349 | 2.206 | 28.84 | 2.285 | 2.129 | 28.85 |
| hierarchical | 3.392 | 3.248 | 31.90 | 3.309 | 3.164 | 31.91 |
| hierarchical_reuse | 5.514 | 5.356 | 31.06 | 5.342 | 5.166 | 31.07 |

Seed 0 shared acquisition + calibration: 8.497s wall, 8.482s CPU.

Seed 1 shared acquisition + calibration: 9.068s wall, 9.043s CPU.

The complete 20-arm, two-seed physical aggregate and separate setup records
are archived at `research/results/m17-isolated-physical-summary.json`.
Child RSS includes inherited memory, and CPU snapshots exclude result
serialization. No memory ceiling or independent custodian/environment
attestation is asserted. No net-benefit claim, no merge, no promotion.
