"""Tests for the object-detection soft-boost pipeline (A6, Tier-1 data)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.corpus import Corpus, CorpusRow  # noqa: E402
from backend.aic.keyframe_map import KeyframeMap  # noqa: E402
from backend.aic.objects import (  # noqa: E402
    ObjectIndex,
    parse_object_labels,
    write_objects_meta,
)
from backend.aic.retrieval import object_boost, retrieve_candidates  # noqa: E402
from pipelines.build_aic_objects import build_objects_jsonl  # noqa: E402


def _detection(scores: list[float], entities: list[str]) -> dict:
    return {
        "detection_scores": [str(s) for s in scores],
        "detection_class_entities": entities,
        "detection_class_names": [f"/m/{i}" for i in range(len(entities))],
        "detection_boxes": [["0.1", "0.1", "0.2", "0.2"]] * len(entities),
        "detection_class_labels": [str(i) for i in range(len(entities))],
    }


class ParseObjectLabelsTests(unittest.TestCase):
    def test_filters_below_min_score(self) -> None:
        data = _detection([0.9, 0.1], ["Person", "Toy"])
        labels = parse_object_labels(data, min_score=0.3)
        self.assertEqual(labels, ("Person",))

    def test_sorted_best_first(self) -> None:
        data = _detection([0.5, 0.9, 0.3], ["Car", "Person", "Dog"])
        labels = parse_object_labels(data, min_score=0.3)
        self.assertEqual(labels, ("Person", "Car", "Dog"))

    def test_deduplicates_repeated_labels(self) -> None:
        data = _detection([0.9, 0.8, 0.7], ["Person", "Person", "Car"])
        labels = parse_object_labels(data, min_score=0.3)
        self.assertEqual(labels, ("Person", "Car"))

    def test_respects_top_n(self) -> None:
        data = _detection([0.9, 0.8, 0.7], ["A", "B", "C"])
        labels = parse_object_labels(data, min_score=0.0, top_n=2)
        self.assertEqual(len(labels), 2)

    def test_malformed_score_is_skipped_not_raised(self) -> None:
        data = {
            "detection_scores": ["not_a_number", "0.9"],
            "detection_class_entities": ["Ghost", "Person"],
        }
        labels = parse_object_labels(data, min_score=0.3)
        self.assertEqual(labels, ("Person",))

    def test_empty_detections_returns_empty(self) -> None:
        self.assertEqual(parse_object_labels({}), ())


class ObjectIndexTests(unittest.TestCase):
    def test_missing_file_returns_empty_index_not_raise(self) -> None:
        idx = ObjectIndex.load("does/not/exist.jsonl")
        self.assertEqual(len(idx), 0)
        self.assertEqual(idx.get("v1", 1), ())

    def _write_index(self, path: Path) -> None:
        with path.open("w", encoding="utf-8") as f:
            f.write(json.dumps({"video_id": "v1", "n": 5, "labels": ["Person", "Car"]}) + "\n")
            f.write(json.dumps({"video_id": "v2", "n": 1, "labels": ["Dog"]}) + "\n")

    def test_round_trip_with_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "objects.jsonl"
            self._write_index(path)
            write_objects_meta(path)  # the build pipeline does this automatically
            idx = ObjectIndex.load(path)
            self.assertEqual(idx.get("v1", 5), ("Person", "Car"))
            self.assertEqual(idx.get("v2", 1), ("Dog",))
            self.assertEqual(idx.get("v1", 6), ())  # n not present
            self.assertEqual(idx.videos_covered, frozenset({"v1", "v2"}))

    def test_missing_manifest_is_rejected_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "objects.jsonl"
            self._write_index(path)  # no write_objects_meta -> no sibling manifest
            with self.assertRaisesRegex(ValueError, "no integrity manifest"):
                ObjectIndex.load(path)
            # ...but an explicit opt-out still loads it, unverified.
            idx = ObjectIndex.load(path, verify_hash=False)
            self.assertEqual(idx.get("v1", 5), ("Person", "Car"))

    def test_tampered_file_is_rejected_by_sha_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "objects.jsonl"
            self._write_index(path)
            write_objects_meta(path)
            # Swap a label after the manifest was written -- the exact
            # stale-file/wrong-attribution failure the gate exists to catch.
            with path.open("w", encoding="utf-8") as f:
                f.write(json.dumps({"video_id": "v1", "n": 5, "labels": ["Boat"]}) + "\n")
                f.write(json.dumps({"video_id": "v2", "n": 1, "labels": ["Dog"]}) + "\n")
            with self.assertRaisesRegex(ValueError, "sha256 mismatch"):
                ObjectIndex.load(path)


class BuildObjectsJsonlTests(unittest.TestCase):
    def _write_map_keyframes(self, tmp: Path, video_id: str, n_keyframes: int) -> None:
        map_dir = tmp / "map-keyframes"
        map_dir.mkdir(parents=True, exist_ok=True)
        with (map_dir / f"{video_id}.csv").open("w", encoding="utf-8") as f:
            f.write("n,pts_time,fps,frame_idx\n")
            for n in range(1, n_keyframes + 1):
                f.write(f"{n},{n * 3.0},25.0,{n * 90}\n")

    def _write_objects(self, tmp: Path, video_id: str, n_to_entities: dict[int, list[str]]) -> None:
        video_dir = tmp / "objects" / video_id
        video_dir.mkdir(parents=True, exist_ok=True)
        for n, entities in n_to_entities.items():
            data = _detection([0.9] * len(entities), entities)
            (video_dir / f"{n:03d}.json").write_text(json.dumps(data), encoding="utf-8")

    def test_tolerates_missing_video_and_reports_coverage(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            self._write_map_keyframes(tmp, "v1", 3)
            self._write_map_keyframes(tmp, "v2", 2)  # no objects dir for v2
            self._write_objects(tmp, "v1", {1: ["Person"], 2: ["Car"], 3: ["Dog"]})

            kmap = KeyframeMap.load(tmp / "map-keyframes")
            out_path = tmp / "out" / "objects.jsonl"
            stats = build_objects_jsonl(kmap, tmp / "objects", out_path)

            self.assertEqual(stats["total_videos"], 2)
            self.assertEqual(stats["covered_videos"], 1)
            self.assertEqual(stats["missing_videos"], ["v2"])
            self.assertEqual(stats["keyframe_rows_written"], 3)

            idx = ObjectIndex.load(out_path)
            self.assertEqual(idx.get("v1", 1), ("Person",))
            self.assertEqual(idx.get("v2", 1), ())  # no crash, just absent

    def test_zero_padded_1indexed_filename_convention(self) -> None:
        # Real shipped data uses {n:03d}.json, 1-indexed -- verified against
        # BTC sample data (176/162/446 files exactly matching map-keyframes
        # row counts). This differs from the PDF's own 4-digit/0-indexed
        # example, so the loader must round-trip via int(stem), not a fixed
        # zero-pad+offset assumption.
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            self._write_map_keyframes(tmp, "v1", 1)
            self._write_objects(tmp, "v1", {1: ["Person"]})
            kmap = KeyframeMap.load(tmp / "map-keyframes")
            out_path = tmp / "objects.jsonl"
            build_objects_jsonl(kmap, tmp / "objects", out_path)
            idx = ObjectIndex.load(out_path)
            self.assertEqual(idx.get("v1", 1), ("Person",))


class ObjectBoostRetrievalTests(unittest.TestCase):
    def _row(self, row: int, video_id: str, n: int, frame_idx: int) -> CorpusRow:
        return CorpusRow(
            row=row,
            video_id=video_id,
            n=n,
            frame_idx=frame_idx,
            pts_time=frame_idx / 25.0,
            shot_id=row,
        )

    def test_object_boost_matches_this_keyframes_labels_only(self) -> None:
        idx = ObjectIndex(
            labels={("v1", 1): ("Person", "Car"), ("v1", 2): ("Dog",)},
            videos_covered=frozenset({"v1"}),
        )
        self.assertEqual(object_boost({"person"}, idx, "v1", 1), 1.0)
        self.assertEqual(object_boost({"person"}, idx, "v1", 2), 0.0)
        self.assertEqual(object_boost(set(), idx, "v1", 1), 0.0)

    def test_boost_never_removes_candidates_from_the_pool(self) -> None:
        rows = [self._row(0, "v1", 1, 100), self._row(1, "v1", 2, 200), self._row(2, "v2", 1, 50)]
        rng = np.random.default_rng(0)
        features = rng.normal(size=(3, 8)).astype(np.float32)
        features /= np.linalg.norm(features, axis=1, keepdims=True)
        corpus = Corpus(features=features, rows=rows)
        query_vec = features[0].copy()

        idx = ObjectIndex(labels={("v1", 1): ("Person",)}, videos_covered=frozenset({"v1"}))

        without = retrieve_candidates(query_vec, corpus, top_k=10, query_text="a person")
        with_objects = retrieve_candidates(
            query_vec, corpus, top_k=10, query_text="a person", objects=idx
        )
        self.assertEqual(
            {(c.video_id, c.frame_id) for c in without},
            {(c.video_id, c.frame_id) for c in with_objects},
        )

    def test_matching_object_label_boosts_rank(self) -> None:
        # Two near-identical-score rows; only one has a matching object label.
        rows = [self._row(0, "v1", 1, 100), self._row(1, "v2", 1, 50)]
        base = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float32)
        near = np.array([0.99, 0.01, 0.0, 0.0], dtype=np.float32)
        near /= np.linalg.norm(near)
        features = np.stack([near, near]).astype(np.float32)  # identical cosine score
        corpus = Corpus(features=features, rows=rows)

        idx = ObjectIndex(labels={("v1", 1): ("Motorbike",)}, videos_covered=frozenset({"v1"}))
        candidates = retrieve_candidates(
            base, corpus, top_k=10, query_text="a person riding a motorbike", objects=idx
        )
        self.assertEqual(candidates[0].video_id, "v1")

    def test_missing_objects_arg_behaves_as_before(self) -> None:
        rows = [self._row(0, "v1", 1, 100)]
        features = np.array([[1.0, 0.0]], dtype=np.float32)
        corpus = Corpus(features=features, rows=rows)
        query_vec = np.array([1.0, 0.0], dtype=np.float32)
        candidates = retrieve_candidates(query_vec, corpus, top_k=5, query_text="anything")
        self.assertEqual(len(candidates), 1)


if __name__ == "__main__":
    unittest.main()
