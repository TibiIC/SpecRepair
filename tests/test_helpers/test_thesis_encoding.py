"""
The translation against the satisfaction relation of Chapter 5.

`tests/test_helpers/thesis_semantics.py` implements Definition
finite_trace_satisfaction_of_gr1_formulas, and the unrolled semantics of lassos,
with no ASP in it. Each test generates random specifications and traces, runs the
real encoder and decoder through clingo, and compares the two. This replaces the
tests that pinned the text of the rules.
"""
import copy
import random
import subprocess
import unittest

from py_ltl.formula import AtomicProposition, Eventually, Not

from spec_repair.components.spec_generator import SpecGenerator
from spec_repair.helpers.formatters.asp_exception_formatter import reformat_conjunction_to_op_atom_conjunction
from spec_repair.ltl_types import GR1TemporalType
from spec_repair.model.adaptation_learned import Adaptation
from spec_repair.model.counter_trace import CounterTrace
from spec_repair.model.spectra_specification import SpectraSpecification
from spec_repair.util.asp_trace_util import create_atom_signature_asp, trace_list_to_asp_form
from spec_repair.util.ltl_formula_util import get_disjuncts_from_disjunction
from tests.test_helpers.thesis_semantics import ATOMS, Conj, F, Fin, Lasso, rnd_formula, rnd_part, rnd_state

N = 120
TRACE = "trace_name_0"
SHOW = "\n#show holds/3.\n#show entailed/1.\n"


class Flags:
    def __init__(self, *on):
        self.on = set(on)

    def is_enabled(self, name):
        return name in self.on


def solve(program):
    p = subprocess.run(["clingo", "0", "-V0", "--warn=none"], input=program, capture_output=True, text=True)
    lines = [l for l in p.stdout.splitlines() if l and l not in ("SATISFIABLE", "UNSATISFIABLE")]
    assert "UNSATISFIABLE" not in p.stdout
    assert len(lines) <= 1, "the program must have a unique answer set"
    return set(lines[0].split()) if lines else set()


def lit_str(it):
    return it[0] if it[1] else "!" + it[0]


def conj_str(c):
    out = []
    if c.prev:
        out.append("PREV(" + "&".join(map(lit_str, c.prev)) + ")")
    if c.cur:
        out.append("&".join(map(lit_str, c.cur)))
    if c.nxt:
        out.append("next(" + "&".join(map(lit_str, c.nxt)) + ")")
    return "&".join(out)


def dnf_str(d):
    parts = [conj_str(c) for c in d]
    return "|".join(f"({p})" for p in parts) if len(parts) > 1 else parts[0]


def formula_str(f):
    if f.kind == "ini":
        return dnf_str(f.cq)
    cq = f"F({dnf_str(f.cq)})" if f.kind == "res" else dnf_str(f.cq)
    return f"G({dnf_str(f.ant)}->{cq})"


def spec_of(named):
    text = "module T\n\nenv boolean a;\nenv boolean b;\nsys boolean c;\n\n"
    for name, f in named:
        text += f"assumption -- {name}\n\t{formula_str(f)};\n\n"
    return SpectraSpecification(text)


def lit_of(x):
    if isinstance(x, AtomicProposition):
        return x.name, bool(x.value)
    assert isinstance(x, Not)
    return x.formula.name, not bool(x.formula.value)


def conj_of(tree):
    d = reformat_conjunction_to_op_atom_conjunction(tree)
    return Conj(*(tuple(lit_of(x) for x in d.get(k, [])) for k in ("prev", "current", "next")))


def decoded(formula):
    ant = (Conj(),) if formula.antecedent is None else tuple(map(conj_of, get_disjuncts_from_disjunction(formula.antecedent)))
    cq, kind = formula.consequent, "inv"
    if formula.temp_type == GR1TemporalType.JUSTICE:
        kind = "res"
    if isinstance(cq, Eventually):
        cq, kind = cq.formula, "res"
    return F(kind, ant, tuple(map(conj_of, get_disjuncts_from_disjunction(cq))))


