# PromptWorks Agency AGI-G0 Ground Zerro

**Self-similar cognition · 3×3×3 Construct Cube · 24 canonical patterns · 3/6/9 routes · evidence-backed capability transfer.**

> **Status: 0.1.0 experimental integration prototype.** This project demonstrates executable software contracts and **synthetic offline** capability transfer. It is not AGI, autonomous self-improvement, production certification, independent external verification, or proof of general intelligence.

This standalone repository unifies the conceptual architectures of:

- [PromptWorks Agency](https://github.com/Array-DB/prompt-works-agency) — governed agents, tools, skills, capabilities, pipelines, Ground Zerro mission control.
- [AGI-G0 By PromptWorks](https://github.com/Array-DB/AGI-G0-By-PromptWorks) — 3-6-9 cognitive architecture, reasoning IR, nine-pass compiler, 24 patterns, Cube Factory, Talent Genome and knowledge graph.

The initial implementation is original integration code **adapted from the source architecture**, not a wholesale replacement or copy of either upstream runtime. The uploaded Construct Cube, Effecto Motor and neural-matrix artwork appears in `docs/assets/` for design traceability.

## Table of contents

1. [Architectural invariants](#architectural-invariants)
2. [Quick start](#quick-start)
3. [A–E integration](#ae-integration)
4. [End-to-end transfer](#end-to-end-transfer)
5. [Node.js Agency integration](#nodejs-agency-integration)
6. [Repository layout](#repository-layout)
7. [Validation and limitations](#validation-and-limitations)
8. [Publishing a separate GitHub repository](#publishing-a-separate-github-repository)

## Architectural invariants

| Contract | Enforced behavior |
|---|---|
| `3×3×3` | 3 layers × 3 stages × 3 lanes = 27 distinct, typed spatial positions |
| `3×3` Construct Cube | Every plane has Input / Process / Output × Tools / Agents / Pipelines |
| Self-similarity | Every position can address its own 27-position subcube, bounded to depth 3 |
| G0 | The exact central position is `structural/process/agents`, `(1,1,1)` |
| Four rotors | R1, R2, R3, R4 occupy the four corners of the structural face |
| Six Effecto operations | Observe↔Navigate · Reason↔Verify · Store↔Recompose |
| 24 canonical patterns | All 24 original AGI-G0 pattern identifiers retained; exactly six declared steps per pattern |
| Pattern routes | **Only exactly 3, 6, or 9 distinct canonical patterns**; all other lengths rejected |
| Nine compiler passes | Normalize → Parse → Analyze Dependencies → Detect Patterns → Construct IR → Optimize → Generate Procedures → Verify → Package |
| Nine Cube Factory stages | Inspect → Extract → Design → Construct → Test → Benchmark → Verify → Register → Activate |
| Transfer | Requires provenance, source evidence, target-domain evidence, role compatibility, host approval and explicit tool grants |
| Safety | No automatic tool grants, no model-generated code execution, no silent capability promotion |

**Important:** The 3-6-9 rule is a strict, enforceable **composition contract**, not an empirical claim that intelligence requires these numerical dimensions. The 3×3×3 topology represents a structured capability graph and addresses, **not learned neural network weights**.

## Quick start

Requires **Python 3.11+**; **Node.js 22+** is optional for the Agency bridge. No model API key or third-party Python runtime dependency is needed.

```bash
# From the repository directory
python3 -m pip install -e .
pwagig0 doctor
pwagig0 inspect-cube
pwagig0 patterns

# Execute the full offline transfer lifecycle (use a new workspace for each run)
pwagig0 demo-transfer --workspace ./demo-output

# All unit/integration tests: built-in unittest, no pytest installation needed
python3 -m unittest discover -s tests -v
```

If editable installation is unavailable, you can run source directly:

```bash
PYTHONPATH=src python3 -m pwagig0.cli doctor
PYTHONPATH=src python3 -m pwagig0.cli demo-transfer --workspace ./demo-output
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Windows PowerShell equivalent:

```powershell
$env:PYTHONPATH = "src"
python -m pwagig0.cli doctor
python -m pwagig0.cli demo-transfer --workspace .\demo-output
python -m unittest discover -s tests -v
```

## A–E integration

**A. Cognitive Construction → Construct Cube.** `geometry.py` enforces nine cells per layer and three layers; `compiler.py` implements the nine-stage candidate factory and emits a `.agimodule` archive containing nine artifacts.

**B. Reasoning Compiler → Reusable Cognition.** `compiler.py` preserves nine IR sections and nine compiler passes. It compiles *observable operations*, not private LLM chain-of-thought. Procedures include dependency, pattern and tool requirements.

**C. Knowledge Graph → Neural Capability Network.** `graph.py` persists typed nodes/edges and evidence references. `matrix.py` routes within 27 positions and through G0, using four Rotor corner anchors.

**D. Talent Genome + Effecto Motor → Capability Inheritance.** `rotor.py` compares candidate compositions against baseline classifiers on held-out fixtures, retains a nine-field `TalentGenome`, four phases and three oppositional pairs. `talents.py` discovers classifier compositions and repeated 3/6/9 pattern routes without automatically promoting them.

**E. Pattern Engine → Reusable Skills/Pipelines.** `patterns.py` defines exactly 24 canonical pattern IDs, each with a six-operation contract; every route must have length 3, 6 or 9. Handlers are supplied by the trusted host and must produce real non-null artifacts. No handler means **no execution**. The built-in demo handlers are deliberately simple deterministic orchestration examples, not full AI systems.

## End-to-end transfer

The command `pwagig0 demo-transfer --workspace ./demo-output` runs:

```text
Objective → 3x3x3 geometry → Construct Cube composition
          → six-pattern route (36 host operations)
          → Rotor comparison (exact + folded vs contextual)
          → development and held-out validation evidence
          → nine-pass cognitive compiler
          → nine-stage Cube Factory
          → source registry + .agimodule + .pwc portable manifest
          → distinct target-domain fixture
          → explicit local-demo-host approval + tool grants
          → target registry version @2 + lineage + provenance graph
```

The test uses **synthetic hand-written Unicode normalization examples**. It demonstrates that data can pass from one capability version and registry to another **with explicit checks**. Scores from these fixtures are **not independent real-world validation** and must not be used to market a generally transferable AI capability.

The `demo-output/` folder contains:

- `source-evidence.jsonl` and `target-evidence.jsonl` — hash-linked evidence records.
- `source-registry/` and `target-registry/` — immutable capability manifests.
- `capability-graph.json` — relationships with lineage and evidence.
- `packages/contextual-normalization@1.pwc` — portable data manifest.
- `packages/contextual-normalization@1.agimodule` — nine-artifact cognitive module.

An existing capability version cannot be overwritten with a new definition. Use a fresh demo directory for another run, or design a version migration with independent evidence.

## Node.js Agency integration

`integration/agency-bridge.mjs` exposes `callCognitiveResearch()` for PromptWorks Agency. It invokes a bounded Python process with a JSON request over standard input, **without shell interpolation**.

```bash
# Ensure Python can import pwagig0; then:
node examples/node-bridge-demo.mjs

# Without editable installation:
PYTHONPATH=src node examples/node-bridge-demo.mjs
```

Four read-only bridge actions are supported: `inspect`, `compose`, `route`, `evaluate_rotor`. Mutating target-registry operations require explicit Python-side host calls; they are **not exposed to an LLM through this bridge**. The existing JavaScript Agency runtime should remain authoritative for tool permissions, task execution, model providers and agent identities.

## Repository layout

```text
src/pwagig0/
  geometry.py       3x3x3 + recursive Construct Cube
  matrix.py         27-node Neural Capability Matrix and four Rotor anchors
  patterns.py       24 canonical IDs and enforced 3/6/9 pattern executor
  rotor.py          Rotor evaluation and nine-field Talent Genome
  talents.py        Talent and repeated-pattern discovery
  compiler.py       9-pass IR compiler and 9-stage capability factory
  evidence.py       Hash-linked evidence ledger
  graph.py          Typed provenance/lineage graph
  capabilities.py   Immutable registry, portable manifests, governed transfer
  bridge.py         Restricted Python JSON interface for Node.js
  demo.py           Full, synthetic end-to-end capability transfer
  cli.py            CLI commands
integration/agency-bridge.mjs
examples/node-bridge-demo.mjs
tests/test_framework.py
.github/workflows/ci.yml
docs/ARCHITECTURE.md
docs/assets/       Five user-supplied design references
```

## Validation and limitations

- Unit/integration tests cover the 27-node geometry, strict 3/6/9 routes, 24 pattern IDs, unavailable handlers, negative evidence and authorization gates, nine-stage compilation and a full transfer.
- The evidence ledger's hashes detect accidental/unauthorized *local edits to stored rows*, but do not protect against a privileged attacker who rewrites the ledger or coordinates evidence falsification. It uses a single-writer local file rather than a multi-process database.
- `approved_by` is a host-provided string in this prototype, not a cryptographic human authorization or role assertion. Production integrations must bind it to a trusted authenticated principal and immutable approval receipt.
- Source and target dataset IDs, declared authors and reviewer names are checked for consistency, **not independently attested**.
- Pattern handlers provided by a trusted host can run any Python code. This framework does **not** sandbox host code.
- An executable pattern trace is not proof of correct reasoning. Real capability certification needs independently labeled benchmarks, sandboxing/containment, external evaluation and failure-mode analysis.
- This project does not import live agents, credentials or tools from either original repository, and does not provide production-grade persistent coordination or live self-learning.
- A `.pwc` archive contains data, **not Python code**. Actual capability execution must be supplied by an authorized compatible host.
- Images are architectural references; no claim is made that their displayed paths or activity represent measured live runtime state.

## Publishing a separate GitHub repository

This distribution is a complete **new local Git repository**, separate from the two upstream repositories. To publish under `Array-DB` after creating an empty GitHub repository named `prompt-works-agency-agi-g0`:

```bash
git remote add origin https://github.com/Array-DB/prompt-works-agency-agi-g0.git
git push -u origin main
```

Alternatively, with authenticated GitHub CLI access and permission to create repositories:

```bash
gh repo create Array-DB/prompt-works-agency-agi-g0 --private --source=. --remote=origin --push
```

Choose `--public` only if you intend to publish the code and design assets publicly. The source repositories are not modified by this project.

## Licensing and attribution

Copyright (c) PromptWorks. The original PromptWorks Agency and AGI-G0 repositories use the PromptWorks Dual License v1.0. This integration preserves that license and credits both architecture sources. Third-party dependencies and model licenses remain separate.

### Upstream artifact adapters

The package includes `adapters.py` for read-only normalization of existing `ground-zerro/cube.mjs` and `ground-zerro/rotor.mjs` JSON reports and inspection of AGI-G0 `.agimodule` archives. Every imported artifact remains a **candidate**; it must meet the new evidence/host review contracts before a capability can be activated or transferred. See `docs/ARCHITECTURE.md`.
