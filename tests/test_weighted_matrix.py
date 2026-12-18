"""M1: actual finite graph checks, route constraints, versioning and regressions."""
from dataclasses import FrozenInstanceError, replace
from itertools import product
import json
import unittest

from pwagig0.cognition import (
    CandidateRoute, CognitiveRelationship, RelationKind, RouteConstraints,
    RouteUnavailable, SearchBudgetExceeded, SpatialEdge, SpatialKind,
    WeightedCapabilityMatrix,
)
from pwagig0.geometry import ConstructCube, Position
from pwagig0.matrix import NeuralCapabilityMatrix


G0 = ConstructCube.center()
POSITIONS = frozenset(ConstructCube().positions)
AXIS = frozenset({SpatialKind.AXIS})
ALL = frozenset(SpatialKind)
START = Position(0,0,0)
END = Position(2,2,2)


def scope(*, kinds=AXIS, positions=POSITIONS, hops=6, cost=6, states=50_000, via=True, edges=None):
    return RouteConstraints(positions, kinds, hops, cost, states, via, edges)


def edge(a, b, weight=10_000, cost=1):
    return SpatialEdge(a, b, SpatialKind.AXIS, weight, cost)


class TopologyTests(unittest.TestCase):
    def test_exact_axis_and_opt_in_diagonal_counts(self):
        for face, body, expected in ((False,False,(54,0,0)),
                                     (True,False,(54,72,0)),
                                     (False,True,(54,0,32)),
                                     (True,True,(54,72,32))):
            with self.subTest(face=face,body=body):
                graph=WeightedCapabilityMatrix.construct(face_diagonals=face,body_diagonals=body)
                self.assertEqual(len(graph.nodes),27)
                self.assertEqual(tuple(sum(e.kind is kind for e in graph.spatial_edges)
                                       for kind in SpatialKind),expected)
                self.assertEqual(len(graph.spatial_edges),len({e.key for e in graph.spatial_edges}))
                self.assertTrue(all(e.a < e.b and e.weight_bp == 10_000 and e.cost_units == 1
                                    for e in graph.spatial_edges))
        with self.assertRaises(TypeError):
            WeightedCapabilityMatrix.construct(face_diagonals=1)

    def test_invalid_edges_and_duplicate_rejection(self):
        for a,b,kind in ((START,END,SpatialKind.BODY_DIAGONAL),
                         (START,START,SpatialKind.AXIS),
                         (START,G0,SpatialKind.AXIS),
                         (START,Position(0,0,1),SpatialKind.FACE_DIAGONAL),
                         (START,Position(0,0,1),"axis")):
            with self.subTest(a=a,b=b,kind=kind), self.assertRaises(ValueError):
                SpatialEdge(a,b,kind)
        e=edge(START,Position(0,0,1))
        self.assertEqual(e,edge(Position(0,0,1),START))
        with self.assertRaises(ValueError):
            WeightedCapabilityMatrix((e,e))
        for weight,cost in ((-1,1),(10001,1),(True,1),(0.5,1),(10000,0),(10000,True),(10000,-1)):
            with self.subTest(weight=weight,cost=cost), self.assertRaises(ValueError):
                edge(START,Position(0,0,1),weight,cost)

    def test_relationships_are_validated_but_never_routes(self):
        relation=CognitiveRelationship(START,END,RelationKind.OPPOSITION)
        graph=WeightedCapabilityMatrix((),(relation,))
        with self.assertRaises(RouteUnavailable):
            graph.plan(START,END,scope(kinds=ALL,via=False))
        with self.assertRaises(ValueError):
            CognitiveRelationship(START,G0,RelationKind.OPPOSITION)
        with self.assertRaises(ValueError):
            CognitiveRelationship(START,END,RelationKind.INHERITANCE)
        with self.assertRaises(ValueError):
            WeightedCapabilityMatrix((),(relation,relation))
        provenance=CognitiveRelationship(START,END,RelationKind.PROVENANCE,("declared-ref",))
        self.assertEqual(provenance.evidence_refs,("declared-ref",))
        with self.assertRaises(RouteUnavailable):
            WeightedCapabilityMatrix((),(provenance,)).plan(START,END,scope(kinds=ALL,via=False))

    def test_immutable_records_and_graph(self):
        graph=WeightedCapabilityMatrix.construct()
        with self.assertRaises(FrozenInstanceError):
            graph.revision=2
        with self.assertRaises(FrozenInstanceError):
            graph.spatial_edges[0].weight_bp=0
        with self.assertRaises(ValueError):
            WeightedCapabilityMatrix(list(graph.spatial_edges))
        with self.assertRaises(ValueError):
            SpatialEdge(START,Position(0,0,1),SpatialKind.AXIS,evidence_refs=["mutable"])


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.graph=WeightedCapabilityMatrix.construct(face_diagonals=True,body_diagonals=True)

    def test_canonical_json_roundtrip_digest_and_order(self):
        rel=CognitiveRelationship(START,END,RelationKind.INHERITANCE,("z","a"))
        graph=WeightedCapabilityMatrix(tuple(reversed(self.graph.spatial_edges)),(rel,))
        same=WeightedCapabilityMatrix(self.graph.spatial_edges,(rel,))
        self.assertEqual(graph.digest,same.digest)
        self.assertEqual(graph.to_json(),same.to_json())
        loaded=WeightedCapabilityMatrix.from_json(graph.to_json(),expected_digest=graph.digest)
        self.assertEqual(loaded,graph)
        self.assertEqual(loaded.digest,graph.digest)
        self.assertNotIn("execution_approved",graph.to_json())

    def test_tampering_and_schema_fail_closed(self):
        data=json.loads(self.graph.to_json())
        data["spatial_edges"][0]["weight_bp"]=5000
        with self.assertRaises(ValueError):
            WeightedCapabilityMatrix.from_json(json.dumps(data),expected_digest=self.graph.digest)
        for key,value in (("schema","wrong"),("revision",True),("nodes",[]),("unexpected",1)):
            data=json.loads(self.graph.to_json())
            data[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                WeightedCapabilityMatrix.from_json(json.dumps(data))
        text=self.graph.to_json().replace('"revision":1','"revision":1,"revision":1')
        with self.assertRaises(ValueError):
            WeightedCapabilityMatrix.from_json(text)
        data=json.loads(self.graph.to_json())
        data["nodes"][0][0]=False
        with self.assertRaises(ValueError):
            WeightedCapabilityMatrix.from_json(json.dumps(data))
        data=json.loads(self.graph.to_json())
        data["spatial_edges"][0]["evidence_refs"]="not-an-array"
        with self.assertRaises(ValueError):
            WeightedCapabilityMatrix.from_json(json.dumps(data))
        with self.assertRaises(ValueError):
            WeightedCapabilityMatrix.from_json(self.graph.to_json(),expected_digest="not-a-digest")

    def test_invalid_revision_lineage(self):
        for revision,parent in ((1,"0"*64),(2,None),(2,"garbage"),(False,None),(0,None)):
            with self.subTest(revision=revision,parent=parent),self.assertRaises(ValueError):
                WeightedCapabilityMatrix(self.graph.spatial_edges,(),revision,parent)

    def test_aggregate_reference_budget(self):
        # Each edge is individually valid, but the complete snapshot is too large.
        refs=tuple(f"{i:02d}-" + "x"*250 for i in range(64))
        annotated=tuple(replace(e,evidence_refs=refs) for e in self.graph.spatial_edges[:6])
        with self.assertRaises(ValueError):
            WeightedCapabilityMatrix(annotated)

    def test_candidate_revisions_immutable_and_stale_guard(self):
        before=self.graph.digest
        changed=replace(self.graph.spatial_edges[0],weight_bp=4000,evidence_refs=("declared-fixture",))
        child=self.graph.propose_revision(expected_digest=before,
                                        spatial_edges=(changed,*self.graph.spatial_edges[1:]),
                                        relationships=())
        self.assertEqual(child.revision,2)
        self.assertEqual(child.parent_digest,before)
        self.assertEqual(self.graph.digest,before)
        self.assertNotEqual(child.digest,before)
        self.assertEqual(WeightedCapabilityMatrix.from_json(child.to_json(),expected_digest=child.digest),child)
        with self.assertRaises(ValueError):
            child.propose_revision(expected_digest=before,spatial_edges=self.graph.spatial_edges,relationships=())
        with self.assertRaises(ValueError):
            self.graph.propose_revision(expected_digest=before,
                                        spatial_edges=self.graph.spatial_edges,relationships=())


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.axis=WeightedCapabilityMatrix.construct()
        self.full=WeightedCapabilityMatrix.construct(face_diagonals=True,body_diagonals=True)

    def test_all_729_axis_routes_match_legacy_hop_count(self):
        legacy=NeuralCapabilityMatrix()
        for source,target in product(self.axis.nodes,repeat=2):
            with self.subTest(source=source,target=target):
                route=self.axis.plan(source,target,scope())
                self.assertEqual(route.hops,legacy.route(source,target).hops)
                self.assertEqual(route.nodes[0],source)
                self.assertEqual(route.nodes[-1],target)
                self.assertTrue(route.through_g0)
                self.assertEqual(route.total_cost_units,route.hops)
                self.assertEqual(route.total_preference_penalty,0)
                self.assertEqual(route.snapshot_digest,self.axis.digest)
                self.assertFalse(route.execution_approved)

    def test_opt_in_diagonal_reduces_geometric_hops_not_benchmark(self):
        a=self.full.plan(START,END,scope())
        b=self.full.plan(START,END,scope(kinds=ALL,hops=2,cost=2))
        self.assertEqual(a.hops,6)
        self.assertEqual(b.nodes,(START,G0,END))
        self.assertEqual(b.hops,2)
        self.assertTrue(all(e.kind is SpatialKind.BODY_DIAGONAL for e in b.edges))
        self.assertFalse(b.execution_approved)
        with self.assertRaises(RouteUnavailable):
            self.full.plan(START,END,scope(hops=2,cost=2))

    def test_g0_required_and_optional_in_isolated_candidate(self):
        a=Position(0,0,1)
        with self.assertRaises(RouteUnavailable):
            self.axis.plan(START,a,scope(positions=frozenset({START,a}),via=True))
        direct=self.axis.plan(START,a,scope(positions=frozenset({START,a}),via=False,hops=1,cost=1))
        self.assertEqual(direct.nodes,(START,a))
        self.assertFalse(direct.through_g0)
        self.assertFalse(direct.execution_approved)
        self.assertEqual(self.axis.plan(G0,G0,scope(hops=0,cost=0)).nodes,(G0,))
        self.assertEqual(self.axis.plan(START,START,scope()).hops,6)

    def test_scope_and_explicit_edge_allowlist(self):
        a=Position(1,0,1)
        b=Position(1,1,0)
        s=Position(1,0,0)
        allowed=frozenset({tuple(sorted((s,a))),tuple(sorted((a,G0)))})
        route=self.axis.plan(s,G0,scope(edges=allowed,hops=2,cost=2))
        self.assertEqual(route.nodes,(s,a,G0))
        with self.assertRaises(RouteUnavailable):
            self.axis.plan(s,G0,scope(edges=frozenset(),hops=2,cost=2))
        with self.assertRaises(RouteUnavailable):
            self.axis.plan(s,G0,scope(positions=frozenset({s,G0}),hops=2,cost=2))
        with self.assertRaises(ValueError):
            scope(edges=frozenset({(G0,START)}))
        with self.assertRaises(ValueError):
            scope(edges=frozenset({(START,G0)}))
        with self.assertRaises(ValueError):
            scope(positions=frozenset({s,a}),edges=allowed)

    def test_path_preferences_can_change_equal_cost_route(self):
        s=Position(1,0,0)
        a=Position(1,0,1)
        b=Position(1,1,0)
        low=[edge(s,a,1000),edge(a,G0,1000)]
        high=[edge(s,b),edge(b,G0)]
        graph=WeightedCapabilityMatrix(tuple(low+high))
        route=graph.plan(s,G0,scope(hops=2,cost=2))
        self.assertEqual(route.nodes,(s,b,G0))
        self.assertEqual(route.score,20_000)
        self.assertEqual(route.total_preference_penalty,0)

    def test_raw_cost_budget_state_preserves_feasible_alternative(self):
        s=Position(1,0,0); a=Position(1,0,1); b=Position(1,1,0); t=Position(1,1,2)
        graph=WeightedCapabilityMatrix((edge(s,a,cost=2),edge(a,G0),
                                        edge(s,b,0),edge(b,G0,0),edge(G0,t)))
        route=graph.plan(s,t,scope(hops=3,cost=3))
        self.assertEqual(route.nodes,(s,b,G0,t))
        self.assertEqual(route.total_cost_units,3)
        self.assertEqual(route.total_preference_penalty,20_000)
        self.assertEqual(route.score,50_000)
        self.assertEqual(graph.plan(s,t,scope(hops=3,cost=4)).nodes,(s,a,G0,t))

    def test_determinism_and_frozen_candidate(self):
        s=Position(1,0,0)
        a=Position(1,0,1)
        b=Position(1,1,0)
        edges=(edge(s,a), edge(a,G0), edge(s,b), edge(b,G0))
        graph=WeightedCapabilityMatrix(edges)
        reverse=WeightedCapabilityMatrix(tuple(reversed(edges)))
        first=graph.plan(s,G0,scope(hops=2,cost=2))
        self.assertEqual(first.nodes,(s,a,G0))
        self.assertEqual(first,reverse.plan(s,G0,scope(hops=2,cost=2)))
        self.assertIsInstance(first,CandidateRoute)
        with self.assertRaises(FrozenInstanceError):
            first.execution_approved=True

    def test_bounded_weighted_planner_agrees_with_independent_brute_force(self):
        # An asymmetric-cost square with a tail. This reference enumerates
        # walks from scratch instead of using the planner's search state.
        s=Position(1,0,0); a=Position(1,0,1); b=Position(1,1,0); t=Position(1,1,2)
        graph=WeightedCapabilityMatrix((edge(s,a,5000,2),edge(a,G0,7000),
                                        edge(s,b,0),edge(b,G0,2000),edge(G0,t,4000)))
        positions=(s,a,b,G0,t)
        neighbors={p:[] for p in positions}
        for e in graph.spatial_edges:
            neighbors[e.a].append((e.b,e))
            neighbors[e.b].append((e.a,e))

        def oracle(source,target,hops,cost,via):
            solutions=[]
            def visit(path,raw,penalty):
                current=path[-1]
                if current==target and (G0 in path or not via):
                    solutions.append((raw*10_000+penalty,raw,len(path)-1,path))
                if len(path)-1==hops:
                    return
                for n,e in neighbors[current]:
                    if raw+e.cost_units<=cost:
                        visit(path+(n,),raw+e.cost_units,penalty+10_000-e.weight_bp)
            visit((source,),0,0)
            return min(solutions) if solutions else None

        for source,target,hops,cost,via in product(positions,positions,(2,4,5),(2,4,6),(False,True)):
            constraints=scope(positions=frozenset(positions),hops=hops,cost=cost,via=via)
            expected=oracle(source,target,hops,cost,via)
            if expected is None:
                with self.assertRaises(RouteUnavailable):
                    graph.plan(source,target,constraints)
            else:
                result=graph.plan(source,target,constraints)
                self.assertEqual((result.score,result.total_cost_units,result.hops,result.nodes),expected)

    def test_budget_fail_closed(self):
        for constraints in (scope(hops=5),scope(cost=5),scope(hops=0,cost=0)):
            with self.assertRaises(RouteUnavailable):
                self.axis.plan(START,END,constraints)
        with self.assertRaises(SearchBudgetExceeded):
            self.axis.plan(START,END,scope(states=1))
        for kwargs in ({"hops":-1},{"cost":True},{"states":0},{"hops":53},{"states":100001},
                       {"via":1},{"positions":set(POSITIONS)},{"kinds":frozenset({"axis"})}):
            with self.subTest(kwargs=kwargs),self.assertRaises((ValueError,TypeError)):
                scope(**kwargs)
        with self.assertRaises(TypeError):
            self.axis.plan(START,END,None)


if __name__ == "__main__":
    unittest.main()