def trace_lines(states, name=TRACE):
    return [f"{'' if a in st else 'not_'}holds_at({a},{t},{name})." for t, st in enumerate(states) for a in ATOMS]


def random_formula(r, kinds=("inv", "res", "ini")):
    while True:
        f = rnd_formula(r, kinds=kinds, bot=0)
        if all(conj_str(c) for c in f.cq) and (f.kind == "ini" or all(conj_str(c) for c in f.ant)):
            return f


def program(spec, trace_asp, learning=None, flags=None, hypothesis=()):
    formulas = spec.to_asp(for_clingo=True) if learning is None else \
        spec.to_asp(learning_names=learning, for_clingo=False, hm=flags)
    return SpecGenerator.background_knowledge + formulas + create_atom_signature_asp(spec.get_atoms()) + \
        trace_asp + "\n".join(hypothesis) + SHOW


class TestTranslationOfFormulas(unittest.TestCase):
    def test_holds_iff_the_formula_holds_at_each_observed_time_point(self):
        """Theorem formula_equivalence_gr1."""
        r = random.Random(1)
        for _ in range(N):
            named = [(f"f{i}", random_formula(r)) for i in range(r.randint(1, 3))]
            states = [rnd_state(r) for _ in range(r.randint(1, 4))]
            model = solve(program(spec_of(named), trace_list_to_asp_form(trace_lines(states))))
            tr = Fin(states)
            for name, f in named:
                for t in tr.points():
                    self.assertEqual(tr.holds(f, t), f"holds({name},{t},{TRACE})" in model, (states, formula_str(f), t))

    def test_next_is_strong_in_an_antecedent(self):
        """A next at the last observed time point fails, so the formula is not triggered."""
        f = F("inv", (Conj((), (), (("a", True),)),), (Conj((), (("b", True),), ()),))
        model = solve(program(spec_of([("f0", f)]), trace_list_to_asp_form(trace_lines([frozenset()]))))
        self.assertIn(f"holds(f0,0,{TRACE})", model)

    def test_next_is_weak_in_a_consequent(self):
        """A next at the last observed time point reaches the weak time point, and holds."""
        f = F("inv", (Conj((), (("b", True),), ()),), (Conj((), (), (("a", True),)),))
        model = solve(program(spec_of([("f0", f)]), trace_list_to_asp_form(trace_lines([frozenset({"b"})]))))
        self.assertIn(f"holds(f0,0,{TRACE})", model)


