"""Offline scalar pipeline. Process separation is not a security sandbox."""
from dataclasses import dataclass
import json
import subprocess
import sys
import time
from .m17_recomposition import repair
from .m17_isolation import Predictions, predict_locked, subproblems
from .m17_decomposition import Evidence, digest

@dataclass(frozen=True)
class PipelineResult:
    predictions: Predictions | None
    work: int
    extracted: tuple
    evidence: tuple
    elapsed_ns: int

def run_pipeline(root, train, inputs, *, budget=20000):
    if type(budget) is not int or budget<0:
        raise ValueError("invalid budget")
    start=time.monotonic_ns()
    inputs=tuple(inputs)
    records=[]
    reserve=15*len(inputs)
    result=repair(root,train,budget=max(0,budget-reserve))
    for event in result.evidence:
        Evidence.append(records,event.event,event.payload,event.accepted)
    work=result.work
    predictions=None
    extracted=()
    if result.expression is not None:
        extracted=subproblems(result.expression)
        request=json.dumps({"expression":result.expression,"inputs":inputs,"budget":budget-work})
        proc=subprocess.run([sys.executable,"-m","pwagig0.m17_pipeline"],input=request,text=True,capture_output=True,timeout=10,check=True)
        response=json.loads(proc.stdout)
        if response is not None:
            pairs=tuple(tuple(p) for p in response["pairs"])
            predictions=Predictions(pairs,response["work"],response["anchor"])
            if predictions.anchor!=digest((pairs,predictions.work)) or not 0<=predictions.work<=budget-work:
                raise ValueError("invalid worker result")
            work+=predictions.work
    Evidence.append(records,"prediction",{"anchor":predictions.anchor if predictions else None,"work":work,"extracted":extracted},predictions is not None)
    return PipelineResult(predictions,work,extracted,tuple(records),time.monotonic_ns()-start)

def _tuple(value):
    return tuple(map(_tuple,value)) if isinstance(value,list) else value

if __name__=="__main__":
    from dataclasses import asdict
    request=json.load(sys.stdin)
    result=predict_locked(_tuple(request["expression"]),request["inputs"],budget=request["budget"])
    print(json.dumps(asdict(result) if result is not None else None))
