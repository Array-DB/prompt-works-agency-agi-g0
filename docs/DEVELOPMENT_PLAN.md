# AGI-G0 Model — TRINOESIS-369 Development Plan

**A Triadic Recursive Cognitive Neural Graph Architecture for Adaptive Intelligence**

*3×3×3 Construct Cube · Ground Zerro · Recursive Cognitive Engineering · By PromptWorks*

## Mission

Develop a composite augmented LLM system with an adaptive post-training cognitive layer, keeping pretrained foundation model parameters unchanged in initial experiments. The hypothesis is that recursively composable, compatible and weighted cognitive structures can make successful problem-solving reusable, with measurable improvements in performance, reliability, transfer effectiveness and cost.

**Self-Similar Cognitive Composition Principle (SCCP)**

> Intelligence can be organized through recursively composable cognitive structures, in which reusable patterns form capabilities, capabilities form agents, agents form cognitive networks, and verified capabilities can be transferred across compatible structures and domains.

This proposition is falsifiable, not a proven general law. Computational neuroscience and neural organization are inspiration, not proof of biological equivalence. The architecture is initially an external weighted graph rather than necessarily a trained graph neural network.

## Mathematical audit

See [Mathematical Foundations](MATHEMATICAL_FOUNDATIONS.md) for the implementation and full geometric definitions. M0 independently verifies the following:

| Invariant | Result |
|---|---:|
| Positions | 27 |
| Center | (1,1,1) |
| Noncentral opposition pairs | 13 |
| Undirected axis / face-diagonal / body-diagonal local edges | 54 / 72 / 32 |
| Whole cube proper rotations | 24 |
| Signed permutation symmetries | 48 |
| Ordered endpoint pairs | 729 |
| Ordered symmetry compositions | 2,304 |

Axes retain existing semantics: layers Foundation/Structural/Abstract; stages Input/Process/Output; lanes Tools/Agents/Pipelines. A row is 3 positions, square 9, cube 27. O(v)=2G0−v, O(O(v))=v. T_M(v)=G0+M(v−G0) where M is a signed permutation matrix. A1–A4 axial anchors are separate from R1–R4 corner anchors. Rotation does not imply computational compatibility.

### Recursion and topology

Classical Sierpiński carpet retains 8^d squares at depth d and has dimension log(8)/log(3) ≈ 1.892789. TCNA retains its center and has 27^d leaf positions, a different branching rule.

| Depth | Leaf positions | Total across levels |
|---:|---:|---:|
| 1 | 27 | 27 |
| 2 | 729 | 756 |
| 3 | 19,683 | 20,439 |
| 4 | 531,441 | 551,880 |

Depth four is illustrative only; keep depth ≤3 and use lazy expansion with strict resource budgets. Disconnected geometric relationships are not runtime routes.

A Lazy Eight is recurrent traversal through a center; a Möbius strip reverses transverse orientation after one circuit and restores it after two. Experimental orientation state sigma ∈ {−1,+1} reverses at a designated boundary. Test this scheduling against ordinary schedules; topology alone does not improve cognition.

The existing 24 canonical patterns in three families of eight are composed in valid distinct ordered routes of lengths 3, 6, 9. There are 24!/(24−k)! permutations: 12,144, 96,909,120, and 474,467,051,520 respectively. Each pattern declares six operations. The 3–6–9 constraint is an engineering contract, not universal optimality. Use bounded search; test alternative lengths separately.

## Architecture

| Component | Responsibility |
|---|---|
| AGI-G0 / TRINOESIS-369 / TCNA | Composite augmented intelligence architecture |
| SCCP | Research proposition |
| Construct Cube | Hierarchical addressing |
| Neural Capability Matrix | Typed weighted graph |
| Ground Zerro | Coordination and shared configuration state |
| Rotor Dynamics | Candidate configuration transformations |
| Effecto Motor | Observe/Navigate, Reason/Verify, Store/Recompose |
| Pattern Engine | 24 patterns and 3–6–9 route contracts |
| Talent Genome | Discovery, capability lineage, confidence |
| Cognitive Compiler | Nine passes of reproducible operation representation |
| Cube Factory | Nine-stage portable capability construction |
| Capability Registry / Evidence Ledger | Versioned artifacts and provenance |
| Testing-Framework | Reproducible evaluation |
| Finish-Blueprint | Research and maturity roadmap |

