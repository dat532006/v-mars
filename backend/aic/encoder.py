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

from backend.aic.offline import model_load_kwargs, offline_cache_failure, offline_requested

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

# Canonical id of the OpenAI CLIP ViT-B/32 embedding space — the space BTC's
# shipped ``clip-features-32`` corpus lives in. Must stay in sync with
# ``backend.aic.corpus.LEGACY_EMBED_SPACE``; a query encoder and the corpus it
# searches must advertise the same ``embed_space`` (guarded in
# scripts/aic_search.py). NOTE: the multilingual distilled text tower below
# deliberately shares THIS space — that is what lets it search the shipped
# corpus with Vietnamese queries and no re-embedding.
OPENAI_CLIP_EMBED_SPACE = "openai-clip-vit-b32"

# The sentence-transformers text tower distilled to map ~50 languages (incl.
# Vietnamese) into the OpenAI CLIP ViT-B/32 image space. This is Track A.
MULTILINGUAL_CLIP_MODEL = "sentence-transformers/clip-ViT-B-32-multilingual-v1"


class ClipTextEncoder:
    """Lazy-loaded, CPU-only CLIP text encoder singleton-per-instance.

    Not thread-safe for concurrent .encode() calls during first load (model
    load is a one-time cost); callers should hold one instance.
    """

    _shared: ClassVar["ClipTextEncoder | None"] = None

    # OpenAI CLIP text tower: English only. A Vietnamese query encoded here
    # lands nowhere near the right image vector — query_lang refuses to route
    # ``vector_lang=="vi"`` to an encoder whose ``handles_vietnamese`` is False.
    embed_space: ClassVar[str] = OPENAI_CLIP_EMBED_SPACE
    handles_vietnamese: ClassVar[bool] = False

    # CLIP's context is 77 tokens including the SOT/EOT specials it always
    # adds, so 75 is the real content budget (see query_chunk.split_for_context
    # and the 80/100-BTC-query measurement in its module docstring).
    max_content_tokens: ClassVar[int] = 75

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

    def _ensure_tokenizer(self) -> None:
        """Load just the tokenizer, not the ~350MB vision+text model.

        ``count_tokens`` is called once per sentence/clause while chunking a
        long query, potentially before ``encode`` ever runs (e.g. a dry-run
        that only reports chunk counts) — it should not force the full model
        load that ``_ensure_loaded`` does. ``encode``'s own ``_ensure_loaded``
        reuses this tokenizer instead of creating a second one.
        """
        if self._tokenizer is not None:
            return
        import open_clip

        self._tokenizer = open_clip.get_tokenizer(self.model_name)

    def _ensure_loaded(self) -> None:
        if self._model is not None:
            return
        import open_clip

        # Promote the QuickGELU-mismatch warning to a hard error: if this
        # constant ever regresses to the plain "ViT-B-32" name, fail loudly
        # at load time instead of silently returning a wrong-architecture
        # embedding space (see module docstring).
        try:
            with warnings.catch_warnings():
                warnings.filterwarnings("error", message=r".*QuickGELU mismatch.*")
                model, _, _ = open_clip.create_model_and_transforms(
                    self.model_name, pretrained=self.pretrained, device=self.device
                )
        except Exception as exc:
            if offline_requested():
                raise offline_cache_failure(
                    f"open_clip {self.model_name}/{self.pretrained}", exc
                ) from exc
            raise
        model.eval()
        self._model = model
        self._ensure_tokenizer()

    def count_tokens(self, text: str) -> int:
        """Content-token count CLIP would produce, excluding the SOT/EOT
        specials it always adds — directly comparable to ``max_content_tokens``.
        """
        self._ensure_tokenizer()
        assert self._tokenizer is not None
        ids = self._tokenizer([text], context_length=8192)[0]
        return int((ids != 0).sum().item()) - 2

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


class MultilingualClipTextEncoder:
    """Track A: Vietnamese-capable text tower into the OpenAI CLIP ViT-B/32 space.

    ``sentence-transformers/clip-ViT-B-32-multilingual-v1`` is a text encoder
    *distilled from* the OpenAI CLIP ViT-B/32 text tower, so its 512-d output
    lives in the **same** image space as BTC's shipped ``clip-features-32``
    corpus. That is the entire point: a raw Vietnamese query encoded here can
    search the existing corpus directly — no translation, no re-embedding.

    Whether that distillation actually preserved the alignment is an empirical
    question (gate G1: cosine of the same English sentence encoded by this tower
    vs the real OpenAI tower must be high). This class only makes it callable;
    the gate decides whether Track A is used.
    """

    _shared: ClassVar["MultilingualClipTextEncoder | None"] = None

    embed_space: ClassVar[str] = OPENAI_CLIP_EMBED_SPACE
    handles_vietnamese: ClassVar[bool] = True

    def __init__(self, model_name: str = MULTILINGUAL_CLIP_MODEL, device: str = "cpu") -> None:
        self.model_name = model_name
        self.device = device
        self._model = None

    def _ensure_loaded(self) -> None:
        if self._model is not None:
            return
        from sentence_transformers import SentenceTransformer

        try:
            self._model = SentenceTransformer(
                self.model_name, device=self.device, **model_load_kwargs()
            )
        except Exception as exc:
            if offline_requested():
                raise offline_cache_failure(self.model_name, exc) from exc
            raise

    def encode(self, texts: list[str]) -> np.ndarray:
        """Encode a batch to L2-normalized float32 vectors (N, 512)."""
        self._ensure_loaded()
        assert self._model is not None
        vecs = self._model.encode(
            texts, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False
        )
        return vecs.astype(np.float32)

    def encode_one(self, text: str) -> np.ndarray:
        """Encode a single query; returns a (512,) vector."""
        return self.encode([text])[0]

    @classmethod
    def shared(cls) -> "MultilingualClipTextEncoder":
        if cls._shared is None:
            cls._shared = cls()
        return cls._shared


