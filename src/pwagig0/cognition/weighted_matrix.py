"""M1: immutable, typed, weighted cube graph for offline candidate planning.

No execution, permission grant, adaptive training, or production activation.
Weights are declared research preferences, not learned model parameters.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import Enum
from hashlib import sha256
from heapq import heappop, heappush
from itertools import combinations
import json
from typing import Any

from ..geometry import ConstructCube, Position
from ..transforms import opposite

SCALE = 10_000
SCHEMA = "tcna-weighted-matrix-v1"
MAX_SNAPSHOT_CHARS = 2_000_000
MAX_REFERENCE_CHARS = 80_000
POSITIONS = ConstructCube().positions
POSITION_SET = frozenset(POSITIONS)
G0 = ConstructCube.center()


class SpatialKind(str, Enum):
    AXIS = "axis"
    FACE_DIAGONAL = "face_diagonal"
    BODY_DIAGONAL = "body_diagonal"


class RelationKind(str, Enum):
    OPPOSITION = "opposition"
    DEPENDENCY = "dependency"
    PROVENANCE = "provenance"
    INHERITANCE = "inheritance"


class RouteUnavailable(ValueError):
    """No candidate route satisfies the declared constraints."""


class SearchBudgetExceeded(RouteUnavailable):
    """Search work limit reached; no partial route is returned."""


def _integer(name: str, value: int, low: int, high: int) -> None:
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{name} must be an integer in [{low}, {high}]")


def _position(value: Position) -> None:
    if not isinstance(value, Position) or value not in POSITION_SET:
        raise ValueError("Expected a canonical Position")


def _references(values: tuple[str, ...]) -> None:
    if not isinstance(values, tuple) or any(
        not isinstance(v, str) or not v.strip() or len(v) > 256 for v in values
    ) or len(set(values)) != len(values) or len(values) > 64:
        raise ValueError("References must be a tuple of at most 64 distinct nonblank strings")


def _digest(value: str) -> None:
    if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise ValueError("Expected a lowercase SHA-256 digest")


def _spatial_kind(a: Position, b: Position) -> SpatialKind:
    delta = tuple(abs(x-y) for x, y in zip(a.address, b.address))
    if max(delta) != 1:
        raise ValueError("Spatial edge must connect distinct local neighbors")
    return (SpatialKind.AXIS, SpatialKind.FACE_DIAGONAL,
            SpatialKind.BODY_DIAGONAL)[sum(delta)-1]


@dataclass(frozen=True)
class SpatialEdge:
    """Undirected local geometric link; only candidate planning may use it."""
    a: Position
    b: Position
    kind: SpatialKind
    weight_bp: int = SCALE
    cost_units: int = 1
    evidence_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _position(self.a)
        _position(self.b)
        if not isinstance(self.kind, SpatialKind) or _spatial_kind(self.a, self.b) != self.kind:
            raise ValueError("Spatial kind does not match endpoint geometry")
        _integer("weight_bp", self.weight_bp, 0, SCALE)
        _integer("cost_units", self.cost_units, 1, 1_000_000)
        _references(self.evidence_refs)
        if self.b < self.a:
            a, b = self.a, self.b
            object.__setattr__(self, "a", b)
            object.__setattr__(self, "b", a)
        object.__setattr__(self, "evidence_refs", tuple(sorted(self.evidence_refs)))

    @property
    def key(self) -> tuple[Position, Position]:
        return self.a, self.b

    @property
    def preference_penalty(self) -> int:
        return SCALE - self.weight_bp

    @property
    def score(self) -> int:
        """Declared objective: cost*10000 + (10000 - preference)."""
        return self.cost_units * SCALE + self.preference_penalty


@dataclass(frozen=True)
class CognitiveRelationship:
    """Directed descriptive relationship; never a planning or execution edge."""
    source: Position
    target: Position
    kind: RelationKind
    evidence_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _position(self.source)
        _position(self.target)
        if self.source == self.target or not isinstance(self.kind, RelationKind):
            raise ValueError("Invalid descriptive relationship")
        _references(self.evidence_refs)
        if self.kind is RelationKind.OPPOSITION and opposite(self.source) != self.target:
            raise ValueError("Opposition endpoints must be central reflections")
        if self.kind in (RelationKind.PROVENANCE, RelationKind.INHERITANCE) and not self.evidence_refs:
            raise ValueError("Provenance and inheritance require declared evidence references")
        object.__setattr__(self, "evidence_refs", tuple(sorted(self.evidence_refs)))

    @property
    def key(self) -> tuple[Position, Position, str]:
        return self.source, self.target, self.kind.value


@dataclass(frozen=True)
class RouteConstraints:
    """Caller-supplied planning scope. This is NOT a host execution grant."""
    allowed_positions: frozenset[Position]
    allowed_kinds: frozenset[SpatialKind]
    max_hops: int
    max_cost_units: int
    max_states: int = 50_000
    require_g0: bool = True
    allowed_edges: frozenset[tuple[Position, Position]] | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.allowed_positions, frozenset) or not self.allowed_positions:
            raise ValueError("Planning requires a nonempty immutable position allowlist")
        for position in self.allowed_positions:
            _position(position)
        if not isinstance(self.allowed_kinds, frozenset) or not self.allowed_kinds or any(
            not isinstance(kind, SpatialKind) for kind in self.allowed_kinds
        ):
            raise ValueError("Planning requires an explicit set of spatial kinds")
        _integer("max_hops", self.max_hops, 0, 52)
        _integer("max_cost_units", self.max_cost_units, 0, 52_000_000)
        _integer("max_states", self.max_states, 1, 100_000)
        if type(self.require_g0) is not bool:
            raise TypeError("require_g0 must be bool")
        if self.allowed_edges is not None:
            if not isinstance(self.allowed_edges, frozenset):
                raise TypeError("allowed_edges must be frozenset or None")
            for key in self.allowed_edges:
                if not isinstance(key, tuple) or len(key) != 2:
                    raise ValueError("Invalid edge allowlist key")
                a, b = key
                _position(a)
                _position(b)
                if not a < b or a not in self.allowed_positions or b not in self.allowed_positions:
                    raise ValueError("Allowlisted edges must be canonical and within position scope")
                if _spatial_kind(a, b) not in self.allowed_kinds:
                    raise ValueError("Allowlisted edge kind is outside planning scope")


@dataclass(frozen=True)
class CandidateRoute:
    snapshot_digest: str
    nodes: tuple[Position, ...]
    edges: tuple[SpatialEdge, ...]
    total_cost_units: int
    total_preference_penalty: int
    score: int
    states_enqueued: int
    execution_approved: bool = field(default=False, init=False)

    @property
    def hops(self) -> int:
        return len(self.edges)

    @property
    def through_g0(self) -> bool:
        return G0 in self.nodes


@dataclass(frozen=True)
class WeightedCapabilityMatrix:
    """Immutable 27-position snapshot; revisions represent proposals only."""
    spatial_edges: tuple[SpatialEdge, ...]
    relationships: tuple[CognitiveRelationship, ...] = ()
    revision: int = 1
    parent_digest: str | None = None

    def __post_init__(self) -> None:
        _integer("revision", self.revision, 1, 2**31-1)
        if (self.revision == 1) != (self.parent_digest is None):
            raise ValueError("Only initial revision may omit the parent digest")
        if self.parent_digest is not None:
            _digest(self.parent_digest)
        if not isinstance(self.spatial_edges, tuple) or len(self.spatial_edges) > 158 or any(
            not isinstance(edge, SpatialEdge) for edge in self.spatial_edges
        ):
            raise ValueError("Invalid spatial edges")
        if len({e.key for e in self.spatial_edges}) != len(self.spatial_edges):
            raise ValueError("Duplicate spatial edge")
        if not isinstance(self.relationships, tuple) or len(self.relationships) > 4*27*26 or any(
            not isinstance(rel, CognitiveRelationship) for rel in self.relationships
        ):
            raise ValueError("Invalid descriptive relationships")
        if len({rel.key for rel in self.relationships}) != len(self.relationships):
            raise ValueError("Duplicate descriptive relationship")
        # Bound aggregate reference data before serialization, including the
        # worst-case JSON escaping of Unicode text. Enforce the wire limit too.
        if sum(len(ref) for item in (*self.spatial_edges, *self.relationships)
               for ref in item.evidence_refs) > MAX_REFERENCE_CHARS:
            raise ValueError("Snapshot reference data exceeds its aggregate budget")
        object.__setattr__(self, "spatial_edges", tuple(sorted(self.spatial_edges, key=lambda e: e.key)))
        object.__setattr__(self, "relationships", tuple(sorted(self.relationships, key=lambda r: r.key)))
        if len(self.to_json()) > MAX_SNAPSHOT_CHARS:
            raise ValueError("Snapshot exceeds its serialization budget")

    @classmethod
    def construct(cls, *, face_diagonals: bool = False, body_diagonals: bool = False) -> WeightedCapabilityMatrix:
        """Build the 54-link axis baseline and explicitly requested diagonal links."""
        if type(face_diagonals) is not bool or type(body_diagonals) is not bool:
            raise TypeError("Topology flags must be bool")
        allowed = {SpatialKind.AXIS}
        if face_diagonals:
            allowed.add(SpatialKind.FACE_DIAGONAL)
        if body_diagonals:
            allowed.add(SpatialKind.BODY_DIAGONAL)
        edges = []
        for a,b in combinations(POSITIONS, 2):
            if max(abs(x-y) for x,y in zip(a.address,b.address)) != 1:
                continue
            kind = _spatial_kind(a,b)
            if kind in allowed:
                edges.append(SpatialEdge(a,b,kind))
        return cls(tuple(edges))

    @property
    def nodes(self) -> tuple[Position, ...]:
        return POSITIONS

    def to_json(self) -> str:
        """Canonical deterministic serialization; no grants, code, or execution state."""
        payload = {
            "schema": SCHEMA, "revision": self.revision, "parent_digest": self.parent_digest,
            "nodes": [p.address for p in POSITIONS],
            "spatial_edges": [
                {"a": e.a.address, "b": e.b.address, "kind": e.kind.value,
                 "weight_bp": e.weight_bp, "cost_units": e.cost_units,
                 "evidence_refs": e.evidence_refs} for e in self.spatial_edges
            ],
            "relationships": [
                {"source": r.source.address, "target": r.target.address,
                 "kind": r.kind.value, "evidence_refs": r.evidence_refs} for r in self.relationships
            ],
        }
        return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)

    @property
    def digest(self) -> str:
        return sha256(self.to_json().encode("utf-8")).hexdigest()

    @classmethod
    def from_json(cls, text: str, *, expected_digest: str | None = None) -> WeightedCapabilityMatrix:
        """Load a bounded, strict schema; optional integrity check is not authentication."""
        if not isinstance(text, str) or len(text) > MAX_SNAPSHOT_CHARS:
            raise ValueError("Snapshot JSON must be a bounded string")

        def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError("Duplicate JSON field")
                result[key] = value
            return result

        def fields(obj: Any, keys: set[str]) -> None:
            if not isinstance(obj, dict) or set(obj) != keys:
                raise ValueError("Unexpected snapshot fields")

        def point(value: Any) -> Position:
            if not isinstance(value, list) or len(value) != 3:
                raise ValueError("Invalid coordinate")
            return Position(*value)

        def refs(value: Any) -> tuple[str, ...]:
            if not isinstance(value, list):
                raise ValueError("Invalid references")
            return tuple(value)

        try:
            p = json.loads(text, object_pairs_hook=unique_object)
            fields(p, {"schema", "revision", "parent_digest", "nodes", "spatial_edges", "relationships"})
            if p["schema"] != SCHEMA or p["nodes"] != [list(v.address) for v in POSITIONS]:
                raise ValueError("Unsupported schema or incorrect canonical positions")
            # Python equality treats bools as ints, so validate the node values too.
            if tuple(point(v) for v in p["nodes"]) != POSITIONS:
                raise ValueError("Invalid node coordinates")
            if not isinstance(p["spatial_edges"], list) or len(p["spatial_edges"]) > 158:
                raise ValueError("Invalid serialized spatial edges")
            if not isinstance(p["relationships"], list) or len(p["relationships"]) > 4*27*26:
                raise ValueError("Invalid serialized descriptive relationships")
            edges = []
            for item in p["spatial_edges"]:
                fields(item, {"a", "b", "kind", "weight_bp", "cost_units", "evidence_refs"})
                edges.append(SpatialEdge(point(item["a"]), point(item["b"]), SpatialKind(item["kind"]),
                                         item["weight_bp"], item["cost_units"], refs(item["evidence_refs"])))
            relations = []
            for item in p["relationships"]:
                fields(item, {"source", "target", "kind", "evidence_refs"})
                relations.append(CognitiveRelationship(point(item["source"]), point(item["target"]),
                                                       RelationKind(item["kind"]), refs(item["evidence_refs"])))
            result = cls(tuple(edges), tuple(relations), p["revision"], p["parent_digest"])
        except (TypeError, KeyError, RecursionError, OverflowError) as exc:
            raise ValueError("Malformed snapshot JSON") from exc
        if expected_digest is not None:
            _digest(expected_digest)
            if result.digest != expected_digest:
                raise ValueError("Snapshot digest mismatch")
        return result

    def propose_revision(self, *, expected_digest: str,
                         spatial_edges: tuple[SpatialEdge, ...],
                         relationships: tuple[CognitiveRelationship, ...]) -> WeightedCapabilityMatrix:
        """Produce a new immutable candidate; neither activate nor authorize it.

        Caller supplies the full proposed topology and references; a digest
        detects stale bases, not identity or authenticity. M4 owns learning.
        """
        _digest(expected_digest)
        if expected_digest != self.digest:
            raise ValueError("Stale snapshot digest")
        candidate = replace(self, spatial_edges=spatial_edges, relationships=relationships,
                            revision=self.revision+1, parent_digest=self.digest)
        if candidate.spatial_edges == self.spatial_edges and candidate.relationships == self.relationships:
            raise ValueError("Revision must change graph content")
        return candidate

    def plan(self, source: Position, target: Position, constraints: RouteConstraints) -> CandidateRoute:
        """Deterministic bounded Dijkstra-style search in expanded budget states.

        States include position, G0 encounter, hop count, and raw cost, so a
        cheaper score cannot incorrectly dominate a budget-feasible alternative.
        Preference penalty and cost are nonnegative; all edges have positive cost.
        Only explicit spatial edges participate; descriptive relations never do.
        """
        _position(source)
        _position(target)
        if not isinstance(constraints, RouteConstraints):
            raise TypeError("Explicit RouteConstraints required")
        allowed = constraints.allowed_positions
        if source not in allowed or target not in allowed or (constraints.require_g0 and G0 not in allowed):
            raise RouteUnavailable("Endpoint or required G0 outside planning scope")

        adjacency: dict[Position, list[tuple[Position, SpatialEdge]]] = {p: [] for p in allowed}
        for e in self.spatial_edges:
            if (e.kind in constraints.allowed_kinds and e.a in allowed and e.b in allowed
                    and (constraints.allowed_edges is None or e.key in constraints.allowed_edges)):
                adjacency[e.a].append((e.b,e))
                adjacency[e.b].append((e.a,e))
        for neighbors in adjacency.values():
            neighbors.sort(key=lambda pair: pair[0])

        # Heap key orders by score, then raw cost, hops and lexicographic path.
        # Edges are reconstructed from the path; no heap comparisons of objects.
        first_path = (source,)
        first = (0, 0, 0, first_path, source == G0)
        queue = [first]
        best = {(source, source == G0, 0, 0): (0, first_path)}
        enqueued = 1
        edge_by_key = {e.key: e for e in self.spatial_edges}
        while queue:
            score, raw_cost, hops, path, seen_g0 = heappop(queue)
            current = path[-1]
            state = (current, seen_g0, hops, raw_cost)
            if best.get(state) != (score,path):
                continue
            if current == target and (seen_g0 or not constraints.require_g0):
                edges = tuple(edge_by_key[tuple(sorted((a,b)))] for a,b in zip(path,path[1:]))
                return CandidateRoute(self.digest, path, edges, raw_cost,
                                      score-raw_cost*SCALE, score, enqueued)
            if hops == constraints.max_hops:
                continue
            for neighbor, edge in adjacency[current]:
                next_cost = raw_cost + edge.cost_units
                if next_cost > constraints.max_cost_units:
                    continue
                next_seen = seen_g0 or neighbor == G0
                next_path = path + (neighbor,)
                next_score = score + edge.score
                next_state = (neighbor, next_seen, hops+1, next_cost)
                preference = (next_score,next_path)
                if next_state in best and best[next_state] <= preference:
                    continue
                if enqueued >= constraints.max_states:
                    raise SearchBudgetExceeded("Candidate search state budget exhausted")
                best[next_state] = preference
                heappush(queue, (next_score,next_cost,hops+1,next_path,next_seen))
                enqueued += 1
        raise RouteUnavailable("No candidate route satisfies planning constraints")
