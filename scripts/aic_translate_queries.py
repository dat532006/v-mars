"""Translate a Vietnamese query file to English with a local NMT model (Track B).

Self-hosted, no external API — the contest forbids one, and a leftover API key
plus no network is a 10 s timeout per query mid-round.

Model choice matters more than anything else measured this session: on the
100-query BTC set, NLLB-200-distilled-600M scored 0.2700 and
``vinai/vinai-translate-vi2en-v2`` scored 0.3860 through the *same* CLIP tower.
NLLB mistranslates culture-specific terms ("múa lân" -> "seagull dance");
vinai is Vietnamese-specialised and gets "lion dance".

vinai's card states the model is sentence-level, so a multi-sentence BTC query is
split, translated per sentence and rejoined — a paragraph fed in whole loses the
tail sentences.

Usage:
    py scripts/aic_translate_queries.py data/eval/queries_btc_kis.jsonl \
        -o data/eval/queries_btc_vi2en_vinai.jsonl
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

VINAI = "vinai/vinai-translate-vi2en-v2"
NLLB = "facebook/nllb-200-distilled-600M"
SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def _sentences(text: str) -> list[str]:
    parts = [part.strip() for part in SENTENCE_SPLIT.split(text.strip()) if part.strip()]
    return parts or [text.strip()]


def translate_vinai(texts: list[str], device: str, beams: int) -> list[str]:
    import torch
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    # Loading the mBART tokenizer needs sentencepiece AND protobuf installed;
    # without them transformers>=5 silently falls back to a TikToken extractor
    # and dies with a confusing "`tiktoken` is required" error.
    tokenizer = AutoTokenizer.from_pretrained(VINAI, src_lang="vi_VN")
    model = AutoModelForSeq2SeqLM.from_pretrained(VINAI).to(device).eval()

    start_id = tokenizer.convert_tokens_to_ids("en_XX")
    if start_id is None or start_id == tokenizer.unk_token_id:
        start_id = tokenizer.lang_code_to_id["en_XX"]  # transformers < 5

    out: list[str] = []
    for text in texts:
        batch = tokenizer(
            _sentences(text), padding=True, truncation=True, max_length=512, return_tensors="pt"
        ).to(device)
        with torch.no_grad():
            generated = model.generate(
                input_ids=batch.input_ids,
                attention_mask=batch.attention_mask,
                decoder_start_token_id=start_id,
                num_beams=beams,
                early_stopping=True,
                max_length=512,
            )
        out.append(" ".join(tokenizer.batch_decode(generated, skip_special_tokens=True)))
    return out


def translate_nllb(texts: list[str], device: str, beams: int) -> list[str]:
    import torch
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(NLLB, src_lang="vie_Latn")
    model = AutoModelForSeq2SeqLM.from_pretrained(NLLB).to(device).eval()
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


def main() -> None:
    parser = argparse.ArgumentParser(description="Local VI->EN translation of a query file")
    parser.add_argument("queries_file", help="JSONL with a query_vi field per row")
    parser.add_argument("-o", "--output", required=True)
    parser.add_argument("--model", choices=sorted(BACKENDS), default="vinai")
    parser.add_argument("--beams", type=int, default=5)
    parser.add_argument("--device", default="auto", help="cuda | cpu | auto")
    args = parser.parse_args()

    rows = [
        json.loads(line)
        for line in Path(args.queries_file).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    missing = [row.get("id") for row in rows if not (row.get("query_vi") or "").strip()]
    if missing:
        raise SystemExit(f"[aic_translate] {len(missing)} row(s) have no query_vi: {missing[:5]}")

    device = args.device
    if device == "auto":
        import torch

        device = "cuda" if torch.cuda.is_available() else "cpu"

    print(f"[aic_translate] {args.model} on {device}, {len(rows)} queries ...", flush=True)
    started = time.time()
    english = BACKENDS[args.model]([row["query_vi"] for row in rows], device, args.beams)
    elapsed = time.time() - started

    with open(args.output, "w", encoding="utf-8") as handle:
        for row, text in zip(rows, english):
            out = {"id": row.get("id") or row.get("query_id"), "query_en": text}
            if row.get("type"):
                out["type"] = row["type"]
            handle.write(json.dumps(out, ensure_ascii=False) + "\n")

    print(
        f"[aic_translate] wrote {args.output} in {elapsed:.1f}s "
        f"({elapsed / max(len(rows), 1):.2f}s/query)"
    )


if __name__ == "__main__":
    main()
