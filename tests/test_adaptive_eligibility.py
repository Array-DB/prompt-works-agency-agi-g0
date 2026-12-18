"""M15 offline acceptance tests — specified before implementation."""
from dataclasses import replace
from pathlib import Path
import unittest

from pwagig0.cognition.cross_domain_discovery import ArcPair, TrainingView, GridMeter, GridOp, GridPlan
from pwagig0.cognition.relational_induction import (
    RelationalProgram, ScaleRule, ScaleMode, Factor, FactorKind,
    PanelRule, PanelAxis, PanelSplit, PanelLogic,
)
from pwagig0.cognition.skill_graphs import SkillGraph, SkillNode, certify_talent, execute_graph
from pwagig0.cognition.adaptive_eligibility import (
    ShapeClass, fingerprint, similarity, CalibrationSample, calibrate,
    RouteObservation, calibrate_arbitration, NegativeMemory, target_digest,
    adapt_talent, select, Mode, CANDIDATE_CEILING,
)
from pwagig0.cognition.adaptive_benchmark import load_subset, M15_MANIFEST_SHA256, run_benchmark

ROOT=Path(__file__).resolve().parents[1]/"research/data/arc-agi-m15"


def scale(n):
    return RelationalProgram(ScaleRule(ScaleMode.TILE,Factor(FactorKind.CONSTANT,1),Factor(FactorKind.CONSTANT,n)))


def source():
    view=TrainingView("train-source",(
        ArcPair(((1,2),),((1,2,1,2,1,2),)),
        ArcPair(((3,4,5),),((3,4,5,3,4,5,3,4,5),)),
    ),(((8,9),),))
    graph=SkillGraph((SkillNode((0,),scale(3)),))
    return view,certify_talent(graph,view,GridMeter())


def target():
    return TrainingView("target",(
        ArcPair(((2,3),),((2,3,2,3,2,3,2,3),)),
        ArcPair(((4,5,6),),((4,5,6,4,5,6,4,5,6,4,5,6),)),
    ),(((8,9),),))


class FingerprintTests(unittest.TestCase):
    def test_shape_and_query_independence(self):
        v,s=source();q=target()
        a=fingerprint(v,GridMeter());b=fingerprint(q,GridMeter())
        self.assertEqual(a.shape,ShapeClass.EXPAND)
        self.assertEqual(a,fingerprint(replace(v,queries=(((9,),),)),GridMeter()))
        self.assertEqual(similarity(a,a),1000)
        self.assertGreater(similarity(a,b),600)
        self.assertLess(similarity(a,b),1000)
        self.assertNotEqual(target_digest(v),target_digest(q))

    def test_calibration_abstains_without_support(self):
        good=calibrate(tuple(CalibrationSample(s,True,"group-"+str(i)) for i,s in enumerate((900,850,800)))+
                       (CalibrationSample(700,False,"group-3"),CalibrationSample(500,False,"group-4")))
        self.assertEqual(good.threshold,800)
        self.assertTrue(good.eligible(850))
        self.assertFalse(good.eligible(700))
        self.assertFalse(calibrate((CalibrationSample(1000,True,"group-0"),)).eligible(1000))
        self.assertFalse(calibrate((CalibrationSample(1000,False,"group-0"),)*4).eligible(1000))
        self.assertFalse(calibrate((CalibrationSample(1000,True,"one-task"),)*4).eligible(1000))
        with self.assertRaises(ValueError):CalibrationSample(True,True,"group-0")

    def test_arbitration_evidence_and_safe_default(self):
        observations=(RouteObservation(ShapeClass.EXPAND,False,True,100,200),
                      RouteObservation(ShapeClass.EXPAND,False,True,100,200),
                      RouteObservation(ShapeClass.SAME,True,True,100,200),
                      RouteObservation(ShapeClass.SAME,True,True,100,200))
        policy=calibrate_arbitration(observations)
        self.assertTrue(policy.compose(ShapeClass.EXPAND))
        self.assertFalse(policy.compose(ShapeClass.SAME))
        self.assertFalse(policy.compose(ShapeClass.MIXED))
        self.assertFalse(calibrate_arbitration(observations[:1]).compose(ShapeClass.EXPAND))