class TestHypotheses(unittest.TestCase):
    def check(self, f, states, hypothesis, on):
        spec = spec_of([("f0", f)])
        adapted = copy.deepcopy(spec).integrate_multiple([Adaptation.from_str(h.rstrip(".")) for h in hypothesis])
        degraded = decoded(adapted.get_formula("f0"))
        tr = Fin(states)
        model = solve(program(spec, trace_list_to_asp_form(trace_lines(states)), ["f0"], Flags(*on), hypothesis))
        self.assertEqual(all(tr.holds(degraded, t) for t in tr.points()), f"entailed({TRACE})" in model,
                         (states, formula_str(f), hypothesis, formula_str(degraded)))

    def test_every_antecedent_exception_is_conjoined_to_its_disjunct(self):
        """
        Two rules for one disjunct strengthen it with both literals. They used to
        be applied as two disjuncts, which left the violated time point unguarded.
        """
        f = F("inv", (Conj((), (("b", False),), ()),), (Conj((), (("c", True),), ()),))
        rules = ["antecedent_exception(f0,1,V1,V2) :- timepoint(V1,V2), not holds_at_op(current,a,V1,V2).",
                 "antecedent_exception(f0,1,V1,V2) :- timepoint(V1,V2), not not_holds_at_op(current,a,V1,V2)."]
        spec = spec_of([("f0", f)])
        adapted = copy.deepcopy(spec).integrate_multiple([Adaptation.from_str(h.rstrip(".")) for h in rules])
        self.assertEqual(3, len(decoded(adapted.get_formula("f0")).ant[0].cur))

    def test_a_previous_literal_fails_at_time_point_0(self):
        """The exception is derived at 0, where the old shape had no time point to inspect."""
        f = F("inv", (Conj((), (("a", True),), ()),), (Conj((), (("b", True),), ()),))
        self.check(f, [frozenset({"a"})],
                   ["antecedent_exception(f0,1,V1,V2) :- timepoint(V1,V2), not holds_at_op(prev,a,V1,V2)."],
                   ["ANTECEDENT_WEAKENING"])

    def test_random_hypotheses(self):
        """Theorem degraded_formula_equivalence."""
        r = random.Random(2)
        for _ in range(N):
            f = random_formula(r, kinds=("inv", "res"))
            states = [rnd_state(r) for _ in range(r.randint(1, 4))]
            fb = decoded(spec_of([("f0", f)]).get_formula("f0"))
            hypothesis, on = [], set()
            for _ in range(r.choice([0, 1, 2])):
                on.add("ANTECEDENT_WEAKENING")
                literal = f"{'' if r.random() < .5 else 'not_'}holds_at_op({r.choice(['current', 'prev'])},{r.choice(ATOMS)},V1,V2)"
                hypothesis.append(f"antecedent_exception(f0,{r.randint(1, len(fb.ant))},V1,V2) :- timepoint(V1,V2), not {literal}.")
            kind = r.choice(["cw", "ev", None])
            if kind == "cw":
                on.add("CONSEQUENT_WEAKENING")
                a, s = r.choice(ATOMS), r.random() < .5
                hypothesis.append(f"consequent_exception(f0,V1,V2) :- timepoint_of_op(current,V1,V1,V2), {'' if s else 'not_'}holds_at({a},V1,V2).")
            elif kind == "ev" and fb.kind == "inv":
                on.add("INVARIANT_TO_RESPONSE_WEAKENING")
                hypothesis.append("ev_temp_op(f0).")
            if hypothesis:
                self.check(f, states, hypothesis, on)


class TestLassos(unittest.TestCase):
    @staticmethod
    def counter_trace(r, u, v):
        """A raw path: the two transitions into a state differ, and state ids need not increase."""
        points = u + v
        last = len(points) - 1
        pool = r.sample(range(12), len(points))
        ids = pool[:last] + [pool[len(u) - 1]]
        path = "ini_" + "_".join(f"S{i}" for i in ids)
        return CounterTrace("\n".join(trace_lines(points, path)), path, "ctr")

    def test_counter_traces_keep_their_meaning(self):
        r = random.Random(3)
        for _ in range(N):
            f = random_formula(r, kinds=("inv", "res"))
            u = [rnd_state(r) for _ in range(r.randint(1, 2))]
            v = [rnd_state(r) for _ in range(r.randint(1, 3))]
            asp = self.counter_trace(r, u, v).get_asp_form()
            spec = spec_of([("f0", f)])
            model = solve(program(spec, asp))
            self.assertEqual(Lasso(u, v).satisfies(decoded(spec.get_formula("f0"))), "entailed(ctr)" in model, (u, v, formula_str(f)))

    def test_eventually_keeps_a_conjunction_at_one_time_point(self):
        """EV on the whole conjunction: its parts used to be witnessed independently."""
        r = random.Random(4)
        for _ in range(N):
            f = random_formula(r, kinds=("inv",))
            u = [rnd_state(r) for _ in range(r.randint(1, 2))]
            v = [rnd_state(r) for _ in range(r.randint(1, 3))]
            asp = self.counter_trace(r, u, v).get_asp_form()
            spec = spec_of([("f0", f)])
            adapted = copy.deepcopy(spec).integrate_multiple([Adaptation.from_str("ev_temp_op(f0)")])
            model = solve(program(spec, asp, ["f0"], Flags("INVARIANT_TO_RESPONSE_WEAKENING"), ["ev_temp_op(f0)."]))
            self.assertEqual(Lasso(u, v).satisfies(decoded(adapted.get_formula("f0"))), "entailed(ctr)" in model, (u, v, formula_str(f)))
