# M5 — Augmented LLM Integration and Post-Training Cognitive Layer

**AGI-G0 / TRINOESIS-369 — By PromptWorks**

## Contents

1. Research architecture and preserved contracts
2. Restricted provider interface
3. Graph-directed prompt composition
4. Equal-cap comparison and resource accounting
5. Evaluation, evidence and review gate
6. Reproduction and explicitly opted-in live run
7. Limits and future research

## 1. Research architecture and preserved contracts

M5 supplies an isolated research path for text prompts above a fixed
provider model. It does not update model parameters, train a model,
activate a capability, execute model-generated code, assemble agents,
grant tools, change existing PatternEngine handlers or the original
G0 router, or write to the registry. M0–M4 and existing runtime/bridge
contracts stay unchanged.

```text
Immutable M2 source and compatible proposal
  -> host-declared prompt bindings at planned graph positions
  -> fixed three-stage prompt workflow
  -> explicitly trusted text-only provider
  -> bounded parsed answer and resource trace
  -> grouped held-out comparison / review-only evidence
```

M4's synthetic rejected preference revision is **not** adopted.
For this experiment, graph weights and topology are held fixed and
the experiment uses one reproducible M2 configuration recomposition.
This is prompt-level post-training orchestration, not trained neural
network weights or verified improvement in general cognition.

## 2. Restricted provider interface

`pwagig0.providers` supplies typed immutable `ProviderSpec`,
`TextRequest` and `TextResponse`. Each provider identity fixes its
provider ID, model ID and usage-kind declaration. Requests contain only
bounded instructions, textual input, output-unit allowance, and a
local trial seed. The trusted adapter must not access evaluation labels,
invoke tools or run runtime capabilities. No I/O occurs at import.

| Provider | Mode | Usage |
|---|---|---|
| DeterministicTextProvider | Offline reference algorithm; not an LLM | UTF-8 input/output bytes, explicitly a proxy |
| OpenAIResponsesProvider | Explicit host opt-in, text-only Responses API | Provider-reported input/output tokens, if returned |

The concrete API adapter uses the fixed official
`POST https://api.openai.com/v1/responses` HTTPS endpoint, host-supplied
API key, model, input, instructions, max_output_tokens, store=false,
stream=false. No tool declarations, conversation IDs, model-controlled
URLs, file attachments, background requests, or redirects. No retries.
A host key is never written to report data or printed. Its timeout is
a network socket timeout, not a hard end-to-end deadline. The response
body is bounded; only completed assistant output_text is collected.
Reasoning items are not collected; refusal, incomplete, unexpected
tool/function output or invalid responses fail closed. Usage from valid
response envelopes is retained even on refusal or incomplete output.
API/network failures may have incurred unknown usage: halt the benchmark
rather than retry or report zero. Returned model ID must match the
declared ID exactly; model aliases may therefore fail on resolution to
a different snapshot. `store=false` is a request setting, not a promise
of zero retention or privacy. Public synthetic inputs only in the demo.

Official API references checked during M5 implementation:

