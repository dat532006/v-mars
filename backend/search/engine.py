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

    def __init__(
        self,
        index_path: str,
        metadata_path: str,
        model_name: str,
        pretrained: str,
        siglip_index_path: str | None = None,
        siglip_metadata_path: str | None = None,
        siglip_model_name: str | None = None,
        siglip_pretrained: str | None = None,
    ):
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

        self.siglip_index = None
        self.siglip_frame_metadata: list[dict] = []
        self.siglip_model = None
        self.siglip_tokenizer = None
        if siglip_index_path and siglip_metadata_path and siglip_model_name and siglip_pretrained:
            logger.info("Loading SigLIP FAISS index: %s", siglip_index_path)
            self.siglip_index = faiss.read_index(siglip_index_path)
            logger.info(
                "SigLIP index loaded: %d vectors, dim=%d",
                self.siglip_index.ntotal,
                self.siglip_index.d,
            )

            logger.info("Loading SigLIP frame metadata: %s", siglip_metadata_path)
            with Path(siglip_metadata_path).open(encoding="utf-8") as f:
                self.siglip_frame_metadata = json.load(f)
            if len(self.siglip_frame_metadata) != self.siglip_index.ntotal:
                raise ValueError(
                    "SigLIP FAISS index and frame metadata are out of sync: "
                    f"index.ntotal={self.siglip_index.ntotal}, "
                    f"metadata_records={len(self.siglip_frame_metadata)}"
                )

            logger.info("Loading SigLIP model: %s (%s)", siglip_model_name, siglip_pretrained)
            self.siglip_model, _, _ = open_clip.create_model_and_transforms(
                siglip_model_name, pretrained=siglip_pretrained
            )
            self.siglip_model = self.siglip_model.to(self.device).eval()
            self.siglip_tokenizer = open_clip.get_tokenizer(siglip_model_name)
            logger.info("SigLIP model loaded on %s", self.device)

    @property
    def engine_name(self) -> str:
        if self.siglip_index is not None and self.siglip_model is not None:
            return "openclip_siglip_faiss"
        return "openclip_faiss"

    @property
    def siglip_available(self) -> bool:
        """True when the optional SigLIP index and text model are loaded."""
        return (
            self.siglip_index is not None
            and self.siglip_model is not None
            and self.siglip_tokenizer is not None
        )

    def _search_index(
        self,
        index,
        metadata: list[dict],
        query_vec,
        top_k: int,
        channel: str,
        video_ids: list[str] | None = None,
    ) -> list[dict]:
        search_k = min(index.ntotal, top_k * 50) if video_ids else top_k
        scores, indices = index.search(query_vec, search_k)

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(metadata):
                continue
            meta = metadata[idx]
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
                    "channel_scores": {channel: float(score)},
                    "evidence": {},
                }
            )
            if len(results) >= top_k:
                break
        return results

    def _search_frame_index(
        self,
        index,
        metadata: list[dict],
        frame_id: str,
        top_k: int,
        channel: str,
    ) -> list[dict]:
        idx = next((i for i, m in enumerate(metadata) if m["frame_id"] == frame_id), None)
        if idx is None:
            return []
        vec = index.reconstruct(idx).reshape(1, -1)
        scores, indices = index.search(vec, top_k + 1)

        results = []
        for score, found_idx in zip(scores[0], indices[0]):
            if found_idx < 0 or found_idx == idx:
                continue
            meta = metadata[found_idx]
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
                    "channel_scores": {channel: float(score)},
                    "evidence": {},
                }
            )
            if len(results) >= top_k:
                break
        return results

    def search_by_text(
        self, query: str, top_k: int = 20, video_ids: list[str] | None = None
    ) -> list[dict]:
        import torch

        text = self.tokenizer([query])
        with torch.no_grad():
            text_features = self.model.encode_text(text.to(self.device))
            text_features /= text_features.norm(dim=-1, keepdim=True)

        query_vec = text_features.cpu().numpy().astype("float32")
        return self._search_index(
            self.index,
            self.frame_metadata,
            query_vec,
            top_k,
            "openclip",
            video_ids=video_ids,
        )

    def search_siglip_by_text(
        self, query: str, top_k: int = 20, video_ids: list[str] | None = None
    ) -> list[dict]:
        """Search the optional SigLIP FAISS index by text."""
        if self.siglip_index is None or self.siglip_model is None or self.siglip_tokenizer is None:
            return []

        import torch

        text = self.siglip_tokenizer([query])
        with torch.no_grad():
            text_features = self.siglip_model.encode_text(text.to(self.device))
            text_features /= text_features.norm(dim=-1, keepdim=True)

        query_vec = text_features.cpu().numpy().astype("float32")
        return self._search_index(
            self.siglip_index,
            self.siglip_frame_metadata,
            query_vec,
            top_k,
            "siglip",
            video_ids=video_ids,
        )

    def search_by_frame(self, frame_id: str, top_k: int = 20) -> list[dict]:
        return self._search_frame_index(
            self.index, self.frame_metadata, frame_id, top_k, "openclip"
        )

    def search_siglip_by_frame(self, frame_id: str, top_k: int = 20) -> list[dict]:
        """Search the optional SigLIP FAISS index by anchor frame."""
        if self.siglip_index is None:
            return []
        return self._search_frame_index(
            self.siglip_index,
            self.siglip_frame_metadata,
            frame_id,
            top_k,
            "siglip",
        )
