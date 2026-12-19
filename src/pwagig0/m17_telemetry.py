"""Physical telemetry for Unix benchmark runners; RSS is process high-water mark."""
import resource
import sys
from time import perf_counter_ns, process_time_ns

def peak_rss_bytes():
    """Process lifetime high-water mark, not isolated arm peak."""
    rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return rss*(1 if sys.platform=="darwin" else 1024)

def measure(rows, arm, operation, *, task_id=None):
    start,cpu=perf_counter_ns(),process_time_ns()
    try:
        return operation()
    finally:
        rows.append({"arm":arm,"task_id":task_id,"elapsed_ns":perf_counter_ns()-start,
                     "cpu_ns":process_time_ns()-cpu,
                     "process_peak_rss_bytes":peak_rss_bytes()})

class PhysicalLimitExceeded(RuntimeError):
    """An incomplete physical episode must not be scored as a completed run."""


def measure_isolated(rows, arm, operation, *, task_id=None, wall_seconds=60, cpu_seconds=30):
    """Run one episode in a fresh Unix child with common wall and CPU ceilings.

    Peak RSS includes inherited memory and is scoped to the child lifetime.
    Fork is a measurement boundary, not a filesystem or permission sandbox.
    Fail closed on timeout, child failure or incomplete IPC.
    """
    import math
    import multiprocessing as mp
    import signal
    from time import monotonic

    if (type(wall_seconds) not in (int,float) or not math.isfinite(wall_seconds)
            or wall_seconds<=0 or type(cpu_seconds) is not int or cpu_seconds<=0):
        raise ValueError("invalid physical limits")
    context=mp.get_context("fork")
    reader,writer=context.Pipe(duplex=False)

    def worker():
        reader.close()
        start,cpu=perf_counter_ns(),process_time_ns()
        try:
            resource.setrlimit(resource.RLIMIT_CPU,(cpu_seconds,cpu_seconds+1))
            result=operation()
            stats={"worker_elapsed_ns":perf_counter_ns()-start,
                   "cpu_ns":process_time_ns()-cpu,
                   "process_peak_rss_bytes":peak_rss_bytes()}
            writer.send(("completed",result,stats))
        except Exception as exc:
            writer.send(("worker-error",type(exc).__name__+": "+str(exc),{}))
        finally:
            writer.close()

    start=perf_counter_ns()
    deadline=monotonic()+wall_seconds
    process=context.Process(target=worker)
    row={"arm":arm,"task_id":task_id,"isolated":True,"worker_pid":None,
         "wall_limit_seconds":wall_seconds,"cpu_limit_seconds":cpu_seconds,
         "status":"worker-error","cpu_ns":None,"process_peak_rss_bytes":None}
    try:
        process.start()
        row["worker_pid"]=process.pid
        writer.close()
        if not reader.poll(max(0,deadline-monotonic())):
            row["status"]="wall-limit"
            raise PhysicalLimitExceeded("wall ceiling exceeded: "+arm)
        try:
            status,result,stats=reader.recv()
        except EOFError as exc:
            process.join(max(0,deadline-monotonic()))
            row["status"]="cpu-limit" if process.exitcode==-signal.SIGXCPU else "worker-exit"
            raise PhysicalLimitExceeded("incomplete worker: "+arm) from exc
        process.join(max(0,deadline-monotonic()))
        if process.is_alive() or monotonic()>deadline:
            row["status"]="wall-limit"
            raise PhysicalLimitExceeded("wall ceiling exceeded: "+arm)
        if process.exitcode!=0 or status!="completed":
            raise PhysicalLimitExceeded("worker failed: "+arm+" "+str(result))
        row.update(stats,status="completed")
        return result
    finally:
        if process.pid is not None:
            if process.is_alive():
                process.terminate()
                process.join(1)
                if process.is_alive():
                    process.kill()
                    process.join()
            process.close()
        reader.close()
        writer.close()
        row["elapsed_ns"]=perf_counter_ns()-start
        rows.append(row)
