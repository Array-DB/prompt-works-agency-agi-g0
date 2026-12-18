"""M13 offline acceptance tests (authored before implementation)."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from pwagig0.cognition.cross_domain_discovery import ArcPair, TrainingView, GridMeter, CandidateRejected
from pwagig0.cognition.object_cognition import View, Selector
from pwagig0.cognition.relational_induction import (
    Factor, FactorKind, ScaleMode, ScaleRule, PanelAxis, PanelSplit, PanelLogic, PanelRule,
    Predicate, PredicateKind, ConditionalRule, ShiftRule, AlignRule, Placement,
    RayRule, Direction, PeriodicRule, RelationalProgram, execute_program, fit_rule,
    infer_candidates, synthesize, CANDIDATE_CEILING, certify_fragment,
    reuse_fragment, FragmentStore,
)
from pwagig0.cognition.relational_benchmark import load_subset, M13_MANIFEST_SHA256, run_benchmark

ROOT=Path(__file__).resolve().parents[1]/"research/data/arc-agi-m13"


class TypedRulesTests(unittest.TestCase):
    def test_scale_infers_parameter_and_generalizes(self):
        view=TrainingView("factor",(
            ArcPair(((1,2),),((1,1,1,2,2,2),)),
            ArcPair(((3,4,5),),((3,3,3,4,4,4,5,5,5),)),
        ),(((6,7),),))
        result=synthesize(view,cegis=True)
        self.assertIsNotNone(result.program)
        self.assertEqual(execute_program(result.program,view.queries[0],GridMeter()),((6,6,6,7,7,7),))
        self.assertLessEqual(result.attempts,CANDIDATE_CEILING)
        self.assertFalse(hasattr(view,"answers"))

    def test_dimension_parameter_is_not_a_fixed_constant(self):
        view=TrainingView("variable-width",(
            ArcPair(((1,2),),((1,1,2,2),)),
            ArcPair(((3,4,5),),((3,3,3,4,4,4,5,5,5),)),
        ),(((6,7,8,9),),))
        result=synthesize(view,cegis=True)
        self.assertEqual(result.program.rule.x_factor,Factor(FactorKind.INPUT_WIDTH))
        self.assertEqual(execute_program(result.program,view.queries[0],GridMeter()),
                         ((6,6,6,6,7,7,7,7,8,8,8,8,9,9,9,9),))

    def test_panel_xor_and_inferred_output_color(self):
        rule=PanelRule(PanelAxis.X,PanelSplit.DIVIDER,PanelLogic.XOR,True)
        view=TrainingView("panel",(
            ArcPair(((1,0,9,0,1),(1,1,9,1,0)),((4,4),(0,4))),
            ArcPair(((0,2,9,0,2),(2,0,9,0,0)),((0,0),(4,0))),
        ),(((1,0,9,1,1),(0,1,9,1,0)),))
        result=fit_rule(rule,view,GridMeter(),cegis=True)
        self.assertIsNotNone(result.program)
        self.assertEqual(execute_program(result.program,view.queries[0],GridMeter()),((0,4),(4,4)))

    def test_relative_conditional_recolor(self):
        rule=ConditionalRule(View.ZERO4,Predicate(PredicateKind.AREA_GE,2))
        view=TrainingView("conditional",(
            ArcPair(((2,2,0,2),),((5,5,0,7),)),
            ArcPair(((2,0,2,2,2),),((7,0,5,5,5),)),
        ),(((2,2,2,0,2),),))
        result=fit_rule(rule,view,GridMeter(),cegis=True)
        self.assertIsNotNone(result.program)
        self.assertEqual(execute_program(result.program,view.queries[0],GridMeter()),((5,5,5,0,7),))

    def test_shift_and_relative_alignment(self):
        shift=RelationalProgram(ShiftRule(View.ZERO4,Selector.ALL,0,1,False))
        self.assertEqual(execute_program(shift,((1,1,0,0),),GridMeter()),((0,1,1,0),))
        align=RelationalProgram(AlignRule(View.ZERO4,Selector.SMALLEST,Selector.LARGEST,Placement.LEFT,0))
        self.assertEqual(execute_program(align,((0,0,0,2,2),(1,0,0,0,0)),GridMeter()),((0,0,1,2,2),(0,0,0,0,0)))
        with self.assertRaises(CandidateRejected):
            execute_program(shift,((0,0,1),),GridMeter())

    def test_rays_and_periodic_completion(self):
        ray=RelationalProgram(RayRule(View.ZERO4,Selector.SINGLETON,Direction.RIGHT))
        self.assertEqual(execute_program(ray,((0,2,0,0),),GridMeter()),((0,2,2,2),))
        period=RelationalProgram(PeriodicRule(1,2))
        self.assertEqual(execute_program(period,((1,2,0,2,1,0),),GridMeter()),((1,2,1,2,1,2),))
        with self.assertRaises(CandidateRejected):
            execute_program(period,((1,2,3,2),),GridMeter())

    def test_reject_invalid_types_bounds_and_unseen_palette(self):
        for factor in (0,31,True):
            with self.assertRaises(ValueError):Factor(FactorKind.CONSTANT,factor)
        with self.assertRaises(ValueError):Factor(FactorKind.INPUT_HEIGHT,2)
        with self.assertRaises(ValueError):Predicate(PredicateKind.AREA_GE,True)
        with self.assertRaises(ValueError):RelationalProgram("arbitrary")
        with self.assertRaises(ValueError):RelationalProgram(PeriodicRule(1,2),((1,0,2),(1,0,3)))
        with self.assertRaises(CandidateRejected):
            execute_program(RelationalProgram(PeriodicRule(1,1),((1,0,4),)),((8,),),GridMeter())


class EvidenceTests(unittest.TestCase):
    def test_counterexample_eliminates_inconsistent_hypothesis(self):
        view=TrainingView("counterexample",(
            ArcPair(((2,0,2),),((5,0,5),)),
            ArcPair(((2,2,0,2),),((7,7,0,5),)),
        ),(((2,0,2,2),),))
        wrong=ConditionalRule(View.ZERO4,Predicate(PredicateKind.ALL))
        r=fit_rule(wrong,view,GridMeter(),cegis=True)
        self.assertIsNone(r.program)
        self.assertIn(1,r.counterexamples)
        correct=ConditionalRule(View.ZERO4,Predicate(PredicateKind.AREA_GE,2))
        full=fit_rule(correct,view,GridMeter(),cegis=False)
        guided=fit_rule(correct,view,GridMeter(),cegis=True)
        self.assertEqual(full.program,guided.program)
        self.assertIn(1,guided.counterexamples)

    def test_counterexample_restart_and_query_independence(self):
        view=TrainingView("restart",(
            ArcPair(((1,),),((1,),)),
            ArcPair(((2,),),((2,),)),
            ArcPair(((3,),),((4,),)),
        ),(((3,),),))
        rule=ConditionalRule(View.ZERO4,Predicate(PredicateKind.ALL))
        full=fit_rule(rule,view,GridMeter(),cegis=False)
        guided=fit_rule(rule,view,GridMeter(),cegis=True)
        # Example 1 initially passed under identity. Example 2 introduces
        # a nonidentity mapping, requiring the oracle to revisit example 1.
        self.assertEqual(guided.counterexamples,(2,1))
        self.assertEqual(full.program,guided.program)
        self.assertEqual(synthesize(view,cegis=True),
                         synthesize(replace(view,queries=(((8,9),),)),cegis=True))

    def test_candidates_and_resource_ceiling(self):
        view=TrainingView("small",(ArcPair(((1,),),((2,),)),),(((1,),),))
        self.assertEqual(infer_candidates(view,GridMeter()),infer_candidates(view,GridMeter()))
        r=synthesize(view,cegis=True,max_work=1)
        self.assertIsNone(r.program)
        self.assertEqual(r.status,"work-ceiling")

    def test_fragment_replay_import_and_transfer(self):
        rule=ConditionalRule(View.ZERO4,Predicate(PredicateKind.AREA_GE,2))
        source=TrainingView("source",(ArcPair(((2,2,0,2),),((5,5,0,7),)),),(((2,),),))
        program=fit_rule(rule,source,GridMeter(),cegis=True).program
        fragment=certify_fragment(program,source,GridMeter())
        with tempfile.TemporaryDirectory() as d:
            store=FragmentStore(d)
            pin=store.save(fragment)
            restored=store.load(pin)
            self.assertEqual(fragment,restored)
            target=TrainingView("target",(ArcPair(((2,0,2,2,2),),((7,0,5,5,5),)),),(((2,2),),))
            reused=reuse_fragment(restored,target,GridMeter())
            self.assertNotEqual(reused.source_task_id,fragment.source_task_id)
            self.assertEqual(execute_program(reused.program,target.queries[0],GridMeter()),((5,5),))
            wrong=replace(target,demonstrations=(ArcPair(((2,0,2,2,2),),((7,0,9,9,9),)),))
            with self.assertRaises(ValueError):reuse_fragment(restored,wrong,GridMeter())
            path=Path(d)/(pin+".json");path.write_bytes(path.read_bytes()+b" ")
            with self.assertRaises(ValueError):store.load(pin)


class IndependentBenchmarkTests(unittest.TestCase):
    def test_pins_disjoint_and_reproducibility(self):
        suite=load_subset(ROOT,M13_MANIFEST_SHA256)
        self.assertEqual(len(suite.development),24)
        self.assertEqual(len(suite.locked),36)
        with self.assertRaises(ValueError):load_subset(ROOT,"0"*64)
        a=run_benchmark(suite)
        b=run_benchmark(suite)
        self.assertEqual(a,b)
        self.assertFalse(a["execution_approved"])
        self.assertEqual(a["provider_calls"],0)
        self.assertEqual(set(a["arms"]),{"m11-wide","m12-single","m12-compose","relational-full","relational-cegis"})
        self.assertEqual(a["arms"]["relational-cegis"]["metrics"]["locked"]["tasks"],36)
        # Exact tasks and judgments are stable across supported Python versions.
        self.assertEqual([a["arms"][n]["metrics"]["locked"]["solved"] for n in
                          ("m11-wide","m12-single","m12-compose","relational-full","relational-cegis")],
                         [0,0,0,2,2])
        self.assertEqual(a["gates"]["relational"]["verdict"],"review-only")
        self.assertEqual(a["gates"]["cegis"]["verdict"],"rejected")


if __name__=="__main__":
    unittest.main()
