import unittest

from spec_repair.diagnosis.prior_work_comparison import compare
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


if __name__ == "__main__":
    unittest.main()
