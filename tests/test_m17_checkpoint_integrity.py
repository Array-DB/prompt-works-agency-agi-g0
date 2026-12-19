"""Offline acceptance checks for the M17 freeze and scorer boundary."""
import json
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from pwagig0.cognition.cross_domain_discovery import ArcPair, TrainingView
from pwagig0.m17_decomposition import Evidence
from pwagig0.m17_native_evaluation import evaluate_native, score_native
from pwagig0.m17_provenance import task_pin, solver_pin, validate_pins

class CheckpointIntegrityTests(unittest.TestCase):
    def test_metadata_and_pair_order_cannot_hide_overlap(self):
        a = {"train": [{"input": [[1]], "output": [[2]]},
                       {"input": [[2]], "output": [[3]]}],
             "test": [{"input": [[3]], "output": [[4]]}]}
        b = dict(a, name="renamed", train=list(reversed(a["train"])))
        raw_a, raw_b = (json.dumps(x).encode() for x in (a, b))
        self.assertEqual(task_pin(raw_a)[1], task_pin(raw_b)[1])
        with self.assertRaises(ValueError):
            validate_pins((raw_b,), (task_pin(raw_a),))

    def test_freeze_binds_project_configuration(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            (root / "src").mkdir()
            (root / "src/solver.py").write_text("pass")
            config = root / "pyproject.toml"
            config.write_text("[project]\nversion='1'")
            before = solver_pin(root)[0]
            config.write_text("[project]\nversion='2'")
            self.assertNotEqual(before, solver_pin(root)[0])

    def test_score_is_bound_to_view_and_external_anchor(self):
        view = TrainingView("fixture-a", (ArcPair(((1,),), ((1,),)),), (((2,),),))
        row = evaluate_native(view, budget=10000)[0]
        self.assertTrue(score_native(row, (((2,),),), view=view, anchor=row.anchor))
        self.assertFalse(score_native(row, (((2,),),), view=replace(view, task_id="fixture-b"), anchor=row.anchor))
        self.assertFalse(score_native(row, (((2,),),), view=view, anchor="0"*64))

    def test_malformed_evidence_fails_closed(self):
        view = TrainingView("fixture-a", (ArcPair(((1,),), ((1,),)),), (((2,),),))
        row = evaluate_native(view, budget=10000)[0]
        events = []
        Evidence.append(events, "start", [], True)
        Evidence.append(events, "predictions", {"predictions": row.predictions, "work": row.work}, True)
        bad = replace(row, evidence=tuple(events), anchor=events[-1].hash)
        self.assertFalse(score_native(bad, row.predictions))
        self.assertFalse(score_native(replace(row, evidence=(None,)), row.predictions))

    def test_paired_summary_reports_counts_and_exact_test(self):
        from pwagig0.m17_comparison import paired_summary
        stats = paired_summary({"a": True,"b": True,"c": True,"d": False},
                               {"a": False,"b": False,"c": False,"d": False})
        self.assertEqual(stats["tasks"], 4)
        self.assertEqual(stats["candidate_solved"], 3)
        self.assertEqual(stats["baseline_solved"], 0)
        self.assertEqual(stats["net_solves"], 3)
        self.assertEqual(stats["exact_two_sided_p"], .25)
