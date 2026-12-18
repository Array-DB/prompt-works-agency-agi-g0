"""M13 fresh ARC benchmark. All arms are offline and never admitted to runtime."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha1, sha256
from pathlib import Path
import platform
import re

from .cross_domain_discovery import (
    ARC_COMMIT, ARC_MANIFEST_SHA256, ArcTask, GridMeter, CandidateRejected,
    GridBudgetExceeded, MAX_WORK, candidate_order, _episode, _read, _json,
)
from .object_benchmark import FRESH_MANIFEST_SHA256, parse_task, _object_episode
from .relational_induction import (
    CANDIDATE_CEILING, CATALOGUE_CEILING, execute_program, synthesize,
    program_data, certify_fragment,
)
from .skill_first import digest

# Exact pin inserted after the frozen engine is evaluated against fresh source bytes.
M13_MANIFEST_SHA256 = "a678cfa2a538b68b5db05ef9db1531623452ccdaa6c1ccd7799796766ab520d7"
ARM_NAMES = ("m11-wide","m12-single","m12-compose","relational-full","relational-cegis")


@dataclass(frozen=True)
class RelationalSubset:
    manifest_digest: str
    development: tuple[ArcTask,...]
    locked: tuple[ArcTask,...]

    def __post_init__(self):
        if (self.manifest_digest!=M13_MANIFEST_SHA256 or type(self.development) is not tuple
                or type(self.locked) is not tuple or len(self.development)!=24 or len(self.locked)!=36
                or any(type(t) is not ArcTask or t.split!="exploratory" for t in self.development)
                or any(type(t) is not ArcTask or t.split!="locked" for t in self.locked)
                or len({t.view.task_id for t in self.development+self.locked})!=60):
            raise ValueError("Fixed 24/36 relational subset required")


def load_subset(root: str|Path, expected_digest: str) -> RelationalSubset:
    root=Path(root)
    raw=_read(root/"manifest.json",128*1024)
    if expected_digest!=M13_MANIFEST_SHA256 or sha256(raw).hexdigest()!=expected_digest:
        raise ValueError("M13 manifest mismatch")
    old=[]
    for name,pin in (("arc-agi-m11",ARC_MANIFEST_SHA256),("arc-agi-m12",FRESH_MANIFEST_SHA256)):
        data=_read(root.parent/name/"manifest.json",128*1024)
        if sha256(data).hexdigest()!=pin:raise ValueError("Prior manifest mismatch")
        old.extend(e for e in _json(data)["entries"] if e["path"]!="LICENSE")
    prior_paths={e["path"] for e in old}
    prior_ids={Path(e["path"]).stem for e in old}
    prior_hashes={e["sha256"] for e in old}
    try:
        manifest=_json(raw)
        if (type(manifest) is not dict or set(manifest)!={"schema","source","commit","tree","license","selection","entries"}
                or manifest["schema"]!="tcna-m13-arc-fresh@1"
                or manifest["source"]!="https://github.com/fchollet/ARC-AGI"
                or manifest["commit"]!=ARC_COMMIT or manifest["tree"]!="404585f14e148f2315aaa566b2179a4d528cecfa"
                or manifest["license"]!="Apache-2.0" or type(manifest["entries"]) is not list
                or len(manifest["entries"])!=61):
            raise ValueError("Invalid M13 manifest")
        dev=[];locked=[];seen=set();hashes=set()
        for e in manifest["entries"]:
            if (type(e) is not dict or set(e)!={"path","bytes","sha256","git_blob_sha"}
                    or type(e["path"]) is not str or e["path"] in seen or e["path"] in prior_paths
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
            if match[2] in prior_ids or e["sha256"] in prior_hashes or e["sha256"] in hashes:
                raise ValueError("Overlapping source identity")
            hashes.add(e["sha256"])
            task=parse_task(data,match[2],"exploratory" if match[1]=="training" else "locked")
            (dev if match[1]=="training" else locked).append(task)
        if "LICENSE" not in seen:raise ValueError("Missing license")
        return RelationalSubset(expected_digest,tuple(dev),tuple(locked))
    except (ValueError,TypeError,KeyError,RecursionError,UnicodeError) as exc:
        raise ValueError("Invalid M13 ARC subset") from exc


def _relational_episode(task: ArcTask, cegis: bool) -> dict:
    result=synthesize(task.view,cegis=cegis)
    meter=GridMeter(initial=result.work)
    predictions=[];failures=0;fragment=None;status=result.status
    program=result.program
    if program is not None:
        try:
            fragment=certify_fragment(program,task.view,meter)
        except (ValueError,GridBudgetExceeded):
            program=None;status="fragment-replay-rejected"
    if program is not None:
        for query in task.view.queries:
            try:predictions.append(execute_program(program,query,meter))
            except (CandidateRejected,GridBudgetExceeded):
                predictions.append(None);failures+=1
    else:predictions=[None]*len(task.view.queries)
    exact=[p==a for p,a in zip(predictions,task.answers)]
    return {"task_id":task.view.task_id,"split":task.split,"training_digest":result.training_digest,
            "status":status,"candidate_attempts":result.attempts,"catalogue_size":result.catalogue_size,
            "counterexample_count":result.counterexample_count,"counterexamples":result.counterexamples,
            "work":meter.work,"program":program_data(program) if program else None,
            "fragment_digest":fragment.evidence_digest if fragment else None,
            "test_pairs":len(exact),"correct_test_pairs":sum(exact),"solved":all(exact),
            "abstained":program is None,"execution_failures":failures,
            "prediction_digests":[digest(p) if p is not None else None for p in predictions],
            "gold_digests":[digest(a) for a in task.answers]}


def metrics(rows: list[dict]) -> dict:
    n=len(rows)
    return {"tasks":n,"test_pairs":sum(r["test_pairs"] for r in rows),
            "solved":sum(r["solved"] for r in rows),"task_accuracy":sum(r["solved"] for r in rows)/n,
            "correct_test_pairs":sum(r["correct_test_pairs"] for r in rows),
            "train_fit":sum(not r["abstained"] for r in rows),"abstained":sum(r["abstained"] for r in rows),
            "execution_failures":sum(r["execution_failures"] for r in rows),
            "candidate_attempts":sum(r["candidate_attempts"] for r in rows),
            "counterexamples":sum(r.get("counterexample_count",0) for r in rows),
            "verified_fragments":sum(r.get("fragment_digest") is not None for r in rows),
            "modeled_work":sum(r["work"] for r in rows),
            "solved_ids":[r["task_id"] for r in rows if r["solved"]]}


def evaluate_arms(tasks: tuple[ArcTask,...]) -> dict:
    if type(tasks) is not tuple or not tasks or any(type(t) is not ArcTask for t in tasks):
        raise ValueError("Independent typed ARC tasks required")
    result={}
    for name in ARM_NAMES:
        rows=[]
        for task in tasks:
            if name=="m11-wide":row=_episode(task,candidate_order("cold",task.view.task_id),91)
            elif name.startswith("m12"):row=_object_episode(task,name=="m12-compose")
            else:row=_relational_episode(task,name=="relational-cegis")
            rows.append(row)
        result[name]=rows
    return result


def run_benchmark(suite: RelationalSubset) -> dict:
    if type(suite) is not RelationalSubset:raise ValueError("Pinned M13 subset required")
    raw=evaluate_arms(suite.development+suite.locked)
    arms={name:{"candidate_ceiling":91 if name=="m11-wide" else CANDIDATE_CEILING,
                "episodes":rows,"metrics":{"development":metrics([r for r in rows if r["split"]=="exploratory"]),
                                           "locked":metrics([r for r in rows if r["split"]=="locked"])}}
          for name,rows in raw.items()}
    paired={}
    for name in ARM_NAMES[:-1]:
        pairs=[(t,b) for t,b in zip(raw["relational-cegis"],raw[name]) if t["split"]=="locked"]
        paired[name]={"cegis_only":sum(t["solved"] and not b["solved"] for t,b in pairs),
                      "baseline_only":sum(b["solved"] and not t["solved"] for t,b in pairs),
                      "both":sum(t["solved"] and b["solved"] for t,b in pairs),
                      "neither":sum(not t["solved"] and not b["solved"] for t,b in pairs)}
    scores={name:a["metrics"]["locked"]["solved"] for name,a in arms.items()}
    gain=scores["relational-cegis"]>max(scores[n] for n in ARM_NAMES[:3])
    guided_gain=scores["relational-cegis"]>scores["relational-full"]
    result={"schema":"tcna-m13-relational@1","code_ref":"m13-relational@1",
            "environment":{"python":platform.python_version(),"implementation":platform.python_implementation()},
            "arc_commit":ARC_COMMIT,"manifest_digest":suite.manifest_digest,
            "case_content_digest":digest([asdict(t) for t in suite.development+suite.locked]),
            "development_tasks":24,"locked_tasks":36,"candidate_ceiling":CANDIDATE_CEILING,
            "catalogue_ceiling":CATALOGUE_CEILING,"work_ceiling_per_task":MAX_WORK,
            "solver_sha256":sha256(Path(__file__).with_name("relational_induction.py").read_bytes()).hexdigest(),
            "work_kind":"modeled primitive visits; different grammars/cost counters, not elapsed time or provider cost",
            "provider_calls":0,"execution_approved":False,"independent_review_completed":False,
            "superiority_established":False,"paired_locked":paired,
            "gates":{"relational":{"verdict":"review-only" if gain else "rejected","reason":"more-exact-solves-than-prior-arms" if gain else "no-exact-gain-over-prior-arms"},
                     "cegis":{"verdict":"review-only" if guided_gain else "rejected","reason":"more-exact-solves-than-full-fit" if guided_gain else "no-exact-gain-over-full-fit"}},
            "arms":arms}
    result["evidence_digest"]=digest(result)
    return result
