"""Exhaustive finite-domain checks for TCNA M0, using the existing runtime."""
from dataclasses import FrozenInstanceError
from itertools import combinations, product
import unittest

from pwagig0.geometry import ConstructCube, CubeAddress, Position
from pwagig0.matrix import NeuralCapabilityMatrix, ROTOR_ANCHORS
from pwagig0.transforms import (
    AXIAL_ANCHORS, IDENTITY, CubeSymmetry, IncompatibleTransform,
    cube_symmetries, opposite, opposing_pairs, validate_role_preserving_transform,
)


class CubeMathematicsTests(unittest.TestCase):
    def setUp(self):
        self.cube = ConstructCube()
        self.positions = self.cube.positions
        self.center = self.cube.center()

    def test_exact_canonical_coordinates(self):
        self.assertEqual(len(self.positions), 27)
        self.assertEqual({p.address for p in self.positions}, set(product(range(3), repeat=3)))
        self.assertEqual(self.center.address, (1, 1, 1))

    def test_opposition_is_an_involution_preserving_midpoint(self):
        for v in self.positions:
            with self.subTest(v=v):
                w = opposite(v)
                self.assertIn(w, self.positions)
                self.assertEqual(opposite(w), v)
                self.assertEqual(tuple(a+b for a, b in zip(v.address,w.address)), (2,2,2))
                self.assertEqual(v == w, v == self.center)

    def test_exact_13_unordered_noncentral_pairs(self):
        pairs = opposing_pairs()
        self.assertEqual(len(pairs), 13)
        self.assertTrue(all(a < b and opposite(a) == b for a,b in pairs))
        flattened = [p for pair in pairs for p in pair]
        self.assertEqual(len(set(flattened)), 26)
        self.assertEqual(set(flattened), set(self.positions) - {self.center})

    def test_axial_anchors_are_distinct_from_corner_rotors(self):
        self.assertEqual(AXIAL_ANCHORS, {
            "A1": Position(1,0,1), "A2": Position(1,2,1),
            "A3": Position(1,1,2), "A4": Position(1,1,0)})
        self.assertEqual(ROTOR_ANCHORS, {
            "R1": Position(1,0,0), "R2": Position(1,0,2),
            "R3": Position(1,2,2), "R4": Position(1,2,0)})
        self.assertFalse(set(AXIAL_ANCHORS.values()) & set(ROTOR_ANCHORS.values()))
        self.assertEqual(set(AXIAL_ANCHORS.values()) | set(ROTOR_ANCHORS.values()) |
                         {self.center}, set(self.cube.face(1)))
        for anchors, pairs in ((AXIAL_ANCHORS, (("A1","A2"),("A3","A4"))),
                               (ROTOR_ANCHORS, (("R1","R3"),("R2","R4")))):
            for a,b in pairs:
                self.assertEqual(opposite(anchors[a]), anchors[b])

    def test_geometric_neighbor_counts(self):
        counts = {1:0, 2:0, 3:0}
        for a,b in combinations(self.positions, 2):
            deltas = [abs(x-y) for x,y in zip(a.address,b.address)]
            if max(deltas) == 1:
                counts[sum(deltas)] += 1
        self.assertEqual(counts, {1:54, 2:72, 3:32})
        self.assertEqual(sum(counts.values()), 158)

    def test_all_729_actual_runtime_routes(self):
        matrix = NeuralCapabilityMatrix()
        for source,target in product(self.positions, repeat=2):
            with self.subTest(source=source, target=target):
                route=matrix.route(source,target)
                self.assertEqual((route.source,route.target),(source,target))
                self.assertEqual((route.nodes[0],route.nodes[-1]),(source,target))
                self.assertTrue(route.through_g0)
                self.assertIn(self.center,route.nodes)
                self.assertTrue(all(node in matrix.nodes for node in route.nodes))
                self.assertTrue(all(sum(abs(x-y) for x,y in zip(a.address,b.address)) == 1
                                    for a,b in zip(route.nodes,route.nodes[1:])))
                expected=sum(abs(x-1) for x in source.address+target.address)
                self.assertEqual(route.hops,expected)

    def test_recursive_depth_bounds_and_unique_children(self):
        root=CubeAddress((self.center,))
        children=self.cube.child_positions(root)
        self.assertEqual(len(set(children)),27)
        leaves=[leaf for child in children for leaf in self.cube.child_positions(child)]
        self.assertEqual(len(set(leaves)),729)
        self.assertTrue(all(len(leaf.path)==3 for leaf in leaves))
        for path in ((), (self.center,)*4):
            with self.assertRaises(ValueError):
                CubeAddress(path)
        with self.assertRaises(ValueError):
            self.cube.child_positions(leaves[0])
        with self.assertRaises(TypeError):
            opposite((1,1,1))


