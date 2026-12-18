"""M14 acceptance tests authored before implementation."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from pwagig0.cognition.cross_domain_discovery import (
    ArcPair, TrainingView, GridMeter, GridOp, GridPlan, CandidateRejected, GridBudgetExceeded,
)
from pwagig0.cognition.object_cognition import View, Selector, Action, ObjectRule, ObjectProgram
from pwagig0.cognition.relational_induction import (
    ScaleRule, ScaleMode, Factor, FactorKind, RelationalProgram, certify_fragment,
)
from pwagig0.cognition.skill_graphs import (
    SkillNode, SkillGraph, MergeOp, execute_graph, synthesize, CANDIDATE_CEILING,
    certify_talent, reuse_talent, import_fragment, TalentStore,
)
from pwagig0.cognition.skill_graph_benchmark import (
    load_subset, M14_MANIFEST_SHA256, run_benchmark,
)

ROOT=Path(__file__).resolve().parents[1]/"research/data/arc-agi-m14"


def factor(n):return Factor(FactorKind.CONSTANT,n)


def scale(y,x):return RelationalProgram(ScaleRule(ScaleMode.TILE,factor(y),factor(x)))


def linear(*skills):
    return SkillGraph(tuple(SkillNode((i,),skill) for i,skill in enumerate(skills)))


def task():
    return TrainingView("crop-triple",(
        ArcPair(((0,0,0,0),(0,1,2,0),(0,3,4,0),(0,0,0,0)),((1,2,1,2,1,2),(3,4,3,4,3,4))),
        ArcPair(((0,0,0,0,0),(0,5,6,7,0),(0,0,0,0,0)),((5,6,7,5,6,7,5,6,7),)),
    ),(((0,0,0,0,0),(0,8,2,1,0),(0,3,9,4,0),(0,0,0,0,0)),))


class GraphTests(unittest.TestCase):
    def test_cross_family_execution(self):
        graph=linear(GridPlan((GridOp.CROP,),()),scale(1,3))
        q=task().queries[0]
        self.assertEqual(execute_graph(graph,q,GridMeter()),((8,2,1,8,2,1,8,2,1),(3,9,4,3,9,4,3,9,4)))
        obj=ObjectProgram(ObjectRule(View.ZERO4,Selector.LARGEST,Action.EXTRACT))
        graph=linear(obj,scale(1,3))
        self.assertEqual(execute_graph(graph,((1,1,0,2),),GridMeter()),((1,1,1,1,1,1),))

    def test_dag_fork_merge(self):
        graph=SkillGraph((SkillNode((0,),GridPlan((GridOp.FLIP_X,),())),
                          SkillNode((0,),GridPlan((GridOp.FLIP_Y,),())),
                          SkillNode((1,2),MergeOp.XOR)),((0,0),(1,7)))
        self.assertEqual(execute_graph(graph,((1,0),(0,0)),GridMeter()),((0,7),(7,0)))

    def test_invalid_graphs_fail_closed(self):
        for nodes in (
                (SkillNode((1,),GridPlan((),())),),  # forward/self reference
                (SkillNode((0,),GridPlan((),())),SkillNode((0,),GridPlan((),()))), # orphan
                (SkillNode((0,),GridPlan((),())),)*4):
            with self.assertRaises(ValueError):SkillGraph(nodes)
        with self.assertRaises(ValueError):SkillNode((0,),MergeOp.XOR)
        with self.assertRaises(ValueError):SkillNode((0,0),MergeOp.XOR)
        with self.assertRaises(ValueError):SkillNode((True,),GridPlan((),()))
        with self.assertRaises(ValueError):SkillNode((0,),"run arbitrary code")
        with self.assertRaises(CandidateRejected):
            execute_graph(linear(scale(1,3)),(tuple(range(10))*2,),GridMeter())
        with self.assertRaises(GridBudgetExceeded):
            execute_graph(linear(scale(1,3)),((1,2),),GridMeter(1))

    def test_merge_shape_and_overlap_rejected(self):
        graph=SkillGraph((SkillNode((0,),GridPlan((GridOp.FLIP_X,),())),SkillNode((0,1),MergeOp.OVERLAY)))
        with self.assertRaises(CandidateRejected):execute_graph(graph,((1,2),),GridMeter())
        graph=SkillGraph((SkillNode((0,),scale(1,2)),SkillNode((0,1),MergeOp.XOR)))
        with self.assertRaises(CandidateRejected):execute_graph(graph,((1,2),),GridMeter())


class SynthesisTests(unittest.TestCase):
    def test_cross_family_synthesis_and_ablation(self):
        view=task()
        direct=synthesize(view,compose=False)
        composed=synthesize(view,compose=True)
        self.assertIsNone(direct.graph)
        self.assertIsNotNone(composed.graph)
        self.assertGreaterEqual(len(composed.graph.nodes),2)
        self.assertEqual({type(n.skill) for n in composed.graph.nodes},{GridPlan,RelationalProgram})
        self.assertLessEqual(composed.attempts,CANDIDATE_CEILING)
        self.assertEqual(execute_graph(composed.graph,view.queries[0],GridMeter()),
                         ((8,2,1,8,2,1,8,2,1),(3,9,4,3,9,4,3,9,4)))
        self.assertEqual(composed,synthesize(replace(view,queries=(((9,),),)),compose=True))

    def test_synthesized_fork_join(self):
        view=TrainingView("mirror-xor",(
            ArcPair(((1,1,0,1),(0,1,0,0)),((0,1,1,0),(0,1,1,0))),
            ArcPair(((0,2,2,0),(2,0,0,0)),((0,0,0,0),(1,0,0,1))),
        ),(((0,3,0,0),(3,3,0,3)),))
        self.assertIsNone(synthesize(view,compose=False).graph)
        result=synthesize(view,compose=True)
        self.assertIsNotNone(result.graph)
        self.assertEqual(result.graph.nodes[-1].skill,MergeOp.XOR)
        self.assertEqual(result.graph.nodes[-1].inputs,(0,1))
        self.assertEqual(execute_graph(result.graph,view.queries[0],GridMeter()),((0,1,1,0),(0,1,1,0)))

    def test_hard_budget(self):
        result=synthesize(task(),compose=True,max_work=1)
        self.assertIsNone(result.graph)
        self.assertEqual(result.status,"work-ceiling")
        self.assertLessEqual(result.work,1)


class TalentTests(unittest.TestCase):
    def test_replay_persist_transfer_and_tamper(self):
        source=task(); graph=linear(GridPlan((GridOp.CROP,),()),scale(1,3))
        talent=certify_talent(graph,source,GridMeter())
        new=TrainingView("new-grid",(ArcPair(((0,8,9,0),),((8,9,8,9,8,9),)),),(((0,3,4,0),),))
        with tempfile.TemporaryDirectory() as d:
            store=TalentStore(d);pin=store.save(talent);restored=store.load(pin)
            self.assertEqual(talent,restored)
            target=reuse_talent(restored,new,GridMeter())
            self.assertEqual(target.parent_digest,talent.evidence_digest)
            self.assertEqual(execute_graph(target.graph,new.queries[0],GridMeter()),((3,4,3,4,3,4),))
            result=synthesize(new,compose=True,bank=(restored,))
            self.assertEqual(result.reused_digest,talent.evidence_digest)
            self.assertEqual(result.attempts,1)
            cold=synthesize(new,compose=True)
            self.assertLess(result.work,cold.work)
            self.assertEqual(execute_graph(cold.graph,new.queries[0],GridMeter()),
                             execute_graph(result.graph,new.queries[0],GridMeter()))
            wrong=replace(new,demonstrations=(ArcPair(((0,8,9,0),),((8,9),)),))
            with self.assertRaises(ValueError):reuse_talent(restored,wrong,GridMeter())
            path=Path(d)/(pin+".json");path.write_bytes(path.read_bytes()+b" ")
            with self.assertRaises(ValueError):store.load(pin)

    def test_import_m13_fragment_and_reverify(self):
        view=TrainingView("scale",(ArcPair(((1,2),),((1,2,1,2,1,2),)),),(((8,9),),))
        fragment=certify_fragment(scale(1,3),view,GridMeter())
        talent=import_fragment(fragment,GridMeter())
        self.assertEqual(talent.parent_digest,fragment.evidence_digest)
        self.assertEqual(execute_graph(talent.graph,view.queries[0],GridMeter()),((8,9,8,9,8,9),))
        with self.assertRaises(ValueError):import_fragment(replace(fragment,evidence_digest="0"*64),GridMeter())

    def test_incompatible_bank_never_authorizes(self):
        talent=certify_talent(linear(GridPlan((GridOp.CROP,),()),scale(1,3)),task(),GridMeter())
        invalid=replace(talent,evidence_digest="0"*64)
        result=synthesize(task(),compose=True,bank=(invalid,))
        self.assertIsNone(result.reused_digest)


class BenchmarkTests(unittest.TestCase):
    def test_fresh_subset_deterministic_and_governed(self):
        suite=load_subset(ROOT,M14_MANIFEST_SHA256)
        self.assertEqual((len(suite.development),len(suite.locked)),(24,36))
        with self.assertRaises(ValueError):load_subset(ROOT,"0"*64)
        a=run_benchmark(suite);b=run_benchmark(suite)
        self.assertEqual(a,b)
        self.assertEqual(set(a["arms"]),{"m11-wide","m12-single","m12-compose","m13-full","m13-cegis",
                                         "m14-direct","m14-compose","m14-reuse"})
        self.assertEqual(a["provider_calls"],0)
        self.assertFalse(a["execution_approved"])
        self.assertFalse(a["superiority_established"])
        dev_ids={t.view.task_id for t in suite.development}
        self.assertTrue(all(t["task_id"] in dev_ids for t in a["bank"]))
        self.assertLessEqual(len(a["bank"]),16)
        for arm in a["arms"].values():
            self.assertTrue(all(r["work"]<=2_000_000 and r["candidate_attempts"]<=arm["candidate_ceiling"]
                                for r in arm["episodes"]))
        self.assertEqual(a["arms"]["m14-compose"]["metrics"]["development"],
                         a["arms"]["m14-reuse"]["metrics"]["development"])
        self.assertEqual([a["arms"][name]["metrics"]["locked"]["solved"] for name in
                          ("m11-wide","m12-single","m12-compose","m13-full","m13-cegis",
                           "m14-direct","m14-compose","m14-reuse")],[0,0,0,2,2,2,2,2])
        self.assertEqual(len(a["bank"]),3)
        self.assertEqual(a["arms"]["m14-reuse"]["metrics"]["locked"]["reuse_attempts"],108)
        self.assertEqual(a["arms"]["m14-reuse"]["metrics"]["locked"]["reused_solves"],0)
        self.assertTrue(all(g["verdict"]=="rejected" for g in a["gates"].values()))


if __name__=="__main__":unittest.main()
