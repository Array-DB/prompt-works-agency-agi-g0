"""M4 mathematical update, frozen experiment, and research-only lineage checks."""
from dataclasses import replace
import json
import unittest

from pwagig0.cognition import (
    AdapterResult, CognitivePlasticity, EvaluationDataset, EvaluationReport, PlasticityPolicy,
    ResearchTalentRevision, WeightChange, rollback_candidate,
)
from pwagig0.cognition.plasticity_fixture import (
    BAD_EDGE, CENTER, RIGHT, EDGES, fixture_dataset, fixture_policy, fixture_source, transport_adapter,
)


class PlasticityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = fixture_source()
        cls.dataset = fixture_dataset()
        base = fixture_policy()
        cls.policy = replace(base, evaluation=replace(base.evaluation, bootstrap_samples=100))

    def run_experiment(self, adapter=transport_adapter, *, source=None, dataset=None, policy=None, expected=None):
        source = self.source if source is None else source
        result = CognitivePlasticity.evaluate(
            source, self.dataset if dataset is None else dataset,
            self.policy if policy is None else policy, adapter,
            expected_digest=source.digest if expected is None else expected,
            adapter_id="fixture@1", code_ref="test-revision")
        return result, json.loads(result.report.to_json())

    def test_baseline_result_and_actual_routing(self):
        r, data = self.run_experiment()
        candidate = r.proposal.candidate
        self.assertEqual(len(r.proposal.changes), 1)
        change = r.proposal.changes[0]
        self.assertEqual((change.edge, change.previous_bp, change.observed_bp, change.proposed_bp),
                         (BAD_EDGE, 10000, 5000, 8000))
        self.assertNotEqual(candidate.spatial_route.nodes, self.source.spatial_route.nodes)
        self.assertTrue(candidate.spatial_route.through_g0)
        self.assertEqual(candidate.spatial_route.hops, 3)
        self.assertEqual({k: v["accuracy"] for k, v in data["metrics"]["test"].items()},
                         {"incumbent": 0.5, "plasticity": 1.0, "empirical_control": 1.0})
        self.assertEqual(data["comparisons"]["incumbent"]["accuracy_gain"], 0.5)
        self.assertEqual(data["comparisons"]["incumbent"]["cost_ratio"], 1.)
        self.assertEqual(data["comparisons"]["empirical_control"]["accuracy_gain"], 0.)
        self.assertEqual(data["gate"], "not_eligible")
        self.assertEqual(data["gate_reasons"], ["insufficient_test_groups", "accuracy_evidence:empirical_control"])
        self.assertFalse(data["execution_approved"] or data["transfer_evaluated"])
        self.assertEqual(data["probe_calls"], 180)
        self.assertEqual(data["adapter_calls"], 612)
        self.assertEqual(data["adapter_calls"], data["plan"]["max_planned_adapter_calls"])
        self.assertEqual(data["probe_work_units"], 360)

    def test_immutable_scope_cost_topology_and_provenance(self):
        before = self.source.digest
        r, _ = self.run_experiment()
        c = r.proposal.candidate
        self.assertEqual(c.parent_digest, before)
        self.assertEqual(c.matrix.parent_digest, self.source.matrix.digest)
        self.assertEqual(c.matrix.revision, self.source.matrix.revision + 1)
        self.assertEqual(c.policy, self.source.policy)
        self.assertEqual(c.assignments, self.source.assignments)
        self.assertEqual(c.pattern_route, self.source.pattern_route)
        self.assertEqual(c.matrix.relationships, self.source.matrix.relationships)
        for old, new in zip(self.source.matrix.spatial_edges, c.matrix.spatial_edges):
            self.assertEqual((old.key, old.cost_units, old.kind), (new.key, new.cost_units, new.kind))
            if old.key == BAD_EDGE:
                self.assertEqual(new.evidence_refs, (r.proposal.changes[0].evidence_ref,))
            else:
                self.assertEqual(old, new)
        self.assertEqual(self.source.digest, before)
        self.assertFalse(c.execution_approved)

    def test_deterministic_evidence_and_report(self):
        a, _ = self.run_experiment()
        b, _ = self.run_experiment()
        self.assertEqual(a.report.to_json(), b.report.to_json())
        self.assertEqual(a.proposal.digest, b.proposal.digest)

    def test_test_data_not_used_to_change_weights(self):
        a, d = self.run_experiment()
        changed = tuple(replace(row, inputs=row.inputs + ("held-out-only",),
                                expected=row.inputs + ("held-out-only",)) for row in self.dataset.test)
        alternative = EvaluationDataset(self.dataset.development, self.dataset.validation, changed)
        b, d2 = self.run_experiment(dataset=alternative)
        self.assertEqual(a.proposal.digest, b.proposal.digest)
        self.assertEqual(a.proposal.candidate.digest, b.proposal.candidate.digest)
        self.assertEqual(d["development_evidence"], d2["development_evidence"])
        self.assertNotEqual(a.report.digest, b.report.digest)
        self.assertNotEqual(d["plan_digest"], d2["plan_digest"])

    def test_probe_then_validation_then_test_and_shared_edge_seeds(self):
        lookup = {row.inputs: split for split in ("development", "validation", "test")
                  for row in getattr(self.dataset, split)}
        calls = []
        def adapter(edge, inputs, seed, budget):
            # Corruption changes the first field but preserves the fragile tag.
            calls.append(lookup.get(inputs, "corrupted"))
            return transport_adapter(edge, inputs, seed, budget)
        _, d = self.run_experiment(adapter)
        self.assertEqual(calls[:180], ["development"] * 180)
        self.assertNotIn("development", calls[180:])
        self.assertEqual([x["split"] for x in d["hop_trace"]],
                         sorted((x["split"] for x in d["hop_trace"]), key=lambda x: x == "test"))
        seeds = {}
        for hop in d["hop_trace"]:
            key = hop["task_id"], hop["repeat"], tuple(map(tuple, hop["edge"]))
            self.assertEqual(seeds.setdefault(key, hop["seed"]), hop["seed"])

    def test_invalid_scope_stale_digest_and_budget_fail_before_calls(self):
        calls = []
        def adapter(*args):
            calls.append(1)
            return AdapterResult(("x",), 1)
        unscoped = next(e.key for e in self.source.matrix.spatial_edges if e.key not in EDGES)
        for policy, expected, message in (
            (replace(self.policy, allowed_edges=frozenset({unscoped})), self.source.digest, "outside incumbent"),
            (self.policy, "0"*64, "Stale"),
            (replace(self.policy, evaluation=replace(self.policy.evaluation, max_calls=611)), self.source.digest, "budget"),
            (replace(self.policy, min_development_groups=19), self.source.digest, "development groups"),
        ):
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                self.run_experiment(adapter, policy=policy, expected=expected)
        self.assertEqual(calls, [])

    def test_identity_contract_rejects_nonmatching_answer(self):
        changed = replace(self.dataset.test[0], expected=("wrong",))
        dataset = EvaluationDataset(self.dataset.development, self.dataset.validation, (changed,) + self.dataset.test[1:])
        with self.assertRaisesRegex(ValueError, "identity-transport"):
            self.run_experiment(dataset=dataset)

    def test_total_delta_budget_rejects_without_partial_revision(self):
        r, d = self.run_experiment(policy=replace(self.policy, max_total_delta_bp=1999))
        self.assertIsNone(r.proposal.candidate)
        self.assertEqual(r.proposal.reason, "total_delta_budget")
        self.assertEqual(d["gate"], "not_eligible")
        self.assertEqual(d["adapter_calls"], 180)
        self.assertEqual(d["metrics"], {})
        self.assertEqual(r.proposal.source.digest, self.source.digest)

    def test_noop_does_not_create_revision(self):
        r, d = self.run_experiment(lambda edge, inputs, seed, allowance: AdapterResult(inputs, 1))
        self.assertEqual(r.proposal.reason, "no_weight_change")
        self.assertIsNone(r.proposal.candidate)
        self.assertEqual(d["adapter_calls"], 180)
        self.assertEqual(r.proposal.changes, ())

    def test_infrastructure_failure_does_not_become_learning_evidence(self):
        def broken(edge, inputs, seed, allowance):
            raise RuntimeError("private diagnostic detail")
        r, d = self.run_experiment(broken)
        self.assertEqual(r.proposal.reason, "development_probe_failure")
        self.assertIsNone(r.proposal.candidate)
        self.assertEqual(d["adapter_calls"], 180)
        self.assertTrue(all(p["failure"] == "RuntimeError" and not p["correct"]
                            and p["charged_work_units"] == self.policy.evaluation.max_work_units
                            for p in d["development_evidence"]["probes"]))
        self.assertNotIn("private diagnostic detail", r.report.to_json())

    def test_overbudget_probe_and_oversized_output_rejected(self):
        for adapter in (lambda edge, inputs, seed, allowance: AdapterResult(inputs, allowance+1),
                        lambda *args: AdapterResult(("x"*512,)*16, 1)):
            with self.subTest(adapter=adapter):
                result, _ = self.run_experiment(adapter)
                self.assertEqual(result.proposal.reason, "development_probe_failure")

    def test_heldout_failure_retained_and_charged(self):
        test_inputs = {r.inputs for r in self.dataset.test}
        def adapter(edge, inputs, seed, allowance):
            if inputs in test_inputs:
                return AdapterResult(inputs, allowance+1)
            return transport_adapter(edge, inputs, seed, allowance)
        r, d = self.run_experiment(adapter)
        self.assertIsNotNone(r.proposal.candidate)
        self.assertIn("unreliable_or_failed:plasticity", d["gate_reasons"])
        self.assertTrue(all(t["failure"] and t["charged_work_units"] == self.policy.evaluation.max_work_units
                            for t in d["trials"] if t["split"] == "test"))
        self.assertLess(d["adapter_calls"], d["plan"]["max_planned_adapter_calls"])

    def test_upward_weight_step_and_existing_evidence_preserved(self):
        key = (RIGHT, CENTER)
        edges = tuple(replace(e, weight_bp=9500, evidence_refs=("prior-research",))
                      if e.key == key else e for e in self.source.matrix.spatial_edges)
        matrix = self.source.matrix.propose_revision(expected_digest=self.source.matrix.digest,
                                                     spatial_edges=edges, relationships=self.source.matrix.relationships)
        incumbent = replace(self.source, matrix=matrix, revision=2, parent_digest=self.source.digest)
        r, _ = self.run_experiment(source=incumbent)
        c = next(c for c in r.proposal.changes if c.edge == key)
        self.assertEqual((c.previous_bp, c.observed_bp, c.proposed_bp), (9500, 10000, 9750))
        new_edge = next(e for e in r.proposal.candidate.matrix.spatial_edges if e.key == key)
        self.assertIn("prior-research", new_edge.evidence_refs)
        self.assertIn(c.evidence_ref, new_edge.evidence_refs)

    def test_rollback_restores_exact_content_with_new_lineage(self):
        r, _ = self.run_experiment()
        c = r.proposal.candidate
        rollback = rollback_candidate(r.proposal, expected_digest=c.digest)
        restored = rollback.restored
        self.assertEqual(restored.matrix.spatial_edges, self.source.matrix.spatial_edges)
        self.assertEqual(restored.matrix.relationships, self.source.matrix.relationships)
        self.assertEqual(restored.spatial_route.nodes, self.source.spatial_route.nodes)
        self.assertEqual(restored.parent_digest, c.digest)
        self.assertEqual(restored.matrix.parent_digest, c.matrix.digest)
        self.assertEqual(restored.revision, c.revision+1)
        self.assertNotEqual(restored.digest, self.source.digest)
        self.assertFalse(rollback.execution_approved)
        self.assertEqual(rollback.reverted_proposal_digest, r.proposal.digest)
        with self.assertRaisesRegex(ValueError, "Stale rollback"):
            rollback_candidate(r.proposal, expected_digest=self.source.digest)

    def test_rollback_rejects_forged_change_and_policy(self):
        r, _ = self.run_experiment()
        change = replace(r.proposal.changes[0], proposed_bp=7999)
        for proposal in (replace(r.proposal, changes=(change,)),
                         replace(r.proposal, policy=replace(self.policy, max_step_bp=1000))):
            with self.subTest(proposal=proposal.digest), self.assertRaises(ValueError):
                rollback_candidate(proposal, expected_digest=r.proposal.candidate.digest)

    def test_research_genome_version_links_rejected_result_without_grant(self):
        r, _ = self.run_experiment()
        genesis = ResearchTalentRevision.initial(self.source, "identity-transport@1")
        evolved = genesis.evolve(r)
        self.assertEqual(evolved.revision, 2)
        self.assertEqual(evolved.parent_digest, genesis.digest)
        self.assertEqual(evolved.evidence_digest, r.proposal.evidence_digest)
        self.assertEqual(evolved.evaluation_digest, r.report.digest)
        self.assertEqual(evolved.status, "not_eligible")
        self.assertFalse(evolved.execution_approved)
        self.assertEqual(genesis.status, "incumbent")
        with self.assertRaisesRegex(ValueError, "Rejected research record"):
            evolved.evolve(r)
        with self.assertRaises(ValueError):
            ResearchTalentRevision.initial(self.source, "unknown")

    def test_genome_rejects_mismatched_report_and_evidence(self):
        r, d = self.run_experiment()
        genesis = ResearchTalentRevision.initial(self.source, "identity-transport@1")
        d["development_evidence"]["adapter_id"] = "changed"
        altered = replace(r, report=EvaluationReport(json.dumps(d)))
        with self.assertRaisesRegex(ValueError, "evidence mismatch"):
            genesis.evolve(altered)
        with self.assertRaises(ValueError):
            replace(genesis, configuration_digest="0"*64).evolve(r)

    def test_policy_numeric_and_weight_contracts(self):
        for change in ({"learning_rate_bp": 0}, {"max_step_bp": True}, {"max_total_delta_bp": 0},
                       {"allowed_edges": set(EDGES)}, {"min_development_groups": 1}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                replace(self.policy, **change)
        with self.assertRaises(ValueError):
            WeightChange(BAD_EDGE, 10000, 5000, 10001, "research:m4:"+"0"*64)


if __name__ == "__main__":
    unittest.main()
