"""M9 contract tests: offline selection, verified admission and episodic evaluation."""
from dataclasses import replace
import json
from unittest.mock import patch
import unittest

from pwagig0.cognition.skill_first import (
    Audit, Budget, BudgetExceeded, Check, Goal, G0CapabilitySelector, Meter, Path,
    Recipe, ReviewApproval, SkillCandidate, Task, VerifiedSkillLibrary, audit_candidate,
    execute_recipe, propose_verifier, synthesize_verifier, verify, reference,
    verification_bank_inputs,
)
from pwagig0.cognition.episodic_benchmark import (
    Arm, MAX_LIVE_CALLS, OfflineEpisodeProvider, benchmark, fixture_tasks,
)
from pwagig0.providers.contracts import ProviderError, ProviderSpec, TextResponse


def task(goal=Goal.NORMALIZE, values=(" A ", "b", " A ", "")):
    return Task("test-task", goal, "normalize canonical values", values)


class TestContracts(unittest.TestCase):
    def test_data_only_recipe(self):
        with self.assertRaises(ValueError):
            Recipe(("__import__",))
        self.assertEqual(execute_recipe(Recipe(("trim", "fold", "drop-empty")),
                                       task().values, Meter(Budget())), ("a", "b", "a"))

    def test_empty_library_abstains(self):
        self.assertEqual(G0CapabilitySelector.select(task(), VerifiedSkillLibrary(),
                                                     Meter(Budget())).path, Path.ROTOR)

    def test_weak_verifier_cannot_be_promoted(self):
        with self.assertRaises(ValueError):
            synthesize_verifier(Goal.NORMALIZE, (Check.LENGTH,), Meter(Budget()))

    def test_approved_skill_and_composition(self):
        library = VerifiedSkillLibrary()
        for goal, ops in ((Goal.NORMALIZE, ("trim", "fold", "drop-empty")),
                          (Goal.UNIQUE_SORT, ("unique", "sort"))):
            candidate = SkillCandidate(goal, Recipe(ops), ("normalize", "canonical", "values"))
            meter = Meter(Budget())
            audit = audit_candidate(candidate, meter)
            approval = ReviewApproval(candidate.digest, audit.digest, "fixture-reviewer")
            library.admit(candidate, audit, approval, meter)
        self.assertEqual(G0CapabilitySelector.select(task(), library, Meter(Budget())).path, Path.DIRECT)
        self.assertEqual(G0CapabilitySelector.select(task(Goal.CANONICAL), library,
                                                     Meter(Budget())).path, Path.COMPOSE)
        self.assertEqual(G0CapabilitySelector.select(task(Goal.REVERSE), library,
                                                     Meter(Budget())).path, Path.ROTOR)

    def test_offline_benchmark_six_arms_and_frozen_holdout(self):
        report = json.loads(benchmark(fixture_tasks(), OfflineEpisodeProvider()).to_json())
        self.assertEqual(set(report["arms"]), {a.value for a in Arm})
        self.assertEqual(report["protocol"]["episodes"], 100)
        self.assertFalse(report["live_provider"])
        self.assertFalse(report["execution_approved"])
        for arm in report["arms"].values():
            self.assertEqual(len(arm["episodes"]), 100)
            self.assertEqual(len({r["library_before"] for r in arm["episodes"][80:]}), 1)
            self.assertEqual(len({r["library_after"] for r in arm["episodes"][80:]}), 1)


