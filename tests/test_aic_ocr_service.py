"""Opt-in service/API routing, gate-off parity, and explicit degradation."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.aic.corpus import Corpus, CorpusRow, save_corpus
from backend.aic.ocr_index import OcrSearchConfig
from backend.aic.service import AicSearchService, ArmSpec
from backend.api import aic_routes
from backend.api.aic_models import AicSearchRequest


class _Encoder:
    embed_space = "openai-clip-vit-b32"
    handles_vietnamese = True
    max_content_tokens = 64

    def encode_one(self, _text: str) -> np.ndarray:
        return np.array([1.0, 0.0], dtype=np.float32)

    def encode(self, texts: list[str]) -> np.ndarray:
        return np.stack([self.encode_one(text) for text in texts])

    def count_tokens(self, text: str) -> int:
        return len(text.split())


def _write_ocr(
    tmp_path: Path, rows: list[CorpusRow], *, wrong_sha: bool = False
) -> tuple[str, str]:
    artifact = tmp_path / "ocr_keyframes.jsonl"
    payload = []
    for row in rows:
        text = "GIÁ HIỂN THỊ 15.562 MAZUT" if row.row == len(rows) - 1 else ""
        payload.append(
            {
                "video_id": row.video_id,
                "n": row.n,
                "frame_idx": row.frame_idx,
                "text": text,
                "conf": 0.95 if text else None,
                "n_boxes": 2 if text else 0,
            }
        )
    artifact.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in payload) + "\n",
        encoding="utf-8",
    )
    sha = hashlib.sha256(artifact.read_bytes()).hexdigest()
    meta = tmp_path / "ocr_meta.json"
    meta.write_text(
        json.dumps(
            {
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
                "total_expected_keyframes": len(rows),
                "total_got": len(rows),
                "total_nonempty": 1,
                "total_errors": 0,
                "complete": True,
                "sha256": {"ocr_keyframes.jsonl": "0" * 64 if wrong_sha else sha},
            }
        ),
        encoding="utf-8",
    )
    return str(artifact), str(meta)


@pytest.fixture
def ocr_service(tmp_path: Path, monkeypatch) -> AicSearchService:
    rows = [
        CorpusRow(
            row=i,
            video_id="V1" if i < 3 else "V2",
            n=(i % 3) + 1,
            frame_idx=100 + i * 100,
            pts_time=float(i),
            shot_id=i,
        )
        for i in range(6)
    ]
    features = np.array(
        [[1.0 - i * 0.1, i * 0.1] for i in range(len(rows))],
        dtype=np.float32,
    )
    corpus_dir = tmp_path / "corpus"
    save_corpus(
        Corpus(
            features=features,
            rows=rows,
            embed_space="openai-clip-vit-b32",
            model_name="fixture",
        ),
        corpus_dir,
    )
    media_dir = tmp_path / "media"
    media_dir.mkdir()
    for video in ("V1", "V2"):
        (media_dir / f"{video}.json").write_text(
            json.dumps(
                {
                    "author": "fixture",
                    "description": "fixture",
                    "keywords": "[]",
                    "length": 100,
                    "publish_date": "01/01/2026",
                    "thumbnail_url": "",
                    "title": video,
                    "watch_url": "",
                }
            ),
            encoding="utf-8",
        )
    artifact, meta = _write_ocr(tmp_path, rows)
    artifact_sha = hashlib.sha256(Path(artifact).read_bytes()).hexdigest()
    monkeypatch.setattr("backend.aic.service.build_encoder", lambda _kind, _corpus: _Encoder())
    return AicSearchService(
        arms=(
            ArmSpec(
                name="arm2",
                label="fixture VI",
                corpus_dir=str(corpus_dir),
                query_source="vi",
                lexical_source="vi",
            ),
        ),
        media_dir=str(media_dir),
        ocr_artifact_path=artifact,
        ocr_meta_path=meta,
        ocr_config=OcrSearchConfig(
            top_k=10,
            weight=2.0,
            max_per_video=None,
            max_per_shot=None,
            target_arm="arm2",
            expected_artifact_sha256=artifact_sha,
        ),
    )


def test_gate_off_flag_is_exact_ranking_snapshot_input_and_no_artifact_load(ocr_service) -> None:
    baseline = ocr_service.search(
        query_vi="hình ảnh giáo viên",
        query_id="query-p1-13-kis",
        top=5,
    )
    flagged = ocr_service.search(
        query_vi="hình ảnh giáo viên",
        query_id="query-p1-13-kis",
        top=5,
        enable_ocr=True,
    )

    assert flagged.fused == baseline.fused
    assert flagged.warnings == baseline.warnings
    assert flagged.ocr_provenance is None
    assert flagged.ocr_evidence == {}
    assert ocr_service._ocr_index is None


def test_gate_on_widens_target_arm_and_binds_evidence(ocr_service) -> None:
    outcome = ocr_service.search(
        query_vi="giá hiển thị 15.562 mazut",
        query_id="query-p1-12-kis",
        top=5,
        enable_ocr=True,
    )

    assert outcome.fused[0].item == ("V2", "600")
    assert outcome.ocr_provenance is not None
    assert outcome.ocr_provenance["ocr_enabled"] is True
    assert outcome.ocr_provenance["ocr_artifact_complete"] is True
    assert outcome.ocr_provenance["ocr_artifact_sha256"]
    evidence = outcome.ocr_evidence[("V2", 600)]
    assert evidence["ocr_text"] == "GIÁ HIỂN THỊ 15.562 MAZUT"
    assert evidence["candidate_video_id"] == "V2"
    assert evidence["candidate_frame_idx"] == 600
    assert evidence["visual_score"] == pytest.approx(0.5)
    assert [(item["source_video_id"], item["source_n"]) for item in evidence["occurrences"]] == [
        ("V2", 3)
    ]
    assert evidence["occurrences"][0]["ocr_rank"] == 1
    assert any("NON-STANDARD experiment" in warning for warning in outcome.warnings)


def test_corrupt_artifact_is_explicitly_degraded_without_silent_ocr(ocr_service) -> None:
    meta_path = Path(ocr_service.ocr_meta_path)
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta["sha256"]["ocr_keyframes.jsonl"] = "0" * 64
    meta_path.write_text(json.dumps(meta), encoding="utf-8")

    outcome = ocr_service.search(
        query_vi="giá hiển thị",
        query_id="query-p1-12-kis",
        top=5,
        enable_ocr=True,
    )

    assert outcome.degraded is True
    assert outcome.ocr_provenance is not None
    assert outcome.ocr_provenance["ocr_enabled"] is False
    assert outcome.ocr_evidence == {}
    assert any("effective OCR disabled" in warning for warning in outcome.warnings)


def test_api_returns_provenance_evidence_and_snapshot_binding(ocr_service, monkeypatch) -> None:
    import backend.aic_app as aic_app

    monkeypatch.setenv("AIC_WARMUP", "0")
    monkeypatch.setenv("AIC_DIVERSIFY", "0")
    monkeypatch.setenv("AIC_CENTER_MAX_RANK", "0")
    monkeypatch.setattr(aic_app, "WARMUP_ON_STARTUP", False)
    aic_routes.set_service(ocr_service)
    try:
        with TestClient(aic_app.app) as client:
            body = client.post(
                "/api/aic/search",
                json={
                    "query_vi": "giá hiển thị 15.562 mazut",
                    "query_id": "query-p1-12-kis",
                    "query_type": "kis",
                    "arms": ["arm2"],
                    "top": 5,
                    "experimental_ocr": True,
                },
            ).json()
            baseline = client.post(
                "/api/aic/search",
                json={
                    "query_vi": "giá hiển thị 15.562 mazut",
                    "query_id": "query-p1-12-kis",
                    "query_type": "kis",
                    "arms": ["arm2"],
                    "top": 5,
                },
            ).json()
            disabled_payload = {
                "query_vi": "hình ảnh giáo viên",
                "query_id": "query-p1-13-kis",
                "query_type": "kis",
                "arms": ["arm2"],
                "top": 5,
            }
            disabled = client.post("/api/aic/search", json=disabled_payload).json()
            disabled_flagged = client.post(
                "/api/aic/search",
                json={**disabled_payload, "experimental_ocr": True},
            ).json()
    finally:
        aic_routes.set_service(None)

    assert body["ocr_provenance"]["ocr_enabled"] is True
    assert body["results"][0]["ocr_evidence"]["ocr_n_boxes"] == 2
    assert body["results"][0]["ocr_evidence"]["visual_score"] == pytest.approx(0.5)
    assert body["results"][0]["ocr_evidence"]["occurrences"][0]["source_n"] == 3
    assert body["snapshot_id"] != baseline["snapshot_id"]
    assert disabled_flagged["snapshot_id"] == disabled["snapshot_id"]
    assert disabled_flagged["results"] == disabled["results"]
    assert disabled_flagged["ocr_provenance"] is None


def test_trake_rejects_the_ocr_experiment_flag() -> None:
    with pytest.raises(ValueError, match="experimental_ocr"):
        AicSearchRequest.model_validate(
            {
                "query_type": "trake",
                "events": ["one", "two"],
                "experimental_ocr": True,
            }
        )
