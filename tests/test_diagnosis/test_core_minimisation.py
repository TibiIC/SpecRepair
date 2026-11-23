import unittest

from spec_repair.diagnosis.core_minimisation import minimise_core, minimise_cores


def oracle(*minimal_cores):
    """Realisable unless the kept guarantees contain one of `minimal_cores`; counts its calls."""
    calls = []

    def realisable(keep):
        calls.append(set(keep))
        return not any(set(c) <= set(keep) for c in minimal_cores)

    realisable.calls = calls
    return realisable


class TestCoreMinimisation(unittest.TestCase):
    def test_minimal_core_is_kept(self):
        r = minimise_core({"g1", "g2"}, oracle({"g1", "g2"}))
        self.assertEqual(r.core, {"g1", "g2"})
        self.assertEqual(r.removed, set())

    def test_non_minimal_core_is_shrunk(self):
        r = minimise_core({"g1", "g2", "g3", "g4"}, oracle({"g2", "g4"}))
        self.assertEqual(r.core, {"g2", "g4"})
        self.assertEqual(r.removed, {"g1", "g3"})

    def test_one_check_per_guarantee_plus_one(self):
        realisable = oracle({"g2"})
        minimise_core({"g1", "g2", "g3"}, realisable)
        self.assertEqual(len(realisable.calls), 4)

    def test_realisable_set_is_not_a_core(self):
        r = minimise_core({"g1"}, oracle({"g2"}))
        self.assertIsNone(r.core)
        self.assertEqual(r.removed, set())

    def test_shrinks_to_one_of_two_nested_cores(self):
        # Deletion in name order keeps the core that survives last; either is minimal.
        r = minimise_core({"a", "b", "c"}, oracle({"a", "b"}, {"c"}))
        self.assertIn(r.core, ({"a", "b"}, {"c"}))
        realisable = oracle({"a", "b"}, {"c"})
        self.assertFalse(realisable(r.core))
        for g in r.core:
            self.assertTrue(realisable(r.core - {g}))

    def test_cores_deduplicated_and_non_cores_dropped(self):
        minimal, results = minimise_cores([{"g1", "g2"}, {"g1", "g3"}, {"g9"}], oracle({"g1"}))
        self.assertEqual(minimal, [{"g1"}])
        self.assertEqual([r.core for r in results], [{"g1"}, {"g1"}, None])

    def test_summary_line(self):
        import io
        from contextlib import redirect_stdout
        out = io.StringIO()
        with redirect_stdout(out):
            minimise_cores([{"g1", "g2"}, {"g3"}, {"g9"}], oracle({"g1"}, {"g3"}))
        self.assertEqual(out.getvalue().strip(),
                         "COREMIN returned=3 not_unrealisable=1 not_minimal=1 removed=1 sizes=2>1,1>1,1>x")


if __name__ == "__main__":
    unittest.main()
