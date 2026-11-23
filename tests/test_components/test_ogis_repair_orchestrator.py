import unittest
from collections import deque
from unittest.mock import MagicMock, patch

from main import ogis_repair_orchestrator as ogis
from main.ogis_repair_orchestrator import OGISRepairOrchestrator, filter_preferred, find_minimal
from spec_repair.components.repair_data import RepairData
from spec_repair.enums import Learning
from spec_repair.ltl_types import GR1FormulaType
from spec_repair.util import perf

ASM, GAR = GR1FormulaType.ASM, GR1FormulaType.GAR


class FakeSpec:
    """A specification as two sets of formulas, each standing for the traces it allows."""
    def __init__(self, asm, gar, name=""):
        self.asm, self.gar, self.name = frozenset(asm), frozenset(gar), name

    def _lang(self, t):
        # a formula is a frozenset of allowed traces; a set of formulas allows their intersection
        sets = self.asm if t == ASM else self.gar
        return frozenset.intersection(*sets) if sets else frozenset(range(100))

    def implies(self, other, t):
        return self._lang(t) <= other._lang(t)

    def extract_sub_specification(self, f):
        keep_asm = f({"type": ASM})
        return FakeSpec(self.asm if keep_asm else (), () if keep_asm else self.gar)

    def merge(self, other):
        return FakeSpec(self.asm | other.asm, self.gar | other.gar)

    def to_str(self, **_):
        return repr((sorted(map(sorted, self.asm)), sorted(map(sorted, self.gar))))


A = frozenset({1, 2, 3}); B = frozenset({1, 2}); C = frozenset({2, 3}); G = frozenset({1, 2, 3})


class TestFilterPreferred(unittest.TestCase):
    def test_find_minimal_keeps_the_strongest_once(self):
        weak, strong, same = FakeSpec({A}, {G}), FakeSpec({B}, {G}), FakeSpec({B}, {G})
        self.assertEqual(find_minimal([weak, strong, same], ASM), [strong])

    def test_incomparable_sets_are_all_kept(self):
        b, c = FakeSpec({B}, {G}), FakeSpec({C}, {G})
        self.assertEqual(find_minimal([b, c], ASM), [b, c])

    def test_the_assumptions_are_the_union_of_the_strongest(self):
        [preferred] = filter_preferred([FakeSpec({B}, {G}), FakeSpec({C}, {G}), FakeSpec({A}, {G})])
        self.assertEqual(preferred.asm, {B, C})
        self.assertEqual(preferred.gar, {G})


def repairer(learned, verdicts, **kw):
    """learned: what each learning call returns, in order; verdicts: spec name -> counter-examples"""
    learner = MagicMock()
    learner.learn_new.side_effect = list(learned)
    oracle = MagicMock()
    oracle.is_valid_or_counter_arguments.side_effect = lambda s, d: verdicts[s.name]
    om = MagicMock()
    stack = deque()
    om.initialise_learning_tasks.side_effect = lambda s, d: stack.append((s, d))
    om.enqueue_new_tasks.side_effect = lambda s, d, prev=None, failed_spec=None: stack.append((s, d))
    om.has_next.side_effect = lambda: bool(stack)
    om.get_next.side_effect = lambda: stack.popleft()
    om.pending_count.side_effect = lambda: len(stack)
    disc = MagicMock(); disc.get_learning_strategy.return_value = "x"
    mitigator = MagicMock(); mitigator.prepare_alternative_learning_tasks.return_value = []
    recorders = []
    for _ in range(2):
        rec = MagicMock(); kept = []
        rec.add.side_effect = lambda spec, kept=kept: kept.append(spec) or len(kept) - 1
        rec.get_specs.side_effect = lambda kept=kept: list(kept)
        recorders.append(rec)
    r = OGISRepairOrchestrator({"x": learner}, oracle, disc, mitigator, om=om, recorder=recorders[0],
                               intermediate_recorder=recorders[1], logger=MagicMock(), **kw)
    r._assert_repair_preconditions = lambda s, d: None
    # realisable, as the oracle says, and the trace already passes the assumptions
    r._is_solution = lambda s, d: verdicts.get(s.name, "unknown") is None
    return r, learner


def asm_data():
    return RepairData(["t"], [], Learning.ASSUMPTION_WEAKENING)


