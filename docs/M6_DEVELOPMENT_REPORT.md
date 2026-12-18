# M6 — Cognitive Inheritance development report

**AGI-G0 / TRINOESIS-369 — By PromptWorks**

Base: M5 development commit `2d629dab5ff02fbb6cb552f1ca39c28dbb15c4dc`,
tree `be304fe355c76ee089ef607ca8f8f98ec0ee5b1d`. M5 GitHub tests
succeeded; local M0–M5 baseline 131/131.

## Delivered

- `cognition/inheritance.py`: immutable bounded primitive recipes,
  distinct source and target partition metadata/fingerprints, finite
  source discovery and held-out validation, source review and actual
  replay, strict portable data-only artifact, source-evidence integrity
  cross-checks, exact host/role/interface/grant and approval validation,
  actual target-before/after/direct execution, paired evidence gate,
  and research-only next-version lineage.
- `cognition/inheritance_fixture.py`: artificial inventory source
  and library catalog target corpora with explicit independent-of-run
  answer labels. No rejected M4 or M5 evidence adopted.
- Runnable demonstration with optional exclusive output-directory
  export of source report, portable artifact, target report and
  research lineage record.
- [Cognitive Inheritance specification](COGNITIVE_INHERITANCE.md).
- 23 new contract tests.

## Local verification

Python 3.12.16; Node.js v24.24.0; no new dependencies.

| Verification | Result |
|---|---|
| M0–M5 tests | 131/131 |
| M6 tests | 23/23 |
| Total unittest cases | 154/154 |
| Architecture diagnostic | Pass |
| Node bridge example | Pass |
| Existing offline transfer smoke | Pass |
| Real LLM calls / registry writes by M6 | 0 |

Tests cover source candidate ranking and frozen validation, source review
binding/replay, held-out source failure, dataset group/identity/input
leakage, strict canonical artifact roundtrip and tampering, foreign or
self-inconsistent source reports, target approval (artifact, host,
dataset, budget and code ref), grants/role/interface compatibility,
budget preflight and per-trial failures, deterministic actual execution,
direct-control equivalence, already-present capability, insufficient
target evidence, and lineage/version constraints.

## Source discovery (seed 369)

Source inventory domain: 24 development tasks (12 artificial groups)
and 16 source validation tasks (8 artificial groups). Two repeats.
Six candidate permutations. Development evaluates 288 task trials;
freeze selected recipe before validation (64 trials with direct
control). 352 total source trials and 1,056 primitive calls.

Selected recipe: select_active → normalize → unique_sort.
Selected and direct held-out source performance both 32/32 correct,
100% accuracy. Source gate: research review eligible. Separate declared
source host review binds the exact recipe, compatible roles, pattern
metadata, code ref and evidence. Replay repeats the 1,056 primitive
calls and verifies identical digest. A frozen canonical artifact
(version `active-record-selection@1`) is strictly imported against
its expected digest. No source raw answer keys or executable code are
embedded in the artifact.

## Independent-partition synthetic target experiment

Target library catalog domain: 40 artificial tasks, 20 distinct
families, never passed to source discovery or review. Distinct declared
authors, reviewers, host, dataset IDs, task IDs, groups, and exact/
normalized input fingerprints. Actual external independence is not
verified. Two repeats; same three primitive grants and work/call
ceilings for all arms.

| Target arm | Correct trials | Group-macro accuracy | Repeat consistency | Mean field visits | Total work |
|---|---:|---:|---:|---:|---:|
| Target before (normalization only) | 0/80 | 0% | 100% | 6 | 480 |
| Target after (imported recipe) | 80/80 | 100% | 100% | 13 | 1,040 |
| Direct access (predeclared conventional recipe) | 80/80 | 100% | 100% | 13 | 1,040 |

Actual primitive calls: before 80, after 240, direct 240: 560 total
across 240 target trials. Total discovery + replay + target calls:
2,672. The direct control does not need the source search or replay.
All three target arm task outputs were scored against explicit labels;
no failed primitive calls. Before was consistently incorrect. Source
artifact and target host/grants remain unchanged.

Paired target-after gain vs target-before +1.0, descriptive interval
[1.0, 1.0]; charged work ratio 13/6 = 2.1667. Paired gain vs direct
0.0, interval [0.0, 0.0], cost-proxy ratio 1.0. Degenerate intervals
reflect repetitive synthetic templates, not uncertainty-free population
inference. Extra work and source search cost mean no demonstrated
efficiency gain versus conventional software.

**Gate: research_transfer_observed.** All predeclared research
checks pass in this fixture, including the 20-group threshold.
An immutable research lineage record links
`active-record-selection@1` to `active-record-selection@2`.
No production eligibility, registry write, execution approval or
automatic promotion. The target acquired a previously absent
composition within the specified normalization-only configuration, not
new tools or foundation-model intelligence. Direct access already
solves the task exactly, demonstrating portability rather than a
superior algorithm.

## Reproduction

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 examples/cognitive-inheritance-demo.py --seed 369
PYTHONPATH=src python3 -m pwagig0.cli doctor
PYTHONPATH=src node examples/node-bridge-demo.mjs
PYTHONPATH=src python3 -m pwagig0.cli demo-transfer --workspace ./demo-output/m6-fresh-run
```

Use a fresh workspace for the existing transfer smoke.
Use `--code-ref "$(git rev-parse HEAD)" --output-directory ./m6-research-output`
to create commit-identified evidence and an importable data artifact
(exclusive creation). Digests include the declared code ref and Python
version where applicable.

Default fixture-version digests (Python 3.12.16, seed 369):

- Source evidence: `aa53a0f6f41c1be2136b2f53c5a32192323b1b734b403893a8b269e8c39bb049`
- Portable artifact: `98c20784221d7bbf374029851541592ffbe49e74bad2ae71d3966642905d4d80`
- Target evidence: `8ad6dceaf55dedfe8faf8621985954d3eb84d97f0a9c2c33783e160f44b7a7fa`

## Next milestone

M7 should test bounded recursive assembly and synchronization using
compatible typed interfaces, measured coordination overhead, strict
depth/expansion/resource limits and independent evaluation. Multimodal
providers and actual cross-domain transfer evidence remain unverified.
The M6 public synthetic demonstration is not independent research
validation or production permission.
