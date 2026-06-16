"""Score fusion utilities for hybrid retrieval."""

from __future__ import annotations

import json
import logging
from copy import deepcopy
from pathlib import Path
from typing import Any

DEFAULT_RRF_K = 60
_REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_WEIGHT_CONFIG = str(_REPO_ROOT / "configs" / "fusion_weights.w4.json")

logger = logging.getLogger("vmars.fusion")

_BOOST_CHANNELS = {
    "boost_visual": ("openclip", "siglip"),
    "boost_ocr": ("ocr",),
    "boost_asr": ("asr",),
    "boost_object": ("object",),
}


def rrf(ranked_lists: list[list[str]], k: int = DEFAULT_RRF_K) -> list[tuple[str, float]]:
    """Fuse ranked document id lists with reciprocal rank fusion."""
    scores: dict[str, float] = {}
    for ranked_list in ranked_lists:
        seen_in_list: set[str] = set()
        for rank, doc_id in enumerate(ranked_list, start=1):
            if not doc_id or doc_id in seen_in_list:
                continue
            seen_in_list.add(doc_id)
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda item: (-item[1], item[0]))


def _merge_evidence(target: dict[str, Any], incoming: dict[str, Any]) -> None:
    target_evidence = target.setdefault("evidence", {})
    incoming_evidence = incoming.get("evidence") or {}
    for key, value in incoming_evidence.items():
        if isinstance(value, list):
            target_evidence.setdefault(key, [])
            target_evidence[key].extend(deepcopy(value))
        elif key not in target_evidence:
            target_evidence[key] = deepcopy(value)


def _best_rank(item: dict[str, Any]) -> int:
    ranks = item.get("_best_rank") or {}
    return min(ranks.values()) if ranks else 999_999


def _merge_channel_payload(target: dict[str, Any], incoming: dict[str, Any]) -> None:
    target.setdefault("channel_scores", {}).update(incoming.get("channel_scores") or {})
    _merge_evidence(target, incoming)


def rrf_fuse(
    channel_results: dict[str, list[dict]],
    top_k: int = 100,
    k: int = DEFAULT_RRF_K,
) -> list[dict]:
    """Fuse SearchResult-compatible channel result lists with RRF.

    The input result dictionaries are not mutated.
    """
    merged: dict[str, dict[str, Any]] = {}
    for channel, results in channel_results.items():
        seen_in_channel: set[str] = set()
        for rank, result in enumerate(results, start=1):
            frame_id = result.get("frame_id")
            if not frame_id or frame_id in seen_in_channel:
                continue
            seen_in_channel.add(frame_id)
            contribution = 1.0 / (k + rank)
            if frame_id not in merged:
                item = deepcopy(result)
                item["channel_scores"] = dict(result.get("channel_scores") or {})
                item["evidence"] = deepcopy(result.get("evidence") or {})
                item["_rrf_score"] = contribution
                item["_best_rank"] = {channel: rank}
                merged[frame_id] = item
                continue

            item = merged[frame_id]
            item["_rrf_score"] += contribution
            item["_best_rank"][channel] = min(item["_best_rank"].get(channel, rank), rank)
            _merge_channel_payload(item, result)

    ranked = sorted(
        merged.values(), key=lambda item: (-item["_rrf_score"], _best_rank(item), item["frame_id"])
    )
    fused: list[dict] = []
    for rank, item in enumerate(ranked[:top_k], start=1):
        result = dict(item)
        result["rank"] = rank
        result["score"] = float(result.pop("_rrf_score"))
        result.pop("_best_rank", None)
        fused.append(result)
    return fused


