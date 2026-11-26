import itertools
import random
import unittest

import spot
from py_ltl.formula import (AtomicProposition, And, Eventually, Globally, Implies, Next, Or,
                             Prev)

from spec_repair.helpers.formatters.spot_formula_formatter import SpotFormulaFormatter
from spec_repair.helpers.formatters.spot_specification_formatter import SpotSpecificationFormatter
from spec_repair.ltl_types import GR1FormulaType, PathSemantics
from spec_repair.model.spectra_specification import (SpectraSpecification, are_equivalent,
                                                      does_left_imply_right)
from spec_repair.util.path_semantics import (TruncatedPathSemantics, View, current_semantics,
                                             parse, semantics_for, use_semantics)

ALIVE = TruncatedPathSemantics.ALIVE
PHI = "(!highwater | !methane)"
# The two assumption weakenings OGIS conjoined on minepump trace 1 (R8, FastLAS).
UNION = f"G(X(methane) -> {PHI}) & G(X(!methane) -> {PHI})"
ORIGINAL = f"G({PHI})"

# minepump, case_study_3/minepump/violation_trace_1.txt: (highwater, methane, pump)
MINEPUMP_TRACE_1 = [(0, 0, 0), (0, 1, 1), (0, 0, 0), (0, 1, 1), (0, 1, 0), (0, 1, 0), (1, 1, 0)]

MINEPUMP_HEADER = """module Minepump

env boolean highwater;
env boolean methane;
sys boolean pump;

assumption -- initial_assumption
	(highwater=false&methane=false);

assumption -- assumption1_1
	G(((PREV(pump=true)&pump=true)->next(highwater=false)));
"""

MINEPUMP_GUARANTEES = """
guarantee -- initial_guarantee
	pump=false;

guarantee -- guarantee1_1
	G((highwater=true->next(pump=true)));

guarantee -- guarantee2_1
	G((methane=true->next(pump=false)));
"""

ORIGINAL_SPEC = MINEPUMP_HEADER + """
assumption -- assumption2_1
	G((highwater=false|methane=false));
""" + MINEPUMP_GUARANTEES

# The final specification of minepump trace 1, R8 FastLAS: OGIS's merged
# intermediate specification, which Spot found equivalent to the original.
MERGED_SPEC = MINEPUMP_HEADER + """
assumption -- assumption2_1_0
	G((pump=true->(highwater=false|methane=false)));

assumption -- assumption2_1_1
	G((PREV(highwater=true)->(highwater=false|methane=false)));

assumption -- assumption2_1_2
	G((next(methane=true)->(highwater=false|methane=false)));

assumption -- assumption2_1_3
	G((PREV(methane=false)->(highwater=false|methane=false)));

assumption -- assumption2_1_4
	G((next(highwater=false)->(highwater=false|methane=false)));

assumption -- assumption2_1_5
	G((next(highwater=true)->(highwater=false|methane=false)));

assumption -- assumption2_1_6
	G((PREV(pump=true)->(highwater=false|methane=false)));

assumption -- assumption2_1_7
	G((next(methane=false)->(highwater=false|methane=false)));
""" + MINEPUMP_GUARANTEES


def _letter(values: dict, alive: bool) -> str:
    literals = [name if value else f"!{name}" for name, value in sorted(values.items())]
    literals.append(ALIVE if alive else f"!{ALIVE}")
    return " & ".join(literals)


def satisfies_finite(formula: str, trace: list) -> bool:
    """Whether the finite `trace` (dicts of atom values) satisfies the translated formula."""
    letters = [_letter(step, True) for step in trace]
    letters.append(f"cycle{{{_letter({k: False for k in trace[0]}, False)}}}")
    word = spot.parse_word(";".join(letters))
    automaton = spot.translate(spot.formula(TruncatedPathSemantics().translate(formula)))
    return automaton.intersects(word.as_automaton())


def reference(node, i: int, view: View, trace: list) -> bool:
    """
    Eisner et al.'s weak and strong views, directly, on a finite trace.

    Past the trace's end every formula holds weakly and none strongly. `Y`
    (Spectra's PREV) is false at position 0.
    """
    n = len(trace)
    if i >= n:
        return view is View.WEAK
    op = node[0]
    flip = view.flipped()
    if op == "tt":
        return True
    if op == "ff":
        return False
    if op == "ap":
        return bool(trace[i][node[1]])
    if op == "not":
        return not reference(node[1], i, flip, trace)
    if op == "and":
        return all(reference(p, i, view, trace) for p in node[1:])
    if op == "or":
        return any(reference(p, i, view, trace) for p in node[1:])
    if op == "implies":
        return (not reference(node[1], i, flip, trace)) or reference(node[2], i, view, trace)
    if op == "X":
        return reference(node[1], i + 1, view, trace)
    if op == "Y":
        return i > 0 and reference(node[1], i - 1, view, trace)
    if op == "F":
        return any(reference(node[1], k, view, trace) for k in range(i, n + 1))
    if op == "G":
        return all(reference(node[1], k, view, trace) for k in range(i, n + 1))
    if op == "U":
        return any(reference(node[2], k, view, trace)
                   and all(reference(node[1], j, view, trace) for j in range(i, k))
                   for k in range(i, n + 1))
    raise NotImplementedError(op)


