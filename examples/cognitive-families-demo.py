"""M16 reproducible offline family discovery and matched ablation report."""
import argparse
import json
from pathlib import Path

from pwagig0.cognition.family_benchmark import load_subset,run_benchmark
from pwagig0.cognition.family_manifest import M16_MANIFEST_SHA256

DATA=Path(__file__).resolve().parents[1]/"research/data/arc-agi-m16"


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report",type=Path,help="Exclusive new full evidence JSON file")
    args=parser.parse_args()
    if args.report and args.report.exists():parser.error("Choose a new report path")
    report=run_benchmark(load_subset(DATA,M16_MANIFEST_SHA256),root=DATA)
    if args.report:
        with args.report.open("x",encoding="utf-8") as file:
            json.dump(report,file,sort_keys=True,indent=2,allow_nan=False);file.write("\n")
    summary={k:v for k,v in report.items() if k!="arms"}
    summary["arms"]={n:{"candidate_ceiling":a["candidate_ceiling"],"metrics":a["metrics"]} for n,a in report["arms"].items()}
    print(json.dumps(summary,indent=2,allow_nan=False))
    return 0


if __name__=="__main__":raise SystemExit(main())
