"""
Resumable greedy scans, tested on integers with a toy equivalence.

The scan's result depends only on the candidate order and the equivalence, so a
resumed or log-replayed scan must return exactly what an uninterrupted one does.
Every test compares against `plain`, the uninterrupted answer.
"""
import json
import os
import tempfile
import unittest
from unittest import TestCase

from spec_repair.diagnosis.resumable_scan import (
    ScanCheckpoint, ScanReplayError, greedy_representatives, merge_guides,
    parse_progress_log, pool_fingerprint)

# Equivalence classes by value mod 7, over a list where classes recur unevenly.
ITEMS = [(i * 37) % 101 for i in range(300)]


def same_class(x, kept):
    return any(x % 7 == k % 7 for k in kept)


class Counting:
    """`same_class`, counting how often it is asked."""

    def __init__(self):
        self.calls = 0

    def __call__(self, x, kept):
        self.calls += 1
        return same_class(x, kept)


def plain():
    return greedy_representatives(ITEMS, same_class, log=lambda s: None)


def progress_log(path, points, total=len(ITEMS)):
    """A log in filter_then_merge's format with a progress line per point."""
    with open(path, "w") as f:
        f.write("stage 0  final specs on disk          9999\n")
        for n, k in points:
            f.write(f"         ...{n}/{total} compared, {k} kept (60s)\n")


def points_of(kept_items, every):
    """The (compared, kept) points an uninterrupted scan would have logged."""
    kept_at, count, seen = [], 0, []
    for n, x in enumerate(ITEMS, 1):
        if not same_class(x, seen):
            seen.append(x)
            count += 1
        if n % every == 0:
            kept_at.append((n, count))
    return kept_at


class TestResumableScan(TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.fp = pool_fingerprint(ITEMS, str)

    def ckpt(self, name="c.json"):
        return ScanCheckpoint(os.path.join(self.dir, name), self.fp)

    def test_plain_scan_keeps_first_of_each_class(self):
        self.assertEqual(7, len(plain()))
        self.assertEqual(ITEMS[0], plain()[0])

    def test_resume_from_a_partial_checkpoint_gives_the_same_answer(self):
        full = plain()
        kept_idx, seen = [], []
        for i in range(120):
            if not same_class(ITEMS[i], seen):
                seen.append(ITEMS[i])
                kept_idx.append(i)
        self.ckpt().save(120, kept_idx)
        counting = Counting()
        resumed = greedy_representatives(ITEMS, counting, checkpoint=self.ckpt(),
                                         log=lambda s: None)
        self.assertEqual(full, resumed)
        self.assertEqual(len(ITEMS) - 120, counting.calls)

    def test_checkpoint_is_written_and_complete_at_the_end(self):
        greedy_representatives(ITEMS, same_class, checkpoint=self.ckpt(),
                               save_every=0, log=lambda s: None)
        compared, kept_idx, _ = self.ckpt().load()
        self.assertEqual(len(ITEMS), compared)
        self.assertEqual(plain(), [ITEMS[i] for i in kept_idx])

    def test_checkpoint_for_another_list_is_refused(self):
        ScanCheckpoint(self.ckpt().path, "not-this-list").save(10, [0])
        with self.assertRaises(ScanReplayError):
            greedy_representatives(ITEMS, same_class, checkpoint=self.ckpt(),
                                   log=lambda s: None)

    def test_guided_replay_gives_the_same_answer_with_fewer_checks(self):
        log_path = os.path.join(self.dir, "killed.log")
        progress_log(log_path, points_of(plain(), every=3)[:60])   # killed at 180
        guide = merge_guides([parse_progress_log(log_path, len(ITEMS))])
        counting = Counting()
        replayed = greedy_representatives(ITEMS, counting, guide=guide,
                                          verify_inferred=10, log=lambda s: None)
        self.assertEqual(plain(), replayed)
        # The unguided tail is always checked, the guided head mostly not.
        self.assertLess(counting.calls, len(ITEMS) - 180 + 180 // 2)

    def test_guide_with_a_point_every_item_needs_no_checks(self):
        log_path = os.path.join(self.dir, "dense.log")
        progress_log(log_path, points_of(plain(), every=1))
        counting = Counting()
        replayed = greedy_representatives(
            ITEMS, counting,
            guide=merge_guides([parse_progress_log(log_path, len(ITEMS))]),
            log=lambda s: None)
        self.assertEqual(plain(), replayed)
        self.assertEqual(0, counting.calls)

    def test_guide_is_checked_against_the_checkpoint(self):
        greedy_representatives(ITEMS[:], same_class, checkpoint=self.ckpt(),
                               log=lambda s: None)
        with self.assertRaises(ScanReplayError):
            greedy_representatives(ITEMS, same_class, checkpoint=self.ckpt(),
                                   guide={0: 0, 50: 3}, log=lambda s: None)

    def test_a_wrong_guide_is_caught_by_verification(self):
        # Claims nothing new after the first item: every later class is then
        # "inferred" a duplicate, and re-testing a sample exposes it.
        with self.assertRaises(ScanReplayError):
            greedy_representatives(ITEMS, same_class, guide={0: 0, 1: 1, 300: 1},
                                   verify_inferred=len(ITEMS), log=lambda s: None)

    def test_impossible_guides_are_rejected(self):
        with self.assertRaises(ScanReplayError):
            merge_guides([{10: 5, 20: 4}])            # kept count fell
        with self.assertRaises(ScanReplayError):
            merge_guides([{10: 5}, {10: 6}])          # two logs disagree
        with self.assertRaises(ScanReplayError):
            merge_guides([{10: 11}])                  # more kept than compared

    def test_log_lines_for_another_pool_are_ignored(self):
        log_path = os.path.join(self.dir, "mixed.log")
        progress_log(log_path, [(5, 2), (10, 4)], total=9999)
        self.assertEqual({}, parse_progress_log(log_path, len(ITEMS)))

    def test_five_step_progress_format_is_read(self):
        log_path = os.path.join(self.dir, "five.log")
        with open(log_path, "w") as f:
            f.write("        ...250/300 compared, 7 semantic class(es)\n")
        self.assertEqual({250: 7}, parse_progress_log(log_path, 300))

    def test_first_checkpoint_format_still_loads(self):
        with open(self.ckpt().path, "w") as f:
            json.dump({"fingerprint": self.fp, "compared": 3, "kept": [0, 1],
                       "undecided": ["x"]}, f)
        self.assertEqual((3, [0, 1], {"undecided": ["x"]}), self.ckpt().load())


if __name__ == "__main__":
    unittest.main()
