import unittest
from pwagig0.m17_arc_bridge import prefixes, admission
from pwagig0.cognition.skill_graphs import SkillGraph, SkillNode
from pwagig0.cognition.cross_domain_discovery import GridPlan
class ArcBridgeTests(unittest.TestCase):
    def test_prefix(self):
        node=SkillNode((0,),GridPlan((),()))
        graph=SkillGraph((node,SkillNode((1,),GridPlan((),()))))
        self.assertEqual(prefixes(graph),(SkillGraph((node,)),))
    def test_no_promotion(self):
        self.assertEqual(admission()["verdict"],"rejected")
