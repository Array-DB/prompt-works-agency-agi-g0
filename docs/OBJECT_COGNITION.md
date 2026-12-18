# M12 — Object-centric cognition and bounded compositional synthesis

**AGI-G0 / TRINOESIS-369 — By PromptWorks**

## Motivation

M11 failed to fit any of 48 original ARC tasks using whole-grid symmetry,
repetition, cropping and global color mapping. Increasing the number of
rotations of that grammar cannot supply missing operations. M12 introduces
an object-centric symbolic representation, selectors and target-domain
operations. It is an isolated research layer, not a neural model or an
arbitrary executable program synthesizer. No previous runtime source or
contract is changed.

## Representation

A grid is the existing immutable M11 integer array with colors 0–9 and
dimensions no greater than 30. Four declared segmentation views:

| View | Background | Components |
|---|---|---|
| zero4 | 0 | Same color, four-neighbor |
| zero8 | 0 | Same color, eight-neighbor |
| mode4 | Most frequent color, lowest-color tie break | Same color, four-neighbor |
| multi4 | 0 | Multicolor foreground, four-neighbor |

Each object records a stable scan-order ID, exact colored cells,
translation-normalized occupied shape, primary color, area, bounding box,
rectangle flag, and enclosed complement cells (holes in the object's
binary mask). The scene contains pairwise row/column overlap, direction,
four-neighbor contact and strict bounding-box containment. Bounding-box
containment is not full topological containment, and connectivity is a
chosen hypothesis, not a learned semantic identity.

The per-scene object limit is 64. Scene perception and relation construction
are cached within a task search (never across tasks or splits). A meter
charges modeled cell/neighbor/pair operations and aborts at the common
2,000,000-unit ceiling. Work is not actual latency, wall-clock compute or
money; M11 and M12 have different primitive work models.

## Data-only object grammar

17 selectors: all, largest/smallest (all ties), singleton/non-singleton,
least-frequent primary color, unique/repeated normalized shape, rectangular/
nonrectangular, extreme top/bottom/left/right, bounding-box-contained,
touching, and partially aligned (row or column overlap but not both).
Selections are deterministically computed from the current input.

13 actions: extract selected shape union, keep/remove selected objects,
fill/outline boxes, fill holes, connect same-primary-color aligned
components, horizontal/vertical count representations (one cell per
selected object), recolor, mirror selected objects within their own
bounding boxes, move selected objects down to the first obstacle/boundary,
and render solid cropped box masks.

Object programs contain one typed representation/selector/action rule,
an optional single M11 whole-grid post-operation and a task-learned
pointwise color palette. The grammar allows no arbitrary evaluation,
external commands, generated code, network access or production tool
grants. A marker parameter is considered only when it is a color absent
from all task demonstrations' input grids; it is refused if present on an
unseen input. Paint/move collisions, output size bounds, an empty
selection or unsupported configuration reject the candidate. A nonidentity
learned palette refuses unseen colors, retaining M11's conservative contract.

The diagonal enumeration of selector, operation, and view indices supplies
bounded, deterministic hypothesis ordering. It is not a claim that the
3×3×3 topology itself improves reasoning.

## Search and evaluation

**Three arms** on the same fresh, pinned ARC-AGI subset:

- M11 wide: unchanged 91 structural-plan search, first train fit.
- Object single: up to 320 direct object rules; pointwise palette inferred
  only from original task demonstration outputs.
- Object compose: same 320-proposal/work ceiling. Evaluate the first 160
  object rules; rank distinct demonstration-output behaviors using shape
  matches, majority palette agreement, and shape distance. Explore at most
  six distinct ranked prefixes with each of nine possible M11 post-operations
  (up to 54 composition proposals). Spend the remaining ceiling on direct
  rules. Ties are deterministic. No fitting on test outputs.

A candidate must reproduce every task demonstration exactly, after fitting
its palette. Approximate scores only order intermediate hypotheses; they
are not evidence for acceptance. The input/output pair matcher is solver
local; external test answers are separate from the training view.
Prediction is fixed before scoring test output. Exact task success requires
every original test output to match. Abstentions are unsolved.
Programs are per-task proposals, not admitted into the M9 persistent skill
library, and no search state is reused across ARC tasks.

The object arms share the same candidate and work ceilings; the old 91-plan
space is a historical full-search control, not the same-sized hypothesis
space. No per-candidate or modeled work unit is a demonstrated measure of
LLM cost or architecture superiority.

## Fresh evaluation discipline

Use the next 24 source training files (sorted indices 12 through 35) and
the next 36 source evaluation files (indices 36 through 71) from the same
original ARC commit as M11. None overlap its earlier file paths, IDs or
original file hashes. See [source provenance and license](../research/data/arc-agi-m12/README.md).

The development files were retrieved before the locked files. Initial
development-only breadth/beam settings (prefix 128, beam 8) produced
3/24 composed-arm solves vs 4/24 object-only; the composition arm sacrificed
too much direct search breadth and retained redundant intermediate behaviors.
Switch to prefix 160, beam 6, deduplication by structural output digest on
demonstrations. Rerun development: 4/24 for both object arms. A local
extract-and-mirror program proved discoverable with the composition arm.
Freeze the solver before retrieving locked files. Solver file SHA-256:
`600d9b63410bf688f137b489364e02088c10a1c1585da6729175754193723892`.
Only the dataset pin was populated in the benchmark module after retrieving
the locked files. All frozen locked results are retained. The explicit
evidence gates require more exact locked solves than M11 for the object
representation and more than both controls for composition even to warrant
review; passing never grants authority.

## Reproduce

```sh
PYTHONPATH=src python examples/object-cognition-demo.py \
  --report ./m12-evidence.json
```

All M12 operations are offline, no provider calls, and all prior runtime
contracts retain their previous explicit live opt-in.
