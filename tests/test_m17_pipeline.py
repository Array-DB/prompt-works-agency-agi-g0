import unittest
from pwagig0.m17_pipeline import run_pipeline
class PipelineTests(unittest.TestCase):
    def test_repair(self):
        x=("x",)
        root=("sum",("product",x,x),("const",2))
        result=run_pipeline(root,((2,5),(3,10),(4,17)),(5,),budget=20000)
        self.assertEqual(result.predictions.pairs,((5,26),))
        self.assertLessEqual(result.work,20000)
    def test_exhaustion(self):
        result=run_pipeline(("x",),((2,5),),(5,),budget=1)
        self.assertIsNone(result.predictions)
        self.assertLessEqual(result.work,1)
