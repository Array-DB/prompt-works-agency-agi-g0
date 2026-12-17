"""Offline unit and integration tests; no network, providers or shell execution."""
from __future__ import annotations

from dataclasses import asdict
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import zipfile

from pwagig0.geometry import ConstructCube, Position, CubeAddress, execute_cube
from pwagig0.matrix import NeuralCapabilityMatrix, ROTOR_ANCHORS
from pwagig0.patterns import PatternEngine, CANONICAL, STRATEGIES
from pwagig0.rotor import Case, EffectoMotor, exact, folded, assemble_talent_genome
from pwagig0.talents import discover_talent, PatternTrace, discover_pattern_routes
from pwagig0.evidence import EvidenceLedger, check_evidence_gate
from pwagig0.graph import CapabilityGraph, Node, Edge
from pwagig0.capabilities import (CapabilityPackage, CapabilityRegistry, export_package,
                                  import_package, transfer_capability)
from pwagig0.compiler import CognitiveCompiler, PASSES, IR_FIELDS, FACTORY_STAGES
from pwagig0.bridge import dispatch
from pwagig0.adapters import ingest_agency_cube, ingest_agency_rotor, inspect_agi_g0_module
from pwagig0.demo import demo_transfer, DEVELOPMENT, VALIDATION, DEMO_ROUTE


class GeometryTests(unittest.TestCase):
    def test_self_similarity_and_center(self):
        cube = ConstructCube()
        self.assertEqual(len(cube.positions), 27)
        self.assertEqual([len(cube.face(i)) for i in range(3)], [9,9,9])
        self.assertEqual(cube.center().label, 'structural/process/agents')
        nested = cube.child_positions(CubeAddress((cube.center(),)))
        self.assertEqual(len(nested),27)
        self.assertEqual(len(set(nested)),27)
        self.assertEqual(len(cube.child_positions(nested[0])), 27)
        with self.assertRaises(ValueError):
            cube.child_positions(CubeAddress((cube.center(), cube.center(), cube.center())))

    def test_reject_invalid_coordinate(self):
        for coords in ((-1,1,1),(3,1,1),(True,1,1)):
            with self.assertRaises(ValueError): Position(*coords)

    def test_matrix_routes_all_rotors_through_g0(self):
        matrix = NeuralCapabilityMatrix()
        self.assertEqual(len(matrix.nodes),27)
        self.assertEqual(len(ROTOR_ANCHORS),4)
        for source in ROTOR_ANCHORS.values():
            for target in ROTOR_ANCHORS.values():
                route = matrix.route(source,target)
                self.assertTrue(route.through_g0)
                for a,b in zip(route.nodes,route.nodes[1:]):
                    self.assertEqual(sum(abs(i-j) for i,j in zip(a.address,b.address)), 1)

    def test_cube_requires_complete_handlers(self):
        with self.assertRaises(ValueError):
            execute_cube('task', {'tools': []}, {}, {})
        sample = dict.fromkeys(('tools','agents','pipelines'), 1)
        no = {k: (lambda v,obj: v) for k in sample}
        verdict = {k: (lambda v: False) for k in sample}
        self.assertFalse(execute_cube('task',sample,no,verdict).completed)


