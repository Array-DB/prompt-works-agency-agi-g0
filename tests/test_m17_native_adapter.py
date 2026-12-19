"""Acceptance: M17 adaptive control must use the real M15 calibrated adapter."""
import json
import unittest
from pwagig0.cognition.adaptive_eligibility import CalibrationSample, calibrate, calibrate_arbitration
from pwagig0.cognition.cross_domain_discovery import ArcPair, GridMeter, GridOp, GridPlan, TrainingView
from pwagig0.cognition.skill_graphs import SkillGraph, SkillNode, certify_talent, execute_graph
from pwagig0.m17_native_evaluation import evaluate_native, score_native

class NativeAdapterTests(unittest.TestCase):
    def test_adaptive_dispatch_and_metering(self):
        source_grid=((1,2,1),(3,4,5))
        query=((8,7,6),(5,4,3))
        source_graph=SkillGraph((SkillNode((0,),GridPlan((GridOp.FLIP_X,),())),))
        target_graph=SkillGraph((SkillNode((0,),GridPlan((GridOp.FLIP_Y,),())),))
        source=TrainingView("adapter-source",(ArcPair(source_grid,execute_graph(source_graph,source_grid,GridMeter())),),(query,))
        target=TrainingView("adapter-target",(ArcPair(source_grid,execute_graph(target_graph,source_grid,GridMeter())),),(query,))
        talent=certify_talent(source_graph,source,GridMeter())
        cal=calibrate(tuple(CalibrationSample(0,True,f"group-{i}") for i in range(10)))
        rows=evaluate_native(target,budget=100000,bank=(talent,),calibration=cal,arbitration=calibrate_arbitration(()))
        row=next(r for r in rows if r.arm=="adaptive")
        event=next(e for e in row.evidence if e.event=="adaptive-selection")
        payload=json.loads(event.payload)
        self.assertGreater(payload["adaptation_attempts"],0)
        self.assertGreaterEqual(row.work,payload["work"])
        self.assertTrue(score_native(row,(execute_graph(target_graph,query,GridMeter()),),view=target))
