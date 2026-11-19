import unittest

from spec_repair.diagnosis.baseline_validation import check_cores, check_solutions, missing_cores

# Guarantees a, b, c, d. The minimal cores are {a, b} and {c}.
CORES = [{"a", "b"}, {"c"}]


def realisable(keep):
    return not any(core <= set(keep) for core in CORES)


class TestBaselineValidation(unittest.TestCase):
    def test_a_minimal_core_passes_and_a_padded_one_is_named(self):
        ok, padded, not_a_core = check_cores([{"a", "b"}, {"c", "d"}, {"a", "d"}], realisable)
        self.assertTrue(ok.minimal)
        self.assertEqual((padded.unrealisable, padded.redundant, padded.minimal), (True, ["d"], False))
        self.assertFalse(not_a_core.unrealisable)

    def test_missing_cores(self):
        self.assertEqual(missing_cores([{"b", "a"}], CORES), [{"c"}])

    def test_solutions(self):
        good, over_removed, still_unreal = check_solutions(
            "abcd", [{"a", "d"}, {"a"}, {"a", "b", "d"}], realisable)
        self.assertTrue(good.locally_minimal)
        self.assertEqual((over_removed.realisable, over_removed.restorable), (True, ["d"]))
        self.assertFalse(still_unreal.realisable)


if __name__ == "__main__":
    unittest.main()
