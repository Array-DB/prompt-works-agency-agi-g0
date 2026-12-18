"""M12: fresh pinned ARC benchmark and matched object/composition comparisons."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha1,sha256
from pathlib import Path
import platform
import re

from .cross_domain_discovery import (
    ARC_COMMIT, ARC_MANIFEST_SHA256, ArcTask, TrainingView, GridMeter,
    CandidateRejected, GridBudgetExceeded, MAX_WORK, candidate_order, _episode,
    _json, _read, _parse_pair,
)
from .object_cognition import CANDIDATE_CEILING, PREFIX, BEAM, execute_program, synthesize
from .skill_first import digest

# Exact fresh upstream subset pin is populated from verified source bytes.
FRESH_MANIFEST_SHA256 = "23d843ef91bcf39eda2ed5684644c5e9642a0b19ad91088976576f8fd57e7c64"


def parse_task(raw: bytes, task_id: str, split: str) -> ArcTask:
    obj = _json(raw)
    if (type(obj) is not dict or set(obj) not in ({"train","test"},{"train","test","name"})
            or ("name" in obj and type(obj["name"]) is not str)
            or any(type(obj[key]) is not list or not 1<=len(obj[key])<=16 for key in ("train","test"))):
        raise ValueError("Invalid original ARC task")
    train=tuple(_parse_pair(p) for p in obj["train"])
    test=tuple(_parse_pair(p) for p in obj["test"])
    view=TrainingView(task_id,train,tuple(p.inputs for p in test))
    return ArcTask(split,view,tuple(p.outputs for p in test))


@dataclass(frozen=True)
class FreshSubset:
    manifest_digest:str
    development:tuple[ArcTask,...]
    locked:tuple[ArcTask,...]
    def __post_init__(self):
        if (self.manifest_digest!=FRESH_MANIFEST_SHA256 or type(self.development) is not tuple
                or type(self.locked) is not tuple or len(self.development)!=24 or len(self.locked)!=36
                or any(type(x) is not ArcTask or x.split!="exploratory" for x in self.development)
                or any(type(x) is not ArcTask or x.split!="locked" for x in self.locked)
                or len({x.view.task_id for x in self.development+self.locked})!=60):
            raise ValueError("Fixed 24/36 fresh ARC subset required")


def load_fresh_subset(root:str|Path,expected_digest:str)->FreshSubset:
    root=Path(root)
    raw=_read(root/"manifest.json",128*1024)
    if expected_digest!=FRESH_MANIFEST_SHA256 or sha256(raw).hexdigest()!=expected_digest:
        raise ValueError("Fresh ARC manifest mismatch")
    prior=_read(root.parent/"arc-agi-m11"/"manifest.json",128*1024)
    if sha256(prior).hexdigest()!=ARC_MANIFEST_SHA256:raise ValueError("Prior M11 manifest mismatch")
    previous={e["path"] for e in _json(prior)["entries"] if e["path"]!="LICENSE"}
    try:
        manifest=_json(raw)
        if (type(manifest) is not dict or set(manifest)!={"schema","source","commit","tree","license","selection","entries"}
                or manifest["schema"]!="tcna-m12-arc-fresh@1"
                or manifest["source"]!="https://github.com/fchollet/ARC-AGI"
                or manifest["commit"]!=ARC_COMMIT or manifest["license"]!="Apache-2.0"
                or type(manifest["entries"]) is not list or len(manifest["entries"])!=61):
            raise ValueError("Invalid fresh manifest")
        dev=[];locked=[];seen=set()
        for e in manifest["entries"]:
            if (type(e) is not dict or set(e)!={"path","bytes","sha256","git_blob_sha"}
                    or type(e["path"]) is not str or e["path"] in seen or e["path"] in previous
                    or type(e["bytes"]) is not int or not 0<e["bytes"]<=100000):
                raise ValueError("Invalid or overlapping source path")
            path=e["path"];seen.add(path)
            match=re.fullmatch(r"data/(training|evaluation)/([a-f0-9]{8})\.json",path)
            if path!="LICENSE" and match is None:raise ValueError("Unexpected source path")
            data=_read(root/path,100000)
            blob=sha1(f"blob {len(data)}\0".encode()+data,usedforsecurity=False).hexdigest()
            if len(data)!=e["bytes"] or sha256(data).hexdigest()!=e["sha256"] or blob!=e["git_blob_sha"]:
                raise ValueError("Original ARC file integrity mismatch")
            if path=="LICENSE":continue
            t=parse_task(data,match[2],"exploratory" if match[1]=="training" else "locked")
            (dev if match[1]=="training" else locked).append(t)
        if "LICENSE" not in seen:raise ValueError("Source license missing")
        return FreshSubset(expected_digest,tuple(dev),tuple(locked))
    except (ValueError,TypeError,KeyError,RecursionError,UnicodeError) as exc:
        raise ValueError("Invalid fresh ARC subset") from exc


def _object_episode(task:ArcTask,compose:bool)->dict:
    result=synthesize(task.view,compose=compose)
    meter=GridMeter(initial=result.work)
    predictions=[];failures=0
    if result.program is not None:
        for query in task.view.queries:
            try:predictions.append(execute_program(result.program,query,meter))
            except (CandidateRejected,GridBudgetExceeded):
                predictions.append(None);failures+=1
    else:predictions=[None]*len(task.view.queries)
    exact=[p==a for p,a in zip(predictions,task.answers)]
    return {"task_id":task.view.task_id,"split":task.split,"training_digest":result.training_digest,
            "status":result.status,"candidate_attempts":result.attempts,"composition_attempts":result.composition_attempts,
            "catalogue_size":result.catalogue_size,"work":meter.work,"program":asdict(result.program) if result.program else None,
            "test_pairs":len(exact),"correct_test_pairs":sum(exact),"solved":all(exact),
            "abstained":result.program is None,"execution_failures":failures,
            "prediction_digests":[digest(p) if p is not None else None for p in predictions],
            "gold_digests":[digest(a) for a in task.answers]}


def _metrics(rows:list[dict])->dict:
    return {"tasks":len(rows),"test_pairs":sum(r["test_pairs"] for r in rows),
            "solved":sum(r["solved"] for r in rows),"task_accuracy":sum(r["solved"] for r in rows)/len(rows),
            "correct_test_pairs":sum(r["correct_test_pairs"] for r in rows),
            "train_fit":sum(not r["abstained"] for r in rows),"abstained":sum(r["abstained"] for r in rows),
            "execution_failures":sum(r["execution_failures"] for r in rows),
            "candidate_attempts":sum(r["candidate_attempts"] for r in rows),
            "composition_attempts":sum(r.get("composition_attempts",0) for r in rows),
            "modeled_work":sum(r["work"] for r in rows),
            "composed_solves":sum(r["solved"] and r.get("program") is not None and r["program"]["post"] is not None for r in rows),
            "solved_ids":[r["task_id"] for r in rows if r["solved"]]}


def evaluate_arms(tasks:tuple[ArcTask,...])->dict:
    """No updates between tasks or splits; fixed procedures for each task."""
    if type(tasks) is not tuple or not tasks or any(type(t) is not ArcTask for t in tasks):
        raise ValueError("Typed independent ARC tasks required")
    result={}
    for name in ("m11-wide","object-single","object-compose"):
        rows=[]
        for task in tasks:
            if name=="m11-wide":
                row=_episode(task,candidate_order("cold",task.view.task_id),91)
            else:row=_object_episode(task,name=="object-compose")
            rows.append(row)
        result[name]=rows
    return result


def run_benchmark(suite:FreshSubset)->dict:
    if type(suite) is not FreshSubset:raise ValueError("Pinned fresh ARC subset required")
    raw=evaluate_arms(suite.development+suite.locked)
    arms={name:{"candidate_ceiling":91 if name=="m11-wide" else CANDIDATE_CEILING,
                "episodes":rows,"metrics":{"development":_metrics([r for r in rows if r["split"]=="exploratory"]),
                                           "locked":_metrics([r for r in rows if r["split"]=="locked"])}}
          for name,rows in raw.items()}
    paired={}
    for name in ("m11-wide","object-single"):
        pairs=[(t,b) for t,b in zip(raw["object-compose"],raw[name]) if t["split"]=="locked"]
        paired[name]={"compose_only":sum(t["solved"] and not b["solved"] for t,b in pairs),
                      "baseline_only":sum(b["solved"] and not t["solved"] for t,b in pairs),
                      "both":sum(t["solved"] and b["solved"] for t,b in pairs),
                      "neither":sum(not t["solved"] and not b["solved"] for t,b in pairs)}
    m11,single,composed=(arms[n]["metrics"]["locked"]["solved"] for n in ("m11-wide","object-single","object-compose"))
    gates={"object_representation":{"verdict":"review-only" if max(single,composed)>m11 else "rejected",
                                    "reason":"more-exact-solves-than-m11" if max(single,composed)>m11 else "no-exact-gain-over-m11"},
           "composition":{"verdict":"review-only" if composed>max(m11,single) else "rejected",
                          "reason":"more-exact-solves-than-both" if composed>max(m11,single) else "no-exact-gain-over-both-controls"}}
    result={"schema":"tcna-m12-object@1","code_ref":"m12-arc@1","environment":{"python":platform.python_version(),"implementation":platform.python_implementation()},
            "arc_commit":ARC_COMMIT,"manifest_digest":suite.manifest_digest,
            "case_content_digest":digest([asdict(t) for t in suite.development+suite.locked]),
            "development_tasks":24,"locked_tasks":36,"candidate_ceiling":CANDIDATE_CEILING,
            "prefix":PREFIX,"beam":BEAM,"work_ceiling_per_task":MAX_WORK,
            "work_kind":"modeled scene/perception/relation/render/grid visits; M11 and object primitive costs differ, not elapsed time",
            "provider_calls":0,"execution_approved":False,"independent_review_completed":False,
            "superiority_established":False,"gates":gates,"paired_locked":paired,"arms":arms}
    result["evidence_digest"]=digest(result)
    return result