class TestVerifierAndLibrary(unittest.TestCase):
    def setUp(self):
        self.budget = Budget()
        self.candidate = SkillCandidate(Goal.NORMALIZE, Recipe(("trim", "fold", "drop-empty")),
                                        ("clean", "normalize"))
        self.library = VerifiedSkillLibrary()
        self.meter = Meter(self.budget)
        self.audit = audit_candidate(self.candidate, self.meter)
        self.approval = ReviewApproval(self.candidate.digest, self.audit.digest, "fixture")

    def test_goal_specific_verifier_dsl(self):
        for goal in Goal:
            plan = synthesize_verifier(goal, propose_verifier(goal), Meter(self.budget))
            self.assertIn(Check.EXACT, plan.checks)
            correct = reference(goal, task().values)
            self.assertTrue(verify(plan, task().values, correct, Meter(self.budget)))
            self.assertFalse(verify(plan, task().values, ("wrong",), Meter(self.budget)))

    def test_incompatible_verifier_invariant_rejected(self):
        with self.assertRaises(ValueError):
            synthesize_verifier(Goal.REVERSE, (Check.EXACT, Check.NORMALIZED), self.meter)

    def test_wrong_recipe_not_eligible(self):
        bad = SkillCandidate(Goal.NORMALIZE, Recipe(("reverse",)), ("normalize",))
        audit = audit_candidate(bad, self.meter)
        self.assertFalse(audit.eligible)
        with self.assertRaises(ValueError):
            self.library.admit(bad, audit, ReviewApproval(bad.digest, audit.digest, "fixture"), self.meter)

    def test_forged_audit_even_with_matching_review_rejected(self):
        forged = replace(self.audit, verifier_digest="0" * 64)
        with self.assertRaises(ValueError):
            self.library.admit(self.candidate, forged,
                               ReviewApproval(self.candidate.digest, forged.digest, "fixture"), self.meter)
        self.assertEqual(self.library.records, ())

    def test_matching_audit_but_wrong_review_rejected(self):
        with self.assertRaises(ValueError):
            self.library.admit(self.candidate, self.audit,
                               replace(self.approval, candidate_digest="0" * 64), self.meter)

    def test_lineage_and_duplicate(self):
        initial = self.library.digest
        record = self.library.admit(self.candidate, self.audit, self.approval, self.meter)
        self.assertEqual(record.parent_library_digest, initial)
        self.assertNotEqual(initial, self.library.digest)
        self.assertEqual(record.audit, self.audit)
        with self.assertRaises(ValueError):
            self.library.admit(self.candidate, self.audit, self.approval, self.meter)

    def test_rollback_stale_and_frozen(self):
        initial = self.library.digest
        self.library.admit(self.candidate, self.audit, self.approval, self.meter)
        current = self.library.digest
        with self.assertRaises(ValueError):
            self.library.rollback(expected_current_digest=initial, target_digest=initial, meter=self.meter)
        with self.assertRaises(ValueError):
            self.library.rollback(expected_current_digest=current, target_digest="0" * 64, meter=self.meter)
        result = self.library.rollback(expected_current_digest=current, target_digest=initial, meter=self.meter)
        self.assertEqual(self.library.digest, initial)
        self.assertFalse(result["execution_approved"])
        self.library.freeze()
        with self.assertRaises(ValueError):
            self.library.admit(self.candidate, self.audit, self.approval, self.meter)
        with self.assertRaises(ValueError):
            self.library.rollback(expected_current_digest=initial, target_digest=initial, meter=self.meter)

    def test_budget_admission_is_atomic(self):
        initial = self.library.digest
        with self.assertRaises(BudgetExceeded):
            self.library.admit(self.candidate, self.audit, self.approval, Meter(Budget(max_work=1)))
        self.assertEqual(self.library.digest, initial)

    def test_schema_and_value_constraints(self):
        for kwargs in ({"schema": "unknown"}, {"values": ("é",)}, {"values": ["a"]},
                       {"values": ("a" * 49,)}, {"goal": "normalize"}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                replace(task(), **kwargs)
        with self.assertRaises(ValueError):
            replace(self.candidate, schema="other")

    def test_lexical_match_does_not_override_goal(self):
        self.library.admit(self.candidate, self.audit, self.approval, self.meter)
        same_words_wrong_goal = Task("wrong", Goal.REVERSE, "clean normalize", ("a", "b"))
        self.assertEqual(G0CapabilitySelector.select(same_words_wrong_goal, self.library,
                                                     self.meter).path, Path.ROTOR)

    def test_conventional_exact_only(self):
        for candidate in (self.candidate, SkillCandidate(Goal.UNIQUE_SORT,
                                                          Recipe(("unique", "sort")), ("sort",))):
            audit = audit_candidate(candidate, self.meter)
            self.library.admit(candidate, audit, ReviewApproval(candidate.digest, audit.digest, "fixture"),
                               self.meter)
        self.assertEqual(G0CapabilitySelector.select(task(Goal.CANONICAL), self.library,
                                                     self.meter, allow_compose=False).path, Path.ROTOR)
        self.assertEqual(G0CapabilitySelector.select(task(Goal.CANONICAL), self.library,
                                                     self.meter).path, Path.COMPOSE)


class CountingProvider:
    def __init__(self, *, live=False, malformed=False, unknown=False, network_error=False):
        self.calls = 0
        self.live, self.malformed, self.unknown, self.network_error = live, malformed, unknown, network_error

    @property
    def spec(self):
        return ProviderSpec("test-only", "m9-test", "provider_reported_tokens" if self.live else "utf8_byte_proxy")

    def generate(self, request):
        self.calls += 1
        if self.network_error:
            raise RuntimeError("private diagnostic")
        if self.unknown:
            return TextResponse(self.spec.model_id, "incomplete", None, None, None)
        if self.malformed:
            return TextResponse(self.spec.model_id, "completed", '["not-an-operation"]', 1, 1)
        result = OfflineEpisodeProvider().generate(request)
        return replace(result, model_id=self.spec.model_id)


class TestEpisodicBenchmark(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = fixture_tasks()
        cls.evidence = benchmark(cls.tasks, OfflineEpisodeProvider())
        cls.result = json.loads(cls.evidence.to_json())

    def test_exact_reproducibility(self):
        self.assertEqual(benchmark(self.tasks, OfflineEpisodeProvider()), self.evidence)
        self.assertIsNone(self.result["arms"][Arm.VSCI.value]["metrics"]["all"]["elapsed_ms"])

    def test_frozen_holdout_and_novel_composition(self):
        vsci = self.result["arms"][Arm.VSCI.value]
        novel = [r for r in vsci["episodes"] if r["goal"] == Goal.SORT_REVERSE.value]
        self.assertTrue(novel)
        self.assertTrue(all(r["locked"] and r["route"] == Path.COMPOSE.value and
                            r["admission"] == "locked" for r in novel))
        self.assertEqual(vsci["metrics"]["locked"]["calls"], 0)

    def test_each_arm_same_order_and_empty_library(self):
        rows = [arm["episodes"] for arm in self.result["arms"].values()]
        self.assertTrue(all([r["task_id"] for r in arm] == [t.task_id for t in self.tasks] for arm in rows))
        self.assertEqual({a[0]["library_before"] for a in rows}, {VerifiedSkillLibrary().digest})
        self.assertEqual({a[0]["partition"] for a in rows}, {"learning"})
        self.assertTrue(self.result["arms"][Arm.DIRECT_REFERENCE.value]["reference_only"])

    def test_fair_acquisition_and_three_paths(self):
        conventional = self.result["arms"][Arm.CONVENTIONAL.value]
        vsci = self.result["arms"][Arm.VSCI.value]
        self.assertEqual(conventional["metrics"]["all"]["admissions"], 6)
        self.assertEqual(vsci["metrics"]["all"]["admissions"], 6)
        routes = vsci["metrics"]["all"]["routes"]
        self.assertEqual(set(routes), {p.value for p in Path})
        self.assertLess(vsci["metrics"]["all"]["calls"], conventional["metrics"]["all"]["calls"])
        self.assertGreater(vsci["metrics"]["all"]["charged_work"],
                           conventional["metrics"]["all"]["charged_work"])
        self.assertFalse(self.result["superiority_established"])

    def test_full_and_gated_search_same_attempt_bound(self):
        full = self.result["arms"][Arm.FULL_ROTOR.value]
        gated = self.result["arms"][Arm.GATED.value]
        self.assertEqual(full["metrics"]["all"]["calls"], 300)
        self.assertLess(gated["metrics"]["all"]["calls"], 300)
        self.assertTrue(all(len(r["attempts"]) <= Budget().max_calls
                            for arm in self.result["arms"].values() for r in arm["episodes"]))
        self.assertEqual(full["episodes"][0]["attempts"][0]["phases"],
                         ["discover", "contrast", "synthesize", "validate"])

    def test_budget_exhaustion_not_free_and_attempt_trace_retained(self):
        report = json.loads(benchmark(self.tasks, OfflineEpisodeProvider(),
                                      budget=Budget(max_work=2)).to_json())
        full = report["arms"][Arm.FULL_ROTOR.value]["episodes"][0]
        self.assertEqual(full["failure"], "episode-budget-exhausted")
        self.assertEqual(full["charged_work"], 2)
        self.assertTrue(full["attempts"])
        self.assertEqual(full["cost"]["calls"], 1)
        self.assertFalse(full["correct"])

    def test_invalid_provider_proposals_never_admitted(self):
        result = json.loads(benchmark(self.tasks, CountingProvider(malformed=True),
                                      budget=Budget(max_calls=1)).to_json())
        for name in (Arm.CONVENTIONAL.value, Arm.VSCI.value):
            self.assertEqual(result["arms"][name]["metrics"]["all"]["admissions"], 0)
            self.assertEqual(result["arms"][name]["metrics"]["all"]["failures"], 100)
            self.assertEqual(result["arms"][name]["metrics"]["all"]["charged_work"], 100 * Budget().max_work)

    def test_duplicate_input_and_bank_leakage_rejected(self):
        duplicate = replace(self.tasks[1], values=self.tasks[0].values)
        leaked = replace(self.tasks[1], values=next(iter(verification_bank_inputs())))
        for modified in (duplicate, leaked):
            with self.assertRaises(ValueError):
                benchmark((self.tasks[0], modified, *self.tasks[2:]), OfflineEpisodeProvider())

    def test_unauthorized_live_never_calls(self):
        provider = CountingProvider(live=True)
        for kwargs in ({}, {"allow_live_provider": True},
                       {"allow_live_provider": True, "confirmed_max_calls": MAX_LIVE_CALLS - 1,
                        "allow_live_fixture_review": True},
                       {"allow_live_provider": True, "confirmed_max_calls": MAX_LIVE_CALLS}):
            with self.subTest(kwargs=kwargs), self.assertRaises(PermissionError):
                benchmark(self.tasks, provider, **kwargs)
        self.assertEqual(provider.calls, 0)

    def test_live_unknown_usage_aborts_without_retry(self):
        provider = CountingProvider(live=True, unknown=True)
        with self.assertRaisesRegex(ProviderError, "usage_unknown"):
            benchmark(self.tasks, provider, allow_live_provider=True,
                      confirmed_max_calls=MAX_LIVE_CALLS, allow_live_fixture_review=True)
        self.assertEqual(provider.calls, 1)

    def test_provider_exception_aborts_without_leak_or_retry(self):
        provider = CountingProvider(network_error=True)
        with self.assertRaisesRegex(ProviderError, "m9_provider_failure_unknown_usage"):
            benchmark(self.tasks, provider)
        self.assertEqual(provider.calls, 1)

    def test_offline_cannot_be_mislabeled_live(self):
        with self.assertRaises(ValueError):
            benchmark(self.tasks, OfflineEpisodeProvider(), allow_live_provider=True)

    def test_comparisons_keep_cost_dimensions_separate(self):
        locked = self.result["comparisons_vs_vsci"]["locked"]
        self.assertEqual(locked[Arm.DIRECT_MODEL.value]["provider_calls_ratio"], 0.0)
        self.assertIsNone(locked[Arm.DIRECT_REFERENCE.value]["provider_usage_ratio"])
        self.assertGreater(locked[Arm.DIRECT_MODEL.value]["local_work_ratio"], 1.0)


if __name__ == "__main__":
    unittest.main()
