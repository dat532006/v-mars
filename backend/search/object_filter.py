"""Object-detection filter channel: query the objects table by label/color/count."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Any

from backend.database.connection import get_connection
from backend.search.channel_utils import video_filter_sql
from backend.search.engine import _static_url

# SQLite error messages that indicate the schema is not yet set up (as opposed to
# an unexpected runtime SQL error that should propagate normally).
_SCHEMA_NOT_READY_PHRASES = ("no such table", "no such column")


class ObjectIndexUnavailable(RuntimeError):
    """Raised when the objects table is missing or not yet populated."""


@dataclass(frozen=True)
class _ObjectCriterion:
    label: str | None = None
    min_count: int = 1
    colors: tuple[str, ...] = ()


def _object_count(conn: sqlite3.Connection) -> int:
    try:
        row = conn.execute("SELECT COUNT(*) FROM objects").fetchone()
        return int(row[0] if row else 0)
    except sqlite3.Error as exc:
        raise ObjectIndexUnavailable("objects table is not available") from exc


def _clean_criteria(objects: list[dict]) -> list[_ObjectCriterion]:
    criteria = []
    for item in objects:
        label = str(item.get("label") or "").strip().lower() or None
        raw_colors = item.get("colors") or item.get("color") or item.get("color_primary") or []
        if isinstance(raw_colors, str):
            raw_colors = [raw_colors]
        colors = tuple(str(color).strip().lower() for color in raw_colors if str(color).strip())
        try:
            min_count = max(1, int(item.get("min_count") or item.get("count") or 1))
        except (TypeError, ValueError):
            min_count = 1
        if label or colors:
            criteria.append(_ObjectCriterion(label=label, min_count=min_count, colors=colors))
    return criteria


def _criterion_sql(criterion: _ObjectCriterion) -> tuple[str, list[Any]]:
    clauses = []
    params: list[Any] = []
    if criterion.label:
        clauses.append("LOWER(o.label) = ?")
        params.append(criterion.label)
    if criterion.colors:
        placeholders = ",".join("?" for _ in criterion.colors)
        clauses.append(f"LOWER(COALESCE(o.color_primary, '')) IN ({placeholders})")
        params.extend(criterion.colors)
    return " AND ".join(clauses) if clauses else "1=1", params


def _query_criterion(
    conn: sqlite3.Connection,
    criterion: _ObjectCriterion,
    top_k: int,
    video_ids: list[str] | None,
    limit: int | None = None,
) -> dict[str, dict[str, Any]]:
    """Query frames satisfying a single object criterion.

    Args:
        conn: Active SQLite connection.
        criterion: Label/color/count filter to apply.
        top_k: Desired number of final results (used when limit is not None).
        video_ids: Optional allowlist of video IDs to restrict results.
        limit: Maximum rows to fetch.  Pass ``None`` to fetch all matching
            frames (required when this criterion is one of several that will be
            intersected, so no valid frame is excluded prematurely).  When not
            ``None`` the query uses ``max(top_k * 5, top_k)`` as a cheap
            pre-filter for the single-criterion fast path.
    """
    criterion_sql, criterion_params = _criterion_sql(criterion)
    video_sql, video_params = video_filter_sql(video_ids)
    limit_clause = "" if limit is None else "LIMIT ?"
    limit_params: list[Any] = [] if limit is None else [limit]
    rows = conn.execute(
        f"""
        SELECT
            fr.frame_id,
            fr.video_id,
            fr.timestamp,
            fr.frame_path,
            fr.thumbnail_path,
            COUNT(o.id) AS matched_count,
            AVG(COALESCE(o.confidence, 0.0)) AS avg_confidence
        FROM objects o
        JOIN frames fr ON fr.frame_id = o.frame_id
        WHERE {criterion_sql} {video_sql}
        GROUP BY fr.frame_id, fr.video_id, fr.timestamp, fr.frame_path, fr.thumbnail_path
        HAVING COUNT(o.id) >= ?
        ORDER BY matched_count DESC, avg_confidence DESC, fr.video_id, fr.timestamp
        {limit_clause}
        """,
        [
            *criterion_params,
            *video_params,
            criterion.min_count,
            *limit_params,
        ],
    ).fetchall()
    hits: dict[str, dict[str, Any]] = {}
    for row in rows:
        hits[row["frame_id"]] = {
            "frame_id": row["frame_id"],
            "video_id": row["video_id"],
            "timestamp": float(row["timestamp"] or 0.0),
            "frame_path": row["frame_path"],
            "thumbnail_path": row["thumbnail_path"],
            "score": float(row["matched_count"] or 1),
        }
    return hits


def _fetch_object_evidence(
    conn: sqlite3.Connection,
    frame_id: str,
    criteria: list[_ObjectCriterion],
) -> list[dict[str, Any]]:
    where_parts = []
    params: list[Any] = [frame_id]
    for criterion in criteria:
        criterion_sql, criterion_params = _criterion_sql(criterion)
        where_parts.append(f"({criterion_sql})")
        params.extend(criterion_params)
    rows = conn.execute(
        f"""
        SELECT o.label, o.bbox_x, o.bbox_y, o.bbox_w, o.bbox_h, o.confidence,
               o.color_primary, o.color_secondary, o.area_ratio, o.position
        FROM objects o
        WHERE o.frame_id = ? AND ({" OR ".join(where_parts)})
        ORDER BY COALESCE(o.confidence, 0.0) DESC, o.label
        """,
        params,
    ).fetchall()
    return [
        {
            "label": row["label"],
            "bbox": [row["bbox_x"], row["bbox_y"], row["bbox_w"], row["bbox_h"]],
            "confidence": row["confidence"],
            "color_primary": row["color_primary"],
            "color_secondary": row["color_secondary"],
            "area_ratio": row["area_ratio"],
            "position": row["position"],
        }
        for row in rows
    ]


def filter_by_objects(
    objects: list[dict],
    top_k: int = 200,
    video_ids: list[str] | None = None,
) -> list[dict]:
    """Filter frames by object label/count/color criteria."""
    criteria = _clean_criteria(objects)
    if not criteria:
        return []

    conn = get_connection()
    try:
        if _object_count(conn) == 0:
            raise ObjectIndexUnavailable("objects is empty; run object ingest first")

        # When multiple criteria will be intersected, do NOT apply a per-criterion
        # LIMIT: any frame that satisfies all criteria might rank outside the
        # top-N of one individual criterion (e.g. a "person+car" frame has fewer
        # 'person' hits than 6 decoy frames that contain only persons).
        # The final top_k cut is applied after intersection in the `ranked` step.
        single = len(criteria) == 1
        per_criterion_limit = max(top_k * 5, top_k) if single else None
        per_criterion = [
            _query_criterion(conn, criterion, top_k, video_ids, limit=per_criterion_limit)
            for criterion in criteria
        ]
        if not per_criterion:
            return []
        common_frame_ids = set(per_criterion[0])
        for hits in per_criterion[1:]:
            common_frame_ids.intersection_update(hits)

        hits: list[dict[str, Any]] = []
        for frame_id in common_frame_ids:
            first_hit = per_criterion[0][frame_id]
            first_hit["score"] = sum(
                hits_by_criterion[frame_id]["score"] for hits_by_criterion in per_criterion
            )
            first_hit["objects"] = _fetch_object_evidence(conn, frame_id, criteria)
            hits.append(first_hit)
    except sqlite3.Error as exc:
        msg = str(exc).lower()
        if any(phrase in msg for phrase in _SCHEMA_NOT_READY_PHRASES):
            raise ObjectIndexUnavailable("object filter query failed: schema not ready") from exc
        raise
    finally:
        conn.close()

    ranked = sorted(hits, key=lambda item: (-item["score"], item["video_id"], item["timestamp"]))[
        :top_k
    ]
    results = []
    for rank, hit in enumerate(ranked, start=1):
        results.append(
            {
                "frame_id": hit["frame_id"],
                "video_id": hit["video_id"],
                "timestamp": hit["timestamp"],
                "rank": rank,
                "score": hit["score"],
                "thumbnail_url": _static_url(hit["thumbnail_path"], "thumbnails") or "",
                "frame_url": _static_url(hit["frame_path"], "frames"),
                # W5-F-4 (P1-1): use the real matched_count-based score so fusion can
                # discriminate between object hits.
                # Per §3.2: channel_scores.object = score thật (matched_count);
                # evidence.objects giữ danh sách instance đã detect để hiển thị.
                "channel_scores": {"object": hit["score"]},
                "evidence": {"objects": hit["objects"]},
            }
        )
    return results


filter_objects = filter_by_objects
