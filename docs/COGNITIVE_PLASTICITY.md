# M4 — Evidence-Driven Cognitive Plasticity

**AGI-G0 / TRINOESIS-369 — By PromptWorks**

## Contents

1. Research contract
2. Development-only observations and update rule
3. Bounded proposals and conventional control
4. Held-out evidence gate
5. Research Talent Genome lineage and rollback
6. Reproduction and limitations

## 1. Research contract

M4 introduces an isolated, dependency-free research layer above M1's
immutable `WeightedCapabilityMatrix`, M2's immutable configuration and
M3's grouped datasets, repeat metrics, evidence JSON and paired intervals.
Existing M0–M3 modules, runtime, PatternEngine, G0 router, Effecto Motor,
compiler, permission checks, TalentGenome and bridge are not changed.

Only existing explicitly allowlisted undirected spatial edges inside the
incumbent's planning scope may change preference. No node, endpoint,
topology, cost, descriptive relationship, assignment, role, pattern,
policy, or planning authority changes. Original edges and references
remain intact in the source snapshot. New snapshots are proposals only.

These preferences are fixed-point graph routing parameters, **not**
synaptic weights of a pretrained LLM. They are learned from the
instrumented synthetic identity-transport task family, not inferred from
neural activity or general problem-solving.

## 2. Development-only observations and update rule

The M4 experiment requires M3's immutable grouped dataset, with exact
input-equals-output labels for identity transport. Its trusted adapter
takes a canonical undirected edge key, input tuple, paired seed and work
allowance. It receives no expected label, partition or group metadata.
In this fixture the desired transformation is identity, so the input
itself defines the answer; identity transport is not an intelligence task.

Probe each adaptive edge independently on every development task, using
the original task input at every edge. Count success only when the
completed edge output equals the answer. Infrastructure failure or
invalid/budget-violating output rejects the entire update; a completed
wrong answer is a measured semantic failure, not an infrastructure error.
This avoids assigning final route failures to all of its edges.
Observations are not asserted to generalize to other adapters or domains.

For edge e and development group g, define success rate

```text
p(e,g) = correct completed edge probes / probes in group g
target_bp(e) = floor(10000 * mean_g p(e,g))
delta(e) = clip(trunc_toward_zero((target_bp(e)-old_bp(e)) * rate_bp/10000),
                -max_step_bp, +max_step_bp)
proposed_bp(e) = old_bp(e) + delta(e)
```

Group macro averaging prevents large groups from dominating.
Exact rational arithmetic avoids floating-point rounding in the update;
all weights lie in [0, 10000]. The default learning rate is 5000 bp
(0.5), per-edge step cap 2000 bp, and aggregate L1 change cap 8000 bp
(the latter is a sum of basis-point distances, not a probability).
No-change or aggregate-cap violations reject the whole proposal;
no partial changes are applied.

Canonical development evidence binds the source configuration, development
task digest, policy, adapter ID, code reference and every probe outcome.
A changed edge gets a `research:m4:<digest>` reference derived from this
evidence and the edge endpoints, preserving existing references.
Only the development partition determines the proposed weight changes;
validation/test data do not enter this evidence hash. The full report
separately hashes the entire dataset to identify the evaluation plan.

## 3. Bounded proposals and conventional control

- Explicit nonempty adaptive set of at most 16 existing edges.
- At least three development groups by default; M3 split checks remain
  authoritative. Caller group IDs and near-duplicate screening are not
  independent attestations.
- Preflight the exact probe count plus worst-case held-out hop calls
  (three arms, existing route hop ceiling, shared repeats).
  Cap total adapter calls at the lower of the policy ceiling and 10,000.
- Each probe and route trial has the M3 work-unit allowance. M4 additionally
  caps canonical text input/output per hop to 4096 characters.
  No retries. Invalid results are recorded and charged conservatively.
  The paired bootstrap also has a five-million group-draw bound.
