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


if __name__ == "__main__":
    unittest.main()
