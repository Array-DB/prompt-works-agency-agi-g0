import unittest
from pwagig0.m17_comparison import paired
class ComparisonTests(unittest.TestCase):
    def test_paired(self):
        self.assertEqual(paired({"a":True,"b":False},{"a":False,"b":True}),{"candidate_only":1,"baseline_only":1,"both":0,"neither":0})
    def test_mismatch(self):
        with self.assertRaises(ValueError):
            paired({"a":True},{"b":True})
