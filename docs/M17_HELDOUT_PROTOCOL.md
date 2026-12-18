# M17 independent evaluation protocol — preregistration v1

Status: protocol proposal committed before independent task acquisition. No locked tasks have been acquired or evaluated. No promotion.

Baseline: M16 f16fb0e092362d74a2a7c7645f864954f4a51824.
Development harness: 8c603bcf9e8fee52f3eb7862132ca81e7fa2e33c.

## Freeze gate
Before acquiring locked tasks, pin solver, adapters, scoring code, dependencies, configuration, work definitions and protocol Git SHAs. The current scalar harness is not the final frozen solver. Require an independent author who has not seen solver implementation or development fixtures. Record provenance, author attestation, raw SHA-256, canonical task hash and split manifest. Exclude all historical M11–M16 task identities and development duplicates, including transformed equivalents where detectable. Keep locked outputs with an independent scorer, outside solver process. No tuning after opening; revisions require a new independently authored set.

## Evaluation
Use at least 36 fresh tasks across predeclared relational, compositional and transfer strata. Compare direct execution, flat synthesis, adaptive reuse, family transfer, hierarchy without reuse and hierarchy with reuse; additionally run pinned M11–M16 adapters on the same tasks. Current scalar proxy arms are not those historical adapters. Match resource ceilings, record abstentions and all failures. Count acquisition, qualification, candidate generation, evaluation, verification, repair, serialization and hashing; report wall time, CPU time, peak memory and modeled work separately. Include acquisition amortization and net cost. Offline default, no live LLM without explicit opt-in.

## Evidence and admission
Record per-task predictions before scoring, task and configuration digests, negative evidence and terminal chain anchors in an immutable manifest. Repeat in fresh processes and compare deterministic outputs; timing is separate. Report paired exact solve counts, paired uncertainty, and per-stratum results. Require positive paired improvement over strongest baseline and hierarchy without reuse, no regression on protected contracts, and net resource benefit before promotion. Report all arms regardless of outcome. Do not claim independence based solely on disjoint scalar inputs.

## Current limitations
The development harness models node visits and candidate checks, not all overhead. Family and hierarchical-reuse arms use a supplied scalar seed, not M16 families or recursive skill extraction. Locked scoring currently occurs in the same process. This protocol is a committed preregistration, not evidence that the final freeze gate has been satisfied.
