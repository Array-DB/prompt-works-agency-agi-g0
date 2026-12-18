"""M15 frozen acquisition/calibration/held-out ARC protocol and matched controls."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha1, sha256
from pathlib import Path
import platform
import re

from .cross_domain_discovery import (
    ARC_COMMIT, ARC_MANIFEST_SHA256, ArcTask, TrainingView, GridMeter, CandidateRejected,
    GridBudgetExceeded, MAX_WORK, candidate_order, _episode, _read, _json,
)
from .object_benchmark import FRESH_MANIFEST_SHA256, parse_task, _object_episode
from .relational_benchmark import M13_MANIFEST_SHA256, _relational_episode, metrics as prior_metrics
from .skill_graph_benchmark import M14_MANIFEST_SHA256, load_subset as load_m14, _graph_episode, metrics as prior_graph_metrics
from .skill_graphs import (CANDIDATE_CEILING, BANK_CEILING, execute_graph, synthesize, graph_data, certify_talent, reuse_talent)
from .adaptive_eligibility import (
    Mode, fingerprint, similarity, CalibrationSample, calibrate, RouteObservation, calibrate_arbitration,
    adapt_talent, select, VARIANT_CEILING, TRANSFER_CEILING,
)
from .skill_first import digest

# Exact pin inserted after the frozen engine is evaluated against fresh source bytes.
M15_MANIFEST_SHA256 = "64b6d2352ce6bb1fccfc6005826ea80c345e7db792123b6a13ae6f9e855d668a"
ARM_NAMES = ("m11-wide","m12-single","m12-compose","m13-full","m13-cegis","m14-direct","m14-compose","m14-reuse",
             "m15-static","m15-adaptive","m15-selective","m15-ungated-reference")
ACQUISITION_TASKS=12
# Original M14 development-only bank, already replay-verified in M14.
PRIOR_BANK_PINS={
    "3428a4f5":"ddd6dcd20167b05ce29ecc5896aad07b484840971fd502657f1a75cdb9ea1781",
    "3aa6fb7a":"0cd05363db36ee77128c9556a6a5f3e34d3f4e760c7642a2165a0f4af0367c5d",
    "3af2c5a8":"6238706f09cbe86473155dbe2d8f92ac75706f2859ba61b66e847faa9017cb3e",
}


@dataclass(frozen=True)
class AdaptiveSubset:
    manifest_digest: str
    development: tuple[ArcTask,...]
    locked: tuple[ArcTask,...]

    def __post_init__(self):
        if (self.manifest_digest!=M15_MANIFEST_SHA256 or type(self.development) is not tuple
                or type(self.locked) is not tuple or len(self.development)!=24 or len(self.locked)!=36
                or any(type(t) is not ArcTask or t.split!="exploratory" for t in self.development)
                or any(type(t) is not ArcTask or t.split!="locked" for t in self.locked)
                or len({t.view.task_id for t in self.development+self.locked})!=60):
            raise ValueError("Fixed 24/36 adaptive subset required")


def load_subset(root: str|Path, expected_digest: str) -> AdaptiveSubset:
    root=Path(root)
    raw=_read(root/"manifest.json",128*1024)
    if expected_digest!=M15_MANIFEST_SHA256 or sha256(raw).hexdigest()!=expected_digest:
        raise ValueError("M15 manifest mismatch")
    old=[]
    for name,pin in (("arc-agi-m11",ARC_MANIFEST_SHA256),("arc-agi-m12",FRESH_MANIFEST_SHA256),("arc-agi-m13",M13_MANIFEST_SHA256),("arc-agi-m14",M14_MANIFEST_SHA256)):
        data=_read(root.parent/name/"manifest.json",128*1024)
        if sha256(data).hexdigest()!=pin:raise ValueError("Prior manifest mismatch")
        old.extend(e for e in _json(data)["entries"] if e["path"]!="LICENSE")
    prior_paths={e["path"] for e in old}
    prior_ids={Path(e["path"]).stem for e in old}
    prior_hashes={e["sha256"] for e in old}
    try:
        manifest=_json(raw)
        if (type(manifest) is not dict or set(manifest)!={"schema","source","commit","tree","license","selection","entries"}
                or manifest["schema"]!="tcna-m15-arc-fresh@1"
                or manifest["source"]!="https://github.com/fchollet/ARC-AGI"
                or manifest["commit"]!=ARC_COMMIT or manifest["tree"]!="404585f14e148f2315aaa566b2179a4d528cecfa"
                or manifest["license"]!="Apache-2.0" or type(manifest["entries"]) is not list
                or len(manifest["entries"])!=61):
            raise ValueError("Invalid M15 manifest")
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
        return AdaptiveSubset(expected_digest,tuple(dev),tuple(locked))
    except (ValueError,TypeError,KeyError,RecursionError,UnicodeError) as exc:
        raise ValueError("Invalid M15 ARC subset") from exc


def _bank(development,root):
    """Prior pinned development skills plus first 12 fresh development tasks."""
    prior=load_m14(Path(root).parent/"arc-agi-m14",M14_MANIFEST_SHA256)
    sources=[t for t in prior.development if t.view.task_id in PRIOR_BANK_PINS]+list(development[:ACQUISITION_TASKS])
    bank=[];seen=set();rows=[]
    for task in sources:
        result=synthesize(task.view,compose=True)
        meter=GridMeter(initial=result.work)
        talent=None
        if result.graph is not None:
            try:talent=certify_talent(result.graph,task.view,meter)
            except ValueError:pass
        expected=PRIOR_BANK_PINS.get(task.view.task_id)
        if expected is not None and (talent is None or talent.evidence_digest!=expected):
            raise ValueError("Prior M14 bank replay mismatch")
        admitted=False
        if talent is not None:
            key=digest(graph_data(talent.graph))
            if key not in seen and len(bank)<BANK_CEILING:
                seen.add(key);bank.append(talent);admitted=True
        rows.append({"task_id":task.view.task_id,"prior_m14":expected is not None,"attempts":result.attempts,
                     "work":meter.work,"admitted":admitted,"talent_digest":talent.evidence_digest if talent else None})
    return tuple(bank),rows


def _calibration(development,bank):
    """Use only the second 12 development tasks' query labels for calibration."""
    samples=[];probes=[];routes=[];costs=[]
    for task in development[ACQUISITION_TASKS:]:
        meter=GridMeter();attempts=0
        fp=fingerprint(task.view,meter)
        # Deterministic source order, no locked task data. Each target has
        # its own common work and proposal ceiling. Incomplete probes are
        # reported but excluded from the calibration fit.
        for source in bank:
            if attempts>=CANDIDATE_CEILING:break
            start=meter.work
            try:
                score=similarity(fingerprint(
                    TrainingView(source.source_task_id,source.source_demonstrations,(source.source_demonstrations[0].inputs,)),meter),fp)
                attempts+=1
                try:
                    reuse_talent(source,task.view,meter)
                    probes.append({"task_id":task.view.task_id,"source_digest":source.evidence_digest,"score":score,
                                   "status":"static-compatible","success":None,"work":meter.work-start})
                    continue
                except GridBudgetExceeded:raise
                except ValueError:pass
                if attempts>=CANDIDATE_CEILING:break
                adapted=adapt_talent(source,task.view,meter,limit=min(VARIANT_CEILING,CANDIDATE_CEILING-attempts))
                attempts+=adapted.attempts
                if adapted.status=="work-ceiling":raise GridBudgetExceeded("Calibration budget")
                predictions=[]
                if adapted.talent is not None:
                    for q in task.view.queries:
                        try:predictions.append(execute_graph(adapted.talent.graph,q,meter))
                        except CandidateRejected:predictions.append(None)
                # Independent development query labels are used only here,
                # after the complete adaptation/prediction is fixed.
                success=adapted.talent is not None and tuple(predictions)==task.answers
                samples.append(CalibrationSample(score,success,task.view.task_id))
                probes.append({"task_id":task.view.task_id,"source_digest":source.evidence_digest,"score":score,
                               "status":adapted.status,"success":success,"work":meter.work-start})
            except GridBudgetExceeded:
                probes.append({"task_id":task.view.task_id,"source_digest":source.evidence_digest,
                               "status":"work-ceiling","success":None,"work":meter.work-start})
                break
        direct,_=_graph_episode(task,compose=False);composed,_=_graph_episode(task,compose=True)
        costs.append({"task_id":task.view.task_id,"transfer_work":meter.work,"transfer_attempts":attempts,
                      "arbitration_direct_work":direct["work"],"arbitration_compose_work":composed["work"]})
        routes.append(RouteObservation(fp.shape,direct["solved"],composed["solved"],direct["work"],composed["work"]))
    return calibrate(tuple(samples)),calibrate_arbitration(tuple(routes)),probes,costs


