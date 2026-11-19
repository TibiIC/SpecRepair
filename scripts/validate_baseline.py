#!/usr/bin/env python3
"""
Check the baseline's cores and trivial solutions for one (case study, trace).

    python scripts/validate_baseline.py <case_study> <trace> [--out result.json]

Prints the tool versions, then one `VALIDATE` line with the counts, and writes
every check to `--out`. See spec_repair.diagnosis.baseline_validation.
"""
import argparse
import hashlib
import json
import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

from spec_repair.components.learners.optimising_final_spec_learner import OptimisingSpecLearner
from spec_repair.components.new_spec_encoder import get_violated_expression_names_of_type
from spec_repair.config import PATH_TO_CLI, PATH_TO_TOOLBOX
from spec_repair.diagnosis.all_unrealisable_cores import _spectra_oracle, all_unrealisable_cores
from spec_repair.diagnosis.baseline_validation import (
    check_cores, check_solutions, guarantee_names, missing_cores)
from spec_repair.diagnosis.trivial_solution import get_all_trivial_solutions_guarantee_only
from spec_repair.enums import Learning
from spec_repair.ltl_types import GR1FormulaType
from spec_repair.model.spectra_specification import SpectraSpecification
from spec_repair.util.file_util import read_file_lines
from spec_repair.wrappers.spectra_toolbox import run_all_unrealisable_cores

CS3 = os.path.join(REPO_ROOT, "input-files", "case-studies", "spectra", "case_study_3")


def sha256(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("case_study")
    ap.add_argument("trace", type=int)
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    for jar in (PATH_TO_CLI, PATH_TO_TOOLBOX):
        print(f"TOOL {os.path.basename(jar)} sha256={sha256(jar)} path={jar}", flush=True)

    spec = SpectraSpecification.from_file(os.path.join(CS3, args.case_study, "original.spectra"))
    trace = read_file_lines(os.path.join(CS3, args.case_study, f"violation_trace_{args.trace}.txt"))
    violated = get_violated_expression_names_of_type(
        OptimisingSpecLearner().get_spec_violations(spec, trace, [], Learning.ASSUMPTION_WEAKENING),
        "assumption")
    base = spec.extract_sub_specification(
        lambda x: (x["type"] == GR1FormulaType.GAR) | (~x["name"].isin(violated)))
    realisable = _spectra_oracle(base)

    punch = run_all_unrealisable_cores(base.to_str(is_to_compile=True))
    print(f"punch cores: {len(punch)}", flush=True)
    core_checks = check_cores(punch, realisable)
    marco = all_unrealisable_cores(base)
    print(f"marco cores: {len(marco)}", flush=True)
    missed = missing_cores(punch, marco)
    solutions = get_all_trivial_solutions_guarantee_only(base)
    solution_checks = check_solutions(guarantee_names(base), [set(guarantee_names(s)) for s in solutions],
                                      realisable)

    counts = {
        "case": args.case_study, "trace": args.trace, "violated_assumptions": len(violated),
        "guarantees": len(guarantee_names(base)),
        "punch_cores": len(punch), "punch_not_unrealisable": sum(not c.unrealisable for c in core_checks),
        "punch_not_minimal": sum(c.unrealisable and not c.minimal for c in core_checks),
        "marco_cores": len(marco), "punch_missed": len(missed),
        "trivial_solutions": len(solutions),
        "trivial_unrealisable": sum(not s.realisable for s in solution_checks),
        "trivial_not_locally_minimal": sum(s.realisable and not s.locally_minimal for s in solution_checks),
    }
    print("VALIDATE " + " ".join(f"{k}={v}" for k, v in counts.items()), flush=True)
    if args.out:
        with open(args.out, "w") as f:
            json.dump({"counts": counts,
                       "punch": [{"core": sorted(c.core), "unrealisable": c.unrealisable,
                                  "redundant": c.redundant} for c in core_checks],
                       "missed": [sorted(c) for c in missed],
                       "trivial": [{"removed": sorted(s.removed), "realisable": s.realisable,
                                    "restorable": s.restorable} for s in solution_checks]},
                      f, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
