# M16 development report — verified cognitive family discovery

**Status:** implementation and independent public ARC evaluation complete; all promotion gates rejected. No production authorization. No live LLM calls.

## 1. Changes and scope

M16 adds an isolated research layer, two typed family abstractions (replication and binary panel masks), source/target replay, canonical demonstration-group identities, family qualification, exact task-local negative evidence, and residual-budget M15 fallback. A family certificate is content-addressed to multiple replay-verified sources and its constraints. Structural validity is not capability promotion. The original M0–M15 implementation, data, tests and runtime contracts are unchanged.

Development proceeded offline and tests first. The first seven acceptance tests initially failed at import, then passed after the engine implementation. Two more controlled tests passed. An additional panel-family test initially failed before the panel implementation; all ten focused mechanism tests then passed. Eleven M16 tests in total include the pinned matched-budget independent benchmark.

## 2. Dataset integrity and pre-evaluation decisions

Upstream ARC commit 399030444e0ab0cc8b4e199870fb20b863846f34 and tree 404585f14e148f2315aaa566b2179a4d528cecfa; original Apache-2.0 bytes. The new split was selected by metadata from sorted training offset 108 and evaluation offset 180, excluding all prior M11–M15 path, ID and Git-blob identities. Training 47c1f68c.json previously used in M15 was skipped **before retrieval**. There are 24 development tasks (12 acquisition, 12 calibration) and 36 locked tasks (37 test pairs). Exact original SHA-256, Git blob SHA-1, lengths and prior manifests are checked.

The initial development-only bank comprised five talents and yielded no replication family. Before retrieving any locked payloads, the acquisition bank was expanded with pinned M11–M14 development demonstrations in deterministic milestone/path order, capped at 16 unique graphs. The resulting 15-member bank still yielded no replication family. The second explicitly typed panel-mask family was added on development evidence, with tests before implementation. This pre-lock development decision is not a post-hoc held-out adjustment. All warm arms receive the same bank.

After the final development run, the following files were frozen before **any** of the 36 evaluation payloads were fetched (the loader pin was populated after source bytes were verified):

- Solver SHA-256: d05f9e220b9abc07d0f6650da151bcb1d97d99c575429a5e794d2e2dd498c324.
- Protocol SHA-256: 0d517cf9115d2aac7c51586a9d52bbf33f59ef29cd3702653c7c939eba16dbd6.
- CLI SHA-256: 0f6c5bf0e83c00e9ec22397b17028d7f66436d8db77153bb6fcbc27866b04b3b.
- Manifest SHA-256: 86aceea0beba7a0ae838729645a2fe91fa2e8a9887bd31246ab511e8047ceddf.
- Full evidence digest: 2b80c85d07402fa390bfa32e7160ff56da2366af02c00e4906baf3209acaea5e.

## 3. Development evidence

- 108 acquisition source episodes (including prior M15 bank replay), 15 admitted graph talents; total acquisition work 57,049,418.
- Family discovery work 24,833; one structurally replay-verified panel family with three independent member groups.
- Family member task IDs: 1b2d62fb (X/OR), 0520fde7 (X/AND), 3428a4f5 (Y/XOR). Split invariant: divider; axis variable; logic restricted to observed AND/OR/XOR, target palette bound by complete truth table.
- Family evidence digest: be025763f370939e04f3a74ef2c741574c1b8c3b90aeac2f9b99d9a88caf8b72.
- Family qualification: 0 / 12 successful distinct development groups; 32,698 modeled probe work; zero qualified families. M15 calibration also has 0/180 successful probes (threshold 1001).
- Underqualification is a legitimate negative result, not a basis for inventing a threshold or relaxing verification. The ungated reference is research-only.

## 4. Fresh locked ablations

Every arm uses a common 2,000,000 modeled work ceiling per task; 320 candidate attempts maximum except legacy M11 (91). Query execution/replay is metered. Work units differ across old engines and are not latency, dollars or token usage; hashing/control overhead is not measured. One-time acquisition, induction and calibration are reported separately, so a local per-task reduction is not net pipeline profit.

