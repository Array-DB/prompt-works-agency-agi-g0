"""M2 immutable research configuration. Declared compatibility is not authority."""
from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
import json

from ..geometry import Position
from ..patterns import CANONICAL, PatternEngine, STRATEGIES
from .weighted_matrix import CandidateRoute, POSITION_SET, RouteConstraints, WeightedCapabilityMatrix


def _id(value: str) -> None:
    if not isinstance(value, str) or not value.strip() or len(value) > 160:
        raise ValueError("Capability reference must be a nonblank string of at most 160 characters")


def _digest(value: str) -> None:
    if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise ValueError("Expected a lowercase SHA-256 digest")


def _point(value: Position) -> None:
    if not isinstance(value, Position) or value not in POSITION_SET:
        raise ValueError("Expected a canonical Position")


def _canonical(payload: dict) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


@dataclass(frozen=True)
class CapabilityContract:
    """Declared research slots for one existing capability reference.

    This is not a registry lookup, handler, tool grant, or authenticated claim.
    """
    capability_ref: str
    compatible_positions: frozenset[Position]

    def __post_init__(self) -> None:
        _id(self.capability_ref)
        if not isinstance(self.compatible_positions, frozenset) or not self.compatible_positions:
            raise ValueError("An explicit nonempty immutable set of compatible positions is required")
        for position in self.compatible_positions:
            _point(position)


@dataclass(frozen=True)
class CapabilityAssignment:
    capability_ref: str
    position: Position

    def __post_init__(self) -> None:
        _id(self.capability_ref)
        _point(self.position)


@dataclass(frozen=True)
class ConfigurationPolicy:
    """Caller-supplied offline research constraints, immutable across proposals."""
    routing: RouteConstraints
    contracts: tuple[CapabilityContract, ...]
    allowed_patterns: frozenset[str]
    max_pattern_operations: int
    allow_role_change: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.routing, RouteConstraints):
            raise TypeError("Explicit RouteConstraints required")
        if not isinstance(self.contracts, tuple) or not 1 <= len(self.contracts) <= 27 or any(
            not isinstance(c, CapabilityContract) for c in self.contracts
        ):
            raise ValueError("Provide 1..27 immutable capability contracts")
        if len({c.capability_ref for c in self.contracts}) != len(self.contracts):
            raise ValueError("Duplicate capability contract")
        if any(not c.compatible_positions <= self.routing.allowed_positions for c in self.contracts):
            raise ValueError("Compatible positions must lie inside planning scope")
        if not isinstance(self.allowed_patterns, frozenset) or not self.allowed_patterns or any(
            not isinstance(p, str) or p not in CANONICAL for p in self.allowed_patterns
        ):
            raise ValueError("Explicit canonical-pattern allowlist required")
        if type(self.max_pattern_operations) is not int or not 18 <= self.max_pattern_operations <= 54:
            raise ValueError("Pattern operation budget must lie in [18, 54]")
        if type(self.allow_role_change) is not bool:
            raise TypeError("allow_role_change must be bool")
        object.__setattr__(self, "contracts", tuple(sorted(self.contracts, key=lambda c: c.capability_ref)))

    def payload(self) -> dict:
        limits = self.routing
        return {
            "routing": {
                "allowed_positions": [p.address for p in sorted(limits.allowed_positions)],
                "allowed_kinds": sorted(k.value for k in limits.allowed_kinds),
                "allowed_edges": None if limits.allowed_edges is None else [
                    [a.address,b.address] for a,b in sorted(limits.allowed_edges)
                ],
                "max_hops": limits.max_hops,
                "max_cost_units": limits.max_cost_units,
                "max_states": limits.max_states,
                "require_g0": limits.require_g0,
            },
            "contracts": [{"capability_ref": c.capability_ref,
                           "compatible_positions": [p.address for p in sorted(c.compatible_positions)]}
                          for c in self.contracts],
            "allowed_patterns": sorted(self.allowed_patterns),
            "max_pattern_operations": self.max_pattern_operations,
            "allow_role_change": self.allow_role_change,
        }


