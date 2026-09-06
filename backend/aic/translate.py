"""Local VI→EN translation (Track B) — one implementation, three consumers.

Extracted from ``scripts/aic_translate_queries.py`` (T1.1/T2) so the batch CLI,
the precompute producer (``scripts/aic_precompute_queries.py``) and the live
operator service (``backend/aic/service.AicSearchService.translate``) all run
the *same* decoder settings. Translation quality is the single biggest measured
lever in this project — NLLB-200-distilled-600M scored 0.2700 and
``vinai/vinai-translate-vi2en-v2`` scored 0.3860 through the same CLIP tower —
so two copies drifting apart would silently move the score.

vinai's card states the model is sentence-level, so a multi-sentence BTC query is
split, translated per sentence and rejoined; a paragraph fed in whole loses the
tail sentences.

Cost on this CPU: **11.5 s/query** (docs/Reports/Round1/_archive/tongketfinaltest.md §4). That is
why :class:`VinaiTranslator` keeps the model resident and why the service treats
live NMT as opt-in rather than a default.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

from backend.aic.offline import (
    model_load_kwargs,
    offline_cache_failure,
    offline_requested,
)

VINAI = "vinai/vinai-translate-vi2en-v2"
NLLB = "facebook/nllb-200-distilled-600M"
SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")

DEFAULT_BEAMS = 5


def _sentences(text: str) -> list[str]:
    parts = [part.strip() for part in SENTENCE_SPLIT.split(text.strip()) if part.strip()]
    return parts or [text.strip()]


def resolve_device(device: str = "auto") -> str:
    """Resolve ``"auto"`` to cuda when torch sees a GPU, else cpu."""
    if device != "auto":
        return device
    import torch

    return "cuda" if torch.cuda.is_available() else "cpu"


class VinaiTranslator:
    """Resident ``vinai-translate-vi2en-v2`` decoder.

    Same tokenizer/generate configuration as :func:`translate_vinai`, held open
    across calls. Not thread-safe on its own — ``AicSearchService`` serializes
    access behind a lock.
    """

    def __init__(
        self,
        device: str = "auto",
        beams: int = DEFAULT_BEAMS,
        *,
        model_source: str | Path = VINAI,
        local_files_only: bool = False,
    ) -> None:
        self.device = resolve_device(device)
        self.beams = beams
        self.model_source = os.fspath(model_source)
        self.local_files_only = local_files_only or offline_requested()
        self._tokenizer = None
        self._model = None
        self._start_id: int | None = None

    def _ensure_loaded(self) -> None:
        if self._model is not None:
            return
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

        # Loading the mBART tokenizer needs sentencepiece AND protobuf installed;
        # without them transformers>=5 silently falls back to a TikToken extractor
        # and dies with a confusing "`tiktoken` is required" error.
        try:
            tokenizer = AutoTokenizer.from_pretrained(
                self.model_source,
                src_lang="vi_VN",
                local_files_only=self.local_files_only,
            )
            model = (
                AutoModelForSeq2SeqLM.from_pretrained(
                    self.model_source,
                    local_files_only=self.local_files_only,
                )
                .to(self.device)
                .eval()
            )
        except Exception as exc:
            if offline_requested():
                raise offline_cache_failure(self.model_source, exc) from exc
            raise
        start_id = tokenizer.convert_tokens_to_ids("en_XX")
        if start_id is None or start_id == tokenizer.unk_token_id:
            start_id = tokenizer.lang_code_to_id["en_XX"]  # transformers < 5
        self._tokenizer, self._model, self._start_id = tokenizer, model, start_id

    def translate_many(self, texts: list[str]) -> list[str]:
        import torch

        self._ensure_loaded()
        assert self._tokenizer is not None and self._model is not None
        out: list[str] = []
        for text in texts:
            batch = self._tokenizer(
                _sentences(text),
                padding=True,
                truncation=True,
                max_length=512,
                return_tensors="pt",
            ).to(self.device)
            with torch.no_grad():
                generated = self._model.generate(
                    input_ids=batch.input_ids,
                    attention_mask=batch.attention_mask,
                    decoder_start_token_id=self._start_id,
                    num_beams=self.beams,
                    early_stopping=True,
                    max_length=512,
                )
            out.append(" ".join(self._tokenizer.batch_decode(generated, skip_special_tokens=True)))
        return out

    def translate(self, text: str) -> str:
        return self.translate_many([text])[0]


def translate_vinai(texts: list[str], device: str, beams: int) -> list[str]:
    """Batch VI→EN with vinai; identical decoding to :class:`VinaiTranslator`."""
    return VinaiTranslator(device=device, beams=beams).translate_many(texts)


def translate_nllb(texts: list[str], device: str, beams: int) -> list[str]:
    import torch
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    try:
        tokenizer = AutoTokenizer.from_pretrained(NLLB, src_lang="vie_Latn", **model_load_kwargs())
        model = AutoModelForSeq2SeqLM.from_pretrained(NLLB, **model_load_kwargs()).to(device).eval()
    except Exception as exc:
        if offline_requested():
            raise offline_cache_failure(NLLB, exc) from exc
        raise
    eng_id = tokenizer.convert_tokens_to_ids("eng_Latn")

    out: list[str] = []
    for start in range(0, len(texts), 8):
        batch = tokenizer(
            texts[start : start + 8],
            padding=True,
            truncation=True,
            max_length=200,
            return_tensors="pt",
        ).to(device)
        with torch.no_grad():
            generated = model.generate(
                **batch, forced_bos_token_id=eng_id, max_length=200, num_beams=beams
            )
        out.extend(tokenizer.batch_decode(generated, skip_special_tokens=True))
    return out


BACKENDS = {"vinai": translate_vinai, "nllb": translate_nllb}
