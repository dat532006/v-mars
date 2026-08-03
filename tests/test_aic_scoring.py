"""Golden tests for the official AIC 2026 scorer.

Every assertion is lifted directly from the worked examples in the BTC rules
PDF (sections 2.1.1, 2.1.2, 2.1.3, 2.2). If these pass, the objective function
matches the official contract. This is the foundation the rest of the AIC
package is measured against, so keep it exact and do not weaken it.
"""

from __future__ import annotations

import unittest

from backend.aic.scoring import (
    KISAnswer,
    KISGroundTruth,
    QAAnswer,
    QAGroundTruth,
    TrakeAnswer,
    TrakeGroundTruth,
    final_score,
    normalize_answer,
    rscore_kis,
    rscore_qa,
    rscore_trake,
    score_query,
)


class TextualKISScoring(unittest.TestCase):
    """Rules 2.1.1 — GT: video L01_V001, frames [500, 510]."""

    def setUp(self) -> None:
        self.gt = KISGroundTruth(video_id="L01_V001", ranges=((500, 510),))

    def test_correct_frame_in_range(self) -> None:
        # L01_V001, 505 -> R-Score = 1
        self.assertEqual(rscore_kis(KISAnswer("L01_V001", 505), self.gt), 1.0)

    def test_frame_out_of_range(self) -> None:
        # L01_V001, 600 -> R-Score = 0
        self.assertEqual(rscore_kis(KISAnswer("L01_V001", 600), self.gt), 0.0)

    def test_wrong_video(self) -> None:
        # L02_V003, 505 -> R-Score = 0
        self.assertEqual(rscore_kis(KISAnswer("L02_V003", 505), self.gt), 0.0)

    def test_inclusive_boundaries(self) -> None:
        self.assertEqual(rscore_kis(KISAnswer("L01_V001", 500), self.gt), 1.0)
        self.assertEqual(rscore_kis(KISAnswer("L01_V001", 510), self.gt), 1.0)
        self.assertEqual(rscore_kis(KISAnswer("L01_V001", 499), self.gt), 0.0)
        self.assertEqual(rscore_kis(KISAnswer("L01_V001", 511), self.gt), 0.0)


class QAScoring(unittest.TestCase):
    """Rules 2.1.2 — GT: video L05_V005, frames [800, 900], answer 'màu xanh'."""

    def setUp(self) -> None:
        self.gt = QAGroundTruth(
            video_id="L05_V005",
            ranges=((800, 900),),
            accepted_answers=("màu xanh",),
        )

    def test_perfect_answer(self) -> None:
        # L05_V005, 888, "màu xanh" -> R-Score = 1
        self.assertEqual(rscore_qa(QAAnswer("L05_V005", 888, "màu xanh"), self.gt), 1.0)

    def test_wrong_answer_text(self) -> None:
        # L05_V005, 888, "màu trắng" -> R-Score = 0
        self.assertEqual(rscore_qa(QAAnswer("L05_V005", 888, "màu trắng"), self.gt), 0.0)

    def test_wrong_video(self) -> None:
        # L06_V007, 888, "màu xanh" -> R-Score = 0
        self.assertEqual(rscore_qa(QAAnswer("L06_V007", 888, "màu xanh"), self.gt), 0.0)

    def test_answer_normalization(self) -> None:
        # Case / whitespace / trailing punctuation must not break a correct answer.
        self.assertEqual(rscore_qa(QAAnswer("L05_V005", 888, "  Màu  Xanh. "), self.gt), 1.0)

    def test_right_answer_wrong_frame_still_zero(self) -> None:
        self.assertEqual(rscore_qa(QAAnswer("L05_V005", 950, "màu xanh"), self.gt), 0.0)


class TrakeScoring(unittest.TestCase):
    """Rules 2.1.3 — GT: video L10_V010, 4 event ranges."""

    def setUp(self) -> None:
        self.gt = TrakeGroundTruth(
            video_id="L10_V010",
            event_ranges=((95, 105), (145, 155), (195, 205), (245, 255)),
        )

    def test_three_of_four_moments(self) -> None:
        # L10_V010, 101, 156, 203, 251:
        #   101 in [95,105] ok; 156 not in [145,155]; 203 in [195,205] ok;
        #   251 in [245,255] ok -> 3/4 = 0.75
        answer = TrakeAnswer("L10_V010", (101, 156, 203, 251))
        self.assertEqual(rscore_trake(answer, self.gt), 0.75)

    def test_wrong_video_zero(self) -> None:
        answer = TrakeAnswer("L99_V099", (101, 156, 203, 251))
        self.assertEqual(rscore_trake(answer, self.gt), 0.0)

    def test_all_four_moments(self) -> None:
        answer = TrakeAnswer("L10_V010", (100, 150, 200, 250))
        self.assertEqual(rscore_trake(answer, self.gt), 1.0)


class FinalScoreAggregation(unittest.TestCase):
    """Rules 2.2 — the worked 100-answer example, must reproduce 0.74."""

    def test_pdf_worked_example(self) -> None:
        # r1 = 0.5, r3 = 0.8 (max), r15 = 0.6, rest lower.
        rscores = [0.0] * 100
        rscores[0] = 0.5
        rscores[2] = 0.8
        rscores[14] = 0.6
        # Top1=0.5, Top5=Top20=Top50=Top100=0.8 -> (0.5+0.8*4)/5 = 0.74
        self.assertAlmostEqual(final_score(rscores), 0.74, places=10)

    def test_score_query_breakdown(self) -> None:
        rscores = [0.0] * 100
        rscores[0] = 0.5
        rscores[2] = 0.8
        rscores[14] = 0.6
        result = score_query("q1", "kis", rscores)
        self.assertEqual(result.r_at_k[1], 0.5)
        self.assertEqual(result.r_at_k[5], 0.8)
        self.assertEqual(result.r_at_k[100], 0.8)
        self.assertAlmostEqual(result.final, 0.74, places=10)


class FinalScoreEdgeCases(unittest.TestCase):
    def test_empty_submission_scores_zero(self) -> None:
        self.assertEqual(final_score([]), 0.0)

    def test_perfect_top1(self) -> None:
        self.assertEqual(final_score([1.0]), 1.0)

    def test_hit_at_rank_2_caps_at_080(self) -> None:
        # A correct answer first appearing at rank 2 can never beat 0.80.
        rscores = [0.0, 1.0] + [0.0] * 98
        self.assertAlmostEqual(final_score(rscores), 0.8, places=10)

    def test_hit_at_rank_21_scores_040(self) -> None:
        rscores = [0.0] * 20 + [1.0] + [0.0] * 79
        self.assertAlmostEqual(final_score(rscores), 0.4, places=10)

    def test_normalize_answer_basic(self) -> None:
        self.assertEqual(normalize_answer("  Màu  Xanh. "), "màu xanh")


if __name__ == "__main__":
    unittest.main()
