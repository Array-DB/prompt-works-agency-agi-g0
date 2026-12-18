import unittest
from pwagig0.m17_isolation import subproblems, predict_locked, score_locked
class IsolationTests(unittest.TestCase):
    def test_extract(self):
        x=("x",)
        child=("product",x,x)
        self.assertEqual(subproblems(("sum",child,("const",1))), (child,))
    def test_score(self):
        predictions=predict_locked(("sum",("x",),("const",1)),(3,4),budget=20)
        self.assertTrue(score_locked(predictions,((3,4),(4,5))))
        self.assertFalse(score_locked(predictions,((3,9),(4,5))))
    def test_budget(self):
        self.assertIsNone(predict_locked(("x",),(3,4),budget=1))
    def test_missing(self):
        self.assertFalse(score_locked(None,((3,4),)))
