"""Public VLM reranking entrypoint for W4."""

from __future__ import annotations

import copy
import time
from typing import Any

from backend.search import rerank_clip, rerank_model

VALID_MODES = {"frame", "clip"}
DEFAULT_TOP_K = 30
FUSION_WEIGHT = 0.7
VLM_WEIGHT = 0.3
MIN_CLIP_FRAMES = 3


def _normalize(values: list[float]) -> list[float]:
    """Min-max normalize values with W4 edge-case semantics."""
    if not values:
        return []
    if len(values) == 1:
        return [1.0]
    min_value = min(values)
    max_value = max(values)
    if max_value == min_value:
        return [0.5 for _ in values]
    return [(value - min_value) / (max_value - min_value) for value in values]


def _candidate_image_path(result: dict[str, Any]) -> str:
    return str(
        result.get("frame_path")
        or result.get("frame_url")
        or result.get("thumbnail_path")
        or result.get("thumbnail_url")
        or ""
    )


def _skip_meta(mode: str, warning: str) -> dict[str, Any]:
    return {
        "model_used": rerank_model.model_name(),
        "candidates_reranked": 0,
        "rerank_time_ms": 0,
        "rerank_mode": mode,
        "rerank_skipped": True,
        "warnings": [warning],
    }


def rerank_results(
    results: list[dict[str, Any]],
    query_text: str,
    rerank_mode: str = "frame",
    top_k: int = DEFAULT_TOP_K,
    enabled: bool = True,
) -> dict[str, Any]:
    """Rerank top_k candidates with VLM and return results plus meta.

    Skip-path preserves the original results object exactly. Active rerank works
    on copies, normalizes fusion and VLM scores in the reranked head, combines
    them with 0.7/0.3 weights, then re-ranks the head before appending tail.
    """
    mode = rerank_mode if rerank_mode in VALID_MODES else "frame"
    warnings: list[str] = []
    if rerank_mode not in VALID_MODES:
        warnings.append("invalid_rerank_mode_defaulted_to_frame")

    if not enabled:
        return {"results": results, "meta": _skip_meta(mode, "rerank_disabled")}
    if not rerank_model.vlm_available():
        return {"results": results, "meta": _skip_meta(mode, "vlm_unavailable")}

    start = time.perf_counter()
    limit = max(0, min(int(top_k), len(results)))
    head = [copy.deepcopy(item) for item in results[:limit]]
    tail = [copy.deepcopy(item) for item in results[limit:]]

    fusion_scores = [float(item.get("score") or 0.0) for item in head]
    vlm_scores: list[float] = []
    candidate_modes: list[str] = []

    for item in head:
        item_mode = mode
        if mode == "clip":
            paths = rerank_clip.clip_frame_paths(
                str(item.get("video_id") or ""), float(item.get("timestamp") or 0.0)
            )
            if len(paths) >= MIN_CLIP_FRAMES:
                vlm_score = rerank_model.score_clip(paths, query_text)
            else:
                warnings.append("clip_mode_downgraded")
                item_mode = "frame"
                vlm_score = rerank_model.score_frame(_candidate_image_path(item), query_text)
        else:
            vlm_score = rerank_model.score_frame(_candidate_image_path(item), query_text)
        vlm_scores.append(max(0.0, min(10.0, float(vlm_score))))
        candidate_modes.append(item_mode)

    fusion_norms = _normalize(fusion_scores)
    vlm_norms = _normalize(vlm_scores)
    for item, f_score, f_norm, v_score, v_norm, item_mode in zip(
        head, fusion_scores, fusion_norms, vlm_scores, vlm_norms, candidate_modes, strict=True
    ):
        final_score = FUSION_WEIGHT * f_norm + VLM_WEIGHT * v_norm
        channel_scores = dict(item.get("channel_scores") or {})
        channel_scores["vlm"] = v_norm
        item["channel_scores"] = channel_scores
        item["rerank"] = {
            "fusion_score": f_score,
            "fusion_normalized": f_norm,
            "vlm_score": v_score,
            "vlm_normalized": v_norm,
            "final_score": final_score,
            "mode": item_mode,
        }
        item["score"] = final_score

    head.sort(key=lambda item: float(item.get("score") or 0.0), reverse=True)
    output = head + tail
    for rank, item in enumerate(output, start=1):
        item["rank"] = rank

    elapsed_ms = int((time.perf_counter() - start) * 1000)
    return {
        "results": output,
        "meta": {
            "model_used": rerank_model.model_name(),
            "candidates_reranked": limit,
            "rerank_time_ms": elapsed_ms,
            "rerank_mode": mode,
            "rerank_skipped": False,
            "warnings": warnings,
        },
    }
