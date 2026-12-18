"""M11 offline acceptance tests (written before implementation)."""
from pathlib import Path
import tempfile
import shutil
import unittest

from pwagig0.cognition.cross_domain_discovery import (
    ArcPair, TrainingView, GridOp, GridPlan, GridMeter, CandidateRejected,
    transform, execute_plan, search, candidate_order, discover_source,
    establish_transfer, run_benchmark, load_arc_subset, ARC_MANIFEST_SHA256,
    CANDIDATE_CEILING,
)
from pwagig0.cognition.skill_snapshots import SkillSnapshotStore

ROOT = Path(__file__).resolve().parents[1] / "research/data/arc-agi-m11"


class GridTests(unittest.TestCase):
    def setUp(self):
        self.sample = ((1, 2, 0), (3, 0, 4))

    def test_exact_axis_transforms(self):
        self.assertEqual(transform(self.sample, GridOp.FLIP_X, GridMeter()), ((0, 2, 1), (4, 0, 3)))
        self.assertEqual(transform(self.sample, GridOp.FLIP_Y, GridMeter()), ((3, 0, 4), (1, 2, 0)))
        self.assertEqual(transform(self.sample, GridOp.TRANSPOSE, GridMeter()), ((1, 3), (2, 0), (0, 4)))

    def test_bounded_grid_and_plan(self):
        for grid in (((True,),), ((10,),), ((1,), (1, 2)), (), ((1,) * 31,)):
            with self.assertRaises(ValueError):
                ArcPair(grid, ((1,),))
        for ops in (("flip-x",), (GridOp.FLIP_X,) * 3):
            with self.assertRaises(ValueError):
                GridPlan(ops, ())
        with self.assertRaises(ValueError):
            GridPlan((), ((1, 2), (1, 3)))
        with self.assertRaises(CandidateRejected):
            transform(((1,) * 20,), GridOp.REPEAT_X, GridMeter())

    def test_palette_inference_and_unknown_color_fail_closed(self):
        view = TrainingView("palette", (ArcPair(((1, 2),), ((3, 4),)),), (((1, 2),),))
        result = search(view, candidate_order("cold", view.task_id), ceiling=1)
        self.assertEqual(result.plan, GridPlan((), ((1, 3), (2, 4))))
        with self.assertRaises(CandidateRejected):
            execute_plan(result.plan, ((9,),), GridMeter())

    def test_search_does_not_receive_heldout_outputs(self):
        view = TrainingView("flip", (
            ArcPair(((1, 2, 1), (3, 4, 5)), ((1, 2, 1), (5, 4, 3))),
            ArcPair(((4, 4, 5), (1, 3, 4)), ((5, 4, 4), (4, 3, 1))),
        ), (((8, 1), (2, 3)),))
        result = search(view, candidate_order("cold", view.task_id), ceiling=CANDIDATE_CEILING)
        self.assertIsNotNone(result.plan)
        self.assertEqual(execute_plan(result.plan, view.queries[0], GridMeter()), ((1, 8), (3, 2)))
        self.assertFalse(hasattr(view, "answers"))
        self.assertLessEqual(result.attempts, CANDIDATE_CEILING)

    def test_budget_and_no_train_fit(self):
        view = TrainingView("impossible", (ArcPair(((1,),), ((1,2,3,4,5),)),), (((1,),),))
        result = search(view, candidate_order("cold", view.task_id), ceiling=4)
        self.assertIsNone(result.plan)
        self.assertEqual(result.attempts, 4)
        result = search(view, candidate_order("cold", view.task_id), ceiling=4, max_work=1)
        self.assertIsNone(result.plan)
        self.assertEqual(result.status, "work-ceiling")


class TransferTests(unittest.TestCase):
    def test_source_discovery_and_snapshot_replay(self):
        with tempfile.TemporaryDirectory() as d:
            store = SkillSnapshotStore(d)
            source = discover_source(store)
            library = store.load(source.snapshot_pin)
            proof = establish_transfer(library, source.snapshot_pin)
            self.assertTrue(library.sealed)
            self.assertEqual(len(library.records), 1)
            self.assertEqual(proof.record_digest, library.records[0].digest)
            self.assertEqual(proof.target_ops, (GridOp.FLIP_X, GridOp.FLIP_Y))
            cold = candidate_order("cold", "fixture")
            prior = candidate_order("transfer", "fixture", proof=proof)
            self.assertEqual(set(cold), set(prior))
            self.assertNotEqual(cold, prior)
            self.assertEqual(prior[0], ())
            self.assertEqual(len(cold), 91)
            self.assertEqual(candidate_order("random", "fixture"), candidate_order("random", "fixture"))

    def test_transfer_requires_replayed_source(self):
        from pwagig0.cognition.skill_first import VerifiedSkillLibrary
        with self.assertRaises(ValueError):
            establish_transfer(VerifiedSkillLibrary(), "0" * 64)
        with self.assertRaises(ValueError):
            candidate_order("transfer", "fixture")
        with self.assertRaises(ValueError):
            candidate_order("arbitrary", "fixture")
        with self.assertRaises(ValueError):
            candidate_order("cold", "fixture", proof="invalid")


class ArcBenchmarkTests(unittest.TestCase):
    def test_external_manifest_pin_and_splits(self):
        suite = load_arc_subset(ROOT, ARC_MANIFEST_SHA256)
        self.assertEqual(len(suite.exploratory), 12)
        self.assertEqual(len(suite.locked), 36)
        self.assertFalse({x.view.task_id for x in suite.exploratory} &
                         {x.view.task_id for x in suite.locked})
        with self.assertRaises(ValueError):
            load_arc_subset(ROOT, "0" * 64)

    def test_raw_source_corruption_is_detected(self):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / "copy"
            shutil.copytree(ROOT, target)
            path = next((target / "data/evaluation").glob("*.json"))
            path.write_bytes(path.read_bytes() + b" ")
            with self.assertRaises(ValueError):
                load_arc_subset(target, ARC_MANIFEST_SHA256)

    def test_reproducibility_and_comparable_search(self):
        suite = load_arc_subset(ROOT, ARC_MANIFEST_SHA256)
        with tempfile.TemporaryDirectory() as d:
            a = run_benchmark(suite, d)
            b = run_benchmark(suite, d, source_pin=a["source"]["snapshot_pin"])
        self.assertEqual(a, b)
        self.assertEqual(a["provider_calls"], 0)
        self.assertTrue(a["local_axis_probe"]["transfer"]["solved"])
        self.assertTrue(a["local_axis_probe"]["cold"]["solved"])
        self.assertFalse(a["execution_approved"])
        self.assertEqual(a["transfer_gate"]["verdict"], "rejected")
        self.assertEqual(set(a["arms"]), {"direct-palette", "cold-search", "random-search", "transfer-search", "exhaustive-control"})
        for arm in a["arms"].values():
            self.assertEqual(arm["metrics"]["locked"]["tasks"], 36)
        for arm in ("cold-search", "random-search", "transfer-search"):
            self.assertTrue(all(x["candidate_attempts"] <= CANDIDATE_CEILING
                                for x in a["arms"][arm]["episodes"]))


if __name__ == "__main__":
    unittest.main()
