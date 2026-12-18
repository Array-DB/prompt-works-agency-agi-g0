"""M15 offline adaptive capability eligibility on a fresh pinned ARC subset."""
import argparse
import json
from pathlib import Path

from pwagig0.cognition.adaptive_benchmark import M15_MANIFEST_SHA256,load_subset,run_benchmark

DATA=Path(__file__).resolve().parents[1]/"research/data/arc-agi-m15"


def main()->int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report",type=Path,help="Exclusive new full evidence JSON file")
    args=parser.parse_args()
    if args.report and args.report.exists():
        parser.error("Choose a new report path")
    report=run_benchmark(load_subset(DATA,M15_MANIFEST_SHA256),root=DATA)
    if args.report:
        with args.report.open("x",encoding="utf-8") as file:
            json.dump(report,file,sort_keys=True,indent=2,allow_nan=False)
            file.write("\n")
    summary={k:v for k,v in report.items() if k!="arms"}
    summary["arms"]={name:{"candidate_ceiling":arm["candidate_ceiling"],"metrics":arm["metrics"]}
                     for name,arm in report["arms"].items()}
    print(json.dumps(summary,indent=2,allow_nan=False))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
