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
