# M13 — Relational Cognitive Rule Induction

**AGI-G0 / TRINOESIS-369 — By PromptWorks**

## 1. Research scope

A reusable capability is a parameterized, data-only rule that can be
executed against compatible structures, verified on demonstrations and
challenged on unseen inputs. M13 extends M12's scene representation
without changing M0–M12's runtime, foundation weights, G0 contracts,
skill library, graph or provider policy. It is an isolated research engine,
not an automatically installed agent or production talent.

The purpose is to test richer **relations** rather than increase agent
count or search blindly over more transformations.

## 2. Typed program language

A program is a closed tagged union and canonical palette. Every rule
produces a token grid (base color, branch tag); a learned palette maps
observed tokens to output colors. A nonidentity learned palette fails
closed on a token never observed during training. An identity palette
permits the rule's original color semantics on new colors.

| Family | Parameters | Behavior |
|---|---|---|
| Scale | tile, stretch, alternating mirror, mask tile; constant, input height/width, nonzero color count or object count | Infer integer output/input dimension factors or simple dimension expressions |
| Panel | horizontal/vertical axis, midpoint or uniform center divider, Boolean operator, binary mask or source color | Compare matched panel cells; OR, AND, XOR, directional difference, equality, projection |
| Conditional | M12 scene view, relational/shape/numeric predicate | Branch according to area, color, dimension, holes, rarity, shape, containment, adjacency or alignment |
| Shift | selector, signed offsets, absolute or object-size relative | Move selected components together without clipping or overwriting |
| Align | moving and anchor selectors, placement and gap | Position a unique object relative to a unique anchor |
| Ray | selector and bounded direction | Fill grid background on a row/column until the boundary or an occupied cell |
| Periodic completion | row and column period | Infer repeated residues from observed colors and fill unobserved background; reject conflicts |

A panel XOR mask, for example, is the typed predicate
`(left != 0) XOR (right != 0)`. The output palette is induced from
demonstrations rather than hardcoded to one color. It is independent of
absolute panel size and foreground colors under this representation.

The grammar is deliberately finite: grids 1–30 on each axis, colors
0–9, M12 object ceiling inherited, no arbitrary Python or shell,
bounded integer parameters and at most 40 palette entries.

## 3. Synthesis and counterexamples

For demonstrations D = {(x_i, y_i)}, a rule creates tokens
T_r(x_i). A candidate is valid on D precisely when output shapes
match and there is a consistent token palette P such that
P(T_r(x_i)) = y_i for every demonstration.

1. Infer candidate factors from dimension ratios; panel shape constraints
   from input/output sizes; periods from demonstration outputs; predicate
   thresholds from object features; displacement and gap constraints from
   matching component shapes. All derived from **demonstrations**.
2. Round-robin across finite rule families; deterministic unique catalogue
   capped at 2,048, search capped at 320 candidates and 2,000,000 modeled
   work units per task. M12 scene cache is reused inside the same task.
3. Full fitting binds every demonstration's equality constraints.
4. CEGIS starts from demonstration zero, executes the provisional palette
   against demonstrations, adds the first failing demonstration as a
   counterexample and refines the palette. If inconsistent, reject the
   template. Restart checking after refinement; earlier identity-only
   success might become a failure once a nonidentity map is needed.
   Active constraints grow monotonically, so refinement terminates within
   the number of demonstrations. Canonicalize all observed constraints
   only after the candidate passes the demonstration oracle.
5. Both arms use the same grammar, ordering and ceiling, and replay the
   final bound program. First verified candidate wins; no task-specific
   information derived from query labels is available.
6. Only after a program is fitted and replay-certified does evaluation
   execute it on query inputs. Exact gold comparison occurs afterwards.

CEGIS refines palette constraints and rejects incompatible **templates**;
it does not induce unrestricted new predicate syntax, derive a formal
proof of generalization or guarantee lower work. The matched full-fit
ablation is essential. Different rule families may remain observationally
equivalent on a small training set.

## 4. Verified program fragments

`certify_fragment(program, training_view, meter)` replays every
demonstration using the bounded interpreter and constructs immutable
evidence of the program and source examples. `FragmentStore` writes
canonical data-only JSON with a SHA-256 content address and atomic
exclusive creation; reads validate exact bytes, schema, bounds, and
replay. Hashes provide content integrity, not authority or authenticity.
A pin must be retained through a trusted channel.

`reuse_fragment(fragment, target_view, meter)` separately replays the
source and all new target demonstrations, producing a new source ID and
evidence digest for the target if the same program succeeds. Mismatch,
unknown learned token, invalid geometry or exhausted work rejects the
candidate. No automatic append to M9/M10 libraries, weight change,
network use or execution permission follows. The word “verified” here
means deterministic demonstration replay, **not** a proof over all
possible inputs. Benchmark fragments are not used to solve later tasks.

## 5. Benchmark protocol and controls

The pinned fresh original ARC subset contains 24 development tasks
and 36 locked tasks. M11 and M12 are run unmodified on the very same
inputs. All five arms receive the same demonstrations for each task,
including multiple independent test pairs when present.

- M11 wide: original 91 candidates.
- M12 single: original object-only 320-candidate limit.
- M12 compose: original compositional 320-candidate limit.
- M13 full fit: relational catalogue, full binding.
- M13 CEGIS: exactly that catalogue and limit, counterexample refinement.

Metering is an approximation of modeled primitive visits, not CPU
cycles, tokens, real latency or cost, and cross-engine primitive costs
differ. The M13 work meter includes source fragment replay, which earlier
baselines do not require. Report exact task solves (all pairs correct),
pair solves, attempts, abstentions, train fits, work, counterexamples and
paired wins/losses. The relational gate permits **review only** if the
locked CEGIS arm beats all three earlier controls on exact task solves;
the CEGIS gate requires improvement over matched full fit.
Neither gate grants runtime admission or establishes superiority.

Run from repository root with Python 3.11+ (no dependencies):

```bash
PYTHONPATH=src python -m unittest discover -s tests -q
PYTHONPATH=src python examples/relational-induction-demo.py --report m13-evidence.json
```

No live provider option exists in this module. Previously governed live
interfaces are unchanged and still require explicit opt-in.
See [M13 development report](M13_DEVELOPMENT_REPORT.md).