def _adaptive_episode(task,bank,mode,calibration,arbitration):
    result=select(task.view,bank,mode,calibration,arbitration)
    meter=GridMeter(initial=result.work);talent=result.talent
    predictions=[];failures=0
    if talent is not None:
        for query in task.view.queries:
            try:predictions.append(execute_graph(talent.graph,query,meter))
            except (CandidateRejected,GridBudgetExceeded):predictions.append(None);failures+=1
    else:predictions=[None]*len(task.view.queries)
    exact=[p==a for p,a in zip(predictions,task.answers)]
    graph=graph_data(talent.graph) if talent else None
    families=sorted({n["family"] for n in graph["nodes"] if n["family"]!="merge"}) if graph else []
    return {"task_id":task.view.task_id,"split":task.split,"training_digest":digest([asdict(p) for p in task.view.demonstrations]),
            "status":result.status,"candidate_attempts":result.attempts,"composition_attempts":result.composition_attempts,
            "reuse_attempts":result.static_attempts,"adaptation_attempts":result.adaptation_attempts,
            "negative_count":result.negative_count,"negative_skips":result.negative_skips,"negative_digest":result.negative_digest,
            "calibration_rejections":result.calibration_rejections,"confidence_score":result.confidence_score,
            "fallback_route":result.fallback_route,"reused_digest":talent.parent_digest if talent and result.status=="reused-train-verified" else None,
            "adapted_digest":talent.parent_digest if talent and result.status=="adapted-train-verified" else None,
            "talent_digest":talent.evidence_digest if talent else None,"work":meter.work,"graph":graph,"families":families,
            "test_pairs":len(exact),"correct_test_pairs":sum(exact),"solved":all(exact),
            "abstained":talent is None,"execution_failures":failures,
            "prediction_digests":[digest(p) if p is not None else None for p in predictions],
            "gold_digests":[digest(a) for a in task.answers]}


