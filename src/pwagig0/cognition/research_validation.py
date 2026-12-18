"""M8: offline benchmark replay and externally sourced text tasks.

Research only: never calls a live provider, executes untrusted callbacks,
modifies existing configurations, or grants runtime authority.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path
import platform
import re

from . import assembly_evaluation, evaluation_fixture, inheritance_fixture, llm_fixture, plasticity_fixture
from .assemblies import AssemblyLimits
from .configuration import _canonical, _digest, _id
from .evaluation import EvaluationDataset, EvaluationPolicy, EvaluationTask, EvidenceDrivenEvaluator
from .inheritance import CognitiveInheritance, InheritancePolicy, PortableResearchCapability, discover_source, freeze_source
from .llm_integration import AugmentedLLMEvaluator, ProviderBudget
from .plasticity import CognitivePlasticity
from .rotor_dynamics import _seed
from ..providers import DeterministicTextProvider

SCHEMA = "tcna-m8-research-bundle@1"
SOURCE_REF = "7e1145bfdb9630c127841dc8ce808a937a300938"
SOURCE_URL = f"https://github.com/eggert/tz/blob/{SOURCE_REF}/zone1970.tab"
SOURCE_SHA256 = "57194e43b001b8f832987b21b82953d997aeeaebeb53a8520140bc12d7d8cfcc"
SOURCE_BLOB = "36535bdf5cfbdedfc70b4d7899de7351b8eb5070"
FROZEN_CANDIDATE = "rotor-planning-rag-reflection"
MANIFEST = "manifest.json"
ARTIFACTS = (
    "m3-fixture.json", "m3-tzdb.json", "m4-plasticity.json",
    "m5-deterministic-provider.json", "m6-source.json", "m6-portable.json",
    "m6-target.json", "m7-assembly.json",
)
MAX_ARTIFACT_BYTES = 16 * 1024 * 1024


def _sha(data: bytes) -> str:
    return sha256(data).hexdigest()


def tzdb_dataset(source: bytes, *, split_seed: int = 369) -> EvaluationDataset:
    """Canonicalization tasks derived from pinned, public-domain tzdb records.

    Two corruption patterns per timezone; labels derive from the source
    identifier and country-code field, not from running a benchmark arm.
    The inputs are real source records, the tasks and labels are derived.
    """
    _seed(split_seed)
    if type(source) is not bytes or _sha(source) != SOURCE_SHA256:
        raise ValueError("Pinned tzdb source digest mismatch")
    rows = []
    zones = set()
    for line in source.decode("utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        fields = line.split("\t")
        if len(fields) not in (3, 4):
            raise ValueError("Invalid tzdb table row")
        country, _, zone = fields[:3]
        if (not re.fullmatch(r"[A-Z]{2}(?:,[A-Z]{2})*", country)
                or not re.fullmatch(r"[A-Za-z0-9_+/-]+", zone)
                or "/" not in zone or zone.lower() in zones):
            raise ValueError("Invalid or duplicate timezone record")
        zones.add(zone.lower())
        group = "tz:" + zone.lower()
        # Source values are ASCII. Reference answers use the source fields
        # directly rather than invoking the candidate or conventional adapter.
        expected = tuple(sorted((country.lower(), zone.lower())))
        rows.extend((
            EvaluationTask(group + ":a", group,
                           (" " + zone.upper() + " ", zone.lower(), country), expected),
            EvaluationTask(group + ":b", group,
                           (country.lower(), "", zone, " " + country + " ", zone.upper()), expected),
        ))
    if len(zones) != 312:
        raise ValueError("Unexpected pinned source record count")
    return EvaluationDataset.grouped(tuple(rows), seed=split_seed)


@dataclass(frozen=True)
class ResearchProtocol:
    """Immutable experiment design; no data-dependent parameter selection."""
    code_ref: str
    seed: int = 369
    split_seed: int = 369

    def __post_init__(self) -> None:
        _id(self.code_ref)
        _seed(self.seed)
        _seed(self.split_seed)

    def payload(self) -> dict:
        return {
            **asdict(self), "evaluation_policy": asdict(EvaluationPolicy(seed=self.seed)),
            "external_split_seed": self.split_seed, "external_candidate": FROZEN_CANDIDATE,
            "replays": 2, "source_url": SOURCE_URL, "source_blob": SOURCE_BLOB,
            "source_sha256": SOURCE_SHA256, "source_license": "public domain",
            "source_tasks": "derived canonicalization; no external answer-key authorship",
            "provider": "deterministic local provider only",
            "comparison_policy": "preserve each original gate and cost unit; no cross-task pooling",
        }


@dataclass(frozen=True)
class ResearchArtifact:
    name: str
    canonical_json: str

    def __post_init__(self) -> None:
        if self.name not in ARTIFACTS or type(self.canonical_json) is not str:
            raise ValueError("Unknown evidence artifact")
        data = self.canonical_json.encode("utf-8")
        if len(data) > MAX_ARTIFACT_BYTES:
            raise ValueError("Evidence artifact exceeds bound")
        obj = json.loads(self.canonical_json)
        if type(obj) is not dict or _canonical(obj) != self.canonical_json:
            raise ValueError("Expected canonical JSON object")

    @property
    def digest(self) -> str:
        return _sha(self.canonical_json.encode("utf-8"))


@dataclass(frozen=True)
class ResearchBundle:
    manifest: str
    artifacts: tuple[ResearchArtifact, ...]

    def __post_init__(self) -> None:
        p = json.loads(self.manifest)
        if (type(p) is not dict or _canonical(p) != self.manifest or p.get("schema") != SCHEMA
                or type(self.artifacts) is not tuple
                or any(type(a) is not ResearchArtifact for a in self.artifacts)
                or tuple(a.name for a in self.artifacts) != ARTIFACTS
                or p.get("artifact_digests") != {a.name: a.digest for a in self.artifacts}
                or p.get("execution_approved") is not False
                or p.get("independent_review_completed") is not False):
            raise ValueError("Inconsistent research bundle")

    @property
    def digest(self) -> str:
        return _sha(self.manifest.encode("utf-8"))

    def write(self, directory: Path) -> None:
        """Exclusive output: never overwrite existing evidence."""
        directory.mkdir(parents=True, exist_ok=False)
        for artifact in self.artifacts:
            with (directory / artifact.name).open("x", encoding="utf-8", newline="") as out:
                out.write(artifact.canonical_json)
        with (directory / MANIFEST).open("x", encoding="utf-8", newline="") as out:
            out.write(self.manifest)


def _run_once(protocol: ResearchProtocol, source: bytes) -> tuple[ResearchArtifact, ...]:
    """Run all fixed M3–M7 experiments using their existing public APIs."""
    p = EvaluationPolicy(seed=protocol.seed)
    ref = protocol.code_ref
    ext = tzdb_dataset(source, split_seed=protocol.split_seed)
    arms = evaluation_fixture.fixture_arms(p.seed)
    fixed = tuple(a for a in arms if a.kind != "candidate" or a.arm_id == FROZEN_CANDIDATE)
    if len(fixed) != 3 or sum(a.kind == "candidate" for a in fixed) != 1:
        raise ValueError("Frozen M3 candidate missing")
    m3 = EvidenceDrivenEvaluator.evaluate(
        evaluation_fixture.fixture_dataset(p.seed), arms, p, evaluation_fixture.canonicalization_adapter,
        adapter_id="canonicalization-fixture@1", code_ref=ref)
    m3_ext = EvidenceDrivenEvaluator.evaluate(
        ext, fixed, p, evaluation_fixture.canonicalization_adapter,
        adapter_id="tzdb-derived-canonicalization@1", code_ref=ref)
    config = plasticity_fixture.fixture_source()
    m4 = CognitivePlasticity.evaluate(
        config, plasticity_fixture.fixture_dataset(p.seed), plasticity_fixture.fixture_policy(p.seed),
        plasticity_fixture.transport_adapter, expected_digest=config.digest,
        adapter_id="identity-transport-fixture@1", code_ref=ref).report
    incumbent, proposal = llm_fixture.fixture_workflows(p.seed)
    m5 = AugmentedLLMEvaluator.evaluate(
        llm_fixture.fixture_dataset(p.seed), incumbent, proposal, DeterministicTextProvider(),
        ProviderBudget(), p, code_ref=ref)
    inheritance_policy = InheritancePolicy(p)
    discovery = discover_source(inheritance_fixture.fixture_source(), inheritance_policy,
                                capability_ref="active-record-selection@1", code_ref=ref)
    artifact = freeze_source(discovery, inheritance_fixture.fixture_review(discovery),
                             compatible_roles=("catalog-specialist",),
                             patterns=("planning", "tool_use", "reflection"))
    portable = PortableResearchCapability.from_json(artifact.to_json(), expected_digest=artifact.digest)
    target, host = inheritance_fixture.fixture_target(), inheritance_fixture.fixture_host()
    m6 = CognitiveInheritance.evaluate(
        portable, discovery.report, target, host,
        inheritance_fixture.fixture_approval(portable, target, host, inheritance_policy, code_ref=ref),
        inheritance_policy, code_ref=ref).report
    m7 = assembly_evaluation.evaluate_assemblies(
        assembly_evaluation.fixture_dataset(p.seed), p, AssemblyLimits(), code_ref=ref)
    reports = (m3, m3_ext, m4, m5, discovery.report, portable, m6, m7)
    return tuple(ResearchArtifact(name, r.to_json()) for name, r in zip(ARTIFACTS, reports, strict=True))


def _summary(artifact: ResearchArtifact) -> dict:
    obj = json.loads(artifact.canonical_json)
    if artifact.name == "m6-portable.json":
        return {"role": "portable data-only artifact", "sha256": artifact.digest}
    if artifact.name == "m7-assembly.json":
        metrics = obj["summaries"]["test"]
        gate = "review_eligible" if obj["eligible_for_review"] else "not_eligible"
        reasons = obj["reasons"]
    else:
        partition = {"m6-source.json": "source_validation", "m6-target.json": "target"}.get(
            artifact.name, "test")
        metrics = obj["metrics"] if artifact.name == "m6-target.json" else obj["metrics"][partition]
        gate, reasons = obj["gate"], obj["gate_reasons"]
    return {
        "gate": gate, "gate_reasons": reasons, "comparisons": obj.get("comparisons", {}),
        "partition": {"m6-source.json": "source_validation", "m6-target.json": "target"}.get(artifact.name, "test"),
        "metrics": {arm: {k: m[k] for k in ("groups", "tasks", "trials", "accuracy", "reliability",
                                            "failures", "mean_work_units") if k in m}
                    for arm, m in metrics.items()},
        "cost_unit": {
            "m3-fixture.json": "field inspections", "m3-tzdb.json": "field inspections",
            "m4-plasticity.json": "fixture transport work units",
            "m5-deterministic-provider.json": "deterministic reported input/output byte units",
            "m6-source.json": "primitive field visits", "m6-target.json": "primitive field visits",
            "m7-assembly.json": "modeled primitive and coordination units",
        }[artifact.name],
    }


def run_research_validation(protocol: ResearchProtocol, source: bytes) -> ResearchBundle:
    """Repeat every experiment, retain exact first-pass evidence and mismatch status.

    Benchmark reports from prior milestones are never rewritten. Replay of
    deterministic fixtures within one environment is not external replication.
    """
    if type(protocol) is not ResearchProtocol:
        raise ValueError("Explicit research protocol required")
    dataset = tzdb_dataset(source, split_seed=protocol.split_seed)
    first, second = _run_once(protocol, source), _run_once(protocol, source)
    matched = {a.name: a.digest == b.digest for a, b in zip(first, second, strict=True)}
    manifest = _canonical({
        "schema": SCHEMA, "protocol": protocol.payload(),
        "environment": {"python": platform.python_version(),
                        "implementation": platform.python_implementation()},
        "external_corpus": {"dataset_digest": dataset.digest, "tasks": 624,
                            "groups": {s: len({t.group for t in getattr(dataset, s)})
                                       for s in ("development", "validation", "test")}},
        "artifact_digests": {a.name: a.digest for a in first},
        "replay_digests": {a.name: a.digest for a in second},
        "replay_matches": matched, "all_replays_match": all(matched.values()),
        "experiments": {a.name: _summary(a) for a in first},
        "independent_review_completed": False,
        "external_input_provenance": "pinned upstream tzdb source; derived tasks",
        "independent_replication": "not performed",
        "execution_approved": False, "architecture_superiority_established": False,
        "live_llm_calls": 0, "promotion": "not_authorized",
    })
    return ResearchBundle(manifest, first)


def _read_bounded(path: Path) -> str:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_ARTIFACT_BYTES:
        raise ValueError("Missing or oversized evidence file")
    with path.open("rb") as file:
        data = file.read(MAX_ARTIFACT_BYTES + 1)
    if len(data) > MAX_ARTIFACT_BYTES:
        raise ValueError("Oversized evidence file")
    return data.decode("utf-8")


def verify_research_bundle(directory: Path, expected_digest: str, *,
                           protocol: ResearchProtocol, source: bytes) -> dict:
    """Verify exact persisted evidence, then recompute every experiment.

    The expected manifest digest must be obtained independently by the
    verifier. No signature, reviewer identity, or provenance authentication
    follows from a hash alone.
    """
    _digest(expected_digest)
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("Expected evidence directory")
    if {p.name for p in directory.iterdir()} != set(ARTIFACTS) | {MANIFEST}:
        raise ValueError("Evidence directory has missing or unexpected entries")
    manifest = _read_bounded(directory / MANIFEST)
    if _sha(manifest.encode("utf-8")) != expected_digest:
        raise ValueError("Manifest digest mismatch")
    bundle = ResearchBundle(manifest, tuple(ResearchArtifact(name, _read_bounded(directory / name))
                                            for name in ARTIFACTS))
    replay = run_research_validation(protocol, source)
    return {"manifest_digest": bundle.digest, "integrity_verified": True,
            "exact_replay_verified": replay == bundle and json.loads(replay.manifest)["all_replays_match"],
            "recomputed_manifest_digest": replay.digest,
            "independent_review_completed": False, "execution_approved": False}