class TransferTests(unittest.TestCase):
    def test_parameter_adaptation_and_lineage(self):
        _,s=source();q=target()
        result=adapt_talent(s,q,GridMeter())
        self.assertIsNotNone(result.talent)
        self.assertEqual(result.talent.parent_digest,s.evidence_digest)
        self.assertEqual(result.talent.graph.nodes[-1].skill.rule.x_factor,Factor(FactorKind.CONSTANT,4))
        self.assertEqual(execute_graph(result.talent.graph,q.queries[0],GridMeter()),((8,9,8,9,8,9,8,9),))
        self.assertEqual(s.graph.nodes[0].skill.rule.x_factor,Factor(FactorKind.CONSTANT,3))

    def test_composite_prefix_preserved(self):
        prefix=SkillNode((0,),GridPlan((GridOp.CROP,),()))
        graph=SkillGraph((prefix,SkillNode((1,),scale(3))))
        src=TrainingView("crop-source",(ArcPair(((0,1,2,0),),((1,2,1,2,1,2),)),),(((0,3,4,0),),))
        talent=certify_talent(graph,src,GridMeter())
        q=TrainingView("crop-target",(ArcPair(((0,5,6,0),),((5,6,5,6,5,6,5,6),)),),(((0,8,9,0),),))
        r=adapt_talent(talent,q,GridMeter())
        self.assertEqual(r.talent.graph.nodes[0],prefix)
        self.assertEqual(execute_graph(r.talent.graph,q.queries[0],GridMeter()),((8,9,8,9,8,9,8,9),))

    def test_forbidden_semantic_change_and_forged_source(self):
        v=TrainingView("xor-source",(ArcPair(((1,0,9,0,1),(1,1,9,1,0)),((4,4),(0,4))),),(((1,0,9,0,1),),))
        prog=RelationalProgram(PanelRule(PanelAxis.X,PanelSplit.DIVIDER,PanelLogic.XOR,True),((0,0,0),(1,0,4)))
        s=certify_talent(SkillGraph((SkillNode((0,),prog),)),v,GridMeter())
        # OR distinguishes two cases that the invariant XOR maps to the same token.
        q=TrainingView("or-target",(ArcPair(((1,0,9,1,0),(1,0,9,0,0)),((4,0),(4,0))),),(((1,0,9,1,0),),))
        self.assertIsNone(adapt_talent(s,q,GridMeter()).talent)
        with self.assertRaises(ValueError):adapt_talent(replace(s,evidence_digest="0"*64),q,GridMeter())

    def test_negative_memory_is_exact_and_bounded(self):
        m=NegativeMemory(2);a=target_digest(target());b=target_digest(source()[0])
        x,y,z="1"*64,"2"*64,"3"*64
        m.record(a,x);self.assertTrue(m.contains(a,x));self.assertFalse(m.contains(b,x))
        m.record(a,y);m.record(a,z)
        self.assertEqual(len(m.entries),2)
        self.assertFalse(m.contains(a,x))
        with self.assertRaises(ValueError):m.record("invalid",x)

    def test_selector_adaptation_and_budget(self):
        _,s=source();q=target()
        cal=calibrate(tuple(CalibrationSample(600,True,"group-"+str(i)) for i in range(3)))
        policy=calibrate_arbitration(())
        static=select(q,(s,),Mode.STATIC,cal,policy)
        adapted=select(q,(s,),Mode.ADAPTIVE,cal,policy)
        self.assertIsNotNone(adapted.talent)
        self.assertEqual(adapted.status,"adapted-train-verified")
        self.assertEqual(adapted.talent.parent_digest,s.evidence_digest)
        self.assertLess(adapted.work,static.work)
        self.assertLessEqual(adapted.attempts,CANDIDATE_CEILING)
        self.assertEqual(adapted,select(replace(q,queries=(((7,),),)),(s,),Mode.ADAPTIVE,cal,policy))
        disabled=select(q,(s,),Mode.ADAPTIVE,calibrate(()),policy)
        self.assertNotEqual(disabled.status,"adapted-train-verified")
        reference=select(q,(s,),Mode.UNGATED_REFERENCE,calibrate(()),policy)
        self.assertEqual(reference.status,"adapted-train-verified")
        bounded=select(q,(s,),Mode.SELECTIVE,cal,policy,max_work=1)
        self.assertIsNone(bounded.talent)
        self.assertEqual(bounded.status,"work-ceiling")
        self.assertLessEqual(bounded.work,1)


class BenchmarkTests(unittest.TestCase):
    def test_pinned_split_and_frozen_calibration(self):
        suite=load_subset(ROOT,M15_MANIFEST_SHA256)
        self.assertEqual((len(suite.development),len(suite.locked)),(24,36))
        with self.assertRaises(ValueError):load_subset(ROOT,"0"*64)
        a=run_benchmark(suite,root=ROOT);b=run_benchmark(suite,root=ROOT)
        self.assertEqual(a,b)
        locked={t.view.task_id for t in suite.locked}
        self.assertTrue(all(t["task_id"] not in locked for t in a["bank"]))
        self.assertTrue(all(t not in locked for t in a["calibration_task_ids"]))
        self.assertEqual(a["provider_calls"],0)
        self.assertFalse(a["execution_approved"])
        self.assertFalse(a["superiority_established"])
        self.assertEqual(set(a["arms"]),{"m11-wide","m12-single","m12-compose","m13-full","m13-cegis",
                                         "m14-direct","m14-compose","m14-reuse","m15-static","m15-adaptive","m15-selective","m15-ungated-reference"})
        for arm in a["arms"].values():
            self.assertTrue(all(r["work"]<=2_000_000 and r["candidate_attempts"]<=arm["candidate_ceiling"]
                                for r in arm["episodes"]))


if __name__=="__main__":unittest.main()
