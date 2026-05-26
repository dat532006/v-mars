"""Search engine abstraction layer.

Provides BaseSearchEngine interface with two implementations:
- MockSearchEngine: uses SQLite demo data (when FAISS index not available)
- VectorSearchEngine: real FAISS + OpenCLIP search (Retrieval Engineer implements)
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod

from backend.database.connection import get_connection

logger = logging.getLogger("vmars.search")


def _static_url(data_path: str | None, mount: str) -> str | None:
    """Convert a data-relative path to the matching static URL."""
    if not data_path:
        return None
    normalized = data_path.replace("\\", "/")
    prefix = f"data/{mount}/"
    if normalized.startswith(prefix):
        return f"/{mount}/{normalized.removeprefix(prefix)}"
    if normalized.startswith(f"/{mount}/"):
        return normalized
    return normalized


def _result_asset_urls(meta: dict) -> tuple[str, str | None]:
    """Return static URLs only for paths explicitly present in metadata."""
    thumbnail_url = _static_url(meta.get("thumbnail_path"), "thumbnails")
    frame_url = _static_url(meta.get("frame_path"), "frames")
    return thumbnail_url or "", frame_url


class BaseSearchEngine(ABC):
    """Abstract search engine interface."""

    @abstractmethod
    def search_by_text(
        self, query: str, top_k: int = 20, video_ids: list[str] | None = None
    ) -> list[dict]:
        """Search frames by text query. Returns list of SearchResult-compatible dicts."""

    @abstractmethod
    def search_by_frame(self, frame_id: str, top_k: int = 20) -> list[dict]:
        """Search similar frames by anchor frame_id."""

    @property
    @abstractmethod
    def engine_name(self) -> str:
        """Return engine identifier for health endpoint."""


class MockSearchEngine(BaseSearchEngine):
    """Search using database demo data. Used when FAISS index is not available."""

    @property
    def engine_name(self) -> str:
        return "mock"

    def search_by_text(
        self, query: str, top_k: int = 20, video_ids: list[str] | None = None
    ) -> list[dict]:
        conn = get_connection()
        try:
            if video_ids:
                placeholders = ",".join("?" for _ in video_ids)
                sql = (
                    f"SELECT frame_id, video_id, timestamp, frame_path, thumbnail_path "
                    f"FROM frames WHERE video_id IN ({placeholders}) "
                    f"ORDER BY video_id, timestamp LIMIT ?"
                )
                rows = conn.execute(sql, [*video_ids, top_k]).fetchall()
            else:
                sql = (
                    "SELECT frame_id, video_id, timestamp, frame_path, thumbnail_path "
                    "FROM frames ORDER BY video_id, timestamp LIMIT ?"
                )
                rows = conn.execute(sql, (top_k,)).fetchall()

            results = []
            for rank, row in enumerate(rows):
                vid = row["video_id"]
                fid = row["frame_id"]
                thumbnail_url, frame_url = _result_asset_urls(
                    {
                        "thumbnail_path": row["thumbnail_path"],
                        "frame_path": row["frame_path"],
                    }
                )
                results.append(
                    {
                        "frame_id": fid,
                        "video_id": vid,
                        "timestamp": row["timestamp"],
                        "rank": rank + 1,
                        "score": round(0.95 - rank * 0.01, 3),
                        "thumbnail_url": thumbnail_url,
                        "frame_url": frame_url,
                        "channel_scores": {"mock": round(0.95 - rank * 0.01, 3)},
                        "evidence": {},
                    }
                )
            return results
        finally:
            conn.close()

    def search_by_frame(self, frame_id: str, top_k: int = 20) -> list[dict]:
        conn = get_connection()
        try:
            row = conn.execute(
                "SELECT video_id, timestamp FROM frames WHERE frame_id = ?", (frame_id,)
            ).fetchone()
            if not row:
                return []
            return self.search_by_text("", top_k, video_ids=[row["video_id"]])
        finally:
            conn.close()


class VectorSearchEngine(BaseSearchEngine):
    """Real FAISS + OpenCLIP search engine.

    Skeleton for Retrieval Engineer to implement.
    Loads FAISS index and OpenCLIP model at init time.
    """

    def __init__(self, index_path: str, metadata_path: str, model_name: str, pretrained: str):
        import json
        from pathlib import Path

        import faiss

        logger.info("Loading FAISS index: %s", index_path)
        self.index = faiss.read_index(index_path)
        logger.info("Index loaded: %d vectors, dim=%d", self.index.ntotal, self.index.d)

        logger.info("Loading frame metadata: %s", metadata_path)
        with Path(metadata_path).open(encoding="utf-8") as f:
            self.frame_metadata: list[dict] = json.load(f)
        if len(self.frame_metadata) != self.index.ntotal:
            raise ValueError(
                "FAISS index and frame metadata are out of sync: "
                f"index.ntotal={self.index.ntotal}, metadata_records={len(self.frame_metadata)}"
            )

        logger.info("Loading OpenCLIP model: %s (%s)", model_name, pretrained)
        import open_clip
        import torch

        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model, _, self.preprocess = open_clip.create_model_and_transforms(
            model_name, pretrained=pretrained
        )
        self.model = self.model.to(self.device).eval()
        self.tokenizer = open_clip.get_tokenizer(model_name)
        logger.info("Model loaded on %s", self.device)

    @property
    def engine_name(self) -> str:
        return "openclip_faiss"

    def search_by_text(
        self, query: str, top_k: int = 20, video_ids: list[str] | None = None
    ) -> list[dict]:
        import torch

        text = self.tokenizer([query])
        with torch.no_grad():
            text_features = self.model.encode_text(text.to(self.device))
            text_features /= text_features.norm(dim=-1, keepdim=True)

        query_vec = text_features.cpu().numpy().astype("float32")
        search_k = min(self.index.ntotal, top_k * 50) if video_ids else top_k
        scores, indices = self.index.search(query_vec, search_k)

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(self.frame_metadata):
                continue
            meta = self.frame_metadata[idx]
            if video_ids and meta["video_id"] not in video_ids:
                continue
            vid = meta["video_id"]
            fid = meta["frame_id"]
            thumbnail_url, frame_url = _result_asset_urls(meta)
            results.append(
                {
                    "frame_id": fid,
                    "video_id": vid,
                    "timestamp": meta.get("timestamp", 0.0),
                    "rank": len(results) + 1,
                    "score": float(score),
                    "thumbnail_url": thumbnail_url,
                    "frame_url": frame_url,
                    "channel_scores": {"openclip": float(score)},
                    "evidence": {},
                }
            )
            if len(results) >= top_k:
                break
        return results

    def search_by_frame(self, frame_id: str, top_k: int = 20) -> list[dict]:
        idx = next(
            (i for i, m in enumerate(self.frame_metadata) if m["frame_id"] == frame_id), None
        )
        if idx is None:
            return []
        vec = self.index.reconstruct(idx).reshape(1, -1)
        scores, indices = self.index.search(vec, top_k + 1)

        results = []
        for score, found_idx in zip(scores[0], indices[0]):
            if found_idx < 0 or found_idx == idx:
                continue
            meta = self.frame_metadata[found_idx]
            vid = meta["video_id"]
            fid = meta["frame_id"]
            thumbnail_url, frame_url = _result_asset_urls(meta)
            results.append(
                {
                    "frame_id": fid,
                    "video_id": vid,
                    "timestamp": meta.get("timestamp", 0.0),
                    "rank": len(results) + 1,
                    "score": float(score),
                    "thumbnail_url": thumbnail_url,
                    "frame_url": frame_url,
                    "channel_scores": {"openclip": float(score)},
                    "evidence": {},
                }
            )
            if len(results) >= top_k:
                break
        return results
