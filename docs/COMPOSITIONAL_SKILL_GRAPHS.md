# M14 — Compositional Skill Graphs

**AGI-G0 / TRINOESIS-369 — By PromptWorks**

## 1. Scope and contracts

M14 explores whether independently useful deterministic cognitive
operations can be combined and reused under common task budgets.
It imports, but does not modify, the existing M11 spatial DSL,
M12 object DSL and M13 relational DSL. This is a separate offline graph
research engine, not a replacement for the existing runtime, G0 selector,
Rotor dynamics, model weights, provider configuration or M9/M10 libraries.
No live provider option exists here. Existing explicit opt-in controls remain
unchanged.

## 2. Typed graph representation

A `SkillGraph` is an immutable ordered directed acyclic graph (DAG)
of at most three nodes. Index 0 is the original abstract grid. Node i
can refer only to indices less than i, and the final node is the output.
Every node must contribute to that output. Arity, types, bounds, and
palette uniqueness are validated at construction.

| Node payload | Arity | Existing or new behavior |
|---|---:|---|
| M11 GridPlan | 1 | Spatial transforms and a bounded color palette |
| M12 ObjectProgram | 1 | Object perception, selection and typed operation |
| M13 RelationalProgram | 1 | Parameterized scale, panels, predicates, movement and patterns |
| MergeOp | 2 | Overlay, Boolean XOR/AND, horizontal or vertical concatenation |

Colors and dimensions use the unchanged 0–9 / 1–30 grid constraints.
Overlay rejects conflicting foreground colors. XOR and AND use nonzero
occupancy masks. Concatenation requires compatible dimensions.
The graph interpreter computes each node once, sharing intermediate
values, and optionally applies a final learned palette. Neither arbitrary
code execution nor arbitrary callable nodes are supported.

Local examples:
- Crop the foreground with M11, then use an M13 constant-factor tile
  along the x-axis. A two-node program generalizes to a new crop width.
- Apply a spatial flip to the input, then merge the original and flipped
  branch via XOR. This is an actual fork/join structure, not merely a
  longer linear chain.
- An M12 extract operation can directly feed a relational scale node.

Verified *composition* means the whole DAG replays every demonstration;
intermediate nodes need not individually solve the end-to-end task.
Raw subprograms are bounded templates, not independently certified
target-domain talents merely because an earlier DSL implemented them.

## 3. Evidence-driven selection and bounded composition

One shared candidate ceiling (320) and modeled-work ceiling (2,000,000)
apply to each M14 episode, including bank trials, proposal generation,
candidate evaluation and verification. M11 retains its original 91
candidate ceiling; M12 and M13 retain their original 320 ceilings.

1. Interleave M11 spatial plans, M12 object rules and M13 relational rules
   inferred from task demonstrations. Shape-compatible generic panel
   templates are also available as potential intermediate steps.
2. The direct-only ablation uses the entire candidate budget for a single
   node (including M11's existing up-to-two-operation plan).
3. The composition arm first tries at most 160 direct candidates. If a
   candidate fits all demonstrations, it returns it. This is a
   skill-first, first-exact policy, not proof of optimality.
4. Rank distinct candidate intermediate behaviors within each skill family
   by matching output shapes, majority palette agreement and shape
   distance. Also reserve a scale-compatible prefix per family when
   available. Take up to three per family (beam ≤9).
5. For each prefix, generate bounded tails. When intermediate and target
   shapes differ, M13 infers compatible scale/panel parameters. For
   equal-shape tails, reuse original inferred relational templates and
   compact generic conditional/ray/shift rules instead of rebuilding all
   scene catalogues. Interleave spatial, object and relational tails.
6. Spend up to three quarters of remaining proposals on two-node linear
   graphs; reserve the remainder for actual binary joins. Consider
   original-plus-transformed branches, or two transformed branches, and
   interleave merge operators. Any unused budget goes to later direct
   candidates. The graph runtime supports up to three nodes; the research
   search does **not** enumerate arbitrary three-node linear compositions.
7. For relational final nodes, preserve conditional branch tokens during
   palette inference. For other final nodes, bind a pointwise output color
   palette. A candidate must satisfy all demonstration shape and color
   equalities. Run the actual complete graph again before returning it.

All ranking is based on task demonstrations, not gold query outputs.
Intermediate behavior deduplication is a bounded heuristic, not proof
that two programs behave identically on unseen inputs. Budget exhaustion,
unsupported inputs, unseen nonidentity palette tokens and incompatible
geometry fail closed; abstention is a valid result.

## 4. Verified composite talents and reuse

`certify_talent` independently executes the graph on source
demonstrations and produces an immutable `VerifiedTalent` with a
content digest. `TalentStore` writes canonical data-only JSON to an
exclusive, atomic, SHA-256-addressed file; restoration validates bytes,
schema, typed programs and deterministic replay. A trusted external pin
is needed for content integrity. The hash is not an authority signature.

`import_fragment` accepts a typed M13 verified fragment, independently
replays it using M13's source verifier, wraps it as a graph and records
the fragment evidence digest. `reuse_talent` first re-verifies the
source, then verifies every new target demonstration with the unchanged
graph. Successful target evidence links to the source digest. A parent
pointer in a loaded artifact is a lineage claim; independent provenance
requires the actual externally pinned parent to be available and checked.
No stored artifact automatically becomes a production skill.

The warm selector probes at most 16 source talents in fixed source
order, before normal discovery. Each probe consumes the same bounded
task budget. It rejects failed evidence or incompatibility and falls
back to synthesis. It does not silently refit a supposedly reused
graph or confer new permissions. This is a conservative exact-demonstration
eligibility mechanism, not learned semantic or probabilistic routing.

## 5. Frozen external benchmark

The 24 development and 36 locked tasks are independently authored original
ARC files, selected by path before reading labels. M11–M13 are unchanged.
Eight arms run on the same tasks:

- M11 wide direct; M12 single and compose; M13 full fit and CEGIS.
- M14 direct: single-node interleaved portfolio.
- M14 compose: matched total ceiling, direct then bounded graph search.
- M14 reuse: matched ceiling, frozen development-only bank then graph search.

The bank is deduplicated by graph digest and limited to 16. It is built
from development demonstration replay only, before locked execution, with
no query performance filtering. Development work is reported; warm locked
work excludes the prior bank-building episode cost but includes source
replay and target checks. No locked task updates the bank.

Report per-task exact solves (all query pairs), pair solves, abstentions,
attempts, work, graph families, composed/reused solves and paired outcome
counts. Promotion gates:
- Portfolio: more exact locked solves than each earlier arm.
- Composition: more exact locked solves than matched direct M14.
- Reuse: at least one verified reused exact solve, no cold-only losses,
  plus either additional exact solves or lower modeled work at equal
  exact solve count.

A passing gate allows **review only**, not execution permission or an
AGI claim. Work counts differ by primitive between earlier engines
and do not measure real latency, tokens, CPU cycles or expenditure.

## 6. Reproduction

From repository root, Python 3.11+:

```bash
PYTHONPATH=src python -m unittest discover -s tests -q
PYTHONPATH=src python examples/skill-graphs-demo.py --report m14-evidence.json
```

See the [development report](M14_DEVELOPMENT_REPORT.md), [pinned original
source subset](../research/data/arc-agi-m14/README.md) and
[reference summary](../research/results/m14-reference-summary.json).
