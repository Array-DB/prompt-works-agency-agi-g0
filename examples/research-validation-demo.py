"""M8 offline end-to-end research bundle generation and independent replay."""
import argparse
import json
from pathlib import Path

from pwagig0.cognition.research_validation import (
    ResearchProtocol, run_research_validation, verify_research_bundle,
)

SOURCE = Path(__file__).resolve().parents[1] / "research/data/tzdb-2025b-zone1970.tab"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--code-ref", default="m8-fixture@1")
    parser.add_argument("--seed", type=int, default=369)
    parser.add_argument("--split-seed", type=int, default=369)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--output-directory", type=Path, help="New evidence directory (never overwrite)")
    modes.add_argument("--verify-directory", type=Path, help="Verify and rerun saved evidence")
    parser.add_argument("--expected-digest", help="Externally supplied manifest SHA-256 for verification")
    args = parser.parse_args()
    protocol = ResearchProtocol(args.code_ref, args.seed, args.split_seed)
    if bool(args.verify_directory) != bool(args.expected_digest):
        parser.error("--verify-directory and --expected-digest must be supplied together")
    source = SOURCE.read_bytes()
    if args.verify_directory:
        result = verify_research_bundle(args.verify_directory, args.expected_digest,
                                        protocol=protocol, source=source)
        print(json.dumps(result, indent=2))
        return 0 if result["exact_replay_verified"] else 1
    bundle = run_research_validation(protocol, source)
    if args.output_directory:
        bundle.write(args.output_directory)
    manifest = json.loads(bundle.manifest)
    print(json.dumps({"manifest_digest": bundle.digest, **manifest}, indent=2))
    return 0 if manifest["all_replays_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
