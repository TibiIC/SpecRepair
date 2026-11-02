import unittest
from unittest.mock import patch

from spec_repair.exceptions import SolverInvocationError
from spec_repair.wrappers import asp_wrappers


def crash(code=-11):
    return SolverInvocationError("ILASP exited", returncode=code)


class TestIlaspSegfaultRetry(unittest.TestCase):
    def test_a_segfault_runs_ilasp_again(self):
        with patch.object(asp_wrappers, "run_subprocess", side_effect=[crash(), crash(), "answer"]) as run:
            self.assertEqual(asp_wrappers._run_learner(["ILASP", "task.las"]), "answer")
        self.assertEqual(run.call_count, 3)

    def test_gives_up_in_the_end(self):
        with patch.object(asp_wrappers, "run_subprocess", side_effect=crash()) as run:
            with self.assertRaises(SolverInvocationError):
                asp_wrappers._run_learner(["ILASP", "task.las"])
        self.assertEqual(run.call_count, asp_wrappers.ILASP_SEGFAULT_RETRIES + 1)

    def test_other_failures_are_not_retried(self):
        with patch.object(asp_wrappers, "run_subprocess", side_effect=crash(1)) as run:
            with self.assertRaises(SolverInvocationError):
                asp_wrappers._run_learner(["ILASP", "task.las"])
        self.assertEqual(run.call_count, 1)

    def test_fastlas_is_not_retried(self):
        with patch.object(asp_wrappers, "FASTLAS", True), \
                patch.object(asp_wrappers, "run_subprocess", side_effect=crash()) as run:
            with self.assertRaises(SolverInvocationError):
                asp_wrappers._run_learner(["FastLAS", "task.las"])
        self.assertEqual(run.call_count, 1)


if __name__ == "__main__":
    unittest.main()