@dataclass(frozen=True)
class CognitiveConfiguration:
    """A complete bounded planning candidate, not an executable configuration."""
    matrix: WeightedCapabilityMatrix
    assignments: tuple[CapabilityAssignment, ...]
    pattern_route: tuple[str, ...]
    source: Position
    target: Position
    policy: ConfigurationPolicy
    revision: int = 1
    parent_digest: str | None = None
    spatial_route: CandidateRoute = field(init=False, repr=False)
    execution_approved: bool = field(default=False, init=False)

    def __post_init__(self) -> None:
        if not isinstance(self.matrix, WeightedCapabilityMatrix) or not isinstance(self.policy, ConfigurationPolicy):
            raise TypeError("Configuration requires an immutable M1 matrix and explicit policy")
        _point(self.source)
        _point(self.target)
        if type(self.revision) is not int or not 1 <= self.revision <= 2**31-1:
            raise ValueError("Invalid configuration revision")
        if (self.revision == 1) != (self.parent_digest is None):
            raise ValueError("Only initial configuration revision may omit the parent digest")
        if self.parent_digest is not None:
            _digest(self.parent_digest)
        if not isinstance(self.assignments, tuple) or not 1 <= len(self.assignments) <= 27 or any(
            not isinstance(a, CapabilityAssignment) for a in self.assignments
        ):
            raise ValueError("Provide 1..27 immutable capability assignments")
        if len({a.capability_ref for a in self.assignments}) != len(self.assignments):
            raise ValueError("Duplicate capability assignment")
        if len({a.position for a in self.assignments}) != len(self.assignments):
            raise ValueError("Only one research assignment per occupied position")
        catalog = {c.capability_ref: c.compatible_positions for c in self.policy.contracts}
        for assignment in self.assignments:
            if assignment.position not in catalog.get(assignment.capability_ref, frozenset()):
                raise ValueError(f"Incompatible declared assignment: {assignment.capability_ref}")
        if not isinstance(self.pattern_route, tuple) or any(not isinstance(p, str) for p in self.pattern_route):
            raise ValueError("Pattern route must be an immutable tuple of identifiers")
        PatternEngine().compose(self.pattern_route)
        if not set(self.pattern_route) <= self.policy.allowed_patterns:
            raise ValueError("Pattern outside the declared allowlist")
        if self.pattern_operations > self.policy.max_pattern_operations:
            raise ValueError("Declared pattern operation budget exceeded")
        object.__setattr__(self, "assignments", tuple(sorted(self.assignments, key=lambda a: a.capability_ref)))
        # Pure planner only. Infeasible or exhausted search prevents construction.
        object.__setattr__(self, "spatial_route", self.matrix.plan(self.source, self.target, self.policy.routing))

    @property
    def pattern_operations(self) -> int:
        return sum(len(STRATEGIES[pattern]) for pattern in self.pattern_route)

    def _content(self) -> dict:
        return {
            "schema": "tcna-configuration-v1",
            "matrix": json.loads(self.matrix.to_json()),
            "assignments": [{"capability_ref": a.capability_ref, "position": a.position.address}
                            for a in self.assignments],
            "pattern_route": self.pattern_route,
            "source": self.source.address,
            "target": self.target.address,
            "policy": self.policy.payload(),
            "spatial_route": {
                "snapshot_digest": self.spatial_route.snapshot_digest,
                "nodes": [p.address for p in self.spatial_route.nodes],
                "total_cost_units": self.spatial_route.total_cost_units,
                "total_preference_penalty": self.spatial_route.total_preference_penalty,
                "score": self.spatial_route.score,
                "states_enqueued": self.spatial_route.states_enqueued,
            },
        }

    @property
    def content_digest(self) -> str:
        """Hash content independent of the configuration's own revision metadata."""
        return sha256(_canonical(self._content()).encode()).hexdigest()

    def to_json(self) -> str:
        payload = self._content()
        payload.update(revision=self.revision, parent_digest=self.parent_digest, execution_approved=False)
        return _canonical(payload)

    @property
    def digest(self) -> str:
        return sha256(self.to_json().encode()).hexdigest()
