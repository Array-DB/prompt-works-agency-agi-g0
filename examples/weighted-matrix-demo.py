"""M1 deterministic offline geometric comparison; no model, tool, or graph activation."""
from itertools import product
import json

from pwagig0.cognition import RouteConstraints, SpatialKind, WeightedCapabilityMatrix
from pwagig0.geometry import Position


def main() -> None:
    summaries = []
    for name, face, body in (
        ("axis-only", False, False),
        ("axis-and-face-diagonal", True, False),
        ("all-local-neighbors", True, True),
    ):
        matrix = WeightedCapabilityMatrix.construct(face_diagonals=face, body_diagonals=body)
        limits = RouteConstraints(frozenset(matrix.nodes), frozenset(SpatialKind), 6, 6)
        routes = [matrix.plan(a,b,limits) for a,b in product(matrix.nodes, repeat=2)]
        example = matrix.plan(Position(0,0,0), Position(2,2,2), limits)
        summaries.append({
            "topology": name,
            "snapshot_digest": matrix.digest,
            "spatial_edges": len(matrix.spatial_edges),
            "ordered_endpoint_pairs": len(routes),
            "mean_hops": sum(r.hops for r in routes)/len(routes),
            "max_hops": max(r.hops for r in routes),
            "mean_states_enqueued": sum(r.states_enqueued for r in routes)/len(routes),
            "example_path": [p.address for p in example.nodes],
            "execution_approved": example.execution_approved,
        })
    print(json.dumps({
        "experiment": "M1 offline geometric routing only",
        "scope": "all canonical positions; through G0; maximum 6 hops/cost units; 50,000 state submissions",
        "weights": "declared equal 10000 basis points; unit edge costs",
        "cognitive_benchmark": False,
        "results": summaries,
    }, indent=2))


if __name__ == "__main__":
    main()
