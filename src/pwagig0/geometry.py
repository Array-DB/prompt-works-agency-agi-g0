"""Self-similar 3x3x3 coordinates and the original Construct Cube's 3x3 face."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product

STAGES = ("input", "process", "output")
LANES = ("tools", "agents", "pipelines")
LAYERS = ("foundation", "structural", "abstract")
CENTER = (1, 1, 1)


@dataclass(frozen=True, order=True)
class Position:
    """Position in a 3x3x3 cube: (layer, stage, lane)."""
    layer: int
    stage: int
    lane: int

    def __post_init__(self) -> None:
        if any(not isinstance(value, int) or isinstance(value, bool) or value not in range(3)
               for value in (self.layer, self.stage, self.lane)):
            raise ValueError("Every coordinate must be 0, 1, or 2")

    @property
    def label(self) -> str:
        return f"{LAYERS[self.layer]}/{STAGES[self.stage]}/{LANES[self.lane]}"

    @property
    def address(self) -> tuple[int, int, int]:
        return (self.layer, self.stage, self.lane)


@dataclass(frozen=True)
class CubeAddress:
    """Recursive address: a cube cell can itself contain a full 3x3x3 cube."""
    path: tuple[Position, ...]

    def __post_init__(self) -> None:
        if not 1 <= len(self.path) <= 3:
            raise ValueError("Recursive cube depth must be 1..3")

    def child(self, position: Position) -> CubeAddress:
        return CubeAddress((*self.path, position))


class ConstructCube:
    """27 distinguishable positions; each of three layers repeats the same 3x3 face."""

    def __init__(self) -> None:
        self.positions = tuple(Position(*p) for p in product(range(3), repeat=3))
        assert len(self.positions) == len(set(self.positions)) == 27

    @staticmethod
    def center() -> Position:
        return Position(*CENTER)

    def face(self, layer: int) -> tuple[Position, ...]:
        if layer not in range(3):
            raise ValueError("Unknown cube layer")
        return tuple(position for position in self.positions if position.layer == layer)

    def child_positions(self, parent: CubeAddress) -> tuple[CubeAddress, ...]:
        return tuple(parent.child(pos) for pos in self.positions)

    def inspect(self) -> dict:
        return {
            "shape": [3, 3, 3], "node_count": 27, "central_node": self.center().label,
            "layers": list(LAYERS), "stages": list(STAGES), "lanes": list(LANES),
            "faces": {layer: [p.label for p in self.face(i)] for i, layer in enumerate(LAYERS)},
            "self_similarity": "each cell may be expanded to another 27-cell cube (depth <= 3)",
        }


@dataclass(frozen=True)
class CubeReport:
    objective: str
    cells: dict[str, dict]
    completed: bool


def execute_cube(objective: str, inputs: dict, processors: dict, validators: dict) -> CubeReport:
    """Execute real host-provided tool/agent/pipeline handlers with fail-closed validation.

    The three layers are architecture projections. Actual computation follows the
    input/process/output stages across the three lanes. No unapproved execution.
    """
    if not isinstance(objective, str) or not objective.strip():
        raise ValueError("Objective is required")
    if any(set(source) != set(LANES) for source in (inputs, processors, validators)):
        raise ValueError("Every lane needs an input, processor and validator")
    if not all(callable(processors[k]) and callable(validators[k]) for k in LANES):
        raise TypeError("Host processors and validators must be callable")
    cells = {}
    for lane in LANES:
        cells[f"input/{lane}"] = {"status": "accepted", "value": inputs[lane]}
    for lane in LANES:
        result = processors[lane](inputs[lane], objective)
        cells[f"process/{lane}"] = {"status": "completed", "value": result}
    for lane in LANES:
        value = cells[f"process/{lane}"]["value"]
        approved = validators[lane](value) is True
        cells[f"output/{lane}"] = {"status": "accepted" if approved else "rejected", "value": value}
    return CubeReport(objective, cells, all(cells[f"output/{l}"]["status"] == "accepted" for l in LANES))
