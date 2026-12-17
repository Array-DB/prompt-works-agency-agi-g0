"""Portable capability manifests, registry, strict transfer and explicit host grants."""
from __future__ import annotations

from dataclasses import dataclass, asdict, replace
from pathlib import Path
from typing import Any
import json
import os
import re
import tempfile
import zipfile

from .evidence import EvidenceLedger, check_evidence_gate, digest, canonical
from .patterns import PatternEngine

REF = re.compile(r"^[a-z][a-z0-9-]{0,79}@[1-9][0-9]{0,8}$")


@dataclass(frozen=True)
class CapabilityPackage:
    ref: str
    description: str
    operations: tuple[dict, ...]
    patterns: tuple[str, ...]
    parent_refs: tuple[str, ...]
    required_tools: tuple[str, ...]
    skills: tuple[str, ...]
    compatible_roles: tuple[str, ...]
    evidence_refs: tuple[str, ...]
    source_domain: str
    status: str = "candidate"
    schema: str = "pwagig0.capability.v1"

    def validate(self) -> None:
        if not REF.fullmatch(self.ref):
            raise ValueError("Invalid versioned capability reference")
        if self.status not in {"candidate", "reviewed", "transfer-validated"}:
            raise ValueError("Invalid capability maturity")
        if not self.description.strip() or not self.source_domain.strip():
            raise ValueError("Description and source domain are required")
        PatternEngine().compose(self.patterns)
        if len(set(self.parent_refs)) != len(self.parent_refs) or self.ref in self.parent_refs:
            raise ValueError("Invalid parent lineage")
        if any(not isinstance(op, dict) or not op.get("id") or not op.get("action") for op in self.operations):
            raise ValueError("Every operation requires an ID and executable action contract")
        if len({op["id"] for op in self.operations}) != len(self.operations):
            raise ValueError("Duplicate operation ID")
        if any(not REF.fullmatch(x) for x in self.parent_refs):
            raise ValueError("Invalid parent capability identity")
        if len(set(self.required_tools)) != len(self.required_tools):
            raise ValueError("Duplicate tool dependency")
        if any(not isinstance(t, str) or not t for t in self.required_tools):
            raise ValueError("Invalid tool dependency")

    @property
    def content_hash(self) -> str:
        return digest(asdict(self))


class CapabilityRegistry:
    """Stores immutable, content-checked capability versions; no runtime grants."""

    def __init__(self, directory: str | Path):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    def _path(self, ref: str) -> Path:
        if not REF.fullmatch(ref):
            raise ValueError("Invalid capability reference")
        return self.directory / f"{ref}.json"

    def register(self, package: CapabilityPackage) -> str:
        package.validate()
        target = self._path(package.ref)
        payload = {"manifest": asdict(package), "content_hash": package.content_hash}
        if target.exists():
            if json.loads(target.read_text(encoding="utf-8")).get("content_hash") != package.content_hash:
                raise ValueError("Cannot overwrite immutable capability version")
            return package.content_hash
        # Exclusive create avoids an existing version being silently overwritten.
        with target.open("x", encoding="utf-8") as file:
            json.dump(payload, file, sort_keys=True, indent=2)
        return package.content_hash

    def get(self, ref: str) -> CapabilityPackage:
        row = json.loads(self._path(ref).read_text(encoding="utf-8"))
        fields = row["manifest"]
        for key in ("operations", "patterns", "parent_refs", "required_tools", "skills", "compatible_roles", "evidence_refs"):
            fields[key] = tuple(fields[key])
        package = CapabilityPackage(**fields)
        package.validate()
        if package.content_hash != row["content_hash"]:
            raise ValueError("Registry content hash mismatch")
        return package

    def list(self) -> list[str]:
        return sorted(x.stem for x in self.directory.glob("*@*.json"))


def export_package(package: CapabilityPackage, destination: str | Path) -> Path:
    """Portable data package; no executable code or credentials are bundled."""
    package.validate()
    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    data = canonical({"manifest": asdict(package), "content_hash": package.content_hash})
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", data)
    return target


