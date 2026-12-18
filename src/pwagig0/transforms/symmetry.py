"""Finite cube symmetries; pure geometry, never execution or authorization."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import permutations, product

from ..geometry import CENTER, Position

Row = tuple[int, int, int]
Matrix = tuple[Row, Row, Row]
IDENTITY: Matrix = ((1, 0, 0), (0, 1, 0), (0, 0, 1))


@dataclass(frozen=True)
class CubeSymmetry:
    """A signed permutation matrix acting on coordinates centered at G0.

    A row identifies which input coordinate and sign supply that output
    coordinate. These are geometric candidates, not a change to an agent,
    pipeline, capability registration, or permission.
    """

    matrix: Matrix

    def __post_init__(self) -> None:
        m = self.matrix
        if not isinstance(m, tuple) or len(m) != 3:
            raise ValueError("Symmetry must be a tuple of three rows")
        if any(not isinstance(row, tuple) or len(row) != 3 for row in m):
            raise ValueError("Each symmetry row must have three entries")
        if any(type(value) is not int or value not in (-1, 0, 1)
               for row in m for value in row):
            raise ValueError("Symmetry entries must be integers -1, 0, or 1")
        if any(sum(value != 0 for value in row) != 1 for row in m):
            raise ValueError("Each row must contain exactly one signed unit")
        if any(sum(m[row][col] != 0 for row in range(3)) != 1 for col in range(3)):
            raise ValueError("Each column must contain exactly one signed unit")

    @property
    def determinant(self) -> int:
        """+1 for proper rotations; -1 for orientation-reversing symmetries."""
        a, b, c = self.matrix
        return (a[0] * (b[1] * c[2] - b[2] * c[1])
                - a[1] * (b[0] * c[2] - b[2] * c[0])
                + a[2] * (b[0] * c[1] - b[1] * c[0]))

    @property
    def is_rotation(self) -> bool:
        return self.determinant == 1

    def apply(self, position: Position) -> Position:
        """Return G0 + M(position - G0), as a validated Position."""
        if not isinstance(position, Position):
            raise TypeError("Symmetry requires a canonical Position")
        centered = tuple(value - origin for value, origin in zip(position.address, CENTER))
        return Position(*(origin + sum(coefficient * value
                                      for coefficient, value in zip(row, centered))
                          for origin, row in zip(CENTER, self.matrix)))

    def inverse(self) -> CubeSymmetry:
        """Signed permutation matrices are orthogonal; inverse = transpose."""
        return CubeSymmetry(tuple(tuple(self.matrix[j][i] for j in range(3))
                                  for i in range(3)))

    def compose(self, other: CubeSymmetry) -> CubeSymmetry:
        """Return self after other (self ∘ other), i.e. matrix self * other."""
        if not isinstance(other, CubeSymmetry):
            raise TypeError("Composition requires another CubeSymmetry")
        return CubeSymmetry(tuple(
            tuple(sum(self.matrix[i][k] * other.matrix[k][j] for k in range(3))
                  for j in range(3))
            for i in range(3)
        ))


def cube_symmetries(*, proper_only: bool = False) -> tuple[CubeSymmetry, ...]:
    """Enumerate the 48 signed permutations, or their 24 proper rotations.

    Enumeration order is deterministic, identity first. No cube expansion,
    tool execution, graph mutation, or candidate activation occurs.
    """
    if type(proper_only) is not bool:
        raise TypeError("proper_only must be a bool")
    transforms = []
    for order in permutations(range(3)):
        for signs in product((1, -1), repeat=3):
            matrix = tuple(tuple(signs[row] if col == order[row] else 0
                                 for col in range(3)) for row in range(3))
            symmetry = CubeSymmetry(matrix)
            if not proper_only or symmetry.is_rotation:
                transforms.append(symmetry)
    return tuple(transforms)