def metrics(rows):
    out=prior_graph_metrics(rows)
    out.update({"adaptation_attempts":sum(r.get("adaptation_attempts",0) for r in rows),
                "adapted_solves":sum(r.get("adapted_digest") is not None and r["solved"] for r in rows),
                "negative_count":sum(r.get("negative_count",0) for r in rows),
                "negative_skips":sum(r.get("negative_skips",0) for r in rows),
                "calibration_rejections":sum(r.get("calibration_rejections",0) for r in rows),
                "direct_routes":sum(r.get("fallback_route")=="direct" for r in rows),
                "compose_routes":sum(r.get("fallback_route")=="compose" for r in rows)})
    return out


def evaluate_arms(development,locked,*,root):
    bank,acquisition=_bank(development,root)
    calibration,arbitration,probes,costs=_calibration(development,bank)
    result={name:[] for name in ARM_NAMES}
    for task in development+locked:
        # Bank membership and fitted policy stay frozen. Self-source is
        # excluded even in descriptive development evaluation.
        eligible=tuple(t for t in bank if t.source_task_id!=task.view.task_id)
        result["m11-wide"].append(_episode(task,candidate_order("cold",task.view.task_id),91))
        result["m12-single"].append(_object_episode(task,False))
        result["m12-compose"].append(_object_episode(task,True))
        result["m13-full"].append(_relational_episode(task,False))
        result["m13-cegis"].append(_relational_episode(task,True))
        direct,_=_graph_episode(task,compose=False);result["m14-direct"].append(direct)
        composed,_=_graph_episode(task,compose=True);result["m14-compose"].append(composed)
        warm,_=_graph_episode(task,compose=True,bank=eligible);result["m14-reuse"].append(warm)
        for name,mode in (("m15-static",Mode.STATIC),("m15-adaptive",Mode.ADAPTIVE),("m15-selective",Mode.SELECTIVE),("m15-ungated-reference",Mode.UNGATED_REFERENCE)):
            result[name].append(_adaptive_episode(task,eligible,mode,calibration,arbitration))
    return result,bank,acquisition,calibration,arbitration,probes,costs


