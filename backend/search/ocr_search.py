"""OCR BM25/FTS search channel for W2 retrieval."""

from __future__ import annotations

import logging
import sqlite3
from dataclasses import dataclass
from typing import Any

from backend.database.connection import get_connection
from backend.search.engine import _static_url
from backend.utils.text_normalization import normalized_variants, strip_accents, tokenize_query

logger = logging.getLogger("vmars.search.ocr")


class OcrIndexUnavailable(RuntimeError):
    """Raised when OCR rows/FTS are not ready for search."""


@dataclass
class _FrameHit:
    frame_id: str
    video_id: str
    timestamp: float
    frame_path: str | None
    thumbnail_path: str | None
    score: float
    ocr_matches: list[dict[str, Any]]


def _quoted_fts_phrase(text: str) -> str:
    escaped = text.replace('"', '""')
    return f'"{escaped}"'


def _build_fts_query(keywords: list[str]) -> tuple[str, list[str]]:
    """Build a safe-ish FTS MATCH query plus normalized match terms."""
    phrases: list[str] = []
    matched_terms: list[str] = []
    for keyword in keywords:
        for variant in normalized_variants(keyword):
            if len(variant) < 2:
                continue
            if variant not in matched_terms:
                matched_terms.append(variant)
            phrase = _quoted_fts_phrase(variant)
            if phrase not in phrases:
                phrases.append(phrase)
            for token in tokenize_query(variant):
                token_phrase = _quoted_fts_phrase(token)
                if token_phrase not in phrases:
                    phrases.append(token_phrase)

    if not phrases:
        return "", []
    return " OR ".join(phrases[:32]), matched_terms


def _ocr_count(conn: sqlite3.Connection) -> int:
    try:
        row = conn.execute("SELECT COUNT(*) FROM ocr_results").fetchone()
        return int(row[0] if row else 0)
    except sqlite3.Error as exc:
        raise OcrIndexUnavailable("ocr_results table is not available") from exc


def _ocr_columns(conn: sqlite3.Connection) -> set[str]:
    try:
        return {row["name"] for row in conn.execute("PRAGMA table_info(ocr_results)")}
    except sqlite3.Error:
        return set()


def _score_from_bm25(value: Any, rank: int) -> float:
    """Convert SQLite bm25 lower-is-better value to a stable positive score."""
    try:
        raw = abs(float(value))
    except (TypeError, ValueError):
        raw = float(rank)
    return 1.0 / (1.0 + raw + rank * 0.001)


def _matched_terms(text: str, terms: list[str]) -> list[str]:
    text_norm = strip_accents(text)
    matches = []
    for term in terms:
        if strip_accents(term) in text_norm and term not in matches:
            matches.append(term)
    return matches


def _bbox_from_row(row: sqlite3.Row) -> list[float | None]:
    return [row["bbox_x"], row["bbox_y"], row["bbox_w"], row["bbox_h"]]


def _row_to_evidence(row: sqlite3.Row, terms: list[str]) -> dict[str, Any]:
    text_raw = row["text_raw"]
    return {
        "text": text_raw,
        "normalized": row["text_normalized"],
        "bbox": _bbox_from_row(row),
        "confidence": row["confidence"],
        "language": row["language"] if "language" in row.keys() else "vi",
        "matched_terms": _matched_terms(text_raw, terms),
    }


def _merge_rows(rows: list[sqlite3.Row], terms: list[str], top_k: int) -> list[dict]:
    grouped: dict[str, _FrameHit] = {}
    for rank, row in enumerate(rows, start=1):
        frame_id = row["frame_id"]
        evidence = _row_to_evidence(row, terms)
        score = _score_from_bm25(row["rank_score"], rank)
        if frame_id not in grouped:
            grouped[frame_id] = _FrameHit(
                frame_id=frame_id,
                video_id=row["video_id"],
                timestamp=float(row["timestamp"] or 0.0),
                frame_path=row["frame_path"],
                thumbnail_path=row["thumbnail_path"],
                score=score,
                ocr_matches=[evidence],
            )
        else:
            hit = grouped[frame_id]
            hit.score = max(hit.score, score)
            hit.ocr_matches.append(evidence)

    hits = sorted(grouped.values(), key=lambda item: item.score, reverse=True)[:top_k]
    results = []
    for rank, hit in enumerate(hits, start=1):
        results.append(
            {
                "frame_id": hit.frame_id,
                "video_id": hit.video_id,
                "timestamp": hit.timestamp,
                "rank": rank,
                "score": hit.score,
                "thumbnail_url": _static_url(hit.thumbnail_path, "thumbnails") or "",
                "frame_url": _static_url(hit.frame_path, "frames"),
                "channel_scores": {"ocr": hit.score},
                "evidence": {"ocr_matches": hit.ocr_matches},
            }
        )
    return results


