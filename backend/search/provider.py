"""Search engine singleton provider.

Auto-detects whether to use MockSearchEngine or VectorSearchEngine
based on FAISS index file availability.
"""

from __future__ import annotations

import logging
from pathlib import Path

from backend.config import settings
from backend.search.engine import BaseSearchEngine, MockSearchEngine, VectorSearchEngine

logger = logging.getLogger("vmars.search")

_engine: BaseSearchEngine | None = None
_fallback_reason: str | None = None


def init_search_engine() -> BaseSearchEngine:
    """Initialize search engine — auto-detect mock vs real.

    Called during FastAPI lifespan startup.
    """
    global _engine, _fallback_reason  # noqa: PLW0603

    index_path = Path(settings.faiss_index_path)
    metadata_path = Path(settings.embedding_dir) / "openclip" / "frame_metadata.json"
    siglip_index_path = Path(settings.siglip_index_path)
    siglip_metadata_path = Path(settings.embedding_dir) / "siglip" / "frame_metadata_v001.json"
    if not siglip_metadata_path.exists():
        siglip_metadata_path = Path(settings.embedding_dir) / "siglip" / "frame_metadata.json"
    _fallback_reason = None

    if index_path.exists() and metadata_path.exists():
        try:
            _engine = VectorSearchEngine(
                index_path=str(index_path),
                metadata_path=str(metadata_path),
                model_name=settings.openclip_model,
                pretrained=settings.openclip_pretrained,
                siglip_index_path=str(siglip_index_path) if siglip_index_path.exists() else None,
                siglip_metadata_path=(
                    str(siglip_metadata_path) if siglip_metadata_path.exists() else None
                ),
                siglip_model_name=settings.siglip_model,
                siglip_pretrained=settings.siglip_pretrained,
            )
            logger.info("[search] Mode: real (FAISS + OpenCLIP loaded)")
            return _engine
        except Exception as exc:
            _fallback_reason = f"Failed to load VectorSearchEngine: {exc}"
            logger.exception("[search] Failed to load VectorSearchEngine, falling back to mock")
    else:
        missing = []
        if not index_path.exists():
            missing.append(str(index_path))
        if not metadata_path.exists():
            missing.append(str(metadata_path))
        _fallback_reason = f"Missing search artifacts: {', '.join(missing)}"

    _engine = MockSearchEngine()
    logger.info("[search] Mode: mock (FAISS index not found at %s)", index_path)
    return _engine


def get_search_engine() -> BaseSearchEngine:
    """Get the singleton search engine instance.

    Raises RuntimeError if init_search_engine() was not called.
    """
    if _engine is None:
        raise RuntimeError("Search engine not initialized. Call init_search_engine() first.")
    return _engine


def get_search_fallback_reason() -> str | None:
    """Return the reason real search fell back to mock mode, if any."""
    return _fallback_reason
