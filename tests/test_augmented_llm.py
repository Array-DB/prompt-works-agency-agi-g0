"""M5 offline contracts and mocked HTTP; never makes real provider calls."""
from dataclasses import replace
import io
import json
import unittest
from unittest.mock import patch

from pwagig0.cognition import (
    AugmentedLLMEvaluator, EvaluationDataset, EvaluationPolicy, GraphPromptWorkflow,
    PromptCapability, ProviderBudget, TokenRates,
)
from pwagig0.cognition.llm_fixture import fixture_dataset, fixture_workflows
from pwagig0.providers import (
    DeterministicTextProvider, OpenAIResponsesProvider, ProviderError, ProviderSpec, TextRequest, TextResponse,
)
from pwagig0.providers.openai_responses import _NoRedirect, _parse


class ProviderContractTests(unittest.TestCase):
    def test_explicit_opt_in_and_invalid_key(self):
        with self.assertRaises(PermissionError):
            OpenAIResponsesProvider(model_id="test-model", api_key="dummy")
        with self.assertRaises(ValueError):
            OpenAIResponsesProvider(model_id="test-model", api_key="bad\nkey", allow_network=True)
        for kwargs in ({"max_output_tokens": 15}, {"trial_seed": True}, {"input_text": ""}):
            values = {"instructions": "instruction", "input_text": "data", "max_output_tokens": 32, "trial_seed": 1}
            values.update(kwargs)
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                TextRequest(**values)

    def test_mocked_responses_request_and_usage(self):
        provider = OpenAIResponsesProvider(model_id="test-model", api_key="dummy", allow_network=True)
        payload = {"model": "test-model", "status": "completed", "usage": {"input_tokens": 17, "output_tokens": 4},
                   "output": [{"type": "reasoning", "summary": [{"text": "not exposed"}]},
                              {"type": "message", "role": "assistant", "status": "completed",
                               "content": [{"type": "output_text", "text": '["a"]'}]}]}
        with patch("pwagig0.providers.openai_responses.urllib.request.build_opener") as build:
            build.return_value.open.return_value = io.BytesIO(json.dumps(payload).encode())
            result = provider.generate(TextRequest("fixed instruction", '{"inputs":["a"]}', 64, 369))
            call = build.return_value.open.call_args
            request = call.args[0]
            self.assertEqual(request.full_url, "https://api.openai.com/v1/responses")
            self.assertEqual(request.method, "POST")
            self.assertEqual(request.get_header("Authorization"), "Bearer dummy")
            self.assertEqual(call.kwargs["timeout"], 60)
            body = json.loads(request.data)
            self.assertEqual(body, {"model": "test-model", "instructions": "fixed instruction",
                                    "input": '{"inputs":["a"]}', "max_output_tokens": 64,
                                    "store": False, "stream": False})
            self.assertIsInstance(build.call_args.args[0], _NoRedirect)
        self.assertEqual(result, TextResponse("test-model", "completed", '["a"]', 17, 4))
        self.assertNotIn("dummy", repr(provider))
        self.assertNotIn("not exposed", repr(result))

    def test_refusal_incomplete_function_output_and_unknown_usage(self):
        base = {"model": "test-model", "status": "completed", "usage": {"input_tokens": 9, "output_tokens": 2},
                "output": [{"type": "message", "role": "assistant", "status": "completed",
                            "content": [{"type": "refusal", "refusal": "test"}]}]}
        self.assertEqual(_parse(base), TextResponse("test-model", "refused", None, 9, 2))
        self.assertEqual(_parse({**base, "status": "incomplete"}).status, "incomplete")
        self.assertEqual(_parse({**base, "output": [{"type": "function_call"}]}).status, "invalid")
        self.assertIsNone(_parse({**base, "usage": None}).input_units)

    def test_no_redirect_and_sanitized_http_failure(self):
        with self.assertRaisesRegex(ProviderError, "redirect_blocked"):
            _NoRedirect().redirect_request(None, None, 302, "", {}, "https://example.com")
        p = OpenAIResponsesProvider(model_id="test-model", api_key="dummy", allow_network=True)
        with patch("pwagig0.providers.openai_responses.urllib.request.build_opener") as build:
            build.return_value.open.side_effect = OSError("private sensitive diagnostic")
            with self.assertRaisesRegex(ProviderError, "^request_or_decode_failed$"):
                p.generate(TextRequest("fixed", "data", 32, 1))
            self.assertEqual(build.return_value.open.call_count, 1)

    def test_malformed_and_oversized_http_body_fails_closed(self):
        p = OpenAIResponsesProvider(model_id="test-model", api_key="dummy", allow_network=True)
        for raw in (b"not json", b"x"*1_000_001):
            with self.subTest(size=len(raw)), patch("pwagig0.providers.openai_responses.urllib.request.build_opener") as build:
                build.return_value.open.return_value = io.BytesIO(raw)
                with self.assertRaises(ProviderError):
                    p.generate(TextRequest("fixed", "data", 32, 1))


class AugmentedBenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = fixture_dataset()
        cls.incumbent, cls.proposal = fixture_workflows()
        cls.policy = EvaluationPolicy(bootstrap_samples=100)

    def run_benchmark(self, provider=None, *, budget=None, policy=None, dataset=None, proposal=None, **kwargs):
        result = AugmentedLLMEvaluator.evaluate(
            self.data if dataset is None else dataset,
            self.incumbent, self.proposal if proposal is None else proposal,
            DeterministicTextProvider() if provider is None else provider,
            ProviderBudget() if budget is None else budget,
            self.policy if policy is None else policy,
            code_ref="test-revision", **kwargs,
        )
        return result, json.loads(result.to_json())

    def test_offline_fixture_comparison_and_exact_resources(self):
        _, data = self.run_benchmark()
        self.assertEqual(data["actual_calls"], 400)
        self.assertEqual(data["actual_calls"], data["plan"]["planned_calls"])
        self.assertEqual(len(data["trials"]), 160)
        m = data["metrics"]["test"]
        self.assertEqual({name: row["accuracy"] for name,row in m.items()},
                         {"candidate_tcna": 1., "static_tcna": 1., "model_only": 1., "conventional": 1.})
        self.assertEqual([m[n]["provider_calls"] for n in ("model_only","conventional","static_tcna","candidate_tcna")],
                         [8,24,24,24])
        self.assertGreater(data["comparisons"]["model_only"]["charged_usage_ratio"], 3)
        self.assertEqual(data["comparisons"]["static_tcna"]["accuracy_gain"], 0.)
        self.assertIn("deterministic_fixture_not_llm", data["gate_reasons"])
        self.assertEqual(data["gate"], "not_eligible")
        self.assertIsNone(data["billed_cost_usd"])
        self.assertIsNone(m["candidate_tcna"]["measured_latency_ns"])
        self.assertFalse(data["execution_approved"] or data["model_training_performed"])

    def test_reproducibility_and_frozen_source(self):
        before = self.incumbent.configuration.digest
        a, _ = self.run_benchmark()
        b, _ = self.run_benchmark()
        self.assertEqual(a.to_json(), b.to_json())
        self.assertEqual(a.digest, b.digest)
        self.assertEqual(before, self.incumbent.configuration.digest)

    def test_graph_dispatch_uses_bound_visited_positions_and_patterns(self):
        stages = self.incumbent.stages
        self.assertEqual([s.position for s in stages],
                         [p.address for p in self.incumbent.configuration.spatial_route.nodes[1:]])
        self.assertEqual([s.focus for s in stages], ["normalize", "deduplicate", "order"])
        candidate = GraphPromptWorkflow(self.proposal.candidate, self.incumbent.capabilities)
        self.assertNotEqual(candidate.stages[1].pattern, stages[1].pattern)
        with self.assertRaisesRegex(ValueError, "Every visited prompt slot"):
            GraphPromptWorkflow(self.incumbent.configuration, self.incumbent.capabilities[:-1])
        with self.assertRaises(ValueError):
            PromptCapability("prompt@1", "arbitrary instructions")

    def test_forged_proposal_rejected_before_provider_calls(self):
        with self.assertRaisesRegex(ValueError, "Reproducible M2 proposal"):
            self.run_benchmark(proposal=replace(self.proposal, detail="forged"))

    def test_preflight_call_and_output_reservation_caps(self):
        class Spy(DeterministicTextProvider):
            calls = 0
            def generate(self, request):
                self.calls += 1
                return super().generate(request)
        spy = Spy()
        for b in (ProviderBudget(max_calls_total=399), ProviderBudget(max_reserved_output_units_total=122879)):
            with self.subTest(b=b), self.assertRaisesRegex(ValueError, "before execution"):
                self.run_benchmark(spy, budget=b)
        self.assertEqual(spy.calls, 0)

    def test_per_trial_and_global_prompt_byte_ceiling(self):
        for b in (ProviderBudget(max_input_bytes_per_trial=1), ProviderBudget(max_input_bytes_total=1)):
            _, data = self.run_benchmark(budget=b)
            self.assertEqual(data["actual_calls"], 0)
            self.assertEqual(data["gate"], "not_eligible")
            self.assertTrue(all(not t["correct"] for t in data["trials"]))

    def test_inputs_are_data_and_only_answer_history_is_sent(self):
        requests = []
        class Spy(DeterministicTextProvider):
            def generate(self, request):
                requests.append(request)
                return super().generate(request)
        _, data = self.run_benchmark(Spy())
        self.assertEqual(len(requests), 400)
        for req in requests:
            self.assertEqual(set(json.loads(req.input_text)), {"inputs","previous"})
            self.assertNotIn("expected", req.input_text)
            self.assertNotIn("llm-text-family-", req.input_text)
        self.assertTrue(all(t["request_digest"] for t in data["call_trace"]))
        self.assertEqual(len({t["seed"] for t in data["trials"]}), 40)

    def test_test_labels_never_change_prompts_or_candidate(self):
        a, da = self.run_benchmark()
        modified = EvaluationDataset(self.data.development, self.data.validation,
                                      tuple(replace(r, expected=("different",)) for r in self.data.test))
        b, db = self.run_benchmark(dataset=modified)
        self.assertEqual(da["call_trace"], db["call_trace"])
        self.assertEqual(da["plan"]["candidate"], db["plan"]["candidate"])
        self.assertNotEqual(a.digest, b.digest)
        self.assertNotEqual(da["metrics"]["test"], db["metrics"]["test"])

    def test_unknown_provider_failure_stops_without_retry(self):
        class Failing(DeterministicTextProvider):
            def generate(self, request):
                raise RuntimeError("private diagnostic")
        result, d = self.run_benchmark(Failing())
        self.assertEqual(d["actual_calls"], 1)
        self.assertEqual(d["unknown_usage_calls"], 1)
        self.assertIn("benchmark_halted:unknown_provider_usage", d["gate_reasons"])
        self.assertNotIn("private diagnostic", result.to_json())
        self.assertTrue(all(not t["correct"] for t in d["trials"]))

    def test_model_identity_mismatch_and_output_cap_halt(self):
        for kind in ("model", "cap"):
            class Bad(DeterministicTextProvider):
                def generate(self, request):
                    return TextResponse("wrong-model" if kind=="model" else self.spec.model_id,
                                        "completed", '["a"]', 2, request.max_output_tokens+1 if kind=="cap" else 2)
            _, d = self.run_benchmark(Bad())
            self.assertEqual(d["actual_calls"], 1)
            self.assertIn("benchmark_halted:" + ("model_identity_mismatch" if kind=="model" else "provider_output_cap_violation"),
                          d["gate_reasons"])
            self.assertEqual(d["known_input_units"], 2)

    def test_reported_global_input_limit_post_call_is_recorded(self):
        _, d = self.run_benchmark(budget=ProviderBudget(max_reported_input_units_total=1))
        self.assertEqual(d["actual_calls"], 1)
        self.assertGreater(d["known_input_units"], 1)
        self.assertIn("benchmark_halted:reported_input_total_exceeded", d["gate_reasons"])

    def test_known_usage_refusal_and_invalid_answer_fail_without_retries(self):
        for status in ("refused", "completed"):
            class Bad(DeterministicTextProvider):
                def generate(self, request):
                    return TextResponse(self.spec.model_id, status, '{"tool_call":"not executed"}' if status=="completed" else None, 2, 1)
            _, d = self.run_benchmark(Bad())
            self.assertEqual(d["actual_calls"], 160)  # each trial fails at the first call
            self.assertEqual(d["unknown_usage_calls"], 0)
            self.assertEqual({t["failure"] for t in d["trials"]},
                             {"invalid_answer" if status=="completed" else "response_refused"})
            self.assertEqual(d["gate"], "not_eligible")

    def test_live_requires_explicit_opt_in_and_estimates_not_billing(self):
        class MockLive(DeterministicTextProvider):
            @property
            def spec(self):
                return ProviderSpec("mocked-live", "test-model", "provider_reported_tokens")
            def generate(self, request):
                r = super().generate(request)
                return TextResponse(self.spec.model_id, r.status, r.text, 20, 10)
        provider = MockLive()
        with self.assertRaises(PermissionError):
            self.run_benchmark(provider)
        rates = TokenRates(1_000_000, 2_000_000)
        self.assertEqual(rates.estimate(100,50), "0.0002")
        _, d = self.run_benchmark(provider, allow_live_provider=True, rates=rates)
        self.assertEqual(d["known_input_units"], 8000)
        self.assertEqual(d["known_output_units"], 4000)
        self.assertEqual(d["estimated_usd"], "0.016")
        self.assertIsNone(d["billed_cost_usd"])
        self.assertIsNotNone(d["metrics"]["test"]["model_only"]["measured_latency_ns"])
        self.assertNotIn("deterministic_fixture_not_llm", d["gate_reasons"])
        with self.assertRaisesRegex(ValueError, "Token rates"):
            self.run_benchmark(rates=rates)

    def test_provider_identity_drift_blocks_call(self):
        class Drift(DeterministicTextProvider):
            count = 0
            def generate(self, request):
                self.count += 1
                return super().generate(request)
            @property
            def spec(self):
                return ProviderSpec("offline-fixture", "changed" if self.count else "canonicalization-reference@1", "utf8_byte_proxy")
        # First generation returns changed model too; the evaluator halts.
        _, d = self.run_benchmark(Drift())
        self.assertEqual(d["actual_calls"], 1)
        self.assertTrue(any("benchmark_halted:" in x for x in d["gate_reasons"]))

    def test_budget_and_response_types_fail_closed(self):
        for kw in ({"max_output_units_per_trial": 47}, {"max_calls_per_trial": 2},
                   {"max_reported_input_units_total": True}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                ProviderBudget(**kw)
        with self.assertRaises(ValueError):
            TextResponse("test-model", "completed", "x", None, 1)


if __name__ == "__main__":
    unittest.main()
