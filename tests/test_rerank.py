from __future__ import annotations

from unittest.mock import patch

from backend.search.rerank import _normalize, rerank_results
from backend.search.rerank_clip import clip_frame_paths


def _result(frame_id: str, score: float, rank: int) -> dict:
    return {
        "frame_id": frame_id,
        "video_id": "video_001",
        "timestamp": float(rank),
        "rank": rank,
        "score": score,
        "frame_url": f"/frames/{frame_id}.jpg",
        "thumbnail_url": f"/thumbs/{frame_id}.jpg",
        "channel_scores": {"openclip": score, "vlm": None},
        "evidence": {"source": frame_id},
    }


def test_skip_when_disabled() -> None:
    results = [_result("f1", 0.9, 1)]
    out = rerank_results(results, "xe đỏ", enabled=False)
    assert out["meta"]["rerank_skipped"] is True
    assert out["meta"]["warnings"] == ["rerank_disabled"]
    assert out["results"] is results
    assert out["results"] == results


def test_skip_when_vlm_unavailable() -> None:
    results = [_result("f1", 0.9, 1)]
    with patch("backend.search.rerank.rerank_model.vlm_available", return_value=False):
        out = rerank_results(results, "xe đỏ", enabled=True)
    assert out["meta"]["rerank_skipped"] is True
    assert "vlm_unavailable" in out["meta"]["warnings"]
    assert out["results"] is results


def test_invalid_mode_defaults_to_frame() -> None:
    results = [_result("f1", 0.9, 1)]
    with (
        patch("backend.search.rerank.rerank_model.vlm_available", return_value=True),
        patch("backend.search.rerank.rerank_model.score_frame", return_value=5.0),
        patch("backend.search.rerank.rerank_model.model_name", return_value="mock-vlm"),
    ):
        out = rerank_results(results, "xe đỏ", rerank_mode="bogus")
    assert out["meta"]["rerank_mode"] == "frame"
    assert "invalid_rerank_mode_defaulted_to_frame" in out["meta"]["warnings"]


def test_normalize_edge_cases() -> None:
    assert _normalize([7.0]) == [1.0]
    assert _normalize([2.0, 2.0, 2.0]) == [0.5, 0.5, 0.5]
    assert _normalize([0.0, 0.5, 1.0]) == [0.0, 0.5, 1.0]


def test_final_score_combination_frame_mode() -> None:
    results = [_result("high_fusion", 1.0, 1), _result("high_vlm", 0.0, 2)]
    with (
        patch("backend.search.rerank.rerank_model.vlm_available", return_value=True),
        patch("backend.search.rerank.rerank_model.score_frame", side_effect=[0.0, 10.0]),
    ):
        out = rerank_results(results, "query", rerank_mode="frame", top_k=2)

    by_id = {item["frame_id"]: item for item in out["results"]}
    assert by_id["high_fusion"]["rerank"]["final_score"] == 0.7
    assert by_id["high_vlm"]["rerank"]["final_score"] == 0.3
    assert out["results"][0]["frame_id"] == "high_fusion"
    assert out["results"][1]["frame_id"] == "high_vlm"


def test_clip_mode_downgrades_when_not_enough_frames() -> None:
    results = [_result("f1", 0.9, 1)]
    with (
        patch("backend.search.rerank.rerank_model.vlm_available", return_value=True),
        patch("backend.search.rerank.rerank_clip.clip_frame_paths", return_value=["one.jpg"]),
        patch("backend.search.rerank.rerank_model.score_frame", return_value=8.0),
    ):
        out = rerank_results(results, "query", rerank_mode="clip")
    assert "clip_mode_downgraded" in out["meta"]["warnings"]
    assert out["results"][0]["rerank"]["mode"] == "frame"


def test_top_k_pass_through_unchanged() -> None:
    results = [_result(f"f{i}", 1.0 - i * 0.1, i + 1) for i in range(5)]
    tail_before = [item.copy() for item in results[2:]]
    with (
        patch("backend.search.rerank.rerank_model.vlm_available", return_value=True),
        patch("backend.search.rerank.rerank_model.score_frame", side_effect=[10.0, 0.0]),
    ):
        out = rerank_results(results, "query", top_k=2)

    assert out["meta"]["candidates_reranked"] == 2
    tail_after = out["results"][2:]
    assert len(tail_after) == 3
    for offset, (before, after) in enumerate(zip(tail_before, tail_after, strict=True), start=3):
        expected = before.copy()
        expected["rank"] = offset
        assert after == expected


def test_clip_frame_paths_returns_list() -> None:
    assert clip_frame_paths("__video_not_exists__", 0.0) == []
