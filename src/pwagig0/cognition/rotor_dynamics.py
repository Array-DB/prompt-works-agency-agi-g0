"""M2 bounded Rotor proposals. Structural checks are not scientific validation."""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import Enum
from hashlib import sha256
import random

from ..geometry import Position
from ..rotor import ROTOR_PHASES
from ..transforms import CubeSymmetry, validate_role_preserving_transform
from .configuration import (
    CapabilityAssignment, CognitiveConfiguration, _canonical, _digest, _id, _point,
)
from .weighted_matrix import (
    SCALE, RouteUnavailable, SearchBudgetExceeded, SpatialEdge,
)


class TransformKind(str, Enum):
    GEOMETRIC = "geometric"
    REASSIGN = "reassign"
    RECOMPOSE = "recompose"


class ProposalStatus(str, Enum):
    COMPATIBLE = "compatible_candidate"
    REJECTED = "rejected"


class RejectionCode(str, Enum):
    STALE_SOURCE = "stale_source"
    ROLE_CHANGE = "role_change"
    SCOPE = "scope"
    ANNOTATED_EDGE = "annotated_edge"
    INVALID_CONFIGURATION = "invalid_configuration"
    ROUTE_UNAVAILABLE = "route_unavailable"
    SEARCH_BUDGET = "search_budget"
    NO_CHANGE = "no_change"
    DUPLICATE = "duplicate"


class _Rejected(ValueError):
    def __init__(self, code: RejectionCode, detail: str):
        super().__init__(detail)
        self.code = code


@dataclass(frozen=True)
class RotorTransform:
    """One explicit, typed proposal; never executable instructions."""
    kind: TransformKind
    symmetry: CubeSymmetry | None = None
    capability_ref: str | None = None
    destination: Position | None = None
    pattern_route: tuple[str, ...] | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.kind, TransformKind):
            raise TypeError("Expected TransformKind")
        if self.kind is TransformKind.GEOMETRIC:
            if not isinstance(self.symmetry, CubeSymmetry) or any(
                v is not None for v in (self.capability_ref,self.destination,self.pattern_route)
            ):
                raise ValueError("Geometric transform requires only a symmetry")
        elif self.kind is TransformKind.REASSIGN:
            if self.symmetry is not None or self.pattern_route is not None:
                raise ValueError("Reassignment requires only capability and destination")
            _id(self.capability_ref)
            _point(self.destination)
        else:
            if (self.symmetry is not None or self.capability_ref is not None or self.destination is not None
                    or not isinstance(self.pattern_route, tuple) or len(self.pattern_route)>9
                    or any(not isinstance(p,str) or len(p)>160 for p in self.pattern_route)):
                raise ValueError("Recomposition requires only a bounded pattern tuple")

    def payload(self) -> dict:
        return {
            "kind": self.kind.value,
            "symmetry": self.symmetry.matrix if self.symmetry else None,
            "capability_ref": self.capability_ref,
            "destination": self.destination.address if self.destination else None,
            "pattern_route": self.pattern_route,
        }


@dataclass(frozen=True)
class RotorProposal:
    source_digest: str
    transform: RotorTransform
    seed: int
    phases: tuple[str, ...]
    status: ProposalStatus
    candidate: CognitiveConfiguration | None = None
    rejection: RejectionCode | None = None
    detail: str = ""
    duplicate_of: str | None = None
    execution_approved: bool = field(default=False, init=False)

    def __post_init__(self) -> None:
        _digest(self.source_digest)
        _seed(self.seed)
        if not isinstance(self.transform,RotorTransform) or not isinstance(self.status,ProposalStatus):
            raise TypeError("Invalid proposal transform or status")
        if not isinstance(self.phases,tuple) or not self.phases or self.phases != ROTOR_PHASES[:len(self.phases)]:
            raise ValueError("Invalid phase trace")
        if self.status is ProposalStatus.COMPATIBLE:
            if (not isinstance(self.candidate,CognitiveConfiguration)
                    or self.candidate.parent_digest != self.source_digest
                    or self.phases != ROTOR_PHASES or self.rejection is not None
                    or self.duplicate_of is not None):
                raise ValueError("Invalid compatible candidate record")
        else:
            if self.candidate is not None or not isinstance(self.rejection,RejectionCode):
                raise ValueError("Rejected proposal must not expose a candidate")
            if self.rejection is RejectionCode.DUPLICATE:
                _digest(self.duplicate_of)
            elif self.duplicate_of is not None:
                raise ValueError("Only duplicate rejection may reference an equivalent candidate")

    @property
    def candidate_digest(self) -> str | None:
        return self.candidate.digest if self.candidate else None

    def to_json(self) -> str:
        return _canonical({
            "schema": "tcna-rotor-proposal-v1",
            "source_digest": self.source_digest,
            "transform": self.transform.payload(),
            "seed": self.seed,
            "phases": self.phases,
            "status": self.status.value,
            "candidate_digest": self.candidate_digest,
            "candidate_content_digest": self.candidate.content_digest if self.candidate else None,
            "trajectory": [p.address for p in self.candidate.spatial_route.nodes] if self.candidate else None,
            "rejection": self.rejection.value if self.rejection else None,
            "detail": self.detail,
            "duplicate_of": self.duplicate_of,
            "execution_approved": False,
        })

    @property
    def digest(self) -> str:
        return sha256(self.to_json().encode()).hexdigest()


