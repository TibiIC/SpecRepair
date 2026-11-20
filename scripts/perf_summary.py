#!/usr/bin/env python3
"""
One TSV row per search of a sweep: what it cost, from its log.

    python scripts/perf_summary.py <exp dir> [--out perf.tsv]

Reads `<exp>/searches.tsv` (learner case trace host job secs rc specs steps) and
`<exp>/logs/<case>_<trace>_<learner>.log`. See spec_repair.diagnosis.perf_summary.
"""
import argparse
import csv
import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

from spec_repair.diagnosis.perf_summary import parse_search_log

KINDS = ("counter_strategy", "realisability", "cores", "synthesis", "clingo",
         "ilasp", "fastlas", "ltl_equivalence", "ltl_implication")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("exp")
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    rows = []
    with open(os.path.join(args.exp, "searches.tsv")) as f:
        for learner, case, trace, host, job, secs, rc, specs, steps in csv.reader(f, delimiter="\t"):
            log = os.path.join(args.exp, "logs", f"{case}_{trace}_{learner}.log")
            with open(log, errors="replace") as lf:
                c = parse_search_log(lf.read())
            row = {"learner": learner, "case": case, "trace": trace, "host": host,
                   "secs": secs, "rc": rc, "specs": specs, "nodes": c.nodes,
                   "max_depth": c.max_depth, "first_solution_s": c.first_solution_s,
                   "solved_events": c.solved_events,
                   "self_maxrss_mb": c.self_maxrss_mb, "children_maxrss_mb": c.children_maxrss_mb,
                   "cgroup_peak_mb": c.cgroup_peak_mb, "jvm_heap_peak_mb": c.jvm_heap_peak_mb,
                   "jvm_old_peak_mb": c.jvm_old_peak_mb, "jvm_heap_max_mb": c.jvm_heap_max_mb,
                   "ilp_tasks": sum(c.ilp_tasks.values()),
                   "ilp_seconds": round(sum(c.ilp_seconds.values()), 3)}
            for k in KINDS:
                row[f"{k}_calls"] = c.calls.get(k, 0)
                row[f"{k}_cached"] = c.cached.get(k, 0)
                row[f"{k}_seconds"] = round(c.seconds.get(k, 0.0), 3)
            rows.append(row)
    out = open(args.out, "w") if args.out else sys.stdout
    w = csv.DictWriter(out, fieldnames=list(rows[0]), delimiter="\t")
    w.writeheader()
    w.writerows(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
