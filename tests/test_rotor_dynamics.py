"""M2 proposal contract, immutable graph/configuration and exhaustive compatibility."""
from dataclasses import FrozenInstanceError, replace
import json
import unittest

from pwagig0.cognition import (
    CapabilityAssignment, CapabilityContract, CognitiveConfiguration, ConfigurationPolicy,
    CognitiveRelationship, ProposalStatus, RejectionCode, RelationKind, RotorDynamics,
    RotorProposal, RotorTransform, RouteConstraints, SpatialEdge, SpatialKind,
    TransformKind, WeightedCapabilityMatrix,
)
from pwagig0.geometry import ConstructCube, Position
from pwagig0.rotor import ROTOR_PHASES
from pwagig0.transforms import AXIAL_ANCHORS, CubeSymmetry, IDENTITY, cube_symmetries

G0=ConstructCube.center()
ALL=frozenset(ConstructCube().positions)
A1=AXIAL_ANCHORS["A1"]
A2=AXIAL_ANCHORS["A2"]
A4=AXIAL_ANCHORS["A4"]
QUARTER=CubeSymmetry(((1,0,0),(0,0,1),(0,-1,0)))
IDENT=CubeSymmetry(IDENTITY)
PATTERNS=("planning","rag","reflection")
ALLOWED=frozenset((*PATTERNS,"tool_use","critic_reviewer","least_privilege"))


def config(*, matrix=None, assignments=None, contracts=None, allow_role_change=False,
           positions=ALL, source=G0, target=G0, max_operations=18,
           route=PATTERNS, states=50_000):
    if matrix is None:
        matrix=WeightedCapabilityMatrix.construct()
    if assignments is None:
        assignments=(CapabilityAssignment("fixture@1",A4),)
    if contracts is None:
        contracts=(CapabilityContract("fixture@1",frozenset({A4,A1})),)
    policy=ConfigurationPolicy(RouteConstraints(positions,frozenset({SpatialKind.AXIS}),
                                               6,6,max_states=states),contracts,ALLOWED,
                               max_operations,allow_role_change)
    return CognitiveConfiguration(matrix,assignments,route,source,target,policy)


def proposal(x,t,seed=369):
    return RotorDynamics.propose(x,t,expected_digest=x.digest,seed=seed)


def geometric(symmetry):
    return RotorTransform(TransformKind.GEOMETRIC,symmetry=symmetry)


def reassign(ref,position):
    return RotorTransform(TransformKind.REASSIGN,capability_ref=ref,destination=position)


def recompose(route):
    return RotorTransform(TransformKind.RECOMPOSE,pattern_route=route)


class ConfigurationTests(unittest.TestCase):
    def test_digest_deterministic_and_serializes_actual_plan(self):
        x=config(); y=config()
        self.assertEqual(x.digest,y.digest)
        self.assertEqual(x.content_digest,y.content_digest)
        payload=json.loads(x.to_json())
        self.assertEqual(payload["matrix"]["schema"],"tcna-weighted-matrix-v1")
        self.assertEqual(payload["spatial_route"]["nodes"],[[1,1,1]])
        self.assertEqual(payload["policy"]["max_pattern_operations"],18)
        self.assertFalse(payload["execution_approved"])
        self.assertEqual(x.pattern_operations,18)
        with self.assertRaises(FrozenInstanceError):
            x.execution_approved=True
        with self.assertRaises(FrozenInstanceError):
            x.assignments[0].position=A1

    def test_contract_catalog_and_assignment_validation(self):
        a,b=CapabilityAssignment("a@1",A1),CapabilityAssignment("b@1",A4)
        ca=CapabilityContract("a@1",frozenset({A1}))
        cb=CapabilityContract("b@1",frozenset({A4}))
        x=config(assignments=(a,b),contracts=(ca,cb))
        y=config(assignments=(b,a),contracts=(cb,ca))
        self.assertEqual(x.digest,y.digest)
        for assignments,contracts in (
            ((a,a),(ca,cb)), ((a,replace(b,position=A1)),(ca,cb)),
            ((replace(a,position=A2),),(ca,)), ((a,),(cb,)),
            ((a,),(ca,ca)),
        ):
            with self.subTest(assignments=assignments,contracts=contracts),self.assertRaises(ValueError):
                config(assignments=assignments,contracts=contracts)
        with self.assertRaises(ValueError):
            CapabilityContract("fixture",set([A1]))
        with self.assertRaises(ValueError):
            config(positions=frozenset({A4,G0}))

    def test_pattern_contract_and_operation_budgets(self):
        for route in (("rag","planning"),("planning","rag","rag"),
                      ("planning","rag","not-canonical"),
                      ("planning","rag","multi_agent"),
                      ("planning","rag","reflection","tool_use","critic_reviewer","least_privilege")):
            with self.subTest(route=route),self.assertRaises(ValueError):
                config(route=route)
        six=("planning","rag","reflection","tool_use","critic_reviewer","least_privilege")
        self.assertEqual(config(route=six,max_operations=36).pattern_operations,36)

    def test_configuration_lineage_validation(self):
        x=config()
        for revision,digest in ((2,None),(1,"0"*64),(False,None),(2,"bad")):
            with self.subTest(revision=revision,digest=digest),self.assertRaises(ValueError):
                replace(x,revision=revision,parent_digest=digest)


