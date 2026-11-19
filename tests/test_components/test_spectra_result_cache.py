import os
import shutil
import tempfile
import unittest

from spec_repair.components.spectra_result_cache import (
    COUNTER_STRATEGY, REALISABILITY, SpectraResultCache)

REALISABLE = "...\nResult: Specification is realizable\n"
UNREALISABLE_CS = "...\nResult: Specification is unrealizable\nCounter strategy: ...\n"
OPTS = ("--jtlv",)


class TestSpectraResultCache(unittest.TestCase):
    def test_a_repeat_is_answered_from_memory(self):
        cache, runs = SpectraResultCache(), []
        compute = lambda: runs.append(1) or REALISABLE
        self.assertEqual(cache.lookup_or_compute(REALISABILITY, "spec", OPTS, compute), (REALISABLE, False))
        self.assertEqual(cache.lookup_or_compute(REALISABILITY, "spec", OPTS, compute), (REALISABLE, True))
        self.assertEqual(len(runs), 1)

    def test_a_counter_strategy_answers_a_later_realisability_query(self):
        cache = SpectraResultCache()
        cache.lookup_or_compute(COUNTER_STRATEGY, "spec", OPTS, lambda: UNREALISABLE_CS)
        self.assertEqual(cache.lookup(REALISABILITY, "spec", OPTS), UNREALISABLE_CS)

    def test_a_realisability_answer_never_stands_in_for_a_counter_strategy(self):
        cache = SpectraResultCache()
        cache.lookup_or_compute(REALISABILITY, "spec", OPTS, lambda: REALISABLE)
        self.assertIsNone(cache.lookup(COUNTER_STRATEGY, "spec", OPTS))

    def test_different_text_or_options_miss(self):
        cache = SpectraResultCache()
        cache.lookup_or_compute(REALISABILITY, "spec", OPTS, lambda: REALISABLE)
        self.assertIsNone(cache.lookup(REALISABILITY, "spec ", OPTS))
        self.assertIsNone(cache.lookup(REALISABILITY, "spec", ("--cudd",)))

    def test_output_with_no_verdict_is_not_kept(self):
        cache = SpectraResultCache()
        cache.lookup_or_compute(REALISABILITY, "spec", OPTS, lambda: "Error: parse error")
        cache.lookup_or_compute(REALISABILITY, "spec", OPTS, lambda: None)
        self.assertEqual(len(cache), 0)

    def test_disabled_always_computes(self):
        cache, runs = SpectraResultCache(enabled=False), []
        for _ in range(2):
            cache.lookup_or_compute(REALISABILITY, "spec", OPTS, lambda: runs.append(1) or REALISABLE)
        self.assertEqual((len(runs), cache.calls, len(cache)), (2, 0, 0))


class TestSpectraResultCacheWithSpectra(unittest.TestCase):
    """The cache in front of the real CLI: same verdicts, one synthesis per text."""

    def setUp(self):
        from spec_repair.config import PROJECT_PATH
        from spec_repair.wrappers import spectra_toolbox
        self.toolbox = spectra_toolbox
        self.toolbox.spectra_result_cache.reset()
        self.dir = tempfile.mkdtemp()
        src = os.path.join(PROJECT_PATH, "input-files/case-studies/spectra/case_study_3/minepump/original.spectra")
        self.realisable = os.path.join(self.dir, "minepump.spectra")
        shutil.copy(src, self.realisable)
        with open(src) as f:
            text = f.read()
        self.unrealisable = os.path.join(self.dir, "minepump_unreal.spectra")
        with open(self.unrealisable, "w") as f:
            f.write(text.replace("G(!highwater|!methane);", "G(true);"))

    def tearDown(self):
        shutil.rmtree(self.dir)
        self.toolbox.spectra_result_cache.reset()

    def test_verdicts_are_unchanged_and_repeats_are_cached(self):
        cache = self.toolbox.spectra_result_cache
        if not cache.enabled:
            self.skipTest("SPEC_REPAIR_SPECTRA_CACHE=0")
        self.assertTrue(self.toolbox.is_realizable(self.realisable))
        self.assertTrue(self.toolbox.is_realizable(self.realisable))
        self.assertEqual(cache.hits, 1)
        cs = self.toolbox.synthesise_extract_counter_strategies(self.unrealisable)
        self.assertIn("Result: Specification is unrealizable", cs)
        self.assertFalse(self.toolbox.is_realizable(self.unrealisable))
        self.assertEqual(cache.hits, 2)
        self.assertEqual(self.toolbox.synthesise_extract_counter_strategies(self.unrealisable), cs)


if __name__ == "__main__":
    unittest.main()
