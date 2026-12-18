"""M2: reproducible finite geometry proposal experiment, not cognitive benchmark."""
from collections import Counter
import json

from pwagig0.cognition import (
    CapabilityAssignment, CapabilityContract, CognitiveConfiguration, ConfigurationPolicy,
    ProposalStatus, RotorDynamics, RotorTransform, RouteConstraints, SpatialKind,
    TransformKind, WeightedCapabilityMatrix,
)
from pwagig0.transforms import AXIAL_ANCHORS, CubeSymmetry, cube_symmetries


def main() -> None:
    matrix = WeightedCapabilityMatrix.construct()
    a4,a1 = AXIAL_ANCHORS["A4"],AXIAL_ANCHORS["A1"]
    policy = ConfigurationPolicy(
        routing=RouteConstraints(frozenset(matrix.nodes), frozenset({SpatialKind.AXIS}), 6, 6),
        contracts=(CapabilityContract("synthetic-fixture@1", frozenset({a4,a1})),),
        allowed_patterns=frozenset({"planning","rag","reflection"}),
        max_pattern_operations=18,
        allow_role_change=True,
    )
    source=CognitiveConfiguration(matrix,(CapabilityAssignment("synthetic-fixture@1",a4),),
                                  ("planning","rag","reflection"),a4,a1,policy)
    expected=source.digest
    transforms=tuple(RotorTransform(TransformKind.GEOMETRIC,symmetry=s) for s in cube_symmetries())
    # Count each transform independently before batch deduplication.
    individual=[RotorDynamics.propose(source,t,expected_digest=expected,seed=369) for t in transforms]
    batch=RotorDynamics.explore(source,transforms,expected_digest=expected,seed=369,max_proposals=48)
    quarter=RotorTransform(TransformKind.GEOMETRIC,symmetry=CubeSymmetry(((1,0,0),(0,0,1),(0,-1,0))))
    example=RotorDynamics.propose(source,quarter,expected_digest=expected,seed=369)

    def counts(results):
        return dict(sorted(Counter("compatible_candidate" if r.status is ProposalStatus.COMPATIBLE
                                   else r.rejection.value for r in results).items()))

    print(json.dumps({
        "experiment":"M2 declared compatibility on one synthetic capability reference",
        "source_digest":expected,
        "source_unchanged":source.digest==expected,
        "seed":369,
        "independent_proposals":counts(individual),
        "batch_deduplicated_proposals":counts(batch),
        "quarter_turn_assignment_before":a4.address,
        "quarter_turn_assignment_after":example.candidate.assignments[0].position.address,
        "quarter_turn_record":json.loads(example.to_json()),
        "cognitive_benchmark":False,
        "execution_approved":False,
    },indent=2))


if __name__=="__main__":
    main()
