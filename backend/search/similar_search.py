"""Image-to-image similar frame search helpers."""

from __future__ import annotations

from backend.search.engine import BaseSearchEngine
from backend.search.provider import get_search_engine


def _append_warning(warnings: list[str] | None, warning: str) -> None:
    if warnings is not None and warning not in warnings:
        warnings.append(warning)


def _filter_results(
    results: list[dict],
    anchor_frame_id: str,
    top_k: int,
    video_ids: list[str] | None = None,
) -> list[dict]:
    filtered: list[dict] = []
    allowed = set(video_ids or [])
    seen: set[str] = set()
    for result in results:
        frame_id = result.get("frame_id")
        if not frame_id or frame_id == anchor_frame_id or frame_id in seen:
            continue
        if allowed and result.get("video_id") not in allowed:
            continue
        item = dict(result)
        item["rank"] = len(filtered) + 1
        filtered.append(item)
        seen.add(frame_id)
        if len(filtered) >= top_k:
            break
    return filtered


def search_similar(
    frame_id: str,
    top_k: int = 50,
    model: str = "openclip",
    video_ids: list[str] | None = None,
    engine: BaseSearchEngine | None = None,
    warnings: list[str] | None = None,
) -> list[dict]:
    """Search visually similar frames using the selected vector model."""
    engine = engine or get_search_engine()
    requested_model = (model or "openclip").lower()
    search_k = max(top_k * 50, top_k) if video_ids else top_k + 1

    if requested_model == "siglip":
        siglip_search = getattr(engine, "search_siglip_by_frame", None)
        siglip_available = bool(getattr(engine, "siglip_available", callable(siglip_search)))
        if callable(siglip_search) and siglip_available:
            raw = siglip_search(frame_id, search_k)
            if raw:
                return _filter_results(raw, frame_id, top_k, video_ids=video_ids)
            _append_warning(warnings, "siglip_anchor_not_indexed")
            # anchor not in SigLIP index — fall through to OpenCLIP fallback below
        else:
            _append_warning(warnings, "siglip_data_not_available")
    elif requested_model != "openclip":
        _append_warning(warnings, "similar_model_defaulted_to_openclip")

    return _filter_results(
        engine.search_by_frame(frame_id, search_k),
        frame_id,
        top_k,
        video_ids=video_ids,
    )
