"""
The mode bias admits every temporal operator on either side of a formula
(production rule R6; Definitions translation_of_temporal_literals and
translation_of_the_conjunction_of_an_exception): next in antecedents, prev in
consequents, as well as prev in antecedents and next in consequents.
"""
import unittest

from tests.base_test_case import BaseTestCase
from spec_repair.components.learning_config import (LearningConfig, TEMPORAL_ATOMS, ANTECEDENT_WEAKENING,
                                                    CONSEQUENT_WEAKENING)
from spec_repair.components.new_spec_encoder import NewSpecEncoder
from spec_repair.enums import Learning
from spec_repair.model.spectra_specification import SpectraSpecification

VIOLATIONS = ["""\
assumption(initial_assumption)
assumption(assumption1_1)
assumption(assumption2_1)
guarantee(initial_guarantee)
guarantee(guarantee1_1)
guarantee(guarantee2_1)
violation_holds(assumption2_1,1,trace_name_0)\
"""]


class TestModeBiasTemporalOperators(BaseTestCase):
    minepump_spec_file = '../input-files/examples/Minepump/minepump_strong.spectra'

    def _bias(self, operator, learning_type=Learning.ASSUMPTION_WEAKENING, temporal_atoms=TEMPORAL_ATOMS):
        spec = SpectraSpecification.from_file(self.minepump_spec_file)
        encoder = NewSpecEncoder(LearningConfig(operators=frozenset({operator}),
                                                temporal_atoms=frozenset(temporal_atoms)))
        return encoder._create_mode_bias(spec, VIOLATIONS, learning_type)

    def test_antecedent_admits_all_three_operators(self):
        bias = self._bias(ANTECEDENT_WEAKENING)
        for op in ("current", "prev", "next"):
            self.assertIn(f"#constant(temp_op_a,{op}).", bias)

    def test_consequent_admits_all_three_operators(self):
        bias = self._bias(CONSEQUENT_WEAKENING)
        for op in ("current", "prev", "next"):
            self.assertIn(f"#constant(temp_op_c,{op}).", bias)
        self.assertIn("#modeb(3,timepoint_of_op(", bias)
        self.assertIn(":- body(timepoint_of_op(prev,V1,V2,_)), V1 == V2.", bias)
        self.assertIn(":- body(timepoint_of_op(prev,_,V,_)), not body(holds_at(_,V,_)), "
                      "not body(not_holds_at(_,V,_)).", bias)

    def test_operators_follow_the_flags(self):
        bias = self._bias(ANTECEDENT_WEAKENING, temporal_atoms=())
        self.assertIn("#constant(temp_op_a,current).", bias)
        self.assertNotIn("#constant(temp_op_a,prev).", bias)
        self.assertNotIn("#constant(temp_op_a,next).", bias)
        bias = self._bias(CONSEQUENT_WEAKENING, temporal_atoms=())
        self.assertIn("#modeb(1,timepoint_of_op(", bias)

    def test_assumption_antecedent_bans_next_on_system_variables(self):
        # Spectra rejects next(sys) in an assumption.
        bias = self._bias(ANTECEDENT_WEAKENING)
        self.assertIn(":- body(naf(holds_at_op(next,pump,_,_))).", bias)
        self.assertIn(":- body(naf(not_holds_at_op(next,pump,_,_))).", bias)
        self.assertNotIn("holds_at_op(next,highwater", bias)

    def test_guarantee_antecedent_allows_next_on_system_variables(self):
        bias = self._bias(ANTECEDENT_WEAKENING, learning_type=Learning.GUARANTEE_WEAKENING)
        self.assertIn("#constant(temp_op_a,next).", bias)
        self.assertNotIn("holds_at_op(next,pump", bias)


if __name__ == '__main__':
    unittest.main()
