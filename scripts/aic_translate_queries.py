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
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.translate import (  # noqa: E402
    BACKENDS,
    NLLB,
    SENTENCE_SPLIT,
    VINAI,
    resolve_device,
    translate_nllb,
    translate_vinai,
)

__all__ = [
    "BACKENDS",
    "NLLB",
    "SENTENCE_SPLIT",
    "VINAI",
    "main",
    "translate_nllb",
    "translate_vinai",
]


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

    device = resolve_device(args.device)

    print(f"[aic_translate] {args.model} on {device}, {len(rows)} queries ...", flush=True)
    started = time.time()
    english = BACKENDS[args.model]([row["query_vi"] for row in rows], device, args.beams)
    elapsed = time.time() - started

    if len(english) != len(rows):
        # `zip` stops at the shorter side, so a backend that returned fewer
        # translations wrote a short file and exited 0. The queries that fell
        # off the end have no English at all, and the arms that search on the
        # English vector silently skip them (R3-06).
        raise SystemExit(
            f"[aic_translate] {args.model} returned {len(english)} translations for "
            f"{len(rows)} queries — refusing to write a file that is missing "
            f"{len(rows) - len(english)} of them"
        )

    with open(args.output, "w", encoding="utf-8") as handle:
        for row, text in zip(rows, english, strict=True):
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
