# M6 — Cognitive Inheritance and Evidence-Driven Capability Transfer

**AGI-G0 / TRINOESIS-369 — By PromptWorks**

## Contents

1. Research claim and preserved contracts
2. Bounded source capability discovery
3. Review, portable artifact and integrity
4. Explicit target approval and compatibility
5. Target execution and direct-access control
6. Evidence gate and lineage
7. Reproduction and limits

## 1. Research claim and preserved contracts

The Self-Similar Cognitive Composition Principle proposes that verified
reusable compositions can form portable capabilities. M6 tests a narrow,
falsifiable version: can a frozen, reviewed composition supply a target
with a task-solving workflow its existing configuration lacks, without
adding primitive permissions? The transferred recipe must improve over
the existing target and at least match direct access to the same
operations within declared tolerances.

M6 is isolated research code. It does not modify legacy
`CapabilityPackage`, `CapabilityRegistry`, `transfer_capability`,
`EvidenceLedger`, existing runtime, graph planner, provider interface,
compiler, bridge, tool grants, or TalentGenome contracts. It does not
promote, register, execute arbitrary code, or authorize production
capabilities. No rejected M4/M5 evidence is used as source evidence.

## 2. Bounded source capability discovery

The task family is active-record selection: accept strings in the
`status|identifier` format with exactly one separator, select active
records (case-insensitive, trimmed status), canonicalize identifiers
(NFC, trim, Unicode casefold, discard empty), deduplicate and sort.
Ignore malformed and inactive records. Answer keys are explicitly
labelled independently of the actual recipe execution.

The only local research primitives are:

| Operation | Typed local behavior |
|---|---|
| select_active | Parse two-field records and output active identifiers |
| normalize | NFC + whitespace trim + Unicode casefold, remove empty fields |
| unique_sort | Sort unique strings |

`Recipe` is an immutable tuple of distinct enum values, at most
three. There is no executable code, dynamic function registry, provider
call, network access, shell string or arbitrary operation in an artifact.
All primitives are fixed, implemented in local research code. The recipe
describes a small composition, not the model or the full canonical
PatternEngine. Its three pattern identifiers are validated metadata.

`TaskPartition` includes bounded immutable `EvaluationTask` rows,
dataset ID, domain, and declared author/reviewer identities. The source
development and validation partitions share a domain but have distinct
dataset IDs, authors, reviewers, groups and task/input fingerprints.
At least two groups per partition, up to 500 tasks per partition, and
4096 canonical UTF-8 bytes per input, answer and intermediate output.
Exact IDs/inputs and normalized collisions are checked; related
templates and semantic near-duplicates still need independent audit.

Source discovery compares all six permutations of the three primitives
on development only. Rank by group-macro accuracy, failures, repeat
consistency, charged work, then canonical recipe digest. Freeze one
winner before source validation; on validation compare the winner and
the predeclared conventional direct recipe. No target data is available
to the source discovery or review functions.

Source review eligibility requires sufficient source validation groups
(default six), minimum source accuracy of 95% for selected development,
selected validation and direct validation, no failures, consistency
threshold, and no accuracy regression against direct beyond tolerance
(default zero) or excess work beyond policy. This is eligibility for
an explicit research review, not permission to transfer or production
verification.

## 3. Review, portable artifact and integrity

A separate affirmative `SourceReview` binds capability ref, selected
recipe digest, source report digest, and exact compatibility-contract
digest (interface, roles, pattern metadata and source code ref).
Its declared reviewer must be distinct from both source partition
authors/reviewers. Freeze validates those bindings and **replays the
entire deterministic source experiment** with the original source
corpus and same per-run budgets. Report and recipe digests must match.
This extra source review replay is real work and is reported separately
in the demo.

`PortableResearchCapability` is a canonical, bounded, data-only JSON
artifact containing the complete recipe, versioned reference, fixed
interface ID, compatible roles, canonical pattern metadata, source
partition stamps, review and code reference. Stamps contain dataset
digest, declared metadata and task/group/exact/normalized input
fingerprints, not raw source answer keys. Fingerprints are integrity
and overlap checks, not anonymization.

Import requires an explicitly pinned expected SHA-256 digest. Reject
unknown fields, duplicate JSON keys, noncanonical encoding, unknown
primitives, altered review scope, incorrect digests and oversized
artifacts. An imported artifact has no permission to execute a runtime
capability. It carries no credentials, code, grant, or authority.

The receiver also requires the exact source report referenced by the
review. It checks canonical JSON, hashes, source plan, partition stamps,
recipe identity, expected trial counts and paired identities, recomputed
metric summaries, development ranking, source gate, bounds and
step-count evidence. This catches self-inconsistent claims but cannot
authenticate fabricated inputs, labels, identities or coordinated
rehashing. The source replay establishes reproduction for trusted
local source code; the receiving checks are not a digital signature or
external attestation.

## 4. Explicit target approval and compatibility

