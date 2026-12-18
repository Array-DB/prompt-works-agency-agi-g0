import unittest
from pwagig0.m17_recomposition import search, qualify, repair
X=("x",)
ONE=("const",1)
TWO=("const",2)
class RecompositionTests(unittest.TestCase):
    def test_checked_search(self):
        result=search(((2,5),(3,10),(4,17)), budget=20000)
        self.assertIsNotNone(result.expression)
    def test_intermediate_rejection(self):
        expr=("difference",("product",X,X),("product",X,X))
        self.assertIsNone(search(((10,0),),budget=100,proposals=(expr,),magnitude=50).expression)
    def test_qualification(self):
        expr=("sum",X,ONE)
        self.assertIsNotNone(qualify(expr,((1,2),(2,3)),((3,4),(4,5))))
        self.assertIsNone(qualify(expr,((1,2),(2,3)),((2,3),(4,5))))
    def test_repair(self):
        root=("sum",("product",X,X),TWO)
        result=repair(root,((2,5),(3,10),(4,17)),budget=20000)
        self.assertEqual(result.expression,("sum",root[1],ONE))
    def test_budget(self):
        self.assertLessEqual(search(((2,5),),budget=1).work,1)
