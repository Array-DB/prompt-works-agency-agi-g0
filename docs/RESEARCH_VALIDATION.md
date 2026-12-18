# M8 — Independent Research Validation, Reproducibility and Architectural Benchmarking

**AGI-G0 / TRINOESIS-369 — By PromptWorks**

## Scope and scientific status

M8 supplies an executable, offline replication package for the existing M3–M7
experiments, plus a fixed architectural comparison on externally published
data. It preserves all earlier runtime contracts. M0–M2 remain covered by
their original contract tests; the existing runtime and provider integrations
are not altered.

Three different claims must not be conflated:

1. **Internal reproducibility:** identical code, source, environment and protocol
   produce byte-for-byte identical canonical evidence on repeat execution.
2. **External input provenance:** data originated from a pinned, independently
   published source. The task construction is still project-authored.
3. **Independent scientific validation:** someone not involved in development
   chooses or adjudicates unseen tasks, verifies the protocol, runs the
   experiments, and reports results independently.

M8 provides (1) and a bounded example of (2). It enables (3), but does not
claim an outside reviewer, third-party replication, hidden test labels,
or externally established AGI performance.

## External input benchmark

The [public-domain tzdb 2025b source](../research/data/README.md) contains 312
timezone identifiers and country-code fields. The original source bytes are
vendored and verified against a pinned Git blob and SHA-256. Two whitespace,
case, duplicate or empty-field variants per zone yield 624 tasks. Expected
answers derive from the two original source fields, without calling a tested arm.
Groups are timezone identities; related variants stay in the same split.
No current time calculations or real calendar behavior are evaluated.

| Partition | Groups | Tasks |
|---|---:|---:|
| Development | 188 | 376 |
| Validation | 62 | 124 |
| Test | 62 | 124 |

The seed-369 M3 synthetic experiment already selected
`rotor-planning-rag-reflection`. M8 predeclares this exact candidate before
running the tzdb data. Candidate search is disabled for this external
comparison: the M3 evaluator receives only the frozen candidate and the
original static cube and direct canonicalization controls. All three execute
the same task inputs, repeats, trial seeds and work ceiling. The M3
development/validation/test protocol and its evidence gates are preserved.
The derived tasks are a constrained text-normalization workload, not
timezone reasoning or a general-intelligence benchmark. Zone-level grouping
does not ensure independence across related geographical regions, and the
published inputs are not a private blind test.

## Fixed benchmark suite

| Artifact | Benchmark and original controls |
|---|---|
| m3-fixture.json | Original synthetic Rotor selection vs static cube and direct canonicalization |
| m3-tzdb.json | Frozen Rotor candidate vs static cube and direct canonicalization on tzdb-derived tasks |
| m4-plasticity.json | Evidence-driven graph changes vs incumbent and empirical control |
| m5-deterministic-provider.json | Graph-bound prompts vs direct model-only, conventional and static workflows using a deterministic local provider |
| m6-source.json | Source recipe discovery and frozen source validation vs direct recipe |
| m6-portable.json | Data-only portable capability artifact |
| m6-target.json | Target before/after vs direct access under unchanged grants |
| m7-assembly.json | Recursive multimodal assembly vs shallow and flat controls |

Each experiment uses the original evaluator, data and policy except the
explicit new tzdb comparison. Every artifact is produced twice. Manifest
records first and replay hashes, exact equality, protocol, environment,
external provenance, per-lane metrics and original gates. M6's source
review fixture is not independently authenticated and its observed
transfer remains research-only. The M5 local provider is not a real LLM.

Each cost measure remains in its original unit; field visits, byte proxies,
transport work and synchronization work must not be added into one aggregate
score or interpreted as actual latency, token billing or cost. No meta-analysis
of these heterogeneous fixtures is performed. A second execution seed is a
sensitivity check, not an additional independent data sample.

## Verification protocol

1. Obtain the exact code revision and manifest digest from a trusted source;
   verify the pinned input corpus provenance and checksum.
2. Install Python 3.11+ and use the exact Python version of the reference
   manifest if requiring byte-for-byte equality. No extra dependencies,
   network credentials or live API calls are required.
3. From the repository root, reproduce:

```sh
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python examples/research-validation-demo.py \
  --code-ref m8-fixture@1 --output-directory ./m8-evidence
```

4. Verify evidence in a fresh process, with an independently obtained digest:

```sh
PYTHONPATH=src python examples/research-validation-demo.py \
  --code-ref m8-fixture@1 \
  --verify-directory ./m8-evidence \
  --expected-digest 62c8b305531fbeabe8b8b833f6f4d609000b2e8fd79e9fecd268681f5ca56650
```

The example digest corresponds to Python 3.12.16 and the default
execution/split seeds. For another version or protocol, generate and review
a new manifest; canonical reports include environment information.
The [reference manifest](../research/results/m8-reference-manifest.json)
contains expected hashes, not the full generated trial files. The demo
writes all eight complete artifacts and a canonical manifest to an
exclusive new directory. A verification attempt checks the exact file set,
bounded regular files, canonical JSON, expected manifest SHA-256 and
every artifact hash, then reruns the original experiments. A self-consistent
fabricated summary does not match the recomputed bundle. Hashes are not
signatures or reviewer authentication; a caller-supplied code ref is a
recorded label, not a proof of the executing revision.

For a separate frozen execution seed (external split stays identical):

```sh
PYTHONPATH=src python examples/research-validation-demo.py --seed 963 --split-seed 369
```

Do not reselect the best seed or combine repeated trials as independent
samples. A mismatch fails the CLI verification; investigate rather than
overwrite or suppress it. Evidence generation is local and sequential;
interrupted exports must be discarded or retained explicitly as incomplete,
not overwritten.

## External reviewer handoff

The reference manifest is a review starter, not a certificate. An
independent reviewer should:

- Record exact source commit, reviewed code ref, dataset provenance and
  manifest digest separately from the developer.
- Freeze a task suite (or independent labels), grouping/deduplication
  criteria, resource ceilings and statistical hypotheses before running.
- Check candidate identity, equal-resource controls and failure charging;
  challenge the fixed workflow with realistic tasks and stronger baselines.
- Check all trial traces, bootstrap assumptions, sample dependence,
  multiple comparisons, and environment differences.
- Reproduce local hashes where applicable, report disagreements, real
  latency and incurred provider costs only if actually measured, and
  publish positive, null and negative outcomes.
- Publish a separate signed or otherwise authenticated review report, with
  reviewer identity, conflicts of interest, corrections and scope.

No artifact or reviewer declaration automatically authorizes runtime
execution or production promotion. The current manifest deliberately
records `independent_review_completed=false`,
`architecture_superiority_established=false` and
`execution_approved=false`.

See the [M8 development report](M8_DEVELOPMENT_REPORT.md) for measured
results. Strong external research, actual provider experiments and
production hardening remain future work.