`ResearchTargetHost` declares host ID, target domain, compatible
role, supported interface, primitive grants, and existing recipe.
The target domain must be distinct from the source domain and match
the separately held-out target partition. Target author, reviewer,
and host ID must be distinct from source identities and source reviewer;
target host and target dataset author/reviewer also differ. Dataset
IDs/digests, groups, task IDs and exact/normalized input fingerprints
cannot overlap source partitions.

A separate affirmative `TargetApproval` must be supplied by the
research host, binding the exact artifact digest, host digest including
existing recipe/grant set, held-out target dataset digest, evaluation
policy digest and execution code reference. Approval metadata is
caller-declared, not authenticated production credentials. Approval
does not silently grant any new primitive or reuse an earlier
approval against a changed artifact, target, code ref, host or budget.
Before operation execution, check compatibility and grants covering
both complete recipes; no network, registry or runtime side effects.

## 5. Target execution and direct-access control

Freeze three arms on exactly the same target tasks and repeat seeds:

- **Target before:** execute the existing host recipe as declared.
- **Target after:** interpret the imported frozen source recipe, using
  the target's already-granted fixed primitives.
- **Direct access:** execute the predeclared conventional recipe
  using the same fixed primitives without importing a capability.

The same declared grants and per-trial operation/work ceilings apply
to all arms; actual work may differ. The direct recipe does not depend
on the source candidate or target labels. No target feedback rewrites,
re-trains, re-selects or promotes the source recipe.

Run actual local transformations, comparing final output to the
held-out task answer. Record every completed step, output, failure,
repeat seed and work charge. A unit represents one field visit per
primitive pass (minimum one even if the pass starts empty). Failure
charges the full work allowance; sorting, hashing, Python memory,
latency and monetary costs are not measured. No additional primitives
run after a per-trial budget failure. Preflight operation calls for
source discovery, source review replay and target evaluation separately
using the lower of the declared EvaluationPolicy max_calls and 10,000.
Target paired bootstrap work is also bounded at five million group
draws. EvaluationPolicy shortlist is unused.

Report source discovery and verification replay overhead separately
from target trial work. The direct baseline has no source search
expense. This tests the value of transporting composition, not
whether the source discovery algorithm is cheaper than an expert
who already knows the correct recipe.

## 6. Evidence gate and lineage

Use group-macro accuracy, task-trial accuracy, output repeat consistency,
failures, charged work, and paired group-resampling percentile intervals
from M3. The default research observation gate requires:

- At least 20 held-out target groups; this is not a power guarantee.
- No failures and required repeat consistency across all three arms.
- Target-after and direct-access accuracy at least 95%.
- Positive acquisition gain against target-before at least the declared
  minimum (default 0.05), with positive lower descriptive paired interval.
- No direct-access accuracy regression beyond the declared tolerance
  (default zero) in mean difference or lower interval, and no
  excessive work relative to direct access.
- The target did not already possess the exact imported recipe.

An observed transfer is not required to beat the direct control:
matching it tests portability of the missing recipe under equivalent
permissions. The threshold is a conservative descriptive gate, not a
formal noninferiority test or an independence/statistical significance
claim. Work increase versus the prior incomplete recipe is retained.

If all checks pass, retain `research_transfer_observed` and an immutable
`ResearchInheritanceRevision` with source ref, incremented target ref,
artifact/source/target evidence digests, target domain and host digest.
If not, return `research_transfer_not_observed` with reasons, without
a child revision. No registry is written. Both outcomes retain
`research_only=true`, `production_eligible=false`,
`execution_approved=false`, and `independence_verified=false`.
The original source artifact and target host remain unchanged.

## 7. Reproduction and limits

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 examples/cognitive-inheritance-demo.py --seed 369 \
  --code-ref "$(git rev-parse HEAD)" --output-directory ./m6-research-output
```

The optional directory is exclusively created; choose a fresh path for
each run. It contains source evidence JSON, a canonical
portable-research-capability JSON artifact, target evidence JSON, and
a research lineage revision JSON only if observed. Default run
requires no files, credentials, LLM or network. Identical offline
code ref, policy, seed, data and Python version produce the same
digests. The code ref is caller-declared, not signed. Keep reports
and fingerprints private if using sensitive data.

The fixture uses artificial source inventory and target library
catalog record identifiers. Their groups and fingerprints are disjoint
but their templates are very similar, public, hand-labelled and
generated by the same demo. The target's normalization-only prior
recipe is deliberately incomplete, while the direct control has the
same underlying operations as the transfer. Passing demonstrates
reuse of a previously missing **software composition in the defined
target**, not acquisition of new pretrained model parameters, general
intelligence, independent real-world cross-domain transfer, or a
capability unavailable to conventional software. A study with genuine
domain shift, independently stewarded tasks and host-authenticated
approvals remains necessary. The current prototype supports a single
enumerated interface; no production capability promotion follows.
