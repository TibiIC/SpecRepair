# The encoding moves to the thesis

2026-11-01. This branch makes the translation code equivalent to the translation
functions of Chapter 5 (thesis repo at ce12483). The tag
`pre-thesis-encoding-2026-11-01` marks the code before the change, which is the code
of the 2026-10-30 sweep. Return there if the thesis encoding has issues.

## Bugs in the old code

- Several antecedent exceptions on one disjunct were decoded as a disjunction. The
  rules mean a conjunction, so a hypothesis could be accepted while its decoded
  formula still failed the trace.
- EV put `eventually` on each part of a conjunction separately. On a lasso the parts
  could be witnessed at different time points.
- A lasso's back edge assumed state ids increase along the path, and the loop start
  could have two predecessors with different states.

## Changes to match the thesis

- `next` is weak in antecedents, as in consequents. This is the semantics decided on
  29/10, and it is the one place the thesis is weaker than the old code: a formula can
  be reported violated at the last time point although an extension satisfies it.
- Antecedent exceptions state the failure of a temporal literal through
  `not holds_at_op`, with Pi_lit in the background knowledge.
- One rule for the whole conjunction under eventually, identifier paths numbered from
  1, the exception of an invariant guarded by `not ev_temp_op`, the exception of a
  response at path 0.
- Initial formulas and justice goals stay in the learning task.
- The mode declarations of Appendix C.1, and lassos in normal form.

## Kept although the thesis does not have them

- `!PREV(x)`: the grammar cannot express it, and it is not `PREV(!x)` at time point 0.
- `next(sys)` is forbidden in assumption exceptions, since Spectra rejects it.
- The assumption step with counter-traces as exclusions. That is search
  orchestration, which this change leaves alone; FastLAS ignores those examples.
- A formula is translated without the rules of operators not being learned. These
  rules are inert, so the program is equivalent to the full T'.

FastLAS has no `#bias` over the sign of a mode, so `_MODEB_NAF` and `_NAF_CONSTRAINTS`
in `fastlas_spec_learner.py` carry that part of the listing.

`tests/test_helpers/test_thesis_encoding.py` compares the code with the satisfaction
relation on random programs. Tests that pinned the text of the rules are skipped.
