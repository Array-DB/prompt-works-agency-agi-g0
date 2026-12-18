"""M16 offline acceptance tests, written before the family engine."""
from dataclasses import replace
import unittest

from pwagig0.cognition.cross_domain_discovery import ArcPair, TrainingView, GridMeter, GridOp, GridPlan, GridBudgetExceeded
from pwagig0.cognition.relational_induction import RelationalProgram, ScaleRule, ScaleMode, Factor, FactorKind
from pwagig0.cognition.skill_graphs import SkillGraph, SkillNode, certify_talent, execute_graph
from pwagig0.cognition.adaptive_eligibility import calibrate, calibrate_arbitration, NegativeMemory
from pwagig0.cognition.cognitive_families import (
    discover_families, verify_family, fit_family, FamilyObservation, qualify,
    select_family, encode_sequence, decode_sequence, source_group,
)

def tile_task(task_id, factor, a=(1,2), b=(3,4,5)):
    return TrainingView(task_id,(ArcPair((a,), (a*factor,)),ArcPair((b,), (b*factor,))),(((8,9),),))

def scale_graph(n,mode=ScaleMode.TILE):
    return SkillGraph((SkillNode((0,),RelationalProgram(ScaleRule(mode,Factor(FactorKind.CONSTANT,1),Factor(FactorKind.CONSTANT,n)))),))

def source(task_id,n,a,b,spatial=False):
    v=tile_task(task_id,n,a,b)
    graph=SkillGraph((SkillNode((0,),GridPlan((GridOp.REPEAT_X,),())),)) if spatial else scale_graph(n)
    return certify_talent(graph,v,GridMeter())

def bank():
    return (source("tiles-a",2,(1,2),(3,4,5),True),source("tiles-b",3,(4,6),(0,7,8)))

class FamiliesTests(unittest.TestCase):
    def test_multi_source_and_cross_dsl_anti_unification(self):
        a,b=bank(); meter=GridMeter()
        families=discover_families((a,b),meter)
        self.assertEqual(len(families),1)
        f=families[0]
        self.assertEqual(f.fixed_axes,(1,None))
        self.assertEqual(f.observed,((1,2),(1,3)))
        self.assertEqual(len(f.sources),2)
        verify_family(f,GridMeter())
        self.assertEqual(f,discover_families((b,a),GridMeter())[0])
        self.assertEqual(discover_families((a,),GridMeter()),())
        self.assertEqual(discover_families((a,replace(a,source_task_id="renamed")),GridMeter()),())

    def test_generalization_replayed_and_query_independent(self):
        f=discover_families(bank(),GridMeter())[0];v=tile_task("novel",5,(2,6),(4,7,9))
        r=fit_family(f,v,GridMeter())
        self.assertEqual(r.parameters,(1,5));self.assertTrue(r.novel_parameters)
        self.assertEqual(r.talent.parent_digest,f.evidence_digest)
        self.assertEqual(execute_graph(r.talent.graph,v.queries[0],GridMeter()),((8,9)*5,))
        self.assertEqual(r,fit_family(f,replace(v,queries=(((5,),),)),GridMeter()))

    def test_source_and_axis_guard(self):
        f=discover_families(bank(),GridMeter())[0]
        with self.assertRaises(ValueError):verify_family(replace(f,evidence_digest="0"*64),GridMeter())
        with self.assertRaises(ValueError):verify_family(replace(f,fixed_axes=(None,None)),GridMeter())
        v=TrainingView("wrong-axis",(ArcPair(((1,2),),((1,2),(1,2))),),(((4,5),),))
        with self.assertRaises(ValueError):fit_family(f,v,GridMeter())
        v=tile_task("renamed-source",2,(1,2),(3,4,5))
        with self.assertRaises(ValueError):fit_family(f,v,GridMeter())
        with self.assertRaises(GridBudgetExceeded):verify_family(f,GridMeter(1))

    def test_distinct_source_contents_even_reordered(self):
        a,_=bank();v=tile_task("other-id",2,(1,2),(3,4,5))
        v=replace(v,demonstrations=v.demonstrations[::-1])
        b=certify_talent(scale_graph(2),v,GridMeter())
        self.assertEqual(source_group(a.source_demonstrations),source_group(b.source_demonstrations))
        self.assertEqual(discover_families((a,b),GridMeter()),())

    def test_qualification_requires_independent_groups_and_exact_success(self):
        f=discover_families(bank(),GridMeter())[0];key=f.evidence_digest
        good=tuple(FamilyObservation(key,"case-"+str(i),True) for i in range(3))
        self.assertEqual(qualify((f,),good),(key,))
        self.assertEqual(qualify((f,),good[:2]),())
        with self.assertRaises(ValueError):qualify((f,),good+good)
        self.assertEqual(qualify((f,),good+(FamilyObservation(key,"case-3",False),)),())

    def test_select_budget_and_negative_evidence(self):
        b=bank();f=discover_families(b,GridMeter())[0];v=tile_task("new",5,(2,6),(4,7,9))
        p=(f.evidence_digest,)
        r=select_family(v,b,(f,),p,calibrate(()),calibrate_arbitration(()))
        self.assertEqual(r.status,"family-train-verified"); self.assertTrue(r.novel_parameters)
        self.assertLessEqual(r.attempts,320);self.assertLessEqual(r.work,2_000_000)
        bounded=select_family(v,b,(f,),p,calibrate(()),calibrate_arbitration(()),max_work=1)
        self.assertLessEqual(bounded.work,1);self.assertIsNone(bounded.talent)
        wrong=TrainingView("wrong-order",(ArcPair(((1,2),),((1,1,1,2,2,2),)),),(((4,5),),))
        r=select_family(wrong,b,(f,),p,calibrate(()),calibrate_arbitration(()))
        self.assertGreaterEqual(r.negative_count,1)
        disabled=select_family(v,b,(f,),(),calibrate(()),calibrate_arbitration(()))
        self.assertIsNone(disabled.family_digest)

    def test_sequence_representation_boundary(self):
        alphabet=("A","B","C")
        self.assertEqual(decode_sequence(encode_sequence(("C","A"),alphabet),alphabet),("C","A"))
        with self.assertRaises(ValueError):encode_sequence(("D",),alphabet)
        with self.assertRaises(ValueError):decode_sequence(((1,),(2,)),alphabet)
        with self.assertRaises(ValueError):encode_sequence(("A",),("A","A"))