Node contracts include recursive address, role, typed interfaces, capability references, provenance, resource limits and evaluation history. Edges define endpoints, relationship type, compatibility, versioned routing weights, evidence and cost/failure statistics. Descriptive lineage edges are not execution paths; graph edges never grant permissions.

Separate foundation model weights, graph routing weights, evaluation weights, and inheritance confidence. Initial experimental graph-weight estimation: w_new=(1−alpha)w+alpha*q, with w, q and alpha in [0,1]. Estimate q from development observations, record evidence counts and uncertainty, review changes and support rollback; do not update from locked tests. A high weight is not universal superiority.

Represent configurations as immutable serializable data: X=(graph, weights, assignments, pattern routes, resource budget). R1 Discover, R2 Contrast, R3 Synthesize, R4 Validate. A transform proposes a candidate, not executable activation. Validate types and resource constraints and record source/candidate hashes, transformation, trajectory, seeds, utility and verdict. Reject candidates without modifying incumbents.

## Engineering objective: Cognitive Pipeline Profit

J(X)=wp*P+wr*R+wt*T−wc*K, for normalized performance P, reliability R, transfer effectiveness T, and cost K. Nonnegative weights sum to one, and normalization and weights are frozen in advance. Report the individual metrics, Pareto frontier, and delta-J versus baselines; hard compatibility, permission, reliability and budget gates remain independent. Utility is not necessarily monetary profit.

Hypothetical example (not a benchmark): P/R/T/K baseline .70/.82/.50/.60; candidate .78/.90/.65/.45. Weights .35/.30/.20/.15 yield J=.501 and .6055, gain .1045. Tests must ascertain whether geometry and search discover stronger configurations faster under fair budgets.

## Repository assessment

Existing runtime implements 27 typed positions, recursive addresses, axis-adjacent G0 routes, 24 canonical patterns, four Rotor phases, six Effecto operations, synthetic talent discovery and transfer, compiler, registry and evidence ledger. The existing Talent Genome's `learned_weights` defaults .34/.33/.33 are fixed, not learned. Current graph routing is not adaptive or diagonal. Existing approval strings and local hash ledgers are not cryptographically authenticated production attestations.

M0 adds signed-permutation and opposition definitions and checks, without changing runtime functions. The 23 existing tests plus 14 M0 tests pass locally. See [M0 report](M0_DEVELOPMENT_REPORT.md).

**M1 update:** Isolated typed weighted matrix, versioned immutable revisions and bounded candidate planning implemented and locally tested. Weights are declared, not learned; diagonal links are optional offline research links only. See [M1 report](M1_DEVELOPMENT_REPORT.md).

**M2 update:** Immutable configuration proposals, declared role compatibility, bounded deterministic transformation exploration and rejection records implemented and locally tested. No candidate activation or scientific performance validation. See [M2 report](M2_DEVELOPMENT_REPORT.md).

**M3 update:** Offline grouped development/validation/test evaluation, bounded candidate selection, paired repeat measurements, strong conventional control and review-only evidence gates implemented and locally tested. First synthetic candidate rejected against the direct baseline; independent locked datasets, equal-budget search controls and real model measurements remain outstanding. See [M3 report](M3_DEVELOPMENT_REPORT.md) and [Testing-Framework](EVIDENCE_EVALUATION.md).

**M4 update:** Development-only edge probes, bounded empirical graph preference changes, immutable evidence-linked candidate and research genome revisions, held-out comparisons and non-destructive rollback are implemented and locally tested. Synthetic route improvement over the static cube did not beat the conventional empirical-weight control; no promotion or model training. See [M4 report](M4_DEVELOPMENT_REPORT.md) and [Cognitive Plasticity](COGNITIVE_PLASTICITY.md).

