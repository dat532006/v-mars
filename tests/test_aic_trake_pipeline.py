"""Tests for the end-to-end TRAKE submission pipeline (A2 fix for D-05)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.corpus import Corpus, CorpusRow  # noqa: E402
from scripts.aic_trake import (  # noqa: E402
    dp_align,
    group_rows_by_video,
    rank_candidate_videos,
    stage2_event_candidates,
)
from scripts.validate_submission import validate_aic_ranked_csv  # noqa: E402


def _row(row: int, video_id: str, n: int, frame_idx: int, shot_id: int = 0) -> CorpusRow:
    return CorpusRow(
        row=row,
        video_id=video_id,
        n=n,
        frame_idx=frame_idx,
        pts_time=frame_idx / 25.0,
        shot_id=shot_id,
    )


class DpAlignTests(unittest.TestCase):
    def test_monotonic_path_for_clean_signal(self) -> None:
        # 4 events, keyframes 0..9; the true moments are at indices 1,4,6,8
        # with a strong signal there and noise elsewhere.
        k, n = 10, 4
        scores = np.random.default_rng(0).normal(scale=0.05, size=(k, n)).astype(np.float32)
        true_idx = [1, 4, 6, 8]
        for j, i in enumerate(true_idx):
            scores[i, j] = 1.0
        best_score, path = dp_align(scores)
        self.assertEqual(path, true_idx)
        self.assertGreater(best_score, 3.9)  # ~4 * 1.0 minus noise

    def test_path_is_strictly_increasing(self) -> None:
        rng = np.random.default_rng(1)
        scores = rng.normal(size=(20, 5)).astype(np.float32)
        _, path = dp_align(scores)
        self.assertEqual(path, sorted(path))
        self.assertEqual(len(path), len(set(path)))

    def test_insufficient_keyframes_returns_no_path(self) -> None:
        # 3 keyframes, but 5 events -> no strictly-increasing 5-path exists.
        scores = np.zeros((3, 5), dtype=np.float32)
        best_score, path = dp_align(scores)
        self.assertEqual(best_score, float("-inf"))
        self.assertEqual(path, [])

    def test_single_event_picks_the_max(self) -> None:
        scores = np.array([[0.1], [0.9], [0.3]], dtype=np.float32)
        best_score, path = dp_align(scores)
        self.assertEqual(path, [1])
        self.assertAlmostEqual(best_score, 0.9, places=5)


class GroupRowsByVideoTests(unittest.TestCase):
    def test_groups_and_sorts_by_n(self) -> None:
        rows = [
            _row(0, "v1", 3, 300),
            _row(1, "v1", 1, 100),
            _row(2, "v2", 1, 50),
            _row(3, "v1", 2, 200),
        ]
        corpus = Corpus(features=np.zeros((4, 4), dtype="float32"), rows=rows)
        by_video = group_rows_by_video(corpus)
        self.assertEqual([r.n for r in by_video["v1"]], [1, 2, 3])
        self.assertEqual([r.n for r in by_video["v2"]], [1])


class RankCandidateVideosTests(unittest.TestCase):
    def test_ranks_video_with_true_ordered_signal_first(self) -> None:
        rng = np.random.default_rng(2)
        rows: list[CorpusRow] = []
        row_cursor = 0
        by_video: dict[str, list[CorpusRow]] = {}
        n_events = 3
        n_rows_total = 60
        scores_all = rng.normal(scale=0.05, size=(n_rows_total, n_events)).astype(np.float32)

        for v in range(5):
            video_id = f"v{v}"
            video_rows = []
            for i in range(10):
                r = _row(row_cursor, video_id, i + 1, i * 10)
                rows.append(r)
                video_rows.append(r)
                row_cursor += 1
            by_video[video_id] = video_rows

        # Plant a clean increasing 3-event signal only in v2.
        target_rows = by_video["v2"]
        for j, local_i in enumerate([1, 5, 8]):
            scores_all[target_rows[local_i].row, j] = 1.0

        ranked = rank_candidate_videos(scores_all, by_video, n_events, stage1_videos=5)
        self.assertTrue(ranked)
        self.assertEqual(ranked[0][0], "v2")

    def test_excludes_videos_shorter_than_n_events(self) -> None:
        rows = [_row(0, "short", 1, 0)]
        by_video = {"short": rows}
        scores_all = np.zeros((1, 3), dtype=np.float32)
        ranked = rank_candidate_videos(scores_all, by_video, n_events=3, stage1_videos=5)
        self.assertEqual(ranked, [])


class Stage1MetadataPriorTests(unittest.TestCase):
    """B3: the metadata prior on stage-1 video selection.

    TRAKE stage 1 is pure vision, which is why it misses both BTC TRAKE queries
    whose media-info title identifies the video uniquely (r1q18's 'CỦ NĂNG OM
    NẤM CHAY' is 1/873, and the vision prefilter still ranks it 150/873).
    """

    def _fixture(self):
        rng = np.random.default_rng(11)
        by_video: dict[str, list[CorpusRow]] = {}
        scores_all = rng.normal(size=(30, 3)).astype(np.float32) * 0.01
        cursor = 0
        for video_id in ("v1", "v2", "v3"):
            video_rows = []
            for i in range(10):
                r = _row(cursor, video_id, i + 1, i * 10)
                video_rows.append(r)
                cursor += 1
            by_video[video_id] = video_rows
        # v1 wins on vision by a clear margin.
        for j, local_i in enumerate([1, 5, 8]):
            scores_all[by_video["v1"][local_i].row, j] = 1.0
        for j, local_i in enumerate([0, 4, 7]):
            scores_all[by_video["v3"][local_i].row, j] = 0.5
        return scores_all, by_video

    def test_zero_weight_is_byte_identical_to_no_prior(self) -> None:
        """The default must leave every existing TRAKE result untouched."""
        scores_all, by_video = self._fixture()
        baseline = rank_candidate_videos(scores_all, by_video, 3, stage1_videos=5)
        with_prior = rank_candidate_videos(
            scores_all,
            by_video,
            3,
            stage1_videos=5,
            prior={"v3": 1.0, "v2": 1.0},
            prior_weight=0.0,
        )
        self.assertEqual(baseline, with_prior)

    def test_prior_can_overturn_the_vision_winner(self) -> None:
        """A large enough prior promotes the metadata-identified video."""
        scores_all, by_video = self._fixture()
        self.assertEqual(rank_candidate_videos(scores_all, by_video, 3, 5)[0][0], "v1")
        ranked = rank_candidate_videos(
            scores_all, by_video, 3, stage1_videos=5, prior={"v3": 1.0}, prior_weight=1.0
        )
        self.assertEqual(ranked[0][0], "v3")

    def test_prior_reaches_the_prefilter_not_only_the_dp(self) -> None:
        """With a narrow stage-1 window the prior must still surface the video.

        Boosting only the DP would be useless: a video the prefilter cuts never
        reaches the DP at all. ``stage1_videos=1`` is the sharpest form of that
        test — only the single best *prefilter* score survives.
        """
        scores_all, by_video = self._fixture()
        ranked = rank_candidate_videos(
            scores_all, by_video, 3, stage1_videos=1, prior={"v3": 1.0}, prior_weight=1.0
        )
        self.assertEqual([v for v, _s, _p in ranked], ["v3"])

    def test_prior_does_not_change_the_chosen_frame_path(self) -> None:
        """The prior is constant per video, so it reorders videos, not frames."""
        scores_all, by_video = self._fixture()
        base = {v: p for v, _s, p in rank_candidate_videos(scores_all, by_video, 3, 5)}
        boosted = {
            v: p
            for v, _s, p in rank_candidate_videos(
                scores_all, by_video, 3, 5, prior={"v3": 1.0}, prior_weight=1.0
            )
        }
        self.assertEqual(base, boosted)

    def test_rrf_default_fusion_is_byte_identical(self) -> None:
        """``fusion='additive'`` must ignore every RRF argument completely.

        The RRF arguments carry non-zero defaults (unlike ``prior_weight``), so
        "the caller did not ask for RRF" has to be load-bearing on its own.
        """
        scores_all, by_video = self._fixture()
        baseline = rank_candidate_videos(scores_all, by_video, 3, stage1_videos=5)
        with_unused_rrf = rank_candidate_videos(
            scores_all,
            by_video,
            3,
            stage1_videos=5,
            rrf_channels=[{"v3": 1.0, "v2": 0.5}],
            rrf_k=20,
            rrf_vision_weight=1.0,
        )
        self.assertEqual(baseline, with_unused_rrf)

    def test_rrf_with_no_channels_is_byte_identical(self) -> None:
        """Asking for RRF with nothing to fuse must not silently reorder."""
        scores_all, by_video = self._fixture()
        baseline = rank_candidate_videos(scores_all, by_video, 3, stage1_videos=5)
        empty = rank_candidate_videos(
            scores_all, by_video, 3, stage1_videos=5, fusion="rrf", rrf_channels=None
        )
        self.assertEqual(baseline, empty)

    def test_rrf_promotes_a_video_the_additive_prior_could_not(self) -> None:
        """The measured reason RRF exists: scale, not signal strength.

        ``v3`` is second on vision and first on the lexical channel, and ``v1``
        -- the vision winner -- is last on it. That asymmetry is the point:
        with two equally-weighted channels, rank-1-here/rank-2-there ties
        exactly, so a fixture where the loser is merely *second* lexically
        proves nothing. This is r1q18's shape in miniature, and the assertion
        is only that rank fusion *can* overturn the order with no score-scale
        multiplier anywhere.
        """
        scores_all, by_video = self._fixture()
        self.assertEqual(rank_candidate_videos(scores_all, by_video, 3, 5)[0][0], "v1")
        ranked = rank_candidate_videos(
            scores_all,
            by_video,
            3,
            stage1_videos=5,
            fusion="rrf",
            rrf_channels=[{"v3": 1.0, "v2": 0.5, "v1": 0.0}],
            rrf_k=1,
            rrf_vision_weight=1.0,
        )
        self.assertEqual(ranked[0][0], "v3")

    def test_rrf_vision_weight_restores_the_visual_veto(self) -> None:
        """The knob that decides the whole trade must actually decide it."""
        scores_all, by_video = self._fixture()
        channels = [{"v3": 1.0, "v2": 0.5, "v1": 0.0}]
        loud = rank_candidate_videos(
            scores_all,
            by_video,
            3,
            5,
            fusion="rrf",
            rrf_channels=channels,
            rrf_k=1,
            rrf_vision_weight=1.0,
        )
        quiet = rank_candidate_videos(
            scores_all,
            by_video,
            3,
            5,
            fusion="rrf",
            rrf_channels=channels,
            rrf_k=1,
            rrf_vision_weight=10.0,
        )
        self.assertEqual(loud[0][0], "v3")
        self.assertEqual(quiet[0][0], "v1")

    def test_rrf_does_not_change_the_chosen_frame_path(self) -> None:
        """Same invariant the additive prior has: videos move, frames do not."""
        scores_all, by_video = self._fixture()
        base = {v: p for v, _s, p in rank_candidate_videos(scores_all, by_video, 3, 5)}
        fused = {
            v: p
            for v, _s, p in rank_candidate_videos(
                scores_all,
                by_video,
                3,
                5,
                fusion="rrf",
                rrf_channels=[{"v3": 1.0}],
                rrf_k=1,
                rrf_vision_weight=1.0,
            )
        }
        self.assertEqual(base, fused)

    def test_metadata_prior_rejects_nothing_and_scores_vietnamese(self) -> None:
        from scripts.aic_trake import metadata_prior

        class _Info:
            def __init__(self, text: str) -> None:
                self.search_text = text
                self.title = text

        class _Store:
            def __init__(self, docs: dict[str, str]) -> None:
                self.infos = {k: _Info(v) for k, v in docs.items()}
                from backend.aic.lexical import BM25Index

                self.bm25 = BM25Index(docs)

            def get(self, video_id: str):
                return self.infos.get(video_id)

        store = _Store(
            {
                "v1": "CỦ NĂNG OM NẤM CHAY MÓN NGON MỖI NGÀY",
                "v2": "TIM HEO XÀO MĂNG TÂY MÓN NGON MỖI NGÀY",
                "v3": "BÁNH RÁN TRÁI CÂY MÓN NGON MỖI NGÀY",
            }
        )
        prior = metadata_prior(store, ["v1", "v2", "v3"], "cắt củ năng và nấm")
        self.assertEqual(set(prior), {"v1", "v2", "v3"})
        self.assertGreater(prior["v1"], prior["v2"])
        self.assertGreater(prior["v1"], prior["v3"])

    def test_metadata_prior_is_empty_for_blank_text(self) -> None:
        from scripts.aic_trake import metadata_prior

        self.assertEqual(metadata_prior(object(), ["v1"], "   "), {})


class Stage2EventCandidatesTests(unittest.TestCase):
    def test_windows_respect_dp_path_boundaries(self) -> None:
        rows = [_row(i, "v1", i + 1, i * 10) for i in range(10)]
        sub_scores = np.random.default_rng(3).normal(size=(10, 3)).astype(np.float32)
        path = [1, 5, 8]
        candidates = stage2_event_candidates(rows, sub_scores, path)
        self.assertEqual(len(candidates), 3)
        # Event 0 window: [0, path[1]-1] = [0, 4]
        for c in candidates[0]:
            self.assertLessEqual(c.frame_id, rows[4].frame_idx)
        # Event 1 window: [path[0]+1, path[2]-1] = [2, 7]
        for c in candidates[1]:
            self.assertGreaterEqual(c.frame_id, rows[2].frame_idx)
            self.assertLessEqual(c.frame_id, rows[7].frame_idx)
        # Event 2 window: [path[1]+1, 9] = [6, 9]
        for c in candidates[2]:
            self.assertGreaterEqual(c.frame_id, rows[6].frame_idx)

    def test_candidates_sorted_best_first(self) -> None:
        rows = [_row(i, "v1", i + 1, i * 10) for i in range(6)]
        sub_scores = np.array(
            [[0.1], [0.9], [0.3], [0.5], [0.2], [0.05]], dtype=np.float32
        )  # single event, no path bounds
        candidates = stage2_event_candidates(rows, sub_scores, path=[2])
        scores = [c.score for c in candidates[0]]
        self.assertEqual(scores, sorted(scores, reverse=True))


class RunTrakeQueryIntegrationTests(unittest.TestCase):
    """End-to-end on a small synthetic corpus, no model/network required."""

    def _build_corpus(self) -> tuple[Corpus, dict[str, list[CorpusRow]]]:
        rng = np.random.default_rng(42)
        dim = 8
        rows: list[CorpusRow] = []
        blocks: list[np.ndarray] = []
        row_cursor = 0
        for v in range(8):
            video_id = f"v{v}"
            n_kf = 30
            block = rng.normal(size=(n_kf, dim)).astype(np.float32)
            block /= np.linalg.norm(block, axis=1, keepdims=True)
            for i in range(n_kf):
                rows.append(_row(row_cursor, video_id, i + 1, i * 10, shot_id=i))
                row_cursor += 1
            blocks.append(block)
        features = np.vstack(blocks)
        corpus = Corpus(features=features, rows=rows)
        return corpus, group_rows_by_video(corpus)

    def test_end_to_end_produces_valid_submission(self) -> None:
        from scripts.aic_trake import run_trake_query

        corpus, by_video = self._build_corpus()

        class FakeEncoder:
            def encode(self, texts: list[str]) -> np.ndarray:
                rng = np.random.default_rng(7)
                vecs = rng.normal(size=(len(texts), corpus.dim)).astype(np.float32)
                return vecs / np.linalg.norm(vecs, axis=1, keepdims=True)

        answers = run_trake_query(
            events=["e1", "e2", "e3", "e4"],
            encoder=FakeEncoder(),
            corpus=corpus,
            by_video=by_video,
            stage1_videos=8,
            hedge_second_video=True,
        )
        self.assertLessEqual(len(answers), 100)
        self.assertGreater(len(answers), 0)
        for a in answers:
            self.assertEqual(len(a.frame_ids), 4)

        # Round-trip through the real CSV export + validator.
        import csv
        import tempfile

        from backend.aic.submission import export_answers_aic_ranked_csv

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "sub.csv"
            export_answers_aic_ranked_csv({"t1": answers}, out)
            result = validate_aic_ranked_csv(str(out))
            self.assertTrue(result["valid"], result["errors"])
            with out.open(encoding="utf-8") as f:
                rows_out = list(csv.DictReader(f))
            self.assertEqual(len(rows_out), len(answers))

    def test_no_events_returns_empty(self) -> None:
        from scripts.aic_trake import run_trake_query

        corpus, by_video = self._build_corpus()

        class FakeEncoder:
            def encode(self, texts: list[str]) -> np.ndarray:
                return np.zeros((0, corpus.dim), dtype=np.float32)

        answers = run_trake_query([], FakeEncoder(), corpus, by_video)
        self.assertEqual(answers, [])

    def _run(self, **kwargs) -> list:
        """run_trake_query on the fixture corpus with a deterministic encoder."""
        from scripts.aic_trake import run_trake_query

        corpus, by_video = self._build_corpus()

        class FakeEncoder:
            def encode(self, texts: list[str]) -> np.ndarray:
                rng = np.random.default_rng(7)
                vecs = rng.normal(size=(len(texts), corpus.dim)).astype(np.float32)
                return vecs / np.linalg.norm(vecs, axis=1, keepdims=True)

        return run_trake_query(
            events=["e1", "e2", "e3", "e4"],
            encoder=FakeEncoder(),
            corpus=corpus,
            by_video=by_video,
            stage1_videos=8,
            hedge_second_video=True,
            **kwargs,
        )

    def test_hedge_video_defaults_are_the_old_primary_plus_hedge(self) -> None:
        """--hedge-videos/--min-slots-per-video must not move the default output.

        The generalised slot loop replaced a hard-coded ``ranked_videos[0]``
        plus ``ranked_videos[1]``. If the defaults are not exactly that, every
        previously measured TRAKE number silently becomes a different run.
        """
        baseline = self._run()
        explicit = self._run(hedge_videos=2, min_slots_per_video=0)
        self.assertEqual(
            [(a.video_id, tuple(a.frame_ids)) for a in baseline],
            [(a.video_id, tuple(a.frame_ids)) for a in explicit],
        )
        self.assertLessEqual(len({a.video_id for a in baseline}), 2)

    def test_reserve_reaches_videos_the_greedy_split_starves(self) -> None:
        """The reason the flag exists: rank 3+ gets zero slots without a reserve.

        On the real BTC set this is what keeps ``r1q04``'s correct video
        (``L26_V194``, DP rank 3) out of the submission entirely — the first
        two videos consume all 100 slots, so widening ``--stage1-videos``
        cannot help.
        """
        greedy = self._run(hedge_videos=4, min_slots_per_video=0)
        reserved = self._run(hedge_videos=4, min_slots_per_video=15)

        self.assertLessEqual(len({a.video_id for a in greedy}), 2)
        self.assertEqual(len({a.video_id for a in reserved}), 4)
        for answers in (greedy, reserved):
            self.assertLessEqual(len(answers), 100)
        # Every reserved video really gets its floor, not a token row.
        counts: dict[str, int] = {}
        for a in reserved:
            counts[a.video_id] = counts.get(a.video_id, 0) + 1
        self.assertTrue(all(n >= 15 for n in counts.values()), counts)

    def test_density_no_longer_silently_deletes_the_hedge(self) -> None:
        """--density inflates the primary until it eats all 100 slots.

        Measured on the BTC TRAKE set: ``--density 3`` collapsed every query
        from two videos to one (``runs/trake_dense.csv``), deleting the hedge
        that is the only defence against a wrong stage-1 winner. A reserve is
        what makes density and hedging composable.
        """
        no_reserve = self._run(density=3)
        with_reserve = self._run(density=3, hedge_videos=2, min_slots_per_video=20)
        self.assertEqual(len({a.video_id for a in no_reserve}), 1)
        self.assertEqual(len({a.video_id for a in with_reserve}), 2)

    def test_density_without_a_reserve_warns_that_it_is_deleting_the_hedge(self) -> None:
        """R7-04 (Codex F-TRK-001): two features that cancel must say so.

        ``--density 3`` and the hedge silently annihilated each other — the
        densified primary took all 100 slots, leaving one video per query on all
        7 BTC TRAKE queries, and the only runtime warning talked about
        interpolated frame ids. An operator reading the output had no way to know
        the protection against a wrong stage-1 winner had just been removed.
        """
        import subprocess

        repo_root = Path(__file__).resolve().parent.parent
        queries = repo_root / "tests" / "_trake_warn_queries.jsonl"
        try:
            queries.write_text('{"id": "t1", "events": ["a", "b"]}\n', encoding="utf-8")
            result = subprocess.run(
                [
                    sys.executable,
                    str(repo_root / "scripts" / "aic_trake.py"),
                    "--event",
                    "a",
                    "--density",
                    "3",
                    "--corpus-dir",
                    str(repo_root / "does_not_exist"),
                ],
                capture_output=True,
                text=True,
                cwd=repo_root,
            )
        finally:
            queries.unlink(missing_ok=True)

        # The corpus load fails right after the warnings print — which is the
        # point: the warning has to reach the operator before any work happens,
        # not after a 20-minute run.
        self.assertIn("deletes the hedge", result.stdout)
        self.assertIn("--min-slots-per-video 15", result.stdout)

    def test_density_with_a_reserve_does_not_warn(self) -> None:
        """The warning must be about the actual conflict, not about --density."""
        import subprocess

        repo_root = Path(__file__).resolve().parent.parent
        result = subprocess.run(
            [
                sys.executable,
                str(repo_root / "scripts" / "aic_trake.py"),
                "--event",
                "a",
                "--density",
                "3",
                "--min-slots-per-video",
                "15",
                "--corpus-dir",
                str(repo_root / "does_not_exist"),
            ],
            capture_output=True,
            text=True,
            cwd=repo_root,
        )

        self.assertNotIn("deletes the hedge", result.stdout)
        # The Q-05 provenance warning is unconditional and still fires.
        self.assertIn("interpolates frame_ids", result.stdout)

    def test_slot_budget_never_oversubscribes(self) -> None:
        from scripts.aic_trake import slot_budget

        self.assertEqual(slot_budget(0, 1, 0, 0), 100)
        self.assertEqual(slot_budget(0, 4, 0, 15), 55)
        self.assertEqual(slot_budget(1, 4, 54, 15), 16)
        self.assertEqual(slot_budget(3, 4, 85, 15), 15)
        # A video that has already been over-served asks for nothing, never
        # a negative budget that build_trake_answers would read as "no cap".
        self.assertEqual(slot_budget(1, 2, 100, 0), 0)
        self.assertEqual(slot_budget(1, 4, 100, 15), 0)


if __name__ == "__main__":
    unittest.main()
