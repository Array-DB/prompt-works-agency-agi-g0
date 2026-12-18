"""M12 acceptance/negative tests authored before implementation."""
from pathlib import Path
import tempfile
import shutil
import unittest

from pwagig0.cognition.cross_domain_discovery import ArcPair, TrainingView, GridMeter, GridOp, CandidateRejected
from pwagig0.cognition.object_cognition import (
    View, Scene, Selector, Action, ObjectRule, ObjectProgram, build_scene,
    selected_objects, execute_program, synthesize, candidate_rules,
)
from pwagig0.cognition.object_benchmark import (
    load_fresh_subset, FRESH_MANIFEST_SHA256, run_benchmark,
)

ROOT = Path(__file__).resolve().parents[1] / "research/data/arc-agi-m12"


class PerceptionTests(unittest.TestCase):
    def test_components_and_relations(self):
        grid = ((1,1,0,2),(1,0,0,2),(0,0,0,0),(0,3,3,0))
        scene = build_scene(grid, View.ZERO4, GridMeter())
        self.assertIsInstance(scene, Scene)
        self.assertEqual([o.area for o in scene.objects], [3,2,2])
        self.assertEqual(scene.objects[0].bbox, (0,0,2,2))
        self.assertEqual(len(scene.relations), 3)
        self.assertTrue(scene.relations[0].row_overlap)
        self.assertEqual([o.area for o in selected_objects(scene, Selector.LARGEST)], [3])

    def test_connectivity_multicolor_and_mode(self):
        grid = ((1,0),(0,1))
        self.assertEqual(len(build_scene(grid, View.ZERO4, GridMeter()).objects), 2)
        self.assertEqual(len(build_scene(grid, View.ZERO8, GridMeter()).objects), 1)
        self.assertEqual(len(build_scene(((1,2),), View.MULTI4, GridMeter()).objects), 1)
        self.assertEqual(build_scene(((7,7),(7,1)), View.MODE4, GridMeter()).background, 7)

    def test_holes_are_mask_geometry(self):
        grid = ((2,2,2),(2,0,2),(2,2,2))
        o = build_scene(grid, View.ZERO4, GridMeter()).objects[0]
        self.assertEqual(o.holes, ((1,1),))
        self.assertFalse(o.rectangle)

    def test_singleton_empty_and_budget(self):
        scene = build_scene(((0,0),), View.ZERO4, GridMeter())
        self.assertEqual(scene.objects, ())
        with self.assertRaises((ValueError,TypeError)):
            build_scene(((True,),), View.ZERO4, GridMeter())
        with self.assertRaises(ValueError):
            build_scene(((1,),), View.ZERO4, GridMeter(max_work=1))


