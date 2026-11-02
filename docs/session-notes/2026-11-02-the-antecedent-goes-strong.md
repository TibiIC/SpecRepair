# The antecedent goes strong

2026-11-02. Chapter 5 now reads an antecedent strongly (thesis `fe8a426` plus the
working tree of that evening, Definition translation_of_phi_ca and Pi_lit). The
branch had weak `next` on both sides, as decided on 11-01 and as the 11-01 rerun
ran it. This moves the code to the thesis again.

## What changed

- `T_root` of an antecedent gains `not weak_timepoint(T2,S)`.
- The two rules of `Pi_lit` gain the same atom.
- `!PREV` keeps its own root, with the same atom in an antecedent.

Consequents stay weak. `holds` and `violation_holds` already ignored the weak time
point. Everything else in the thesis's 5.2 revision is a change of presentation for
the code: the consequent exception moved into `T'`, and one ILP task per operator is
what the learner already did.

## What it can change

Only a formula with `next` in an antecedent: amba has one such part, genbuf 47 in 15
formulas, the other nine case studies none. The learner adds `current` and `prev`
literals to antecedents, never `next`, so no hypothesis adds one. The root violations
of all 55 (spec, trace) pairs are the same under the old code, the weak branch and
this one.

## The checks

The thesis against its own semantics, 2,000 programs each for T finite, T lasso, T'
empty, T' with a hypothesis finite and on a lasso: 0 mismatches. Non-normal lassos as
the control: 63 of 2,000. A violation on a finite trace against 6,240 extensions: 0
escape, and 271 of 6,996 under the weak reading as the control.

The code against the same semantics: 400 programs for T and 197 hypotheses, 0
mismatches. The checker is `exp_encoding_check/v2`, on the lab file system.