class ControlledBenchmarkTests(unittest.TestCase):
    def test_controlled_positive_and_counterexample(self):
        from pwagig0.cognition.family_benchmark import controlled_transfer
        r=controlled_transfer()
        self.assertEqual(r,controlled_transfer())
        self.assertEqual(len(r["qualification"]),1)
        arm=r["arms"]["qualified-family"]
        self.assertEqual(arm["metrics"]["novel_family_solves"],3)
        self.assertEqual(arm["metrics"]["solved"],4)
        self.assertIsNone(arm["episodes"][-1]["family_digest"])
        self.assertGreater(arm["episodes"][-1]["negative_count"],0)
        self.assertLess(arm["metrics"]["modeled_work"],r["arms"]["adaptive-reference"]["metrics"]["modeled_work"])

    def test_mixed_semantics_and_unobserved_variation_rejected(self):
        x,y=bank()
        v=TrainingView("stretch-source",(ArcPair(((1,2),),((1,1,1,2,2,2),)),),(((3,4),),))
        z=certify_talent(scale_graph(3,ScaleMode.STRETCH),v,GridMeter())
        self.assertEqual(discover_families((x,z),GridMeter()),())
        same=source("new-source",3,(7,9),(0,1,6))
        self.assertEqual(discover_families((y,same),GridMeter()),())



class PanelFamilyTests(unittest.TestCase):
    def test_panel_axis_and_logic_anti_unification(self):
        from pwagig0.cognition.relational_induction import PanelRule,PanelAxis,PanelSplit,PanelLogic
        from pwagig0.cognition.cognitive_families import VerifiedPanelFamily
        a=((1,0,9,1,1),(0,1,9,0,0))
        b=((1,0),(0,1),(9,9),(1,1),(0,0))
        def member(name,axis,logic,grid,output):
            v=TrainingView(name,(ArcPair(grid,output),),(grid,))
            g=SkillGraph((SkillNode((0,),RelationalProgram(PanelRule(axis,PanelSplit.DIVIDER,logic,True))),))
            return certify_talent(g,v,GridMeter())
        x=member("panel-a",PanelAxis.X,PanelLogic.AND,a,((1,0),(0,0)))
        y=member("panel-b",PanelAxis.Y,PanelLogic.XOR,b,((0,1),(0,1)))
        f=discover_families((x,y),GridMeter())[0]
        self.assertIsInstance(f,VerifiedPanelFamily)
        self.assertEqual(f.fixed_axis,None)
        self.assertEqual(set(f.logics),{PanelLogic.AND,PanelLogic.XOR})
        q=TrainingView("panel-target",(ArcPair(((2,0,8,2,2),(0,2,8,0,0)),((6,7),(6,7))),),
                       (((1,1,9,0,1),(0,1,9,1,0)),))
        result=fit_family(f,q,GridMeter())
        self.assertTrue(result.novel_parameters)
        self.assertEqual(result.talent.parent_digest,f.evidence_digest)
        self.assertEqual(execute_graph(result.talent.graph,q.queries[0],GridMeter()),((7,6),(7,7)))
        with self.assertRaises(ValueError):fit_family(f,replace(q,demonstrations=(ArcPair(a,((6,6),(6,6))),)),GridMeter())
        with self.assertRaises(ValueError):verify_family(replace(f,fixed_axis=PanelAxis.Y),GridMeter())



class IndependentBenchmarkTests(unittest.TestCase):
    def test_pinned_split_and_matched_budgets(self):
        from pathlib import Path
        from pwagig0.cognition.family_benchmark import ARM_NAMES,load_subset,run_benchmark
        from pwagig0.cognition.family_manifest import M16_MANIFEST_SHA256
        root=Path(__file__).resolve().parents[1]/"research/data/arc-agi-m16"
        with self.assertRaises(ValueError):load_subset(root,"0"*64)
        suite=load_subset(root,M16_MANIFEST_SHA256)
        self.assertEqual((len(suite.development),len(suite.locked)),(24,36))
        report=run_benchmark(suite,root=root)
        self.assertEqual(set(report["arms"]),set(ARM_NAMES))
        locked={t.view.task_id for t in suite.locked}
        self.assertFalse(locked & {b["task_id"] for b in report["bank"]})
        self.assertFalse(locked & set(report["calibration_task_ids"]))
        for arm in report["arms"].values():
            self.assertEqual(len(arm["episodes"]),60)
            for row in arm["episodes"]:
                self.assertLessEqual(row["candidate_attempts"],arm["candidate_ceiling"])
                self.assertLessEqual(row["work"],2_000_000)
        self.assertEqual(report["provider_calls"],0)
        self.assertFalse(report["execution_approved"])
        self.assertFalse(report["superiority_established"])

if __name__=="__main__":unittest.main()
