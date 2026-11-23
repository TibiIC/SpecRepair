"""
Algorithm ogis_based_synthesis_of_preferred_degradations of Chapter 4.

A second search, next to `BFSRepairOrchestrator` rather than a mode of it. The
BFS decides one candidate at a time: each is verified, and recorded or queued, on
its own. OGIS decides once for the whole assumption step:

* if any assumption degradation is realisable, the search stops there
  (lines check_early_stop and early_stop);
* otherwise it continues from a single intermediate specification, the preferred
  one among the unrealisable candidates (line first_ispec), which in general is
  none of the candidates: its assumptions are the union of the strongest ones.

From there on it is the counter-play-guided guarantee weakening loop, one queue
entry per pair of a specification and a set of counter-plays, which the
orchestration manager's queue already is.

What it counts (`PERFCOUNT` lines at exit, also when the hour's SIGTERM ends the
run; TOSEM W5, W6, R3.6): candidates and solutions of the assumption step,
whether it stopped early, the guarantee-step iterations and their candidates and
solutions, solutions whose guarantees differ from the original's, whether the
merged intermediate specification was itself realisable, and the time
and Spot (ltlfilt) calls of the preference filter at line first_ispec. None of
these change what the search does.

What is left out, as in the BFS: the final `merge(filterPreferred(...))` of
lines early_stop and end. The recorder holds `learnedSolutions`, and the
post-processing that runs after every search filters and merges them.
"""
import logging
from copy import deepcopy
from functools import reduce
from typing import List, Optional, Tuple

from main.bfs_repair_orchestrator import BFSRepairOrchestrator, _learning_label
from spec_repair.components.repair_data import RepairData
from spec_repair.enums import Learning
from spec_repair.exceptions import SpecificationNotVerifiableException
from spec_repair.interfaces.ispecification import ISpecification
from spec_repair.loggers.progress_reporter import Timed
from spec_repair.ltl_types import GR1FormulaType
from spec_repair.model.counter_trace import CounterTrace
from spec_repair.util import perf

_log = logging.getLogger(__name__)

_COUNTS = ("ogis_asm_candidates", "ogis_asm_unrealisable", "ogis_asm_solutions", "ogis_early_stop",
           "ogis_gar_iterations", "ogis_gar_candidates", "ogis_gar_solutions",
           "ogis_solutions_with_changed_guarantees", "ogis_intermediate_realisable", "ogis_prefer_seconds")

Candidate = Tuple[ISpecification, RepairData]


def find_minimal(specs: List[ISpecification], formula_type: GR1FormulaType) -> List[ISpecification]:
    """
    Algorithm filter_minimal_formulas, over the formulas of one type: the
    strongest sets, one representative for each equivalence class.
    """
    minimal: List[ISpecification] = []
    for spec in specs:
        # Identical sets are equivalent, and ltlfilt need not say so.
        if any(_text(m, formula_type) == _text(spec, formula_type) for m in minimal):
            continue
        if any(m.implies(spec, formula_type) for m in minimal):
            continue        # dominated or duplicate
        minimal = [m for m in minimal if not (spec.implies(m, formula_type) and not m.implies(spec, formula_type))]
        minimal.append(spec)
    return minimal


def _text(spec: ISpecification, formula_type: GR1FormulaType) -> str:
    return spec.extract_sub_specification(lambda x: x["type"] == formula_type).to_str()


def _count_since(prefix: str, before: dict, started: float) -> None:
    """The seconds since `started`, and the Spot calls since `before`, as counts named `prefix_...`."""
    perf.set_count(f"{prefix}_seconds", perf.time.perf_counter() - started)
    for kind, total in perf.totals().items():
        if kind.startswith("ltl_"):
            old = before.get(kind, {"calls": 0, "seconds": 0.0})
            perf.set_count(f"{prefix}_{kind}_calls", total["calls"] - old["calls"])
            perf.set_count(f"{prefix}_{kind}_seconds", total["seconds"] - old["seconds"])