def import_package(archive: str | Path) -> CapabilityPackage:
    with zipfile.ZipFile(archive) as handle:
        if handle.namelist() != ["manifest.json"]:
            raise ValueError("Only the canonical single-file capability package is supported")
        info = handle.getinfo("manifest.json")
        if info.file_size > 1_000_000 or info.compress_size > 1_000_000:
            raise ValueError("Oversized capability package")
        payload = json.loads(handle.read("manifest.json"))
    fields = payload["manifest"]
    for key in ("operations", "patterns", "parent_refs", "required_tools", "skills", "compatible_roles", "evidence_refs"):
        fields[key] = tuple(fields[key])
    package = CapabilityPackage(**fields)
    package.validate()
    if package.content_hash != payload["content_hash"]:
        raise ValueError("Portable package content hash mismatch")
    return package


@dataclass(frozen=True)
class TransferResult:
    source_ref: str
    target_ref: str
    source_domain: str
    target_domain: str
    authorized_by: str
    source_evidence: tuple[str, str]
    transfer_evidence_id: str
    granted_tools: tuple[str, ...]
    status: str


def transfer_capability(*, package: CapabilityPackage, target_registry: CapabilityRegistry,
                        source_ledger: EvidenceLedger, target_ledger: EvidenceLedger,
                        development_evidence: str, validation_evidence: str,
                        target_evidence_id: str, target_domain: str,
                        target_role: str, granted_tools: tuple[str, ...],
                        approved_by: str, target_run_completed: bool) -> TransferResult:
    """Transfer requires source and target evidence, compatible agent, explicit grants.

    The target evaluation is supplied by the caller and must refer to an actual
    target-domain test. We verify its metadata contract, not external authenticity.
    """
    package.validate()
    if not approved_by.strip():
        raise PermissionError("Explicit host approval is required")
    if package.status != "reviewed":
        raise ValueError("Only reviewed source packages may be transferred")
    if target_domain == package.source_domain or not target_domain.strip():
        raise ValueError("Transfer requires a distinct target domain")
    if target_role not in package.compatible_roles:
        raise PermissionError("Target agent role is incompatible")
    if not set(package.required_tools).issubset(granted_tools):
        raise PermissionError("Target host did not grant required tools")
    if len(set(granted_tools)) != len(granted_tools):
        raise ValueError("Duplicate tool grant")
    if not check_evidence_gate(source_ledger, package.ref, development_evidence, validation_evidence):
        raise ValueError("Source evidence gate failed")
    if not set((development_evidence, validation_evidence)).issubset(package.evidence_refs):
        raise ValueError("Capability does not reference its source evidence")
    evidence = target_ledger.find(target_evidence_id)
    if (evidence.capability_ref != package.ref or evidence.kind != "transfer-validation"
            or evidence.outcome != "passed" or evidence.metadata.get("domain") != target_domain
            or evidence.dataset_id in {source_ledger.find(development_evidence).dataset_id,
                                       source_ledger.find(validation_evidence).dataset_id}
            or not target_run_completed):
        raise ValueError("Missing fresh, passed target-domain execution evidence")
    if evidence.reviewer in {source_ledger.find(development_evidence).reviewer,
                            source_ledger.find(validation_evidence).reviewer}:
        raise ValueError("Target test must have a distinct reviewer")
    # The target gets a new immutable version, preserving source and lineage.
    prefix, version_str = package.ref.rsplit("@", 1)
    target_ref = f"{prefix}@{int(version_str) + 1}"
    transferred = replace(package, ref=target_ref, status="transfer-validated",
                          parent_refs=tuple(dict.fromkeys((*package.parent_refs, package.ref))),
                          evidence_refs=tuple(dict.fromkeys((*package.evidence_refs, target_evidence_id))),
                          source_domain=target_domain)
    target_registry.register(transferred)
    return TransferResult(package.ref, target_ref, package.source_domain, target_domain,
                          approved_by, (development_evidence, validation_evidence), target_evidence_id,
                          granted_tools, "transfer-validated")