- Candidate uses the exact same M1 objective
  `score = 10000 * cost_units + (10000 - weight_bp)` with unchanged
  search, G0, raw-cost, hop and state ceilings.
- The conventional control uses raw observed group success weights
  (without the bounded update step), with the same observations,
  scope, topology, planner and per-task budgets. Its scratch snapshot is
  a comparison control, not an adaptive proposal or registered evidence.
  It gets no extra probes or automatic activation.

The selected M4 policy is fixed before trials. M3's shortlist option is
unused: there is exactly one proposed candidate. If the proposed weights
cannot be represented or planned under the existing M1/M2 constraints,
record rejection. No autonomous search or repeated adaptation loop.

## 4. Held-out evidence gate

Freeze the incumbent, one candidate, and conventional control before
validation/test; do not tune or choose another candidate from outcomes.
For each reserved task, transport actual outputs through each planned hop
in order, sharing per-edge/task/repeat seeds across arms. Score final
output by exact match. Report group-macro accuracy, task-trial accuracy,
repeat consistency, failures, work units, route score, states enqueued,
full per-hop trace, total calls and development probe costs separately.
Work units are adapter-declared proxies, not token counts, currency,
or measured latency. Probe cost is one shared learning expense for
adaptive and empirical controls; do not conceal it in route comparisons.

The same strict M3-style review gate uses held-out test results:
minimum 20 groups by default, no failures, consistency threshold, gain
at least 0.05 and positive lower descriptive paired group-bootstrap
interval against **both** controls, no higher per-trial work ratio than
the permitted threshold. Intervals are not multiplicity-adjusted; small
related synthetic groups cannot prove generalization. Validation is
descriptive, not an additional selection stage. Passing this gate can
only make a proposal review-eligible; all records have
`execution_approved = false`. Non-eligible results remain research
artifacts and cannot become production evidence.

## 5. Research Talent Genome lineage and rollback

`ResearchTalentRevision` is an immutable **companion** to the legacy
nine-field `TalentGenome`, not a replacement or a registry update.
A root references an assigned capability and configuration/matrix
digests. A child references parent genome digest, candidate configuration
and matrix digests, development evidence and evaluation report digests,
exact changed preferences, and the gate status. A rejected record is
retained for audit, but cannot evolve further through this companion.
No tool grants, runtime activation, promotion or signed attestation.

`rollback_candidate` checks the candidate's expected digest and
reconstructs the permitted bounded weight edit; it produces a **new**
configuration and graph revision restoring the previous edge weights,
references and relationships exactly. Its parent is the candidate;
the original and candidate snapshots and rollback provenance remain
available. It does not roll back a deployed service or mutate a registry.

Hashes detect accidental content mismatch and stale snapshots. They
are not authentication or an adversarial security boundary. The trusted
adapter and caller-supplied code and evidence provenance require
independent governance. No untrusted fixture output is executed.

## 6. Reproduction and limitations

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 examples/cognitive-plasticity-demo.py --seed 369 \
  --code-ref "$(git rev-parse HEAD)" --report m4-evidence.json
```

Report creation is exclusive; use a new path for another run.
The demo also creates research genome lineage and verifies rollback.
See [M4 development report](M4_DEVELOPMENT_REPORT.md).

The bundled task is intentionally engineered: two equal-cost
three-hop G0 routes, one with an edge that corrupts fragile text.
A lower preference can reroute around it. The conventional direct
empirical control learns the same route. This provides a mechanism
test, not evidence that TCNA beats conventional graph algorithms.
The related artificial task templates and public labels are not locked,
independent samples. There is no model training, provider execution,
recursive assembly, capability transfer, or production performance
measurement. The edge adapter assumes undirected, independent
identity transport; conditional downstream behavior and directed
cognitive operations require separate experimentally validated designs.
Future M5 provider integration must retain the existing host permission
contracts and evaluate real tasks against strong equivalent-budget
baselines.
