"""CPU text encoder — CLIP text tower, matched to the provided keyframe features.

BTC ships ``clip-ViT-B-32`` (sentence-transformers naming) CLIP features for
every keyframe. That name maps to **OpenAI's** ViT-B/32 weights, not LAION's
``laion2b_s34b_b79k`` or any other open_clip pretrained tag. Loading the wrong
weights puts queries in a different embedding space than the corpus: search
still runs, scores still look plausible, but results are semantically
meaningless. There is no exception/crash to catch this, which is what makes it
the most dangerous trap in this codebase (see the strategy doc §3, encoder
sanity check).

**Second trap, found by actually running this**: open_clip's plain
``"ViT-B-32"`` model name defaults to a standard-GELU architecture. Loading it
with ``pretrained="openai"`` raises (as a warning, not an error —
open_clip logs it, nothing crashes):

    QuickGELU mismatch between final model config (quick_gelu=False) and
    pretrained tag 'openai' (quick_gelu=True).

The real OpenAI CLIP checkpoint (and therefore BTC's ``clip-ViT-B-32``
features) uses **QuickGELU** activations. Loading the mismatched architecture
still produces *some* 512-dim vector with no crash — silently the wrong
embedding space, same failure class as the pretrained-tag trap above, and just
as invisible without an explicit check. The fix is the model **name**, not the
pretrained tag: use ``"ViT-B-32-quickgelu"`` with ``pretrained="openai"``.

The text tower alone (~63M params) runs comfortably on CPU: encoding a query
is low-single-digit milliseconds (excluding one-time weight download/load).
"""

from __future__ import annotations

import warnings
from typing import ClassVar

import numpy as np

# open_clip/torch (~800MB combined) are imported lazily inside
# ClipTextEncoder._ensure_loaded()/encode(), not at module level, so that
# importing this module just to read CLIP_MODEL_NAME/CLIP_PRETRAINED_TAG (as
# tests/test_aic_encoder.py's fast config-only tests do) stays cheap and
# network-free — this is what lets those tests run in CI without pulling the
# full torch stack.

# Pin the exact model name + pretrained tag matching BTC's clip-ViT-B-32
# features. Changing either constant changes the embedding space of every
# query. Must be "ViT-B-32-quickgelu" (not the plain "ViT-B-32") — see the
# QuickGELU trap documented above.
CLIP_MODEL_NAME = "ViT-B-32-quickgelu"
CLIP_PRETRAINED_TAG = "openai"


class ClipTextEncoder:
    """Lazy-loaded, CPU-only CLIP text encoder singleton-per-instance.

    Not thread-safe for concurrent .encode() calls during first load (model
    load is a one-time cost); callers should hold one instance.
    """

    _shared: ClassVar["ClipTextEncoder | None"] = None

    def __init__(
        self,
        model_name: str = CLIP_MODEL_NAME,
        pretrained: str = CLIP_PRETRAINED_TAG,
        device: str = "cpu",
    ) -> None:
        self.model_name = model_name
        self.pretrained = pretrained
        self.device = device
        self._model = None
        self._tokenizer = None

    def _ensure_loaded(self) -> None:
        if self._model is not None:
            return
        import open_clip

        # Promote the QuickGELU-mismatch warning to a hard error: if this
        # constant ever regresses to the plain "ViT-B-32" name, fail loudly
        # at load time instead of silently returning a wrong-architecture
        # embedding space (see module docstring).
        with warnings.catch_warnings():
            warnings.filterwarnings("error", message=r".*QuickGELU mismatch.*")
            model, _, _ = open_clip.create_model_and_transforms(
                self.model_name, pretrained=self.pretrained, device=self.device
            )
        model.eval()
        self._model = model
        self._tokenizer = open_clip.get_tokenizer(self.model_name)

    def encode(self, texts: list[str]) -> np.ndarray:
        """Encode a batch of texts to L2-normalized float32 vectors (N, 512)."""
        import torch

        self._ensure_loaded()
        assert self._model is not None
        assert self._tokenizer is not None
        tokens = self._tokenizer(texts)
        with torch.no_grad():
            features = self._model.encode_text(tokens)
            features = features / features.norm(dim=-1, keepdim=True)
        return features.cpu().numpy().astype(np.float32)

    def encode_one(self, text: str) -> np.ndarray:
        """Encode a single query; returns a (512,) vector."""
        return self.encode([text])[0]

    @classmethod
    def shared(cls) -> "ClipTextEncoder":
        """Process-wide shared instance, so scripts don't reload the model per call."""
        if cls._shared is None:
            cls._shared = cls()
        return cls._shared
