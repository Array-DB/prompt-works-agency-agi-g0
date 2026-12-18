# M16 — Abstract Cognitive Representations and Verified Cognitive Families

## 1. Research hypothesis

Verified skills can sometimes be abstracted into a typed shared rule with
variable parameter slots. Family-level transfer may reduce search and improve
coverage even when a particular source graph cannot be statically reused.
Structural similarity or successful demonstration replay is not a proof of
general intelligence, semantic equivalence, or generalization.

## 2. Bounded representation and relational abstraction

A verified member is an unchanged M14 `VerifiedTalent` with its exact source
demonstrations and content-addressed evidence. The M16 implementation supports
linear graphs with an unchanged typed prefix and either a final binary panel mask
or a final constant-factor tile,
stretch, or alternating mirror-tile rule; it also recognizes same-mode spatial
repeat/stretch operation sequences. Nonidentity replication palettes, mixed replication modes, mask tiles, dynamic
factors, and fork/join templates are out of scope.
Restricted identity lookup tables are relaxed only as a **hypothesis**; the
normalized representation must replay all source demonstrations. Unseen
palette behavior of the original program need not be equivalent.

For at least two distinct source task IDs and distinct demonstration-set
digests, require equal normalized prefix and mode, and at least two different
observed integer parameter tuples. If every member has the same factor on an
axis it is fixed; otherwise that axis becomes a parameter bounded to 1..30.
Normalization and anti-unification preserve the typed mode and graph topology.
The graph is still capped at three nodes. Variable axes do not assert that
every admissible parameter combination generalizes.

For binary panels, anti-unify a common split convention and typed prefix across
verified occupancy-mask programs. An axis can vary only when source members
show axis variation, and the categorical logic slot is restricted to observed
operators (AND, OR, XOR, left-only or right-only). Target demonstrations must
expose all four Boolean occupancy states and two distinct output labels, with
one uniquely consistent logic and axis. Infer the two-label map directly from
the complete truth table; reject ambiguity and contradictory states. No color
identity is assumed for the mask. A novel parameter combination is an unseen
axis/logic pair. Bounded truth-table consistency checks are work-metered; each
family fit submits at most one executable graph candidate.

On a target training view, execute the prefix, infer constant factors from
integral target/intermediate dimension ratios, enforce fixed axes and bounded
dimensions, then compile the existing relational DSL and replay every target
demonstration. Neither query inputs nor query outputs select the family or
factors. The target certificate points to the SHA-256 family certificate, whose
body contains the typed skeleton, observed factors, fixed-axis constraints,
source artifact digests and canonical source group digests. Source and target
replay are separately metered. Reordered or repeated demonstrations do not
provide duplicate support; self-source targets are excluded.

## 3. Qualification and negative evidence

The family is structural-replay verified, not promoted. Qualification on a
disjoint development calibration split requires at least three distinct
demonstration groups and >=80% exact query success on novel parameter tuples.
Duplicate votes and unknown family IDs are rejected. The qualification policy
is frozen before locked execution. This is a conservative empirical filter,
not a statistically calibrated posterior; three groups are weak evidence.

An offline ungated ablation tests the same proposals without qualification.
A family-first attempt consumes at most one quarter of the common work/proposal
budget, retains exact task-local rejected family hypotheses, and falls back to
the unchanged M15 selective selector with **remaining** work and proposals.
Invalid source certificates and work exhaustion are not deterministic target
counterexamples. No held-out query results enter source discovery, qualification
or negative memory. Source identity, family evidence and target lineage are
retained in the full evidence and may be deterministically reconstructed.
None grants production execution authorization.

## 4. Independent evaluation and representation transfer

The original ARC-AGI source commit is pinned; 24 fresh development tasks are
split into 12 acquisition and 12 calibration tasks. Thirty-six fresh original
evaluation tasks are locked. Selection uses source metadata alone before
retrieval; all prior M11–M15 file paths, task IDs and Git blob identities are
excluded. Raw SHA-256, Git blob SHA-1, lengths, upstream identity, license and
manifest pin are checked again by the loader. Public tasks are independently
authored, not a secret benchmark or external independent audit.

All warm arms share the same frozen verified bank (prior M15 development-only
acquisition and first 12 fresh development tasks, supplemented in fixed milestone/path
order from pinned M11–M14 development manifests until the 16-skill cap). No earlier
evaluation task is used for acquisition. Compare M11–M15 and M16
qualified/ungated family-first arms. Shared ceiling is 2,000,000 modeled work
units and up to 320 proposals per task (unchanged M11 legacy cap 91); query
execution and replay count against work. Modeled units differ from actual
latency/tokens/dollars; hashing, Python/control overhead and one-time acquisition
are not in per-task meters. Acquisition, induction and calibration are reported
separately. No live LLM calls.

A separate, author-controlled positive and negative probe encodes bounded
categorical sequences losslessly as one-row grids with an explicit vocabulary.
It transfers a horizontally repeating family learned from two-dimensional
matrix examples to sequence tasks. This is transfer across representations
within a common computational abstraction, not independent evidence about
language, unrelated domains, or AGI. Sequence labels and test tasks are
hand-authored for the mechanism; they never enter the ARC bank/qualification.

## 5. Gates

A portfolio improvement requires strictly greater exact held-out accuracy than
every prior arm and no paired baseline losses. A family transfer requires at
least one novel-parameter exact family solve, no losses against prior arms, and
either unique accuracy improvement or equal M15 selective accuracy with less
task work. These are review-only gates, not production admission. The ungated
reference is diagnostic only. Independent cross-domain promotion remains
rejected until externally authored domain-separated evidence exists.

## 6. Reproduction

```bash
PYTHONPATH=src python -m unittest discover -s tests -p test_cognitive_families.py -v
PYTHONPATH=src python examples/cognitive-families-demo.py --report /tmp/m16-evidence.json
```

See the development report for measured results and evidence pins.
