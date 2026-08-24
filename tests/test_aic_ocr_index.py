"""Fail-closed artifact and deterministic ranking contracts for T3.2 OCR."""

from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from pathlib import Path

import pytest

from backend.aic.corpus import CorpusRow
from backend.aic.ocr_index import OcrIndex, OcrIndexError, OcrSearchConfig


def _row(row: int, video: str, n: int, frame: int, shot: int) -> CorpusRow:
    return CorpusRow(
        row=row,
        video_id=video,
        n=n,
        frame_idx=frame,
        pts_time=float(n),
        shot_id=shot,
    )


@pytest.fixture
def artifact(tmp_path: Path):
    rows = [
        _row(0, "V1", 1, 100, 1),
        _row(1, "V1", 2, 100, 1),  # distinct OCR n, same final frame
        _row(2, "V1", 3, 300, 2),
        _row(3, "V2", 1, 400, 1),
    ]
    payload = [
        {
            "video_id": "V1",
            "n": 1,
            "frame_idx": 100,
            "text": "giá mazut 15.562",
            "conf": 0.9,
            "n_boxes": 2,
        },
        {
            "video_id": "V1",
            "n": 2,
            "frame_idx": 100,
            "text": "mazut mazut 15.562",
            "conf": 0.8,
            "n_boxes": 3,
        },
        {"video_id": "V1", "n": 3, "frame_idx": 300, "text": "", "conf": None, "n_boxes": 0},
        {"video_id": "V2", "n": 1, "frame_idx": 400, "text": "gia dien", "conf": 0.7, "n_boxes": 1},
    ]
    artifact_path = tmp_path / "ocr_keyframes.jsonl"
    artifact_path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in payload) + "\n",
        encoding="utf-8",
    )
    sha = hashlib.sha256(artifact_path.read_bytes()).hexdigest()
    meta = {
        "engine": "fixture-ocr",
        "recognizer_strategy": "cascade",
        "schema": {
            "video_id": "str",
            "n": "int",
            "frame_idx": "int",
            "text": "str",
            "conf": "float|null",
            "n_boxes": "int",
        },
        "videos_available": 2,
        "videos_completed": 2,
        "total_expected_keyframes": 4,
        "total_got": 4,
        "total_nonempty": 3,
        "total_errors": 0,
        "complete": True,
        "sha256": {"ocr_keyframes.jsonl": sha},
    }
    meta_path = tmp_path / "ocr_meta.json"
    meta_path.write_text(json.dumps(meta), encoding="utf-8")
    return rows, payload, artifact_path, meta, meta_path


def _rewrite(path: Path, rows: list[dict], meta_path: Path, meta: dict) -> None:
    path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )
    updated = dict(meta)
    updated["sha256"] = {"ocr_keyframes.jsonl": hashlib.sha256(path.read_bytes()).hexdigest()}
    meta_path.write_text(json.dumps(updated), encoding="utf-8")


def test_load_resolves_source_identity_and_search_folds_accents(artifact) -> None:
    rows, _, artifact_path, _, meta_path = artifact
    index = OcrIndex.load(artifact_path, meta_path, rows)

    hits = index.search(
        "GIÁ MAZUT 15.562",
        OcrSearchConfig(top_k=10, max_per_video=None, max_per_shot=None),
    )

    assert len(index) == 4
    assert index.identity.rows == 4
    assert index.identity.nonempty == 3
    # Candidate aggregation stays one-per-final-frame, but neither source is lost.
    assert [hit.final_identity for hit in hits].count(("V1", 100)) == 1
    # n=1 covers the extra query term ``giá`` and therefore wins max aggregation.
    assert hits[0].record.n == 1
    assert hits[0].row is rows[0]
    assert [item.record.n for item in hits[0].source_occurrences] == [1, 2]
    assert [item.rank for item in hits[0].source_occurrences] == [1, 2]
    assert hits[0].score == hits[0].source_occurrences[0].score


def test_video_and_shot_bounds_are_explicit(artifact) -> None:
    rows, _, artifact_path, _, meta_path = artifact
    index = OcrIndex.load(artifact_path, meta_path, rows)
    unbounded = OcrSearchConfig(top_k=10, max_per_video=None, max_per_shot=None)
    bounded = replace(unbounded, max_per_video=1, max_per_shot=1)

    assert len(index.search("gia mazut dien", unbounded)) == 2
    assert len(index.search("gia mazut dien", bounded)) == 2  # one from each video
    assert "max_by_final_frame_v1" in bounded.score_config


def test_empty_and_oov_queries_return_no_hits(artifact) -> None:
    rows, _, artifact_path, _, meta_path = artifact
    index = OcrIndex.load(artifact_path, meta_path, rows)
    config = OcrSearchConfig()

    assert index.search("", config) == []
    assert index.search("khong-co-trong-index", config) == []


def test_missing_incomplete_and_wrong_hash_fail_closed(artifact, tmp_path: Path) -> None:
    rows, _, artifact_path, meta, meta_path = artifact
    with pytest.raises(OcrIndexError, match="artifact missing"):
        OcrIndex.load(tmp_path / "missing.jsonl", meta_path, rows)

    meta["complete"] = False
    meta_path.write_text(json.dumps(meta), encoding="utf-8")
    with pytest.raises(OcrIndexError, match="not complete"):
        OcrIndex.load(artifact_path, meta_path, rows)

    meta["complete"] = True
    meta["sha256"] = {"ocr_keyframes.jsonl": "0" * 64}
    meta_path.write_text(json.dumps(meta), encoding="utf-8")
    with pytest.raises(OcrIndexError, match="SHA256 mismatch"):
        OcrIndex.load(artifact_path, meta_path, rows)


def test_independent_authority_pin_rejects_joint_meta_and_artifact_drift(artifact) -> None:
    rows, _, artifact_path, _, meta_path = artifact

    with pytest.raises(OcrIndexError, match="configured authority"):
        OcrIndex.load(
            artifact_path,
            meta_path,
            rows,
            expected_sha256="0" * 64,
        )


def test_metadata_schema_mismatch_fails_closed(artifact) -> None:
    rows, _, artifact_path, meta, meta_path = artifact
    meta["schema"].pop("n_boxes")
    meta_path.write_text(json.dumps(meta), encoding="utf-8")

    with pytest.raises(OcrIndexError, match="schema fields mismatch"):
        OcrIndex.load(artifact_path, meta_path, rows)


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        (lambda payload: payload.append(dict(payload[0])), "duplicate OCR primary"),
        (lambda payload: payload[0].update(frame_idx=101), "frame mismatch"),
        (lambda payload: payload[0].update(extra="leak"), "fields mismatch"),
    ],
)
def test_row_corruption_fails_closed(artifact, mutation, message: str) -> None:
    rows, payload, artifact_path, meta, meta_path = artifact
    mutation(payload)
    meta["total_expected_keyframes"] = len(payload)
    meta["total_got"] = len(payload)
    meta["total_nonempty"] = sum(bool(row["text"].strip()) for row in payload)
    _rewrite(artifact_path, payload, meta_path, meta)

    with pytest.raises(OcrIndexError, match=message):
        OcrIndex.load(artifact_path, meta_path, rows)


def test_missing_authoritative_coverage_fails_closed(artifact) -> None:
    rows, payload, artifact_path, meta, meta_path = artifact
    payload.pop()
    meta["total_expected_keyframes"] = 3
    meta["total_got"] = 3
    meta["total_nonempty"] = 2
    _rewrite(artifact_path, payload, meta_path, meta)

    with pytest.raises(OcrIndexError, match="coverage mismatch"):
        OcrIndex.load(artifact_path, meta_path, rows)