class PatternTests(unittest.TestCase):
    def test_24_canonical_six_operations(self):
        self.assertEqual(len(CANONICAL),24)
        self.assertEqual(len(set(CANONICAL)),24)
        self.assertTrue(all(len(v)==6 for v in STRATEGIES.values()))
        for route_length in (3,6,9):
            self.assertEqual(len(PatternEngine().compose(list(CANONICAL[:route_length]))), route_length)

    def test_every_canonical_pattern_runs_via_explicit_host_handlers(self):
        engine = PatternEngine()
        operations = {op for strategy in STRATEGIES.values() for op in strategy}
        handlers = {op: (lambda state, pattern, op=op: {
            'operation': op, 'pattern': pattern,
            'objective': state['objective']}) for op in operations}
        executed = 0
        for index in range(0, 24, 3):
            route = list(CANONICAL[index:index + 3])
            report = engine.execute(route, {'objective': 'Test all canonical patterns'},
                                    handlers, lambda _pattern, outputs: len(outputs) == 6)
            self.assertTrue(report.completed)
            executed += report.executed_operations
        self.assertEqual(executed, 24 * 6)

    def test_enforce_only_369(self):
        for length in (0,1,2,4,5,7,8,10,24):
            with self.subTest(length=length), self.assertRaises(ValueError):
                PatternEngine().compose(list(CANONICAL[:length]))
        with self.assertRaises(ValueError):
            PatternEngine().compose(['planning'] * 3)
        with self.assertRaises(ValueError):
            PatternEngine().compose(['planning','rag','not-canonical'])

    def test_pattern_engine_requires_real_host_handlers_and_validation(self):
        route = list(CANONICAL[:3])
        engine = PatternEngine()
        with self.assertRaises(PermissionError):
            engine.execute(route, {'objective':'task'}, {}, lambda _p,_o: True)
        operations = {op for pattern in route for op in STRATEGIES[pattern]}
        handlers = {op: (lambda state, name, op=op: {'operation':op,'pattern':name}) for op in operations}
        report = engine.execute(route, {'objective':'task'}, handlers, lambda _p, items: len(items)==6)
        self.assertTrue(report.completed)
        self.assertEqual(report.executed_operations, 18)
        fail = engine.execute(route, {'objective':'task'}, handlers, lambda _p, items: False)
        self.assertFalse(fail.completed)
        self.assertEqual(len(fail.results),1)


class RotorTalentTests(unittest.TestCase):
    def test_effecto_candidate_benchmark(self):
        report = EffectoMotor().evaluate(DEVELOPMENT, VALIDATION)
        self.assertEqual(report.status,'candidate')
        self.assertGreater(report.gain,0)
        self.assertEqual(len(report.phases),4)

    def test_overlap_rejected(self):
        with self.assertRaises(ValueError): EffectoMotor().evaluate(DEVELOPMENT, DEVELOPMENT)

    def test_talent_genome_never_self_promotes(self):
        genome = assemble_talent_genome('precision', evidence=('a','b','c'), fitness_score=1)
        self.assertEqual(genome.verification_status,'candidate_review_required')
        self.assertEqual(len(asdict(genome)),9)
        with self.assertRaises(ValueError):
            assemble_talent_genome('precision',evidence=('a','a'),fitness_score=.8)

    def test_discover_talent_development_only(self):
        report = discover_talent(tools={'exact':exact,'folded':folded},
                                 development=DEVELOPMENT,validation=VALIDATION)
        self.assertIn(report.status,('candidate','rejected'))
        self.assertFalse(report.approved)
        with self.assertRaises(ValueError):
            discover_talent(tools={'exact':exact,'folded':folded}, development=DEVELOPMENT,validation=DEVELOPMENT)

    def test_discover_route_support_distinct_datasets(self):
        route = DEMO_ROUTE
        traces = [PatternTrace(route,'same',1.,True) for _ in range(5)]
        self.assertEqual(discover_pattern_routes(traces),[])
        traces += [PatternTrace(route,'new-a',.9,True),PatternTrace(route,'new-b',.9,True)]
        self.assertEqual(len(discover_pattern_routes(traces)),1)


