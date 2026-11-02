# Each step learns from its own examples

2026-11-02. Algorithm `learn_step` of Chapter 5 now states what each step learns
from: an assumption step from the violation trace, and a guarantee step from the
latest set of counter-plays. The branch did neither.

## What changed

- An unrealisable assumption candidate used to send the search back to the same
  specification, with the counter-trace as an exclusion, and to guarantee weakening
  only once that gave nothing. It now moves straight to a guarantee step on the
  candidate.
- A guarantee step used to carry every counter-trace along its branch, and the
  violation trace. It now has the latest counter-plays only. The operators are
  additive, so the earlier ones still pass.
- A guarantee step with no counter-play yet keeps the violation trace, as it needs
  something to learn from. The thesis assumes the trace violates an assumption, so
  it does not cover this case.
- The `assumption_only` preset has no guarantee side, so it keeps the exclusions.

Deadlock completion already does what 5.3 now describes, so it is unchanged.

## What did not change

Chapter 4's Algorithm `ogis_based_synthesis_of_preferred_degradations` stops early
when an assumption step gives a realisable specification, and otherwise continues
from the strongest unrealisable candidate only. The BFS does neither: it expands every
candidate. That is a difference from Chapter 4, and this change leaves it alone.
