"""Pure TCNA geometry operations (M0); no runtime execution authority."""
from .compatibility import IncompatibleTransform, validate_role_preserving_transform
from .opposition import AXIAL_ANCHORS, opposite, opposing_pairs
from .symmetry import IDENTITY, CubeSymmetry, cube_symmetries

__all__ = [
    "AXIAL_ANCHORS", "IDENTITY", "CubeSymmetry", "IncompatibleTransform",
    "cube_symmetries", "opposite", "opposing_pairs",
    "validate_role_preserving_transform",
]
