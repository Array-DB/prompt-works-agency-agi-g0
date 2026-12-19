"""Acceptance: lock labels stay out of worker requests, external scorer binds predictions."""
import json
import unittest
from dataclasses import asdict
from pwagig0.cognition.cross_domain_discovery import ArcTask, ArcPair, TrainingView
from pwagig0.cognition.skill_first import digest as historical_digest
from pwagig0.m17_decomposition import digest
from pwagig0.m17_native_evaluation import evaluate_native, ARMS
from pwagig0.cognition.family_benchmark import ARM_NAMES

class BlindScoringTests(unittest.TestCase):
    def setUp(self):
        self.view=TrainingView("blind-fixture",(ArcPair(((1,2),),((1,2),)),),(((3,4),),))
        self.task=ArcTask("locked",self.view,(((3,4),),))

    def test_request_has_no_locked_labels(self):
        from pwagig0.m17_blind_scoring import worker_request
        request=worker_request((),(self.task,),root="historical")
        self.assertEqual(request["locked"],[asdict(self.view)])
        self.assertNotIn("answers",json.dumps(request))

    def test_external_score_and_anchor(self):
        from pwagig0.m17_blind_scoring import strip_scores, score_predictions
        rows=evaluate_native(self.view,budget=10000)
        report={"native":{r.arm:[{"task_id":self.view.task_id,"solved":False,"result":asdict(r)}] for r in rows},
                "historical":{a:[{"task_id":self.view.task_id,"split":"locked","solved":False,
                                 "test_pairs":1,"correct_test_pairs":0,"gold_digests":["dummy"],
                                 "prediction_digests":[historical_digest(self.task.answers[0])]}] for a in ARM_NAMES}}
        predict=strip_scores(report)
        self.assertNotIn("solved",predict["native"]["direct"][0])
        self.assertNotIn("gold_digests",predict["historical"][ARM_NAMES[0]][0])
        anchor=digest(predict)
        scored=score_predictions(predict,(self.task,),anchor=anchor)
        self.assertEqual(scored["solve_counts"]["direct"],{"solved":1,"tasks":1})
        self.assertEqual(scored["solve_counts"][ARM_NAMES[0]],{"solved":1,"tasks":1})
        with self.assertRaises(ValueError):
            score_predictions(predict,(self.task,),anchor="0"*64)
        predict["historical"][ARM_NAMES[0]][0]["prediction_digests"]=[None]
        with self.assertRaises(ValueError):
            score_predictions(predict,(self.task,),anchor=anchor)
