"""Offline benchmark entry; independent authorship must be externally attested."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
from .m17_provenance import solver_pin, task_pin, validate_pins
from .m17_blind_scoring import run_blind
from .m17_decomposition import digest
from .cognition.family_benchmark import PINS
from .cognition.family_manifest import M16_MANIFEST_SHA256
from .cognition.object_benchmark import parse_task

def load_pinned(repo, dataset, expected_solver, expected_manifest):
    repo,dataset=Path(repo),Path(dataset)
    if solver_pin(repo)[0]!=expected_solver:
        raise ValueError("solver freeze mismatch")
    raw=(dataset/"manifest.json").read_bytes()
    if sha256(raw).hexdigest()!=expected_manifest:
        raise ValueError("manifest mismatch")
    historical=repo/"research/data"
    excluded=[]
    ids=set()
    for name,pin in PINS+(("arc-agi-m16",M16_MANIFEST_SHA256),):
        folder=historical/name
        old=(folder/"manifest.json").read_bytes()
        if sha256(old).hexdigest()!=pin:
            raise ValueError("historical manifest mismatch")
        for entry in json.loads(old)["entries"]:
            path=entry["path"]
            if not path.endswith(".json"):
                continue
            data=(folder/path).read_bytes()
            if sha256(data).hexdigest()!=entry["sha256"]:
                raise ValueError("historical task mismatch")
            excluded.append(task_pin(data))
            ids.add(Path(path).stem)
    development,locked,blobs=[],[],[]
    for entry in json.loads(raw)["entries"]:
        ident=entry["id"]
        if not isinstance(ident,str) or not ident.isalnum() or ident in ids:
            raise ValueError("invalid or overlapping task id")
        ids.add(ident)
        data=(dataset/(ident+".json")).read_bytes()
        if task_pin(data)!=tuple(entry["pins"]):
            raise ValueError("task pin mismatch")
        blobs.append(data)
        split=entry["split"]
        if split not in ("exploratory","locked"):
            raise ValueError("invalid split")
        task=parse_task(data,ident,split)
        (development if split=="exploratory" else locked).append(task)
    validate_pins(blobs,excluded)
    if len(development)!=24 or len(locked)<36:
        raise ValueError("insufficient tasks")
    return tuple(development),tuple(locked)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo",type=Path,required=True)
    parser.add_argument("--dataset",type=Path,required=True)
    parser.add_argument("--solver-pin",required=True)
    parser.add_argument("--manifest-pin",required=True)
    parser.add_argument("--report",type=Path,required=True)
    parser.add_argument("--predictions",type=Path,help="new pre-score prediction artifact")
    parser.add_argument("--isolated-physical",action="store_true",help="fresh child per arm-task with common wall/CPU ceilings")
    args=parser.parse_args()
    if args.report.exists():
        parser.error("report must be a new file")
    dev,locked=load_pinned(args.repo,args.dataset,args.solver_pin,args.manifest_pin)
    prediction_path=args.predictions or args.report.with_suffix(args.report.suffix+".predictions.json")
    if prediction_path.resolve()==args.report.resolve():
        parser.error("prediction and report paths must differ")
    report=run_blind(dev,locked,repo=args.repo,predictions_path=prediction_path,isolated_physical=args.isolated_physical,strict_prefixes=True)
    report["solver_pin"]=args.solver_pin
    report["manifest_pin"]=args.manifest_pin
    report["pinned_evidence_digest"]=digest({
        "evidence_digest":report["evidence_digest"],"solver_pin":args.solver_pin,
        "manifest_pin":args.manifest_pin})
    with args.report.open("x",encoding="utf-8") as f:
        json.dump(report,f,sort_keys=True,allow_nan=False)
    return 0

if __name__=="__main__":
    raise SystemExit(main())
