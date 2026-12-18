"""M16 offline acquisition, calibration, and matched independent ARC evaluation."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha1,sha256
from pathlib import Path
import platform
import re

from .cross_domain_discovery import ARC_COMMIT,ARC_MANIFEST_SHA256,ArcTask,ArcPair,TrainingView,GridMeter,GridBudgetExceeded,CandidateRejected,MAX_WORK,candidate_order,_episode,_read,_json
from .object_benchmark import FRESH_MANIFEST_SHA256,parse_task,_object_episode
from .relational_benchmark import M13_MANIFEST_SHA256,_relational_episode
from .skill_graph_benchmark import M14_MANIFEST_SHA256,_graph_episode
from .adaptive_benchmark import M15_MANIFEST_SHA256,load_subset as load_m15,_bank as prior_bank,_calibration,_adaptive_episode,metrics as prior_metrics,ACQUISITION_TASKS
from .adaptive_eligibility import Mode
from .skill_graphs import BANK_CEILING,CANDIDATE_CEILING,SkillGraph,SkillNode,graph_data,execute_graph,synthesize,certify_talent
from .relational_induction import RelationalProgram,ScaleRule,ScaleMode,Factor,FactorKind
from .cognitive_families import (
    FAMILY_CEILING,VerifiedPanelFamily,discover_families,fit_family,FamilyObservation,qualify,source_group,select_family,encode_sequence,decode_sequence,
)
from .skill_first import digest

ARM_NAMES=("m11-wide","m12-single","m12-compose","m13-full","m13-cegis","m14-direct","m14-compose","m14-reuse",
           "m15-static","m15-adaptive","m15-selective","m15-ungated-reference","m16-qualified-family","m16-ungated-family")
PINS=(("arc-agi-m11",ARC_MANIFEST_SHA256),("arc-agi-m12",FRESH_MANIFEST_SHA256),("arc-agi-m13",M13_MANIFEST_SHA256),
      ("arc-agi-m14",M14_MANIFEST_SHA256),("arc-agi-m15",M15_MANIFEST_SHA256))


@dataclass(frozen=True)
class FamilySubset:
    manifest_digest: str
    development: tuple[ArcTask,...]
    locked: tuple[ArcTask,...]

    def __post_init__(self):
        if (type(self.manifest_digest) is not str or re.fullmatch(r"[a-f0-9]{64}",self.manifest_digest) is None
                or type(self.development) is not tuple or type(self.locked) is not tuple
                or len(self.development)!=24 or len(self.locked)!=36
                or any(type(t) is not ArcTask or t.split!="exploratory" for t in self.development)
                or any(type(t) is not ArcTask or t.split!="locked" for t in self.locked)
                or len({t.view.task_id for t in self.development+self.locked})!=60):
            raise ValueError("Fixed 24/36 independent task subset required")


def load_subset(root,expected_digest):
    # The release pin is generated from verified source bytes only after the
    # engine and protocol are frozen. It is not a solver configuration.
    from .family_manifest import M16_MANIFEST_SHA256
    root=Path(root);raw=_read(root/"manifest.json",128*1024)
    if expected_digest!=M16_MANIFEST_SHA256 or sha256(raw).hexdigest()!=expected_digest:
        raise ValueError("M16 manifest mismatch")
    old=[]
    for name,pin in PINS:
        data=_read(root.parent/name/"manifest.json",128*1024)
        if sha256(data).hexdigest()!=pin:raise ValueError("Prior manifest mismatch")
        old.extend(e for e in _json(data)["entries"] if e["path"]!="LICENSE")
    paths={e["path"] for e in old};ids={Path(e["path"]).stem for e in old}
    hashes={e["sha256"] for e in old};blobs={e["git_blob_sha"] for e in old}
    manifest=_json(raw)
    if (type(manifest) is not dict or set(manifest)!={"schema","source","commit","tree","license","selection","entries"}
            or manifest["schema"]!="tcna-m16-arc-fresh@1" or manifest["source"]!="https://github.com/fchollet/ARC-AGI"
            or manifest["commit"]!=ARC_COMMIT or manifest["tree"]!="404585f14e148f2315aaa566b2179a4d528cecfa"
            or manifest["license"]!="Apache-2.0" or type(manifest["entries"]) is not list or len(manifest["entries"])!=61):
        raise ValueError("Invalid M16 manifest")
    dev=[];locked=[];seen=set()
    for e in manifest["entries"]:
        if (type(e) is not dict or set(e)!={"path","bytes","sha256","git_blob_sha"} or type(e["path"]) is not str
                or e["path"] in seen or e["path"] in paths or type(e["bytes"]) is not int or not 0<e["bytes"]<=100000):
            raise ValueError("Invalid source path")
        path=e["path"];seen.add(path);match=re.fullmatch(r"data/(training|evaluation)/([a-f0-9]{8})\.json",path)
        if path!="LICENSE" and match is None:raise ValueError("Unexpected source path")
        data=_read(root/path,100000)
        blob=sha1(f"blob {len(data)}\0".encode()+data,usedforsecurity=False).hexdigest()
        if len(data)!=e["bytes"] or sha256(data).hexdigest()!=e["sha256"] or blob!=e["git_blob_sha"]:
            raise ValueError("Source integrity mismatch")
        if path=="LICENSE":continue
        if match[2] in ids or e["sha256"] in hashes or blob in blobs:raise ValueError("Overlapping source identity")
        ids.add(match[2]);hashes.add(e["sha256"]);blobs.add(blob)
        task=parse_task(data,match[2],"exploratory" if match[1]=="training" else "locked")
        (dev if match[1]=="training" else locked).append(task)
    if "LICENSE" not in seen:raise ValueError("Missing license")
    return FamilySubset(expected_digest,tuple(dev),tuple(locked))


def acquire(development,root):
    """Reuse M15 development-only acquisition; add M16 first 12 demo fits.

    Recover additional source coverage from pinned M11–M14 development
    manifests only, in milestone/path order. No prior evaluation inputs or
    query labels guide acquisition. Every warm baseline shares the same bank.
    """
    prior=load_m15(Path(root).parent/"arc-agi-m15",M15_MANIFEST_SHA256)
    bank,old_rows=prior_bank(prior.development,Path(root).parent/"arc-agi-m15")
    bank=list(bank);rows=[dict(r,origin="m15-acquisition") for r in old_rows]
    candidates=[("m16-acquisition",task) for task in development[:ACQUISITION_TASKS]]
    seen_ids={t.source_task_id for t in bank}
    for name,pin in PINS[:-1]:
        directory=Path(root).parent/name
        raw=_read(directory/"manifest.json",128*1024)
        if sha256(raw).hexdigest()!=pin:raise ValueError("Prior acquisition manifest mismatch")
        for e in _json(raw)["entries"]:
            match=re.fullmatch(r"data/training/([a-f0-9]{8})\.json",e["path"])
            if match is None or match[1] in seen_ids:continue
            data=_read(directory/e["path"],100000)
            if (len(data)!=e["bytes"] or sha256(data).hexdigest()!=e["sha256"]
                    or sha1(f"blob {len(data)}\0".encode()+data,usedforsecurity=False).hexdigest()!=e["git_blob_sha"]):
                raise ValueError("Prior acquisition source mismatch")
            candidates.append((name+"-development",parse_task(data,match[1],"exploratory")))
    seen_graphs={digest(graph_data(t.graph)) for t in bank}
    for origin,task in candidates:
        if len(bank)>=BANK_CEILING:break
        r=synthesize(task.view,compose=True);meter=GridMeter(initial=r.work);talent=None
        if r.graph is not None:
            try:talent=certify_talent(r.graph,task.view,meter)
            except ValueError:pass
        key=digest(graph_data(talent.graph)) if talent else None
        admitted=talent is not None and key not in seen_graphs and len(bank)<BANK_CEILING
        if admitted:bank.append(talent);seen_graphs.add(key)
        rows.append({"task_id":task.view.task_id,"origin":origin,"attempts":r.attempts,"work":meter.work,
                     "admitted":admitted,"talent_digest":talent.evidence_digest if talent else None})
    meter=GridMeter()
    try:families=discover_families(tuple(bank),meter);status="complete"
    except GridBudgetExceeded:families=();status="work-ceiling"
    return tuple(bank),families,rows,meter.work,status


def family_calibration(tasks,families):
    """Query labels used only in the disjoint development qualification split."""
    votes=[];rows=[];seen=set()
    for task in tasks:
        group=source_group(task.view.demonstrations);meter=GridMeter();attempts=0
        for f in families:
            if (f.evidence_digest,group) in seen:continue
            seen.add((f.evidence_digest,group));start=meter.work
            attempts+=1;fit=None;pred=[];status="rejected"
            try:
                fit=fit_family(f,task.view,meter)
                for query in task.view.queries:pred.append(execute_graph(fit.talent.graph,query,meter))
                status="novel-train-verified" if fit.novel_parameters else "observed-parameters"
            except GridBudgetExceeded:
                # Incomplete verification cannot contribute positive support.
                votes.append(FamilyObservation(f.evidence_digest,group,False))
                rows.append({"task_id":task.view.task_id,"family_digest":f.evidence_digest,"status":"work-ceiling","success":False,"work":meter.work-start})
                continue
            except ValueError:pass
            success=bool(fit and fit.novel_parameters and tuple(pred)==task.answers)
            votes.append(FamilyObservation(f.evidence_digest,group,success))
            rows.append({"task_id":task.view.task_id,"family_digest":f.evidence_digest,"group":group,"status":status,
                         "success":success,"work":meter.work-start})
    return qualify(families,tuple(votes)),rows


def _family_episode(task,bank,families,eligible,calibration,arbitration):
    r=select_family(task.view,bank,families,eligible,calibration,arbitration)
    meter=GridMeter(initial=r.work);talent=r.talent;pred=[];failures=0
    for q in task.view.queries:
        if talent is None:pred.append(None);continue
        try:pred.append(execute_graph(talent.graph,q,meter))
        except (GridBudgetExceeded,CandidateRejected):pred.append(None);failures+=1
    exact=[p==a for p,a in zip(pred,task.answers)];graph=graph_data(talent.graph) if talent else None
    return {"task_id":task.view.task_id,"split":task.split,"status":r.status,"training_digest":digest([asdict(p) for p in task.view.demonstrations]),
            "graph":graph,"families":sorted({n["family"] for n in graph["nodes"] if n["family"]!="merge"}) if graph else [],
            "candidate_attempts":r.attempts,"composition_attempts":r.composition_attempts,"reuse_attempts":r.static_attempts,
            "adaptation_attempts":r.adaptation_attempts,"family_attempts":r.family_attempts,"family_digest":r.family_digest,
            "novel_parameters":r.novel_parameters,"negative_count":r.negative_count,"negative_digest":r.negative_digest,
            "talent_digest":talent.evidence_digest if talent else None,
            "reused_digest":talent.parent_digest if talent and r.status=="reused-train-verified" else None,
            "adapted_digest":talent.parent_digest if talent and r.status=="adapted-train-verified" else None,
            "work":meter.work,"test_pairs":len(exact),"correct_test_pairs":sum(exact),"solved":all(exact),
            "abstained":talent is None,"execution_failures":failures,
            "prediction_digests":[digest(p) if p is not None else None for p in pred],"gold_digests":[digest(a) for a in task.answers]}


def metrics(rows):
    out=prior_metrics(rows)
    out.update({"family_attempts":sum(r.get("family_attempts",0) for r in rows),
                "family_solves":sum(bool(r.get("family_digest")) and r["solved"] for r in rows),
                "novel_family_solves":sum(bool(r.get("family_digest")) and r["solved"] and bool(r.get("novel_parameters")) for r in rows)})
    return out


def _family_record(f):
    structure=({"kind":"panel-mask","split":f.split.value,"fixed_axis":f.fixed_axis.value if f.fixed_axis else None,
                "logics":[l.value for l in f.logics]} if type(f) is VerifiedPanelFamily else
               {"kind":"replication","mode":f.mode.value,"fixed_axes":f.fixed_axes})
    return {"digest":f.evidence_digest,**structure,"observed":f.observed,
            "source_ids":[t.source_task_id for t in f.sources],"source_digests":[t.evidence_digest for t in f.sources],
            "source_groups":f.source_groups,"prefix_length":len(f.prefix)}


def controlled_transfer():
    """Author-controlled positive/negative bridge probe; NOT independent ARC evidence.

    Sources are 2-D grids; targets are categorical event sequences encoded as
    one-row grids. This tests transfer across representations, not general
    language or external-domain competence.
    """
    def source(task_id,n,inputs):
        def tile(g):return tuple(row*n for row in g)
        view=TrainingView(task_id,tuple(ArcPair(g,tile(g)) for g in inputs),(inputs[0],))
        g=SkillGraph((SkillNode((0,),RelationalProgram(ScaleRule(ScaleMode.TILE,Factor(FactorKind.CONSTANT,1),Factor(FactorKind.CONSTANT,n)))),))
        return certify_talent(g,view,GridMeter())
    bank=(source("matrix-copy-2",2,(((1,2),(3,4)),((2,0,9),(1,4,0)))),
          source("matrix-copy-3",3,(((7,3),(8,0)),((2,6,9),(3,0,1)))))
    meter=GridMeter();families=discover_families(bank,meter)
    alphabet=("open","hold","close","reset","read","write")
    def case(name,demonstrations,query,answer,split):
        return ArcTask(split,TrainingView(name,tuple(ArcPair(encode_sequence(a,alphabet),encode_sequence(b,alphabet)) for a,b in demonstrations),
                                         (encode_sequence(query,alphabet),)),(encode_sequence(answer,alphabet),))
    def tile_case(name,n,a,b,q,split):
        return case(name,((a,a*n),(b,b*n)),q,q*n,split)
    development=(
        tile_case("sequence-cal-a",4,("open","close"),("read","hold","write"),("reset","open"),"exploratory"),
        tile_case("sequence-cal-b",5,("reset","hold"),("close","read","open"),("write","close"),"exploratory"),
        tile_case("sequence-cal-c",6,("write","read"),("hold","reset","close"),("open","hold"),"exploratory"),
    )
    locked=(
        tile_case("sequence-holdout-a",7,("close","open"),("read","reset"),("write","hold"),"locked"),
        tile_case("sequence-holdout-b",8,("read","open"),("write","reset"),("hold","close"),"locked"),
        tile_case("sequence-holdout-c",4,("write","open","reset"),("hold","read"),("close","reset","open"),"locked"),
        case("sequence-counterexample",((("open","close"),("open","open","close","close")),
                                      (("read","hold"),("read","read","hold","hold"))),
             ("reset","write"),("reset","reset","write","write"),"locked"),
    )
    qualified,probes=family_calibration(development,families)
    # Same M15 fallback policy for each controlled arm; source evidence shared.
    from .adaptive_eligibility import calibrate,calibrate_arbitration
    cal=calibrate(());arb=calibrate_arbitration(())
    arms={n:[] for n in ("direct","static","adaptive-reference","composition","qualified-family")}
    for task in locked:
        arms["direct"].append(_graph_episode(task,compose=False)[0])
        arms["static"].append(_adaptive_episode(task,bank,Mode.STATIC,cal,arb))
        arms["adaptive-reference"].append(_adaptive_episode(task,bank,Mode.UNGATED_REFERENCE,cal,arb))
        arms["composition"].append(_graph_episode(task,compose=True,bank=bank)[0])
        row=_family_episode(task,bank,families,qualified,cal,arb);arms["qualified-family"].append(row)
        if row["family_digest"]:
            result=select_family(task.view,bank,families,qualified,cal,arb)
            assert decode_sequence(execute_graph(result.talent.graph,task.view.queries[0],GridMeter()),alphabet)==decode_sequence(task.answers[0],alphabet)
    return {"kind":"author-controlled 2-D matrix to categorical sequence encoding, not independent benchmark",
            "family_induction_work":meter.work,"families":[_family_record(f) for f in families],"qualification":qualified,
            "calibration":probes,"arms":{n:{"metrics":metrics(r),"episodes":r} for n,r in arms.items()}}


def evaluate_arms(development,locked,*,root):
    bank,families,acquisition,induction_work,induction_status=acquire(development,root)
    cal,arb,m15probes,m15costs=_calibration(development,bank)
    qualified,probes=family_calibration(development[ACQUISITION_TASKS:],families)
    rows={name:[] for name in ARM_NAMES}
    for task in development+locked:
        group=source_group(task.view.demonstrations)
        eligible=tuple(t for t in bank if t.source_task_id!=task.view.task_id and source_group(t.source_demonstrations)!=group)
        candidates=tuple(f for f in families if task.view.task_id not in {t.source_task_id for t in f.sources} and group not in f.source_groups)
        qualified_here=tuple(f.evidence_digest for f in candidates if f.evidence_digest in qualified)
        rows["m11-wide"].append(_episode(task,candidate_order("cold",task.view.task_id),91))
        rows["m12-single"].append(_object_episode(task,False));rows["m12-compose"].append(_object_episode(task,True))
        rows["m13-full"].append(_relational_episode(task,False));rows["m13-cegis"].append(_relational_episode(task,True))
        rows["m14-direct"].append(_graph_episode(task,compose=False)[0]);rows["m14-compose"].append(_graph_episode(task,compose=True)[0])
        rows["m14-reuse"].append(_graph_episode(task,compose=True,bank=eligible)[0])
        for name,mode in (("m15-static",Mode.STATIC),("m15-adaptive",Mode.ADAPTIVE),("m15-selective",Mode.SELECTIVE),("m15-ungated-reference",Mode.UNGATED_REFERENCE)):
            rows[name].append(_adaptive_episode(task,eligible,mode,cal,arb))
        rows["m16-qualified-family"].append(_family_episode(task,eligible,candidates,qualified_here,cal,arb))
        rows["m16-ungated-family"].append(_family_episode(task,eligible,candidates,tuple(f.evidence_digest for f in candidates),cal,arb))
    return rows,{"acquisition":acquisition,"acquisition_work":sum(r["work"] for r in acquisition),
                 "bank":[{"task_id":t.source_task_id,"evidence_digest":t.evidence_digest,"graph":graph_data(t.graph)} for t in bank],
                 "family_induction_work":induction_work,"family_induction_status":induction_status,
                 "families":[_family_record(f) for f in families],"qualified_families":qualified,"family_calibration":probes,
                 "family_calibration_work":sum(r["work"] for r in probes),
                 "calibration_task_ids":[t.view.task_id for t in development[ACQUISITION_TASKS:]],
                 "m15_calibration":asdict(cal),"m15_arbitration":asdict(arb),"m15_calibration_probes":m15probes,"m15_calibration_costs":m15costs}


def run_benchmark(suite,*,root):
    from .family_manifest import M16_MANIFEST_SHA256
    if type(suite) is not FamilySubset or suite.manifest_digest!=M16_MANIFEST_SHA256:raise ValueError("Pinned M16 subset required")
    raw,details=evaluate_arms(suite.development,suite.locked,root=root)
    arms={name:{"candidate_ceiling":91 if name=="m11-wide" else CANDIDATE_CEILING,"episodes":rows,
                "metrics":{"development":metrics([r for r in rows if r["split"]=="exploratory"]),
                           "locked":metrics([r for r in rows if r["split"]=="locked"])}} for name,rows in raw.items()}
    paired={}
    for candidate in ARM_NAMES[-2:]:
        paired[candidate]={}
        for control in ARM_NAMES:
            if control==candidate:continue
            p=[(r,b) for r,b in zip(raw[candidate],raw[control]) if r["split"]=="locked"]
            if any(r["task_id"]!=b["task_id"] for r,b in p):raise ValueError("Unpaired task order")
            paired[candidate][control]={"candidate_only":sum(r["solved"] and not b["solved"] for r,b in p),
                                       "baseline_only":sum(b["solved"] and not r["solved"] for r,b in p),
                                       "both":sum(r["solved"] and b["solved"] for r,b in p),
                                       "neither":sum(not r["solved"] and not b["solved"] for r,b in p)}
    winner=arms["m16-qualified-family"]["metrics"]["locked"];base=arms["m15-selective"]["metrics"]["locked"]
    no_losses=all(pair["baseline_only"]==0 for n,pair in paired["m16-qualified-family"].items() if n in ARM_NAMES[:-2])
    gain=winner["solved"]>max(arms[n]["metrics"]["locked"]["solved"] for n in ARM_NAMES[:-2])
    reuse=winner["novel_family_solves"]>0 and no_losses and (gain or (winner["solved"]==base["solved"] and winner["modeled_work"]<base["modeled_work"]))
    def gate(ok,reason):return {"verdict":"review-only" if ok else "rejected","reason":reason}
    result={"schema":"tcna-m16-cognitive-families@1","arc_commit":ARC_COMMIT,"manifest_digest":suite.manifest_digest,
            "case_content_digest":digest([asdict(t) for t in suite.development+suite.locked]),
            "environment":{"python":platform.python_version(),"implementation":platform.python_implementation()},
            "development_tasks":24,"locked_tasks":36,"candidate_ceiling":CANDIDATE_CEILING,"work_ceiling_per_task":MAX_WORK,
            "bank_ceiling":BANK_CEILING,"family_ceiling":FAMILY_CEILING,
            "solver_sha256":sha256(Path(__file__).with_name("cognitive_families.py").read_bytes()).hexdigest(),
            "protocol_sha256":sha256(Path(__file__).read_bytes()).hexdigest(),
            "work_kind":"modeled primitive cell operations; excludes hashing/control overhead; not physical latency or token cost",
            **details,"controlled_transfer":controlled_transfer(),"provider_calls":0,"execution_approved":False,
            "independent_review_completed":False,"superiority_established":False,"ungated_family_reference_only":True,
            "paired_locked":paired,"gates":{"portfolio":gate(gain and no_losses,"qualified family exact gain required with no paired losses"),
                                          "family_transfer":gate(reuse,"novel family solve and no losses plus exact gain or lower matched M15 work"),
                                          "cross_domain":gate(False,"controlled representation bridge alone is not independent cross-domain evidence")},
            "arms":arms}
    result["evidence_digest"]=digest(result)
    return result
