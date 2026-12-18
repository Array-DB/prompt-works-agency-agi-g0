"""M3 reproducible synthetic benchmark. No model or runtime activation."""
import argparse
import json
from pathlib import Path

from pwagig0.cognition.evaluation import EvidenceDrivenEvaluator, EvaluationPolicy
from pwagig0.cognition.evaluation_fixture import (
    canonicalization_adapter, fixture_arms, fixture_dataset,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=369)
    parser.add_argument("--code-ref", default="m3-canonicalization-fixture-v1")
    parser.add_argument("--report", type=Path, help="Optional canonical evidence JSON output; must not exist")
    args = parser.parse_args()
    policy = EvaluationPolicy(seed=args.seed)
    report = EvidenceDrivenEvaluator.evaluate(
        fixture_dataset(args.seed), fixture_arms(args.seed), policy, canonicalization_adapter,
        adapter_id="canonicalization-fixture@1", code_ref=args.code_ref,
    )
    data = json.loads(report.to_json())
    if args.report:
        with args.report.open("x", encoding="utf-8") as file:
            file.write(report.to_json())
    print(json.dumps({
        "evidence_digest": report.digest, "plan_digest": data["plan_digest"],
        "selected_candidate": data["selected_candidate"],
        "validation_baseline": data["validation_baseline"],
        "test_metrics": {k: {m: v for m, v in values.items() if m != "group_accuracy"}
                         for k, values in data["metrics"]["test"].items()},
        "comparisons": data["comparisons"],
        "calls": data["actual_calls"], "gate": data["gate"], "reasons": data["gate_reasons"],
        "execution_approved": data["execution_approved"], "transfer_evaluated": data["transfer_evaluated"],
    }, indent=2))


if __name__ == "__main__":
    main()