def run_benchmark(suite: AdaptiveSubset,*,root: str|Path)->dict:
    if type(suite) is not AdaptiveSubset:raise ValueError("Pinned M15 subset required")
    raw,bank,acquisition,calibration,arbitration,probes,costs=evaluate_arms(suite.development,suite.locked,root=root)
    arms={name:{"candidate_ceiling":91 if name=="m11-wide" else CANDIDATE_CEILING,
                "episodes":rows,"metrics":{"development":metrics([r for r in rows if r["split"]=="exploratory"]),
                                           "locked":metrics([r for r in rows if r["split"]=="locked"])}}
          for name,rows in raw.items()}
    paired={}
    for candidate in ARM_NAMES[8:]:
        paired[candidate]={}
        for control in ARM_NAMES:
            if control==candidate:continue
            base={(r["split"],r["task_id"]):r for r in raw[control]}
            pairs=[(t,base[(t["split"],t["task_id"])]) for t in raw[candidate] if t["split"]=="locked"]
            paired[candidate][control]={"candidate_only":sum(t["solved"] and not b["solved"] for t,b in pairs),
                                        "baseline_only":sum(b["solved"] and not t["solved"] for t,b in pairs),
                                        "both":sum(t["solved"] and b["solved"] for t,b in pairs),
                                        "neither":sum(not t["solved"] and not b["solved"] for t,b in pairs)}
    scores={name:a["metrics"]["locked"]["solved"] for name,a in arms.items()}
    selective=arms["m15-selective"]["metrics"]["locked"];static=arms["m15-static"]["metrics"]["locked"];adaptive=arms["m15-adaptive"]["metrics"]["locked"]
    gain=scores["m15-selective"]>max(scores[n] for n in ARM_NAMES[:8])
    transfer=adaptive["adapted_solves"]>0 and paired["m15-adaptive"]["m15-static"]["baseline_only"]==0 and (
        adaptive["solved"]>static["solved"] or (adaptive["solved"]==static["solved"] and adaptive["modeled_work"]<static["modeled_work"]))
    arbitration_gain=paired["m15-selective"]["m15-adaptive"]["baseline_only"]==0 and (
        selective["solved"]>adaptive["solved"] or (selective["solved"]==adaptive["solved"] and selective["solved"]>0
                                                and selective["modeled_work"]<adaptive["modeled_work"]))
    def gate(ok,yes,no):return {"verdict":"review-only" if ok else "rejected","reason":yes if ok else no}
    result={"schema":"tcna-m15-adaptive@1","code_ref":"m15-eligibility@1",
            "environment":{"python":platform.python_version(),"implementation":platform.python_implementation()},
            "arc_commit":ARC_COMMIT,"manifest_digest":suite.manifest_digest,
            "case_content_digest":digest([asdict(t) for t in suite.development+suite.locked]),
            "development_tasks":24,"locked_tasks":36,"candidate_ceiling":CANDIDATE_CEILING,
            "bank_ceiling":BANK_CEILING,"variant_ceiling":VARIANT_CEILING,"transfer_ceiling":TRANSFER_CEILING,
            "work_ceiling_per_task":MAX_WORK,
            "solver_sha256":sha256(Path(__file__).with_name("adaptive_eligibility.py").read_bytes()).hexdigest(),
            "work_kind":"modeled primitive visits; different engines/cost counters, not elapsed time or provider cost",
            "bank_acquisition":"pinned M14 development bank plus first 12 fresh development task demonstration replays only",
            "acquisition":acquisition,"acquisition_work":sum(r["work"] for r in acquisition),
            "calibration_task_ids":[t.view.task_id for t in suite.development[ACQUISITION_TASKS:]],
            "calibration":asdict(calibration),"calibration_probes":probes,
            "calibration_probe_work":sum(p["work"] for p in probes),
            "calibration_costs":costs,
            "calibration_total_work":sum(c["transfer_work"]+c["arbitration_direct_work"]+c["arbitration_compose_work"] for c in costs),
            "ungated_reference_only":True,
            "arbitration":asdict(arbitration),
            "bank":[{"task_id":t.source_task_id,"evidence_digest":t.evidence_digest,"graph_digest":digest(graph_data(t.graph))}
                    for t in bank],
            "provider_calls":0,"execution_approved":False,"independent_review_completed":False,
            "superiority_established":False,"paired_locked":paired,
            "gates":{"portfolio":gate(gain,"more-exact-solves-than-prior-arms","no-exact-gain-over-prior-arms"),
                     "adaptation":gate(transfer,"verified-adaptive-gain","no-verified-adaptive-gain"),
                     "arbitration":gate(arbitration_gain,"verified-selective-gain","no-verified-selective-gain")},
            "arms":arms}
    result["evidence_digest"]=digest(result)
    return result
