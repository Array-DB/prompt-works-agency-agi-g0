import unittest
from pwagig0.m17_native_evaluation import evaluate_native, ARMS
from pwagig0.cognition.cross_domain_discovery import TrainingView, ArcPair
from pwagig0.m17_decomposition import Evidence
class NativeEvaluationTests(unittest.TestCase):
    def test_native_arms(self):
        view=TrainingView("m17-native-fixture",(ArcPair(((1,2),),((1,2),)),),(((3,4),),))
        rows=evaluate_native(view,budget=10000)
        self.assertEqual(tuple(r.arm for r in rows),ARMS)
        self.assertTrue(all(r.work<=10000 and Evidence.verify(r.evidence) for r in rows))
    def test_invalid_budget(self):
        with self.assertRaises(ValueError):
            evaluate_native(None,budget=0)
