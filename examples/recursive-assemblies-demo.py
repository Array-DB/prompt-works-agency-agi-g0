"""Reproduce the M7 offline experiment: PYTHONPATH=src python examples/recursive-assemblies-demo.py."""
import argparse
import json

from pwagig0.cognition.assemblies import AssemblyLimits
from pwagig0.cognition.assembly_evaluation import evaluate_assemblies, fixture_dataset
from pwagig0.cognition.evaluation import EvaluationPolicy

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--code-ref", default="m7-fixture@1")
    parser.add_argument("--full", action="store_true", help="Include every trial and delivery trace")
    args = parser.parse_args()
    policy = EvaluationPolicy()
    report = evaluate_assemblies(fixture_dataset(policy.seed), policy, AssemblyLimits(),
                                 code_ref=args.code_ref)
    result = json.loads(report.to_json())
    if not args.full:
        result.pop("trials")
    print(json.dumps({"evidence_digest": report.digest, "report": result}, indent=2))
