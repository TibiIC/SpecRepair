import unittest

from spec_repair.diagnosis.prior_work_comparison import compare, expand_response_patterns
from spec_repair.ltl_types import GR1FormulaType


class Spec:
    """A specification as a pair of strengths: larger means stronger."""

    def __init__(self, a, g):
        self.a, self.g = a, g

    def implies(self, other, formula_type):
        return (self.a >= other.a) if formula_type == GR1FormulaType.ASM else (self.g >= other.g)


class TestPriorWorkComparison(unittest.TestCase):
    def test_dominated_when_one_of_ours_is_stronger_on_both_sides(self):
        c = compare(Spec(1, 1), [Spec(2, 1), Spec(0, 3)])
        self.assertEqual((c.verdict, c.count("ours_better"), c.count("incomparable")), ("dominated", 1, 1))

    def test_equivalent_beats_dominated(self):
        self.assertEqual(compare(Spec(1, 1), [Spec(1, 1), Spec(2, 2)]).verdict, "equivalent")

    def test_preferred_when_it_beats_every_one_of_ours(self):
        self.assertEqual(compare(Spec(3, 3), [Spec(1, 2), Spec(2, 1)]).verdict, "preferred")

    def test_incomparable_otherwise(self):
        c = compare(Spec(2, 2), [Spec(3, 1), Spec(1, 1)])
        self.assertEqual((c.verdict, c.count("theirs_better")), ("incomparable", 1))

    def test_no_solutions_of_ours(self):
        self.assertEqual(compare(Spec(1, 1), []).verdict, "no_solutions_of_ours")


class TestExpandResponsePatterns(unittest.TestCase):
    SPEC = ("guarantee -- button1_answered\n"
            "\tpRespondsToS(b1=true ,f1=true | c=true);\n"
            "guarantee -- g\n"
            "\tG(f(a=true) -> b=true);\n"
            "pattern pRespondsToS(s, p) {\n"
            "  var { S0, S1} state;\n"
            "  ini state=S0;\n"
            "  alwEv (state=S0);\n"
            "}\n")

    def test_the_call_becomes_a_response_formula(self):
        self.assertIn("\tG((b1=true) -> F(f1=true | c=true));\n", expand_response_patterns(self.SPEC))

    def test_the_definition_is_dropped_and_the_rest_kept(self):
        out = expand_response_patterns(self.SPEC)
        self.assertNotIn("pattern", out)
        self.assertNotIn("state", out)
        self.assertIn("\tG(f(a=true) -> b=true);\n", out)

    def test_a_spec_without_the_pattern_is_unchanged(self):
        self.assertEqual(expand_response_patterns("guarantee -- g\n\tG(a);\n"), "guarantee -- g\n\tG(a);\n")


if __name__ == "__main__":
    unittest.main()