def filter_preferred(specs: List[ISpecification]) -> List[ISpecification]:
    """
    Algorithm filter_preferred_specifications: the union A* of the strongest
    assumption sets, paired with each of the strongest guarantee sets.

    The union is taken with `merge`, which keeps every distinct formula once.
    """
    min_asms = find_minimal(specs, GR1FormulaType.ASM)
    min_gars = find_minimal(specs, GR1FormulaType.GAR)
    asm_star = reduce(lambda a, b: a.merge(b), min_asms[1:], min_asms[0])
    asm_star = asm_star.extract_sub_specification(lambda x: x["type"] == GR1FormulaType.ASM)
    preferred = []
    for gars in min_gars:
        g = gars.extract_sub_specification(lambda x: x["type"] == GR1FormulaType.GAR)
        preferred.append(asm_star.merge(g))
    return preferred


class OGISRepairOrchestrator(BFSRepairOrchestrator):
    def __init__(self, *args, prune_weaker_than_solutions: bool = False, **kwargs):
        """
        `prune_weaker_than_solutions` turns on the second optimisation of
        Section 4.3: an intermediate specification already weaker than a
        solution is not queued. It is off by default, because it compares whole
        guarantee sets with ltlfilt, the same comparison that has run for days in
        the post-processing of amba.
        """
        super().__init__(*args, **kwargs)
        self._prune_weaker = prune_weaker_than_solutions

    def repair_bfs(self, og_spec: ISpecification, og_data: RepairData):
        """The entry point the BFS has, so callers need not know which search they built."""
        return self.repair_ogis(og_spec, og_data)

    # ---------------- the algorithm ----------------

    def repair_ogis(self, og_spec: ISpecification, og_data: RepairData):
        self._initialise_repair()
        self._reporter.start()
        self._assert_repair_preconditions(og_spec, og_data)
        self._om.initialise_learning_tasks(og_spec, og_data)
        self._unresolved: List[str] = []
        self._node_no = 0
        self._solutions: List[ISpecification] = []
        self._og_gar_text = _text(og_spec, GR1FormulaType.GAR)
        for name in _COUNTS:
            perf.set_count(name, 0)

        # Line learn_asm_deg: one assumption step, from the violation trace.
        root = self._om.get_next()
        learned = self._learn(*root)
        unrealisable: List[Tuple[ISpecification, RepairData, list]] = []
        for learned_spec, data in learned:
            counter_examples = self._verify(root, learned_spec, data)
            if counter_examples:
                unrealisable.append((learned_spec, data, counter_examples))
        perf.set_count("ogis_asm_candidates", len(learned))
        perf.set_count("ogis_asm_unrealisable", len(unrealisable))
        perf.set_count("ogis_asm_solutions", len(self._solutions))

        # Lines check_early_stop and early_stop.
        if self._solutions:
            perf.set_count("ogis_early_stop", 1)
            self._reporter.event(
                "STOP", f"{len(self._solutions)} realisable assumption degradation(s); "
                        f"guarantee weakening is not needed")
            return self._finish()
        if not unrealisable:
            # Not covered by the algorithm, which assumes the trace violates an
            # assumption that some degradation repairs. The preconditions check
            # the first half.
            self._unresolved.append("no assumption degradation to continue from")
            return self._finish()

        # Line first_ispec: the preferred intermediate specification.
        before, started = perf.totals(), perf.time.perf_counter()
        with Timed(self._reporter, "PREFER", "choosing the intermediate specification") as t:
            specs = [s for s, _, _ in unrealisable]
            i_spec = filter_preferred(specs)[0]
            t.result(f"from {len(specs)} unrealisable candidate(s)")
        _count_since("ogis_prefer", before, started)
        same = [(d, c) for s, d, c in unrealisable if s.to_str() == i_spec.to_str()]
        if same:
            i_data, counter_examples = same[0]
        else:
            i_data = self._merged_data(root[1], [d for _, d, _ in unrealisable])
            counter_examples = self._counter_plays(root, i_spec, i_data)
            if counter_examples is None:
                return self._finish()
            if not counter_examples:
                # Stronger assumptions than an unrealisable candidate's cannot make
                # it realisable, so this would be a fault worth seeing.
                self._unresolved.append("the merged intermediate specification is realisable")
                perf.set_count("ogis_intermediate_realisable", 1)
                self._record_leaf_if_solution(i_spec, i_data, prev=root)
                return self._finish()

        # Lines first_set_cp to init_queue_end.
        self._enqueue_counter_plays(root, i_spec, counter_examples)

        # Lines cpgis_start to cpgis_end.
        while self._om.has_next():
            spec, data = self._om.get_next()
            learned = self._learn(spec, data)
            perf.count("ogis_gar_iterations")
            perf.count("ogis_gar_candidates", len(learned))
            if not learned:
                self._after_empty_step(spec, data)
                continue
            for learned_spec, new_data in learned:
                counter_examples = self._verify((spec, data), learned_spec, new_data)
                if counter_examples:
                    self._enqueue_counter_plays((spec, data), learned_spec, counter_examples)
        return self._finish()

    # ---------------- the steps ----------------

    def _learn(self, spec: ISpecification, data: RepairData) -> List[Candidate]:
        self._node_no += 1
        self._reporter.node_started(depth=data.learning_steps, node=self._node_no,
                                    queue=self._om.pending_count(),
                                    learning_type=_learning_label(data.learning_type))
        learner = self._learners[self._discriminator.get_learning_strategy(spec, data)]
        with Timed(self._reporter, "LEARN", f"learning d{data.learning_steps} ({_learning_label(data.learning_type)})") as t:
            learned = learner.learn_new(spec, data)
            t.result(f"{len(learned)} candidate(s)")
        self._last_learner = learner
        return learned

    def _verify(self, prev: Candidate, learned_spec: ISpecification, data: RepairData) -> Optional[list]:
        """
        One candidate of a step: a solution is recorded, an unrealisable
        candidate returns its counter-plays, and anything else returns None.
        """
        spec, _ = prev
        counter_examples = self._counter_plays(prev, learned_spec, data)
        if counter_examples is None:
            return None
        if not counter_examples:
            if not self._is_solution(learned_spec, data):
                self._report_learner_fault(spec, learned_spec, data, self._last_learner)
                return None
            self._record_leaf(learned_spec, data, prev)
            return None
        intermediate_id = self._intermediate_recorder.add(learned_spec)
        self._logger.record(intermediate_id, learned_spec, data, "Intermediate")
        self._reporter.event("CEX", f"spec #{intermediate_id} -> {len(counter_examples)} counter-example(s)")
        return counter_examples

    def _counter_plays(self, prev: Candidate, spec: ISpecification, data: RepairData) -> Optional[list]:
        """Line cpgis_get_set_cp. An empty list means realisable, None that Spectra cannot check it."""
        try:
            with Timed(self._reporter, "VERIFY", f"verifying d{data.learning_steps} candidate", min_seconds=5.0):
                return self._oracle.is_valid_or_counter_arguments(spec, data) or []
        except SpecificationNotVerifiableException as e:
            reason = str(e).split("\n", 1)[0]
            self._logger.record(-1, spec, data, f"Unverifiable: {reason}")
            self._reporter.event("SKIP", f"cannot verify - {reason}")
            return None

    def _enqueue_counter_plays(self, prev: Candidate, spec: ISpecification,
                               counter_examples: List[Tuple[CounterTrace, RepairData]]):
        """
        One queue entry per set of counter-plays, each a single counter-play here.
        The guarantee step learns from that set alone (Algorithm learn_step).

        isRedundantCandidate: the queue does not take a pair it has already seen,
        and, with `prune_weaker_than_solutions`, nothing weaker than a solution.
        """
        if self._prune_weaker and any(s.implies(spec, GR1FormulaType.GAR) for s in self._solutions):
            self._reporter.event("PRUNE", "weaker than a solution found")
            return
        for counter_play, data in counter_examples:
            new_data = self._guarantee_data(data, counter_play, spec)
            self._om.enqueue_new_tasks(spec, new_data, prev=prev, failed_spec=spec)

    def _after_empty_step(self, spec: ISpecification, data: RepairData):
        """
        A guarantee step that learned nothing. A deadlock counter-play is completed
        first (Section 5.3), with the BFS's mitigation, and the completions queued.
        """
        alternatives = self._mitigator.prepare_alternative_learning_tasks(spec, data)
        alternatives = [(s, d) for s, d in alternatives
                        if not (s.to_str() == spec.to_str() and d.counter_traces == data.counter_traces)]
        self._reporter.event("MITIG", f"{len(alternatives)} alternative task(s)")
        for alt_spec, alt_data in alternatives:
            self._om.enqueue_new_tasks(alt_spec, alt_data, prev=(spec, data))
        if not alternatives and not self._record_leaf_if_solution(spec, data, prev=(spec, data)) \
                and data.unresolvable_reason:
            self._unresolved.append(data.unresolvable_reason)
            self._reporter.event("LIMIT", f"branch abandoned - {data.unresolvable_reason}")

    def _record_leaf(self, spec: ISpecification, data: RepairData, prev: Candidate):
        learned_id = self._recorder.add(spec)
        self._om.connect_leaf_node(spec, learned_id, prev=prev)
        self._logger.record(learned_id, spec, data, "Learned")
        self._reporter.event("SOLVED", f"leaf #{learned_id}")
        self._solutions.append(spec)
        if prev[1].learning_type == Learning.GUARANTEE_WEAKENING:
            perf.count("ogis_gar_solutions")
        if _text(spec, GR1FormulaType.GAR) != self._og_gar_text:
            perf.count("ogis_solutions_with_changed_guarantees")

    def _record_leaf_if_solution(self, spec: ISpecification, data: RepairData, prev: Candidate) -> bool:
        """`_record_if_solution`, with the task the leaf hangs from."""
        if not self._is_solution(spec, data):
            return False
        self._record_leaf(spec, data, prev)
        return True

    @staticmethod
    def _guarantee_data(data: RepairData, counter_play, spec: ISpecification) -> RepairData:
        new_data = deepcopy(data)
        new_data.counter_traces = [counter_play]
        new_data.learning_type = Learning.GUARANTEE_WEAKENING
        new_data.spec_history.append(deepcopy(spec))
        new_data.unresolvable_reason = None
        return new_data

    @staticmethod
    def _merged_data(root_data: RepairData, datas: List[RepairData]) -> RepairData:
        """The record of the merged intermediate specification: every adaptation it took in."""
        merged = deepcopy(root_data)
        merged.adaptation_history = [a for d in datas for a in d.adaptation_history]
        merged.learning_steps = max(d.learning_steps for d in datas)
        return merged

    def _finish(self):
        if self._unresolved:
            counts = {r: self._unresolved.count(r) for r in set(self._unresolved)}
            self._reporter.event("LIMIT", "unresolved branches: " + ", ".join(
                f"{n}x {reason}" for reason, n in sorted(counts.items())))
        if self._learner_faults:
            _log.error("%d LEARNER CONTRACT VIOLATION(S) in this run. See the learner_faults/ bundles.",
                       self._learner_faults)
            self._reporter.event("FAULT", f"{self._learner_faults} learner contract violation(s) "
                                          f"- results are not trustworthy until investigated")
        self._reporter.finish(len(self._recorder.get_specs()), len(self._intermediate_recorder.get_specs()))