def on_lasso(node, i: int, word: list, loop_start: int) -> bool:
    """Plain LTL, with `Y`, on the infinite word that repeats word[loop_start:] forever."""
    n, op = len(word), node[0]
    later = sorted(set(range(i, n)) | set(range(loop_start, n)))
    if op == "tt":
        return True
    if op == "ff":
        return False
    if op == "ap":
        return word[i][node[1]]
    if op == "not":
        return not on_lasso(node[1], i, word, loop_start)
    if op == "and":
        return all(on_lasso(p, i, word, loop_start) for p in node[1:])
    if op == "or":
        return any(on_lasso(p, i, word, loop_start) for p in node[1:])
    if op == "implies":
        return not on_lasso(node[1], i, word, loop_start) or on_lasso(node[2], i, word, loop_start)
    if op == "X":
        return on_lasso(node[1], i + 1 if i + 1 < n else loop_start, word, loop_start)
    if op == "Y":
        return i > 0 and on_lasso(node[1], i - 1, word, loop_start)
    if op == "F":
        return any(on_lasso(node[1], k, word, loop_start) for k in later)
    if op == "G":
        return all(on_lasso(node[1], k, word, loop_start) for k in later)
    if op == "U":
        # Positions in the order the word visits them, one lap of the loop.
        order = list(range(i, n)) + list(range(loop_start, min(i, n)))
        for k, position in enumerate(order):
            if on_lasso(node[2], position, word, loop_start):
                return all(on_lasso(node[1], p, word, loop_start) for p in order[:k])
        return False
    raise NotImplementedError(op)


ATOMS = ("a", "b", "c")
LETTERS = [dict(zip(ATOMS, values)) for values in itertools.product([False, True], repeat=3)]
# Every trace of length 1 to 4 over three atoms: 8 + 64 + 512 + 4096.
ALL_TRACES = [list(steps) for n in range(1, 5) for steps in itertools.product(LETTERS, repeat=n)]


def as_dead_end(trace: list) -> tuple:
    """`trace` as the infinite word the translation reads: ALIVE along it, then never."""
    alive = [dict(step, **{ALIVE: True}) for step in trace]
    return alive + [dict({k: False for k in ATOMS}, **{ALIVE: False})], len(trace)


def lassos() -> list:
    """Prefixes of 0-2 letters and loops of 1-2, the loop unrolled twice so PREV sees it."""
    out = []
    for p, l in itertools.product(range(3), range(1, 3)):
        for prefix in itertools.product(LETTERS, repeat=p):
            for loop in itertools.product(LETTERS, repeat=l):
                out.append((list(prefix) + list(loop) * 3, p + 2 * l))
    return out


def gr1_literal(rng: random.Random) -> tuple:
    atom, value = rng.choice(ATOMS), rng.random() < 0.5
    tree, node = AtomicProposition(atom, value), ("ap", atom) if value else ("not", ("ap", atom))
    op = rng.choice(["current", "next", "prev"])
    if op == "next":
        return Next(tree), ("X", node)
    if op == "prev":
        return Prev(tree), ("Y", node)
    return tree, node


def gr1_part(rng: random.Random, conjoin: bool) -> tuple:
    tree, node = gr1_literal(rng)
    for _ in range(rng.randint(0, 1)):
        other_tree, other_node = gr1_literal(rng)
        tree = And(tree, other_tree) if conjoin else Or(tree, other_tree)
        node = ("and" if conjoin else "or", node, other_node)
    if rng.random() < 0.15:
        # PREV of a compound, as the case studies have.
        tree, node = Prev(tree), ("Y", node)
    return tree, node


