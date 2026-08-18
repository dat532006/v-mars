"""Tests for the Q&A human-in-the-loop flow (A3 fix for D-06)."""

from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.corpus import Corpus, CorpusRow  # noqa: E402
from backend.aic.densify import SlotFrame  # noqa: E402
from backend.aic.media_info import MediaInfo, MediaInfoStore  # noqa: E402
from scripts.aic_apply_answers import (  # noqa: E402
    IncompleteAnswersError,
    apply_answers,
    load_review_answers,
)
from scripts.aic_search import build_answers, build_review_rows, write_review_csv  # noqa: E402


def _row(row: int, video_id: str, n: int, frame_idx: int) -> CorpusRow:
    return CorpusRow(
        row=row, video_id=video_id, n=n, frame_idx=frame_idx, pts_time=frame_idx / 25.0, shot_id=row
    )


class BuildAnswersTests(unittest.TestCase):
    def test_qa_type_has_empty_answer_field(self) -> None:
        slots = [SlotFrame("v1", 100, anchor_row=0, offset=0, score=0.9)]
        answers = build_answers("qa", slots)
        self.assertEqual(answers[0].video_id, "v1")
        self.assertEqual(answers[0].frame_id, 100)
        self.assertEqual(answers[0].answer, "")

    def test_kis_type_is_unaffected(self) -> None:
        slots = [SlotFrame("v1", 100, anchor_row=0, offset=0, score=0.9)]
        answers = build_answers("kis", slots)
        self.assertFalse(hasattr(answers[0], "answer"))


class BuildReviewRowsTests(unittest.TestCase):
    def _corpus(self) -> Corpus:
        rows = [_row(0, "v1", 5, 500), _row(1, "v1", 6, 550)]
        return Corpus(features=np.zeros((2, 4), dtype="float32"), rows=rows)

    def test_skips_interpolated_slots(self) -> None:
        corpus = self._corpus()
        media = MediaInfoStore({})
        slots = [
            SlotFrame("v1", 500, anchor_row=0, offset=0, score=0.9),  # real
            SlotFrame("v1", 512, anchor_row=0, offset=12, score=0.85),  # interpolated
        ]
        rows = build_review_rows("q1", slots, corpus, media, review_top=30)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["frame_id"], "500")
        self.assertEqual(rows[0]["n"], "5")

    def test_respects_review_top(self) -> None:
        corpus = self._corpus()
        media = MediaInfoStore({})
        slots = [
            SlotFrame("v1", 500, anchor_row=0, offset=0, score=0.9),
            SlotFrame("v1", 550, anchor_row=1, offset=0, score=0.8),
        ]
        rows = build_review_rows("q1", slots, corpus, media, review_top=1)
        self.assertEqual(len(rows), 1)

    def test_youtube_url_has_timestamp(self) -> None:
        corpus = self._corpus()
        media = MediaInfoStore(
            {"v1": MediaInfo(video_id="v1", title="T", watch_url="https://youtube.com/watch?v=abc")}
        )
        slots = [SlotFrame("v1", 500, anchor_row=0, offset=0, score=0.9)]
        rows = build_review_rows("q1", slots, corpus, media)
        self.assertEqual(rows[0]["youtube_url"], "https://youtube.com/watch?v=abc&t=20s")
        self.assertEqual(rows[0]["title"], "T")

    def test_youtube_url_without_query_string_uses_question_mark(self) -> None:
        corpus = self._corpus()
        media = MediaInfoStore({"v1": MediaInfo(video_id="v1", watch_url="https://youtu.be/abc")})
        slots = [SlotFrame("v1", 500, anchor_row=0, offset=0, score=0.9)]
        rows = build_review_rows("q1", slots, corpus, media)
        self.assertEqual(rows[0]["youtube_url"], "https://youtu.be/abc?t=20s")

    def test_missing_metadata_leaves_url_and_title_blank(self) -> None:
        corpus = self._corpus()
        media = MediaInfoStore({})
        slots = [SlotFrame("v1", 500, anchor_row=0, offset=0, score=0.9)]
        rows = build_review_rows("q1", slots, corpus, media)
        self.assertEqual(rows[0]["youtube_url"], "")
        self.assertEqual(rows[0]["title"], "")

    def test_keyframe_path_uses_zero_padded_n(self) -> None:
        corpus = self._corpus()
        media = MediaInfoStore({})
        slots = [SlotFrame("v1", 500, anchor_row=0, offset=0, score=0.9)]
        rows = build_review_rows("q1", slots, corpus, media)
        self.assertEqual(rows[0]["keyframe_path"], "Keyframes/v1/005.jpg")


