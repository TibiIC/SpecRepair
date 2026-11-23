#!/usr/bin/env python3
"""
The size of every case study, and how each of its violation traces was made (TOSEM W5, R2.9, R3.12).

    python scripts/case_study_sizes.py [--setup case_study_3] [--out DIR]

Writes `case_study_sizes.csv` (one row per case study) and `violation_traces.csv`
(one row per trace) into DIR, and prints both as Markdown tables.

Sizes come from the parsed specification, the same parse the search uses:
environment and system variables (all boolean in these specifications), and the
assumptions and guarantees split into initial, invariant (`G`) and justice (`GF`)
formulas. A response is a `G` formula whose consequent is an eventually,
`G(a -> F(b))`, as `GR1Formula.is_response` reads it, justice excluded.

Trace provenance comes from each case study's `traces.json`, written by
`scripts/generate_case_study_3.py`: the seed, the assumption the generator aimed
at, the assumptions the trace actually violates, its length, the number of
steps the environment kept to the assumptions before it was let loose, and the
generator's limits. The generator's own docstring says how to rerun it; the
whole case study must be regenerated in order to reproduce its traces exactly.
"""
import argparse
import csv
import hashlib
import json
import os
import re
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

from spec_repair.ltl_types import GR1FormulaType, GR1TemporalType  # noqa: E402
from spec_repair.model.spectra_specification import SpectraSpecification  # noqa: E402

SPECTRA = os.path.join(REPO_ROOT, "input-files", "case-studies", "spectra")
KINDS = {GR1TemporalType.INITIAL: "initial", GR1TemporalType.INVARIANT: "invariant",
         GR1TemporalType.JUSTICE: "justice"}
VAR = re.compile(r"^\s*(env|sys)\s+(\S+)\s+(\w+)\s*;", re.M)

SIZE_FIELDS = ["case_study", "env_vars", "sys_vars", "non_boolean_vars",
               "asm_initial", "asm_invariant", "asm_justice", "asm_responses",
               "gar_initial", "gar_invariant", "gar_justice", "gar_responses",
               "assumptions", "guarantees", "spec_sha256"]
TRACE_FIELDS = ["case_study", "trace", "seed", "target", "violated", "steps", "compliant_steps",
                "max_random_steps", "attempts", "max_targets", "trace_sha256"]


def sha256(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


def size_row(case: str, spec_path: str) -> dict:
    text = open(spec_path).read()
    variables = VAR.findall(text)
    row = {"case_study": case,
           "env_vars": sum(1 for side, _, _ in variables if side == "env"),
           "sys_vars": sum(1 for side, _, _ in variables if side == "sys"),
           "non_boolean_vars": sum(1 for _, kind, _ in variables if kind != "boolean"),
           "spec_sha256": sha256(spec_path)}
    df = SpectraSpecification.from_file(spec_path)._formulas_df
    for side, gr1 in (("asm", GR1FormulaType.ASM), ("gar", GR1FormulaType.GAR)):
        part = df[df["type"] == gr1]
        for when, kind in KINDS.items():
            row[f"{side}_{kind}"] = int((part["when"] == when).sum())
        unknown = set(part["when"]) - set(KINDS)
        if unknown:
            raise ValueError(f"{case}: formulas of an unexpected kind {sorted(map(str, unknown))}")
        row[f"{side}_responses"] = sum(1 for f, w in zip(part["formula"], part["when"])
                                       if w == GR1TemporalType.INVARIANT and f.is_response())
    row["assumptions"] = row["asm_initial"] + row["asm_invariant"] + row["asm_justice"]
    row["guarantees"] = row["gar_initial"] + row["gar_invariant"] + row["gar_justice"]
    return row


def trace_rows(case: str, case_dir: str) -> list:
    manifest = os.path.join(case_dir, "traces.json")
    if not os.path.exists(manifest):
        return []
    rows = []
    for t in json.load(open(manifest))["traces"]:
        path = os.path.join(case_dir, f"violation_trace_{t['trace']}.txt")
        rows.append({"case_study": case, **{k: t.get(k) for k in TRACE_FIELDS[1:-1]},
                     "violated": " ".join(t["violated"]),
                     "trace_sha256": sha256(path) if os.path.exists(path) else "missing"})
    return rows


def markdown(rows: list, fields: list) -> str:
    out = ["| " + " | ".join(fields) + " |", "|" + "---|" * len(fields)]
    out += ["| " + " | ".join(str(r[f]) for f in fields) + " |" for r in rows]
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--setup", default="case_study_3")
    ap.add_argument("--out", default=".")
    args = ap.parse_args(argv)
    root = os.path.join(SPECTRA, args.setup)
    sizes, traces = [], []
    for case in sorted(os.listdir(root)):
        spec = os.path.join(root, case, "original.spectra")
        if os.path.isfile(spec):
            sizes.append(size_row(case, spec))
            traces += trace_rows(case, os.path.join(root, case))
    os.makedirs(args.out, exist_ok=True)
    for name, rows, fields in (("case_study_sizes.csv", sizes, SIZE_FIELDS),
                               ("violation_traces.csv", traces, TRACE_FIELDS)):
        with open(os.path.join(args.out, name), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
    print(markdown(sizes, SIZE_FIELDS[:-1]))
    print()
    print(markdown(traces, TRACE_FIELDS[:-1]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
