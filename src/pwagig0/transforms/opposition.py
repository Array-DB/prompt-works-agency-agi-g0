"""Central reflection and axial anchors, distinct from existing corner rotors."""
from __future__ import annotations

from types import MappingProxyType

from ..geometry import CENTER, ConstructCube, Position

# Axial positions on the structural plane. R1-R4 in matrix.py stay unchanged.
AXIAL_ANCHORS = MappingProxyType({
    "A1": Position(1, 0, 1),
    "A2": Position(1, 2, 1),
    "A3": Position(1, 1, 2),
    "A4": Position(1, 1, 0),
})


def opposite(position: Position) -> Position:
    """Reflect position through G0: O(v) = 2G0 - v.

    This is a coordinate relation, not evidence of functional opposition.
    """
    if not isinstance(position, Position):
        raise TypeError("Opposition requires a canonical Position")
    return Position(*(2 * origin - value for origin, value in zip(CENTER, position.address)))


def opposing_pairs() -> tuple[tuple[Position, Position], ...]:
    """Return all 13 unordered noncentral pairs once, in canonical order."""
    return tuple((position, reflected)
                 for position in ConstructCube().positions
                 if position < (reflected := opposite(position)))