class LedgerGraphTests(unittest.TestCase):
    def test_append_tamper_detection(self):
        with TemporaryDirectory() as root:
            path = Path(root)/'evidence.jsonl'
            ledger = EvidenceLedger(path)
            row = ledger.append(capability_ref='example@1',kind='validation',dataset_id='d',
                                source='s',reviewer='r',outcome='passed',metrics={'accuracy':1})
            self.assertEqual(ledger.find(row.id).id,row.id)
            path.write_text(path.read_text().replace('"accuracy":1','"accuracy":0'))
            with self.assertRaises(ValueError): ledger.records()

    def test_graph_requires_edge_endpoints_and_verification(self):
        with TemporaryDirectory() as root:
            graph = CapabilityGraph(Path(root)/'graph.json')
            graph.add_node(Node('cap','capability','Cap',{}))
            with self.assertRaises(ValueError): graph.add_edge(Edge('cap','not-there','uses'))
            graph.add_node(Node('evidence','evidence','Evidence',{}))
            with self.assertRaises(ValueError): graph.add_edge(Edge('cap','evidence','verifies'))
            graph.add_edge(Edge('cap','evidence','verifies',('record-id',)))
            graph.save()
            self.assertEqual(len(CapabilityGraph(graph.path).edges),1)


class CompilerTests(unittest.TestCase):
    def test_nine_passes_and_nine_sections(self):
        self.assertEqual(len(PASSES),len(IR_FIELDS))
        self.assertEqual(len(FACTORY_STAGES),9)
        report = CognitiveCompiler().compile(objective='Example',inputs={},constraints={},
            operations=[{'id':'one','action':'read'},{'id':'two','action':'compare','depends_on':['one']}],
            patterns=DEMO_ROUTE,evidence_refs=('evidence',),outputs=[],
            verification={'passed':True},provenance={'source':'fixture'})
        self.assertEqual(len(report.pass_report),9)
        self.assertEqual(len(report.ir),9)
        self.assertEqual(len(report.ir['dependencies']),1)

    def test_dependency_cycle_rejected(self):
        with self.assertRaises(ValueError):
            CognitiveCompiler().compile(objective='Bad',inputs={},constraints={},
                operations=[{'id':'one','action':'read','depends_on':['two']},
                            {'id':'two','action':'write','depends_on':['one']}],
                patterns=DEMO_ROUTE,evidence_refs=('evidence',),outputs=[],
                verification={'passed':True},provenance={})


class TransferTests(unittest.TestCase):
    def test_end_to_end_and_zip_contract(self):
        with TemporaryDirectory() as root:
            result = demo_transfer(root)
            self.assertEqual(result['cube'],[3,3,3])
            self.assertEqual(result['pattern_count'],24)
            self.assertEqual(result['pattern_operations_executed'],36)
            self.assertEqual(result['transferred_capability'],'contextual-normalization@2')
            self.assertEqual(result['compiled_passes'],9)
            self.assertEqual(result['factory_stages'],9)
            self.assertGreater(result['heldout_gain'],0)
            self.assertTrue(result['synthetic_evidence'])
            with zipfile.ZipFile(result['module_archive']) as archive:
                self.assertEqual(len(archive.namelist()),9)
            transferred = CapabilityRegistry(Path(root)/'target-registry').get('contextual-normalization@2')
            self.assertEqual(transferred.status,'transfer-validated')
            self.assertIn('contextual-normalization@1',transferred.parent_refs)

    def test_immutable_versions_and_portable_integrity(self):
        with TemporaryDirectory() as root:
            result = demo_transfer(root)
            registry = CapabilityRegistry(Path(root)/'source-registry')
            pkg = registry.get('contextual-normalization@1')
            self.assertEqual(registry.register(pkg),pkg.content_hash)
            bad = CapabilityPackage(**{**asdict(pkg),'description':'changed'})
            with self.assertRaises(ValueError): registry.register(bad)
            archive = Path(result['capability_archive'])
            self.assertEqual(import_package(archive).content_hash,pkg.content_hash)
            with zipfile.ZipFile(archive,'w') as zip_file:
                zip_file.writestr('manifest.json',json.dumps({'manifest':asdict(pkg),'content_hash':'bad'}))
            with self.assertRaises(ValueError): import_package(archive)

    def test_transfer_requires_grants_and_approval(self):
        with TemporaryDirectory() as root:
            result = demo_transfer(root)
            package = CapabilityRegistry(Path(root)/'source-registry').get('contextual-normalization@1')
            ledger = EvidenceLedger(Path(root)/'source-evidence.jsonl')
            ev = ledger.records()
            target_ledger = EvidenceLedger(Path(root)/'target-evidence.jsonl')
            target_id = target_ledger.records()[0].id
            common = dict(package=package,target_registry=CapabilityRegistry(Path(root)/'other-target'),
                source_ledger=ledger,target_ledger=target_ledger,
                development_evidence=ev[0].id,validation_evidence=ev[1].id,
                target_evidence_id=target_id,target_domain='document-indexing',
                target_role='research-specialist',granted_tools=('text-normalizer',),
                approved_by='local-demo-host',target_run_completed=True)
            with self.assertRaises(PermissionError): transfer_capability(**{**common,'approved_by':''})
            with self.assertRaises(PermissionError): transfer_capability(**{**common,'granted_tools':()})
            with self.assertRaises(PermissionError): transfer_capability(**{**common,'target_role':'random-agent'})
            with self.assertRaises(ValueError): transfer_capability(**{**common,'target_domain':'source-text'})
            with self.assertRaises(ValueError): transfer_capability(**{**common,'target_run_completed':False})

    def test_bridge_operations_are_read_only(self):
        self.assertEqual(dispatch({'action':'inspect'})['patterns']['total'],24)
        self.assertEqual(dispatch({'action':'compose','patterns':list(CANONICAL[:3])})['execution_approved'],False)
        self.assertTrue(dispatch({'action':'route','source':[0,0,0],'target':[2,2,2]})['through_g0'])
        with self.assertRaises(ValueError): dispatch({'action':'compose','patterns':list(CANONICAL[:4])})
        with self.assertRaises(ValueError): dispatch({'action':'run-shell'})


