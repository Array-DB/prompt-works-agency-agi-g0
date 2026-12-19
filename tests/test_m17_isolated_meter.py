"""Acceptance: per-episode physical limits and independent process telemetry."""
import os
import time
import unittest
from pwagig0.cognition.cross_domain_discovery import ArcPair, TrainingView
from pwagig0.m17_native_evaluation import evaluate_native, ARMS

class IsolatedMeterTests(unittest.TestCase):
    def test_child_result_and_measurement(self):
        from pwagig0.m17_telemetry import measure_isolated
        rows=[]
        child=measure_isolated(rows,"direct",os.getpid,task_id="fixture",wall_seconds=5,cpu_seconds=3)
        self.assertNotEqual(child,os.getpid())
        row=rows[0]
        self.assertEqual(row["worker_pid"],child)
        self.assertTrue(row["isolated"])
        self.assertEqual(row["status"],"completed")
        self.assertEqual(row["wall_limit_seconds"],5)
        self.assertEqual(row["cpu_limit_seconds"],3)
        for key in ("elapsed_ns","cpu_ns","process_peak_rss_bytes"):
            self.assertGreaterEqual(row[key],0)

    def test_timeout_does_not_return_partial_result(self):
        from pwagig0.m17_telemetry import measure_isolated, PhysicalLimitExceeded
        rows=[]
        with self.assertRaises(PhysicalLimitExceeded):
            measure_isolated(rows,"stall",lambda:time.sleep(5),wall_seconds=0.1,cpu_seconds=3)
        self.assertEqual(rows[0]["status"],"wall-limit")
        self.assertIsNone(rows[0]["cpu_ns"])

    def test_native_episodes_match_shared_execution(self):
        from pwagig0.m17_telemetry import measure_isolated
        view=TrainingView("isolated-fixture",(ArcPair(((1,2),),((1,2),)),),(((3,4),),))
        expected=evaluate_native(view,budget=10000)
        records=[]
        isolated=tuple(measure_isolated(records,arm,lambda:evaluate_native(view,budget=10000,arms=(arm,))[0],
                                        task_id=view.task_id,wall_seconds=5,cpu_seconds=3) for arm in ARMS)
        self.assertEqual(expected,isolated)
        self.assertEqual(len({r["worker_pid"] for r in records}),len(ARMS))
