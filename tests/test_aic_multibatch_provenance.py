"""Multi-batch provenance & collision handling (NEW-4, P2-03, P2-04)."""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pytest

from backend.aic.corpus import Corpus, CorpusRow, concat_corpora, load_corpus, save_corpus
from backend.aic.media_info import MediaInfoStore
from pipelines.build_aic_objects import build_objects_jsonl_from_manifest


class BatchIdProvenanceTests(unittest.TestCase):
    def test_batch_id_defaults_empty_and_roundtrips(self) -> None:
        with TemporaryDirectory() as tmp:
            d = Path(tmp) / "corpus"
            rows = [CorpusRow(row=0, video_id="V1", n=1, frame_idx=100, pts_time=0.0, shot_id=0)]
            save_corpus(Corpus(features=np.zeros((1, 512), dtype=np.float32), rows=rows), d)
            loaded = load_corpus(d)
            assert loaded.rows[0].batch_id == ""

    def test_concat_preserves_batch_id(self) -> None:
        c1 = Corpus(
            features=np.zeros((1, 4), dtype=np.float32),
            rows=[
                CorpusRow(
                    row=0, video_id="V1", n=1, frame_idx=10, pts_time=0.0, shot_id=0, batch_id="b1"
                )
            ],
        )
        c2 = Corpus(
            features=np.zeros((1, 4), dtype=np.float32),
            rows=[
                CorpusRow(
                    row=0, video_id="V2", n=1, frame_idx=10, pts_time=0.0, shot_id=0, batch_id="b2"
                )
            ],
        )
        merged = concat_corpora([c1, c2])
        assert [r.batch_id for r in merged.rows] == ["b1", "b2"]

    def test_meta_records_batches(self) -> None:
        with TemporaryDirectory() as tmp:
            d = Path(tmp) / "corpus"
            rows = [
                CorpusRow(
                    row=0, video_id="V1", n=1, frame_idx=10, pts_time=0.0, shot_id=0, batch_id="b1"
                ),
                CorpusRow(
                    row=1, video_id="V2", n=1, frame_idx=20, pts_time=0.0, shot_id=0, batch_id="b2"
                ),
            ]
            meta = save_corpus(Corpus(features=np.zeros((2, 512), dtype=np.float32), rows=rows), d)
            assert meta["batches"] == ["b1", "b2"]


class MediaInfoCollisionTests(unittest.TestCase):
    def _write(self, d: Path, vid: str, title: str) -> None:
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{vid}.json").write_text(json.dumps({"title": title}), encoding="utf-8")

    def test_duplicate_video_id_across_dirs_raises(self) -> None:
        with TemporaryDirectory() as tmp:
            d1, d2 = Path(tmp) / "b1", Path(tmp) / "b2"
            self._write(d1, "V1", "first")
            self._write(d2, "V1", "second")  # collision
            with pytest.raises(ValueError, match="duplicate video_id"):
                MediaInfoStore.load([d1, d2])

    def test_corrupt_file_is_counted_not_fatal(self) -> None:
        with TemporaryDirectory() as tmp:
            d = Path(tmp) / "b1"
            d.mkdir()
            (d / "V1.json").write_text(json.dumps({"title": "ok"}), encoding="utf-8")
            (d / "V2.json").write_text("{ this is not json", encoding="utf-8")
            store = MediaInfoStore.load(d)
            assert store.get("V1") is not None
            assert len(store.corrupt_files) == 1


class ObjectUnknownOrdinalTests(unittest.TestCase):
    def _map(self, tmp: Path, name: str, vid: str, n_kf: int) -> Path:
        d = tmp / name / "map-keyframes"
        d.mkdir(parents=True, exist_ok=True)
        with (d / f"{vid}.csv").open("w", encoding="utf-8") as f:
            f.write("n,pts_time,fps,frame_idx\n")
            for n in range(1, n_kf + 1):
                f.write(f"{n},{n * 3.0},25.0,{n * 90}\n")
        return d

    def _objects(self, tmp: Path, name: str, vid: str, stems: list[str]) -> Path:
        vd = tmp / name / "objects" / vid
        vd.mkdir(parents=True, exist_ok=True)
        for stem in stems:
            (vd / f"{stem}.json").write_text(
                json.dumps({"detection_scores": ["0.9"], "detection_class_entities": ["Person"]}),
                encoding="utf-8",
            )
        return tmp / name / "objects"

    def test_unknown_ordinal_counted_separately(self) -> None:
        with TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            m = self._map(tmp, "b1", "v1", 2)  # valid ordinals: 1, 2
            o = self._objects(tmp, "b1", "v1", ["001", "099"])  # 099 not in map
            manifest = [{"batch_id": "b1", "map_keyframes_dir": str(m), "objects_dir": str(o)}]
            stats = build_objects_jsonl_from_manifest(manifest, tmp / "out.jsonl")
            assert stats["unknown_ordinals"] == 1
            assert stats["keyframe_rows_written"] == 1  # only the valid ordinal


if __name__ == "__main__":
    unittest.main()
