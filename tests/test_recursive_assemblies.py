"""M7 tests: typed data, spatial hierarchy, barriers, budget and evaluation."""
from dataclasses import replace
from itertools import combinations, permutations
import json
import unittest

from pwagig0.cognition.assemblies import (
    AssemblyArm, AssemblyEnvelope, AssemblyLimits, AssemblyNode, AssemblyPlan,
    AudioSamples, Barrier, Feature, GrayImage, MediaPacket, Modality, NodeKind,
    ROOT, execute_assembly,
)
from pwagig0.cognition.assembly_evaluation import evaluate_assemblies, fixture_dataset, packet_inputs
from pwagig0.cognition.evaluation import EvaluationDataset, EvaluationPolicy
from pwagig0.geometry import CubeAddress, Position


PACKET = MediaPacket("  ITEM  ", GrayImage(2, 1, (127, 129)), AudioSamples((0, -16384)))


class TestMultimodalTypes(unittest.TestCase):
    def test_roundtrip_canonical(self):
        self.assertEqual(MediaPacket.from_json(PACKET.to_json()), PACKET)
        self.assertEqual(MediaPacket.from_json(PACKET.to_json()).digest, PACKET.digest)

    def test_reject_invalid_rasters(self):
        for args in ((True, 1, (0,)), (9, 1, (0,) * 9), (2, 1, (0,)),
                     (1, 1, (256,)), (1, 1, (False,)), (1, 1, [0])):
            with self.subTest(args=args), self.assertRaises(ValueError):
                GrayImage(*args)

    def test_reject_invalid_pcm(self):
        for values in ((), (32768,), (-32769,), (True,), [0], (0,) * 65):
            with self.subTest(values=values), self.assertRaises(ValueError):
                AudioSamples(values)

    def test_reject_empty_and_invalid_text(self):
        for text in (None, "", "  ", "x" * 65, "a\n", "å", False):
            with self.subTest(text=text), self.assertRaises(ValueError):
                MediaPacket(text)

    def test_canonical_decoder_rejects_noncanonical_schema(self):
        for value in (" " + PACKET.to_json(), "{}", "[]",
                      '{"text":"x","image":null,"audio":{"samples":[true]}}'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                MediaPacket.from_json(value)

    def test_feature_types(self):
        for mode, value in ((Modality.IMAGE, "loud"), ("audio", "quiet"),
                            (Modality.TEXT, "UPPER"), (Modality.AUDIO, True)):
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                Feature(mode, value)


class TestRecursivePlan(unittest.TestCase):
    def test_all_seven_nonempty_modality_subsets(self):
        for count in range(1, 4):
            for subset in combinations(tuple(Modality), count):
                packet = MediaPacket(**{m.value: getattr(PACKET, m.value) for m in subset})
                for depth in (2, 3):
                    plan = AssemblyPlan.build(packet, depth=depth)
                    self.assertEqual(len(plan.nodes), 1 + count * (depth - 1))
                    self.assertEqual(len(plan.children(ROOT)), count)
                    self.assertEqual(len({n.address for n in plan.nodes}), len(plan.nodes))
                    self.assertEqual(plan.expansions, 1 + count * (depth == 3))
                    for node in plan.nodes[1:]:
                        self.assertIn(CubeAddress(node.address.path[:-1]), {n.address for n in plan.nodes})

    def test_reject_wrong_depth_topology_and_modality(self):
        plan = AssemblyPlan.build(PACKET)
        for kwargs in ({"depth": 4}, {"nodes": plan.nodes[:-1]},
                       {"nodes": tuple(reversed(plan.nodes))}, {"active": (Modality.TEXT,)},
                       {"active": (Modality.TEXT, Modality.TEXT)}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                replace(plan, **kwargs)
        with self.assertRaises(ValueError):
            AssemblyNode(ROOT, "fuse", None)

    def test_depth_and_digest(self):
        shallow, recursive = (AssemblyPlan.build(PACKET, depth=d) for d in (2, 3))
        self.assertNotEqual(shallow.digest, recursive.digest)
        self.assertEqual(recursive.digest, AssemblyPlan.build(PACKET).digest)
        self.assertEqual(len(recursive.nodes), 7)

    def test_absence_does_not_expand(self):
        plan = AssemblyPlan.build(MediaPacket("item"))
        self.assertEqual(len(plan.nodes), 3)
        self.assertTrue(all(n.modality in (None, Modality.TEXT) for n in plan.nodes))


class TestSynchronization(unittest.TestCase):
    def setUp(self):
        self.plan = AssemblyPlan.build(PACKET)
        self.features = {
            Modality.TEXT: Feature(Modality.TEXT, "item"),
            Modality.IMAGE: Feature(Modality.IMAGE, "bright"),
            Modality.AUDIO: Feature(Modality.AUDIO, "loud"),
        }
        self.messages = tuple(AssemblyEnvelope(7, PACKET.digest, self.plan.digest, child.address,
                                               self.features[child.modality])
                              for child in self.plan.children(ROOT))

    def barrier(self):
        return Barrier(self.plan, ROOT, epoch=7, packet_digest=PACKET.digest)

    def test_all_arrival_orders_agree(self):
        for order in permutations(self.messages):
            barrier = self.barrier()
            for message in order:
                barrier.accept(message)
            self.assertEqual(barrier.finish(), tuple(self.features.values()))

    def test_reject_stale_future_wrong_packet_and_plan(self):
        for message in (replace(self.messages[0], epoch=6), replace(self.messages[0], epoch=8),
                        replace(self.messages[0], packet_digest="0" * 64),
                        replace(self.messages[0], plan_digest="0" * 64)):
            with self.subTest(message=message), self.assertRaises(ValueError):
                self.barrier().accept(message)

    def test_reject_duplicate_and_unexpected_producer(self):
        barrier = self.barrier()
        barrier.accept(self.messages[0])
        with self.assertRaises(ValueError):
            barrier.accept(self.messages[0])
        leaf = self.plan.children(self.messages[1].source)[0]
        with self.assertRaises(ValueError):
            barrier.accept(replace(self.messages[1], source=leaf.address))
        with self.assertRaises(ValueError):
            barrier.finish()
        for message in self.messages[1:]:
            barrier.accept(message)
        self.assertEqual(barrier.finish(), tuple(self.features.values()))

    def test_reject_wrong_typed_feature(self):
        with self.assertRaises(ValueError):
            self.barrier().accept(replace(self.messages[0], feature=self.features[Modality.IMAGE]))

    def test_incomplete_and_sealed_barriers(self):
        barrier = self.barrier()
        with self.assertRaises(ValueError):
            barrier.finish()
        for message in self.messages:
            barrier.accept(message)
        barrier.finish()
        with self.assertRaises(ValueError):
            barrier.finish()
        with self.assertRaises(ValueError):
            barrier.accept(self.messages[0])

    def test_nonparent_cannot_open_barrier(self):
        leaf = self.plan.children(self.messages[0].source)[0]
        for address in (leaf.address, CubeAddress((Position(0, 0, 0),))):
            with self.assertRaises(ValueError):
                Barrier(self.plan, address, epoch=7, packet_digest=PACKET.digest)


class TestAssemblyExecution(unittest.TestCase):
    def test_identical_primitives_and_cost_accounting(self):
        outputs = [execute_assembly(PACKET, arm, epoch=1, seed=369) for arm in AssemblyArm]
        expected = ("text:item", "image:bright", "audio:loud", "inspection:review")
        self.assertEqual([o.output for o in outputs], [expected] * 3)
        self.assertEqual(len({o.primitive_work for o in outputs}), 1)
        self.assertEqual([o.coordination_work for o in outputs], [0, 8, 17])
        self.assertEqual([o.messages for o in outputs], [0, 3, 6])
        self.assertEqual([o.nodes for o in outputs], [0, 4, 7])

    def test_missing_modality_and_numeric_thresholds(self):
        for packet, expected in (
                (MediaPacket(image=GrayImage(1, 1, (127,))), ("image:dark", "inspection:normal")),
                (MediaPacket(image=GrayImage(1, 1, (128,))), ("image:bright", "inspection:review")),
                (MediaPacket(audio=AudioSamples((-16383,))), ("audio:quiet", "inspection:normal")),
                (MediaPacket(audio=AudioSamples((-32768,))), ("audio:loud", "inspection:review")),
                (MediaPacket(" X "), ("text:x", "inspection:normal"))):
            for arm in AssemblyArm:
                self.assertEqual(execute_assembly(packet, arm, epoch=2, seed=3).output, expected)

    def test_seed_replay_and_schedule_independence(self):
        first = execute_assembly(PACKET, AssemblyArm.RECURSIVE, epoch=1, seed=123)
        self.assertEqual(first, execute_assembly(PACKET, AssemblyArm.RECURSIVE, epoch=1, seed=123))
        all_runs = [execute_assembly(PACKET, AssemblyArm.RECURSIVE, epoch=1, seed=s) for s in range(12)]
        self.assertGreater(len({o.delivery_order for o in all_runs}), 1)
        self.assertEqual({o.output for o in all_runs}, {first.output})

    def test_each_preflight_limit_fails_closed(self):
        for kwargs in ({"max_depth": 2}, {"max_nodes": 6}, {"max_expansions": 3},
                       {"max_messages": 5}, {"max_work_units": 1}):
            with self.subTest(kwargs=kwargs):
                outcome = execute_assembly(PACKET, AssemblyArm.RECURSIVE, epoch=0, seed=0,
                                           limits=AssemblyLimits(**kwargs))
                self.assertEqual(outcome.failure, "budget-exceeded")
                self.assertIsNone(outcome.output)
                self.assertEqual((outcome.work_units, outcome.messages, outcome.delivery_order), (0, 0, ()))

    def test_exact_budget_boundaries(self):
        outcome = execute_assembly(PACKET, AssemblyArm.RECURSIVE, epoch=0, seed=0)
        limits = AssemblyLimits(max_work_units=outcome.work_units)
        self.assertEqual(execute_assembly(PACKET, AssemblyArm.RECURSIVE, epoch=0, seed=0,
                                          limits=limits), outcome)

    def test_flat_does_not_need_cube_resources(self):
        outcome = execute_assembly(PACKET, AssemblyArm.FLAT, epoch=0, seed=0,
                                   limits=AssemblyLimits(max_depth=1, max_nodes=1,
                                                         max_expansions=0, max_messages=0))
        self.assertIsNotNone(outcome.output)


class TestEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = fixture_dataset()
        cls.policy = EvaluationPolicy(bootstrap_samples=100)
        cls.report = evaluate_assemblies(cls.data, cls.policy, AssemblyLimits(), code_ref="test-m7")
        cls.payload = json.loads(cls.report.to_json())

    def test_fixture_groups_are_disjoint_and_heldout(self):
        groups = [{t.group for t in getattr(self.data, split)}
                  for split in ("development", "validation", "test")]
        self.assertEqual([len(g) for g in groups], [60, 20, 20])
        self.assertTrue(all(not a & b for a, b in combinations(groups, 2)))

    def test_negative_result_retained_and_no_authority(self):
        test = self.payload["summaries"]["test"]
        self.assertEqual({s["accuracy"] for s in test.values()}, {1.0})
        self.assertEqual({s["reliability"] for s in test.values()}, {1.0})
        self.assertEqual(len(self.payload["trials"]), 1800)
        self.assertEqual(self.payload["comparisons"]["flat"]["charged_work_ratio"], 1.75)
        self.assertFalse(self.payload["eligible_for_review"])
        self.assertFalse(self.payload["runtime_authority"])
        self.assertIn("work-ratio-exceeds-limit-vs-flat", self.payload["reasons"])

    def test_deterministic_evidence(self):
        self.assertEqual(self.report, evaluate_assemblies(self.data, self.policy, AssemblyLimits(),
                                                         code_ref="test-m7"))

    def test_call_budget_and_failure_charging(self):
        with self.assertRaises(ValueError):
            evaluate_assemblies(self.data, replace(self.policy, max_calls=1), AssemblyLimits(),
                                code_ref="test-m7")
        failed = json.loads(evaluate_assemblies(
            self.data, self.policy, AssemblyLimits(max_messages=0), code_ref="test-m7").to_json())
        self.assertEqual(failed["summaries"]["test"]["recursive"]["failures"], 120)
        self.assertEqual(failed["summaries"]["test"]["recursive"]["mean_work_units"], 256)
        self.assertFalse(failed["eligible_for_review"])

    def test_packet_chunking_and_noncanonical_task_rejected(self):
        packet = MediaPacket("a" * 64, GrayImage(8, 8, (255,) * 64),
                             AudioSamples((-32768,) * 64))
        chunks = packet_inputs(packet)
        self.assertGreater(len(chunks), 1)
        self.assertEqual(MediaPacket.from_json("".join(chunks)), packet)
        row = self.data.development[0]
        raw = "".join(row.inputs)
        bad = replace(row, inputs=(raw[:1], raw[1:]))
        dataset = EvaluationDataset((bad,) + self.data.development[1:],
                                    self.data.validation, self.data.test)
        with self.assertRaises(ValueError):
            evaluate_assemblies(dataset, self.policy, AssemblyLimits(), code_ref="test-m7")


if __name__ == "__main__":
    unittest.main()
