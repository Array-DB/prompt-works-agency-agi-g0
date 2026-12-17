"""Read-only adapters for actual PromptWorks Agency and AGI-G0 artifact shapes.

These normalize JSON reports from the two upstream repositories. No tool,
permission, agent, or code execution is imported from untrusted artifacts.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json
import zipfile

from .evidence import digest
from .patterns import PatternEngine


@dataclass(frozen=True)
class UpstreamReport:
    origin: str
    identity: str
    kind: str
    status: str
    summary: dict
    fingerprint: str
    approved: bool = False


def ingest_agency_cube(report: dict) -> UpstreamReport:
    """Normalize ground-zerro/cube.mjs executeCube() report (nine named cells)."""
    if report.get("status") != "completed" or report.get("automaticPromotion") is not False:
        raise ValueError("Only completed, non-promoted Agency Cube reports are accepted")
    cells = report.get("cells")
    if not isinstance(cells, dict) or set(cells) != {
        f"{stage}/{lane}" for stage in ("input", "process", "output")
        for lane in ("tools", "agents", "pipelines")
    }:
        raise ValueError("Invalid upstream nine-cell Cube contract")
    if any(cells[f"output/{lane}"].get("status") != "accepted"
           for lane in ("tools", "agents", "pipelines")):
        raise ValueError("Unaccepted output cell")
    if not str(report.get("objective", "")).strip() or not str(report.get("id", "")).strip():
        raise ValueError("Missing Cube identity/objective")
    return UpstreamReport("prompt-works-agency", str(report["id"]), "construct-cube", "candidate",
                          {"objective": report["objective"], "lanes": ["tools", "agents", "pipelines"],
                           "validated_cells": 9, "requires_independent_evaluation": True},
                          digest(report))


def ingest_agency_rotor(report: dict) -> UpstreamReport:
    """Normalize ground-zerro/rotor.mjs runRotor() reports; fixed fixtures are not independent."""
    if report.get("automaticPromotion") is True or not isinstance(report.get("evidence"), dict):
        raise ValueError("Invalid Rotor experiment")
    evidence = report["evidence"]
    for key in ("exact", "folded", "combined"):
        item = evidence.get(key)
        if not isinstance(item, dict) or type(item.get("total")) is not int or type(item.get("passed")) is not int:
            raise ValueError("Invalid Rotor metric")
        if not 0 <= item["passed"] <= item["total"] or item["total"] < 1:
            raise ValueError("Invalid Rotor count")
    total = evidence["combined"]["total"]
    if any(evidence[key]["total"] != total for key in ("exact", "folded")):
        raise ValueError("Rotor metrics use different denominators")
    gain = (evidence["combined"]["passed"] - max(evidence["exact"]["passed"],
             evidence["folded"]["passed"])) / total
    if not str(report.get("id", "")).strip():
        raise ValueError("Missing Rotor identity")
    return UpstreamReport("prompt-works-agency", str(report["id"]), "effecto-rotor", "candidate" if gain>0 else "rejected",
                          {"gain": gain, "sample_size": total, "independent": False,
                           "lineage": report.get("lineage", []),
                           "requires_independent_evaluation": True}, digest(report))


def inspect_agi_g0_module(path: str | Path) -> UpstreamReport:
    """Read AGI-G0's portable cognitive module (reference data only, no execution)."""
    required = {"04-structured-ir.json", "06-extracted-patterns.json", "07-cross-domain-map.json",
                "09-cognitive-module.json"}
    with zipfile.ZipFile(path) as archive:
        names = set(archive.namelist())
        if not required.issubset(names):
            raise ValueError("Missing AGI-G0 cognitive module artifacts")
        if len(names) != len(archive.namelist()):
            raise ValueError("Duplicate archive members")
        if any(archive.getinfo(name).file_size > 1_000_000 for name in names):
            raise ValueError("Oversized AGI-G0 artifact")
        manifest = json.loads(archive.read("09-cognitive-module.json"))
        ir = json.loads(archive.read("04-structured-ir.json"))
        patterns = json.loads(archive.read("06-extracted-patterns.json"))
        mapping = json.loads(archive.read("07-cross-domain-map.json"))
    module_id = str(manifest.get("module_id", ""))
    if not module_id or not isinstance(ir.get("operations"), list):
        raise ValueError("Malformed AGI-G0 cognitive module")
    route = patterns.get("patterns", manifest.get("patterns", []))
    PatternEngine().compose(route)  # 3/6/9 and 24 canonical IDs mandatory
    return UpstreamReport("AGI-G0-By-PromptWorks", module_id, "cognitive-module", "candidate",
                          {"operations": len(ir["operations"]), "patterns": list(route),
                           "declared_domains": sorted(mapping), "provenance_claimed": bool(manifest.get("provenance")),
                           "execution_authorized": False,
                           "requires_independent_evaluation": True},
                          digest({"manifest": manifest, "ir": ir, "patterns": patterns, "mapping": mapping}))
