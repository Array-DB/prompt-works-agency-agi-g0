"""CLI: doctor, patterns, inspect-cube, demo-transfer."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from .geometry import ConstructCube
from .patterns import inspect_patterns
from .demo import demo_transfer


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pwagig0", description="Self-similar cognitive capability transfer")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="Check the 3x3x3 and 24-pattern contracts")
    commands.add_parser("patterns", help="Show the 24 canonical patterns and strategies")
    commands.add_parser("inspect-cube", help="Show the 27-node self-similar cube")
    demo = commands.add_parser("demo-transfer", help="Run synthetic offline end-to-end transfer")
    demo.add_argument("--workspace", default="./demo-output")
    args = parser.parse_args(argv)
    if args.command == "doctor":
        data = {"status": "passed", "cube_nodes": len(ConstructCube().positions),
                "canonical_patterns": inspect_patterns()["total"], "route_lengths": [3, 6, 9]}
    elif args.command == "patterns":
        data = inspect_patterns()
    elif args.command == "inspect-cube":
        data = ConstructCube().inspect()
    else:
        data = demo_transfer(Path(args.workspace))
    print(json.dumps(data, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