def random_gr1_formula(rng: random.Random) -> tuple:
    """
    A formula of the shapes the learner produces, as (py_ltl tree, reference node).

    Invariants, responses, justice and initial formulas, with current, next
    and PREV literals anywhere, PREV inside F included (a consequent exception
    on a response formula).
    """
    shape = rng.choice(["invariant", "invariant", "response", "justice", "initial"])
    antecedent = gr1_part(rng, conjoin=True) if rng.random() < 0.8 else None
    consequent = gr1_part(rng, conjoin=False)
    if shape == "justice":
        return Globally(Eventually(consequent[0])), ("G", ("F", consequent[1]))
    if shape == "response":
        consequent = Eventually(consequent[0]), ("F", consequent[1])
    body = consequent if antecedent is None else (
        Implies(antecedent[0], consequent[0]), ("implies", antecedent[1], consequent[1]))
    if shape == "initial":
        return body
    return Globally(body[0]), ("G", body[1])


def random_formula(rng: random.Random, depth: int, atoms=("a", "b")) -> str:
    if depth == 0 or rng.random() < 0.25:
        return rng.choice([*atoms, f"!{atoms[0]}", "true", "false"])
    kind = rng.choice(["!", "&", "|", "->", "X", "F", "G", "U"])
    if kind in ("X", "F", "G", "!"):
        return f"{kind}({random_formula(rng, depth - 1, atoms)})"
    return f"({random_formula(rng, depth - 1, atoms)}) {kind} ({random_formula(rng, depth - 1, atoms)})"


class TestTranslation(unittest.TestCase):

    def test_infinite_leaves_formulas_alone(self):
        self.assertEqual(semantics_for(PathSemantics.INFINITE).translate(UNION), UNION)
        self.assertIsNone(semantics_for(PathSemantics.INFINITE).domain())

    def test_antecedent_next_is_strong_and_consequent_next_weak(self):
        translated = TruncatedPathSemantics().translate("G(X(a) -> X(b))")
        self.assertIn(f"X({ALIVE} & (a))", translated)
        self.assertIn(f"X(!{ALIVE} | (b))", translated)

    def test_spot_reads_runs_of_operators_and_constants(self):
        self.assertEqual(parse("GF(a)"), ("G", ("F", ("ap", "a"))))
        self.assertEqual(parse("a U b U c"), ("U", ("ap", "a"), ("U", ("ap", "b"), ("ap", "c"))))
        self.assertEqual(parse("1 & 0"), ("and", ("tt",), ("ff",)))

    def test_matches_the_weak_view_on_random_finite_traces(self):
        rng = random.Random(20261126)
        for _ in range(300):
            formula = random_formula(rng, 3)
            trace = [{"a": rng.random() < 0.5, "b": rng.random() < 0.5}
                     for _ in range(rng.randint(1, 4))]
            expected = reference(parse(formula), 0, View.WEAK, trace)
            self.assertEqual(satisfies_finite(formula, trace), expected, (formula, trace))

    def test_matches_the_weak_view_on_every_short_trace(self):
        rng = random.Random(20261127)
        semantics = TruncatedPathSemantics()
        for _ in range(40):
            formula = random_formula(rng, 3, ATOMS)
            translated = parse(semantics.translate(formula))
            for trace in ALL_TRACES:
                word, end = as_dead_end(trace)
                self.assertEqual(on_lasso(translated, 0, word, end),
                                 reference(parse(formula), 0, View.WEAK, trace), (formula, trace))

    def test_matches_ltl_on_infinite_words(self):
        rng = random.Random(7)
        semantics = TruncatedPathSemantics()
        for _ in range(100):
            formula = random_formula(rng, 3)
            # On a path that never ends, the translation is the formula itself.
            translated = f"G({ALIVE}) & ({semantics.translate(formula)})"
            self.assertTrue(are_equivalent(translated, f"G({ALIVE}) & ({formula})",
                                           semantics_for(PathSemantics.INFINITE)), formula)


