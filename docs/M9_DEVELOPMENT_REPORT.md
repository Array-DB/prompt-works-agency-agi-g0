# M9 — Skill-First Tri-Path Capability Selector development report

**AGI-G0 / TRINOESIS-369 — By PromptWorks**

M8 development parent: `8f66e303c61172cddc89dfbe6e8dbb2d72087319`.
At the start of M9, PR #5 had been merged into main
(`d0d5a4686d7f0a5a604f2bac2cfdd338ef5ef786`), whose exact tree
`159ac783f0482fda87401925b0b036e2326c0e3b`
matched the verified M8 branch. The recovered 91-file baseline passed 202 tests.

## Delivered

- `cognition/skill_first.py`: immutable typed sequence tasks, bounded recipe DSL,
  exact goal/schema compatibility with lexical ranking, tri-path selection,
  trusted goal-derived verifier synthesis and mutation checks, independently
  specified audit banks, explicit fixture review, replay-gated admission,
  versioned prefix lineage and rollback, resource meter, frozen snapshots.
- `cognition/episodic_benchmark.py`: six-arm controlled ordered experiment,
  same provider contract and per-episode ceilings, acquisition/holdout
  separation, provider usage, trace and cumulative work evidence.
- `examples/episodic-benchmark-demo.py`: offline default, explicitly
  opted-in live adapter with host credentials, precise call ceiling and
  local fixture-review approval; no live calls executed in development.
- [Skill-first contract](SKILL_FIRST_ARCHITECTURE.md), compact reference
  summary, and 29 new tests. The original M0–M8 runtime is untouched.

## Verification

Python 3.12.16; Node.js v24.24.0; no new dependencies.

| Verification | Result |
|---|---|
| Preserved M0–M8 tests | 202/202 |
| M9 tests | 29/29 |
| Total unittest cases | 231/231 |
| Architecture diagnostic | Pass |
| Node bridge | Pass |
| Original offline transfer smoke | Pass |
| M8 full suite replay | Exact original manifest digest |
| M9 full evidence, fresh process | Byte-identical |
| Actual live LLM calls | 0 |

M8 reference digest remains
`62c8b305531fbeabe8b8b833f6f4d609000b2e8fd79e9fecd268681f5ca56650`.

Tests exercise invalid recipes, schema and budget constraints, missing and
incompatible checks, mutation challenges and known-good cases, rejected
and forged audits, exact review binding, admission atomicity, duplicate
rejection, lineage and rollback, frozen library restrictions, typed goal
compatibility despite fuzzy similarity, exact and composition selection,
single- and multi-attempt search, work charging and trace retention,
data leakage rejection, common input order, empty starting libraries,
fair conventional acquisition, locked novel composition, deterministic
evidence, live preflight, unknown usage abort/no retry, and distinct
resource dimensions.

## Frozen offline benchmark (seed 369)

80 acquisition tasks followed by 20 locked tasks per arm: **600 arm-episodes**.
The fixture is a deterministic local sequence surrogate, not a language model.
The prebuilt reference is an oracle/control, not a discovery arm.
All arms attained 100/100 verified completions, 20/20 locked completions,
and zero episode failures.

| Arm | All provider calls (simulated) | Input + output byte proxy | Charged local work | Acquired skills | Locked calls | Locked local work |
|---|---:|---:|---:|---:|---:|---:|
| Direct model | 100 | 30,917 | 1,253 | 0 | 20 | 252 |
| Direct reference | 0 | 0 | 1,953 | 0 | 0 | 392 |
| Conventional acquisition router | 8 | 4,308 | 8,015 | 6 | 1 | 843 |
| Full Rotor | 300 | 158,446 | 9,954 | 0 | 60 | 2,027 |
| Gated Rotor | 120 | 64,145 | 4,365 | 0 | 23 | 857 |
| Gated Rotor + VSCI | 3 | 1,572 | 8,034 | 6 | 0 | 854 |

Skill-first path allocation:

- Path A direct verified skill: 93 episodes.
- Path B composition: 4 episodes, including 1 novel composite goal on
  locked data.
- Path C discovery: 3 episodes.
- Six acquired skills, no locked library mutations.
- 3 simulated calls vs 100 direct-provider calls (97% reduction),
  and vs 8 conventional acquisition calls (62.5% reduction).
- 1,572 byte-proxy units vs 30,917 direct and 4,308 conventional.
- All-stream local work 8,034 vs 8,015 conventional, 1,253 direct
  provider-side verification proxy and 1,953 prebuilt reference.
- Locked local work 854 vs 843 conventional and 392 prebuilt reference.
  Skill-first uses more local work than conventional and prebuilt direct,
  while reducing provider calls.

**No measured architecture superiority.** The VSCI arm demonstrates
the expected structural reuse and reduced simulated calls in this
restricted workload, not an actual LLM performance, latency, cost or
intelligence advantage. No engineered crossover by episode index; the
fixed small initial curriculum and shared rule templates are limitations.

## Reproduction

Default `m9-fixture@1`, Python 3.12.16, seed 369:

`c202618165beef01d6909268bd96960e5a41389730bfbbd4c1e28eaae37eec31`

```sh
PYTHONPATH=src python examples/episodic-benchmark-demo.py --report ./m9-evidence.json
```

The compact [reference summary](../research/results/m9-reference-summary.json)
contains metrics, protocol, comparisons and evidence hash. Full canonical
per-episode traces are generated on demand. A second fresh process produced
identical evidence bytes locally. This is internal reproducibility,
not third-party validation.

## Critical limitations and next work

Typed goals are fixture-supplied; lexical ranking is not a learned semantic
matcher. The bounded recipe DSL and independent rule oracle only address
ASCII sequence transformations; all data is synthetic and correlated by
templates. The oracle is used for current-task verification even on the
locked stream, so completion rates are not blind raw prediction accuracy.
The deterministic provider internally invokes the reference for direct
answers and a fixed recipe table for proposals. The experiment labels
its usage in UTF-8 bytes, not actual tokens or money. The acquisition
reviewers are simulated. Library records are research-only and in memory.
Real provider evaluation, independent task design, broader tool contracts,
semantic applicability and authenticated review remain future research.

No production promotion, no base-model weight changes, no runtime contract
changes and no live calls by M9. The next step is a predeclared,
explicitly budgeted live experiment and more realistic independent tasks.
