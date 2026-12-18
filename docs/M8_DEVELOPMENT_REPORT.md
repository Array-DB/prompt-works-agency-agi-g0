# M8 — Independent Research Validation development report

**AGI-G0 / TRINOESIS-369 — By PromptWorks**

Base M7 commit: `2bd306055b42014bb8467e053ab6264f6b975bc2`
(tree `61a1fb9c4ea40d0f33971656c4a5c1beccb9b2db`).
M7 CI succeeded and exact 83-file baseline passed 181 tests.

## Delivered

- Offline M3–M7 replay suite plus frozen M3 evaluation on externally
  published tzdb timezone records, with source bytes and checksums.
- Independent reproduction entry point, canonical manifest and artifact
  hashing, exact fresh-process verification, bounded regular-file validation,
  exclusive output and preserved failure/negative outcomes.
- Separate reviewer handoff and explicit no-independent-review status.
- [Reference manifest](../research/results/m8-reference-manifest.json),
  [validation specification](RESEARCH_VALIDATION.md) and 21 new tests.

## Local verification

Python 3.12.16; Node.js v24.24.0. No new dependencies.

| Verification | Result |
|---|---|
| M0–M7 tests | 181/181 |
| M8 tests | 21/21 |
| Total unittest cases | 202/202 |
| Architecture diagnostic | Pass |
| Node bridge | Pass |
| Existing offline transfer smoke | Pass |
| Eight exact artifact replays | 8/8 |
| Separate-process evidence verification | Pass |
| Secondary execution seed 963, external split fixed | 8/8 replay matches |
| Live LLM calls by M8 | 0 |

## External input comparison

Pinned public-domain tzdb 2025b source: 312 zone groups, 624 derived tasks,
grouped 188/62/62. Fixed candidate `rotor-planning-rag-reflection`.
Seed 369, two repeats, 3,744 total trials across three arms and partitions;
124 held-out tasks, 248 trials per arm.

| Held-out metric | Direct | Static cube | Frozen Rotor |
|---|---:|---:|---:|
| Correct trials | 248/248 | 0/248 | 248/248 |
| Group-macro accuracy | 100% | 0% | 100% |
| Repeat reliability | 100% | 100% | 100% |
| Failures | 0 | 0 | 0 |
| Mean field visits | 4 | 11 | 12 |

Paired group gain vs direct: 0 percentage points; descriptive 95% bootstrap
interval [0, 0], 2,000 resamples. Work ratio 3.0. Gain vs static cube:
100 percentage points; work ratio approximately 1.091. **Not eligible**
under M3's predeclared gate. Static cube consistently returns incorrect
outputs: repeat reliability measures consistency, not correctness.
Seed 963 with the same external split reproduces the same comparison
and eight matched artifact replays. Future studies must not pool these
correlated repetitions.

## Prior evidence replay (seed 369)

| Research lane | Candidate accuracy | Strong direct/control accuracy | Candidate / direct work ratio |
|---|---:|---:|---:|
| M3 synthetic Rotor | 100% | 100% | 3.0 |
| M4 graph plasticity | 100% | 100% | 1.0 |
| M5 augmented prompt (local byte proxy) | 100% | 100% | 3.665 |
| M6 target recipe transfer | 100% | 100% | 1.0 |
| M7 recursive assembly | 100% | 100% | 1.75 |

M6 target prior was 0% accurate and imported recipe 100%; the same
underlying direct access already achieves 100%. Source validation also
tied at 100%. The research transfer observation is preserved without
claiming superiority or issuing an execution grant. M3, M4, M5 and M7
original promotion rejections are preserved.

Each row uses its own task, resource unit and sample size. Do not rank
models or aggregate these measurements as if they were a common
benchmark. M5 is a deterministic provider, not a real model comparison.

## Reproducibility

Default protocol `code_ref=m8-fixture@1`, Python 3.12.16:

- Source SHA-256: `57194e43b001b8f832987b21b82953d997aeeaebeb53a8520140bc12d7d8cfcc`
- External dataset digest: `9b9d3c493620a90957623582ba44ac2327e8c36b91a39722a3c870c9f2e1dac5`
- Manifest SHA-256 (seed 369): `62c8b305531fbeabe8b8b833f6f4d609000b2e8fd79e9fecd268681f5ca56650`
- Manifest SHA-256 (seed 963; same split): `ba7056dc8c0d06b5933e6a3199ffecb0e79544512c859f2106c394f1ab41ebfd`

The manifest can be independently recomputed with the supplied instructions.
The eight full trial artifacts are generated on demand rather than
committed as redundant multi-megabyte outputs.

## Conclusion

The planned M0–M8 software research scaffolding is implemented. M8 supplies
repeatable local evidence and a pinned external input benchmark. All
strong conventional controls remain competitive; no superiority of the
architecture, true external replication, unseen independently authored
tasks, external reviewer approval, actual model training or AGI has been
established. No runtime execution approval or production promotion.
The next step is independently designed realistic benchmarks and review
using the handoff protocol, not an unsupported maturity claim.