class TestPrev(unittest.TestCase):
    """
    SpotFormulaFormatter's PREV, which spot has no operator for, against `Y` read directly.

    The plain shift, G(a -> PREV(p)) as G(X(a) -> p), lost position 0, where
    PREV is false. In a probe on 2026-11-26, 274 of 1000 random formulas of
    these shapes differed from their plain shift on the short traces below,
    and 92 of 400 on the infinite words.
    """

    def test_formatter_and_translation_match_the_weak_view_on_every_short_trace(self):
        rng = random.Random(20261128)
        formatter, semantics = SpotFormulaFormatter(), TruncatedPathSemantics()
        for _ in range(60):
            tree, node = random_gr1_formula(rng)
            translated = parse(semantics.translate(formatter.format(tree)))
            for trace in ALL_TRACES:
                word, end = as_dead_end(trace)
                self.assertEqual(on_lasso(translated, 0, word, end),
                                 reference(node, 0, View.WEAK, trace),
                                 (formatter.format(tree), trace))

    def test_formatter_matches_past_time_ltl_on_infinite_words(self):
        rng = random.Random(20261129)
        formatter, words = SpotFormulaFormatter(), lassos()
        for _ in range(40):
            tree, node = random_gr1_formula(rng)
            formatted = parse(formatter.format(tree))
            for word, loop_start in words:
                self.assertEqual(on_lasso(formatted, 0, word, loop_start),
                                 on_lasso(node, 0, word, loop_start), formatter.format(tree))

    def test_prev_in_a_consequent_forbids_the_antecedent_at_position_0(self):
        tree = Globally(Implies(AtomicProposition("a", True), Prev(AtomicProposition("p", True))))
        formatted = SpotFormulaFormatter().format(tree)
        self.assertFalse(satisfies_finite(formatted, [{"a": True, "p": True}]))
        self.assertTrue(satisfies_finite(formatted, [{"a": False, "p": False}]))
        # The plain shift admits the trace PREV rules out.
        self.assertTrue(satisfies_finite("G(X(a) -> p)", [{"a": True, "p": True}]))


class TestComparisons(unittest.TestCase):

    def test_union_of_complementary_antecedents_is_the_original_on_infinite_words(self):
        self.assertTrue(are_equivalent(UNION, ORIGINAL, semantics_for(PathSemantics.INFINITE)))

    def test_union_is_strictly_weaker_on_truncated_paths(self):
        truncated = semantics_for(PathSemantics.TRUNCATED)
        self.assertFalse(are_equivalent(UNION, ORIGINAL, truncated))
        self.assertTrue(does_left_imply_right(ORIGINAL, UNION, truncated))
        self.assertFalse(does_left_imply_right(UNION, ORIGINAL, truncated))

    def test_union_is_g_of_next_true(self):
        self.assertTrue(are_equivalent(UNION, f"G(X(true) -> {PHI})",
                                       semantics_for(PathSemantics.TRUNCATED)))

    def test_weak_next_in_a_consequent(self):
        # `a` at the last step needs nothing of a step that is not there.
        self.assertTrue(are_equivalent("G(a -> X(false))", "G(!a)",
                                       semantics_for(PathSemantics.INFINITE)))
        self.assertFalse(are_equivalent("G(a -> X(false))", "G(!a)",
                                        semantics_for(PathSemantics.TRUNCATED)))

    def test_the_trace_admits_the_union_and_not_the_original(self):
        trace = [{"highwater": h, "methane": m} for h, m, _ in MINEPUMP_TRACE_1]
        self.assertTrue(satisfies_finite(UNION, trace))
        self.assertFalse(satisfies_finite(ORIGINAL, trace))

    def test_config_picks_the_semantics(self):
        with use_semantics(PathSemantics.INFINITE):
            self.assertTrue(are_equivalent(UNION, ORIGINAL))
            self.assertIs(current_semantics(), semantics_for(PathSemantics.INFINITE))
        with use_semantics(PathSemantics.TRUNCATED):
            self.assertFalse(are_equivalent(UNION, ORIGINAL))


class TestMinepumpMergedIntermediate(unittest.TestCase):
    """The specifications themselves, through the methods every filter uses."""

    def setUp(self):
        self.original = SpectraSpecification(ORIGINAL_SPEC)
        self.merged = SpectraSpecification(MERGED_SPEC)

    def test_equivalent_on_infinite_words(self):
        with use_semantics(PathSemantics.INFINITE):
            self.assertTrue(self.merged.equivalent_to(self.original, GR1FormulaType.ASM))

    def test_a_strict_weakening_on_truncated_paths(self):
        with use_semantics(PathSemantics.TRUNCATED):
            self.assertFalse(self.merged.equivalent_to(self.original, GR1FormulaType.ASM))
            self.assertTrue(self.original.implies(self.merged, GR1FormulaType.ASM))
            self.assertFalse(self.merged.implies(self.original, GR1FormulaType.ASM))
            self.assertTrue(self.merged.equivalent_to(self.original, GR1FormulaType.GAR))

    def test_the_trace_admits_the_merged_assumptions(self):
        asm = self.merged.to_formatted_string(SpotSpecificationFormatter(GR1FormulaType.ASM))
        trace = [{"highwater": h, "methane": m, "pump": p} for h, m, p in MINEPUMP_TRACE_1]
        self.assertTrue(satisfies_finite(asm, trace))
        original = self.original.to_formatted_string(SpotSpecificationFormatter(GR1FormulaType.ASM))
        self.assertFalse(satisfies_finite(original, trace))


if __name__ == "__main__":
    unittest.main()
