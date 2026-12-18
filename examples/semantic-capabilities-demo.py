"""M10 bounded semantic benchmark and persistent skill snapshot replay."""
import argparse
import json
import os
from pathlib import Path

from pwagig0.cognition.semantic_benchmark import (
    FIXTURE_SHA256, LiveConsent, load_suite, run_benchmark,
)
from pwagig0.providers import OpenAIResponsesProvider

DATA = Path(__file__).resolve().parents[1] / "research/data/m10-semantic-tasks.json"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, help="Externally authored suite in the M10 schema")
    parser.add_argument("--dataset-sha256", help="Externally retained dataset pin")
    parser.add_argument("--snapshot-dir", type=Path, required=True, help="Trusted local skill snapshot directory")
    parser.add_argument("--snapshot-pin", help="Restore an existing externally pinned snapshot without acquisition")
    parser.add_argument("--report", type=Path, help="Exclusive new full evidence JSON file")
    parser.add_argument("--live", action="store_true", help="Explicitly opt in to provider classification")
    parser.add_argument("--model", help="Exact returned model ID (live only)")
    parser.add_argument("--confirm-max-calls", type=int, help="Exact number of locked tasks (live only)")
    parser.add_argument("--confirm-query-disclosure", action="store_true",
                        help="Authorize sending each locked query to the live provider (no values or gold labels)")
    args = parser.parse_args()
    if args.report and args.report.exists():
        parser.error("Choose a new report path")
    if bool(args.dataset) != bool(args.dataset_sha256):
        parser.error("Custom dataset requires an externally retained --dataset-sha256")
    suite = load_suite(args.dataset or DATA, args.dataset_sha256 or FIXTURE_SHA256)
    provider = consent = None
    if args.live:
        key = os.environ.get("OPENAI_API_KEY")
        if (not key or not args.model or args.confirm_max_calls != len(suite.locked)
                or not args.confirm_query_disclosure):
            parser.error("Live needs local OPENAI_API_KEY, --model, "
                         f"--confirm-max-calls {len(suite.locked)} and --confirm-query-disclosure")
        consent = LiveConsent(args.model, args.confirm_max_calls)
        provider = OpenAIResponsesProvider(model_id=args.model, api_key=key, allow_network=True)
    elif args.model or args.confirm_max_calls is not None or args.confirm_query_disclosure:
        parser.error("Live options require --live")
    report = run_benchmark(suite, args.snapshot_dir, snapshot_pin=args.snapshot_pin,
                           provider=provider, allow_live=args.live, consent=consent)
    if args.report:
        with args.report.open("x", encoding="utf-8") as file:
            json.dump(report, file, sort_keys=True, indent=2, allow_nan=False)
            file.write("\n")
    summary = {k: v for k, v in report.items() if k != "arms"}
    summary["arms"] = {name: arm["metrics"] for name, arm in report["arms"].items()}
    print(json.dumps(summary, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