def _seed(seed: int) -> None:
    if type(seed) is not int or not 0 <= seed < 2**64:
        raise ValueError("Seed must be an unsigned 64-bit integer")


def _role_change(source: CognitiveConfiguration, old: CapabilityAssignment, new: Position) -> None:
    if new not in source.policy.routing.allowed_positions:
        raise _Rejected(RejectionCode.SCOPE, "Assignment destination outside planning scope")
    # Role changes are only declared candidate compatibility, never a permission grant.
    if old.position != new and not source.policy.allow_role_change:
        raise _Rejected(RejectionCode.ROLE_CHANGE, "Coordinate role changes require explicit research opt-in")


def _scope_edge(source: CognitiveConfiguration, edge: SpatialEdge) -> None:
    limits = source.policy.routing
    if (edge.a not in limits.allowed_positions or edge.b not in limits.allowed_positions
            or edge.kind not in limits.allowed_kinds
            or (limits.allowed_edges is not None and edge.key not in limits.allowed_edges)):
        raise _Rejected(RejectionCode.SCOPE, "Geometric graph edit outside declared planning scope")


def _geometric(source: CognitiveConfiguration, symmetry: CubeSymmetry) -> CognitiveConfiguration:
    # Preserve the M0 conservative role guard unless explicit, declared research
    # compatibility is provided. Every eventual assignment is then revalidated.
    if not source.policy.allow_role_change:
        # M0 checks every occupied position; report a typed rejection instead of
        # loosening the guard or interpreting a rotation as a role grant.
        from ..transforms import IncompatibleTransform
        try:
            validate_role_preserving_transform(symmetry, (a.position for a in source.assignments))
        except IncompatibleTransform as exc:
            raise _Rejected(RejectionCode.ROLE_CHANGE, str(exc)) from exc

    assignments = tuple(replace(a, position=symmetry.apply(a.position)) for a in source.assignments)
    for old,new in zip(source.assignments,assignments):
        _role_change(source,old,new.position)

    old_edges = {e.key: e for e in source.matrix.spatial_edges}
    mapped_edges = {}
    for edge in source.matrix.spatial_edges:
        moved = replace(edge, a=symmetry.apply(edge.a), b=symmetry.apply(edge.b))
        # Never copy evidence, measured/declared nondefault costs, or weight
        # preferences to a different endpoint pair during a coordinate turn.
        if moved.key != edge.key and (edge.evidence_refs or edge.weight_bp != SCALE or edge.cost_units != 1):
            raise _Rejected(RejectionCode.ANNOTATED_EDGE, "Annotated edge cannot be relocated by pure geometry")
        mapped_edges[moved.key] = moved
    for key in old_edges.keys() ^ mapped_edges.keys():
        _scope_edge(source,old_edges[key] if key in old_edges else mapped_edges[key])
    matrix = source.matrix
    mapped = tuple(sorted(mapped_edges.values(),key=lambda e:e.key))
    if mapped != matrix.spatial_edges:
        # Descriptive lineage and evidence references stay attached to their
        # original coordinates; the geometric transform does not rewrite them.
        matrix = matrix.propose_revision(expected_digest=matrix.digest,
                                        spatial_edges=mapped,
                                        relationships=matrix.relationships)
    # Source, target, policy, budget and pattern route are task context, not rotated.
    return _child(source, matrix=matrix, assignments=assignments)


