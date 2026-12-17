"""Offline, deterministic end-to-end capability transfer demo (illustrative fixtures)."""
from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any
import json

from .geometry import ConstructCube, execute_cube
from .rotor import Case, EffectoMotor, contextual, measure
from .evidence import EvidenceLedger
from .capabilities import (CapabilityPackage, CapabilityRegistry, import_package,
                           transfer_capability)
from .compiler import CognitiveCompiler, construct_capability
from .patterns import PatternEngine
from .graph import CapabilityGraph, Node, Edge


DEVELOPMENT = (
    Case("café", "cafe", "strict", False),
    Case("résumé", "resume", "loose", True),
    Case(" A ", "a", "strict", True),
    Case("cat", "dog", "loose", False),
    Case("naïve", "naive", "loose", True),
    Case("blue", "green", "strict", False),
)
VALIDATION = (
    Case("Åse", "Ase", "strict", False),
    Case("Zürich", "Zurich", "loose", True),
    Case(" É ", "e", "strict", False),
    Case("unit", "UNIT", "strict", True),
    Case("one", "two", "loose", False),
    Case("façade", "facade", "loose", True),
)
TRANSFER_FIXTURES = (
    Case("Málaga", "Malaga", "loose", True),
    Case("Ørn", "Orn", "strict", False),
    Case(" H ", "h", "strict", True),
    Case("Köln", "Koln", "loose", True),
    Case("mon", "tue", "strict", False),
    Case("touché", "touche", "strict", False),
)
DEMO_ROUTE = ("planning", "tool_use", "critic_reviewer", "reflection", "self_assemble", "effecto_motor")


def _pattern_host() -> dict:
    """Concrete, deterministic local handlers for the demo's six-pattern route."""
    operations = {op for pattern_id in DEMO_ROUTE for op in PatternEngine().strategies[pattern_id]}
    def run(op: str):
        def handler(state: dict, pattern_id: str) -> dict:
            if not isinstance(state.get("objective"), str):
                raise ValueError("No objective supplied")
            # This is an auditable orchestration trace, not an LLM inference.
            if op in {"verify", "check", "test", "challenge"}:
                return {"operation": op, "pattern": pattern_id, "valid": state.get("fixtures_passed") is True}
            if op in {"authorize", "constrain"}:
                return {"operation": op, "pattern": pattern_id,
                        "required_tool_granted": "text-normalizer" in state.get("grants", ())}
            return {"operation": op, "pattern": pattern_id, "objective": state["objective"]}
        return handler
    return {op: run(op) for op in operations}


