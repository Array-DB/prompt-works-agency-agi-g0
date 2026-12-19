"""Acceptance: labeled intermediate qualification and fail-closed reuse."""
import unittest
from dataclasses import replace
from pwagig0.cognition.cross_domain_discovery import ArcPair, GridMeter, GridOp, GridPlan, TrainingView
from pwagig0.cognition.skill_graphs import SkillGraph, SkillNode, certify_talent, execute_graph
from pwagig0.m17_decomposition import Evidence
from pwagig0.m17_native_evaluation import repair_native

class PrefixQualificationTests(unittest.TestCase):
    def setUp(self):
        self.prefix=SkillGraph((SkillNode((0,),GridPlan((GridOp.FLIP_X,),())),))
        self.source=SkillGraph(self.prefix.nodes+(SkillNode((1,),GridPlan((GridOp.FLIP_Y,),())),))
        self.target_graph=SkillGraph(self.prefix.nodes+(SkillNode((1,),GridPlan((GridOp.TRANSPOSE,),())),))
        def view(name,grid,graph):
            return TrainingView(name,(ArcPair(grid,execute_graph(graph,grid,GridMeter())),),(grid,))
        self.source_view=view("prefix-source",((1,2,3),(4,5,6)),self.source)
        self.talent=certify_talent(self.source,self.source_view,GridMeter())
        self.target=view("prefix-target",((1,2,1),(3,4,5)),self.target_graph)
        self.labels=tuple(view(f"prefix-label-{i}",((i,1,2),(3,4,0)),self.prefix) for i in (6,7,8))

    def test_positive_certificate_replays_and_is_used(self):
        from pwagig0.m17_prefix_qualification import qualify_prefix
        meter=GridMeter(100000)
        result=qualify_prefix(self.talent,self.prefix,self.labels,meter)
        self.assertIsNotNone(result.certificate)
        self.assertTrue(Evidence.verify(result.evidence))
        records=[]
        graph=repair_native(self.talent,self.target,meter,records,prefix_certificates=(result.certificate,))
        self.assertIsNotNone(graph)
        self.assertIn("prefix-qualified",[r.event for r in records])
        self.assertEqual(execute_graph(graph,self.target.demonstrations[0].inputs,GridMeter()),self.target.demonstrations[0].outputs)

    def test_duplicate_inputs_and_bad_label_rejected(self):
        from pwagig0.m17_prefix_qualification import qualify_prefix
        duplicate=replace(self.labels[0],task_id="duplicate")
        bad=replace(self.labels[-1],demonstrations=(ArcPair(self.labels[-1].demonstrations[0].inputs,((0,),)),))
        for labels in ((self.labels[0],duplicate,self.labels[2]),self.labels[:2]+(bad,)):
            result=qualify_prefix(self.talent,self.prefix,labels,GridMeter(100000))
            self.assertIsNone(result.certificate)
            self.assertTrue(Evidence.verify(result.evidence))

    def test_strict_reuse_rejects_missing_or_tampered_certificate(self):
        from pwagig0.m17_prefix_qualification import qualify_prefix
        certificate=qualify_prefix(self.talent,self.prefix,self.labels,GridMeter(100000)).certificate
        for certs in ((),(replace(certificate,anchor="0"*64),)):
            records=[]
            self.assertIsNone(repair_native(self.talent,self.target,GridMeter(100000),records,prefix_certificates=certs))
            self.assertIn("prefix-unqualified",[r.event for r in records])

    def test_pinned_cli_enforces_strict_prefix_policy(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from pwagig0.m17_benchmark_entry import main
        with TemporaryDirectory() as d:
            root=Path(d)
            args=["m17", "--repo",d,"--dataset",d,"--solver-pin","solver",
                  "--manifest-pin","manifest","--report",str(root/"report.json")]
            with patch("sys.argv",args), patch("pwagig0.m17_benchmark_entry.load_pinned",return_value=((),())), \
                 patch("pwagig0.m17_benchmark_entry.run_blind",return_value={"evidence_digest":"test"}) as run:
                self.assertEqual(main(),0)
                self.assertIs(run.call_args.kwargs["strict_prefixes"],True)