class SymmetryTests(unittest.TestCase):
    def setUp(self):
        self.positions=ConstructCube().positions
        self.center=ConstructCube.center()
        self.transforms=cube_symmetries()
        self.identity=CubeSymmetry(IDENTITY)

    def test_exact_48_symmetries_and_24_rotations(self):
        self.assertEqual(len(self.transforms),48)
        self.assertEqual(len(set(self.transforms)),48)
        self.assertEqual(self.transforms[0],self.identity)
        self.assertEqual(len(cube_symmetries(proper_only=True)),24)
        self.assertEqual(sum(t.determinant == 1 for t in self.transforms),24)
        self.assertEqual(sum(t.determinant == -1 for t in self.transforms),24)
        self.assertEqual(cube_symmetries(),self.transforms)

    def test_all_48_are_bijections_and_preserve_center(self):
        for transform in self.transforms:
            with self.subTest(transform=transform):
                self.assertEqual({transform.apply(v) for v in self.positions},set(self.positions))
                self.assertEqual(transform.apply(self.center),self.center)
                self.assertTrue(all(transform.apply(opposite(v)) == opposite(transform.apply(v))
                                    for v in self.positions))

    def test_inverse_over_all_positions(self):
        for transform in self.transforms:
            inv=transform.inverse()
            self.assertIn(inv,self.transforms)
            self.assertEqual(transform.compose(inv),self.identity)
            self.assertEqual(inv.compose(transform),self.identity)
            for v in self.positions:
                self.assertEqual(inv.apply(transform.apply(v)),v)

    def test_group_closure_and_determinant_over_2304_compositions(self):
        group=set(self.transforms)
        for a,b in product(self.transforms,repeat=2):
            composed=a.compose(b)
            self.assertIn(composed,group)
            self.assertEqual(composed.determinant,a.determinant*b.determinant)
            self.assertTrue(all(composed.apply(v)==a.apply(b.apply(v)) for v in self.positions))

    def test_cross_axis_transposition_and_central_reflection(self):
        turn=CubeSymmetry(((1,0,0),(0,0,1),(0,-1,0)))
        self.assertTrue(turn.is_rotation)
        self.assertEqual(turn.apply(AXIAL_ANCHORS["A4"]),AXIAL_ANCHORS["A1"])
        self.assertEqual(turn.compose(turn).compose(turn).compose(turn),self.identity)
        inversion=CubeSymmetry(((-1,0,0),(0,-1,0),(0,0,-1)))
        self.assertEqual(inversion.determinant,-1)
        self.assertTrue(all(inversion.apply(v)==opposite(v) for v in self.positions))

    def test_invalid_matrices_and_types_are_rejected(self):
        malformed = ((), ((1,0,0),(0,1,0)), [[1,0,0],[0,1,0],[0,0,1]],
                     ((1,1,0),(0,1,0),(0,0,1)),
                     ((1,0,0),(1,0,0),(0,0,1)),
                     ((2,0,0),(0,1,0),(0,0,1)),
                     ((True,0,0),(0,1,0),(0,0,1)),
                     ((1.0,0,0),(0,1,0),(0,0,1)))
        for value in malformed:
            with self.subTest(value=value), self.assertRaises(ValueError):
                CubeSymmetry(value)
        with self.assertRaises(TypeError):
            self.identity.apply((1,1,1))
        with self.assertRaises(TypeError):
            self.identity.compose(None)
        with self.assertRaises(TypeError):
            cube_symmetries(proper_only=1)
        with self.assertRaises(FrozenInstanceError):
            self.identity.matrix=((0,1,0),(1,0,0),(0,0,1))

    def test_role_preservation_rejects_geometrically_valid_role_changes(self):
        all_positions=validate_role_preserving_transform(self.identity,self.positions)
        self.assertEqual(all_positions,tuple((v,v) for v in self.positions))
        change_stage=CubeSymmetry(((1,0,0),(0,-1,0),(0,0,1)))
        with self.assertRaises(IncompatibleTransform):
            validate_role_preserving_transform(change_stage,[AXIAL_ANCHORS["A1"]])
        change_layer=CubeSymmetry(((-1,0,0),(0,1,0),(0,0,1)))
        source=Position(0,1,1)
        with self.assertRaises(IncompatibleTransform):
            validate_role_preserving_transform(change_layer,[source])
        self.assertEqual(validate_role_preserving_transform(change_layer,[source],
                         preserve_layer=False),((source,Position(2,1,1)),))
        with self.assertRaises(ValueError):
            validate_role_preserving_transform(self.identity,[])
        with self.assertRaises(ValueError):
            validate_role_preserving_transform(self.identity,[source,source])
        with self.assertRaises(TypeError):
            validate_role_preserving_transform(self.identity,[(1,1,1)])
        with self.assertRaises(TypeError):
            validate_role_preserving_transform(self.identity,[source],preserve_layer=1)


if __name__ == "__main__":
    unittest.main()
