"""Typed, persistent knowledge/capability graph with provenance edges."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import json
import os
import tempfile

NODE_TYPES = frozenset(("concept", "procedure", "capability", "pattern", "tool", "evidence",
                        "module", "teacher", "experiment", "agent", "pipeline", "talent", "skill"))
EDGE_TYPES = frozenset(("depends_on", "supports", "implements", "uses", "verifies", "derived_from",
                        "generalizes", "compiled_into", "evolves_from", "transfer_tested_in", "assigned_to",
                        "requires_grant"))


@dataclass(frozen=True)
class Node:
    id: str
    kind: str
    label: str
    metadata: dict


@dataclass(frozen=True)
class Edge:
    source: str
    target: str
    kind: str
    evidence_refs: tuple[str, ...] = ()


class CapabilityGraph:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.nodes: dict[str, Node] = {}
        self.edges: set[Edge] = set()
        if self.path.exists():
            payload = json.loads(self.path.read_text(encoding="utf-8"))
            for item in payload["nodes"]:
                node = Node(**item)
                self._validate_node(node)
                self.nodes[node.id] = node
            for item in payload["edges"]:
                edge = Edge(item["source"], item["target"], item["kind"], tuple(item["evidence_refs"]))
                self._validate_edge(edge)
                self.edges.add(edge)

    @staticmethod
    def _validate_node(node: Node) -> None:
        if node.kind not in NODE_TYPES or not node.id or not node.label:
            raise ValueError("Invalid graph node")

    def _validate_edge(self, edge: Edge) -> None:
        if edge.kind not in EDGE_TYPES or edge.source not in self.nodes or edge.target not in self.nodes:
            raise ValueError("Invalid graph relationship")
        if edge.kind in {"verifies", "transfer_tested_in"} and not edge.evidence_refs:
            raise ValueError("Verification and transfer edges require evidence references")

    def add_node(self, node: Node) -> None:
        self._validate_node(node)
        if node.id in self.nodes and self.nodes[node.id] != node:
            raise ValueError("Node identity conflict")
        self.nodes[node.id] = node

    def add_edge(self, edge: Edge) -> None:
        self._validate_edge(edge)
        self.edges.add(edge)

    def neighbors(self, node_id: str) -> list[dict]:
        if node_id not in self.nodes:
            raise KeyError(node_id)
        return [asdict(edge) for edge in sorted(self.edges, key=lambda x: (x.source, x.target, x.kind))
                if edge.source == node_id or edge.target == node_id]

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"nodes": [asdict(node) for node in sorted(self.nodes.values(), key=lambda x: x.id)],
                   "edges": [asdict(edge) for edge in sorted(self.edges, key=lambda x: (x.source, x.target, x.kind))]}
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".graph-")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as file:
                json.dump(payload, file, sort_keys=True, indent=2)
                file.flush()
                os.fsync(file.fileno())
            os.replace(tmp, self.path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