class ProgramTests(unittest.TestCase):
    def test_extract_and_post_composition(self):
        grid = ((0,1,1,0),(0,1,0,0),(0,0,0,2))
        rule = ObjectRule(View.ZERO4, Selector.LARGEST, Action.EXTRACT)
        self.assertEqual(execute_program(ObjectProgram(rule), grid, GridMeter()), ((1,1),(1,0)))
        self.assertEqual(execute_program(ObjectProgram(rule, GridOp.FLIP_X), grid, GridMeter()), ((1,1),(0,1)))

    def test_hole_fill_and_relation_connection(self):
        ring = ((2,2,2),(2,0,2),(2,2,2))
        p = ObjectProgram(ObjectRule(View.ZERO4, Selector.ALL, Action.FILL_HOLES, 9))
        self.assertEqual(execute_program(p, ring, GridMeter()), ((2,2,2),(2,9,2),(2,2,2)))
        line = ((3,0,0,3),)
        p = ObjectProgram(ObjectRule(View.ZERO4, Selector.ALL, Action.CONNECT))
        self.assertEqual(execute_program(p, line, GridMeter()), ((3,3,3,3),))

    def test_preserve_other_objects_and_collision(self):
        grid = ((1,1,0),(1,2,0))
        p = ObjectProgram(ObjectRule(View.ZERO4, Selector.LARGEST, Action.FILL_BOX))
        with self.assertRaises(CandidateRejected):
            execute_program(p, grid, GridMeter())
        p = ObjectProgram(ObjectRule(View.ZERO4, Selector.LARGEST, Action.REMOVE))
        self.assertEqual(execute_program(p, grid, GridMeter()), ((0,0,0),(0,2,0)))

    def test_bounded_data_only_types_and_palette(self):
        for kwargs in ({"view":"zero4"}, {"selector":"all"}, {"action":"extract"}, {"paint":True}):
            from dataclasses import replace
            with self.assertRaises(ValueError):
                replace(ObjectRule(View.ZERO4, Selector.ALL, Action.EXTRACT), **kwargs)
        with self.assertRaises(ValueError):
            ObjectProgram(ObjectRule(View.ZERO4, Selector.ALL, Action.EXTRACT), "flip-x")

    def test_train_only_synthesis_and_ceiling(self):
        view = TrainingView("extract", (
            ArcPair(((0,1,1,0),(0,1,0,0),(2,0,0,0)), ((1,1),(1,0))),
            ArcPair(((0,3,0,4),(0,3,3,0),(0,0,0,0)), ((3,0),(3,3))),
        ), (((0,5,0),(0,5,5),(6,0,0)),))
        result = synthesize(view, compose=True)
        self.assertIsNotNone(result.program)
        self.assertEqual(execute_program(result.program, view.queries[0], GridMeter()), ((5,0),(5,5)))
        self.assertLessEqual(result.attempts, 320)
        self.assertFalse(hasattr(view, "answers"))
        self.assertEqual(candidate_rules(view), candidate_rules(view))


    def test_search_work_ceiling_fail_closed(self):
        view = TrainingView("budget", (ArcPair(((1,2),), ((2,1),)),), (((3,4),),))
        result = synthesize(view, compose=True, max_work=1)
        self.assertIsNone(result.program)
        self.assertEqual(result.status, "work-ceiling")
        self.assertLessEqual(result.attempts,320)

    def test_synthesis_discovers_composition_not_single_action(self):
        view = TrainingView("extract-mirror", (
            ArcPair(((0,1,1,0),(0,1,0,0),(2,0,0,0)), ((1,1),(0,1))),
            ArcPair(((0,3,0,4),(0,3,3,0),(0,0,0,0)), ((0,3),(3,3))),
        ), (((0,5,0),(0,5,5),(6,0,0)),))
        single = synthesize(view, compose=False)
        composed = synthesize(view, compose=True)
        self.assertIsNone(single.program)
        self.assertIsNotNone(composed.program)
        self.assertIs(composed.program.post, GridOp.FLIP_X)
        self.assertEqual(execute_program(composed.program, view.queries[0], GridMeter()), ((0,5),(5,5)))
        self.assertLessEqual(composed.attempts,320)


class BenchmarkTests(unittest.TestCase):
    def test_original_file_integrity(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/ROOT.name
            shutil.copytree(ROOT,root)
            prior=Path(d)/"arc-agi-m11"
            prior.mkdir()
            shutil.copy(ROOT.parent/"arc-agi-m11"/"manifest.json",prior/"manifest.json")
            file=next((root/"data/evaluation").glob("*.json"))
            file.write_bytes(file.read_bytes()+b" ")
            with self.assertRaises(ValueError):
                load_fresh_subset(root,FRESH_MANIFEST_SHA256)

    def test_fresh_dataset_and_reproducibility(self):
        suite = load_fresh_subset(ROOT, FRESH_MANIFEST_SHA256)
        self.assertEqual(len(suite.development),24)
        self.assertEqual(len(suite.locked),36)
        self.assertFalse({x.view.task_id for x in suite.development} & {x.view.task_id for x in suite.locked})
        with self.assertRaises(ValueError):
            load_fresh_subset(ROOT, "0"*64)
        a = run_benchmark(suite)
        b = run_benchmark(suite)
        self.assertEqual(a,b)
        self.assertFalse(a["execution_approved"])
        self.assertEqual(a["provider_calls"],0)
        self.assertEqual(set(a["arms"]),{"m11-wide","object-single","object-compose"})
        self.assertEqual(a["arms"]["object-compose"]["metrics"]["locked"]["tasks"],36)
        self.assertEqual(a["gates"]["object_representation"]["verdict"],"rejected")
        self.assertEqual(a["gates"]["composition"]["verdict"],"rejected")


if __name__ == "__main__":
    unittest.main()
