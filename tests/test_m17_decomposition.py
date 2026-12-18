"""M17 initial offline acceptance contracts; no provider access."""
import unittest
from pwagig0.m17_decomposition import Node, Limits, validate, solve, Evidence

class M17Contracts(unittest.TestCase):
    def test_typed_tree(self):
        validate(Node("sum", (Node("literal", value=2), Node("literal", value=3))), Limits())
    def test_invalid_operation(self):
        with self.assertRaises(ValueError):
            validate(Node("unknown"), Limits())
    def test_depth_bound(self):
        with self.assertRaises(ValueError):
            validate(Node("sum", (Node("literal", value=2), Node("literal", value=3))), Limits(depth=1))
    def test_node_bound(self):
        with self.assertRaises(ValueError):
            validate(Node("sum", (Node("literal", value=2), Node("literal", value=3))), Limits(nodes=2))
    def test_verified_solution(self):
        result, evidence = solve(Node("sum", (Node("literal", value=2), Node("literal", value=3))), expected=5)
        self.assertEqual(result, 5)
        self.assertTrue(evidence[-1].accepted)
    def test_negative_evidence(self):
        result, evidence = solve(Node("literal", value=2), expected=3)
        self.assertIsNone(result)
        self.assertFalse(evidence[-1].accepted)
    def test_deterministic_lineage(self):
        node = Node("literal", value=2)
        self.assertEqual(solve(node, expected=2), solve(node, expected=2))
        self.assertTrue(Evidence.verify(solve(node, expected=2)[1]))

if __name__ == "__main__":
    unittest.main()
