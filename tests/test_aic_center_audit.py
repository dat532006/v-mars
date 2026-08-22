"""U13 — the audit's rule order, which is the whole of finding F2.

The first pass of the centring audit asked "did this move consume more than 60%
of its shot?" before asking "was the move under half a second?". Twelve
two-frame nudges inside shots ~0.08 s long came back WORSE: 0.08 s is 100% of a
0.08 s shot, and such a shot exists only because the re-shot cosine threshold
split two near-identical keyframes. Swapping the two rules took the WORSE count
from 14 to 2.

These tests pin the order rather than the counts. The counts were a reading of
one corpus; the order is the rule, and a future refactor that "simplifies" the
two branches back together would silently restore the bug.
"""

from __future__ import annotations

import unittest

from scripts.aic_center_audit import (
    BETTER,
    EQUIVALENT,
    MIN_MARGIN_S,
    SHOT_FRACTION,
    SMALL_MOVE_S,
    WORSE,
    classify_move,
)


class ClassifyMoveTests(unittest.TestCase):
    def test_a_two_frame_nudge_inside_a_micro_shot_is_equivalent(self) -> None:
        """F2 verbatim: 0.08 s move, 0.08 s shot — 100% of it, and still nothing."""
        verdict, reason = classify_move(delta_s=0.08, shot_span_s=0.08, centered_margin_s=0.0)
        self.assertEqual(verdict, EQUIVALENT)
        self.assertIn("too short to be a different moment", reason)

    def test_the_absolute_rule_is_consulted_before_the_fraction_rule(self) -> None:
        # Deliberately built so the fraction rule *would* fire: the move is well
        # over 60% of the shot. It must not get the chance.
        delta, span = 0.4, 0.5
        self.assertGreater(delta, SHOT_FRACTION * span)
        self.assertLess(delta, SMALL_MOVE_S)
        self.assertEqual(classify_move(delta, span, 0.05)[0], EQUIVALENT)

    def test_the_absolute_rule_also_outranks_the_margin_rule(self) -> None:
        self.assertLess(0.0, MIN_MARGIN_S)
        self.assertEqual(classify_move(0.1, 60.0, 0.0)[0], EQUIVALENT)

    def test_a_long_move_across_most_of_its_shot_is_worse(self) -> None:
        verdict, reason = classify_move(delta_s=1.8, shot_span_s=2.0, centered_margin_s=0.4)
        self.assertEqual(verdict, WORSE)
        self.assertIn("materially different moment", reason)

    def test_a_long_move_that_lands_on_the_far_boundary_is_worse(self) -> None:
        # Under the fraction rule (1.0 s of a 60 s shot), but it hopped edge to
        # edge — one cut traded for the opposite one.
        verdict, reason = classify_move(delta_s=1.0, shot_span_s=60.0, centered_margin_s=0.05)
        self.assertEqual(verdict, WORSE)
        self.assertIn("edge to edge", reason)

    def test_a_move_off_the_cut_with_room_left_is_better(self) -> None:
        verdict, _ = classify_move(delta_s=1.0, shot_span_s=60.0, centered_margin_s=12.0)
        self.assertEqual(verdict, BETTER)

    def test_direction_does_not_change_the_verdict(self) -> None:
        self.assertEqual(classify_move(-1.0, 60.0, 12.0)[0], classify_move(1.0, 60.0, 12.0)[0])

    def test_a_zero_length_shot_does_not_divide_by_zero(self) -> None:
        self.assertEqual(
            classify_move(delta_s=5.0, shot_span_s=0.0, centered_margin_s=0.0)[0], WORSE
        )


if __name__ == "__main__":
    unittest.main()