class RotorTests(unittest.TestCase):
    def test_quarter_turn_requires_opt_in_and_explicit_compatible_slot(self):
        x=config()
        rejected=proposal(x,geometric(QUARTER))
        self.assertEqual(rejected.rejection,RejectionCode.ROLE_CHANGE)
        self.assertIsNone(rejected.candidate)
        opted=config(allow_role_change=True)
        result=proposal(opted,geometric(QUARTER))
        self.assertEqual(result.status,ProposalStatus.COMPATIBLE)
        self.assertEqual(result.candidate.assignments[0].position,A1)
        self.assertEqual(result.candidate.parent_digest,opted.digest)
        self.assertEqual(result.candidate.revision,2)
        self.assertEqual(result.candidate.policy,opted.policy)
        self.assertEqual(result.phases,ROTOR_PHASES)
        self.assertFalse(result.execution_approved)
        self.assertFalse(result.candidate.execution_approved)
        self.assertEqual(opted.assignments[0].position,A4)
        self.assertEqual(json.loads(result.to_json())["candidate_digest"],result.candidate.digest)

    def test_all_48_symmetries_against_two_compatible_slots(self):
        x=config(allow_role_change=True)
        counts={code:0 for code in (ProposalStatus.COMPATIBLE,RejectionCode.NO_CHANGE,
                                    RejectionCode.INVALID_CONFIGURATION)}
        for transform in cube_symmetries():
            result=proposal(x,geometric(transform))
            target=transform.apply(A4)
            if target == A1:
                self.assertEqual(result.status,ProposalStatus.COMPATIBLE)
                self.assertEqual(result.candidate.assignments[0].position,A1)
                counts[ProposalStatus.COMPATIBLE]+=1
            elif target == A4:
                self.assertEqual(result.rejection,RejectionCode.NO_CHANGE)
                counts[RejectionCode.NO_CHANGE]+=1
            else:
                self.assertEqual(result.rejection,RejectionCode.INVALID_CONFIGURATION)
                counts[RejectionCode.INVALID_CONFIGURATION]+=1
        self.assertEqual(list(counts.values()),[8,8,32])

    def test_identity_noop_and_stale_digest(self):
        x=config()
        before=x.digest
        result=proposal(x,geometric(IDENT))
        self.assertEqual(result.rejection,RejectionCode.NO_CHANGE)
        result=RotorDynamics.propose(x,geometric(IDENT),expected_digest="0"*64,seed=369)
        self.assertEqual(result.rejection,RejectionCode.STALE_SOURCE)
        self.assertEqual(result.phases,ROTOR_PHASES[:1])
        self.assertIsNone(result.candidate)
        self.assertEqual(x.digest,before)

    def test_reassignment_only_existing_declared_capability(self):
        x=config(allow_role_change=True)
        result=proposal(x,reassign("fixture@1",A1))
        self.assertEqual(result.candidate.assignments[0].position,A1)
        self.assertEqual(proposal(x,reassign("unknown@1",A1)).rejection,
                         RejectionCode.INVALID_CONFIGURATION)
        self.assertEqual(proposal(x,reassign("fixture@1",A2)).rejection,
                         RejectionCode.INVALID_CONFIGURATION)
        self.assertEqual(proposal(x,reassign("fixture@1",A4)).rejection,RejectionCode.NO_CHANGE)
        self.assertEqual(proposal(config(),reassign("fixture@1",A1)).rejection,
                         RejectionCode.ROLE_CHANGE)

    def test_reassignment_rejects_occupied_destination(self):
        x=config(allow_role_change=True,
                 assignments=(CapabilityAssignment("a@1",A4),CapabilityAssignment("b@1",A1)),
                 contracts=(CapabilityContract("a@1",frozenset({A1,A4})),
                            CapabilityContract("b@1",frozenset({A1}))))
        result=proposal(x,reassign("a@1",A1))
        self.assertEqual(result.rejection,RejectionCode.INVALID_CONFIGURATION)
        self.assertIsNone(result.candidate)

    def test_recomposition_enforces_allowlist_and_budget(self):
        x=config()
        route=("rag","planning","tool_use")
        result=proposal(x,recompose(route))
        self.assertEqual(result.status,ProposalStatus.COMPATIBLE)
        self.assertEqual(result.candidate.pattern_route,route)
        self.assertEqual(result.candidate.assignments,x.assignments)
        self.assertEqual(result.candidate.matrix.digest,x.matrix.digest)
        self.assertEqual(result.candidate.pattern_operations,18)
        for invalid in (("rag","planning"),("rag","rag","planning"),
                        ("planning","rag","multi_agent"),
                        ("planning","rag","reflection","tool_use","critic_reviewer","least_privilege")):
            self.assertEqual(proposal(x,recompose(invalid)).rejection,
                             RejectionCode.INVALID_CONFIGURATION)
        self.assertEqual(proposal(x,recompose(PATTERNS)).rejection,RejectionCode.NO_CHANGE)

    def test_geometry_transform_remaps_only_neutral_spatial_topology(self):
        e=SpatialEdge(A4,G0,SpatialKind.AXIS)
        rel=CognitiveRelationship(A4,A2,RelationKind.PROVENANCE,("declared/ref",))
        x=config(matrix=WeightedCapabilityMatrix((e,),(rel,)),
                 assignments=(CapabilityAssignment("fixture@1",G0),),
                 contracts=(CapabilityContract("fixture@1",frozenset({G0})),))
        result=proposal(x,geometric(QUARTER))
        self.assertEqual(result.status,ProposalStatus.COMPATIBLE)
        candidate=result.candidate
        self.assertEqual(candidate.matrix.spatial_edges,(SpatialEdge(A1,G0,SpatialKind.AXIS),))
        self.assertEqual(candidate.matrix.relationships,x.matrix.relationships)
        self.assertEqual(candidate.matrix.parent_digest,x.matrix.digest)
        self.assertEqual(candidate.matrix.revision,2)
        self.assertEqual(candidate.source,x.source)
        self.assertEqual(candidate.target,x.target)
        self.assertEqual(x.matrix.spatial_edges,(e,))

    def test_annotated_edges_are_not_relocated(self):
        for kwargs in ({"evidence_refs":("declared",)},{"weight_bp":8000},{"cost_units":2}):
            e=SpatialEdge(A4,G0,SpatialKind.AXIS,**kwargs)
            x=config(matrix=WeightedCapabilityMatrix((e,)),
                     assignments=(CapabilityAssignment("fixture@1",G0),),
                     contracts=(CapabilityContract("fixture@1",frozenset({G0})),))
            result=proposal(x,geometric(QUARTER))
            self.assertEqual(result.rejection,RejectionCode.ANNOTATED_EDGE)
            self.assertIsNone(result.candidate)

    def test_geometry_edits_must_remain_in_declared_scope(self):
        x=config(matrix=WeightedCapabilityMatrix((SpatialEdge(A4,G0,SpatialKind.AXIS),)),
                 positions=frozenset({A4,G0}),
                 assignments=(CapabilityAssignment("fixture@1",G0),),
                 contracts=(CapabilityContract("fixture@1",frozenset({G0})),))
        result=proposal(x,geometric(QUARTER))
        self.assertEqual(result.rejection,RejectionCode.SCOPE)

    def test_geometric_candidate_must_preserve_actual_feasible_task_route(self):
        x=config(matrix=WeightedCapabilityMatrix((SpatialEdge(A4,G0,SpatialKind.AXIS),)),
                 assignments=(CapabilityAssignment("fixture@1",G0),),
                 contracts=(CapabilityContract("fixture@1",frozenset({G0})),), source=A4,target=G0)
        result=proposal(x,geometric(QUARTER))
        self.assertEqual(result.rejection,RejectionCode.ROUTE_UNAVAILABLE)
        self.assertEqual(x.spatial_route.nodes,(A4,G0))
        self.assertIsNone(result.candidate)

    def test_candidate_search_budget_exhaustion_is_a_rejection(self):
        a3=AXIAL_ANCHORS["A3"]
        graph=WeightedCapabilityMatrix((SpatialEdge(A4,G0,SpatialKind.AXIS),
                                        SpatialEdge(a3,G0,SpatialKind.AXIS),
                                        SpatialEdge(a3,Position(1,0,2),SpatialKind.AXIS)))
        x=config(matrix=graph,assignments=(CapabilityAssignment("fixture@1",G0),),
                 contracts=(CapabilityContract("fixture@1",frozenset({G0})),),
                 source=A4,target=G0,states=2)
        flip_lane=CubeSymmetry(((1,0,0),(0,1,0),(0,0,-1)))
        result=proposal(x,geometric(flip_lane))
        self.assertEqual(result.rejection,RejectionCode.SEARCH_BUDGET)
        self.assertIsNone(result.candidate)
        self.assertEqual(x.spatial_route.nodes,(A4,G0))

    def test_seeded_batch_bounded_deterministic_deduplicated(self):
        x=config(allow_role_change=True)
        options=(geometric(QUARTER),reassign("fixture@1",A1),
                 recompose(("rag","planning","tool_use")),geometric(IDENT))
        first=RotorDynamics.explore(x,options,expected_digest=x.digest,seed=369,max_proposals=4)
        repeat=RotorDynamics.explore(x,options,expected_digest=x.digest,seed=369,max_proposals=4)
        self.assertEqual(first,repeat)
        self.assertEqual(len(first),4)
        self.assertEqual(sum(r.status is ProposalStatus.COMPATIBLE for r in first),2)
        duplicates=[r for r in first if r.rejection is RejectionCode.DUPLICATE]
        self.assertEqual(len(duplicates),1)
        self.assertIn(duplicates[0].duplicate_of,[r.candidate_digest for r in first if r.candidate])
        self.assertTrue(all(r.source_digest==x.digest and not r.execution_approved for r in first))
        bounded=RotorDynamics.explore(x,options,expected_digest=x.digest,seed=369,max_proposals=2)
        self.assertEqual(bounded,first[:2])

    def test_invalid_transforms_and_batch_limits(self):
        x=config()
        for limit in (0,49,True):
            with self.subTest(limit=limit),self.assertRaises(ValueError):
                RotorDynamics.explore(x,(geometric(IDENT),),expected_digest=x.digest,
                                      seed=369,max_proposals=limit)
        for seed in (-1,2**64,True):
            with self.subTest(seed=seed),self.assertRaises(ValueError):
                proposal(x,geometric(IDENT),seed=seed)
        with self.assertRaises(ValueError):
            RotorDynamics.explore(x,(geometric(IDENT),)*65,expected_digest=x.digest,
                                  seed=369,max_proposals=1)
        with self.assertRaises(ValueError):
            RotorTransform(TransformKind.GEOMETRIC,symmetry=IDENT,capability_ref="bad")
        with self.assertRaises(ValueError):
            RotorTransform(TransformKind.RECOMPOSE,pattern_route=["planning"])
        with self.assertRaises(ValueError):
            RotorTransform(TransformKind.REASSIGN,capability_ref="fixture@1")

    def test_proposal_record_rejects_invalid_status_and_never_approves(self):
        x=config(allow_role_change=True)
        r=proposal(x,reassign("fixture@1",A1))
        self.assertIsInstance(r,RotorProposal)
        with self.assertRaises(ValueError):
            replace(r,status=ProposalStatus.REJECTED,rejection=RejectionCode.DUPLICATE)
        with self.assertRaises(ValueError):
            replace(r,source_digest="0"*64)
        with self.assertRaises(FrozenInstanceError):
            r.execution_approved=True
        self.assertFalse(json.loads(r.to_json())["execution_approved"])


if __name__ == "__main__":
    unittest.main()