def load_weight_presets(
    config_path: str | Path = DEFAULT_WEIGHT_CONFIG,
) -> dict[str, dict[str, float]]:
    """Load fusion weight presets from a JSON config file."""
    path = Path(config_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    raw_presets = data.get("weights", data)
    presets: dict[str, dict[str, float]] = {}
    for query_type, weights in raw_presets.items():
        if not isinstance(weights, dict):
            continue
        preset: dict[str, float] = {}
        for channel, value in weights.items():
            try:
                preset[str(channel)] = float(value)
            except (TypeError, ValueError):
                continue
        if preset:
            presets[str(query_type).lower()] = preset
    if not presets:
        raise ValueError(f"No fusion weight presets found in {path}")
    return presets


def _normalize_weights(weights: dict[str, float]) -> dict[str, float]:
    positive = {channel: max(0.0, float(weight)) for channel, weight in weights.items()}
    total = sum(positive.values())
    if total <= 0:
        return {}
    return {channel: weight / total for channel, weight in positive.items()}


def resolve_fusion_weights(
    query_type: str | None,
    search_strategy: dict[str, Any] | None = None,
    config_path: str | Path = DEFAULT_WEIGHT_CONFIG,
) -> dict[str, float]:
    """Resolve a query-type weight preset and apply parser channel boosts."""
    presets = load_weight_presets(config_path)
    weights = dict(presets.get(str(query_type or "").lower()) or {})
    if not weights:
        # W5-F-6 (P1-3): fall back to "default" preset before returning empty dict.
        # Prevents unknown/unresolved query_type from silently losing weighted fusion.
        weights = dict(presets.get("default") or {})
    if not weights:
        return {}

    strategy = search_strategy or {}
    for boost_key, channels in _BOOST_CHANNELS.items():
        if boost_key not in strategy:
            continue
        try:
            boost = max(0.0, float(strategy[boost_key]))
        except (TypeError, ValueError):
            continue
        for channel in channels:
            if channel in weights:
                weights[channel] *= boost

    return _normalize_weights(weights)


def _score_for_channel(channel: str, result: dict[str, Any]) -> float:
    channel_scores = result.get("channel_scores") or {}
    value = channel_scores.get(channel)
    if value is None:
        value = result.get("score", 0.0)
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _normalize_channel_scores(channel: str, results: list[dict]) -> list[float]:
    # W5-F-1 (P0-2): max-normalization preserves relative magnitude within channel;
    # min-max was zeroing out real hits (e.g. cos=0.40 when min=0.40) and erasing
    # absolute confidence — replaced per leader_w5_system_review_fix_contract.md §4 F-1.
    raw = [_score_for_channel(channel, r) for r in results]
    if not raw:
        return []
    hi = max(raw)
    if hi <= 0:
        return [0.0 for _ in raw]
    return [max(0.0, s) / hi for s in raw]


def weighted_fuse(
    channel_results: dict[str, list[dict]],
    weights: dict[str, float],
    top_k: int = 100,
) -> list[dict]:
    """Fuse SearchResult-compatible channel results with normalized weighted sum."""
    normalized_weights = _normalize_weights(weights)
    merged: dict[str, dict[str, Any]] = {}
    for channel, results in channel_results.items():
        weight = normalized_weights.get(channel, 0.0)
        if weight <= 0 or not results:
            continue
        normalized_scores = _normalize_channel_scores(channel, results)
        seen_in_channel: set[str] = set()
        for rank, (result, normalized_score) in enumerate(
            zip(results, normalized_scores, strict=True), start=1
        ):
            frame_id = result.get("frame_id")
            if not frame_id or frame_id in seen_in_channel:
                continue
            seen_in_channel.add(frame_id)
            contribution = weight * normalized_score
            if frame_id not in merged:
                item = deepcopy(result)
                item["channel_scores"] = dict(result.get("channel_scores") or {})
                item["evidence"] = deepcopy(result.get("evidence") or {})
                item["_weighted_score"] = contribution
                item["_best_rank"] = {channel: rank}
                merged[frame_id] = item
                continue

            item = merged[frame_id]
            item["_weighted_score"] += contribution
            item["_best_rank"][channel] = min(item["_best_rank"].get(channel, rank), rank)
            _merge_channel_payload(item, result)

    ranked = sorted(
        merged.values(),
        key=lambda item: (-item["_weighted_score"], _best_rank(item), item["frame_id"]),
    )
    fused: list[dict] = []
    for rank, item in enumerate(ranked[:top_k], start=1):
        result = dict(item)
        result["rank"] = rank
        result["score"] = float(result.pop("_weighted_score"))
        result["fusion_method"] = "weighted"
        result["weights_used"] = dict(normalized_weights)
        result.pop("_best_rank", None)
        fused.append(result)
    return fused


def _mark_fusion_metadata(
    results: list[dict],
    method: str,
    weights: dict[str, float] | None = None,
) -> list[dict]:
    marked: list[dict] = []
    for result in results:
        item = dict(result)
        item["fusion_method"] = method
        if weights is not None:
            item["weights_used"] = dict(weights)
        marked.append(item)
    return marked


def fuse_channel_results(
    channel_results: dict[str, list[dict]],
    top_k: int = 100,
    method: str = "auto",
    query_type: str | None = None,
    search_strategy: dict[str, Any] | None = None,
    config_path: str | Path = DEFAULT_WEIGHT_CONFIG,
    rrf_k: int = DEFAULT_RRF_K,
) -> list[dict]:
    """Fuse channel results with RRF or W4 weighted fusion.

    ``auto`` uses weighted fusion when a valid query-type preset resolves;
    otherwise it falls back to RRF.
    """
    normalized_method = (method or "auto").lower()
    if normalized_method == "rrf":
        return _mark_fusion_metadata(rrf_fuse(channel_results, top_k=top_k, k=rrf_k), "rrf")

    weights: dict[str, float] = {}
    if normalized_method in {"auto", "weighted"}:
        try:
            weights = resolve_fusion_weights(query_type, search_strategy, config_path)
        except (OSError, ValueError, json.JSONDecodeError):
            logger.warning(
                "fusion: failed to load weight config %r (query_type=%r) — falling back to RRF",
                config_path,
                query_type,
            )
            weights = {}

    if weights:
        fused = weighted_fuse(channel_results, weights, top_k=top_k)
        if fused:
            return fused

    return _mark_fusion_metadata(rrf_fuse(channel_results, top_k=top_k, k=rrf_k), "rrf")
