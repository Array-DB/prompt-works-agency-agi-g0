"""Nine-pass cognitive IR compiler and guarded capability module factory.

The compiler captures observable operations and declared evidence, not private
model deliberation. A compiled artifact is a candidate until external tests pass.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import json
import zipfile

from .evidence import digest, EvidenceLedger, check_evidence_gate
from .patterns import PatternEngine
from .capabilities import CapabilityPackage, CapabilityRegistry, export_package

PASSES = ("normalize", "parse", "analyze_dependencies", "detect_patterns", "construct_cir",
          "optimize", "generate_procedures", "verify", "package")
IR_FIELDS = ("intent", "inputs", "constraints", "operations", "dependencies",
             "evidence", "outputs", "verification", "provenance")
FACTORY_STAGES = ("inspect", "extract", "design", "construct", "test",
                  "benchmark", "verify", "register", "activate")
CUBE_INTERFACES = ("input", "process", "output", "verify", "learn", "report")
assert len(PASSES) == len(IR_FIELDS) == len(FACTORY_STAGES) == 9


@dataclass(frozen=True)
class CompileResult:
    ir: dict[str, Any]
    procedure: dict[str, Any]
    pass_report: tuple[dict, ...]


class CognitiveCompiler:
    """Compiles a recorded, visible execution trace into portable procedures."""

    def compile(self, *, objective: str, inputs: dict, constraints: dict,
                operations: list[dict], patterns: tuple[str, ...],
                evidence_refs: tuple[str, ...], outputs: list,
                verification: dict, provenance: dict) -> CompileResult:
        report = []
        if not isinstance(objective, str) or not objective.strip():
            raise ValueError("Missing objective")
        report.append({"pass": PASSES[0], "result": "accepted"})
        ids = [row.get("id") for row in operations]
        if not all(ids) or len(ids) != len(set(ids)):
            raise ValueError("Invalid or duplicated operation IDs")
        report.append({"pass": PASSES[1], "result": f"{len(ids)} operations"})
        dependencies = []
        position = {op_id: n for n, op_id in enumerate(ids)}
        for row in operations:
            for previous in row.get("depends_on", []):
                if previous not in position or position[previous] >= position[row["id"]]:
                    raise ValueError("Unknown, forward, or cyclic dependency")
                dependencies.append({"source": previous, "target": row["id"], "relation": "depends_on"})
        report.append({"pass": PASSES[2], "result": f"{len(dependencies)} dependencies"})
        route = PatternEngine().compose(patterns)
        report.append({"pass": PASSES[3], "result": f"{len(route)} patterns"})
        ir = {"intent": objective.strip(), "inputs": inputs, "constraints": constraints,
              "operations": list(operations), "dependencies": dependencies,
              "evidence": list(evidence_refs), "outputs": outputs,
              "verification": verification, "provenance": provenance}
        if tuple(ir) != IR_FIELDS:
            raise AssertionError("Invalid cognitive IR sections")
        report.append({"pass": PASSES[4], "result": "nine-section IR"})
        # Do not silently drop repeated steps: they may represent different effects.
        report.append({"pass": PASSES[5], "result": "operation identity preserved"})
        procedure = {"schema": "pwagig0.procedure.v1", "objective": objective,
                     "operations": operations, "dependencies": dependencies,
                     "patterns": list(route), "required_grants": constraints.get("required_tools", []),
                     "verification_required": True}
        report.append({"pass": PASSES[6], "result": "procedure generated"})
        if verification.get("passed") is not True or not evidence_refs:
            raise ValueError("Compilation requires explicit recorded evaluation evidence")
        report.append({"pass": PASSES[7], "result": "recorded verification reference checked"})
        report.append({"pass": PASSES[8], "result": digest(ir)})
        return CompileResult(ir, procedure, tuple(report))


def construct_capability(*, package: CapabilityPackage, compiled: CompileResult,
                         ledger: EvidenceLedger, development_id: str, validation_id: str,
                         registry: CapabilityRegistry, output_directory: Path,
                         host_reviewed_by: str) -> dict:
    """Perform nine factory stages. Never auto-activate agent tools or pipelines."""
    stages = []

    def stage(name: str, detail: str) -> None:
        stages.append({"stage": name, "detail": detail})

    package.validate()
    stage("inspect", f"source={package.ref}")
    stage("extract", f"{len(package.patterns)} patterns, {len(package.operations)} operations")
    stage("design", "immutable capability manifest")
    output_directory.mkdir(parents=True, exist_ok=True)
    stage("construct", "portable JSON data artifacts")
    stage("test", "validated nine-section CIR and strict pattern route")
    # This benchmark is a gate, NOT a score inferred from the number of files.
    validation = ledger.find(validation_id)
    gain = float(validation.metrics.get("gain", 0))
    stage("benchmark", f"held-out recorded gain={gain:.3f}")
    eligible = (check_evidence_gate(ledger, package.ref, development_id, validation_id)
                and gain > 0 and bool(host_reviewed_by.strip())
                and package.status == "reviewed")
    stage("verify", "passed" if eligible else "rejected")
    if not eligible:
        raise ValueError("Independent-looking source evidence and explicit host review required")
    registry.register(package)
    stage("register", "reviewed data package stored")
    # Activation means usable as registry metadata, not execution permission.
    stage("activate", "available for explicitly authorized composition; no tool grants")
    archive_path = output_directory / f"{package.ref}.agimodule"
    artifacts = {
        "01-manifest.json": {"manifest": {k: v for k, v in vars(package).items()}, "content_hash": package.content_hash},
        "02-cognitive-ir.json": compiled.ir,
        "03-compiled-procedure.json": compiled.procedure,
        "04-pattern-route.json": {"patterns": package.patterns, "count": len(package.patterns)},
        "05-lineage.json": {"predecessors": package.parent_refs},
        "06-evidence.json": {"records": package.evidence_refs, "development": development_id, "validation": validation_id},
        "07-neural-circuit.json": {"operations": [op["id"] for op in package.operations],
                                   "dependencies": compiled.ir["dependencies"]},
        "08-transfer-contract.json": {"source_domain": package.source_domain,
                                      "compatible_roles": package.compatible_roles,
                                      "required_tools": package.required_tools,
                                      "authorization": "explicit target-host grants required"},
        "09-factory-report.json": {"stages": stages, "compiler_passes": list(PASSES),
                                    "approved_by": host_reviewed_by},
    }
    with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, value in artifacts.items():
            archive.writestr(name, json.dumps(value, sort_keys=True, ensure_ascii=False))
    export_package(package, output_directory / f"{package.ref}.pwc")
    return {"archive": str(archive_path), "portable_package": str(output_directory / f"{package.ref}.pwc"),
            "stages": stages, "artifact_count": len(artifacts), "automatic_promotion": False}
