# OGIS as a second search

2026-11-03. Algorithm `ogis_based_synthesis_of_preferred_degradations` of Chapter 4,
as `main/ogis_repair_orchestrator.py`, next to the BFS rather than a mode of it.
`BFSRepairOrchestrator` is unchanged.

## Why a class and not a setting

The BFS decides one candidate at a time: each is verified, then recorded or queued,
on its own. OGIS decides once for the whole assumption step. It verifies every
candidate first, stops if any is realisable, and otherwise continues from one
intermediate specification that is in general none of the candidates: its
assumptions are the union of the strongest candidate assumption sets
(`filterPreferred`). The BFS loop has no point at which a whole step is in view,
so that does not fit as configuration.

The rest maps onto existing parts. The guarantee loop is the orchestration
manager's queue, whose visited set is the first half of `isRedundantCandidate`.
Each counter-play is a set of its own, as in the BFS. Deadlock completion is the
BFS's mitigation.

## Choices

- The second half of `isRedundantCandidate`, not queueing anything weaker than a
  solution, is `prune_weaker_than_solutions`, off by default. It compares whole
  guarantee sets with ltlfilt, as amba's post-processing does for days.
- `findMinimal` skips ltlfilt for sets that are the same text.
- The final `merge(filterPreferred(...))` is left to post-processing, as for the BFS.
- If the assumption step learns nothing, the algorithm has no candidate to continue
  from. The search ends there and says so.

## Use

`SPEC_REPAIR_SEARCH=ogis`, or `BFSRepairOrchestratorBuilder...using_search("ogis")`.
Case study 3 writes to `<case>_trace<t>_<learner>_ogis_<date>`, so a BFS sweep and an
OGIS sweep can share a snapshot.

## Checked

Unit tests with fake specifications for the early stop, the union and pruning.
Real searches, 5 minutes each: pcar trace 4 (ILASP) stopped after one step with 10
solutions, where the BFS queued 1,632 nodes. minepump trace 2 (FastLAS) found no
realisable assumption step, went on from a 7-assumption union of the strongest
candidates, and had 346 solutions in 61 guarantee steps when stopped.

## Found on the way

`BFSRepairOrchestrator._record_if_solution` passes `prev=None` to
`connect_leaf_node`, which raises a TypeError. No sweep has reached it: no log of any
run has a branch that ended standing on a solution. OGIS records its own leaves.
