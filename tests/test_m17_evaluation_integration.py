import unittest
from pwagig0.m17_evaluation import evaluate
class IntegrationTests(unittest.TestCase):
    def test_worker_anchor(self):
        rows=evaluate(((1,2),(2,3)),((3,4),),budget=2000)
        self.assertTrue(any(e.event=="prediction-anchor" for r in rows if r.solved for e in r.evidence))
    def test_repair_arm(self):
        x=("x",)
        seed=("sum",("product",x,x),("const",2))
        rows=evaluate(((2,5),(3,10),(4,17)),((5,26),),budget=20000,seed=seed,source=((1,3),(2,6)),qualification=((3,11),(4,18)))
        row=rows[-1]
        self.assertTrue(row.solved)
        self.assertTrue(any(e.event=="repair" for e in row.evidence))
