"""Conservative M0 guard separating position mathematics from configuration roles."""
from __future__ import annotations

from collections.abc import Iterable

from ..geometry import Position
from .symmetry import CubeSymmetry


class IncompatibleTransform(ValueError):
    """A geometric candidate violates the requested role-preservation contract."""


def validate_role_preserving_transform(
    symmetry: CubeSymmetry,
    positions: Iterable[Position],
    *,
    preserve_layer: bool = True,
) -> tuple[tuple[Position, Position], ...]:
    """Check a pure candidate mapping without executing it.

    Stage and lane must stay unchanged. Layer must also stay unchanged by
    default; opting out permits *only mathematical inspection* of a
    layer transition. This function does not grant authorization or validate
    actual executable handler assignments. Future configuration contracts must
    independently check those requirements.
    """
    if not isinstance(symmetry, CubeSymmetry):
        raise TypeError("Expected CubeSymmetry")
    if type(preserve_layer) is not bool:
        raise TypeError("preserve_layer must be a bool")
    sources = tuple(positions)
    if not sources:
        raise ValueError("At least one occupied position is required")
    if any(not isinstance(source, Position) for source in sources):
        raise TypeError("Every source must be a canonical Position")
    if len(set(sources)) != len(sources):
        raise ValueError("Occupied positions must be unique")
    mapping = []
    for source in sources:
        target = symmetry.apply(source)
        if (source.stage != target.stage or source.lane != target.lane
                or (preserve_layer and source.layer != target.layer)):
            raise IncompatibleTransform(f"Role-changing candidate: {source.label} -> {target.label}")
        mapping.append((source, target))
    return tuple(mapping)
