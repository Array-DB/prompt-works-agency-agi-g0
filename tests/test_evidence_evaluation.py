"""M3 contract tests; fixture results are not independent scientific evidence."""
from dataclasses import replace
import json
import unittest

from pwagig0.cognition import (
    AdapterResult, EvaluationArm, EvaluationDataset, EvaluationPolicy, EvaluationTask,
    EvidenceDrivenEvaluator, Trial, paired_group_interval, summarize,
)
from pwagig0.cognition.evaluation_fixture import (
    canonicalization_adapter, fixture_arms, fixture_dataset,
)


class EvaluationDatasetTests(unittest.TestCase):
    def setUp(self):
        self.dataset = fixture_dataset()

    def test_group_split_reproducibility_and_ratios(self):
        d = self.dataset
        groups = [set(r.group for r in rows) for rows in (d.development, d.validation, d.test)]
        self.assertEqual(list(map(len, groups)), [18, 6, 6])
        self.assertEqual([len(d.development), len(d.validation), len(d.test)], [36, 12, 12])
        self.assertFalse(groups[0] & groups[1] or groups[0] & groups[2] or groups[1] & groups[2])
        rows = d.development + d.validation + d.test
        self.assertEqual(EvaluationDataset.grouped(tuple(reversed(rows)), seed=369).digest, d.digest)
        self.assertNotEqual(EvaluationDataset.grouped(rows, seed=370).digest, d.digest)

    def test_split_rejects_repeated_group(self):
        d = self.dataset
        cross = replace(d.test[0], group=d.development[0].group)
        with self.assertRaisesRegex(ValueError, "Group leakage"):
            EvaluationDataset(d.development, d.validation, (cross,) + d.test[1:])

    def test_duplicate_ids_and_exact_inputs_rejected(self):
        d = self.dataset
        for row in (replace(d.test[0], task_id=d.development[0].task_id),
                    replace(d.test[0], inputs=d.development[0].inputs)):
            with self.subTest(row=row), self.assertRaisesRegex(ValueError, "Duplicate"):
                EvaluationDataset(d.development, d.validation, (row,) + d.test[1:])

    def test_normalized_cross_group_collision_rejected(self):
        d = self.dataset
        collision = replace(d.test[0], inputs=tuple(f" {s.upper()} " for s in d.development[0].inputs))
        with self.assertRaisesRegex(ValueError, "Normalized input collision"):
            EvaluationDataset(d.development, d.validation, (collision,) + d.test[1:])

    def test_dataset_digest_includes_expected_outputs(self):
        d = self.dataset
        changed = replace(d.test[0], expected=("another-answer",))
        self.assertNotEqual(EvaluationDataset(d.development, d.validation, (changed,) + d.test[1:]).digest,
                            d.digest)

    def test_malformed_tasks_and_small_split_rejected(self):
        for inputs in ([], ("x" * 513,), (1,), ()):
            with self.subTest(inputs=inputs), self.assertRaises(ValueError):
                EvaluationTask("a", "group", inputs, ("x",))
        with self.assertRaises(ValueError):
            EvaluationDataset.grouped(self.dataset.test, seed=369)
        with self.assertRaises(ValueError):
            EvaluationDataset(self.dataset.development, (), self.dataset.test)


class EvidenceEvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dataset = fixture_dataset()
        cls.arms = fixture_arms()
        cls.policy = EvaluationPolicy(bootstrap_samples=100)

    def evaluate(self, adapter=canonicalization_adapter, *, policy=None, arms=None, dataset=None):
        report = EvidenceDrivenEvaluator.evaluate(
            dataset if dataset is not None else self.dataset,
            arms if arms is not None else self.arms,
            policy if policy is not None else self.policy, adapter,
            adapter_id="fixture@1", code_ref="test-revision")
        return report, json.loads(report.to_json())

    def test_full_fixture_negative_result(self):
        source = self.arms[0].configuration.digest
        report, d = self.evaluate()
        self.assertEqual(d["selected_candidate"], "rotor-planning-rag-reflection")
        self.assertEqual(d["validation_baseline"], "direct-canonicalization")
        self.assertEqual(d["actual_calls"], 672)
        self.assertEqual(d["actual_calls"], d["plan"]["planned_calls"])
        m = d["metrics"]["test"]
        self.assertEqual(m[d["selected_candidate"]]["accuracy"], 1.)
        self.assertEqual(m["static-cube"]["accuracy"], 0.)
        self.assertEqual(m["direct-canonicalization"]["accuracy"], 1.)
        self.assertEqual(d["comparisons"]["direct-canonicalization"]["cost_ratio"], 3.)
        self.assertEqual(d["gate"], "not_eligible")
        self.assertIn("insufficient_test_groups", d["gate_reasons"])
        self.assertIn("accuracy_evidence:direct-canonicalization", d["gate_reasons"])
        self.assertIn("work_budget:direct-canonicalization", d["gate_reasons"])
        self.assertFalse(d["execution_approved"] or d["transfer_evaluated"])
        self.assertEqual(source, self.arms[0].configuration.digest)
        self.assertEqual(len(report.digest), 64)

    def test_reproducible_report_and_arm_order_independence(self):
        a, _ = self.evaluate()
        b, _ = self.evaluate(arms=tuple(reversed(self.arms)))
        self.assertEqual(a.to_json(), b.to_json())
        self.assertEqual(a.digest, b.digest)

    def test_split_sequence_and_no_test_candidate_search(self):
        inputs_to_split = {r.inputs: split for split in ("development", "validation", "test")
                           for r in getattr(self.dataset, split)}
        calls = []

        def adapter(arm, inputs, seed, max_work):
            calls.append((inputs_to_split[inputs], arm.arm_id))
            return canonicalization_adapter(arm, inputs, seed, max_work)

        _, d = self.evaluate(adapter)
        order = {"development": 0, "validation": 1, "test": 2}
        self.assertEqual([order[s] for s, _ in calls], sorted(order[s] for s, _ in calls))
        tested = {a for s, a in calls if s == "test"}
        self.assertEqual(tested, {"static-cube", "direct-canonicalization", d["selected_candidate"]})
        self.assertEqual(len(d["shortlist"]), 2)
        self.assertEqual(len(d["metrics"]["validation"]), 4)

    def test_held_out_labels_do_not_change_selection_or_trace(self):
        d = self.dataset
        changed = EvaluationDataset(d.development, d.validation,
                                    tuple(replace(r, expected=("unseen-answer",)) for r in d.test))
        _, original = self.evaluate()
        _, modified = self.evaluate(dataset=changed)
        self.assertEqual(original["shortlist"], modified["shortlist"])
        self.assertEqual(original["selected_candidate"], modified["selected_candidate"])
        self.assertEqual(original["metrics"]["development"], modified["metrics"]["development"])
        self.assertEqual(original["metrics"]["validation"], modified["metrics"]["validation"])
        self.assertNotEqual(original["plan_digest"], modified["plan_digest"])
        self.assertNotEqual(original["metrics"]["test"], modified["metrics"]["test"])

    def test_trial_seeds_paired_across_arms(self):
        _, d = self.evaluate()
        seeds = {}
        for trial in d["trials"]:
            key = trial["task_id"], trial["repeat"]
            self.assertEqual(seeds.setdefault(key, trial["seed"]), trial["seed"])
        self.assertEqual(len(seeds), 120)

    def test_budget_fails_before_adapter_calls(self):
        calls = []
        def adapter(*args):
            calls.append(1)
            return AdapterResult((), 1)
        with self.assertRaisesRegex(ValueError, "call budget"):
            self.evaluate(adapter, policy=replace(self.policy, max_calls=671))
        self.assertEqual(calls, [])

    def test_overbudget_and_errors_fail_closed_and_are_retained(self):
        def adapter(arm, inputs, seed, budget):
            if arm.kind == "candidate":
                return AdapterResult((), budget + 1)
            raise RuntimeError("private diagnostic detail")
        _, d = self.evaluate(adapter)
        self.assertTrue(all(t["failure"] and t["output"] is None and not t["correct"]
                            and t["charged_work_units"] == self.policy.max_work_units for t in d["trials"]))
        self.assertEqual(d["gate"], "not_eligible")
        self.assertIn("candidate_failures", d["gate_reasons"])
        self.assertIn("baseline_failures:static-cube", d["gate_reasons"])
        self.assertNotIn("private diagnostic detail", json.dumps(d))

    def test_invalid_result_is_retained_as_failure(self):
        _, d = self.evaluate(lambda *args: None)
        self.assertEqual({t["failure"] for t in d["trials"]}, {"TypeError"})

    def test_nonrepeatable_outputs_are_not_reliable(self):
        counts = {}
        def adapter(arm, inputs, seed, budget):
            k = arm.arm_id, inputs
            counts[k] = counts.get(k, 0) + 1
            if arm.kind == "candidate" and counts[k] % 2:
                return AdapterResult(("unstable",), 1)
            return canonicalization_adapter(arm, inputs, seed, budget)
        _, d = self.evaluate(adapter)
        self.assertEqual(d["metrics"]["test"][d["selected_candidate"]]["reliability"], 0.0)
        self.assertIn("candidate_reliability", d["gate_reasons"])

    def test_review_eligibility_never_authorizes_execution(self):
        # Deliberately contrived test double checks the PASS path, not superiority.
        def adapter(arm, inputs, seed, budget):
            if arm.kind == "candidate":
                return AdapterResult(tuple(sorted({s.strip().casefold() for s in inputs if s.strip()})), 1)
            return AdapterResult(("incorrect",), 1)
        _, d = self.evaluate(adapter, policy=replace(self.policy, min_test_groups=6))
        self.assertEqual(d["gate"], "review_eligible")
        self.assertEqual(d["gate_reasons"], [])
        self.assertFalse(d["execution_approved"])

    def test_candidate_duplicate_and_forged_lineage_rejected(self):
        candidate = self.arms[2]
        with self.assertRaisesRegex(ValueError, "Duplicate candidate content"):
            self.evaluate(arms=self.arms + (replace(candidate, arm_id="duplicate"),))
        forged = replace(candidate, proposal=replace(candidate.proposal, detail="forged"))
        with self.assertRaisesRegex(ValueError, "reproducible proposal"):
            self.evaluate(arms=self.arms[:2] + (forged,) + self.arms[3:])

    def test_control_requirements_and_policy_bounds(self):
        with self.assertRaisesRegex(ValueError, "conventional control"):
            self.evaluate(arms=(self.arms[0],) + self.arms[2:])
        for changes in ({"repeats": 1}, {"min_accuracy_gain": float("nan")},
                        {"max_cost_ratio": 0}, {"max_calls": True}, {"bootstrap_samples": 10}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                replace(self.policy, **changes)


class MetricTests(unittest.TestCase):
    def test_group_macro_not_task_micro(self):
        trials = tuple(Trial("test", "a", str(i), "big" if i < 3 else "small",
                             0, 0, ("x",), i < 3, 1, None) for i in range(4))
        metrics = summarize(trials)
        self.assertEqual(metrics["accuracy"], 0.5)
        self.assertEqual(metrics["task_accuracy"], 0.75)
        self.assertEqual(metrics["reliability"], 1.0)  # consistency is not correctness

    def test_paired_bootstrap_known_delta_and_disjoint_groups(self):
        candidate = {"group_accuracy": {"a": 1., "b": 1.}}
        baseline = {"group_accuracy": {"a": 0., "b": 0.}}
        result = paired_group_interval(candidate, baseline, seed=369, samples=100)
        self.assertEqual((result["accuracy_gain"], result["lower_95"], result["upper_95"]), (1., 1., 1.))
        with self.assertRaises(ValueError):
            paired_group_interval(candidate, {"group_accuracy": {"a": 0., "c": 0.}}, seed=369, samples=100)
        with self.assertRaises(ValueError):
            paired_group_interval(candidate, {"group_accuracy": {"a": 0., "b": float("nan")}},
                                  seed=369, samples=100)


if __name__ == "__main__":
    unittest.main()