def demo_transfer(workspace: str | Path) -> dict[str, Any]:
    """Build, benchmark, compile, register and transfer one verifiable toy capability."""
    workspace = Path(workspace)
    source_ledger = EvidenceLedger(workspace / "source-evidence.jsonl")
    target_ledger = EvidenceLedger(workspace / "target-evidence.jsonl")
    source = CapabilityRegistry(workspace / "source-registry")
    target = CapabilityRegistry(workspace / "target-registry")
    cube = ConstructCube()
    experiment = EffectoMotor().evaluate(DEVELOPMENT, VALIDATION)
    if experiment.status != "candidate":
        raise RuntimeError("Synthetic demonstration failed to improve on baseline")
    ref = experiment.candidate
    dev = source_ledger.append(capability_ref=ref, kind="development", dataset_id="dev-text-v1",
                               source="fixture-author-a", reviewer="local-reviewer-a",
                               outcome="candidate", metrics=measure(DEVELOPMENT, contextual),
                               metadata={"synthetic": True})
    val = source_ledger.append(capability_ref=ref, kind="validation", dataset_id="heldout-text-v1",
                               source="fixture-author-b", reviewer="local-reviewer-b",
                               outcome="passed", metrics={**measure(VALIDATION, contextual), "gain": experiment.gain},
                               metadata={"synthetic": True, "independence_verified": False})
    package = CapabilityPackage(ref=ref, description="Context-sensitive Unicode text equivalence",
        operations=({"id": "normalize", "action": "contextual"},
                    {"id": "validate", "action": "compare", "depends_on": ["normalize"]}),
        patterns=DEMO_ROUTE, parent_refs=experiment.lineage, required_tools=("text-normalizer",),
        skills=("text-equivalence@1",), compatible_roles=("research-specialist", "verification-specialist"),
        evidence_refs=(dev.id, val.id), source_domain="source-text", status="reviewed")
    # Validate that all three Construct Cube lanes execute and accept explicit contracts.
    cube_result = execute_cube("Transfer context-aware normalization",
        {"tools": ["text-normalizer"], "agents": ["research-specialist"],
         "pipelines": list(DEMO_ROUTE)},
        {"tools": lambda v, _: {"tools": v, "authorized": True},
         "agents": lambda v, _: {"agents": v, "compatible": True},
         "pipelines": lambda v, _: {"route": PatternEngine().compose(v), "valid": True}},
        {"tools": lambda v: v["authorized"], "agents": lambda v: v["compatible"],
         "pipelines": lambda v: v["valid"]})
    if not cube_result.completed:
        raise RuntimeError("Construct Cube rejected composition")
    # Pattern engine runs real host handlers, not fabricated model results.
    route = PatternEngine().execute(DEMO_ROUTE,
        {"objective": "Validate text equivalence", "grants": ("text-normalizer",),
         "fixtures_passed": measure(VALIDATION, contextual)["accuracy"] == 1.0},
        _pattern_host(),
        lambda _pattern, outputs: all(isinstance(out, dict) and out.get("valid", True)
                                      and out.get("required_tool_granted", True) for out in outputs))
    if not route.completed or route.executed_operations != 36:
        raise RuntimeError("Pattern route rejected")
    compiled = CognitiveCompiler().compile(objective="Transfer context-aware normalization",
        inputs={"case_format": "a,b,context"}, constraints={"required_tools": ["text-normalizer"]},
        operations=list(package.operations), patterns=package.patterns,
        evidence_refs=package.evidence_refs, outputs=[{"validation_accuracy": measure(VALIDATION, contextual)["accuracy"]}],
        verification={"passed": True, "source": "synthetic-heldout-fixtures"},
        provenance={"origin": "offline illustrative experiment", "lineage": list(package.parent_refs)})
    build = construct_capability(package=package, compiled=compiled, ledger=source_ledger,
        development_id=dev.id, validation_id=val.id, registry=source,
        output_directory=workspace / "packages", host_reviewed_by="local-demo-host")
    imported = import_package(build["portable_package"])
    if imported.content_hash != package.content_hash:
        raise RuntimeError("Portable manifest not reproducible")
    target_metrics = measure(TRANSFER_FIXTURES, contextual)
    if target_metrics["accuracy"] != 1.0:
        raise RuntimeError("Target-domain fixture failed")
    target_evidence = target_ledger.append(capability_ref=ref, kind="transfer-validation",
        dataset_id="target-document-v1", source="independent-demo-fixture-c",
        reviewer="local-reviewer-c", outcome="passed", metrics=target_metrics,
        metadata={"domain": "document-indexing", "synthetic": True, "independence_verified": False})
    transfer = transfer_capability(package=imported, target_registry=target, source_ledger=source_ledger,
        target_ledger=target_ledger, development_evidence=dev.id, validation_evidence=val.id,
        target_evidence_id=target_evidence.id, target_domain="document-indexing",
        target_role="research-specialist", granted_tools=("text-normalizer",),
        approved_by="local-demo-host", target_run_completed=True)
    graph = CapabilityGraph(workspace / "capability-graph.json")
    for node in (
        Node(ref, "capability", "Original normalization", {"domain": "source-text"}),
        Node(transfer.target_ref, "capability", "Transferred normalization", {"domain": "document-indexing"}),
        Node(dev.id, "evidence", "Development fixtures", {"source": "synthetic"}),
        Node(val.id, "evidence", "Held-out fixtures", {"source": "synthetic"}),
        Node(target_evidence.id, "evidence", "Target fixture", {"source": "synthetic"}),
        Node("text-normalizer", "tool", "Normalizing tool", {}),
        Node("research-specialist", "agent", "Research specialist", {}),
        Node("pipeline-six", "pipeline", "Six-pattern verified route", {"patterns": list(DEMO_ROUTE)}),
    ):
        graph.add_node(node)
    graph.add_edge(Edge(transfer.target_ref, ref, "derived_from"))
    graph.add_edge(Edge(ref, val.id, "verifies", (val.id,)))
    graph.add_edge(Edge(transfer.target_ref, target_evidence.id, "transfer_tested_in", (target_evidence.id,)))
    graph.add_edge(Edge(transfer.target_ref, "text-normalizer", "requires_grant"))
    graph.add_edge(Edge(transfer.target_ref, "research-specialist", "assigned_to"))
    graph.add_edge(Edge(transfer.target_ref, "pipeline-six", "uses"))
    graph.save()
    return {"status": "illustrative-transfer-validated", "synthetic_evidence": True,
            "not_independent_real_world_validation": True, "cube": cube.inspect()["shape"],
            "rotor_phases": list(experiment.phases), "effecto_pairs": 3,
            "pattern_count": len(PatternEngine().strategies), "route_length": len(DEMO_ROUTE),
            "pattern_operations_executed": route.executed_operations,
            "original_capability": package.ref, "transferred_capability": transfer.target_ref,
            "baseline_accuracy": {k: v["accuracy"] for k,v in experiment.baselines.items()},
            "candidate_accuracy": experiment.candidate_metrics["accuracy"],
            "heldout_gain": experiment.gain, "target_accuracy": target_metrics["accuracy"],
            "explicit_approval": transfer.authorized_by,
            "source_registry": source.list(), "target_registry": target.list(),
            "graph_nodes": len(graph.nodes), "graph_edges": len(graph.edges),
            "compiled_passes": len(compiled.pass_report), "factory_stages": len(build["stages"]),
            "module_archive": build["archive"], "capability_archive": build["portable_package"]}
