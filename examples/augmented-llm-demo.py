"""M5 offline comparison by default; live public-fixture API benchmark requires opt-in."""
import argparse
import json
import os
from pathlib import Path

from pwagig0.cognition import AugmentedLLMEvaluator, EvaluationPolicy, ProviderBudget, TokenRates
from pwagig0.cognition.llm_fixture import fixture_dataset, fixture_workflows
from pwagig0.providers import DeterministicTextProvider, OpenAIResponsesProvider


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=369)
    parser.add_argument("--code-ref", default="m5-text-fixture-v1")
    parser.add_argument("--report", type=Path, help="Optional new report path; never overwritten")
    parser.add_argument("--live", action="store_true", help="Send public synthetic task inputs to OpenAI")
    parser.add_argument("--model", help="Exact returned model ID (required with --live)")
    parser.add_argument("--confirm-max-calls", type=int, help="Explicit total API call ceiling (live only)")
    parser.add_argument("--output-units-per-trial", type=int, default=768)
    parser.add_argument("--input-rate-microusd-per-million", type=int)
    parser.add_argument("--output-rate-microusd-per-million", type=int)
    args = parser.parse_args()
    if args.report and args.report.exists():
        parser.error("Choose an unused report path")
    budget = ProviderBudget(max_output_units_per_trial=args.output_units_per_trial)
    rates = None
    if args.live:
        if not args.model or args.confirm_max_calls is None or not os.environ.get("OPENAI_API_KEY"):
            parser.error("--live requires --model, --confirm-max-calls and OPENAI_API_KEY in the host environment")
        budget = ProviderBudget(max_calls_total=args.confirm_max_calls,
                                max_output_units_per_trial=args.output_units_per_trial)
        provider = OpenAIResponsesProvider(model_id=args.model, api_key=os.environ["OPENAI_API_KEY"], allow_network=True)
        if args.input_rate_microusd_per_million is not None or args.output_rate_microusd_per_million is not None:
            if args.input_rate_microusd_per_million is None or args.output_rate_microusd_per_million is None:
                parser.error("Both declared token rates are required")
            rates = TokenRates(args.input_rate_microusd_per_million, args.output_rate_microusd_per_million)
    else:
        if (args.model or args.confirm_max_calls is not None or args.input_rate_microusd_per_million is not None
                or args.output_rate_microusd_per_million is not None):
            parser.error("Live options require --live")
        provider = DeterministicTextProvider()
    incumbent, proposal = fixture_workflows(args.seed)
    report = AugmentedLLMEvaluator.evaluate(
        fixture_dataset(args.seed), incumbent, proposal, provider, budget, EvaluationPolicy(seed=args.seed),
        code_ref=args.code_ref, rates=rates, allow_live_provider=args.live,
    )
    data = json.loads(report.to_json())
    if args.report:
        with args.report.open("x", encoding="utf-8") as file:
            file.write(report.to_json())
    print(json.dumps({"evidence_digest": report.digest, "provider": data["plan"]["provider"],
                      "test_metrics": {name: {k: v for k,v in m.items() if k != "group_accuracy"}
                                       for name,m in data["metrics"]["test"].items()},
                      "comparisons": data["comparisons"], "actual_calls": data["actual_calls"],
                      "usage_kind": data["usage_kind"], "estimated_usd": data["estimated_usd"],
                      "billed_cost_usd": data["billed_cost_usd"], "gate": data["gate"],
                      "gate_reasons": data["gate_reasons"], "execution_approved": data["execution_approved"]},indent=2))


if __name__ == "__main__":
    main()
