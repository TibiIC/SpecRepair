"""
MARCO's journal: a search killed part-way and resumed returns exactly the cores
and subsets an uninterrupted search does, and asks the oracle nothing twice.
"""
import os
import tempfile
import unittest
from unittest import TestCase

from spec_repair.diagnosis.all_unrealisable_cores import AllUnrealisableCores
from tests.test_diagnosis.test_all_unrealisable_cores import as_sorted, oracle_from_cores

NAMES = [f"g{i}" for i in range(8)]
CORES = [{"g0", "g1"}, {"g1", "g2", "g3"}, {"g4"}, {"g5", "g6"}, {"g2", "g7"}]


class Killed(Exception):
    pass


def oracle_dying_after(calls, counter):
    """The same oracle, but the process "dies" on call number `calls`."""
    real = oracle_from_cores(CORES)

    def check(subset):
        counter.append(sorted(subset))
        if len(counter) == calls:
            raise Killed()
        return real(subset)

    return check


class TestMarcoJournal(TestCase):
    def setUp(self):
        self.journal = os.path.join(tempfile.mkdtemp(), "marco.jsonl")
        full = AllUnrealisableCores(NAMES, oracle_from_cores(CORES)).enumerate_all()
        self.cores = as_sorted(full.cores)
        self.subsets = as_sorted(full.maximal_realisable_subsets)
        self.total_calls = full.stats.oracle_calls

    def test_journal_does_not_change_an_uninterrupted_search(self):
        run = AllUnrealisableCores(NAMES, oracle_from_cores(CORES),
                                   journal=self.journal).enumerate_all()
        self.assertEqual(self.cores, as_sorted(run.cores))
        self.assertEqual(self.subsets, as_sorted(run.maximal_realisable_subsets))

    def test_resume_after_every_possible_kill_point(self):
        for kill_at in range(1, self.total_calls + 1):
            with self.subTest(kill_at=kill_at):
                if os.path.exists(self.journal):
                    os.remove(self.journal)
                calls = []
                with self.assertRaises(Killed):
                    AllUnrealisableCores(NAMES, oracle_dying_after(kill_at, calls),
                                         journal=self.journal).enumerate_all()
                asked_after = []

                def counting(subset, real=oracle_from_cores(CORES)):
                    asked_after.append(sorted(subset))
                    return real(subset)

                resumed = AllUnrealisableCores(NAMES, counting, journal=self.journal)
                result = resumed.enumerate_all()
                self.assertEqual(self.cores, as_sorted(result.cores))
                self.assertEqual(self.subsets, as_sorted(result.maximal_realisable_subsets))
                # Nothing answered before the kill is asked again.
                answered = [c for c in calls[:-1]]
                self.assertFalse(any(a in answered for a in asked_after))

    def test_a_half_written_last_line_is_tolerated(self):
        AllUnrealisableCores(NAMES, oracle_from_cores(CORES),
                             journal=self.journal).enumerate_all()
        with open(self.journal, "a") as f:
            f.write('{"event": "check", "subs')
        rerun = AllUnrealisableCores(NAMES, oracle_from_cores(CORES),
                                     journal=self.journal).enumerate_all()
        self.assertEqual(self.cores, as_sorted(rerun.cores))
        self.assertEqual(0, rerun.stats.oracle_calls)

    def test_journal_for_other_names_is_refused(self):
        AllUnrealisableCores(NAMES, oracle_from_cores(CORES),
                             journal=self.journal).enumerate_all()
        with self.assertRaises(ValueError):
            AllUnrealisableCores(NAMES[:-1], oracle_from_cores(CORES),
                                 journal=self.journal)


if __name__ == "__main__":
    unittest.main()