| Arm | Development solved / 24 | Locked solved / 36 | Locked test pairs / 37 | Locked modeled work | Family proposals | Novel family solves |
|---|---:|---:|---:|---:|---:|---:|
| m11-wide | 0 | 0 | 0 | 2,454,379 | 0 | 0 |
| m12-single | 1 | 0 | 0 | 9,007,620 | 0 | 0 |
| m12-compose | 1 | 0 | 0 | 11,855,488 | 0 | 0 |
| m13-full | 1 | 0 | 0 | 5,705,824 | 0 | 0 |
| m13-cegis | 1 | 0 | 0 | 5,759,770 | 0 | 0 |
| m14-direct | 2 | 0 | 0 | 23,600,829 | 0 | 0 |
| m14-compose | 3 | 0 | 0 | 26,322,227 | 0 | 0 |
| m14-reuse | 3 | 0 | 0 | 26,548,917 | 0 | 0 |
| m15-static | 2 | 0 | 0 | 24,839,967 | 0 | 0 |
| m15-adaptive | 2 | 0 | 0 | 24,839,967 | 0 | 0 |
| m15-selective | 2 | 0 | 0 | 24,839,967 | 0 | 0 |
| m15-ungated-reference | 2 | 0 | 0 | 28,498,402 | 0 | 0 |
| m16-qualified-family | 2 | 0 | 0 | 24,839,967 | 0 | 0 |
| m16-ungated-family | 2 | 0 | 0 | 24,890,449 | 36 | 0 |

All fourteen arms scored 0/36 exact tasks and 0/37 exact pairs. No evidence of improved external generalization. M16 qualified family execution exactly matches M15 selective work and accuracy because no family qualified. The ungated reference attempted a family once on each locked task, found no family solution, and added 50,482 work units (+0.20%) compared with M15 selective. Every paired comparison is 36 neither, zero candidate-only/baseline-only/both. All three promotion gates rejected (portfolio, transfer, cross-domain).

## 5. Separate controlled representation bridge

Two authored matrix transforms (horizontal tiling factors 2 and 3) induce a common typed replication family with fixed vertical factor 1 and variable horizontal factor. A lossless categorical sequence adapter encodes symbols as a one-row grid under an explicitly supplied alphabet. Three authored calibration tasks with unseen factors 4/5/6 qualified the family; four authored held-out tasks include novel factors 7/8/4 and an incompatible stretch counterexample. The family directly solves three; fallback handles the counterexample. These cases are separate from ARC and are not independently authored.

| Strategy | Exact tasks / 4 | Modeled task work | Novel family solves |
|---|---:|---:|---:|
| direct | 4 | 2,742 | 0 |
| static | 4 | 4,478 | 0 |
| adaptive-reference | 4 | 3,767 | 0 |
| composition | 4 | 3,575 | 0 |
| qualified-family | 4 | 2,513 | 3 |

Qualified family-first work is 8.35% below direct and 33.29% below the ungated adaptive reference on this tiny controlled probe. All five controls solve all four tasks, so no additional accuracy is demonstrated. Acquisition/calibration work, external timing and actual cost are not included; there is no evidence for positive net savings. The probe tests representation compatibility, not transfer into unrelated semantic domains.

## 6. Reproduction and compatibility

The release manifest, complete solver and protocol hashes, frozen bank source lineage and reference evidence digest are stored in the repository. The reference summary stores exact aggregate metrics and lineage; the CLI generates the full evidence with every episode, acquisition and calibration probe.

    PYTHONPATH=src python -m unittest discover -s tests -q
    PYTHONPATH=src python examples/cognitive-families-demo.py --report /tmp/m16-evidence.json

M8–M15 separate offline replays reproduced all eight prior reference evidence digests exactly; the architecture doctor, Node bridge and end-to-end transfer smoke checks passed. The pre-change baseline was 306/306 tests. Final suite: **317/317 tests passed** (306 existing + 11 M16). Two separate fresh-process M16 CLI runs produced byte-identical full evidence and summary; the full report file SHA-256 is f931186cbbe1f10bb85ea7898b16a13a25f597cbc3b472a6d3cb8f4b2a70e520. All frozen solver/protocol/CLI hashes still match.

## 7. Limitations and next research direction

Only two narrow typed family forms are supported, and the ARC bank contains just one family. Complete truth-table requirements and a conservative small calibration split may abstain even on potentially useful abstractions. The qualification rate is not a probabilistic guarantee; duplicate checking covers exact file identities and canonical demonstration sets, not near-duplicate semantics or unknown public benchmark exposure. Earlier baseline candidate budgets differ for M11, and work counters are modeled. ARC public tasks are independently authored but this is not an external audit. The representation bridge is author-controlled.

Next: prioritize **relational decomposition and richer compositional abstractions**, followed by independent domain-separated tasks and stronger calibration, before larger search budgets or further runtime activation. Treat the all-zero result as a coverage limitation, not an engineering victory or evidence of AGI.