**M5 update:** Restricted opt-in text provider interface and OpenAI Responses API adapter, graph-bound three-stage prompt orchestration, frozen model-only analogue/conventional/TCNA comparisons and budget/evidence accounting implemented and locally tested. Offline reference provider matched accuracy at lower overhead; live model and real cost/latency validation remain outstanding. No rejected M4 proposal adopted. See [M5 report](M5_DEVELOPMENT_REPORT.md) and [Augmented LLM Integration](AUGMENTED_LLM_INTEGRATION.md).

**M6 update:** Source-only recipe exploration and validation, exact review/replay, portable data-only artifact, target approval and compatibility, disjoint synthetic target partitions, actual before/after/direct primitive execution and research-only lineage are implemented and locally tested. Synthetic target composition acquired with direct-control parity, not algorithmic superiority or independently verified transfer. See [M6 report](M6_DEVELOPMENT_REPORT.md) and [Cognitive Inheritance](COGNITIVE_INHERITANCE.md). M7 followed.

**M7 update:** Typed text, grayscale pixel and signed PCM inputs, sparse depth-2/3 cube plans, bounded logical epoch synchronization and fixed flat/shallow/recursive grouped evaluation are implemented. Synthetic held-out accuracy and repeat reliability tied at 100%; recursive charged proxy work was 1.75 times flat. No evidence-supported promotion or real multimodal model integration. See [M7 report](M7_DEVELOPMENT_REPORT.md) and [assembly specification](RECURSIVE_MULTIMODAL_ASSEMBLIES.md). M8 followed.

**M8 update:** Implemented internal evidence replication of M3–M7, a pinned externally sourced tzdb dataset with derived tasks (62 held-out groups), a fixed candidate/direct/static comparison, canonical evidence bundle and separate-process replay verification. All eight artifacts matched; frozen Rotor tied direct accuracy at 3× work. This completes the planned software scaffolding but not independent scientific validation. Independent task/label design, external review, live-provider evidence and production assurance remain outstanding. See the [M8 research protocol](RESEARCH_VALIDATION.md) and [M8 report](M8_DEVELOPMENT_REPORT.md).

**M9 Phase II update:** G0 typed skill-first tri-path selection, audited data-only VSCI, governed verifier DSL synthesis, versioned prefix lineage and six-arm 100-episode offline benchmark are implemented. Direct reference and conventional acquisition controls are retained. The candidate uses fewer simulated provider calls but more local work than conventional acquisition; actual LLM superiority, semantic matching and independent external task evaluation remain unestablished. See [M9 architecture](SKILL_FIRST_ARCHITECTURE.md) and [M9 report](M9_DEVELOPMENT_REPORT.md).

**M10 Phase II update:** Closed-domain semantic recognition, calibration-only confidence thresholding, immutable persistent M9 library snapshots and six-arm local evaluation implemented. Separately specified labels, external suite pinning and opt-in live classifier are supported; no independently reviewed dataset, real provider measurements or production authorization. The calibrated grammar correctly accepted 16/21 supported locked requests and rejected all 14 unsupported ones; five supported requests were missed. See [M10 architecture](SEMANTIC_CAPABILITIES.md) and [M10 report](M10_DEVELOPMENT_REPORT.md).

**M11 Phase II update:** Bounded source recipe discovery and replayed persistent skill transfer as a grid-axis search prior; independently authored pinned ARC-AGI subset; direct/cold/random/transfer/wide controls. All external tasks unsolved across every arm; explicit transfer rejection, local axis sanity only. Broader object-centric compositional capabilities on new development tasks remain outstanding. See [M11 architecture](CROSS_DOMAIN_DISCOVERY.md) and [M11 report](M11_DEVELOPMENT_REPORT.md).

**M12 Phase II update:** Object segmentation, geometric properties, relation graph, typed object selector/action/post-operation grammar and bounded demonstration-ranked program synthesis implemented and evaluated on fresh ARC-AGI tasks. Object arms solved 4/24 development vs M11 2/24. All three arms abstained on 36 locked tasks; both promotion gates reject. Need richer conditional relational and constructive program induction on new development examples, with fresh held-out evaluation. See [M12 architecture](OBJECT_COGNITION.md) and [M12 report](M12_DEVELOPMENT_REPORT.md).

