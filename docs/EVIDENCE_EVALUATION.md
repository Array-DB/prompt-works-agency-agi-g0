# M3 — Evidence-Driven Evaluation / Testing-Framework

**AGI-G0 / TRINOESIS-369 — By PromptWorks**

## Contents

1. Evaluation contract
2. Split and selection
3. Metrics and evidence gate
4. Offline text-processing experiment
5. Run and reproduce
6. Limits and future work

## 1. Evaluation contract

The isolated `pwagig0.cognition.evaluation` module supplies the research
evaluation layer for M2 proposals. It does not replace the original
`pwagig0.rotor.EffectoMotor`, the runtime PatternEngine, G0 router,
capability registry, approval checks, bridge, compiler or transfer pipeline.

- Freeze an immutable incumbent, finite set of M2 compatible proposals,
  dataset, controls, explicit policy, adapter identity and code reference
  into a canonical plan hash before trial execution.
- Reproduce every proposed transformation against the incumbent. Reject
  stale/altered proposal records and duplicate content. Require one
  incumbent and at least one conventional direct baseline.
- Use only an explicitly trusted offline adapter. It receives an arm,
  tuple of input strings, paired trial seed and work allowance, never the
  expected outputs, split name or group metadata. Do not bind arbitrary
  model output, candidate code or runtime capability handlers to it.
- Store trial outputs, correctness, charged work, failure types, group,
  repeat and seed, plus metrics, candidate/configuration/proposal hashes,
  dataset hash, split groups, plan, code ref and Python version in
  canonical evidence JSON. Hash the entire report for integrity.
- A report is an unsigned research artifact, not authenticated evidence or
  permission. The gate can at most make a result eligible for review.

## 2. Split and selection

Tasks have immutable inputs and executable exact-match answer keys.
Group IDs declare shared provenance. The seed-keyed hash of each group
determines approximately 60/20/20 development, validation and test by
group count, with at least two groups per partition and ten groups for
automatic splitting. Exact input duplication and duplicate IDs are
rejected; a sorted NFC/trim/casefold fingerprint flags cross-group
collisions (including within a partition). This is only a conservative
text-family screen; group assignment and broader near-duplicate detection
must be independently audited for real datasets.

| Partition | Purpose | Arms |
|---|---|---|
| Development | Rank and shortlist | All candidates and controls |
| Validation | Fix selected candidate and strongest validation control | Shortlist plus all controls |
| Test | Final paired comparison, no re-ranking | Exactly selected candidate plus all controls |

Ranking is deterministic: higher group-macro accuracy, fewer failures,
higher output consistency, lower mean work, then lexical arm ID. The
procedure selects exactly one candidate before the first test adapter
call. It never uses test metrics to update configurations, policies,
weights or shortlist. A failed gate does not generate another proposal.

All arms share the same task-specific repeat seeds and per-trial
allowance. There are 2–5 repeats, 3–16 arms, at most eight shortlisted
candidates, at most 2,000 tasks and a caller-supplied call ceiling
(up to 100,000). Before any adapter call, check the exact planned call
count and a five-million bootstrap group-draw ceiling across controls.
No retries. The adapter must enforce its own work allowance during
execution; the evaluator rejects invalid/over-budget returned results.
This bounds the bundled fixture, not arbitrary trusted Python callbacks.

## 3. Metrics and evidence gate

For group g, let a(g) be the fraction of correct repeated trials. Primary
accuracy is the mean of a(g) over groups, so large groups do not dominate.
Also report micro task-trial accuracy; errors remain incorrect.

Reliability is the fraction of tasks whose repeat outputs all complete
and are identical. A consistently wrong answer is reliable by this
definition, not accurate. Work is the mean and total charged adapter
units per trial. Failures are conservatively charged the full allowance;
do not interpret these charges as observed wall time or money.

For each fixed comparison on test, compute paired group differences
d(g) = candidate a(g) - baseline a(g). Mean d(g) is the paired gain.
Seeded group-resampling percentile intervals (2.5/97.5 percentiles,
2,000 draws by default) describe uncertainty in paired differences if
groups are exchangeable and independent. They are descriptive and not
multiplicity-adjusted or a significance test. Degenerate intervals on
small, synthetic or identical-template samples are not proof of
generalization.

Default gate requires all of:

- At least 20 held-out groups (not a statistical power guarantee).
- No candidate or control failures and repeat reliability of 1.0.
- Candidate accuracy gain at least 0.05 and lower paired interval
  bound strictly positive against **every** declared control.
- Candidate mean work no greater than any declared control.

The M3 gate intentionally demands accuracy improvement at no greater
proxy cost; equality or a cost-only improvement does not currently
qualify. Policy thresholds are explicit in the report. If all checks pass,
return `review_eligible`, otherwise `not_eligible` with reasons. In both
cases `execution_approved` is false. No registry or graph mutation occurs.
A scientific study must preregister its own adequately powered thresholds,
protocol, resource units, controls and confirmatory evaluation.

## 4. Offline text-processing experiment

The fixture uses 30 artificial record families, two cases each. Produce
a sorted unique list after trimming whitespace, Unicode casefolding, and
discarding empty strings. Hand-labelled expected outputs are independent
of the adapter's output. No LLM is used. The declared M2 pattern labels
map to fixture-only operations:

- planning: trim fields;
- rag: casefold fields;
- reflection: filter empty fields, deduplicate and sort.

The static incumbent deliberately uses reflection → planning → rag.
Every other permutation is generated via M2 recomposition. This
incumbent is intentionally weak, so the strong conventional control
uses the same primitives in a single fused conventional pass.

One charged work unit is one field visited in a primitive pass. Sorting,
hashing, Python overhead and memory are not measured. The conventional
direct control uses one field pass; the successful recomposition uses
three. Report selection calls as well as held-out work. The cube topology
and capability placement are not executable mechanisms in this fixture;
it evaluates pattern order, not graph routing or geometric intelligence.

## 5. Run and reproduce

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 examples/evidence-evaluation-demo.py \
  --seed 369 --code-ref "$(git rev-parse HEAD)" --report m3-evidence.json
```

The optional report file is created exclusively (never overwritten).
Use a new report path for another run. Same dataset, code ref, adapter,
policy, environment and seed produce identical evidence JSON and digest.
The code ref and adapter ID are caller declarations, not authenticated
attestations. Use the actual checked-out commit and archive the dataset
and implementation for external reproduction. The default example code
ref is a fixture version label.

## 6. Limits and future work

The current task families are very similar synthetic templates and test
labels are public in source, not a secretly locked or independent set.
The evaluator does not enforce sandboxing, hard wall-time, model tokens,
real monetary costs or adapter honesty. Do not repeatedly tune on this
example test set. Real evaluation requires independent dataset stewardship,
provider/model identities, audited budgets, unbiased controls including
random and greedy search under equal evaluation budgets, ablations,
domain shift and transfer tasks, and latency/token/cost measurements.
Effecto opposition and Lazy Eight scheduling remain research hypotheses;
the original six Effecto operation contracts are unchanged. No learning,
trained weight updates, model training, autonomous code execution or
activation is implemented by M3.