- [Developer quickstart](https://developers.openai.com/api/docs/quickstart)
- [Create a model response](https://developers.openai.com/api/reference/resources/responses/methods/create)
- [Counting tokens](https://developers.openai.com/api/docs/guides/token-counting)

The HTTP integration is tested with mocked responses only. No live API
request occurred during development; live model/credential accessibility
and response compatibility remain to be verified by the authorized host.
The provider is extensible through a trusted host implementation,
not a sandbox for arbitrary third-party adapter code.

## 3. Graph-directed prompt composition

`GraphPromptWorkflow` checks the immutable configuration, the actual
M1 spatial route and the M2-compatible capability assignments. Every
visited hop destination must have a unique explicit host binding to
a fixed prompt focus (normalize, deduplicate, order). M5 supports the
three canonical pattern identifiers planning, critic_reviewer and
reflection with exactly three planned hops. Other pattern sets or
missing bindings are rejected; the original architecture's general
3/6/9 route and six-operation contracts are untouched.

Every stage receives the complete task instructions and original input
records plus the bounded parsed previous answer, if any. Host-only
template constants determine instructions. Configuration pattern order
chooses stage instruction and graph route positions select capability
focus. Candidate-provided strings never become system instructions.
Model output is parsed as a JSON array of bounded strings, not executed.
Intermediate answers are supplied as data, not privileged instructions.
No external retrieval, retrieval-augmented generation, or runtime
PatternEngine execution is implied by these prompt labels.

Four fixed arms:

1. Direct (model-only when a real model is used): one direct request.
2. Conventional: planning → critic review → reflection, three requests.
3. Static TCNA: incumbent pattern order plus host focus from graph slots.
4. Candidate TCNA: one reproduced M2 recomposition, with identical
   matrix digest and host capability bindings.

The candidate is fixed before trials; no development or held-out output
re-selects, rewrites, promotes or adapts it. This tests a small configured
subsystem, not geometric or recursive intelligence. All arms use the
same provider and equivalent resource ceilings; their **actual**
consumption is intentionally measured rather than forced to equality.

## 4. Equal-cap comparison and resource accounting

`ProviderBudget` is separate from runtime permissions. Every trial is
allowed up to three requests, a strict cumulative UTF-8 prompt content
byte cap, and a total requested output-token cap (byte units in offline
mode). The one-call baseline may reserve the whole output allowance;
three-stage arms get an equal split of that allowance across stages.
Unused reserved output is not reallocated. Exact HTTP framing overhead
is not part of the content-byte count.

Preflight the maximum planned request count and total output reserve
before any provider call. Enforce per-call/total request count, prompt
bytes, and reserved output allowance before sending. Count each attempted
provider invocation, including a failure. The reported input-token
limits are **post-call checks**, not hard pre-call token or monetary
caps; the next request is not sent after global exhaustion or violation.
A single request can overshoot a reported input-token ceiling. The
adapter requests max_output_tokens and a returned output over that cap
halts the benchmark. Request failures with unknown usage, model identity
drift, and unknown or inconsistent usage halt further requests. Skipped
trials remain incorrect/failures. No retries.

EvaluationPolicy supplies repeats, seed, max calls (additional ceiling),
paired bootstrap and review thresholds; its M3 shortlist and adapter
work-unit fields are not used in M5. No provider seed parameter is sent
to OpenAI; paired seeds identify trial metadata but do not guarantee
real-model determinism.

Record per call: model ID, status, pattern, graph position, capability
reference, request/response hashes, parsed answer, seed, prompt bytes,
reserved output, known input/output usage, failure, and measured
round-trip wall-clock service + network time for live adapters. Offline
latency is deliberately omitted for deterministic evidence. Summaries
retain known usage, unknown-usage call count, and charged-usage
proxy (known input+output units, conservative charge on failures).
A failure charge is not observed billing.

Optional caller-declared USD micros per million input/output tokens may
compute an estimate using known usage; no cache discounts, taxes,
dynamic prices or billed charges are inferred. Costs are unknown when
usage is unknown. Actual billed cost remains null until external invoice
reconciliation. Byte-proxy counts never become token or dollar claims.
No rate is supplied automatically and no monetary hard cap is asserted.

## 5. Evaluation, evidence and review gate

Use M3's immutable grouped development/validation/test data. The demo
contains 20 related public synthetic record-normalization tasks, 10
families, 12/4/4 tasks by split, two repeats per arm. Correct answers
are independent explicit labels. Group separation and duplicate screening
are reused; no secret locked test set or independent dataset is
asserted. Inputs include Unicode casefolding, whitespace, duplicate and
sorting challenges.

Run four frozen arms on all partitions; no test-driven selection.
The canonical report includes the dataset, source and candidate hashes,
proposal hash, prompt template digest, provider identity, policy, budget,
code ref, environment, traces, outcomes, metrics, comparisons and gate.
The provider sees original inputs and prior parsed answer only,
not expected outcomes or split/group identifiers. A trusted adapter
could otherwise infer task provenance; this is not a security sandbox.

Accuracy and repeat output consistency use M3 group-macro metrics.
Compare candidate test group accuracies against all three controls
through paired group-bootstrap descriptive intervals; no significance
or independence claim. Gate requires adequate held-out groups,
no failures or low consistency, gain and strictly positive lower
interval against all controls, bounded charged usage ratio, no
earlier partition failures or benchmark halt. Deterministic proxy
runs are always ineligible for promotion. Even a passing real run
would only be review-eligible: execution approval is always false.

## 6. Reproduction and explicitly opted-in live run

Offline (default, no credential, no paid requests):

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 examples/augmented-llm-demo.py --seed 369 \
  --code-ref "$(git rev-parse HEAD)" --report m5-evidence.json
```

Create a new report path for another run. Same code ref, provider,
dataset, Python version, seed and policy yield identical offline JSON.
Live reports include real wall time and may differ by response.

The optional live mode sends only the bundled **public synthetic**
records to OpenAI. It can incur API charges. The following is for the
authorized host to run deliberately, after choosing an actual available
model ID and evaluating the cost, token allowance and account settings.
Set OPENAI_API_KEY securely in the host environment (never commit it).
No key is required or read in offline mode.

```bash
# Set AGI_G0_MODEL to the exact model ID expected in API responses.
# The complete fixed benchmark schedules up to 400 generation calls.
PYTHONPATH=src python3 examples/augmented-llm-demo.py \
  --live --model "$AGI_G0_MODEL" --confirm-max-calls 400 \
  --output-units-per-trial 768 --seed 369 \
  --code-ref "$(git rev-parse HEAD)" --report m5-live-evidence.json
```

This example explicitly opts into 400 possible paid requests, not a
400-token or monetary budget. Decrease/adjust the experiment and
provider ceilings in code if this is too expensive; a call cap below
the fixed benchmark's required count fails preflight. Exact model
availability, provider charges, and appropriate output allowance must
be checked by the host. A larger reasoning model may consume the cap
before emitting text and fail; failures are retained. The API key is
never printed or embedded in the evidence. The report path is created
exclusively; keep research reports private if they contain sensitive
task data. Do **not** send private or secret data through the example.

## 7. Limits and future research

M5 implements a callable provider seam and controlled benchmark,
not a measured LLM performance advance. No actual provider calls,
model costs or real-model latencies were measured during this milestone.
The proxy provider simply computes the correct normalization directly;
all four arms exist to test orchestration, resource reporting and
negative-result handling. The real model's behavior may differ.
Only one closed-world synthetic task family is implemented. Independent
datasets, task variety, calibrated provider budgets, actual invoices,
random/greedy search controls, model-alone and conventional comparisons
under equivalent limits, ablations (including graph binding and
pattern order), and transfer evaluation remain necessary. M6 must
retain host authorization and use independently evaluated transfer,
not this public synthetic benchmark as production evidence.
