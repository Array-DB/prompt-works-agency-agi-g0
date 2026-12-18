# M13 — Relational Cognitive Rule Induction and Verified Program Fragments

**AGI-G0 / TRINOESIS-369 — By PromptWorks**

## Baseline and deliverables

M12 PR #8 was merged. Main commit `4c569c4b3e0d4a8a592a01a029184cd99fa336f5`
and previous development commit `0c192f9c9a08e94417e07a39b7dcf12295f62bb5`
shared the tested tree `ef750b55c3c955ad2e14c41601357e0bd1f51f93`.
All 274 previous tests passed before writing M13 code. Initial
acceptance tests were authored first and failed because the new
modules did not exist. No earlier runtime source, tests, provider
permissions or previous evidence artifacts were changed.

- [Typed induction engine](../src/pwagig0/cognition/relational_induction.py):
  bounded parameterized programs, conditional color branches, relations,
  CEGIS, strict fragment serialization, replay and target re-verification.
- [Benchmark](../src/pwagig0/cognition/relational_benchmark.py):
  five offline arms, integrity-checked independent task source,
  paired locked comparisons, separate research gates.
- [Fresh original ARC subset](../research/data/arc-agi-m13/README.md):
  60 additional unmodified, independently authored task files with
  original Apache-2.0 license and exact upstream provenance.
- Offline CLI, 12 M13 tests, reference summary and specification.

## Controlled local evidence

Tests verify input-width-parameterized stretching on a previously
unseen grid size, foreground-mask XOR with an induced output color,
conditional recoloring by object area, bounded translation/alignment,
ray extension and periodic completion. Counterexamples reject conflicting
branches and trigger rechecking of earlier examples after a mapping
changes. A conditional fragment is written, restored, replayed and
re-verified on a different target demonstration; tampering and an
incompatible target are rejected. These are engineering fixtures,
not evidence of unrestricted intelligence or broad independent transfer.

## Development evidence (not locked)

24 original ARC training-directory tasks selected by fixed filename offsets.
Initial M13 full and CEGIS each solved 1/24. Development-only adjustment:
replace one-pass counterexample binding with an active-constraint loop
that revisits earlier demonstrations after refinement, tighten fragment
source validation and simplify equivalent panel shape checks. Search
ceiling and grammar unchanged. Final development scores before freeze:

| Arm | Exact tasks / 24 | Training fits | Candidate attempts | Modeled work |
|---|---:|---:|---:|---:|
| M11 wide | 1 | 1 | 2,108 | 1,265,410 |
| M12 single | 2 | 3 | 6,820 | 2,969,569 |
| M12 compose | 3 | 4 | 6,665 | 3,720,325 |
| M13 full | 1 | 2 | 4,487 | 2,816,919 |
| M13 CEGIS | 1 | 2 | 4,487 | 2,823,568 |

M13's exact task `25ff71a9` (translate all objects downward one row)
was not solved by the three controls. M13 did not match M12's other
development capabilities: this new grammar is not a superset of M12.
The additional training fit `25d8a9c8` was not an exact task solve and
one query execution failed. Initial one-pass CEGIS work was 2,820,269;
the restarted refinement version performed 39 counterexample checks
and required more work, not less.

## Frozen fresh locked evidence — narrow gain, review only

36 original evaluation-directory tasks (38 test pairs), disjoint by
task path, task ID and SHA-256 from M11/M12, retrieved only after
solver freeze. No locked results informed the solver's grammar,
order, ceiling or parameters.

| Arm | Exact tasks / 36 | Exact pairs / 38 | Training fits | Candidate attempts | Modeled work |
|---|---:|---:|---:|---:|---:|
| M11 wide | 0 | 0 | 0 | 3,276 | 2,994,974 |
| M12 single | 0 | 0 | 0 | 11,520 | 9,624,302 |
| M12 compose | 0 | 0 | 0 | 11,520 | 11,952,335 |
| M13 full | 2 | 3 | 2 | 6,616 | 6,450,981 |
| M13 CEGIS | 2 | 3 | 2 | 6,616 | 6,461,779 |

M13's exact tasks are:
- `31d5ba1a`: equal-sized vertical panels, foreground-mask XOR,
  learned output palette `0 → 0, 1 → 6`.
- `34b99a2b`: horizontal panels separated by a uniform divider,
  foreground-mask XOR, learned output palette `0 → 0, 1 → 2`.

Both templates were found in five attempts. Their task-local fragments
were replay-verified before query execution. All three earlier controls
abstained on both, and M13 abstained on the remaining 34 tasks.
The two tasks share one underlying rule family: this is **not**
evidence of broad multi-domain cognitive generalization.

The paired locked counts are two M13-only solves, zero control-only,
zero both, and 34 neither versus each prior arm. The matched full fit
has two both-solved and 34 neither. CEGIS found 49 demonstration
counterexamples across candidates, but no additional locked solves
and 10,798 more modeled work than full binding (about 0.17% more).
Consequently:
- Relational gate: **review-only**, more exact solves than all prior controls.
- CEGIS gate: **rejected**, no accuracy gain over full binding.
- No production approval, cross-task automated fragment admission,
  independent third-party review or architectural superiority.

M13's standalone grammar leaves many M12 capabilities out;
retaining M12 as a baseline and eventual skill-first fallback matters.
There is no physical compute, latency, cost or live LLM evidence.
Different grammars and metering primitives forbid direct economic
claims. The sample is small, public and nonrepresentative; exact
disjointness does not rule out related task patterns.

## Reproduction and verification

CPython 3.12.16; no additional dependencies; no live provider calls.

| Verification | Result |
|---|---|
| Preserved M0–M12 tests | 274/274 |
| New M13 tests | 12/12 |
| Total unittest cases | 286/286 |
| Architecture diagnostic, Node bridge, original transfer smoke | Pass |
| M8, M9, M10 evidence digests | Exact original values |
| M11 and M12 full evidence replay | Byte-identical |
| M13 first frozen run and fresh-process replay | Byte-identical |
| Actual live LLM calls | 0 |

- Pinned ARC commit: `399030444e0ab0cc8b4e199870fb20b863846f34`
- Raw M13 manifest SHA-256: `a678cfa2a538b68b5db05ef9db1531623452ccdaa6c1ccd7799796766ab520d7`
- Pre-lock solver SHA-256: `666b84b65a1130cbf75b92a7919ba7ad81a3628b9be312f10d540b9f62313c76`
- Full evidence digest: `c5a3232e89bde9b3823ce5b2ddfb88b4dc037dd70c2a8831576574408e9fc149`

See [technical specification](RELATIONAL_INDUCTION.md) and
[reference summary](../research/results/m13-reference-summary.json).

The next research question is whether a skill-first portfolio of
replay-verified M11/M12/M13 primitives, compositional fragments and
semantic/OOD eligibility can preserve earlier capabilities and increase
exact solves under a common budget on new unseen tasks. Keep the
matched full-fit control unless CEGIS demonstrates real net benefit.
