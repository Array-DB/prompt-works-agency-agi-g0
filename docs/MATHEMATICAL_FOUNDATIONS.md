# TRINOESIS-369 — Mathematical Foundations (M0)

**By PromptWorks** · Triadic Cognitive Neural Architecture · Ground Zerro

This milestone implements finite geometry and pure candidate checks, not a trained graph neural network, learned routing, or new execution authority.

## Coordinate model

The existing coordinates are (layer, stage, lane) in {0, 1, 2}³. There are 27 positions and G0 = (1, 1, 1). The row, square and cube contain 3, 9 and 27 positions respectively.

Central reflection is O(v) = 2G0 − v. It is an involution, fixes only G0, and partitions the other 26 positions into 13 unordered pairs. `opposition.opposite` and `opposing_pairs` implement those definitions.

## Axial and corner anchors

The structural plane uses these distinct names:

```text
             Tools      Agents    Pipelines
Input          R1          A1          R2
Process        A4          G0          A3
Output         R4          A2          R3
```

The existing corners remain R1=(1,0,0), R2=(1,0,2), R3=(1,2,2), R4=(1,2,0). New pure coordinate references are A1=(1,0,1), A2=(1,2,1), A3=(1,1,2), A4=(1,1,0).

Geometric opposite pairs: A1/A2, A3/A4, R1/R3, R2/R4. Cross-axis A4 → A1 is a quarter turn on the structural plane (a centered rotation of the stage/lane coordinates). The existing G0 route still consists of axis-adjacent hops, not a new diagonal execution edge.

## Signed-permutation symmetries

Let M be a 3×3 integer matrix with exactly one nonzero entry, either +1 or −1, per row and per column. Define T(v) = G0 + M(v − G0).

There are 3! permutations and 2³ sign selections: 48 distinct symmetries, 24 with determinant +1 (proper rotations) and 24 with determinant −1 (orientation reversing). All preserve the cube and G0. M inverse = M transpose; composition uses matrix multiplication.

For two transformations a and b, `a.compose(b).apply(v)` means `a.apply(b.apply(v))`.

```python
from pwagig0.geometry import ConstructCube
from pwagig0.transforms import AXIAL_ANCHORS, CubeSymmetry, cube_symmetries, opposite

quarter_turn = CubeSymmetry(((1, 0, 0), (0, 0, 1), (0, -1, 0)))
assert quarter_turn.apply(AXIAL_ANCHORS["A4"]) == AXIAL_ANCHORS["A1"]
assert opposite(AXIAL_ANCHORS["A1"]) == AXIAL_ANCHORS["A2"]
assert quarter_turn.apply(ConstructCube.center()) == ConstructCube.center()
assert len(cube_symmetries()) == 48
assert len(cube_symmetries(proper_only=True)) == 24
```

## Geometry is not runtime compatibility

A transformation can be bijective and center-preserving while changing stages or lanes. For example, reflection across the stage axis takes A1 (Input/Agents) to A2 (Output/Agents); that is not automatic authority to reassign an executable role.

`validate_role_preserving_transform` checks occupied coordinate assignments, requiring stage and lane preservation, and layer preservation by default. Setting `preserve_layer=False` permits pure inspection of a layer transition, never permission to execute or activate it. Nonempty, unique, canonical source positions are required. The function returns an immutable candidate mapping or explicitly rejects it. Actual executable configuration compatibility, graph adaptation and permissions require later milestones and host checks.

## Adjacency, recursion and topology

For the grid, undirected unit local connections are 54 axis neighbors, 72 additional face diagonals, and 32 additional body diagonals. The current matrix uses only axis-adjacent routing; the extra 104 edges are counts, not implemented runtime links. Tests exercise all 729 ordered endpoint pairs through the actual existing `NeuralCapabilityMatrix.route` function, including source=target. The mandatory G0 route can repeat positions; it need not be a shortest route between endpoints.

A fully expanded recursive cube contains 27^d coordinates at depth d, with sum(27^k, k=1..d) positions across materialized levels. Existing address depth is bounded to 1..3. The tests verify child uniqueness and the depth boundary; they do not activate an expanded runtime.

Sierpiński carpet inspiration (8^d retained cells after d subdivisions), Möbius-inspired orientation and Lazy Eight scheduling are research proposals. Keeping G0 means the Construct Cube is not literally the classical carpet. No empirical cognitive benefit is inferred from their geometry.

## Testing

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

The added tests cover exact coordinates, involution, every symmetry and inverse, all 2,304 ordered symmetry compositions checked on all 27 positions, adjacency counts, all 729 actual routes, recursion bounds, invalid matrices, anchor namespaces, and role incompatibility. See [M0 development report](M0_DEVELOPMENT_REPORT.md) for actual local test results.

SCCP and the post-training adaptive graph remain research hypotheses. Refer to [the development plan](DEVELOPMENT_PLAN.md) for the next milestones.
