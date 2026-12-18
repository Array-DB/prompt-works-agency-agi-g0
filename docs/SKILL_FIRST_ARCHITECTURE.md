# M9 — G0 Skill-First Tri-Path Cognitive Routing and VSCI

**PromptWorks · TRINOESIS-369 / AGI-G0**

> Intelligence through construct. Construct through discovery. Discovery in each state of each turn.

## Purpose and scope

M9 tests a narrow hypothesis from the proposed TCNA v3.0 architecture:
reuse approved local skills first, compose compatible skills next, and only
then perform bounded proposal-and-verification discovery. The experiment
compares that policy against direct execution, conventional acquisition,
and non-reusing full and gated proposal search.

M0–M8, the existing production router, Pattern Engine, compiler, weighted
matrix, provider interface, capability registry, bridge, host permissions
and evidence contracts remain unchanged. Actual live LLM calls, generalized
semantic understanding, learned embeddings, real neural weight updates,
arbitrary model-generated code execution and production promotion are not
demonstrated by this offline fixture.

## Capability-first contracts

| Component | M9 realization |
|---|---|
| Agent/task | Immutable bounded public goal, query and input sequence |
| Tool | One allowlisted local primitive: trim, fold, drop-empty, unique, sort, reverse |
| Skill | Data-only recipe with one to six primitive names and exact typed goal/schema |
| Talent candidate | Recipe, verifier audit and explicit local fixture review |
| Verified library | In-memory append-only record snapshot with prior snapshot digest, bounded size and explicit prefix rollback |
| G0 | Pure capability selector; M0 center coordinate (1,1,1) retained in evidence |

The fixed input/output schema permits up to twelve printable ASCII strings
of at most 48 characters each. A goal is a semantic contract selected by the
trusted fixture/host, not guessed from an unstructured prompt by the model.
Lexical Jaccard overlap ranks candidates **within exact compatible
goal/schema bindings**, cost-first. It is not a semantic embedding model
or authority to invoke an incompatible capability. No user-provided
operation name, query or provider response can grant a tool permission.

- **A — direct skill:** select an audited matching recipe; bypass proposal search.
- **B — composition:** concatenate only established compatible recipes for
  a predeclared semantic decomposition; maximum six operations. The
  conventional router deliberately does not use this decomposition.
- **C — discovery:** bounded provider proposals using a closed recipe DSL.
  A candidate must pass the hard verifier for the current task. The gated
  arm stops after the first passing candidate. The full arm evaluates all
  permitted attempts and selects a passing recipe deterministically.
- An incompatible or failed selected skill falls back to bounded discovery
  within the original episode allowance. Its failed work is retained.

M9 records Discover, Contrast, Synthesize and Validate as logical research
proposal checkpoints, not hidden model reasoning. This is a new bounded
recipe-search implementation **inspired by** the M2 Rotor; it does not
execute spatial graph transformations or replace the existing Rotor.
No actual diagonal traversal, learned semantic graph, multi-agent deployment
or new runtime authorization is asserted.

## Governed verifier synthesis

A trusted goal-derived constructor proposes a finite check plan containing
an independently implemented exact-reference check and applicable length,
normalization, uniqueness, ordering or multiset invariants. The proposal
compiler rejects unknown or weak check sets and checks the proposed plan
against fixed host-authored known-good outputs and explicit incorrect
mutations. The exact reference is mandatory; neither the candidate recipe
nor the provider supplies the answer key.

The candidate recipe is run on distinct fixed development and validation
banks. Record every outcome and bind the candidate and verifier/bank digest.
Admission requires a declared review matching the exact candidate and audit;
the library reruns the audit and refuses any mismatch, invalid recipe,
duplicate, capacity breach or failed budget. All audits and replay work
are charged. During the locked phase the library cannot admit or roll back.

This is governed **verifier DSL synthesis**, not automatic generation of
arbitrary unit tests or proofs by a foundation model. Independence is
algorithmic within one project; the local fixture reviewer is not a third
party or verified human. Mutants are deliberately limited, not a proof of
complete coverage. SHA-256 binds content and prefix lineage; it is not
authentication or proof that a skill never regresses. The isolated in-memory
library provides explicit development-only rollback to a verified prefix,
bound to the expected current digest; persistence/authenticated identities
are future work.

## Episodic benchmark design

Seed 369 gives 100 unique ordered inputs: 80 acquisition episodes and 20
locked evaluation episodes. Every arm receives the same tasks, seed and
per-episode resource ceilings, and its own empty library. The small
predeclared initial curriculum introduces three atomic contracts before
composite contracts; the remaining goals are seeded. The locked stream
includes `sort-reverse`, unseen as a goal in acquisition. Actual route
selection is not forced by the episode index. This is a derived, closed-world
sequence workload, not independently authored or blind semantic tasks.