class SiglipTextEncoder:
    """Track C: SigLIP 2 text tower, matching a re-embedded SigLIP 2 corpus.

    ``embed_space`` is the model's short name (e.g. ``siglip2-base-patch16-224``)
    and must equal the ``embed_space`` recorded in the re-embedded corpus's
    meta.json — searching a SigLIP 2 corpus with any other tower is the silent
    wrong-space failure this whole provenance chain exists to prevent.

    SigLIP 2 was trained on multilingual data, so it handles Vietnamese natively.
    """

    _shared: ClassVar[dict[str, "SiglipTextEncoder"]] = {}

    handles_vietnamese: ClassVar[bool] = True

    # SigLIP 2's context is a fixed 64 tokens and the processor always
    # appends a trailing EOS (confirmed by encoding a 200-word string and
    # inspecting the last id), so 63 is the real content budget — see
    # query_chunk.split_for_context.
    max_content_tokens: ClassVar[int] = 63

    def __init__(
        self, model_name: str = "google/siglip2-base-patch16-224", device: str = "cpu"
    ) -> None:
        self.model_name = model_name
        # Short name = embed_space id, so a corpus built with --embed-space
        # siglip2-base-patch16-224 matches an encoder loaded from the full path.
        self.embed_space = model_name.rsplit("/", 1)[-1]
        self.device = device
        self._model = None
        self._processor = None

    def _ensure_tokenizer(self) -> None:
        """Load just the processor/tokenizer, not the full vision+text model.

        Mirrors ``ClipTextEncoder._ensure_tokenizer`` — ``count_tokens`` runs
        while chunking a query and should not force a model load on its own;
        ``_ensure_loaded`` reuses this processor instead of creating a second.
        """
        if self._processor is not None:
            return
        from transformers import AutoProcessor

        try:
            self._processor = AutoProcessor.from_pretrained(self.model_name, **model_load_kwargs())
        except Exception as exc:
            if offline_requested():
                raise offline_cache_failure(self.model_name, exc) from exc
            raise

    def _ensure_loaded(self) -> None:
        if self._model is not None:
            return
        from transformers import AutoModel

        try:
            self._model = AutoModel.from_pretrained(self.model_name, **model_load_kwargs()).to(
                self.device
            )
        except Exception as exc:
            if offline_requested():
                raise offline_cache_failure(self.model_name, exc) from exc
            raise
        self._model.eval()
        self._ensure_tokenizer()

    def count_tokens(self, text: str) -> int:
        """Content-token count SigLIP 2 would produce, excluding the trailing
        EOS the processor always appends — directly comparable to
        ``max_content_tokens``. Unpadded/untruncated, so it reports the true
        length even for text far longer than the fixed 64-token context.
        """
        self._ensure_tokenizer()
        assert self._processor is not None
        ids = self._processor.tokenizer(text)["input_ids"]
        return len(ids) - 1

    def encode(self, texts: list[str]) -> np.ndarray:
        """Encode a batch to L2-normalized float32 vectors (N, dim)."""
        import torch

        self._ensure_loaded()
        assert self._model is not None
        assert self._processor is not None
        # SigLIP 2 uses a fixed 64-token max with padding="max-length"; the
        # processor truncates longer text (guarded/split upstream for long AIC
        # descriptions).
        inputs = self._processor(
            text=texts, return_tensors="pt", padding="max_length", truncation=True
        ).to(self.device)
        with torch.no_grad():
            feats = self._model.get_text_features(**inputs)
            # Some transformers versions (e.g. 5.14) return a ModelOutput whose
            # pooler_output IS the SigLIP text embedding (no separate projection);
            # the image side extracts pooler_output identically so both land in
            # the same contrastive space. Normalize to match the corpus.
            if not torch.is_tensor(feats):
                feats = feats.pooler_output
            feats = feats / feats.norm(dim=-1, keepdim=True)
        return feats.cpu().numpy().astype(np.float32)

    def encode_one(self, text: str) -> np.ndarray:
        return self.encode([text])[0]

    @classmethod
    def shared(cls, model_name: str = "google/siglip2-base-patch16-224") -> "SiglipTextEncoder":
        if model_name not in cls._shared:
            cls._shared[model_name] = cls(model_name)
        return cls._shared[model_name]


def make_text_encoder(embed_space: str, device: str = "cpu"):
    """Return the text encoder whose output lives in ``embed_space``.

    ``embed_space`` is the value recorded in a corpus's meta.json, so passing
    ``corpus.embed_space`` here always yields a tower that searches that corpus
    in the right space. Track A (multilingual) is preferred for the legacy CLIP
    space because it also handles Vietnamese; the English-only OpenAI tower is
    still available explicitly via ``ClipTextEncoder``.
    """
    if embed_space in (OPENAI_CLIP_EMBED_SPACE, "", None):
        return MultilingualClipTextEncoder(device=device)
    if embed_space.startswith("siglip2"):
        return SiglipTextEncoder(model_name=f"google/{embed_space}", device=device)
    raise ValueError(
        f"no text encoder registered for embed_space={embed_space!r}; "
        f"add one to backend/aic/encoder.make_text_encoder"
    )
