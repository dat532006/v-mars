"""ASR BM25/FTS search channel for W3 retrieval."""

from __future__ import annotations

import logging
import sqlite3
from typing import Any

from backend.database.connection import get_connection
from backend.search.channel_utils import (
    build_fts_query,
    matched_terms,
    score_from_bm25,
    video_filter_sql,
)
from backend.search.engine import _static_url

logger = logging.getLogger("vmars.search.asr")


class AsrIndexUnavailable(RuntimeError):
    """Raised when ASR rows/FTS are not ready for search."""


def _asr_count(conn: sqlite3.Connection) -> int:
    try:
        row = conn.execute("SELECT COUNT(*) FROM asr_segments").fetchone()
        return int(row[0] if row else 0)
    except sqlite3.Error as exc:
        raise AsrIndexUnavailable("asr_segments table is not available") from exc


def _row_to_evidence(row: sqlite3.Row, terms: list[str]) -> dict[str, Any]:
    transcript = row["transcript"]
    return {
        "transcript": transcript,
        "normalized": row["transcript_normalized"],
        "start_time": row["start_time"],
        "end_time": row["end_time"],
        "confidence": row["confidence"],
        "language": row["language"],
        "matched_terms": matched_terms(transcript, terms),
    }


def _merge_rows(rows: list[sqlite3.Row], terms: list[str], top_k: int) -> list[dict]:
    grouped: dict[str, dict[str, Any]] = {}
    for rank, row in enumerate(rows, start=1):
        frame_id = row["frame_id"]
        evidence = _row_to_evidence(row, terms)
        score = score_from_bm25(row["rank_score"], rank)
        if frame_id not in grouped:
            grouped[frame_id] = {
                "frame_id": frame_id,
                "video_id": row["video_id"],
                "timestamp": float(row["timestamp"] or 0.0),
                "frame_path": row["frame_path"],
                "thumbnail_path": row["thumbnail_path"],
                "score": score,
                "asr_matches": [evidence],
            }
        else:
            grouped[frame_id]["score"] = max(grouped[frame_id]["score"], score)
            grouped[frame_id]["asr_matches"].append(evidence)

    hits = sorted(grouped.values(), key=lambda item: item["score"], reverse=True)[:top_k]
    results = []
    for rank, hit in enumerate(hits, start=1):
        results.append(
            {
                "frame_id": hit["frame_id"],
                "video_id": hit["video_id"],
                "timestamp": hit["timestamp"],
                "rank": rank,
                "score": hit["score"],
                "thumbnail_url": _static_url(hit["thumbnail_path"], "thumbnails") or "",
                "frame_url": _static_url(hit["frame_path"], "frames"),
                "channel_scores": {"asr": hit["score"]},
                "evidence": {"asr_matches": hit["asr_matches"]},
            }
        )
    return results


def _search_fts(
    conn: sqlite3.Connection,
    fts_query: str,
    terms: list[str],
    top_k: int,
    video_ids: list[str] | None,
) -> list[dict]:
    video_sql, video_params = video_filter_sql(video_ids)
    rows = conn.execute(
        f"""
        SELECT
            fr.frame_id,
            fr.video_id,
            fr.timestamp,
            fr.frame_path,
            fr.thumbnail_path,
            s.transcript,
            s.transcript_normalized,
            s.start_time,
            s.end_time,
            s.confidence,
            s.language,
            bm25(asr_fts) AS rank_score
        FROM asr_fts
        JOIN asr_segments s ON s.id = asr_fts.rowid
        JOIN frames fr
            ON fr.video_id = s.video_id
           AND fr.timestamp >= s.start_time
           AND fr.timestamp <= s.end_time
        JOIN videos v ON v.video_id = s.video_id
        WHERE asr_fts MATCH ? {video_sql}
          AND fr.timestamp <= MIN(s.end_time, COALESCE(v.duration, s.end_time))
        ORDER BY rank_score, fr.video_id, fr.timestamp
        LIMIT ?
        """,
        [fts_query, *video_params, max(top_k * 5, top_k)],
    ).fetchall()
    return _merge_rows(rows, terms, top_k)


def _search_like(
    conn: sqlite3.Connection,
    terms: list[str],
    top_k: int,
    video_ids: list[str] | None,
) -> list[dict]:
    if not terms:
        return []
    video_sql, video_params = video_filter_sql(video_ids)
    clauses = []
    params: list[str] = []
    for term in terms:
        pattern = f"%{term}%"
        clauses.append(
            "(LOWER(s.transcript) LIKE ? OR LOWER(s.transcript_normalized) LIKE ? "
            "OR LOWER(COALESCE(s.transcript_unaccent, '')) LIKE ?)"
        )
        params.extend([pattern, pattern, pattern])
    rows = conn.execute(
        f"""
        SELECT
            fr.frame_id,
            fr.video_id,
            fr.timestamp,
            fr.frame_path,
            fr.thumbnail_path,
            s.transcript,
            s.transcript_normalized,
            s.start_time,
            s.end_time,
            s.confidence,
            s.language,
            1.0 AS rank_score
        FROM asr_segments s
        JOIN frames fr
            ON fr.video_id = s.video_id
           AND fr.timestamp >= s.start_time
           AND fr.timestamp <= s.end_time
        JOIN videos v ON v.video_id = s.video_id
        WHERE ({" OR ".join(clauses)}) {video_sql}
          AND fr.timestamp <= MIN(s.end_time, COALESCE(v.duration, s.end_time))
        ORDER BY COALESCE(s.confidence, 0.0) DESC, fr.video_id, fr.timestamp
        LIMIT ?
        """,
        [*params, *video_params, max(top_k * 5, top_k)],
    ).fetchall()
    return _merge_rows(rows, terms, top_k)


def search_asr(
    keywords: list[str],
    top_k: int = 200,
    video_ids: list[str] | None = None,
) -> list[dict]:
    """Search ASR transcripts with FTS5 first, falling back to LIKE search."""
    cleaned_keywords = [keyword.strip() for keyword in keywords if keyword and keyword.strip()]
    if not cleaned_keywords:
        return []

    conn = get_connection()
    try:
        if _asr_count(conn) == 0:
            raise AsrIndexUnavailable("asr_segments is empty; run ASR ingest first")

        fts_query, terms = build_fts_query(cleaned_keywords)
        if not fts_query:
            return []
        try:
            return _search_fts(conn, fts_query, terms, top_k, video_ids)
        except sqlite3.Error as exc:
            logger.warning("ASR FTS search failed; falling back to LIKE: %s", exc)
            return _search_like(conn, terms or cleaned_keywords, top_k, video_ids)
    finally:
        conn.close()
