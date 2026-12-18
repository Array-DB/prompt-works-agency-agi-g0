"""M8 regression, provenance, fixed-control and evidence replay tests."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from pwagig0.cognition.research_validation import (
    ARTIFACTS, FROZEN_CANDIDATE, MANIFEST, SOURCE_SHA256, ResearchArtifact,
    ResearchBundle, ResearchProtocol, run_research_validation, tzdb_dataset,
    verify_research_bundle,
)
from pwagig0.cognition.configuration import _canonical
from pwagig0.cognition.evaluation import EvaluationDataset

SOURCE = (Path(__file__).resolve().parents[1] / "research/data/tzdb-2025b-zone1970.tab").read_bytes()


class TestExternalCorpus(unittest.TestCase):
    def test_exact_published_digest_and_group_counts(self):
        self.assertEqual(sha256(SOURCE).hexdigest(), SOURCE_SHA256)
        dataset = tzdb_dataset(SOURCE)
        self.assertIsInstance(dataset, EvaluationDataset)
        self.assertEqual([len(getattr(dataset, s)) for s in ("development", "validation", "test")],
                         [376, 124, 124])

    def test_group_disjointness_and_labels(self):
        dataset = tzdb_dataset(SOURCE)
        groups = [set(t.group for t in getattr(dataset, s))
                  for s in ("development", "validation", "test")]
        self.assertFalse(groups[0] & groups[1] or groups[0] & groups[2] or groups[1] & groups[2])
        rows = [t for s in ("development", "validation", "test") for t in getattr(dataset, s)]
        abidjan = [t for t in rows if t.group == "tz:africa/abidjan"]
        self.assertEqual(len(abidjan), 2)
        self.assertTrue(all("africa/abidjan" in t.expected for t in abidjan))
        self.assertEqual(abidjan[0].expected, abidjan[1].expected)

    def test_tampered_source_and_type_rejected(self):
        for bad in (SOURCE + b"\n", SOURCE[:-1], SOURCE.decode(), bytearray(SOURCE)):
            with self.subTest(type=type(bad)), self.assertRaises(ValueError):
                tzdb_dataset(bad)

    def test_split_reproducibility_and_explicit_seed(self):
        self.assertEqual(tzdb_dataset(SOURCE), tzdb_dataset(SOURCE))
        self.assertNotEqual(tzdb_dataset(SOURCE).digest, tzdb_dataset(SOURCE, split_seed=963).digest)

    def test_bad_seeds_and_code_ref_rejected(self):
        for args in (("", 369, 369), ("m8", True, 369), ("m8", 369, -1)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                ResearchProtocol(*args)


class TestResearchBundle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.protocol = ResearchProtocol("m8-test@1")
        cls.bundle = run_research_validation(cls.protocol, SOURCE)
        cls.manifest = json.loads(cls.bundle.manifest)
        cls.payloads = {a.name: json.loads(a.canonical_json) for a in cls.bundle.artifacts}

    def test_every_artifact_replays_exactly(self):
        self.assertEqual(tuple(a.name for a in self.bundle.artifacts), ARTIFACTS)
        self.assertTrue(self.manifest["all_replays_match"])
        self.assertEqual(set(self.manifest["replay_matches"]), set(ARTIFACTS))
        self.assertEqual(self.manifest["artifact_digests"], self.manifest["replay_digests"])

    def test_external_candidate_frozen_and_direct_baseline_preserved(self):
        r = self.payloads["m3-tzdb.json"]
        self.assertEqual(r["selected_candidate"], FROZEN_CANDIDATE)
        self.assertEqual({a["arm_id"] for a in r["plan"]["arms"]},
                         {FROZEN_CANDIDATE, "direct-canonicalization", "static-cube"})
        self.assertEqual(r["metrics"]["test"][FROZEN_CANDIDATE]["accuracy"], 1.0)
        self.assertEqual(r["metrics"]["test"]["direct-canonicalization"]["accuracy"], 1.0)
        self.assertEqual(r["comparisons"]["direct-canonicalization"]["cost_ratio"], 3.0)
        self.assertEqual(r["comparisons"]["direct-canonicalization"]["lower_95"], 0.0)
        self.assertEqual(r["gate"], "not_eligible")

    def test_external_test_pairing_and_budget(self):
        r = self.payloads["m3-tzdb.json"]
        self.assertEqual(r["actual_calls"], r["plan"]["planned_calls"])
        self.assertEqual(r["metrics"]["test"][FROZEN_CANDIDATE]["groups"], 62)
        self.assertEqual(r["metrics"]["test"][FROZEN_CANDIDATE]["trials"], 248)
        test_trials = [t for t in r["trials"] if t["split"] == "test"]
        arms = {name: {(t["task_id"], t["repeat"], t["seed"]) for t in test_trials
                       if t["arm_id"] == name} for name in r["metrics"]["test"]}
        self.assertTrue(all(v == arms[FROZEN_CANDIDATE] for v in arms.values()))

    def test_m6_observation_not_promoted_and_metrics_retained(self):
        m6 = self.manifest["experiments"]["m6-target.json"]
        self.assertEqual(m6["gate"], "research_transfer_observed")
        self.assertEqual(m6["metrics"]["target_before"]["accuracy"], 0.0)
        self.assertEqual(m6["metrics"]["target_after"]["accuracy"], 1.0)
        self.assertEqual(m6["metrics"]["direct_access"]["accuracy"], 1.0)
        self.assertFalse(self.manifest["independent_review_completed"])
        self.assertFalse(self.manifest["architecture_superiority_established"])
        self.assertFalse(self.manifest["execution_approved"])

    def test_preserve_negative_outcomes_and_no_live_calls(self):
        for name in ("m3-fixture.json", "m3-tzdb.json", "m4-plasticity.json",
                     "m5-deterministic-provider.json", "m7-assembly.json"):
            with self.subTest(name=name):
                self.assertEqual(self.manifest["experiments"][name]["gate"], "not_eligible")
        self.assertFalse(self.payloads["m5-deterministic-provider.json"]["live_provider"])
        self.assertEqual(self.manifest["live_llm_calls"], 0)
        self.assertEqual(self.manifest["promotion"], "not_authorized")

    def test_manifest_binds_protocol_and_sources(self):
        self.assertEqual(self.manifest["protocol"]["source_sha256"], SOURCE_SHA256)
        self.assertEqual(self.manifest["protocol"]["code_ref"], self.protocol.code_ref)
        self.assertEqual(self.manifest["external_corpus"]["groups"],
                         {"development": 188, "validation": 62, "test": 62})

    def test_experiment_cost_units_not_pooled(self):
        ex = self.manifest["experiments"]
        self.assertNotEqual(ex["m3-tzdb.json"]["cost_unit"], ex["m7-assembly.json"]["cost_unit"])
        self.assertNotIn("aggregate_accuracy", self.manifest)
        self.assertNotIn("aggregate_work", self.manifest)

    def test_exclusive_write_and_fresh_recomputation(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "bundle"
            self.bundle.write(directory)
            with self.assertRaises(FileExistsError):
                self.bundle.write(directory)
            r = verify_research_bundle(directory, self.bundle.digest, protocol=self.protocol, source=SOURCE)
            self.assertTrue(r["integrity_verified"])
            self.assertTrue(r["exact_replay_verified"])
            self.assertFalse(r["independent_review_completed"])

    def test_reject_modified_artifact(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "bundle"
            self.bundle.write(directory)
            name = ARTIFACTS[0]
            modified = json.loads((directory / name).read_text())
            modified["gate"] = "fraudulent_gate"
            (directory / name).write_text(_canonical(modified))
            with self.assertRaises(ValueError):
                verify_research_bundle(directory, self.bundle.digest, protocol=self.protocol, source=SOURCE)

    def test_reject_wrong_manifest_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "bundle"
            self.bundle.write(directory)
            with self.assertRaises(ValueError):
                verify_research_bundle(directory, "0" * 64, protocol=self.protocol, source=SOURCE)

    def test_reject_missing_and_extra_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "bundle"
            self.bundle.write(directory)
            extra = directory / "unexpected.json"
            extra.write_text("{}")
            with self.assertRaises(ValueError):
                verify_research_bundle(directory, self.bundle.digest, protocol=self.protocol, source=SOURCE)
            extra.unlink()
            (directory / ARTIFACTS[0]).unlink()
            with self.assertRaises(ValueError):
                verify_research_bundle(directory, self.bundle.digest, protocol=self.protocol, source=SOURCE)

    def test_reject_symlink_artifact(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "bundle"
            self.bundle.write(directory)
            path = directory / ARTIFACTS[0]
            other = Path(tmp) / "evidence.json"
            path.rename(other)
            path.symlink_to(other)
            with self.assertRaises(ValueError):
                verify_research_bundle(directory, self.bundle.digest, protocol=self.protocol, source=SOURCE)

    def test_self_consistent_forged_manifest_does_not_pass_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "bundle"
            self.bundle.write(directory)
            m = json.loads(self.bundle.manifest)
            m["experiments"]["m3-tzdb.json"]["gate"] = "fabricated"
            text = _canonical(m)
            (directory / MANIFEST).write_text(text)
            r = verify_research_bundle(directory, sha256(text.encode()).hexdigest(),
                                        protocol=self.protocol, source=SOURCE)
            self.assertTrue(r["integrity_verified"])
            self.assertFalse(r["exact_replay_verified"])

    def test_different_execution_protocol_does_not_pass_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "bundle"
            self.bundle.write(directory)
            r = verify_research_bundle(directory, self.bundle.digest,
                                        protocol=replace(self.protocol, code_ref="different"), source=SOURCE)
            self.assertFalse(r["exact_replay_verified"])

    def test_mismatched_execution_recorded_not_hidden(self):
        altered = list(self.bundle.artifacts)
        original = json.loads(altered[0].canonical_json)
        original["gate"] = "changed"
        altered[0] = ResearchArtifact(altered[0].name, _canonical(original))
        with patch("pwagig0.cognition.research_validation._run_once",
                   side_effect=(self.bundle.artifacts, tuple(altered))):
            bundle = run_research_validation(self.protocol, SOURCE)
        result = json.loads(bundle.manifest)
        self.assertFalse(result["all_replays_match"])
        self.assertFalse(result["replay_matches"][ARTIFACTS[0]])
        self.assertNotEqual(result["artifact_digests"][ARTIFACTS[0]],
                            result["replay_digests"][ARTIFACTS[0]])

    def test_noncanonical_reordered_and_authority_artifacts_rejected(self):
        with self.assertRaises(ValueError):
            ResearchArtifact(ARTIFACTS[0], '{ "a": 1 }')
        with self.assertRaises(ValueError):
            ResearchArtifact("other.json", "{}")
        with self.assertRaises(ValueError):
            ResearchBundle(self.bundle.manifest, tuple(reversed(self.bundle.artifacts)))
        manifest = json.loads(self.bundle.manifest)
        manifest["execution_approved"] = True
        with self.assertRaises(ValueError):
            ResearchBundle(_canonical(manifest), self.bundle.artifacts)


if __name__ == "__main__":
    unittest.main()
