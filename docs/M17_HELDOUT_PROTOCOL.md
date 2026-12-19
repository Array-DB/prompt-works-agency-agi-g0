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

## Revision v2 — pre-acquisition engineering checkpoint (2026-12-18)

This addendum supersedes the older implementation-status notes above; the
independence and no-promotion requirements remain unchanged. No independently
authored locked M17 tasks have been obtained or scored.

- Six native ARC controls and fourteen pinned historical adapters are implemented.
  The common ceiling is modeled grid work, not equal physical compute. Historical
  M11 retains its prescribed candidate limit; warm arms conservatively receive
  the full shared setup cost. Wall/CPU measurements and process RSS high-water
  marks are reported separately and excluded from deterministic evidence.
- The adaptive control uses the M15 calibrated selector. The hierarchical-reuse
  control replays source evidence, records a training counterexample, preserves
  an ancestor closure and searches for a residual graph, verifying every target
  demonstration before query prediction. Intermediate values are hypotheses
  derived from certified graphs, not independently labeled subproblem evidence.
- The pinned CLI now uses a subprocess that receives development labels and
  locked training views/queries only. Historical adapters retain their interfaces
  with fixed synthetic dummy outputs; all dummy-derived locked scoring fields are
  removed. The parent writes a new prediction artifact, verifies its anchor,
  and scores against actual labels. This standard process boundary is not an
  operating-system sandbox or independent custody: the custodian must ensure
  locked answers are inaccessible to the predictor, including via its filesystem.
- Canonical identity ignores optional display names and pair ordering. Exact
  historical hashes and task IDs are rejected; color-renaming, geometric
  equivalence, near duplicates and semantic group equivalence still require
  independent review. Solver pins bind Python sources, available project/lock
  files, this protocol and M17 workflows; pin the actual interpreter/build
  environment separately (the project has no declared runtime dependencies).
- The scorer reports 20 exact solve counts, 19 paired comparisons against
  hierarchical reuse, and exact two-sided discordant-pair tests. These are
  descriptive, not corrected for multiple comparisons or a promotion decision.
  The independent custodian still must specify strata, report each stratum and
  pre-register multiplicity/uncertainty criteria before evaluation.

### Custodian execution

1. Freeze a clean M17 commit and environment; compute the solver pin:
   `PYTHONPATH=src python -c "from pwagig0.m17_provenance import solver_pin; print(solver_pin('.')[0])"`.
2. Obtain at least 24 development and 36 locked tasks from an independent author
   who has not inspected solver code or development fixtures. The currently
   implemented loader requires exactly 24 exploratory tasks and at least 36
   locked tasks. Maintain an attestation, strata, provenance and separate answer
   custody; pin the manifest's raw SHA-256. Each entry has a lowercase
   alphanumeric id, split (`exploratory` or `locked`), and the two
   `task_pin` hashes; files are named `<id>.json`.
3. With the verified repository available and labels in scorer custody, run
   `PYTHONPATH=src python -m pwagig0.m17_benchmark_entry --help` for the
   pinned entry point. Supply repo, dataset, solver pin, manifest pin, new
   prediction artifact and new report destinations. Never overwrite artifacts.
4. Repeat with distinct hash seeds and compare prediction artifacts and scored
   evidence digests, not physical telemetry. Archive both results, every arm,
   negative evidence, and the environment pin. The historical M16 fixture smoke
   is strictly an engineering test and cannot substitute for this evaluation.
5. Reject admission unless independent, paired, resource and protected-contract
   gates are satisfied. M17's current admission function remains rejected.

## Revision v3 — isolated measurement and labeled-prefix gate (2026-12-19)

This revision was prepared before any independent M17 locked task acquisition.

- For the pinned evaluation CLI use `--isolated-physical`. Each native or
  historical arm-task episode runs in a fresh Unix child with a common
  60-second parent-wall ceiling and 30-second kernel CPU ceiling; shared
  acquisition and each calibration phase have 300-second wall and 240-second
  CPU ceilings. The prior modeled-work ceiling remains in force. A physical
  timeout or failed child aborts the run rather than fabricating a score.
  The historical benchmark CI exercises this mode for both hash seeds.
- Report the sum of child episode CPU and parent-observed wall time for each
  arm, the maximum child RSS over its locked episodes, and the separately
  measured setup phases. For conservative standalone warm-arm comparisons,
  charge full shared setup, as with the modeled-work ledger. Peak RSS includes
  memory inherited on fork, and wall time includes process/IPC overhead.
  Child CPU and RSS snapshots precede result serialization; the parent scorer
  and final report serialization are not charged to each arm. No hard memory
  ceiling is enforced. These are matched ceilings, not equal realized compute.
- Labeled prefix certificates require replay of a certified source ancestor
  closure on at least three disjoint, explicitly labeled intermediate
  demonstration groups. Qualification rejects duplicate IDs, overlapping exact
  demonstration inputs, invalid labels and wrong ancestors. Replay a certificate
  under the target's remaining work budget; deny transfer for target overlaps,
  missing certificates or changed anchors. Source graph certification alone is
  not independent intermediate evidence.
- The pinned CLI opts into strict prefix policy: unlabeled residual transfer is
  disabled. The native API accepts a tuple of replayable prefix certificates;
  the CLI currently does not ingest an external certificate bundle. A future
  custodian must supply such a bundle through the native API and extend the
  frozen manifest/entry point before claiming independently qualified transfer.
  No labels generated by the solver developer count as independent.
- Historical fixture replay deliberately keeps the previous exploratory transfer
  policy, allowing exact reproduction of the existing reference evidence. It
  does not satisfy the independent evaluation gate.

Freeze candidate source/config/protocol content with `solver_pin` after this
revision. Pin the interpreter/OS image and the exact physical policy
separately before acquiring the independent corpus. Do not select or tune
the source on any independent locked outcomes.
