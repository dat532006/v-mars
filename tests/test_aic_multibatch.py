"""Tests for multi-batch manifest ingest (A7 fix for R-05)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.corpus import Corpus, CorpusRow, concat_corpora  # noqa: E402
from backend.aic.media_info import MediaInfoStore  # noqa: E402
from pipelines.build_aic_objects import build_objects_jsonl_from_manifest  # noqa: E402


def _row(row: int, video_id: str, n: int, frame_idx: int) -> CorpusRow:
    return CorpusRow(
        row=row, video_id=video_id, n=n, frame_idx=frame_idx, pts_time=frame_idx / 25.0, shot_id=row
    )


def _tiny_corpus(video_ids: list[str], dim: int = 4) -> Corpus:
    rows = [_row(i, vid, 1, i * 10) for i, vid in enumerate(video_ids)]
    features = np.eye(len(video_ids), dim, dtype=np.float32)
    return Corpus(features=features, rows=rows)


class ConcatCorporaTests(unittest.TestCase):
    def test_merges_rows_and_features_in_order(self) -> None:
        c1 = _tiny_corpus(["v1", "v2"])
        c2 = _tiny_corpus(["v3"])
        merged = concat_corpora([c1, c2])
        self.assertEqual(len(merged.rows), 3)
        self.assertEqual([r.video_id for r in merged.rows], ["v1", "v2", "v3"])
        self.assertEqual(merged.features.shape[0], 3)

    def test_renumbers_row_field_contiguously(self) -> None:
        c1 = _tiny_corpus(["v1", "v2"])
        c2 = _tiny_corpus(["v3"])
        merged = concat_corpora([c1, c2])
        self.assertEqual([r.row for r in merged.rows], [0, 1, 2])

    def test_raises_on_duplicate_video_id_across_batches(self) -> None:
        c1 = _tiny_corpus(["v1", "v2"])
        c2 = _tiny_corpus(["v2", "v3"])  # v2 collides
        with self.assertRaises(ValueError) as ctx:
            concat_corpora([c1, c2])
        self.assertIn("v2", str(ctx.exception))

    def test_single_corpus_passthrough(self) -> None:
        c1 = _tiny_corpus(["v1", "v2"])
        merged = concat_corpora([c1])
        self.assertEqual([r.video_id for r in merged.rows], ["v1", "v2"])

    def test_preserves_frame_idx_and_pts_time(self) -> None:
        c1 = _tiny_corpus(["v1"])
        c2 = _tiny_corpus(["v2"])
        merged = concat_corpora([c1, c2])
        self.assertEqual(merged.rows[0].frame_idx, 0)
        self.assertEqual(merged.rows[1].frame_idx, 0)  # second batch's own row 0


class MediaInfoStoreMultiDirTests(unittest.TestCase):
    def _write_info(self, path: Path, video_id: str, title: str) -> None:
        path.mkdir(parents=True, exist_ok=True)
        (path / f"{video_id}.json").write_text(
            json.dumps({"title": title, "watch_url": f"https://youtu.be/{video_id}"}),
            encoding="utf-8",
        )

    def test_single_dir_still_works(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "b1"
            self._write_info(d, "v1", "Batch 1 video")
            store = MediaInfoStore.load(d)
            self.assertEqual(store.get("v1").title, "Batch 1 video")

    def test_merges_across_multiple_dirs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d1 = Path(tmp) / "b1"
            d2 = Path(tmp) / "b2"
            self._write_info(d1, "v1", "Batch 1 video")
            self._write_info(d2, "v2", "Batch 2 video")
            store = MediaInfoStore.load([d1, d2])
            self.assertEqual(store.get("v1").title, "Batch 1 video")
            self.assertEqual(store.get("v2").title, "Batch 2 video")

    def test_missing_dir_in_list_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d1 = Path(tmp) / "b1"
            self._write_info(d1, "v1", "Batch 1 video")
            with self.assertRaises(FileNotFoundError):
                MediaInfoStore.load([d1, Path(tmp) / "does_not_exist"])


class BuildObjectsFromManifestTests(unittest.TestCase):
    def _write_map_keyframes(self, tmp: Path, name: str, video_id: str, n_keyframes: int) -> Path:
        map_dir = tmp / name / "map-keyframes"
        map_dir.mkdir(parents=True, exist_ok=True)
        with (map_dir / f"{video_id}.csv").open("w", encoding="utf-8") as f:
            f.write("n,pts_time,fps,frame_idx\n")
            for n in range(1, n_keyframes + 1):
                f.write(f"{n},{n * 3.0},25.0,{n * 90}\n")
        return map_dir

    def _write_objects(self, tmp: Path, name: str, video_id: str, entities: list[str]) -> Path:
        video_dir = tmp / name / "objects" / video_id
        video_dir.mkdir(parents=True, exist_ok=True)
        data = {
            "detection_scores": ["0.9"] * len(entities),
            "detection_class_entities": entities,
        }
        (video_dir / "001.json").write_text(json.dumps(data), encoding="utf-8")
        return tmp / name / "objects"

    def test_aggregates_stats_across_batches(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            map1 = self._write_map_keyframes(tmp, "b1", "v1", 1)
            objs1 = self._write_objects(tmp, "b1", "v1", ["Person"])
            map2 = self._write_map_keyframes(tmp, "b2", "v2", 1)
            objs2 = self._write_objects(tmp, "b2", "v2", ["Car"])

            manifest_rows = [
                {"batch_id": "b1", "map_keyframes_dir": str(map1), "objects_dir": str(objs1)},
                {"batch_id": "b2", "map_keyframes_dir": str(map2), "objects_dir": str(objs2)},
            ]
            out_path = tmp / "objects.jsonl"
            stats = build_objects_jsonl_from_manifest(manifest_rows, out_path)

            self.assertEqual(stats["total_videos"], 2)
            self.assertEqual(stats["covered_videos"], 2)
            self.assertEqual(stats["keyframe_rows_written"], 2)
            self.assertEqual(stats["missing_videos"], [])

            lines = out_path.read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(lines), 2)
            video_ids = {json.loads(line)["video_id"] for line in lines}
            self.assertEqual(video_ids, {"v1", "v2"})


class ManifestEmbedSpaceTests(unittest.TestCase):
    """--embed-space/--model-name must survive the multi-batch path.

    concat_corpora reads these off its *inputs*, so if the manifest builder
    drops them a so400m batch-2 build is stamped legacy CLIP in meta.json and
    the query tower silently mismatches.
    """

    def _write_batch(self, root: Path, batch_id: str, video_ids: list[str], dim: int = 4) -> dict:
        map_dir = root / batch_id / "map"
        feat_dir = root / batch_id / "features"
        map_dir.mkdir(parents=True)
        feat_dir.mkdir(parents=True)
        for vid in video_ids:
            (map_dir / f"{vid}.csv").write_text(
                "n,pts_time,fps,frame_idx\n1,0.0,25.0,0\n2,0.4,25.0,10\n", encoding="utf-8"
            )
            np.save(feat_dir / f"{vid}.npy", np.eye(2, dim, dtype=np.float32))
        return {
            "batch_id": batch_id,
            "map_keyframes_dir": str(map_dir),
            "features_dir": str(feat_dir),
        }

    def test_embed_space_and_model_name_reach_the_merged_corpus(self) -> None:
        from pipelines.build_aic_corpus import build_corpus_from_manifest

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows = [
                self._write_batch(root, "b1", ["L21_V001"]),
                self._write_batch(root, "b2", ["L31_V001"]),
            ]
            corpus = build_corpus_from_manifest(
                rows,
                model_name="google/siglip2-so400m-patch14-384",
                embed_space="siglip2-so400m-patch14-384",
            )

        self.assertEqual(corpus.embed_space, "siglip2-so400m-patch14-384")
        self.assertEqual(corpus.model_name, "google/siglip2-so400m-patch14-384")
        self.assertEqual([r.batch_id for r in corpus.rows], ["b1", "b1", "b2", "b2"])

    def test_defaults_still_produce_a_legacy_clip_corpus(self) -> None:
        from pipelines.build_aic_corpus import build_corpus_from_manifest

        with tempfile.TemporaryDirectory() as tmp:
            rows = [self._write_batch(Path(tmp), "b1", ["L21_V001"])]
            corpus = build_corpus_from_manifest(rows)

        self.assertEqual(corpus.embed_space, "")
        self.assertEqual(corpus.model_name, "")


class RealManifestFileTests(unittest.TestCase):
    """The manifest checked into the repo must parse and match KeyframeMap's own constant."""

    def test_manifest_has_expected_columns_and_batch1_row(self) -> None:
        from pipelines.build_aic_corpus import load_manifest

        manifest_path = Path(__file__).resolve().parent.parent / "data/manifests/aic_batches.csv"
        rows = load_manifest(manifest_path)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["batch_id"], "b1")
        self.assertEqual(
            set(rows[0].keys()),
            {"batch_id", "map_keyframes_dir", "features_dir", "media_info_dir", "objects_dir"},
        )


if __name__ == "__main__":
    unittest.main()
