"""Native ARC counterexample-guided residual repair acceptance tests."""
import unittest
from dataclasses import replace
from pwagig0.cognition.cross_domain_discovery import ArcPair, GridMeter, GridOp, GridPlan, TrainingView
from pwagig0.cognition.skill_graphs import SkillGraph, SkillNode, certify_talent, execute_graph
from pwagig0.m17_decomposition import Evidence

class NativeRepairTests(unittest.TestCase):
    def setUp(self):
        self.input = ((1,2,3),(4,5,6))
        self.prefix = SkillNode((0,), GridPlan((GridOp.FLIP_X,),()))
        self.source = SkillGraph((self.prefix,SkillNode((1,),GridPlan((GridOp.FLIP_Y,),()))))
        source_output = execute_graph(self.source,self.input,GridMeter())
        source_view = TrainingView("repair-source",(ArcPair(self.input,source_output),),(self.input,))
        self.talent = certify_talent(self.source,source_view,GridMeter())
        self.target_graph = SkillGraph((self.prefix,SkillNode((1,),GridPlan((GridOp.TRANSPOSE,),()))))
        target_output = execute_graph(self.target_graph,self.input,GridMeter())
        self.target = TrainingView("repair-target",(ArcPair(self.input,target_output),),(self.input,))

    def test_counterexample_repairs_only_residual(self):
        from pwagig0.m17_native_evaluation import repair_native
        records=[]
        meter=GridMeter(100000)
        graph=repair_native(self.talent,self.target,meter,records)
        self.assertIsNotNone(graph)
        self.assertEqual(graph.nodes[0],self.prefix)
        self.assertEqual(execute_graph(graph,self.input,GridMeter()),self.target.demonstrations[0].outputs)
        self.assertTrue(Evidence.verify(records))
        self.assertIn("native-counterexample",[r.event for r in records])
        self.assertIn("prefix-transfer",[r.event for r in records])
        self.assertGreater(meter.work,0)

    def test_tampered_source_cannot_transfer(self):
        from pwagig0.m17_native_evaluation import repair_native
        records=[]
        self.assertIsNone(repair_native(replace(self.talent,evidence_digest="0"*64),self.target,GridMeter(100000),records))
        self.assertTrue(Evidence.verify(records))
        self.assertEqual(records[-1].event,"source-rejected")