def _child(source: CognitiveConfiguration, **changes) -> CognitiveConfiguration:
    return replace(source, revision=source.revision+1, parent_digest=source.digest, **changes)


class RotorDynamics:
    """Bounded deterministic structural proposals, never an evaluator or activator."""

    @staticmethod
    def propose(source: CognitiveConfiguration, transform: RotorTransform, *,
                expected_digest: str, seed: int) -> RotorProposal:
        if not isinstance(source,CognitiveConfiguration) or not isinstance(transform,RotorTransform):
            raise TypeError("Expected immutable configuration and typed transform")
        _digest(expected_digest)
        _seed(seed)
        source_digest = source.digest

        def reject(code: RejectionCode, detail: str, phase_count: int) -> RotorProposal:
            return RotorProposal(source_digest, transform, seed, ROTOR_PHASES[:phase_count],
                                 ProposalStatus.REJECTED,rejection=code,detail=detail)

        if expected_digest != source_digest:
            return reject(RejectionCode.STALE_SOURCE,"Source configuration digest changed",1)

        try:
            if transform.kind is TransformKind.GEOMETRIC:
                candidate = _geometric(source,transform.symmetry)
            elif transform.kind is TransformKind.REASSIGN:
                matches = [a for a in source.assignments if a.capability_ref == transform.capability_ref]
                if not matches:
                    raise _Rejected(RejectionCode.INVALID_CONFIGURATION,"Cannot add an unassigned capability")
                _role_change(source,matches[0],transform.destination)
                assignments = tuple(replace(a,position=transform.destination) if a == matches[0] else a
                                    for a in source.assignments)
                candidate = _child(source,assignments=assignments)
            else:
                candidate = _child(source,pattern_route=transform.pattern_route)
            if candidate.content_digest == source.content_digest:
                return reject(RejectionCode.NO_CHANGE,"Transformation did not change configuration content",4)
        except _Rejected as exc:
            return reject(exc.code,str(exc),3)
        except SearchBudgetExceeded as exc:
            return reject(RejectionCode.SEARCH_BUDGET,str(exc),4)
        except RouteUnavailable as exc:
            return reject(RejectionCode.ROUTE_UNAVAILABLE,str(exc),4)
        except (ValueError,TypeError) as exc:
            return reject(RejectionCode.INVALID_CONFIGURATION,str(exc),4)

        return RotorProposal(source_digest,transform,seed,ROTOR_PHASES,
                             ProposalStatus.COMPATIBLE,candidate=candidate,
                             detail="Declared compatibility and planning constraints passed; not evaluated or approved")

    @classmethod
    def explore(cls, source: CognitiveConfiguration, transforms: tuple[RotorTransform, ...], *,
                expected_digest: str, seed: int, max_proposals: int) -> tuple[RotorProposal, ...]:
        """Seeded ordering of a finite explicit set; no automatic continuation.

        Every proposal uses the same incumbent. Duplicate candidates are
        explicitly rejected. Budget bounds both supplied set and attempted
        proposals; each attempt has the immutable M1 per-route work budget.
        """
        if not isinstance(source,CognitiveConfiguration):
            raise TypeError("Expected CognitiveConfiguration")
        _digest(expected_digest)
        _seed(seed)
        if not isinstance(transforms,tuple) or not 1 <= len(transforms) <= 64 or any(
            not isinstance(t,RotorTransform) for t in transforms
        ):
            raise ValueError("Provide 1..64 explicit transforms")
        if type(max_proposals) is not int or not 1 <= max_proposals <= 48:
            raise ValueError("Proposal budget must lie in [1, 48]")
        order=list(transforms)
        random.Random(seed).shuffle(order)
        results=[]
        seen=set()
        for transform in order[:max_proposals]:
            result=cls.propose(source,transform,expected_digest=expected_digest,seed=seed)
            if result.candidate is not None:
                key=result.candidate.content_digest
                if key in seen:
                    result=replace(result,status=ProposalStatus.REJECTED,candidate=None,
                                   rejection=RejectionCode.DUPLICATE, duplicate_of=result.candidate.digest,
                                   detail="Equivalent candidate already proposed in this batch")
                else:
                    seen.add(key)
            results.append(result)
        return tuple(results)
