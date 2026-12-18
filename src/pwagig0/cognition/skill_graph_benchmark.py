"""M14 fresh ARC benchmark, frozen development-only skill bank and matched ablations."""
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
from .relational_benchmark import M13_MANIFEST_SHA256, _relational_episode, metrics as prior_metrics
from .skill_graphs import (
    CANDIDATE_CEILING, DIRECT_PREFIX, NODE_CEILING, BEAM, BANK_CEILING,
    execute_graph, synthesize, graph_data, certify_talent, reuse_talent,
)
from .skill_first import digest

# Exact pin inserted after the frozen engine is evaluated against fresh source bytes.
M14_MANIFEST_SHA256 = "f59624f9a9c27fe3bd4ebac021ce69a3b66884ba3abe86fa9806deff4433108a"
ARM_NAMES = ("m11-wide","m12-single","m12-compose","m13-full","m13-cegis","m14-direct","m14-compose","m14-reuse")


@dataclass(frozen=True)
class GraphSubset:
    manifest_digest: str
    development: tuple[ArcTask,...]
    locked: tuple[ArcTask,...]

    def __post_init__(self):
        if (self.manifest_digest!=M14_MANIFEST_SHA256 or type(self.development) is not tuple
                or type(self.locked) is not tuple or len(self.development)!=24 or len(self.locked)!=36
                or any(type(t) is not ArcTask or t.split!="exploratory" for t in self.development)
                or any(type(t) is not ArcTask or t.split!="locked" for t in self.locked)
                or len({t.view.task_id for t in self.development+self.locked})!=60):
            raise ValueError("Fixed 24/36 skill graph subset required")


def load_subset(root: str|Path, expected_digest: str) -> GraphSubset:
    root=Path(root)
    raw=_read(root/"manifest.json",128*1024)
    if expected_digest!=M14_MANIFEST_SHA256 or sha256(raw).hexdigest()!=expected_digest:
        raise ValueError("M14 manifest mismatch")
    old=[]
    for name,pin in (("arc-agi-m11",ARC_MANIFEST_SHA256),("arc-agi-m12",FRESH_MANIFEST_SHA256),("arc-agi-m13",M13_MANIFEST_SHA256)):
        data=_read(root.parent/name/"manifest.json",128*1024)
        if sha256(data).hexdigest()!=pin:raise ValueError("Prior manifest mismatch")
        old.extend(e for e in _json(data)["entries"] if e["path"]!="LICENSE")
    prior_paths={e["path"] for e in old}
    prior_ids={Path(e["path"]).stem for e in old}
    prior_hashes={e["sha256"] for e in old}
    try:
        manifest=_json(raw)
        if (type(manifest) is not dict or set(manifest)!={"schema","source","commit","tree","license","selection","entries"}
                or manifest["schema"]!="tcna-m14-arc-fresh@1"
                or manifest["source"]!="https://github.com/fchollet/ARC-AGI"
                or manifest["commit"]!=ARC_COMMIT or manifest["tree"]!="404585f14e148f2315aaa566b2179a4d528cecfa"
                or manifest["license"]!="Apache-2.0" or type(manifest["entries"]) is not list
                or len(manifest["entries"])!=61):
            raise ValueError("Invalid M14 manifest")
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
        return GraphSubset(expected_digest,tuple(dev),tuple(locked))
    except (ValueError,TypeError,KeyError,RecursionError,UnicodeError) as exc:
        raise ValueError("Invalid M14 ARC subset") from exc


def _graph_episode(task,*,compose,bank=()):
    result=synthesize(task.view,compose=compose,bank=bank)
    meter=GridMeter(initial=result.work)
    graph=result.graph;status=result.status;talent=None;predictions=[];failures=0
    if graph is not None:
        try:
            if result.reused_digest is None:talent=certify_talent(graph,task.view,meter)
            else:
                source=next(t for t in bank if t.evidence_digest==result.reused_digest)
                talent=reuse_talent(source,task.view,meter)
        except (ValueError,GridBudgetExceeded):
            graph=None;status="talent-replay-rejected"
    if graph is not None:
        for query in task.view.queries:
            try:predictions.append(execute_graph(graph,query,meter))
            except (CandidateRejected,GridBudgetExceeded):predictions.append(None);failures+=1
    else:predictions=[None]*len(task.view.queries)
    # Talent and full prediction vector precede access to held-out answers.
    exact=[p==a for p,a in zip(predictions,task.answers)]
    data=graph_data(graph) if graph else None
    families=sorted({n["family"] for n in data["nodes"] if n["family"]!="merge"}) if data else []
    return ({"task_id":task.view.task_id,"split":task.split,"training_digest":result.training_digest,
             "candidate_attempts":result.attempts,"composition_attempts":result.composition_attempts,
             "reuse_attempts":result.reuse_attempts,"reused_digest":result.reused_digest if graph else None,
             "talent_digest":talent.evidence_digest if talent else None,"work":meter.work,"status":status,
             "graph":data,"families":families,"test_pairs":len(exact),"correct_test_pairs":sum(exact),
             "solved":all(exact),"abstained":graph is None,"execution_failures":failures,
             "prediction_digests":[digest(p) if p is not None else None for p in predictions],
             "gold_digests":[digest(a) for a in task.answers]},talent)


def metrics(rows):
    out=prior_metrics(rows)
    out.update({"composition_attempts":sum(r.get("composition_attempts",0) for r in rows),
                "reuse_attempts":sum(r.get("reuse_attempts",0) for r in rows),
                "verified_talents":sum(r.get("talent_digest") is not None for r in rows),
                "composite_solves":sum(bool(r.get("graph")) and len(r["graph"]["nodes"])>1 and r["solved"] for r in rows),
                "cross_family_solves":sum(len(r.get("families",()))>1 and r["solved"] for r in rows),
                "reused_solves":sum(r.get("reused_digest") is not None and r["solved"] for r in rows)})
    return out


