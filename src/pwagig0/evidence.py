"""Append-only hash-linked evidence with distinct dataset and reviewer identities.

This is tamper-evident metadata, NOT tamper-proof storage or independent attestation.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from hashlib import sha256
from pathlib import Path
from datetime import datetime, timezone
import json
import os
import uuid


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def digest(value: object) -> str:
    return sha256(canonical(value)).hexdigest()


@dataclass(frozen=True)
class EvidenceRecord:
    id: str
    capability_ref: str
    kind: str
    dataset_id: str
    source: str
    reviewer: str
    outcome: str
    metrics: dict
    metadata: dict
    timestamp: str
    previous_hash: str
    record_hash: str


class EvidenceLedger:
    """Single-writer, local append-only evidence history with content hashes."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def records(self) -> list[EvidenceRecord]:
        result: list[EvidenceRecord] = []
        previous = "0" * 64
        if not self.path.exists():
            return result
        with self.path.open(encoding="utf-8") as file:
            for index, line in enumerate(file, 1):
                row = json.loads(line)
                stored = row.pop("record_hash")
                if row["previous_hash"] != previous or digest(row) != stored:
                    raise ValueError(f"Evidence chain integrity failure at row {index}")
                row["record_hash"] = stored
                record = EvidenceRecord(**row)
                result.append(record)
                previous = stored
        return result

    def append(self, *, capability_ref: str, kind: str, dataset_id: str, source: str,
               reviewer: str, outcome: str, metrics: dict, metadata: dict | None = None) -> EvidenceRecord:
        if not all(isinstance(v, str) and v.strip() for v in
                   (capability_ref, kind, dataset_id, source, reviewer, outcome)):
            raise ValueError("All identity and attribution fields are required")
        if outcome not in {"passed", "failed", "candidate", "rejected"}:
            raise ValueError("Invalid outcome")
        history = self.records()
        values = {"id": uuid.uuid4().hex, "capability_ref": capability_ref, "kind": kind,
                  "dataset_id": dataset_id, "source": source, "reviewer": reviewer,
                  "outcome": outcome, "metrics": metrics, "metadata": metadata or {},
                  "timestamp": datetime.now(timezone.utc).isoformat(),
                  "previous_hash": history[-1].record_hash if history else "0" * 64}
        record = EvidenceRecord(**values, record_hash=digest(values))
        # Single-process demo. Production deployments require a DB transaction/lock.
        with self.path.open("ab") as stream:
            stream.write(canonical(asdict(record)) + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
        return record

    def find(self, record_id: str) -> EvidenceRecord:
        for entry in self.records():
            if entry.id == record_id:
                return entry
        raise KeyError(record_id)


def check_evidence_gate(ledger: EvidenceLedger, reference: str,
                        discovery_id: str, validation_id: str) -> bool:
    """Require independent-looking metadata; never claim external independence.

    Dataset provenance and reviewer separation are checkable here, but their
    real-world independence still requires external attestation.
    """
    a, b = ledger.find(discovery_id), ledger.find(validation_id)
    return all((a.capability_ref == b.capability_ref == reference,
                a.id != b.id, a.dataset_id != b.dataset_id,
                a.source != b.source, a.reviewer != b.reviewer,
                a.outcome in {"passed", "candidate"}, b.outcome == "passed",
                a.kind == "development", b.kind == "validation"))
