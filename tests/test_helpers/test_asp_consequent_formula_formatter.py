import pytest

pytestmark = pytest.mark.skip(reason="pins the text of the rules before the thesis encoding; tag pre-thesis-encoding-2026-11-01 keeps them, and tests/test_helpers/test_thesis_encoding.py covers the meaning")

import unittest

from spec_repair.helpers.formatters.asp_exception_formatter import ASPExceptionFormatter

from py_ltl.formula import AtomicProposition, Not, And, Or, Next, Globally, Eventually, Implies, Prev, Top, \
    Bottom

class TestASPFormatter(unittest.TestCase):
    def setUp(self):
        self.formatter = ASPExceptionFormatter(is_consequent_exception=True)

    def test_atomic_proposition_true(self):
        f = AtomicProposition("x", True)
        self.assertEqual(f.format(self.formatter),
 """\
antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,0,0,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\tconsequent_exception({name},0,S).\
""")

    def test_atomic_proposition_false(self):
        f = AtomicProposition("y", False)
        self.assertEqual(f.format(self.formatter),
 """\
antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,0,0,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tnot_holds_at(y,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\tconsequent_exception({name},0,S).\
""")

    def test_atomic_proposition_with_value(self):
        f = AtomicProposition("z", 5)
        with self.assertRaises(ValueError):
            self.formatter.format(f)

    def test_true_false_constants(self):
        with self.assertRaises(ValueError):
            self.formatter.format(Top())
        with self.assertRaises(ValueError):
            self.formatter.format(Bottom())

    def test_not(self):
        f = Not(AtomicProposition("x", True))
        self.assertEqual(self.formatter.format(f),
"""\
antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,0,0,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tnot_holds_at(x,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\tconsequent_exception({name},0,S).\
""")

        g = Not(AtomicProposition("x", False))
        self.assertEqual(self.formatter.format(g),
"""\
antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,0,0,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\tconsequent_exception({name},0,S).\
""")

    def test_not_op(self):
        f = Not(Prev(AtomicProposition("x", True)))
        self.assertEqual(f.format(self.formatter),
 """\
antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(not_prev,{name},0,0,0,S).

root_consequent_holds(not_prev,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\tnot prev_timepoint_exists(T1,S).

root_consequent_holds(not_prev,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttimepoint_of_op(prev,T1,T2,S),
\tnot_holds_at(x,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\tconsequent_exception({name},0,S).\
""")

    def test_and(self):
        a = AtomicProposition("a", True)
        b = AtomicProposition("b", True)
        self.assertEqual(self.formatter.format(And(a, b)), """\
antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,0,0,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S),
\tholds_at(b,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\tconsequent_exception({name},0,S).\
""")

    def test_and_ops(self):
        a = AtomicProposition("a", True)
        b = AtomicProposition("b", True)
        self.assertEqual(self.formatter.format(And(Prev(a), Next(b))),
                     """\
antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(prev,{name},0,0,0,S),
\troot_consequent_holds(next,{name},0,1,0,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S).

root_consequent_holds(OP,{name},0,1,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(b,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\tconsequent_exception({name},0,S).\
""")

    def test_nested_and(self):
        a = AtomicProposition("a", True)
        b = AtomicProposition("b", True)
        c = AtomicProposition("c", True)
        self.assertEqual(self.formatter.format(And(And(a, b), c)),
                     """\
antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,0,0,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S),
\tholds_at(b,T2,S),
\tholds_at(c,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\tconsequent_exception({name},0,S).\
""")

    def test_or(self):
        a = AtomicProposition("a", True)
        b = AtomicProposition("b", True)
        self.assertEqual(self.formatter.format(Or(a, b)),
                     """\
antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,0,0,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,1,0,S).

root_consequent_holds(OP,{name},0,1,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(b,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\tconsequent_exception({name},0,S).\
""")

    def test_or_3(self):
        a = AtomicProposition("a", True)
        b = AtomicProposition("b", True)
        c = AtomicProposition("c", True)
        self.assertEqual(self.formatter.format(Or(Or(a, b), c)),
                     """\
antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,0,0,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,1,0,S).

root_consequent_holds(OP,{name},0,1,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(b,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,2,0,S).

root_consequent_holds(OP,{name},0,2,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(c,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\tconsequent_exception({name},0,S).\
""")


    def test_dnf(self):
        a = AtomicProposition("a", True)
        b = AtomicProposition("b", True)
        c = AtomicProposition("c", True)
        d = AtomicProposition("d", True)
        e = AtomicProposition("e", True)
        f = AtomicProposition("f", True)
        g = AtomicProposition("g", True)
        h = AtomicProposition("h", True)
        i = AtomicProposition("i", True)
        self.assertEqual(self.formatter.format(Or(Or(And(And(a, b), c), And(And(d, e), f)), And(And(g, h), i))),
                     """\
antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,0,0,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S),
\tholds_at(b,T2,S),
\tholds_at(c,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,1,0,S).

root_consequent_holds(OP,{name},0,1,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(d,T2,S),
\tholds_at(e,T2,S),
\tholds_at(f,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,2,0,S).

root_consequent_holds(OP,{name},0,2,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(g,T2,S),
\tholds_at(h,T2,S),
\tholds_at(i,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\tconsequent_exception({name},0,S).\
""")


    def test_dnf_ops(self):
        a = Prev(AtomicProposition("a", True))
        b = AtomicProposition("b", True)
        c = Next(AtomicProposition("c", True))
        d = Prev(AtomicProposition("d", True))
        e = AtomicProposition("e", True)
        f = Next(AtomicProposition("f", True))
        g = Prev(AtomicProposition("g", True))
        h = AtomicProposition("h", True)
        i = Next(AtomicProposition("i", True))
        self.assertEqual(self.formatter.format(Or(Or(And(And(a, b), c), And(And(d, e), f)), And(And(g, h), i))),
                     """\
antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(prev,{name},0,0,0,S),
\troot_consequent_holds(current,{name},0,1,0,S),
\troot_consequent_holds(next,{name},0,2,0,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S).

root_consequent_holds(OP,{name},0,1,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(b,T2,S).

root_consequent_holds(OP,{name},0,2,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(c,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(prev,{name},0,3,0,S),
\troot_consequent_holds(current,{name},0,4,0,S),
\troot_consequent_holds(next,{name},0,5,0,S).

root_consequent_holds(OP,{name},0,3,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(d,T2,S).

root_consequent_holds(OP,{name},0,4,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(e,T2,S).

root_consequent_holds(OP,{name},0,5,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(f,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(prev,{name},0,6,0,S),
\troot_consequent_holds(current,{name},0,7,0,S),
\troot_consequent_holds(next,{name},0,8,0,S).

root_consequent_holds(OP,{name},0,6,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(g,T2,S).

root_consequent_holds(OP,{name},0,7,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(h,T2,S).

root_consequent_holds(OP,{name},0,8,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(i,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\tconsequent_exception({name},0,S).\
""")


    def test_atomic_proposition_true_antecedent(self):
        a = AtomicProposition("a", True)
        x = AtomicProposition("x", True)
        self.assertEqual(Implies(a, x).format(self.formatter),
 """\
antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_antecedent_holds(current,{name},0,0,S).

root_antecedent_holds(OP,{name},0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,0,0,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\tconsequent_exception({name},0,S).\
""")


    def test_atomic_proposition_false_antecedent(self):
        a = AtomicProposition("a", False)
        x = AtomicProposition("x", True)
        self.assertEqual(Implies(a, x).format(self.formatter),
 """\
antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_antecedent_holds(current,{name},0,0,S).

root_antecedent_holds(OP,{name},0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tnot_holds_at(a,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,0,0,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\tconsequent_exception({name},0,S).\
""")


    def test_not_antecedent(self):
        a = Not(AtomicProposition("a", True))
        x = AtomicProposition("x", True)
        self.assertEqual(self.formatter.format(Implies(a, x)),
 """\
antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_antecedent_holds(current,{name},0,0,S).

root_antecedent_holds(OP,{name},0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tnot_holds_at(a,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,0,0,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\tconsequent_exception({name},0,S).\
""")


        b = Not(AtomicProposition("b", False))
        self.assertEqual(self.formatter.format(Implies(b, x)),
 """\
antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_antecedent_holds(current,{name},0,0,S).

root_antecedent_holds(OP,{name},0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(b,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,0,0,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\tconsequent_exception({name},0,S).\
""")


    def test_and_antecedent(self):
        a = AtomicProposition("a", True)
        b = AtomicProposition("b", True)
        x = AtomicProposition("x", True)
        self.assertEqual(self.formatter.format(Implies(And(a, b),x)), """\
antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_antecedent_holds(current,{name},0,0,S).

root_antecedent_holds(OP,{name},0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S),
\tholds_at(b,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,0,0,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\tconsequent_exception({name},0,S).\
""")


    def test_and_ops_antecedent(self):
        a = Prev(AtomicProposition("a", True))
        b = Next(AtomicProposition("b", True))
        x = AtomicProposition("x", True)
        self.assertEqual(self.formatter.format(Implies(And(a, b),x)),
                         """\
antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_antecedent_holds(prev,{name},0,0,S),
\troot_antecedent_holds(next,{name},1,0,S).

root_antecedent_holds(OP,{name},0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S).

root_antecedent_holds(OP,{name},1,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(b,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,0,0,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\tconsequent_exception({name},0,S).\
""")


    def test_nested_and_antecedent(self):
        a = AtomicProposition("a", True)
        b = AtomicProposition("b", True)
        c = AtomicProposition("c", True)
        x = AtomicProposition("x", True)
        self.assertEqual(self.formatter.format(Implies(And(And(a, b), c), x)),
                         """\
antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_antecedent_holds(current,{name},0,0,S).

root_antecedent_holds(OP,{name},0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S),
\tholds_at(b,T2,S),
\tholds_at(c,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,0,0,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\tconsequent_exception({name},0,S).\
""")


    def test_or_antecedent(self):
        a = AtomicProposition("a", True)
        b = AtomicProposition("b", True)
        x = AtomicProposition("x", True)
        self.assertEqual(self.formatter.format(Implies(Or(a, b), x)),
                         """\
antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_antecedent_holds(current,{name},0,0,S).

root_antecedent_holds(OP,{name},0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S).

antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_antecedent_holds(current,{name},1,0,S).

root_antecedent_holds(OP,{name},1,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(b,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,0,0,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\tconsequent_exception({name},0,S).\
""")


    def test_or_3_antecedent(self):
        a = AtomicProposition("a", True)
        b = AtomicProposition("b", True)
        c = AtomicProposition("c", True)
        x = AtomicProposition("x", True)
        self.assertEqual(self.formatter.format(Implies(Or(Or(a, b), c), x)),
                         """\
antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_antecedent_holds(current,{name},0,0,S).

root_antecedent_holds(OP,{name},0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S).

antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_antecedent_holds(current,{name},1,0,S).

root_antecedent_holds(OP,{name},1,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(b,T2,S).

antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_antecedent_holds(current,{name},2,0,S).

root_antecedent_holds(OP,{name},2,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(c,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,0,0,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\tconsequent_exception({name},0,S).\
""")


    def test_dnf_antecedent(self):
        a = AtomicProposition("a", True)
        b = AtomicProposition("b", True)
        c = AtomicProposition("c", True)
        d = AtomicProposition("d", True)
        e = AtomicProposition("e", True)
        f = AtomicProposition("f", True)
        g = AtomicProposition("g", True)
        h = AtomicProposition("h", True)
        i = AtomicProposition("i", True)
        x = AtomicProposition("x", True)
        self.assertEqual(self.formatter.format(Implies(Or(Or(And(And(a, b), c), And(And(d, e), f)), And(And(g, h), i)),x)),
                         """\
antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_antecedent_holds(current,{name},0,0,S).

root_antecedent_holds(OP,{name},0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S),
\tholds_at(b,T2,S),
\tholds_at(c,T2,S).

antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_antecedent_holds(current,{name},1,0,S).

root_antecedent_holds(OP,{name},1,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(d,T2,S),
\tholds_at(e,T2,S),
\tholds_at(f,T2,S).

antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_antecedent_holds(current,{name},2,0,S).

root_antecedent_holds(OP,{name},2,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(g,T2,S),
\tholds_at(h,T2,S),
\tholds_at(i,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,0,0,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\tconsequent_exception({name},0,S).\
""")


    def test_dnf_ops_antecedent(self):
        a = Prev(AtomicProposition("a", True))
        b = AtomicProposition("b", True)
        c = Next(AtomicProposition("c", True))
        d = Prev(AtomicProposition("d", True))
        e = AtomicProposition("e", True)
        f = Next(AtomicProposition("f", True))
        g = Prev(AtomicProposition("g", True))
        h = AtomicProposition("h", True)
        i = Next(AtomicProposition("i", True))
        x = AtomicProposition("x", True)
        self.assertEqual(self.formatter.format(Implies(Or(Or(And(And(a, b), c), And(And(d, e), f)), And(And(g, h), i)),x)),
                         """\
antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_antecedent_holds(prev,{name},0,0,S),
\troot_antecedent_holds(current,{name},1,0,S),
\troot_antecedent_holds(next,{name},2,0,S).

root_antecedent_holds(OP,{name},0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S).

root_antecedent_holds(OP,{name},1,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(b,T2,S).

root_antecedent_holds(OP,{name},2,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(c,T2,S).

antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_antecedent_holds(prev,{name},3,0,S),
\troot_antecedent_holds(current,{name},4,0,S),
\troot_antecedent_holds(next,{name},5,0,S).

root_antecedent_holds(OP,{name},3,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(d,T2,S).

root_antecedent_holds(OP,{name},4,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(e,T2,S).

root_antecedent_holds(OP,{name},5,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(f,T2,S).

antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_antecedent_holds(prev,{name},6,0,S),
\troot_antecedent_holds(current,{name},7,0,S),
\troot_antecedent_holds(next,{name},8,0,S).

root_antecedent_holds(OP,{name},6,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(g,T2,S).

root_antecedent_holds(OP,{name},7,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(h,T2,S).

root_antecedent_holds(OP,{name},8,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(i,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,0,0,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\tconsequent_exception({name},0,S).\
""")


    def test_always_atomic_proposition_true(self):
        f = AtomicProposition("x", True)
        self.assertEqual(Globally(f).format(self.formatter),
        """\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,{name},0,0,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\tconsequent_exception({name},T,S).\
""")


    def test_always_atomic_proposition_false(self):
        f = AtomicProposition("y", False)
        self.assertEqual(Globally(f).format(self.formatter),
"""\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,{name},0,0,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tnot_holds_at(y,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\tconsequent_exception({name},T,S).\
""")


    def test_always_not(self):
        f = Not(AtomicProposition("x", True))
        self.assertEqual(self.formatter.format(Globally(f)),
"""\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,{name},0,0,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tnot_holds_at(x,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\tconsequent_exception({name},T,S).\
""")


        g = Not(AtomicProposition("x", False))
        self.assertEqual(self.formatter.format(Globally(g)),
    """\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,{name},0,0,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\tconsequent_exception({name},T,S).\
""")


    def test_always_and(self):
        a = AtomicProposition("a", True)
        b = AtomicProposition("b", True)
        self.assertEqual(self.formatter.format(Globally(And(a, b))), """\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,{name},0,0,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S),
\tholds_at(b,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\tconsequent_exception({name},T,S).\
""")


    def test_always_and_ops(self):
        a = AtomicProposition("a", True)
        b = AtomicProposition("b", True)
        self.assertEqual(self.formatter.format(Globally(And(Prev(a), Next(b)))),
                         """\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(prev,{name},0,0,T,S),
\troot_consequent_holds(next,{name},0,1,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S).

root_consequent_holds(OP,{name},0,1,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(b,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\tconsequent_exception({name},T,S).\
""")


    def test_always_nested_and(self):
        a = AtomicProposition("a", True)
        b = AtomicProposition("b", True)
        c = AtomicProposition("c", True)
        self.assertEqual(self.formatter.format(Globally(And(And(a, b), c))),
                         """\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,{name},0,0,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S),
\tholds_at(b,T2,S),
\tholds_at(c,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\tconsequent_exception({name},T,S).\
""")



    def test_always_or(self):
        a = AtomicProposition("a", True)
        b = AtomicProposition("b", True)
        self.assertEqual(self.formatter.format(Globally(Or(a, b))),
                         """\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,{name},0,0,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,{name},0,1,T,S).

root_consequent_holds(OP,{name},0,1,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(b,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\tconsequent_exception({name},T,S).\
""")


    def test_always_or_3(self):
        a = AtomicProposition("a", True)
        b = AtomicProposition("b", True)
        c = AtomicProposition("c", True)
        self.assertEqual(self.formatter.format(Globally(Or(Or(a, b), c))),
                         """\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,{name},0,0,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,{name},0,1,T,S).

root_consequent_holds(OP,{name},0,1,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(b,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,{name},0,2,T,S).

root_consequent_holds(OP,{name},0,2,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(c,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\tconsequent_exception({name},T,S).\
""")


    def test_always_dnf(self):
        a = AtomicProposition("a", True)
        b = AtomicProposition("b", True)
        c = AtomicProposition("c", True)
        d = AtomicProposition("d", True)
        e = AtomicProposition("e", True)
        f = AtomicProposition("f", True)
        g = AtomicProposition("g", True)
        h = AtomicProposition("h", True)
        i = AtomicProposition("i", True)
        self.assertEqual(self.formatter.format(Globally(Or(Or(And(And(a, b), c), And(And(d, e), f)), And(And(g, h), i)))),
                         """\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,{name},0,0,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S),
\tholds_at(b,T2,S),
\tholds_at(c,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,{name},0,1,T,S).

root_consequent_holds(OP,{name},0,1,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(d,T2,S),
\tholds_at(e,T2,S),
\tholds_at(f,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,{name},0,2,T,S).

root_consequent_holds(OP,{name},0,2,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(g,T2,S),
\tholds_at(h,T2,S),
\tholds_at(i,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\tconsequent_exception({name},T,S).\
""")


    def test_always_dnf_ops(self):
        a = Prev(AtomicProposition("a", True))
        b = AtomicProposition("b", True)
        c = Next(AtomicProposition("c", True))
        d = Prev(AtomicProposition("d", True))
        e = AtomicProposition("e", True)
        f = Next(AtomicProposition("f", True))
        g = Prev(AtomicProposition("g", True))
        h = AtomicProposition("h", True)
        i = Next(AtomicProposition("i", True))
        self.assertEqual(self.formatter.format(Globally(Or(Or(And(And(a, b), c), And(And(d, e), f)), And(And(g, h), i)))),
                         """\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(prev,{name},0,0,T,S),
\troot_consequent_holds(current,{name},0,1,T,S),
\troot_consequent_holds(next,{name},0,2,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S).

root_consequent_holds(OP,{name},0,1,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(b,T2,S).

root_consequent_holds(OP,{name},0,2,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(c,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(prev,{name},0,3,T,S),
\troot_consequent_holds(current,{name},0,4,T,S),
\troot_consequent_holds(next,{name},0,5,T,S).

root_consequent_holds(OP,{name},0,3,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(d,T2,S).

root_consequent_holds(OP,{name},0,4,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(e,T2,S).

root_consequent_holds(OP,{name},0,5,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(f,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(prev,{name},0,6,T,S),
\troot_consequent_holds(current,{name},0,7,T,S),
\troot_consequent_holds(next,{name},0,8,T,S).

root_consequent_holds(OP,{name},0,6,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(g,T2,S).

root_consequent_holds(OP,{name},0,7,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(h,T2,S).

root_consequent_holds(OP,{name},0,8,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(i,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\tconsequent_exception({name},T,S).\
""")


    def test_always_eventually_dnf(self):
        a = AtomicProposition("a", True)
        b = AtomicProposition("b", True)
        c = AtomicProposition("c", True)
        d = AtomicProposition("d", True)
        e = AtomicProposition("e", True)
        f = AtomicProposition("f", True)
        g = AtomicProposition("g", True)
        h = AtomicProposition("h", True)
        i = AtomicProposition("i", True)
        self.assertEqual(
            self.formatter.format(Globally(Eventually(Or(Or(And(And(a, b), c), And(And(d, e), f)), And(And(g, h), i))))),
            """\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(eventually,{name},0,0,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\troot_consequent_holds(current,{name},1,0,T2,S).

root_consequent_holds(OP,{name},1,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S),
\tholds_at(b,T2,S),
\tholds_at(c,T2,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\troot_consequent_holds(current,{name},1,1,T2,S).

root_consequent_holds(OP,{name},1,1,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(d,T2,S),
\tholds_at(e,T2,S),
\tholds_at(f,T2,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\troot_consequent_holds(current,{name},1,2,T2,S).

root_consequent_holds(OP,{name},1,2,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(g,T2,S),
\tholds_at(h,T2,S),
\tholds_at(i,T2,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tconsequent_exception({name},T2,S).\
""")

    def test_always_eventually_ops_dnf(self):
        a = Prev(AtomicProposition("a", True))
        b = AtomicProposition("b", True)
        c = Next(AtomicProposition("c", True))
        d = Prev(AtomicProposition("d", True))
        e = AtomicProposition("e", True)
        f = Next(AtomicProposition("f", True))
        g = Prev(AtomicProposition("g", True))
        h = AtomicProposition("h", True)
        i = Next(AtomicProposition("i", True))
        self.assertEqual(
            self.formatter.format(
                Globally(Eventually(Or(Or(And(And(a, b), c), And(And(d, e), f)), And(And(g, h), i))))),
            """\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(eventually,{name},0,0,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\troot_consequent_holds(prev,{name},1,0,T2,S),
\troot_consequent_holds(current,{name},1,1,T2,S),
\troot_consequent_holds(next,{name},1,2,T2,S).

root_consequent_holds(OP,{name},1,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S).

root_consequent_holds(OP,{name},1,1,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(b,T2,S).

root_consequent_holds(OP,{name},1,2,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(c,T2,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\troot_consequent_holds(prev,{name},1,3,T2,S),
\troot_consequent_holds(current,{name},1,4,T2,S),
\troot_consequent_holds(next,{name},1,5,T2,S).

root_consequent_holds(OP,{name},1,3,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(d,T2,S).

root_consequent_holds(OP,{name},1,4,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(e,T2,S).

root_consequent_holds(OP,{name},1,5,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(f,T2,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\troot_consequent_holds(prev,{name},1,6,T2,S),
\troot_consequent_holds(current,{name},1,7,T2,S),
\troot_consequent_holds(next,{name},1,8,T2,S).

root_consequent_holds(OP,{name},1,6,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(g,T2,S).

root_consequent_holds(OP,{name},1,7,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(h,T2,S).

root_consequent_holds(OP,{name},1,8,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(i,T2,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tconsequent_exception({name},T2,S).\
""")

    def test_always_atomic_proposition_true_antecedent(self):
        a = AtomicProposition("a", True)
        x = AtomicProposition("x", True)
        self.assertEqual(Globally(Implies(a, x)).format(self.formatter),
"""\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_antecedent_holds(current,{name},0,T,S).

root_antecedent_holds(OP,{name},0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,{name},0,0,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\tconsequent_exception({name},T,S).\
""")


    def test_always_atomic_proposition_false_antecedent(self):
        a = AtomicProposition("a", False)
        x = AtomicProposition("x", True)
        self.assertEqual(Globally(Implies(a, x)).format(self.formatter),
"""\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_antecedent_holds(current,{name},0,T,S).

root_antecedent_holds(OP,{name},0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tnot_holds_at(a,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,{name},0,0,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\tconsequent_exception({name},T,S).\
""")


    def test_always_not_antecedent(self):
        a = Not(AtomicProposition("a", True))
        x = AtomicProposition("x", True)
        self.assertEqual(self.formatter.format(Globally(Implies(a, x))),
"""\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_antecedent_holds(current,{name},0,T,S).

root_antecedent_holds(OP,{name},0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tnot_holds_at(a,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,{name},0,0,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\tconsequent_exception({name},T,S).\
""")


        b = Not(AtomicProposition("b", False))
        self.assertEqual(self.formatter.format(Globally(Implies(b, x))),
"""\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_antecedent_holds(current,{name},0,T,S).

root_antecedent_holds(OP,{name},0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(b,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,{name},0,0,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\tconsequent_exception({name},T,S).\
""")


    def test_always_and_antecedent(self):
        a = AtomicProposition("a", True)
        b = AtomicProposition("b", True)
        x = AtomicProposition("x", True)
        self.assertEqual(self.formatter.format(Globally(Implies(And(a, b), x))), """\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_antecedent_holds(current,{name},0,T,S).

root_antecedent_holds(OP,{name},0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S),
\tholds_at(b,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,{name},0,0,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\tconsequent_exception({name},T,S).\
""")


    def test_always_and_ops_antecedent(self):
        a = Prev(AtomicProposition("a", True))
        b = Next(AtomicProposition("b", True))
        x = AtomicProposition("x", True)
        self.assertEqual(self.formatter.format(Globally(Implies(And(a, b), x))),
                         """\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_antecedent_holds(prev,{name},0,T,S),
\troot_antecedent_holds(next,{name},1,T,S).

root_antecedent_holds(OP,{name},0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S).

root_antecedent_holds(OP,{name},1,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(b,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,{name},0,0,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\tconsequent_exception({name},T,S).\
""")


    def test_always_nested_and_antecedent(self):
        a = AtomicProposition("a", True)
        b = AtomicProposition("b", True)
        c = AtomicProposition("c", True)
        x = AtomicProposition("x", True)
        self.assertEqual(self.formatter.format(Globally(Implies(And(And(a, b), c), x))),
                         """\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_antecedent_holds(current,{name},0,T,S).

root_antecedent_holds(OP,{name},0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S),
\tholds_at(b,T2,S),
\tholds_at(c,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,{name},0,0,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\tconsequent_exception({name},T,S).\
""")


    def test_always_or_antecedent(self):
        a = AtomicProposition("a", True)
        b = AtomicProposition("b", True)
        x = AtomicProposition("x", True)
        self.assertEqual(self.formatter.format(Globally(Implies(Or(a, b), x))),
                         """\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_antecedent_holds(current,{name},0,T,S).

root_antecedent_holds(OP,{name},0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S).

antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_antecedent_holds(current,{name},1,T,S).

root_antecedent_holds(OP,{name},1,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(b,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,{name},0,0,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\tconsequent_exception({name},T,S).\
""")


    def test_always_or_3_antecedent(self):
        a = AtomicProposition("a", True)
        b = AtomicProposition("b", True)
        c = AtomicProposition("c", True)
        x = AtomicProposition("x", True)
        self.assertEqual(self.formatter.format(Globally(Implies(Or(Or(a, b), c), x))),
                         """\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_antecedent_holds(current,{name},0,T,S).

root_antecedent_holds(OP,{name},0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S).

antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_antecedent_holds(current,{name},1,T,S).

root_antecedent_holds(OP,{name},1,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(b,T2,S).

antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_antecedent_holds(current,{name},2,T,S).

root_antecedent_holds(OP,{name},2,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(c,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,{name},0,0,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\tconsequent_exception({name},T,S).\
""")


    def test_always_dnf_antecedent(self):
        a = AtomicProposition("a", True)
        b = AtomicProposition("b", True)
        c = AtomicProposition("c", True)
        d = AtomicProposition("d", True)
        e = AtomicProposition("e", True)
        f = AtomicProposition("f", True)
        g = AtomicProposition("g", True)
        h = AtomicProposition("h", True)
        i = AtomicProposition("i", True)
        x = AtomicProposition("x", True)
        self.assertEqual(
            self.formatter.format(Globally(Implies(Or(Or(And(And(a, b), c), And(And(d, e), f)), And(And(g, h), i)), x))),
            """\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_antecedent_holds(current,{name},0,T,S).

root_antecedent_holds(OP,{name},0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S),
\tholds_at(b,T2,S),
\tholds_at(c,T2,S).

antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_antecedent_holds(current,{name},1,T,S).

root_antecedent_holds(OP,{name},1,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(d,T2,S),
\tholds_at(e,T2,S),
\tholds_at(f,T2,S).

antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_antecedent_holds(current,{name},2,T,S).

root_antecedent_holds(OP,{name},2,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(g,T2,S),
\tholds_at(h,T2,S),
\tholds_at(i,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,{name},0,0,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\tconsequent_exception({name},T,S).\
""")


    def test_always_dnf_ops_antecedent(self):
        a = Prev(AtomicProposition("a", True))
        b = AtomicProposition("b", True)
        c = Next(AtomicProposition("c", True))
        d = Prev(AtomicProposition("d", True))
        e = AtomicProposition("e", True)
        f = Next(AtomicProposition("f", True))
        g = Prev(AtomicProposition("g", True))
        h = AtomicProposition("h", True)
        i = Next(AtomicProposition("i", True))
        x = AtomicProposition("x", True)
        self.assertEqual(
            self.formatter.format(Globally(Implies(Or(Or(And(And(a, b), c), And(And(d, e), f)), And(And(g, h), i)), x))),
            """\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_antecedent_holds(prev,{name},0,T,S),
\troot_antecedent_holds(current,{name},1,T,S),
\troot_antecedent_holds(next,{name},2,T,S).

root_antecedent_holds(OP,{name},0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S).

root_antecedent_holds(OP,{name},1,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(b,T2,S).

root_antecedent_holds(OP,{name},2,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(c,T2,S).

antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_antecedent_holds(prev,{name},3,T,S),
\troot_antecedent_holds(current,{name},4,T,S),
\troot_antecedent_holds(next,{name},5,T,S).

root_antecedent_holds(OP,{name},3,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(d,T2,S).

root_antecedent_holds(OP,{name},4,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(e,T2,S).

root_antecedent_holds(OP,{name},5,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(f,T2,S).

antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_antecedent_holds(prev,{name},6,T,S),
\troot_antecedent_holds(current,{name},7,T,S),
\troot_antecedent_holds(next,{name},8,T,S).

root_antecedent_holds(OP,{name},6,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(g,T2,S).

root_antecedent_holds(OP,{name},7,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(h,T2,S).

root_antecedent_holds(OP,{name},8,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\tnot weak_timepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(i,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(current,{name},0,0,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\tconsequent_exception({name},T,S).\
""")


    def test_eventually(self):
        a = AtomicProposition("a", True)

        self.assertEqual(self.formatter.format(Globally(Eventually(a))),
                         """\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(eventually,{name},0,0,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\troot_consequent_holds(current,{name},1,0,T2,S).

root_consequent_holds(OP,{name},1,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(a,T2,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tconsequent_exception({name},T2,S).\
""")


    def test_response_edge_case(self):
        x = AtomicProposition("x", True)

        self.assertEqual(self.formatter.format(Globally(Implies(Top(),Eventually(x)))),
                         """\
antecedent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S).

consequent_holds({name},T,S):-
\ttrace(S),
\ttimepoint(T,S),
\tnot weak_timepoint(T,S),
\troot_consequent_holds(eventually,{name},0,0,T,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\troot_consequent_holds(current,{name},1,0,T2,S).

root_consequent_holds(OP,{name},1,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tholds_at(x,T2,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tconsequent_exception({name},T2,S).\
""")


    def test_not_conjunction(self):
        h = AtomicProposition("highwater", True)
        m = AtomicProposition("methane", True)

        self.assertEqual(self.formatter.format(And(Not(h), Not(m))),
                         """\
antecedent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\troot_consequent_holds(current,{name},0,0,0,S).

root_consequent_holds(OP,{name},0,0,T1,S):-
\ttrace(S),
\ttimepoint(T1,S),
\ttimepoint(T2,S),
\ttemporal_operator(OP),
\ttimepoint_of_op(OP,T1,T2,S),
\tnot_holds_at(highwater,T2,S),
\tnot_holds_at(methane,T2,S).

consequent_holds({name},0,S):-
\ttrace(S),
\ttimepoint(0,S),
\tnot weak_timepoint(0,S),
\tconsequent_exception({name},0,S).\
""")


    def test_always_eventually_implies(self):
        a = AtomicProposition("a", True)
        b = AtomicProposition("b", True)
        with self.assertRaises(ValueError):
            self.formatter.format(Globally(Eventually(Implies(a, b))))

if __name__ == '__main__':
    unittest.main()