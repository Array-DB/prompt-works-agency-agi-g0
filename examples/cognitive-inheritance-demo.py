"""M6 synthetic governed recipe transfer; creates no registry or runtime grants."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path

from pwagig0.cognition import EvaluationPolicy
from pwagig0.cognition.inheritance import (
    CognitiveInheritance, InheritancePolicy, PortableResearchCapability, discover_source, freeze_source,
)
from pwagig0.cognition.inheritance_fixture import (
    fixture_approval, fixture_host, fixture_review, fixture_source, fixture_target,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=369)
    parser.add_argument("--code-ref", default="m6-recipe-fixture-v1")
    parser.add_argument("--output-directory", type=Path, help="Optional new directory for research evidence and artifact")
    args = parser.parse_args()
    if args.output_directory and args.output_directory.exists():
        parser.error("Choose a new output directory")
    policy = InheritancePolicy(EvaluationPolicy(seed=args.seed))
    source = discover_source(fixture_source(), policy, capability_ref="active-record-selection@1", code_ref=args.code_ref)
    artifact = freeze_source(source, fixture_review(source), compatible_roles=("catalog-specialist",),
                             patterns=("planning", "tool_use", "reflection"))
    portable = PortableResearchCapability.from_json(artifact.to_json(), expected_digest=artifact.digest)
    target, host = fixture_target(), fixture_host()
    target_result = CognitiveInheritance.evaluate(portable, source.report, target, host,
                                                   fixture_approval(portable, target, host, policy, code_ref=args.code_ref),
                                                   policy, code_ref=args.code_ref)
    a, b = json.loads(source.report.to_json()), json.loads(target_result.report.to_json())
    if args.output_directory:
        args.output_directory.mkdir(parents=True, exist_ok=False)
        files = {"source-evidence.json": source.report.to_json(), "portable-research-capability.json": portable.to_json(),
                 "target-evidence.json": target_result.report.to_json()}
        if target_result.revision:
            files["research-inheritance-revision.json"] = json.dumps(asdict(target_result.revision), sort_keys=True)
        for name, content in files.items():
            with (args.output_directory/name).open("x", encoding="utf-8") as file:
                file.write(content)
    print(json.dumps({"source_evidence_digest": source.report.digest, "artifact_digest": portable.digest,
                      "target_evidence_digest": target_result.report.digest, "selected_recipe": artifact.recipe.payload(),
                      "source_gate": a["gate"], "source_primitive_calls": a["actual_primitive_calls"],
                      "source_review_replay_calls": a["actual_primitive_calls"],
                      "target_metrics": {name: {k:v for k,v in m.items() if k != "group_accuracy"}
                                         for name,m in b["metrics"].items()},
                      "comparisons": b["comparisons"], "target_primitive_calls": b["actual_primitive_calls"],
                      "gate": b["gate"], "gate_reasons": b["gate_reasons"],
                      "revision": asdict(target_result.revision) if target_result.revision else None,
                      "production_eligible": False, "execution_approved": False,
                      "independence_verified": False}, indent=2))


if __name__ == "__main__":
    main()
