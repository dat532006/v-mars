"""Corpus & keyframe-map load-time integrity (P0-05, P2-01).

The build path already checked npy<->CSV row counts; these assert the *load*
path (the real trust boundary) fails closed on a corrupt/stale/mismatched
artifact instead of silently mis-mapping frame ids.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pytest

from backend.aic.corpus import (
    CORPUS_SCHEMA_VERSION,
    SHOT_COS_THRESHOLD,
    CorpusRow,
    load_corpus,
    save_corpus,
    shot_cos_threshold_for,
)
from backend.aic.corpus import Corpus as CorpusObj
from backend.aic.keyframe_map import parse_map_keyframes_csv


class ShotThresholdBySpaceTests(unittest.TestCase):
    """H2: a re-embedded space must not silently inherit the CLIP-tuned 0.80."""

    def test_so400m_has_a_distinct_calibrated_threshold(self) -> None:
        clip = shot_cos_threshold_for("openai-clip-vit-b32")
        so400m = shot_cos_threshold_for("siglip2-so400m-patch14-384")
        assert clip == SHOT_COS_THRESHOLD
        assert so400m != clip  # the whole point: geometry differs, so must the threshold

    def test_unknown_space_falls_back_to_clip_default(self) -> None:
        assert shot_cos_threshold_for("some-future-space") == SHOT_COS_THRESHOLD
        assert shot_cos_threshold_for("") == SHOT_COS_THRESHOLD


def _write_corpus(dir_: Path, n_feature_rows: int, row_dicts: list[dict]) -> None:
    dir_.mkdir(parents=True, exist_ok=True)
    np.save(dir_ / "features.npy", np.zeros((n_feature_rows, 512), dtype=np.float32))
    with (dir_ / "rows.jsonl").open("w", encoding="utf-8") as fh:
        for rd in row_dicts:
            fh.write(json.dumps(rd) + "\n")


def _row(row: int, n: int, video: str = "V1", frame: int | None = None) -> dict:
    return {
        "row": row,
        "video_id": video,
        "n": n,
        "frame_idx": frame if frame is not None else 100 * n,
        "pts_time": float(n),
        "shot_id": 0,
    }


class LoadCorpusIntegrityTests(unittest.TestCase):
    def test_roundtrip_ok(self) -> None:
        with TemporaryDirectory() as tmp:
            d = Path(tmp) / "corpus"
            rows = [
                CorpusRow(
                    row=i,
                    video_id="V1",
                    n=i + 1,
                    frame_idx=100 * (i + 1),
                    pts_time=float(i),
                    shot_id=0,
                )
                for i in range(3)
            ]
            save_corpus(CorpusObj(features=np.zeros((3, 512), dtype=np.float32), rows=rows), d)
            loaded = load_corpus(d, verify_hash=True)
            assert len(loaded.rows) == 3

    def test_feature_row_mismatch_raises(self) -> None:
        with TemporaryDirectory() as tmp:
            d = Path(tmp) / "corpus"
            _write_corpus(d, 2, [_row(0, 1)])  # 2 feature rows, 1 map row
            with pytest.raises(ValueError, match="mismatch"):
                load_corpus(d)

    def test_non_contiguous_row_index_raises(self) -> None:
        with TemporaryDirectory() as tmp:
            d = Path(tmp) / "corpus"
            _write_corpus(d, 2, [_row(0, 1), _row(5, 2)])  # row jumps 0 -> 5
            with pytest.raises(ValueError, match="not contiguous"):
                load_corpus(d)

    def test_duplicate_identity_raises(self) -> None:
        with TemporaryDirectory() as tmp:
            d = Path(tmp) / "corpus"
            _write_corpus(d, 2, [_row(0, 1), _row(1, 1)])  # same (V1, n=1) twice
            with pytest.raises(ValueError, match="duplicate"):
                load_corpus(d)

    def test_dim_mismatch_with_meta_raises(self) -> None:
        with TemporaryDirectory() as tmp:
            d = Path(tmp) / "corpus"
            _write_corpus(d, 1, [_row(0, 1)])
            (d / "meta.json").write_text(json.dumps({"dim": 999, "n_rows": 1}), encoding="utf-8")
            with pytest.raises(ValueError, match="dim mismatch"):
                load_corpus(d)

    def test_hash_mismatch_raises_by_default(self) -> None:
        with TemporaryDirectory() as tmp:
            d = Path(tmp) / "corpus"
            rows = [CorpusRow(row=0, video_id="V1", n=1, frame_idx=100, pts_time=0.0, shot_id=0)]
            save_corpus(CorpusObj(features=np.zeros((1, 512), dtype=np.float32), rows=rows), d)
            # Corrupt features after the hash was recorded.
            np.save(d / "features.npy", np.ones((1, 512), dtype=np.float32))
            with pytest.raises(ValueError, match="sha256"):
                load_corpus(d)

    def test_missing_meta_raises_with_rebuild_command(self) -> None:
        with TemporaryDirectory() as tmp:
            d = Path(tmp) / "corpus"
            _write_corpus(d, 1, [_row(0, 1)])

            with pytest.raises(ValueError, match=r"build_aic_corpus\.py --out"):
                load_corpus(d)

    def test_missing_hash_raises(self) -> None:
        with TemporaryDirectory() as tmp:
            d = Path(tmp) / "corpus"
            _write_corpus(d, 1, [_row(0, 1)])
            (d / "meta.json").write_text(
                json.dumps(
                    {
                        "schema_version": CORPUS_SCHEMA_VERSION,
                        "dim": 512,
                        "n_rows": 1,
                    }
                ),
                encoding="utf-8",
            )

            with pytest.raises(ValueError, match="features_sha256"):
                load_corpus(d)

    def test_schema_mismatch_raises_even_without_hash_verification(self) -> None:
        with TemporaryDirectory() as tmp:
            d = Path(tmp) / "corpus"
            _write_corpus(d, 1, [_row(0, 1)])
            (d / "meta.json").write_text(
                json.dumps(
                    {
                        "schema_version": CORPUS_SCHEMA_VERSION - 1,
                        "dim": 512,
                        "n_rows": 1,
                    }
                ),
                encoding="utf-8",
            )

            with pytest.raises(ValueError, match="schema_version"):
                load_corpus(d, verify_hash=False)

    def test_verify_hash_false_loads_legacy_artifact(self) -> None:
        with TemporaryDirectory() as tmp:
            d = Path(tmp) / "corpus"
            _write_corpus(d, 1, [_row(0, 1)])

            loaded = load_corpus(d, verify_hash=False)

            assert len(loaded.rows) == 1


class KeyframeMapValidationTests(unittest.TestCase):
    def _write_csv(self, path: Path, rows: list[tuple]) -> None:
        lines = ["n,pts_time,fps,frame_idx"]
        lines += [f"{n},{pts},{fps},{fidx}" for (n, pts, fps, fidx) in rows]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def test_valid_csv_ok(self) -> None:
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "V1.csv"
            self._write_csv(p, [(1, 0.0, 25.0, 100), (2, 1.0, 25.0, 200)])
            vk = parse_map_keyframes_csv(p, "V1")
            assert len(vk) == 2

    def test_duplicate_n_raises(self) -> None:
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "V1.csv"
            self._write_csv(p, [(1, 0.0, 25.0, 100), (1, 1.0, 25.0, 200)])
            with pytest.raises(ValueError, match="contiguous"):
                parse_map_keyframes_csv(p, "V1")

    def test_gap_in_n_raises(self) -> None:
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "V1.csv"
            self._write_csv(p, [(1, 0.0, 25.0, 100), (3, 1.0, 25.0, 200)])
            with pytest.raises(ValueError, match="contiguous"):
                parse_map_keyframes_csv(p, "V1")

    def test_frame_idx_decreasing_raises(self) -> None:
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "V1.csv"
            self._write_csv(p, [(1, 0.0, 25.0, 200), (2, 1.0, 25.0, 100)])
            with pytest.raises(ValueError, match="decreases"):
                parse_map_keyframes_csv(p, "V1")

    def test_duplicate_frame_idx_tolerated_and_counted(self) -> None:
        # Real batch-1 data: 192/873 videos have adjacent keyframes sharing a
        # frame_idx (two frames rounding to the same original-frame index). A
        # strictly-increasing rule wrongly rejected ~22% of the shipped corpus;
        # non-decreasing is the correct invariant, and duplicates are surfaced.
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "V1.csv"
            self._write_csv(p, [(1, 0.0, 30.0, 0), (2, 0.03, 30.0, 0), (3, 4.0, 30.0, 120)])
            vk = parse_map_keyframes_csv(p, "V1")
            self.assertEqual(len(vk), 3)
            self.assertEqual(vk.duplicate_frames, 1)
            self.assertEqual(vk.frame_idx_for_n(2), 0)

    def test_inconsistent_fps_raises(self) -> None:
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "V1.csv"
            self._write_csv(p, [(1, 0.0, 25.0, 100), (2, 1.0, 30.0, 200)])
            with pytest.raises(ValueError, match="fps"):
                parse_map_keyframes_csv(p, "V1")


if __name__ == "__main__":
    unittest.main()