def _video_filter_sql(video_ids: list[str] | None) -> tuple[str, list[str]]:
    if not video_ids:
        return "", []
    placeholders = ",".join("?" for _ in video_ids)
    return f" AND fr.video_id IN ({placeholders})", list(video_ids)


def _search_fts(
    conn: sqlite3.Connection,
    fts_query: str,
    terms: list[str],
    top_k: int,
    video_ids: list[str] | None,
) -> list[dict]:
    video_sql, video_params = _video_filter_sql(video_ids)
    rows = conn.execute(
        f"""
        SELECT
            o.frame_id,
            fr.video_id,
            fr.timestamp,
            fr.frame_path,
            fr.thumbnail_path,
            o.text_raw,
            o.text_normalized,
            o.bbox_x,
            o.bbox_y,
            o.bbox_w,
            o.bbox_h,
            o.confidence,
            o.language,
            bm25(ocr_fts) AS rank_score
        FROM ocr_fts
        JOIN ocr_results o ON o.id = ocr_fts.rowid
        JOIN frames fr ON fr.frame_id = o.frame_id
        WHERE ocr_fts MATCH ? {video_sql}
        ORDER BY rank_score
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
    video_sql, video_params = _video_filter_sql(video_ids)
    has_unaccent = "text_unaccent" in _ocr_columns(conn)
    clauses = []
    params: list[str] = []
    for term in terms:
        for variant in normalized_variants(term):
            pattern = f"%{variant}%"
            if has_unaccent:
                clauses.append(
                    "(LOWER(o.text_raw) LIKE ? OR LOWER(o.text_normalized) LIKE ? "
                    "OR LOWER(COALESCE(o.text_unaccent, '')) LIKE ?)"
                )
                params.extend([pattern, pattern, pattern])
            else:
                clauses.append("(LOWER(o.text_raw) LIKE ? OR LOWER(o.text_normalized) LIKE ?)")
                params.extend([pattern, pattern])
    rows = conn.execute(
        f"""
        SELECT
            o.frame_id,
            fr.video_id,
            fr.timestamp,
            fr.frame_path,
            fr.thumbnail_path,
            o.text_raw,
            o.text_normalized,
            o.bbox_x,
            o.bbox_y,
            o.bbox_w,
            o.bbox_h,
            o.confidence,
            o.language,
            1.0 AS rank_score
        FROM ocr_results o
        JOIN frames fr ON fr.frame_id = o.frame_id
        WHERE ({" OR ".join(clauses)}) {video_sql}
        ORDER BY COALESCE(o.confidence, 0.0) DESC, fr.video_id, fr.timestamp
        LIMIT ?
        """,
        [*params, *video_params, max(top_k * 5, top_k)],
    ).fetchall()
    return _merge_rows(rows, terms, top_k)


def search_ocr(
    keywords: list[str],
    top_k: int = 20,
    video_ids: list[str] | None = None,
) -> list[dict]:
    """Search OCR text with FTS5 first, falling back to LIKE search."""
    cleaned_keywords = [keyword.strip() for keyword in keywords if keyword and keyword.strip()]
    if not cleaned_keywords:
        return []

    conn = get_connection()
    try:
        if _ocr_count(conn) == 0:
            raise OcrIndexUnavailable("ocr_results is empty; run pipelines/build_text_index.py")

        fts_query, terms = _build_fts_query(cleaned_keywords)
        if not fts_query:
            return []
        try:
            return _search_fts(conn, fts_query, terms, top_k, video_ids)
        except sqlite3.Error:
            logger.warning("OCR FTS search failed; falling back to LIKE", exc_info=True)
            return _search_like(conn, terms or cleaned_keywords, top_k, video_ids)
    finally:
        conn.close()
