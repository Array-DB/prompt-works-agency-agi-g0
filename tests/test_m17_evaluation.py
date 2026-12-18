import unittest
from pwagig0.m17_evaluation import evaluate, ARMS
from pwagig0.m17_decomposition import Evidence

class EvaluationTests(unittest.TestCase):
    def test_six_arms(self):
        rows=evaluate(((1,2),(2,3)),((3,4),),budget=2000)
        self.assertEqual(tuple(r.arm for r in rows),ARMS)
        self.assertTrue(all(r.work<=2000 and Evidence.verify(r.evidence) for r in rows))
    def test_no_answer_leakage(self):
        a=evaluate(((1,2),(2,3)),((3,4),),budget=2000)
        b=evaluate(((1,2),(2,3)),((3,99),),budget=2000)
        self.assertEqual([r.expression for r in a],[r.expression for r in b])
    def test_replay(self):
        args=(((1,2),(2,3)),((3,4),))
        self.assertEqual(evaluate(*args,budget=2000),evaluate(*args,budget=2000))
    def test_overlap(self):
        with self.assertRaises(ValueError):
            evaluate(((1,2),),((1,2),),budget=2000)
