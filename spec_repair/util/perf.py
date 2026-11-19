"""
What a run spends its time and memory on, one line per external call.

Every call to Spectra, Spot, clingo and the ILP learner passes through a function
decorated with `timed_call`, which prints

    PERF kind=<kind> seconds=<s> cached=<0|1> status=<ok|raised>

and adds the call to a per-kind total. At exit the totals are printed as
`PERFSUM` lines, followed by one `PERFMEM` line with the peak resident memory of
this process (which holds the JVM, so Spectra's heap and CUDD's native tables
count here), of the largest child process (ILASP, FastLAS, clingo, ltlfilt), and,
under Slurm, of the job's whole cgroup.

Kinds nest in one place: an unrealisable-core search first checks realisability,
so a `cores` call also contains a `realisability` call. Every other kind is
disjoint. The search's own timeline (nodes per depth, time to first solution)
is already in `progress.log` and is not repeated here.

`SPEC_REPAIR_PERF=0` silences the per-call lines; the totals are always printed.
"""
import atexit
import functools
import os
import resource
import signal
import sys
import time
from collections import defaultdict
from typing import Callable, Dict, Optional

_PERF_ENV = "SPEC_REPAIR_PERF"

_totals: Dict[str, Dict[str, float]] = defaultdict(lambda: {"calls": 0, "cached": 0, "seconds": 0.0})


def _per_call_lines() -> bool:
    return os.environ.get(_PERF_ENV, "1").strip() != "0"


def record(kind: str, seconds: float, cached: bool = False, status: str = "ok") -> None:
    """Count one call of `kind`, and print its line."""
    total = _totals[kind]
    total["calls"] += 1
    total["cached"] += int(cached)
    total["seconds"] += seconds
    if _per_call_lines():
        print(f"PERF kind={kind} seconds={seconds:.3f} cached={int(cached)} status={status}", flush=True)


def timed_call(kind: str, kind_of: Optional[Callable[..., str]] = None):
    """
    Decorate a function that makes one external call of `kind`.

    `kind_of`, given the call's arguments, names the kind instead, for a function
    that runs more than one tool (the learner runs ILASP or FastLAS).
    """
    def decorate(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            name = kind_of(*args, **kwargs) if kind_of else kind
            started = time.perf_counter()
            status = "raised"
            try:
                result = fn(*args, **kwargs)
                status = "ok"
                return result
            finally:
                record(name, time.perf_counter() - started, status=status)
        return wrapper
    return decorate


def totals() -> Dict[str, Dict[str, float]]:
    """A copy of the per-kind totals so far."""
    return {kind: dict(total) for kind, total in _totals.items()}


def reset() -> None:
    """Forget every call counted so far. For tests."""
    _totals.clear()


def _maxrss_mb(who: int) -> float:
    # Linux reports kilobytes, macOS bytes.
    scale = 1 if sys.platform == "darwin" else 1024
    return resource.getrusage(who).ru_maxrss * scale / 2 ** 20


def _cgroup_peak_mb() -> Optional[float]:
    """The peak memory of this process's cgroup (cgroup v2), which under Slurm is the job's."""
    try:
        with open("/proc/self/cgroup") as f:
            path = f.read().strip().split("\n")[0].split("::", 1)[1]
        with open(f"/sys/fs/cgroup{path}/memory.peak") as f:
            return int(f.read().strip()) / 2 ** 20
    except (OSError, IndexError, ValueError):
        return None


def summary_lines() -> list:
    lines = [f"PERFSUM kind={kind} calls={int(t['calls'])} cached={int(t['cached'])} "
             f"seconds={t['seconds']:.3f}" for kind, t in sorted(_totals.items())]
    cgroup = _cgroup_peak_mb()
    lines.append(f"PERFMEM self_maxrss_mb={_maxrss_mb(resource.RUSAGE_SELF):.1f} "
                 f"children_maxrss_mb={_maxrss_mb(resource.RUSAGE_CHILDREN):.1f} "
                 f"cgroup_peak_mb={'na' if cgroup is None else f'{cgroup:.1f}'}")
    return lines


_printed = []


@atexit.register
def _print_summary() -> None:
    if not _totals or _printed:
        return
    _printed.append(True)
    for line in summary_lines():
        print(line, flush=True)


def _on_sigterm(signum, frame) -> None:
    # The sweeps end a search at its hour with `timeout --signal=TERM`, which
    # skips atexit, and those are the largest runs. Print, then die of the same
    # signal, so the exit status is what it would have been.
    _print_summary()
    signal.signal(signum, signal.SIG_DFL)
    os.kill(os.getpid(), signum)


# Only where nobody else has claimed the signal.
if signal.getsignal(signal.SIGTERM) == signal.SIG_DFL:
    try:
        signal.signal(signal.SIGTERM, _on_sigterm)
    except ValueError:  # not the main thread
        pass
