import contextlib
import io
import unittest

from spec_repair.util import perf


class TestPerf(unittest.TestCase):
    def setUp(self):
        perf.reset()

    def tearDown(self):
        perf.reset()

    def test_each_call_is_counted_and_printed(self):
        @perf.timed_call("tool")
        def call(x):
            return x * 2

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(call(2), 4)
            call(3)
        self.assertEqual(perf.totals()["tool"]["calls"], 2)
        self.assertEqual(out.getvalue().count("PERF kind=tool "), 2)
        self.assertIn("status=ok", out.getvalue())

    def test_a_raising_call_is_still_counted(self):
        @perf.timed_call("tool")
        def call():
            raise ValueError

        with contextlib.redirect_stdout(io.StringIO()) as out:
            with self.assertRaises(ValueError):
                call()
        self.assertEqual(perf.totals()["tool"]["calls"], 1)
        self.assertIn("status=raised", out.getvalue())

    def test_kind_of_names_the_tool_from_the_arguments(self):
        @perf.timed_call("learner", kind_of=lambda cmd: cmd[0])
        def run(cmd):
            return cmd

        with contextlib.redirect_stdout(io.StringIO()):
            run(["ilasp"])
            run(["fastlas"])
        self.assertEqual(sorted(perf.totals()), ["fastlas", "ilasp"])

    def test_cached_calls_are_counted_apart(self):
        with contextlib.redirect_stdout(io.StringIO()):
            perf.record("realisability", 1.0)
            perf.record("realisability", 0.0, cached=True)
        self.assertEqual(perf.totals()["realisability"], {"calls": 2, "cached": 1, "seconds": 1.0})

    def test_summary_names_every_kind_and_the_memory(self):
        with contextlib.redirect_stdout(io.StringIO()):
            perf.record("clingo", 0.5)
        lines = perf.summary_lines()
        self.assertTrue(lines[0].startswith("PERFSUM kind=clingo calls=1 cached=0 seconds=0.500"))
        self.assertTrue(lines[-1].startswith("PERFMEM self_maxrss_mb="))


    def test_counts_are_summed_and_printed_before_the_memory(self):
        perf.count("ogis_gar_iterations")
        perf.count("ogis_gar_iterations", 2)
        perf.set_count("ogis_prefer_seconds", 1.5)
        lines = perf.summary_lines()
        self.assertIn("PERFCOUNT ogis_gar_iterations=3", lines)
        self.assertIn("PERFCOUNT ogis_prefer_seconds=1.500", lines)
        self.assertTrue(lines[-1].startswith("PERFMEM "))
        self.assertEqual(perf.counts(), {"ogis_gar_iterations": 3, "ogis_prefer_seconds": 1.5})


class TestMemoryProbes(unittest.TestCase):
    def setUp(self):
        self._saved = (list(perf._memory_probes), dict(perf._frozen))
        perf._memory_probes.clear()
        perf._frozen.clear()

    def tearDown(self):
        perf._memory_probes[:] = self._saved[0]
        perf._frozen.clear()
        perf._frozen.update(self._saved[1])

    def test_the_probes_end_the_memory_line(self):
        perf.register_memory_probe(lambda: {"jvm_heap_peak_mb": 12.5, "jvm_old_peak_mb": None})
        self.assertTrue(perf.summary_lines()[-1].endswith(" jvm_heap_peak_mb=12.5 jvm_old_peak_mb=na"))

    def test_frozen_figures_outlive_their_source(self):
        alive = [True]
        perf.register_memory_probe(lambda: {"jvm_heap_peak_mb": 7.0} if alive[0] else {})
        perf.freeze_memory_probes()
        alive[0] = False
        self.assertTrue(perf.summary_lines()[-1].endswith(" jvm_heap_peak_mb=7.0"))

    def test_the_status_file_carries_the_memory_figures(self):
        import os, tempfile
        from spec_repair.loggers.progress_reporter import ProgressReporter
        perf.register_memory_probe(lambda: {"jvm_heap_peak_mb": 3.0})
        with tempfile.TemporaryDirectory() as d:
            ProgressReporter(out_dir=d, to_stdout=False, heartbeat_seconds=0)._write_status()
            with open(os.path.join(d, "status.txt")) as f:
                memory = [l for l in f if l.startswith("memory")]
        self.assertEqual(len(memory), 1)
        self.assertIn("self_maxrss_mb=", memory[0])
        self.assertTrue(memory[0].rstrip().endswith("jvm_heap_peak_mb=3.0"))

    def test_a_failing_probe_is_left_out(self):
        perf.register_memory_probe(lambda: 1 / 0)
        self.assertTrue(perf.summary_lines()[-1].startswith("PERFMEM self_maxrss_mb="))


class TestJvmHeapProbe(unittest.TestCase):
    def test_the_jvm_reports_its_heap(self):
        from spec_repair.wrappers import jvm
        heap = jvm.jvm_heap_mb()
        self.assertEqual(sorted(heap), ["jvm_heap_max_mb", "jvm_heap_peak_mb", "jvm_old_peak_mb"])
        self.assertGreater(heap["jvm_heap_peak_mb"], 0)
        self.assertGreater(heap["jvm_heap_max_mb"], heap["jvm_old_peak_mb"] or 0)


if __name__ == "__main__":
    unittest.main()
