import unittest
from pwagig0.m17_constraints import interval, checked_predict

class ConstraintTests(unittest.TestCase):
    def test_signed_product(self):
        self.assertEqual(interval(("product", ("x",), ("x",)), (-2, 3)), (-6, 9))
    def test_difference(self):
        self.assertEqual(interval(("difference", ("x",), ("const", 2)), (1, 4)), (-1, 2))
    def test_checked_prediction(self):
        self.assertEqual(checked_predict(("sum", ("x",), ("const", 1)), 4), 5)
    def test_intermediate_bound(self):
        with self.assertRaises(ValueError):
            checked_predict(("difference", ("product", ("x",), ("x",)), ("product", ("x",), ("x",))), 10, magnitude=50)
    def test_invalid_expression(self):
        with self.assertRaises(ValueError):
            interval(("x", 1), (0, 1))