class TestOGIS(unittest.TestCase):
    def test_a_realisable_assumption_step_stops_the_search(self):
        ok, bad = FakeSpec({B}, {G}, "ok"), FakeSpec({C}, {G}, "bad")
        r, learner = repairer([[(ok, asm_data()), (bad, asm_data())]],
                              {"ok": None, "bad": [("c1", asm_data())]})
        r.repair_ogis(FakeSpec({A}, {G}, "root"), asm_data())
        self.assertEqual(learner.learn_new.call_count, 1)
        self.assertEqual(r._solutions, [ok])

    def test_otherwise_one_merged_specification_goes_on_to_guarantees(self):
        b, c = FakeSpec({B}, {G}, "b"), FakeSpec({C}, {G}, "c")
        g_ok = FakeSpec({B, C}, {A}, "g_ok")
        verdicts = {"b": [("cb", asm_data())], "c": [("cc", asm_data())],
                    "": [("c1", asm_data()), ("c2", asm_data())], "g_ok": None}
        r, learner = repairer([[(b, asm_data()), (c, asm_data())],
                               [(g_ok, asm_data())], []], verdicts)
        r.repair_ogis(FakeSpec({A}, {G}, "root"), asm_data())
        steps = [call.args for call in learner.learn_new.call_args_list]
        self.assertEqual(len(steps), 3)
        spec, data = steps[1]
        self.assertEqual(spec.asm, {B, C})              # the union A*, not b or c
        self.assertEqual(data.learning_type, Learning.GUARANTEE_WEAKENING)
        self.assertEqual(data.counter_traces, ["c1"])   # one set of counter-plays per entry
        self.assertEqual(steps[2][1].counter_traces, ["c2"])
        self.assertEqual(r._solutions, [g_ok])

    def test_with_pruning_nothing_weaker_than_a_solution_is_queued(self):
        b = FakeSpec({B}, {G}, "b")
        strong_sol = FakeSpec({B}, {B}, "sol")
        weaker = FakeSpec({B}, {A}, "weaker")
        verdicts = {"b": [("cb", asm_data())], "sol": None, "weaker": [("cw", asm_data())]}
        r, learner = repairer([[(b, asm_data())], [(strong_sol, asm_data()), (weaker, asm_data())]],
                              verdicts, prune_weaker_than_solutions=True)
        r.repair_ogis(FakeSpec({A}, {G}, "root"), asm_data())
        self.assertEqual(learner.learn_new.call_count, 2)



class TestOGISCounts(unittest.TestCase):
    """The PERFCOUNT figures the evaluation reads (TOSEM W5, W6, R3.6)."""
    def setUp(self):
        perf.reset()

    def tearDown(self):
        perf.reset()

    def test_an_early_stop_is_counted_and_no_guarantee_step_runs(self):
        ok, bad = FakeSpec({B}, {G}, "ok"), FakeSpec({C}, {G}, "bad")
        r, _ = repairer([[(ok, asm_data()), (bad, asm_data())]],
                        {"ok": None, "bad": [("c1", asm_data())]})
        r.repair_ogis(FakeSpec({A}, {G}, "root"), asm_data())
        c = perf.counts()
        self.assertEqual((c["ogis_asm_candidates"], c["ogis_asm_unrealisable"], c["ogis_asm_solutions"]), (2, 1, 1))
        self.assertEqual(c["ogis_early_stop"], 1)
        self.assertEqual((c["ogis_gar_iterations"], c["ogis_gar_solutions"]), (0, 0))
        self.assertEqual(c["ogis_solutions_with_changed_guarantees"], 0)

    def test_guarantee_steps_and_their_solutions_are_counted(self):
        b, c = FakeSpec({B}, {G}, "b"), FakeSpec({C}, {G}, "c")
        g_ok = FakeSpec({B, C}, {B}, "g_ok")              # guarantees weakened: B, not G
        verdicts = {"b": [("cb", asm_data())], "c": [("cc", asm_data())],
                    "": [("c1", asm_data()), ("c2", asm_data())], "g_ok": None}
        r, _ = repairer([[(b, asm_data()), (c, asm_data())], [(g_ok, asm_data())], []], verdicts)
        r.repair_ogis(FakeSpec({A}, {G}, "root"), asm_data())
        n = perf.counts()
        self.assertEqual(n["ogis_early_stop"], 0)
        self.assertEqual((n["ogis_gar_iterations"], n["ogis_gar_candidates"], n["ogis_gar_solutions"]), (2, 1, 1))
        self.assertEqual(n["ogis_solutions_with_changed_guarantees"], 1)
        self.assertGreaterEqual(n["ogis_prefer_seconds"], 0)


if __name__ == "__main__":
    unittest.main()
