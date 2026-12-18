# M7 — Recursive Multimodal Cognitive Assemblies and Synchronization

**TRINOESIS-369 · Ground Zerro · Self-Similar Cognitive Composition Principle**

## Purpose

M7 tests whether local modality capabilities can compose into synchronized,
recursively addressed assemblies without changing the existing engine contracts.
The hypothesis is measurable: hierarchy may support reusable cognitive
composition, but its additional coordination must be justified by an observed
benefit. It is not assumed to be faster, cheaper or more intelligent.

## Typed data and geometry

| Modality | Input | Explicit local operation |
|---|---|---|
| Text | 1–64 printable ASCII characters | Trim and casefold |
| Image | 1×1 to 8×8 row-major 8-bit grayscale raster | Bright if mean pixel intensity ≥ 128 |
| Audio | 1–64 signed 16-bit mono PCM samples | Loud if peak absolute amplitude ≥ 16,384 |

At least one modality is required. Absent modalities are not synthesized.
All present features are ordered text, image, audio; the synthetic inspection
label is review if a present image is bright or present waveform is loud.
These simple operations exercise typed data flow, not semantics, speech
recognition, computer vision, or a multimodal foundation model.

Use M0's `CubeAddress` (1–3 positions, each in the 27-position cube).
G0 is `[(1,1,1)]`. The available modality slots inside G0 are
`(0,1,0)` text, `(0,1,1)` image, and `(0,1,2)` audio.
The recursive arm expands each present modality slot to a relay assembly
containing a feature leaf at relative coordinate `(0,0,0)`.

```text
G0 fusion barrier
 ├─ text relay  → text feature leaf
 ├─ image relay → image feature leaf
 └─ audio relay → audio feature leaf
```

Arrows in the diagram show containment; result messages flow toward G0.
The shallow control omits the relay layer. The flat control performs
identical extraction and fusion directly. For k present modalities:

| Arm | Cube nodes | Expansions / barriers | Messages | Coordination units |
|---|---:|---:|---:|---:|
| Flat | 0 | 0 | 0 | 0 |
| Shallow | 1+k | 1 | k | 2+2k |
| Recursive | 1+2k | 1+k | 2k | 2+5k |

The recursive assembly is a sparse, fixed-depth instance of the principle,
not an unbounded recursive search. Prefix containment provides a
strictly decreasing depth on result edges, so a canonical plan is acyclic.
For k=3 the active tree has seven nodes, not all theoretical
27-ary descendants. Geometry supplies addresses, not evidence of neural
learning or a special mathematical constant.

## Synchronization contract

Each immutable envelope binds its logical epoch, packet SHA-256, canonical
plan SHA-256, producing address, and typed feature. The parent barrier
accepts one feature per exact direct child. It rejects duplicate, stale,
future, foreign-plan, foreign-packet, unexpected-producer or wrong-modality
messages. Missing messages cannot complete a barrier. A sealed barrier
cannot be reused. Completion emits features in canonical modality order,
regardless of delivery order. The recursive arm performs leaf-to-relay
barriers first, then accepts relay messages at G0 in shuffled order.

The scheduler is deterministic for a seed. Epoch identity is caller scoped;
a caller must not reuse it for different executions of the same packet/plan
if distinguishing them matters. Hashes provide identity/integrity, not a
signature or producer authentication. This is a local sequential simulation
of asynchronous delivery, not networked, parallel or thread-safe execution.
There is no timeout, cancellation, retry or distributed consensus protocol.

## Limits and failure semantics

All experiments use immutable, fixed topology and trusted local operations.
Before extraction, calculate the required depth, active nodes, expanded
containers, messages and proxy work. Defaults: depth 3, 7 active nodes,
4 expanded containers, 6 messages, 256 work units. Reject a larger plan
without emitting output, delivering messages or executing feature primitives.
The small plan itself is constructed during preflight. There is no
dynamic tool discovery, arbitrary callbacks, network access, production
registry mutation, provider invocation, learned weight update, or
inheritance approval.

Work proxy: one unit per input element and fused feature; one per active
assembly node, accepted envelope and sealed barrier. The flat arm
has zero *cube* nodes, not zero processing; both controls charge the
same primitive work. Costs omit Python execution time, hashing, allocation,
serialization, energy, model tokens and real money. Failed evaluation
trials charge the effective allowance to prevent cheap-failure bias.

## Testing-Framework

M7 reuses M3's immutable grouped datasets, repeat consistency,
group-macro exact-match accuracy, canonical evidence snapshots and paired
group bootstrap. All three arms are predeclared and run over the same
split and seed schedule; no candidate selection or tuning occurs after
observing validation or test results. The fixture has 100 artificial item
groups with three related tasks per group, assigned 60/20/20. The report
includes per-trial output, failure, charged work, trace, task and plan
digest, seed, epoch, code reference, Python version and aggregate metrics.

The research gate requires the recursive candidate to meet the configured
accuracy gain and positive paired interval against BOTH flat and shallow
controls, work ratio, reliability and sample size limits. A gate pass
would only qualify research for review, not authorize runtime execution.
See [actual experiment](M7_DEVELOPMENT_REPORT.md).

## Run the experiment

From the repository root, using Python 3.11 or later:

```sh
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python examples/recursive-assemblies-demo.py
PYTHONPATH=src python examples/recursive-assemblies-demo.py --full --code-ref "$(git rev-parse HEAD)" > m7-evidence.json
```

The digest is of the complete canonical report, not the abbreviated
demo wrapper. Keep the same code ref, Python version, dataset and policy
for exact replay. The full report includes 1,800 trial records.

## Next research

M8 should independently assess whether assembly reuse yields a measurable
benefit on realistic, independently sourced tasks, larger workloads and
fair controls. Real multimodal providers, learned feature extraction,
authenticated durable distributed scheduling, and coupling to M4–M6
review mechanisms require their own contracts and evidence. Synthetic
agreement alone is not an AGI claim.