**M13 Phase II update:** Relational rule induction, dimension/offset parameters, conditional predicates, active-constraint counterexample loop and replay-verified data-only fragments. On fresh ARC evaluation, M13 full and CEGIS solved 2/36 vs zero for M11/M12; both used panel XOR. CEGIS offered no extra exact solves and higher modeled work. Review-only relational proposal; no admission. Next: governed skill-first portfolio and cross-family composition with fresh evaluation. See [M13 architecture](RELATIONAL_INDUCTION.md) and [M13 report](M13_DEVELOPMENT_REPORT.md).

**M14 Phase II update:** Typed bounded skill graphs compose M11–M13 templates via linear and fork/join operators; data-only replay-verified talents can be restored and separately re-verified on new task demonstrations. M14 consolidated three distinct development solves; matched direct, composite and frozen-bank arms all tied M13 at 2/36 fresh locked tasks. No external composition/reuse gain; all promotion gates rejected. Next: evidence-conditioned eligibility and search arbitration on new tasks. See [M14 architecture](COMPOSITIONAL_SKILL_GRAPHS.md) and [M14 report](M14_DEVELOPMENT_REPORT.md).

**M15 Phase II update:** Structural fingerprints, bounded parameter transfer with source/target replay, group-support confidence calibration, exact negative evidence and selective direct/composed arbitration. All M15 arms tied M13/M14 at 4/36 fresh locked tasks. Calibration rejected every adapted proposal; the ungated research reference also found no new transfer solves. All gates reject. Final raw-duplicate correction documented. Next: improve task representation and verified source coverage before scaling search. See [M15 architecture](ADAPTIVE_CAPABILITY_ELIGIBILITY.md) and [M15 report](M15_DEVELOPMENT_REPORT.md).

**M16 Phase II update:** Typed multi-source replication and binary panel-mask family abstraction, source and target replay, distinct-group qualification and bounded family-first transfer. One panel family from fifteen development skills; no family qualified, all fourteen arms solved 0/36 independent public ARC evaluation tasks, and every promotion gate rejected. Separate controlled sequence-encoding transfer verifies three novel parameter cases without an accuracy gain over controls. Next: richer relational decomposition and domain-separated verification, not more agents or unconstrained compute. See [M16 architecture](VERIFIED_COGNITIVE_FAMILIES.md) and [M16 report](M16_DEVELOPMENT_REPORT.md).

## Finish-Blueprint

| Milestone | Work and exit criterion |
|---|---|
| M0 Mathematical foundation | Exhaustive coordinate, group, inverse, route and compatibility checks; baseline preserved |
| M1 Neural Capability Matrix v2 | Pure typed/versioned weighted graph and candidate routing; enforce invariants and explicit host constraints |
| M2 Rotor Dynamics engine | Reproducible transformations, immutable candidates and explicit rejection |
| M3 Effecto Motor and Testing-Framework | Bounded candidate comparison against meaningful baselines |
| M4 Adaptive capability layer | Evidence-based graph-weight proposals and Talent Genome versioning, measured outcomes |
| M5 Augmented LLM integration | Restricted provider interface, deterministic baseline, controlled real tasks |
| M6 Cognitive inheritance | Governed transfer with independent target evaluation |
| M7 Recursive multimodal assemblies | Bounded synchronization and selective subcube expansion; measure coordination overhead |
| M8 Independent research validation | Reproducible experiments, limitations, failures and review |
| M9 Phase II: skill-first episodic benchmark | Bounded audited reuse, equal-ceiling ablation, explicit live opt-in |
| M10 Semantic selection and persistent skill library | Calibrated abstention, independent-label schema, immutable skill replay, controlled optional provider arm |
| M11 Cross-domain discovery | Checked source-to-target mapping, pinned external evaluation, retain rejections and compare equal ceilings |
| M12 Object-centric synthesis | Bounded scene graph, typed selector/action/post-operation composition, fresh external evaluation |
| M13 Relational induction | Typed parameterized rules, conditional logic, CEGIS vs full fitting, reusable verified fragments and fresh held-out evaluation |
| M14 Compositional skill graphs | Typed DAGs, bounded cross-family and fork/join synthesis, source-verified talent reuse and fresh eight-arm evaluation |
| M15 Adaptive eligibility and arbitration | Structural fingerprints, parameter-invariant transfer, held-out development calibration, exact negative evidence, selective search and fresh twelve-arm evaluation |
| M16 Verified cognitive family discovery | Typed multi-source abstraction, invariant/parameter constraints, development-group qualification, representation bridge and fresh fourteen-arm evaluation |

