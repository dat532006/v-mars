"""Import-guarded VLM client for W4 reranking.

The sandbox path must import cleanly without torch/transformers/qwen-vl-utils.
Real generation is gated behind ENABLE_VLM_RERANK=true and a GPU environment.
"""

from __future__ import annotations

import logging
import os
import re
from typing import Any

logger = logging.getLogger("vmars.rerank_model")

_MODEL: Any | None = None
_PROCESSOR: Any | None = None
_MODEL_NAME = "none"
_LOAD_ATTEMPTED = False
_AVAILABLE = False

_QWEN_ID = "Qwen/Qwen2.5-VL-7B-Instruct"
_MINICPM_ID = "openbmb/MiniCPM-V-2"


def _env_enabled() -> bool:
    return os.getenv("ENABLE_VLM_RERANK", "false").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _load_model() -> bool:
    global _AVAILABLE, _LOAD_ATTEMPTED, _MODEL, _MODEL_NAME, _PROCESSOR
    if _LOAD_ATTEMPTED:
        return _AVAILABLE
    _LOAD_ATTEMPTED = True

    if not _env_enabled():
        _MODEL_NAME = "none"
        _AVAILABLE = False
        return False

    try:
        import torch  # noqa: F401
        from transformers import AutoModelForImageTextToText, AutoProcessor
    except Exception as exc:
        logger.warning("VLM deps unavailable: %s", exc)
        _MODEL_NAME = "none"
        _AVAILABLE = False
        return False

    for short_name, model_id in (
        ("qwen2.5-vl-7b", _QWEN_ID),
        ("minicpm-v-2b", _MINICPM_ID),
    ):
        try:
            _PROCESSOR = AutoProcessor.from_pretrained(model_id, trust_remote_code=True)
            _MODEL = AutoModelForImageTextToText.from_pretrained(
                model_id,
                device_map="auto",
                torch_dtype="auto",
                trust_remote_code=True,
            )
            _MODEL_NAME = short_name
            _AVAILABLE = True
            return True
        except Exception as exc:  # pragma: no cover - GPU/model-path only
            logger.warning("Failed to load %s: %s", short_name, exc)
            _MODEL = None
            _PROCESSOR = None

    _MODEL_NAME = "none"
    _AVAILABLE = False
    return False


def vlm_available() -> bool:
    """True only when env gate, deps, and lazy model load all succeed."""
    try:
        return _load_model()
    except Exception as exc:  # pragma: no cover - defensive safety gate
        logger.warning("VLM availability check failed: %s", exc)
        return False


def model_name() -> str:
    """Return the loaded VLM short name, or 'none'."""
    return _MODEL_NAME


def _parse_score(text: str) -> float:
    match = re.search(r"[-+]?\d+(?:\.\d+)?", text or "")
    if not match:
        return 0.0
    return max(0.0, min(10.0, float(match.group(0))))


def _generate(_image_paths: list[str], _query_text: str, _clip: bool = False) -> str:
    """Call model.generate() in a real GPU runtime.

    Needs completion against the exact processor API on Kaggle/GPU. Unit tests
    mock score_frame/score_clip directly, so sandbox never reaches this path.
    """
    raise NotImplementedError("Real VLM generation requires GPU processor wiring")


def score_frame(image_path: str, query_text: str) -> float:
    """Score one image 0-10 for relevance to query_text."""
    if not vlm_available():
        return 0.0
    prompt = (
        "Score the visual relevance of this frame to the retrieval query from 0 to 10. "
        "Return only the numeric score. Query: "
        f"{query_text}"
    )
    return _parse_score(_generate([image_path], prompt, _clip=False))


def score_clip(image_paths: list[str], query_text: str) -> float:
    """Score a 3-5 frame clip 0-10 for event/causal relevance."""
    if not image_paths or not vlm_available():
        return 0.0
    prompt = (
        "Score how well this short frame sequence matches the event, temporal, "
        "or causal retrieval query from 0 to 10. Return only the numeric score. "
        f"Query: {query_text}"
    )
    return _parse_score(_generate(image_paths, prompt, _clip=True))
