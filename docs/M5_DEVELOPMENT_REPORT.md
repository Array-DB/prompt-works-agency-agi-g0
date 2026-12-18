# M5 — Augmented LLM Integration development report

**AGI-G0 / TRINOESIS-369 — By PromptWorks**

Base: M4 development commit `7499a65667e5e7990eda575a25cf874a4b06b8d6`,
tree `f2acdb36a618321b487e3806fc1636f2112d3e6f`. M4 GitHub checks
succeeded; local baseline 111/111 tests.

## Delivered

- `pwagig0.providers`: typed text request/response/provider contracts,
  deterministic reference provider and explicit opt-in OpenAI Responses
  API adapter (standard library, no SDK dependency).
- `cognition/llm_integration.py`: graph-position/capability-bound
  prompt stages, reproduced M2 candidate, frozen matrix, equal trial
  limits, bounded previous-answer composition, no tool execution,
  model-only/conventional/static/candidate comparison, accounting and
  review-only evidence.
- `cognition/llm_fixture.py`: explicit public synthetic grouped task
  corpus and M2 source/recomposition. Rejected M4 weights not adopted.
- Runnable offline demo and optional explicitly authorized live benchmark.
- 20 new tests, including mocked HTTP, no real API calls.

See [Augmented LLM Integration](AUGMENTED_LLM_INTEGRATION.md).

## Verification

Python 3.12.16; Node.js v24.24.0; no additional dependencies.

| Verification | Result |
|---|---|
| M0–M4 tests | 111/111 |
| M5 tests | 20/20 |
| Total unittest cases | 131/131 |
| Architecture diagnostic | Pass |
| Node bridge example | Pass |
| Existing offline transfer smoke | Pass |
| Real LLM API calls | 0 |

Tests cover opt-in and sanitized key handling, exact HTTP request and
mocked response parsing, redirection/refusal/incomplete/unexpected-tool
and malformed-response behavior, graph bindings and reproduced proposal
identity, preflight budgets, bounded prompt history, held-out-label
isolation, deterministic reports, unknown usage stop/no retry,
provider mismatch, exceeded caps, accounting estimates and review gate.

## Offline mechanism benchmark (seed 369)

Twenty synthetic normalization tasks in ten artificial families:
12 development, 4 validation, 4 test. Two repeats, four arms.
160 task trials, 400 deterministic provider calls (240 development,
80 validation, 80 held-out). Identical provider identity and trial ceilings.
The deterministic provider is an ordinary reference algorithm, NOT
a neural model. All answers are explicitly checked. It ignores
the prompt-stage instructions except for the input field and output
allowance; hence differences here are orchestration overhead only.

| Held-out arm | Correct trials | Group-macro accuracy | Calls | Total byte-proxy input + output | Mean byte-proxy per trial |
|---|---:|---:|---:|---:|---:|
| Direct (model-only analogue) | 8/8 | 100% | 8 | 3,872 | 484 |
| Conventional three-stage | 8/8 | 100% | 24 | 12,768 | 1,596 |
| Static TCNA | 8/8 | 100% | 24 | 14,192 | 1,774 |
| Candidate TCNA | 8/8 | 100% | 24 | 14,192 | 1,774 |

Candidate usage ratio: 3.6653 vs direct, 1.1115 vs conventional,
1.0 vs static TCNA. Gain 0.0 against all three controls;
descriptive paired intervals [0.0, 0.0] with only two test
groups. These artificial repetitive groups do not support
population inference. All repeats completed. No provider-reported
token usage, actual bill, or actual real-model latency was measured.

**Gate: not eligible.** Reasons: deterministic non-LLM fixture,
insufficient held-out groups (2 vs default 20), no accuracy gain
against any control, and greater byte-proxy use than direct and
conventional controls. No model training, no registry promotion,
no execution approval, no transfer claim. This is a useful negative
orchestration-overhead result, not a real-model benchmark.

## Reproduction

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 examples/augmented-llm-demo.py --seed 369
PYTHONPATH=src python3 -m pwagig0.cli doctor
PYTHONPATH=src node examples/node-bridge-demo.mjs
PYTHONPATH=src python3 -m pwagig0.cli demo-transfer --workspace ./demo-output/m5-fresh-run
```

Use a new offline transfer workspace. Use
`--code-ref "$(git rev-parse HEAD)" --report m5-evidence.json` for
a commit-identified canonical report. Digests depend on declared
code reference and Python version.

Default fixture-version report SHA-256 (Python 3.12.16, seed 369):
`2f6174cf4ae36fd1183ef193aa0dce8927cdaec124213f67be299cf1b58898a0`.

The live API code is verified against mocks and official documented
request/response fields. It has not been run with credentials,
so actual model compatibility, access, cost, accuracy and latency
remain unverified. An authorized host may opt into the documented
paid benchmark after choosing the provider model and resource
ceilings. Input-token caps are checked after each reported response;
prompt content bytes, calls and requested output caps are checked
before requests. No hard monetary cap or billed cost is claimed.

## Next milestone

M6 cognitive inheritance: governed reuse of a frozen, versioned
capability in a compatible target with independent target evaluation
and explicit host approval. Compare target prior to transfer, target
after transfer, and direct equivalent tools/model under equivalent
limits. The M5 synthetic result is not sufficient source evidence
for production capability inheritance.
