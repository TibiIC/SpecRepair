import unittest

from spec_repair.components.learners.optimising_final_spec_learner import filter_useful_adaptations
from spec_repair.model.adaptation_learned import Adaptation


def ant(literal):
    return [Adaptation("antecedent_exception", "a1", 1, [("current", literal)])]


def con(literal):
    return [Adaptation("consequent_exception", "a1", None, [("current", literal)])]


def ev():
    return [Adaptation("ev_temp_op", "a1", None, [])]


class TestHypothesisSelection(unittest.TestCase):
    """Section 5.2: the length of a hypothesis is only compared within one operator."""

    def test_a_shorter_antecedent_exception_does_not_remove_the_consequent_ones(self):
        top = filter_useful_adaptations([
            (2, ant("p=true")), (3, ant("q=true")),
            (3, con("p=true")), (3, con("q=false")), (4, con("r=true")),
        ])
        self.assertEqual(top, [ant("p=true"), con("p=true"), con("q=false")])

    def test_each_operator_keeps_all_its_ties(self):
        top = filter_useful_adaptations([
            (2, ant("p=true")), (2, ant("q=true")), (5, con("p=true")), (1, ev()),
        ])
        self.assertEqual(top, [ant("p=true"), ant("q=true"), con("p=true"), ev()])

    def test_one_uniform_score_keeps_everything(self):
        # FastLAS reports every solution at one score.
        found = [(0, ant("p=true")), (0, con("p=true")), (0, con("q=true")), (0, ev())]
        self.assertEqual(filter_useful_adaptations(found), [a for _, a in found])

    def test_nothing_learned(self):
        self.assertEqual(filter_useful_adaptations([]), [])


if __name__ == "__main__":
    unittest.main()
