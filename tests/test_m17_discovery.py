import unittest
from pwagig0.m17_discovery import discover, predict

class DiscoveryTests(unittest.TestCase):
    def test_nested_relation(self):
        result = discover(((2, 5), (3, 10), (4, 17)), budget=20000)
        self.assertIsNotNone(result.expression)
        self.assertEqual(predict(result.expression, 5), 26)
        self.assertTrue(result.rejected)
    def test_budget(self):
        result = discover(((2, 5), (3, 10)), budget=1)
        self.assertIsNone(result.expression)
        self.assertLessEqual(result.work, 1)
    def test_conflicting_demonstrations(self):
        with self.assertRaises(ValueError):
            discover(((2, 5), (2, 6)), budget=100)
    def test_replay(self):
        examples = ((2, 5), (3, 10), (4, 17))
        self.assertEqual(discover(examples), discover(examples))