| Arm | Policy |
|---|---|
| Direct model | One public-task provider answer, hard verification |
| Direct reference | Prebuilt independently implemented oracle/control, not a discovery arm |
| Conventional router | Exact compatible lookup; bounded sequential provider recipe proposal on miss; same audited admission as VSCI |
| Full Rotor | Up to three logical proposal-and-verification attempts, no persistence |
| Gated Rotor | Same proposal mechanism, early verified exit, no persistence |
| Gated Rotor + VSCI | Direct/composition/discovery; identical audited admission on acquisition episodes only |

Every arm, including the direct reference, pays current-output verification.
The reference is explicitly a prebuilt control and is not compared as
though it paid skill discovery costs. Both conventional and VSCI can acquire
and store skills; only VSCI uses declared composition. No arm sees another
arm's library.

The default fixture provider is a deterministic local surrogate, **not an
LLM**, and uses the independent reference function for direct answers and
a fixed recipe proposal table. A seed-dependent first incorrect proposal
exercises rejection. The hard verifier is callable at inference time on
all episodes; that is the declared closed-world task design. Therefore
reported accuracy is verified completion/success, not accuracy of raw
unverified candidates. A failed gate does not receive credit. Locked test
results never modify the skill library; the exact public rule oracle and
shared templates limit the generalization claim.

## Resource accounting and gates

Each episode uses the same fixed budget defaults: 4,096 modeled local work
units, three provider calls, 4,096 cumulative request bytes, 256 output
units per call. Provider usage and local work are reported separately.
Local work counts modeled field visits, routing inspections, gate and
admission checks; sorting/hashing/allocation and actual CPU time are
not captured. The direct-reference fused operation charges one modeled
input pass and a separate verifier. Offline provider UTF-8 bytes are
**not tokens**, and its internal compute is not counted as local work.
Failures charge the full local allowance while retaining actual counters;
provider calls/usage are never invented. A rejected or budget-exhausted
admission need not invalidate an already verified output.

The evidence records episode path, selected skill digests, proposal phase
traces, actual output, rejection or failure, costs, cumulative work and
usage, library lineage, whether locked, and final library per arm.
Ratios for provider usage and local work stay separate; zero-denominator
ratios are null. No arbitrary combined profit score or statistical
superiority is inferred. A valid output can be used in the isolated
research benchmark, but no production promotion is authorized.

## Reproduce offline

```sh
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python examples/episodic-benchmark-demo.py --report ./m9-evidence.json
```

The report is canonical JSON with digest printed by the demo. From the
same source, Python version, seed, code-ref and policy, a fresh process
reproduces the exact bytes. See the [reference summary](../research/results/m9-reference-summary.json)
and [development report](M9_DEVELOPMENT_REPORT.md).

## Explicit live opt-in (not executed during M9 development)

The existing M5 text-only provider contract and opt-in
`OpenAIResponsesProvider` are reused; the adapter is unmodified. No tools,
files, shell, model-selected URLs or generated executable code are sent to
or invoked by the provider. Only synthetic task data and bounded prompts
are sent. The host must supply its local OPENAI_API_KEY and exact model ID,
explicitly enable live calls, consent to the simulated local research
review policy, and confirm the exact worst-case number of requests.
No secret is embedded in evidence.

With one provider call per episode cap (may reduce success):
```sh
# Explicitly live: may incur charges. Run only after deciding a budget.
PYTHONPATH=src python examples/episodic-benchmark-demo.py \
  --live --model "$YOUR_EXACT_MODEL_ID" \
  --max-calls-per-episode 1 --confirm-max-calls 500 \
  --confirm-fixture-review --report ./m9-live-evidence.json
```

The default three-attempt cap has a worst-case total of 1,300 calls.
Reported tokens and elapsed wall time are retained only for live
experiments; no live cost/latency claim from the deterministic fixture.
Call ceilings and request-byte/output caps are not a monetary cap;
provider-reported actual input tokens may differ from request bytes.
If provider usage or returned identity is unknown, or the provider raises,
abort rather than retry or fabricate an evidence report. Model output may
fail to provide valid JSON/recipes and will be rejected. Live calls have
not been validated on actual models in this M9 checkpoint.

## Next steps

Independently authored benchmarks with independently adjudicated outcomes;
real-provider execution under explicit budget, robust semantic retrieval,
harder task families, authenticated review and durable library snapshots.
A provider must never be treated as sole judge of its own skill.
