# M12 — Object-Centric Cognitive Representation and Compositional Program Synthesis

**AGI-G0 / TRINOESIS-369 — By PromptWorks**

## Baseline and deliverables

M11 PR #7 was merged. Main commit `daa27eb35f0e07d0ca84a112f117315b88321e06`
and previous development commit `2be1ea2f67f2724f4aa55e696c9851748f460f92`
shared the verified tree `ab9530411b763ab118d0905aa09492afa1118776`.
All 261 older tests passed before coding. M12 tests were written first
and initially failed on missing source modules. No earlier runtime source,
tests, original evidence, prior approvals or provider permissions changed.

- `cognition/object_cognition.py`: immutable connected-component objects,
  bounding boxes and holes; scene relations; typed selectors/actions;
  bounded palette and compositional synthesis with training-only arbitration.
- `cognition/object_benchmark.py`: fresh pinned external data loader,
  eligibility and paired comparisons against unchanged M11 wide search
  and single-object-program control; explicit rejection gates.
- [Fresh original ARC files](../research/data/arc-agi-m12/README.md):
  60 additional, independently authored, unmodified task files with
  Apache-2.0 license, exact raw file hashes and upstream Git blob IDs.
- Offline runner, 13 new tests, deterministic evidence and specification.

## Local controlled composition

A manually specified extract-and-mirror task, disjoint from external
evaluation, tests compositional capability: select the largest object,
extract it from its distractor-containing scene, then flip its cropped
grid horizontally. The correct held-out output was specified in the
acceptance test prior to retrieving locked files.

| Arm | Verified local output | Attempts | Modeled work |
|---|---:|---:|---:|
| Single object rule | Not solved | 320 | 9,297 |
| Object + spatial composition | Exact | 162 (2 composed) | 5,331 |

This verifies the narrow local mechanism, not independently authored
generalization or measured compute savings. Source discovery/verification
is not automatically converted into future library skills.

## Development evidence (not locked)

24 original ARC training-directory tasks selected by fixed filename offsets.
The initial development run solved 2/24 M11, 4/24 single and 3/24 composition.
Development-only adjustment: prefix 128 to 160, beam 8 to 6, deduplicate
intermediate demonstration-output behaviors. Candidate ceiling unchanged.
The final development run, before retrieval of the evaluation files:

| Arm | Exact tasks / 24 | Candidate attempts | Modeled work |
|---|---:|---:|---:|
| M11 wide | 2 | 2,005 | 1,596,570 |
| Object single | 4 | 6,707 | 2,714,530 |
| Object compose | 4 | 6,761 | 3,674,510 |

The two additional exact development tasks versus M11 are `0b148d64`
(rare-color object extraction) and `1e0a9b12` (gravity-down transformation).
All four object solves used single object rules within both arms.
The development set is used to adjust search; it is not independent
confirmation of the tuned algorithm.

## Frozen fresh locked evidence — rejected

36 original evaluation-directory tasks, 37 test pairs, disjoint from M11
by source path, task ID and raw file SHA-256. These files were fetched only
after solver freeze. All candidate plans use task demonstrations only,
with gold test outputs outside the train/search view.

| Arm | Exact tasks / 36 | Training fits | Candidate attempts | Modeled work |
|---|---:|---:|---:|---:|
| M11 wide | 0 | 0 | 3,276 | 3,085,856 |
| Object single | 0 | 0 | 11,520 | 9,826,049 |
| Object compose | 0 | 0 | 11,520 | 12,191,847 |

All 36 tasks, all three arms, abstained; zero exact test pairs. The
composition arm evaluated 1,881 composition candidates. All 36 locked
paired comparisons are neither-solved against both controls. No task
was discarded, no test label was fed to synthesis, and no locked result
was used to adjust the representation, grammar or search budget. The
first-run full evidence is byte-identical to the subsequent example runner.
Both research gates reject zero exact improvement.

The local composition mechanism works, and the added representation made
two additional development tasks expressible, but that did not transfer to
this locked subset. Spatial object segmentation alone is insufficient:
conditional/relational rules, constructive subgrid patterns and learned
parameterized multi-stage algorithms remain open research. Increasing
search cost over an inadequate program space does not establish reasoning.
M11's grammar and M12's are different sizes, and their work counters model
different primitives; no measured latency/cost superiority is claimed.

## Reproduction and verification

CPython 3.12.16; no additional dependencies; no live provider calls.

| Verification | Result |
|---|---|
| Preserved M0–M11 tests | 261/261 |
| New M12 tests | 13/13 |
| Total unittest cases | 274/274 |
| Architecture diagnostic and Node bridge | Pass |
| Original offline transfer | Pass |
| M8, M9, M10 evidence digests | Exact original values |
| M11 full evidence replay | Byte-identical |
| M12 first run, full fresh-process replay and summary | Byte-identical |
| Actual live LLM calls | 0 |

Use [the technical specification](OBJECT_COGNITION.md) and
[reference summary](../research/results/m12-reference-summary.json).

- Pinned ARC commit: `399030444e0ab0cc8b4e199870fb20b863846f34`
- Fresh raw manifest SHA-256: `23d843ef91bcf39eda2ed5684644c5e9642a0b19ad91088976576f8fd57e7c64`
- Pre-lock solver SHA-256: `600d9b63410bf688f137b489364e02088c10a1c1585da6729175754193723892`
- Full evidence digest: `769cf7954e7df8f20db3b0f19a3ef9d7450581df9353d72a67abb21b1d54cd42`

External benchmark authorship is not independent reviewer validation. The
public subsets are small and nonrepresentative. Exact filename/hash
disjointness does not rule out related task patterns. No external
generalization, AGI, production promotion or architectural superiority
has been demonstrated.
