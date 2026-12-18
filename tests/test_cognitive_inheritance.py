"""M6 research-only transfer, integrity and equal-primitive evaluation tests."""
from dataclasses import replace
import json
import unittest
from unittest.mock import patch

from pwagig0.cognition import (
    CognitiveInheritance, EvaluationPolicy, EvaluationReport, InheritancePolicy, PortableResearchCapability,
    Primitive, Recipe, SourceCorpus, discover_source, freeze_source,
)
from pwagig0.cognition.configuration import _canonical
from pwagig0.cognition.inheritance import DIRECT_RECIPE
from pwagig0.cognition.inheritance_fixture import (
    fixture_approval, fixture_host, fixture_review, fixture_source, fixture_target,
)

ROLES = ("catalog-specialist",)
PATTERNS = ("planning", "tool_use", "reflection")
REF = "active-record-selection@1"
CODE = "m6-test-revision"


class CognitiveInheritanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = InheritancePolicy(EvaluationPolicy(bootstrap_samples=100))
        cls.corpus = fixture_source()
        cls.target = fixture_target()
        cls.host = fixture_host()
        cls.source = discover_source(cls.corpus, cls.policy, capability_ref=REF, code_ref=CODE)
        cls.review = fixture_review(cls.source)
        cls.artifact = freeze_source(cls.source, cls.review, compatible_roles=ROLES, patterns=PATTERNS)

    def transfer(self, *, artifact=None, source_report=None, target=None, host=None, policy=None, approval=None,
                 code_ref=CODE):
        artifact = self.artifact if artifact is None else artifact
        target = self.target if target is None else target
        host = self.host if host is None else host
        policy = self.policy if policy is None else policy
        source_report = self.source.report if source_report is None else source_report
        if approval is None:
            approval = fixture_approval(artifact, target, host, policy, code_ref=code_ref)
        result = CognitiveInheritance.evaluate(artifact, source_report, target, host, approval, policy, code_ref=code_ref)
        return result, json.loads(result.report.to_json())

    def test_source_discovery_search_then_validation_frozen(self):
        d = json.loads(self.source.report.to_json())
        self.assertEqual(self.source.selected_recipe, DIRECT_RECIPE)
        self.assertEqual(len(d["metrics"]["source_development"]), 6)
        self.assertEqual(set(d["metrics"]["source_validation"]), {"selected", "direct"})
        self.assertEqual(d["actual_primitive_calls"], 1056)
        self.assertEqual(d["actual_primitive_calls"], d["plan"]["planned_primitive_calls"])
        self.assertEqual(len(d["trials"]), 352)
        self.assertEqual(d["gate"], "source_review_eligible")
        self.assertTrue(all(t["split"] == "source_development" for t in d["trials"][:288]))
        self.assertEqual(d["metrics"]["source_validation"]["selected"]["accuracy"], 1.)
        self.assertEqual(d["metrics"]["source_validation"]["direct"]["accuracy"], 1.)

    def test_source_and_target_data_fingerprints_are_disjoint(self):
        a,b,c = self.corpus.development.stamp, self.corpus.validation.stamp, self.target.stamp
        for field in ("task_ids", "groups", "exact_inputs", "normalized_inputs"):
            sets = [set(getattr(stamp, field)) for stamp in (a,b,c)]
            self.assertFalse(sets[0]&sets[1] or sets[0]&sets[2] or sets[1]&sets[2])

    def test_source_review_replay_and_round_trip(self):
        a = self.artifact
        restored = PortableResearchCapability.from_json(a.to_json(), expected_digest=a.digest)
        self.assertEqual(a, restored)
        self.assertEqual(restored.digest, a.digest)
        self.assertEqual(restored.review.evidence_digest, self.source.report.digest)
        self.assertFalse(json.loads(a.to_json())["execution_approved"])
        self.assertEqual(restored.to_json(), a.to_json())

    def test_source_replay_rejects_rehashed_claim(self):
        data = json.loads(self.source.report.to_json())
        data["actual_primitive_calls"] -= 1
        forged = replace(self.source, report=EvaluationReport(_canonical(data)))
        review = fixture_review(forged)
        with self.assertRaisesRegex(ValueError, "did not reproduce"):
            freeze_source(forged, review, compatible_roles=ROLES, patterns=PATTERNS)

    def test_source_review_binds_scope_recipe_and_evidence(self):
        for review in (replace(self.review, approved_for_research=False),
                       replace(self.review, evidence_digest="0"*64),
                       replace(self.review, recipe_digest="0"*64)):
            with self.subTest(review=review), self.assertRaises(PermissionError):
                freeze_source(self.source, review, compatible_roles=ROLES, patterns=PATTERNS)
        with self.assertRaisesRegex(ValueError, "source review"):
            freeze_source(self.source, self.review, compatible_roles=("other-role",), patterns=PATTERNS)
        with self.assertRaisesRegex(ValueError, "source review"):
            freeze_source(self.source, self.review, compatible_roles=ROLES, patterns=("reflection","planning","tool_use"))
        with self.assertRaisesRegex(ValueError, "source review"):
            freeze_source(self.source, replace(self.review, reviewed_by=self.corpus.validation.reviewer),
                          compatible_roles=ROLES, patterns=PATTERNS)

    def test_bad_source_validation_prevents_artifact(self):
        val = replace(self.corpus.validation, rows=tuple(replace(r, expected=("incorrect",)) for r in self.corpus.validation.rows))
        bad = discover_source(SourceCorpus(self.corpus.development, val), self.policy, capability_ref=REF, code_ref=CODE)
        d = json.loads(bad.report.to_json())
        self.assertEqual(bad.selected_recipe, self.source.selected_recipe)
        self.assertEqual(d["gate"], "source_not_eligible")
        with self.assertRaisesRegex(ValueError, "not eligible"):
            freeze_source(bad, fixture_review(bad), compatible_roles=ROLES, patterns=PATTERNS)

    def test_source_duplicate_groups_and_author_rejected(self):
        val = self.corpus.validation
        cross = replace(val.rows[0], group=self.corpus.development.rows[0].group)
        with self.assertRaisesRegex(ValueError, "Partition leakage"):
            SourceCorpus(self.corpus.development, replace(val, rows=(cross,) + val.rows[1:]))
        with self.assertRaisesRegex(ValueError, "identities overlap"):
            SourceCorpus(self.corpus.development, replace(val, author=self.corpus.development.author))

    def test_artifact_strict_schema_no_code_or_grants(self):
        data = json.loads(self.artifact.to_json())
        self.assertEqual(set(data["recipe"]), {p.value for p in Primitive})
        for payload in ({**data, "code": "untrusted"},
                        {**data, "execution_approved": True},
                        {**data, "recipe": ["unknown", "normalize", "unique_sort"]},
                        {**data, "compatible_roles": ["unauthorized-role"]}):
            with self.subTest(payload=payload.get("recipe")), self.assertRaises(ValueError):
                PortableResearchCapability.from_json(_canonical(payload), expected_digest=self.artifact.digest)
        with self.assertRaisesRegex(ValueError, "digest"):
            PortableResearchCapability.from_json(self.artifact.to_json(), expected_digest="0"*64)
        with self.assertRaisesRegex(ValueError, "canonical"):
            PortableResearchCapability.from_json(self.artifact.to_json()+" ", expected_digest=self.artifact.digest)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            PortableResearchCapability.from_json('{"schema":"x","schema":"y"}', expected_digest=self.artifact.digest)

    def test_transfer_metrics_measured_and_lineage_preserved(self):
        source_before, host_before = self.artifact.digest, self.host.digest
        r, d = self.transfer()
        m = d["metrics"]
        self.assertEqual({name: row["accuracy"] for name,row in m.items()},
                         {"target_before":0., "target_after":1., "direct_access":1.})
        self.assertEqual([m[name]["correct_trials"] for name in ("target_before","target_after","direct_access")], [0,80,80])
        self.assertEqual([m[name]["mean_work_units"] for name in ("target_before","target_after","direct_access")], [6.,13.,13.])
        self.assertEqual(d["actual_primitive_calls"], 560)
        self.assertEqual(d["actual_primitive_calls"], d["plan"]["planned_primitive_calls"])
        self.assertEqual(d["gate"], "research_transfer_observed")
        self.assertEqual(d["gate_reasons"], [])
        self.assertTrue(r.revision)
        self.assertEqual(r.revision.source_ref, REF)
        self.assertEqual(r.revision.target_ref, "active-record-selection@2")
        self.assertEqual(r.revision.target_evidence_digest, r.report.digest)
        self.assertEqual(r.revision.artifact_digest, self.artifact.digest)
        self.assertFalse(d["production_eligible"] or d["execution_approved"] or d["independence_verified"])
        self.assertFalse(r.revision.execution_approved)
        self.assertEqual(self.artifact.digest, source_before)
        self.assertEqual(self.host.digest, host_before)
        self.assertEqual(self.host.granted_primitives, frozenset(Primitive))

    def test_direct_and_transferred_use_identical_primitives_and_outputs(self):
        _, d = self.transfer()
        trace = {(t["task_id"], t["repeat"], t["step"]): (t["primitive"],t["output"],t["work_units"])
                 for t in d["step_trace"] if t["arm_id"]=="target_after"}
        direct = {(t["task_id"], t["repeat"], t["step"]): (t["primitive"],t["output"],t["work_units"])
                  for t in d["step_trace"] if t["arm_id"]=="direct_access"}
        self.assertEqual(trace, direct)
        self.assertEqual(d["comparisons"]["direct_access"]["accuracy_gain"], 0.)
        self.assertEqual(d["comparisons"]["direct_access"]["charged_work_ratio"], 1.)
        self.assertEqual(d["comparisons"]["target_before"]["accuracy_gain"], 1.)

    def test_transfer_reproducibility(self):
        a,_ = self.transfer()
        b,_ = self.transfer()
        self.assertEqual(a.report.to_json(), b.report.to_json())
        self.assertEqual(a.revision.digest, b.revision.digest)

    def test_exact_target_approval_required_before_execution(self):
        approval = fixture_approval(self.artifact,self.target,self.host,self.policy,code_ref=CODE)
        for changes in ({"approved_for_research":False}, {"artifact_digest":"0"*64}, {"host_digest":"0"*64},
                        {"target_dataset_digest":"0"*64}, {"policy_digest":"0"*64},
                        {"execution_code_ref":"different"}, {"approved_by":"different"}):
            with self.subTest(changes=changes), patch("pwagig0.cognition.inheritance._primitive") as primitive:
                with self.assertRaises(PermissionError):
                    self.transfer(approval=replace(approval, **changes))
                primitive.assert_not_called()

    def test_missing_grants_and_incompatible_role_or_interface(self):
        for host in (replace(self.host, granted_primitives=frozenset({Primitive.NORMALIZE})),
                     replace(self.host, role="not-compatible"),
                     replace(self.host, interface="different-schema")):
            with self.subTest(host=host), patch("pwagig0.cognition.inheritance._primitive") as primitive:
                with self.assertRaises(PermissionError):
                    self.transfer(host=host)
                primitive.assert_not_called()

    def test_target_domain_and_metadata_separation(self):
        with self.assertRaisesRegex(ValueError, "Distinct matching"):
            self.transfer(target=replace(self.target, domain="inventory"), host=replace(self.host, domain="inventory"))
        with self.assertRaisesRegex(ValueError, "identities overlap"):
            self.transfer(target=replace(self.target, author=self.corpus.development.author))
        with self.assertRaisesRegex(ValueError, "target host"):
            self.transfer(host=replace(self.host, host_id=self.target.reviewer))

    def test_target_exact_normalized_input_or_group_leakage(self):
        existing = self.corpus.development.rows[0]
        for row in (replace(self.target.rows[0], inputs=existing.inputs),
                    replace(self.target.rows[0], inputs=tuple(f" {s.upper()} " for s in existing.inputs)),
                    replace(self.target.rows[0], group=existing.group),
                    replace(self.target.rows[0], task_id=existing.task_id)):
            target = replace(self.target, rows=(row,)+self.target.rows[1:])
            with self.subTest(row=row), patch("pwagig0.cognition.inheritance._primitive") as primitive:
                with self.assertRaisesRegex(ValueError, "Partition leakage"):
                    self.transfer(target=target)
                primitive.assert_not_called()

    def test_source_evidence_digest_and_rehashed_summary_rejected(self):
        d = json.loads(self.source.report.to_json())
        d["metrics"]["source_validation"]["selected"]["accuracy"] = 0.1
        changed = EvaluationReport(_canonical(d))
        with self.assertRaisesRegex(ValueError, "Source evidence digest"):
            self.transfer(source_report=changed)
        # Re-hash a self-inconsistent report and bind it in a fake review;
        # receiving-side metric cross-check must still reject it.
        forged = replace(self.artifact, review=replace(self.review, evidence_digest=changed.digest))
        with self.assertRaisesRegex(ValueError, "summaries mismatch"):
            self.transfer(artifact=forged, source_report=changed)

    def test_other_milestone_report_is_not_source_evidence(self):
        report = EvaluationReport(_canonical({"schema":"tcna-augmented-llm-v1","gate":"not_eligible"}))
        artifact = replace(self.artifact, review=replace(self.review, evidence_digest=report.digest))
        with self.assertRaises(ValueError):
            self.transfer(artifact=artifact, source_report=report)

    def test_preflight_source_and_target_primitive_budgets(self):
        for source in (True,False):
            policy = replace(self.policy, evaluation=replace(self.policy.evaluation, max_calls=1055 if source else 559))
            with self.subTest(source=source), patch("pwagig0.cognition.inheritance._primitive") as primitive:
                with self.assertRaisesRegex(ValueError, "budget exceeded before execution"):
                    if source:
                        discover_source(self.corpus,policy,capability_ref=REF,code_ref=CODE)
                    else:
                        self.transfer(policy=policy)
                primitive.assert_not_called()

    def test_budget_failures_do_not_create_target_lineage(self):
        policy = replace(self.policy, evaluation=replace(self.policy.evaluation, max_work_units=1))
        r,d = self.transfer(policy=policy)
        self.assertEqual(d["actual_primitive_calls"],0)
        self.assertEqual(d["gate"],"research_transfer_not_observed")
        self.assertIsNone(r.revision)
        self.assertIn("unreliable_or_failed:target_after",d["gate_reasons"])

    def test_already_present_composition_is_not_acquisition(self):
        r,d = self.transfer(host=replace(self.host, prior_recipe=self.artifact.recipe))
        self.assertEqual(d["metrics"]["target_before"]["accuracy"],1.)
        self.assertIn("recipe_already_present",d["gate_reasons"])
        self.assertIn("insufficient_acquisition_gain",d["gate_reasons"])
        self.assertIsNone(r.revision)

    def test_bad_target_answers_are_not_promoted_and_no_source_changes(self):
        bad = replace(self.target, rows=tuple(replace(row,expected=("wrong",)) for row in self.target.rows))
        original = self.artifact.digest
        r,d = self.transfer(target=bad)
        self.assertEqual(d["gate"],"research_transfer_not_observed")
        self.assertIn("target_accuracy_threshold",d["gate_reasons"])
        self.assertIsNone(r.revision)
        self.assertEqual(self.artifact.digest,original)

    def test_insufficient_groups_is_not_transfer_observation(self):
        r,d = self.transfer(policy=replace(self.policy,evaluation=replace(self.policy.evaluation,min_test_groups=21)))
        self.assertIn("insufficient_target_groups",d["gate_reasons"])
        self.assertIsNone(r.revision)

    def test_policy_recipe_and_lineage_types(self):
        for ops in (("normalize",), (Primitive.NORMALIZE,Primitive.NORMALIZE), [Primitive.NORMALIZE]):
            with self.subTest(ops=ops), self.assertRaises(ValueError):
                Recipe(ops)
        for kw in ({"min_source_accuracy":float("nan")},{"min_target_accuracy":0},{"direct_accuracy_tolerance":0.2}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                replace(self.policy, **kw)
        result,_ = self.transfer()
        with self.assertRaises(ValueError):
            replace(result.revision,target_ref="active-record-selection@3")


if __name__ == "__main__":
    unittest.main()
