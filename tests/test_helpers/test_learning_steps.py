import unittest
from unittest.mock import MagicMock

from spec_repair.components.learners.optimising_final_spec_learner import _step_trace
from spec_repair.components.mitigators.learning_type_spec_mitigator import LearningTypeSpecMitigator
from spec_repair.components.mitigators.mitigation_strategies import complete_counter_traces, \
    finish_here_return_nothing, move_one_to_guarantee_weakening
from spec_repair.components.repair_data import RepairData
from spec_repair.enums import Learning

ASM = Learning.ASSUMPTION_WEAKENING
GAR = Learning.GUARANTEE_WEAKENING
BOTH = {ASM: move_one_to_guarantee_weakening, GAR: complete_counter_traces}


class TestLearningSteps(unittest.TestCase):
    """Algorithm learn_step: what each step of a branch learns from."""

    def test_an_unrealisable_candidate_moves_on_to_a_guarantee_step(self):
        spec, learned = MagicMock(), MagicMock()
        new_spec, new_data = LearningTypeSpecMitigator(BOTH).prepare_learning_task(
            spec, RepairData(["t"], [], ASM), learned, "c1")
        self.assertIs(new_spec, learned)
        self.assertEqual(new_data.learning_type, GAR)
        self.assertEqual(new_data.counter_traces, ["c1"])

    def test_a_guarantee_step_keeps_only_the_latest_counter_plays(self):
        learned = MagicMock()
        new_spec, new_data = LearningTypeSpecMitigator(BOTH).prepare_learning_task(
            MagicMock(), RepairData(["t"], ["c1"], GAR), learned, "c2")
        self.assertIs(new_spec, learned)
        self.assertEqual(new_data.counter_traces, ["c2"])

    def test_with_no_guarantee_side_the_branch_stays_on_assumptions(self):
        spec = MagicMock()
        new_spec, new_data = LearningTypeSpecMitigator({ASM: finish_here_return_nothing}).prepare_learning_task(
            spec, RepairData(["t"], ["c1"], ASM), MagicMock(), "c2")
        self.assertIs(new_spec, spec)
        self.assertEqual(new_data.learning_type, ASM)
        self.assertEqual(new_data.counter_traces, ["c1", "c2"])

    def test_an_assumption_step_learns_from_the_violation_trace(self):
        self.assertEqual(_step_trace(RepairData(["t"], [], ASM)), ["t"])

    def test_a_guarantee_step_leaves_the_violation_trace_out(self):
        self.assertEqual(_step_trace(RepairData(["t"], ["c1"], GAR)), [])

    def test_a_guarantee_step_with_no_counter_play_keeps_the_violation_trace(self):
        self.assertEqual(_step_trace(RepairData(["t"], [], GAR)), ["t"])


if __name__ == "__main__":
    unittest.main()