class WriteReviewCsvTests(unittest.TestCase):
    def test_round_trip(self) -> None:
        rows = [
            {
                "query_id": "q1",
                "rank": "1",
                "video_id": "v1",
                "frame_id": "500",
                "n": "5",
                "pts_time": "20.000",
                "keyframe_path": "Keyframes/v1/005.jpg",
                "youtube_url": "",
                "title": "",
                "answer": "",
            }
        ]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "review.csv"
            write_review_csv(rows, out)
            with out.open(encoding="utf-8") as f:
                read_back = list(csv.DictReader(f))
            self.assertEqual(read_back, rows)


class ApplyAnswersTests(unittest.TestCase):
    def _write_submission(self, path: Path, rows: list[dict]) -> None:
        with path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(
                f, fieldnames=["query_id", "rank", "video_id", "frame_id", "answer_text"]
            )
            writer.writeheader()
            writer.writerows(rows)

    def _write_review(self, path: Path, rows: list[dict]) -> None:
        fieldnames = [
            "query_id",
            "rank",
            "video_id",
            "frame_id",
            "n",
            "pts_time",
            "keyframe_path",
            "youtube_url",
            "title",
            "answer",
        ]
        with path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    def test_exact_match_uses_typed_answer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            sub = tmp_path / "sub.csv"
            review = tmp_path / "review.csv"
            out = tmp_path / "out.csv"
            self._write_submission(
                sub,
                [
                    {
                        "query_id": "q1",
                        "rank": "1",
                        "video_id": "v1",
                        "frame_id": "500",
                        "answer_text": "",
                    },
                    {
                        "query_id": "q1",
                        "rank": "2",
                        "video_id": "v1",
                        "frame_id": "600",
                        "answer_text": "",
                    },
                ],
            )
            self._write_review(
                review,
                [
                    {
                        "query_id": "q1",
                        "rank": "1",
                        "video_id": "v1",
                        "frame_id": "500",
                        "n": "5",
                        "pts_time": "20",
                        "keyframe_path": "",
                        "youtube_url": "",
                        "title": "",
                        "answer": "5 people",
                    }
                ],
            )
            apply_answers(sub, review, out)
            with out.open(encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(rows[0]["answer_text"], "5 people")
            # Unreviewed slot falls back to the (only) typed answer -> mode.
            self.assertEqual(rows[1]["answer_text"], "5 people")

    def test_no_answers_typed_leaves_answer_text_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            sub = tmp_path / "sub.csv"
            review = tmp_path / "review.csv"
            out = tmp_path / "out.csv"
            self._write_submission(
                sub,
                [
                    {
                        "query_id": "q1",
                        "rank": "1",
                        "video_id": "v1",
                        "frame_id": "500",
                        "answer_text": "",
                    }
                ],
            )
            self._write_review(
                review,
                [
                    {
                        "query_id": "q1",
                        "rank": "1",
                        "video_id": "v1",
                        "frame_id": "500",
                        "n": "5",
                        "pts_time": "20",
                        "keyframe_path": "",
                        "youtube_url": "",
                        "title": "",
                        "answer": "",
                    }
                ],
            )
            apply_answers(sub, review, out)
            with out.open(encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(rows[0]["answer_text"], "")

    def test_mode_fallback_picks_most_common(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            sub = tmp_path / "sub.csv"
            review = tmp_path / "review.csv"
            out = tmp_path / "out.csv"
            self._write_submission(
                sub,
                [
                    {
                        "query_id": "q1",
                        "rank": "1",
                        "video_id": "v1",
                        "frame_id": "100",
                        "answer_text": "",
                    },
                    {
                        "query_id": "q1",
                        "rank": "2",
                        "video_id": "v1",
                        "frame_id": "200",
                        "answer_text": "",
                    },
                    {
                        "query_id": "q1",
                        "rank": "3",
                        "video_id": "v1",
                        "frame_id": "300",
                        "answer_text": "",
                    },
                    {
                        "query_id": "q1",
                        "rank": "4",
                        "video_id": "v1",
                        "frame_id": "999",
                        "answer_text": "",
                    },
                ],
            )
            self._write_review(
                review,
                [
                    {
                        "query_id": "q1",
                        "rank": "1",
                        "video_id": "v1",
                        "frame_id": "100",
                        "n": "1",
                        "pts_time": "1",
                        "keyframe_path": "",
                        "youtube_url": "",
                        "title": "",
                        "answer": "5",
                    },
                    {
                        "query_id": "q1",
                        "rank": "2",
                        "video_id": "v1",
                        "frame_id": "200",
                        "n": "2",
                        "pts_time": "2",
                        "keyframe_path": "",
                        "youtube_url": "",
                        "title": "",
                        "answer": "5",
                    },
                    {
                        "query_id": "q1",
                        "rank": "3",
                        "video_id": "v1",
                        "frame_id": "300",
                        "n": "3",
                        "pts_time": "3",
                        "keyframe_path": "",
                        "youtube_url": "",
                        "title": "",
                        "answer": "4",
                    },
                ],
            )
            apply_answers(sub, review, out)
            with out.open(encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(rows[3]["answer_text"], "5")  # mode of {5,5,4}

    def test_hedge_answers_off_by_default_always_uses_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            sub = tmp_path / "sub.csv"
            review = tmp_path / "review.csv"
            out = tmp_path / "out.csv"
            self._write_submission(
                sub,
                [
                    {
                        "query_id": "q1",
                        "rank": "1",
                        "video_id": "v1",
                        "frame_id": "100",
                        "answer_text": "",
                    },
                    {
                        "query_id": "q1",
                        "rank": "2",
                        "video_id": "v1",
                        "frame_id": "998",
                        "answer_text": "",
                    },
                    {
                        "query_id": "q1",
                        "rank": "3",
                        "video_id": "v1",
                        "frame_id": "999",
                        "answer_text": "",
                    },
                ],
            )
            self._write_review(
                review,
                [
                    {
                        "query_id": "q1",
                        "rank": "1",
                        "video_id": "v1",
                        "frame_id": "100",
                        "n": "1",
                        "pts_time": "1",
                        "keyframe_path": "",
                        "youtube_url": "",
                        "title": "",
                        "answer": "4",
                    },
                ],
            )
            apply_answers(sub, review, out, hedge_answers=False)
            with out.open(encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(rows[1]["answer_text"], "4")
            self.assertEqual(rows[2]["answer_text"], "4")

    def test_hedge_answers_cycles_distinct_values(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            sub = tmp_path / "sub.csv"
            review = tmp_path / "review.csv"
            out = tmp_path / "out.csv"
            self._write_submission(
                sub,
                [
                    {
                        "query_id": "q1",
                        "rank": "1",
                        "video_id": "v1",
                        "frame_id": "100",
                        "answer_text": "",
                    },
                    {
                        "query_id": "q1",
                        "rank": "2",
                        "video_id": "v1",
                        "frame_id": "200",
                        "answer_text": "",
                    },
                    {
                        "query_id": "q1",
                        "rank": "3",
                        "video_id": "v1",
                        "frame_id": "998",
                        "answer_text": "",
                    },
                    {
                        "query_id": "q1",
                        "rank": "4",
                        "video_id": "v1",
                        "frame_id": "999",
                        "answer_text": "",
                    },
                ],
            )
            self._write_review(
                review,
                [
                    {
                        "query_id": "q1",
                        "rank": "1",
                        "video_id": "v1",
                        "frame_id": "100",
                        "n": "1",
                        "pts_time": "1",
                        "keyframe_path": "",
                        "youtube_url": "",
                        "title": "",
                        "answer": "4",
                    },
                    {
                        "query_id": "q1",
                        "rank": "2",
                        "video_id": "v1",
                        "frame_id": "200",
                        "n": "2",
                        "pts_time": "2",
                        "keyframe_path": "",
                        "youtube_url": "",
                        "title": "",
                        "answer": "5",
                    },
                ],
            )
            apply_answers(sub, review, out, hedge_answers=True)
            with out.open(encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            # Unmatched slots (rank 3, 4) cycle through the distinct pool {4, 5}.
            self.assertEqual([rows[2]["answer_text"], rows[3]["answer_text"]], ["4", "5"])

    def test_trake_shaped_frame_id_does_not_crash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            sub = tmp_path / "sub.csv"
            review = tmp_path / "review.csv"
            out = tmp_path / "out.csv"
            self._write_submission(
                sub,
                [
                    {
                        "query_id": "t1",
                        "rank": "1",
                        "video_id": "v1",
                        "frame_id": "100,200,300",
                        "answer_text": "",
                    }
                ],
            )
            self._write_review(review, [])
            apply_answers(sub, review, out)
            with out.open(encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(rows[0]["frame_id"], "100,200,300")

    def test_require_complete_raises_before_writing_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            sub = tmp_path / "sub.csv"
            review = tmp_path / "review.csv"
            out = tmp_path / "out.csv"
            self._write_submission(
                sub,
                [
                    {
                        "query_id": "q1",
                        "rank": "1",
                        "video_id": "v1",
                        "frame_id": "500",
                        "answer_text": "",
                    }
                ],
            )
            self._write_review(review, [])

            with self.assertRaises(IncompleteAnswersError) as raised:
                apply_answers(sub, review, out, require_complete=True)

            self.assertEqual(raised.exception.query_ids, ["q1"])
            self.assertFalse(out.exists())

    def test_load_review_answers_ignores_blank_answer_rows(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            review = Path(tmp) / "review.csv"
            self._write_review(
                review,
                [
                    {
                        "query_id": "q1",
                        "rank": "1",
                        "video_id": "v1",
                        "frame_id": "100",
                        "n": "1",
                        "pts_time": "1",
                        "keyframe_path": "",
                        "youtube_url": "",
                        "title": "",
                        "answer": "",
                    },
                    {
                        "query_id": "q1",
                        "rank": "2",
                        "video_id": "v1",
                        "frame_id": "200",
                        "n": "2",
                        "pts_time": "2",
                        "keyframe_path": "",
                        "youtube_url": "",
                        "title": "",
                        "answer": "yes",
                    },
                ],
            )
            mapping = load_review_answers(review)
            self.assertEqual(mapping, {("q1", "v1", 200): "yes"})


class MixedPackAnswerGateTests(unittest.TestCase):
    """A BTC round is one pack of KIS + Q&A, and a KIS row is meant to be blank.

    Before --query-manifest existed, apply_answers held every query to the
    "answer must be non-empty" rule, so a mixed pack failed on its KIS rows and
    the documented escape (--no-require-complete) also switched off the check
    that catches a genuinely unanswered Q&A query.
    """

    def _write(self, sub: Path, review: Path) -> None:
        with sub.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(
                f, fieldnames=["query_id", "rank", "video_id", "frame_id", "answer_text"]
            )
            writer.writeheader()
            writer.writerows(
                [
                    {
                        "query_id": "q1",
                        "rank": "1",
                        "video_id": "v1",
                        "frame_id": "10",
                        "answer_text": "",
                    },
                    {
                        "query_id": "q2",
                        "rank": "1",
                        "video_id": "v2",
                        "frame_id": "20",
                        "answer_text": "",
                    },
                    {
                        "query_id": "q3",
                        "rank": "1",
                        "video_id": "v3",
                        "frame_id": "30",
                        "answer_text": "",
                    },
                ]
            )
        with review.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(
                f, fieldnames=["query_id", "rank", "video_id", "frame_id", "answer"]
            )
            writer.writeheader()
            writer.writerows(
                [
                    {
                        "query_id": "q2",
                        "rank": "1",
                        "video_id": "v2",
                        "frame_id": "20",
                        "answer": "Ha Noi",
                    }
                ]
            )

    def test_kis_queries_do_not_trip_the_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            sub, review, out = tmp_path / "s.csv", tmp_path / "r.csv", tmp_path / "o.csv"
            self._write(sub, review)
            _, incomplete = apply_answers(
                sub, review, out, require_complete=True, answer_required_ids={"q2"}
            )
            self.assertEqual(incomplete, [])

    def test_unanswered_qa_still_trips_the_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            sub, review, out = tmp_path / "s.csv", tmp_path / "r.csv", tmp_path / "o.csv"
            self._write(sub, review)
            with self.assertRaises(IncompleteAnswersError) as caught:
                apply_answers(
                    sub, review, out, require_complete=True, answer_required_ids={"q2", "q3"}
                )
            self.assertEqual(caught.exception.query_ids, ["q3"])

    def test_without_a_manifest_every_query_is_still_held_to_the_rule(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            sub, review, out = tmp_path / "s.csv", tmp_path / "r.csv", tmp_path / "o.csv"
            self._write(sub, review)
            _, incomplete = apply_answers(sub, review, out, require_complete=False)
            self.assertEqual(incomplete, ["q1", "q3"])


if __name__ == "__main__":
    unittest.main()
