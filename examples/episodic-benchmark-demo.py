"""M9 skill-first episodic benchmark (offline by default)."""
import argparse
import json
import os
from pathlib import Path

from pwagig0.cognition.episodic_benchmark import (
    EPISODES, MAX_LIVE_CALLS, OfflineEpisodeProvider, benchmark, fixture_tasks,
)
from pwagig0.cognition.skill_first import Budget
from pwagig0.providers import OpenAIResponsesProvider


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=369)
    parser.add_argument("--code-ref", default="m9-fixture@1")
    parser.add_argument("--report", type=Path, help="Exclusive new full evidence JSON file")
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--model", help="Exact returned model ID (live only)")
    parser.add_argument("--max-calls-per-episode", type=int, choices=(1, 2, 3), default=3)
    parser.add_argument("--confirm-max-calls", type=int,
                        help=f"Explicit whole-run call ceiling (default: {MAX_LIVE_CALLS})")
    parser.add_argument("--confirm-fixture-review", action="store_true",
                        help="Allow local simulated review in research-only live experiment")
    args = parser.parse_args()
    if args.report and args.report.exists():
        parser.error("Choose a new report path")
    budget = Budget(max_calls=args.max_calls_per_episode)
    call_ceiling = EPISODES * (1 + 4 * budget.max_calls)
    if args.live:
        key = os.environ.get("OPENAI_API_KEY")
        if (not key or not args.model or args.confirm_max_calls != call_ceiling
                or not args.confirm_fixture_review):
            parser.error("--live requires local OPENAI_API_KEY, --model, "
                         f"--confirm-max-calls {call_ceiling}, and --confirm-fixture-review")
        provider = OpenAIResponsesProvider(model_id=args.model, api_key=key, allow_network=True)
    else:
        if args.model or args.confirm_max_calls is not None or args.confirm_fixture_review:
            parser.error("Live options require --live")
        provider = OfflineEpisodeProvider()
    report = benchmark(fixture_tasks(args.seed), provider, budget=budget, seed=args.seed, code_ref=args.code_ref,
                       allow_live_provider=args.live, confirmed_max_calls=args.confirm_max_calls,
                       allow_live_fixture_review=args.confirm_fixture_review)
    if args.report:
        with args.report.open("x", encoding="utf-8", newline="") as out:
            out.write(report.to_json())
    data = json.loads(report.to_json())
    summary = {k: v for k, v in data.items() if k != "arms"}
    summary["arms"] = {name: {"reference_only": arm["reference_only"], "metrics": arm["metrics"],
                             "final_library_digest": arm["final_library_digest"],
                             "library_size": len(arm["final_library"])}
                       for name, arm in data["arms"].items()}
    print(json.dumps({"evidence_digest": report.digest, "report": summary}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