def evaluate_arms(tasks: tuple[ArcTask,...]):
    if type(tasks) is not tuple or not tasks or any(type(t) is not ArcTask for t in tasks):
        raise ValueError("Typed independent tasks required")
    result={name:[] for name in ARM_NAMES}
    acquired=[]
    # Only the development demonstrations generate the frozen bank. A task's
    # query score is never a bank selection criterion.
    for task in tasks:
        if task.split!="exploratory":continue
        row,talent=_graph_episode(task,compose=True)
        result["m14-compose"].append(row)
        if talent is not None:acquired.append(talent)
    bank=[];seen=set()
    for talent in acquired:
        key=digest(graph_data(talent.graph))
        if key not in seen and len(bank)<BANK_CEILING:
            seen.add(key);bank.append(talent)
    bank=tuple(bank)
    for task in tasks:
        if task.split=="locked":
            row,_=_graph_episode(task,compose=True)
            result["m14-compose"].append(row)
        result["m11-wide"].append(_episode(task,candidate_order("cold",task.view.task_id),91))
        result["m12-single"].append(_object_episode(task,False))
        result["m12-compose"].append(_object_episode(task,True))
        result["m13-full"].append(_relational_episode(task,False))
        result["m13-cegis"].append(_relational_episode(task,True))
        row,_=_graph_episode(task,compose=False);result["m14-direct"].append(row)
        row,_=_graph_episode(task,compose=True,bank=bank if task.split=="locked" else ())
        result["m14-reuse"].append(row)
    return result,bank


def run_benchmark(suite: GraphSubset) -> dict:
    if type(suite) is not GraphSubset:raise ValueError("Pinned M14 subset required")
    raw,bank=evaluate_arms(suite.development+suite.locked)
    arms={name:{"candidate_ceiling":91 if name=="m11-wide" else CANDIDATE_CEILING,
                "episodes":rows,"metrics":{"development":metrics([r for r in rows if r["split"]=="exploratory"]),
                                           "locked":metrics([r for r in rows if r["split"]=="locked"])}}
          for name,rows in raw.items()}
    paired={}
    for candidate in ("m14-compose","m14-reuse"):
        paired[candidate]={}
        for control in ARM_NAMES[:-1]:
            if control==candidate:continue
            base={(r["split"],r["task_id"]):r for r in raw[control]}
            pairs=[(t,base[(t["split"],t["task_id"])]) for t in raw[candidate] if t["split"]=="locked"]
            paired[candidate][control]={"candidate_only":sum(t["solved"] and not b["solved"] for t,b in pairs),
                                        "baseline_only":sum(b["solved"] and not t["solved"] for t,b in pairs),
                                        "both":sum(t["solved"] and b["solved"] for t,b in pairs),
                                        "neither":sum(not t["solved"] and not b["solved"] for t,b in pairs)}
    scores={name:a["metrics"]["locked"]["solved"] for name,a in arms.items()}
    gain=scores["m14-compose"]>max(scores[n] for n in ARM_NAMES[:5])
    composition=scores["m14-compose"]>scores["m14-direct"]
    warm=arms["m14-reuse"]["metrics"]["locked"];cold=arms["m14-compose"]["metrics"]["locked"]
    reuse=(warm["reused_solves"]>0 and paired["m14-reuse"]["m14-compose"]["baseline_only"]==0 and
           (warm["solved"]>cold["solved"] or
           (warm["solved"]==cold["solved"] and warm["modeled_work"]<cold["modeled_work"])))
    def gate(ok,yes,no):return {"verdict":"review-only" if ok else "rejected","reason":yes if ok else no}
    result={"schema":"tcna-m14-skill-graphs@1","code_ref":"m14-composition@1",
            "environment":{"python":platform.python_version(),"implementation":platform.python_implementation()},
            "arc_commit":ARC_COMMIT,"manifest_digest":suite.manifest_digest,
            "case_content_digest":digest([asdict(t) for t in suite.development+suite.locked]),
            "development_tasks":24,"locked_tasks":36,"candidate_ceiling":CANDIDATE_CEILING,
            "direct_prefix":DIRECT_PREFIX,"beam":BEAM,"node_ceiling":NODE_CEILING,"bank_ceiling":BANK_CEILING,
            "work_ceiling_per_task":MAX_WORK,
            "solver_sha256":sha256(Path(__file__).with_name("skill_graphs.py").read_bytes()).hexdigest(),
            "work_kind":"modeled primitive visits; different grammars/cost counters, not elapsed time or provider cost",
            "bank_acquisition":"M14 development demonstration replay only; no query scores or locked updates",
            "bank":[{"task_id":t.source_task_id,"evidence_digest":t.evidence_digest,"graph_digest":digest(graph_data(t.graph))}
                    for t in bank],
            "provider_calls":0,"execution_approved":False,"independent_review_completed":False,
            "superiority_established":False,"paired_locked":paired,
            "gates":{"portfolio":gate(gain,"more-exact-solves-than-prior-arms","no-exact-gain-over-prior-arms"),
                     "composition":gate(composition,"more-exact-solves-than-matched-direct","no-exact-gain-over-direct"),
                     "reuse":gate(reuse,"verified-warm-gain","no-verified-warm-gain")},
            "arms":arms}
    result["evidence_digest"]=digest(result)
    return result
