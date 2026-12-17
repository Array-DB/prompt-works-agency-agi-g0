"""27-node spatial capability routing, recursive cubes, and G0 central nexus."""
from __future__ import annotations

from dataclasses import dataclass
from .geometry import ConstructCube, Position, CubeAddress

ROTOR_ANCHORS = {
    "R1": Position(1, 0, 0), "R2": Position(1, 0, 2),
    "R3": Position(1, 2, 2), "R4": Position(1, 2, 0),
}


@dataclass(frozen=True)
class MatrixRoute:
    source: Position
    target: Position
    nodes: tuple[Position, ...]
    through_g0: bool

    @property
    def hops(self) -> int:
        return len(self.nodes) - 1


class NeuralCapabilityMatrix:
    """Routes through G0 with axis-aligned hops across 3x3x3 coordinates.

    This is a typed graph/router, not a learned tensor or neural network.
    """

    def __init__(self) -> None:
        self.cube = ConstructCube()
        self.nodes = {position: {"layer": position.layer, "stage": position.stage,
                                 "lane": position.lane, "label": position.label}
                      for position in self.cube.positions}

    @staticmethod
    def _walk(a: Position, b: Position) -> list[Position]:
        current = list(a.address)
        path = [a]
        for axis in (0, 1, 2):
            while current[axis] != b.address[axis]:
                current[axis] += 1 if current[axis] < b.address[axis] else -1
                path.append(Position(*current))
        return path

    def route(self, source: Position, target: Position) -> MatrixRoute:
        if source not in self.nodes or target not in self.nodes:
            raise ValueError("Route endpoints must be canonical 3x3x3 positions")
        center = ConstructCube.center()
        incoming = self._walk(source, center)
        outgoing = self._walk(center, target)
        nodes = tuple(incoming + outgoing[1:])
        if len(set(nodes)) != len(nodes):
            # Some source/target pairs overlap on the route via G0; a repeated
            # coordinate is allowed, but not an invalid edge.
            pass
        for a,b in zip(nodes, nodes[1:]):
            if sum(abs(x-y) for x,y in zip(a.address, b.address)) != 1:
                raise AssertionError("Non-adjacent matrix edge")
        return MatrixRoute(source, target, nodes, center in nodes)

    def explain(self) -> dict:
        return {"total_nodes": len(self.nodes), "shape": [3,3,3],
                "center": self.cube.center().label,
                "rotors": {id: pos.label for id,pos in ROTOR_ANCHORS.items()},
                "recursive_depth": 3,
                "routing": "Manhattan-axis hops through G0, no implied permission"}