### Testing-Framework

Start deterministic and offline. Evaluate model alone, fixed sequential pipeline, static cube, random valid configuration search, greedy search, and conventional workflows under equivalent model/tools/resource limits. A baseline, fixed or adaptive, may outperform TCNA; retain negative results.

Ablate (individually): graph weights, Rotor transforms, G0 routing, diagonal links, recursion, Lazy Eight scheduling, Effecto opposition, capability inheritance, and experimental route-length restrictions.

Proposed group-aware split: 60% development to search and estimate weights, 20% validation to select hyperparameters, 20% locked test for final comparisons. Use an independent target-domain set. Choose split sizes for statistical power; do not leak related tasks/templates/documents or near-duplicates across splits; never tune on locked test results.

Record commit, model version, dataset hash, resource budgets, seeds, candidate/configuration hashes, metric definitions, weights, task outputs, failures, latency, token usage, actual costs, environment versions, confidence intervals. Use paired tests where appropriate. Report search evaluations required to hit a predeclared threshold. No fabricated outcomes.

### Acquired capability experiment

Begin with a closed-world composite text-processing task with independently executable correctness checks. Compare target prior to transfer, after transfer, and direct access to identical underlying tools. Hold models, budgets and permissions constant. The source artifact is frozen; target tasks are unseen and distinct. Require reviewed compatible data artifact, receiving-host authorization, actual execution, and gains beyond uncertainty. This measures operational capability of the composite system, not new intelligence inside the underlying model.

### Growth margin

Measure search quality against number of evaluated configurations, active nodes, recursion depth, available compatible capabilities, weight observations and number of independent domains. Compare equal-budget curves and report Pareto trade-offs. Do not equate growth in node count with intelligence.

## Proposed repository expansion

Preserve existing Python and Node bridge modules. Add modules only with working implementations and tests:

- `src/pwagig0/transforms/`: symmetry, opposition, compatibility (M0).
- `src/pwagig0/cognition/`: configurations, weighted matrix, Rotor Dynamics, Effecto Motor, trajectory, graph plasticity, synchronization.
- `src/pwagig0/evaluation/`: datasets, metrics, baselines, pipeline profit, benchmarks, ablations, reports.
- `src/pwagig0/providers/`: interface and deterministic provider.
- `tests/`: corresponding unit, property, negative and integration tests.
- `research/`: hypotheses, datasets, experiments, reports.
- `docs/`: mathematical foundations, neural matrix, Rotor Dynamics, Effecto Motor, Testing-Framework, Finish-Blueprint.

## Definition of success

Mathematical coherence, typed executable computational compatibility, reproducibility, evidence-supported adaptation, search improvement with equal budgets, reduced measured cost for equivalent performance, reliability, independently evaluated acquisition/transfer and external reproducibility. Claims of AGI are not established by the M0 test results.

References: [Sierpiński carpet](https://mathworld.wolfram.com/SierpinskiCarpet.html), [Möbius strip](https://mathworld.wolfram.com/MoebiusStrip.html), [Neural Message Passing](https://proceedings.mlr.press/v70/gilmer17a.html), [Random Search for Hyper-Parameter Optimization](https://www.jmlr.org/papers/v13/bergstra12a.html). These are foundations, not proof of TCNA efficacy.

Companion: [Master development prompt](MASTER_DEVELOPMENT_PROMPT.md).