class UpstreamAdapterTests(unittest.TestCase):
    def test_import_agency_cube_and_rotor(self):
        cells = {f'{stage}/{lane}': {'status':'accepted'}
                 for stage in ('input','process','output') for lane in ('tools','agents','pipelines')}
        upstream_cube = {'id':'cube-1','objective':'Test','status':'completed',
                         'automaticPromotion':False,'cells':cells}
        self.assertEqual(ingest_agency_cube(upstream_cube).kind,'construct-cube')
        with self.assertRaises(ValueError):
            ingest_agency_cube({**upstream_cube,'cells':{}})
        rotor = {'id':'rotor-1','objective':'Context','evidence':{
            'exact':{'passed':4,'total':6}, 'folded':{'passed':4,'total':6},
            'combined':{'passed':6,'total':6}}, 'lineage':[]}
        self.assertEqual(ingest_agency_rotor(rotor).status,'candidate')
        self.assertFalse(ingest_agency_rotor(rotor).approved)

    def test_inspect_agi_g0_module_without_execution(self):
        with TemporaryDirectory() as root:
            path = Path(root)/'original.agimodule'
            data = {
                '04-structured-ir.json':{'operations':[{'id':'one'}]},
                '06-extracted-patterns.json':{'patterns':list(DEMO_ROUTE)},
                '07-cross-domain-map.json':{'planning':{'transfer_targets':['software']}},
                '09-cognitive-module.json':{'module_id':'sample-v1','patterns':list(DEMO_ROUTE),
                                            'provenance':{'source':'example'}},
            }
            with zipfile.ZipFile(path,'w') as archive:
                for name,payload in data.items(): archive.writestr(name,json.dumps(payload))
            report = inspect_agi_g0_module(path)
            self.assertEqual(report.kind,'cognitive-module')
            self.assertFalse(report.summary['execution_authorized'])
            self.assertFalse(report.approved)
            data['06-extracted-patterns.json']['patterns'] = list(DEMO_ROUTE[:4])
            with zipfile.ZipFile(path,'w') as archive:
                for name,payload in data.items(): archive.writestr(name,json.dumps(payload))
            with self.assertRaises(ValueError): inspect_agi_g0_module(path)


if __name__ == '__main__':
    unittest.main()
