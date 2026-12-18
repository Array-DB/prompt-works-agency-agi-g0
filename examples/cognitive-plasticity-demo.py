"""M4 bounded preference learning demonstration; never activates a candidate."""
import argparse
import json
from pathlib import Path

from pwagig0.cognition.plasticity import CognitivePlasticity, ResearchTalentRevision, rollback_candidate
from pwagig0.cognition.plasticity_fixture import fixture_dataset, fixture_policy, fixture_source, transport_adapter


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=369)
    parser.add_argument("--code-ref", default="m4-identity-transport-fixture-v1")
    parser.add_argument("--report", type=Path, help="Optional new canonical evidence JSON path")
    args = parser.parse_args()
    source = fixture_source()
    result = CognitivePlasticity.evaluate(
        source, fixture_dataset(args.seed), fixture_policy(args.seed), transport_adapter,
        expected_digest=source.digest, adapter_id="identity-transport-fixture@1", code_ref=args.code_ref,
    )
    data = json.loads(result.report.to_json())
    if args.report:
        with args.report.open("x", encoding="utf-8") as file:
            file.write(result.report.to_json())
    genome, rollback = None, None
    if result.proposal.candidate:
        genome = ResearchTalentRevision.initial(source, "identity-transport@1").evolve(result)
        rollback = rollback_candidate(result.proposal, expected_digest=result.proposal.candidate.digest)
    print(json.dumps({
        "evidence_digest": result.report.digest, "development_evidence_digest": data["evidence_digest"],
        "proposal": data["proposal"], "routes": data["routes"],
        "test_metrics": {name: {k: v for k, v in m.items() if k != "group_accuracy"}
                         for name, m in data["metrics"].get("test", {}).items()},
        "comparisons": data["comparisons"], "adapter_calls": data["adapter_calls"],
        "probe_calls": data["probe_calls"], "probe_work_units": data["probe_work_units"],
        "gate": data["gate"], "reasons": data["gate_reasons"],
        "talent_revision": genome.payload() if genome else None,
        "rollback_restores_graph": rollback.restored.matrix.spatial_edges == source.matrix.spatial_edges if rollback else None,
        "rollback_digest": rollback.digest if rollback else None, "execution_approved": False,
    }, indent=2))


if __name__ == "__main__":
    main()
