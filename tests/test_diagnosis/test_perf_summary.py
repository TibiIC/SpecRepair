import unittest

from spec_repair.diagnosis.perf_summary import parse_search_log

LOG = """\
[     0.0s] START  case_study_3 / minepump / trace 1  [ilasp]
[     0.6s] NODE   d0 n1  ASM   queue 0
ILPTASK end depth=0 kind=con epoch=1.0 seconds=1.500 solutions=3 status=ok
PERF kind=ilasp seconds=1.400 cached=0 status=ok
PERF kind=counter_strategy seconds=0.200 cached=0 status=ok
PERF kind=counter_strategy seconds=0.000 cached=1 status=ok
[     2.8s] NODE   d1 n2  GAR   queue 3
[     3.1s] NODE   d1 n3  GAR   queue 2
[     4.0s] SOLVED d1 n3  leaf #0
[     5.5s] SOLVED d1 n3  leaf #1
PERFMEM self_maxrss_mb=352.9 children_maxrss_mb=81.6 cgroup_peak_mb=na
"""


class TestPerfSummary(unittest.TestCase):
    def test_a_search_log(self):
        c = parse_search_log(LOG)
        self.assertEqual((c.nodes, c.max_depth, c.nodes_per_depth), (3, 1, {0: 1, 1: 2}))
        self.assertEqual((c.solved_events, c.first_solution_s, c.last_event_s), (2, 4.0, 5.5))
        self.assertEqual((c.calls["counter_strategy"], c.cached["counter_strategy"]), (2, 1))
        self.assertAlmostEqual(c.seconds["counter_strategy"], 0.2)
        self.assertEqual((c.ilp_tasks["con"], c.ilp_seconds["con"]), (1, 1.5))
        self.assertEqual((c.self_maxrss_mb, c.children_maxrss_mb, c.cgroup_peak_mb), (352.9, 81.6, None))

    def test_a_search_killed_before_its_summary(self):
        c = parse_search_log(LOG.rsplit("PERFMEM", 1)[0])
        self.assertEqual(c.calls["ilasp"], 1)
        self.assertIsNone(c.self_maxrss_mb)

    def test_the_jvm_heap_figures(self):
        c = parse_search_log("PERFMEM self_maxrss_mb=900.0 children_maxrss_mb=1.0 cgroup_peak_mb=950.0 "
                             "jvm_heap_peak_mb=310.2 jvm_old_peak_mb=na jvm_heap_max_mb=40960.0\n")
        self.assertEqual((c.cgroup_peak_mb, c.jvm_heap_peak_mb, c.jvm_old_peak_mb, c.jvm_heap_max_mb),
                         (950.0, 310.2, None, 40960.0))
        self.assertIsNone(parse_search_log(LOG).jvm_heap_peak_mb)


if __name__ == "__main__":
    unittest.main()
