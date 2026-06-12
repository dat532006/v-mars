"""Score fusion utilities for W3 hybrid retrieval."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

DEFAULT_RRF_K = 60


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
            item.setdefault("channel_scores", {}).update(result.get("channel_scores") or {})
            _merge_evidence(item, result)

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
