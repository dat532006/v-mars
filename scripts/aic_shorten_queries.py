"""Derive a shortened "main scene" query file from a full BTC query file.

Plan32GB §4 experiment 2. The BTC descriptions are dense paragraphs and every
tower truncates them: 80/100 exceed CLIP's 77-token context and 100/100 exceed
SigLIP's 64 when written in Vietnamese
(docs/Reports/Round1/_archive/tongketfinaltest.md §11.2). Two opposite remedies are possible and
only measurement separates them:

* keep everything and pool the chunks (``--query-chunking mean``) — measured
  **+0.0200** on the fused score;
* keep only the sentence that names the main scene and drop the rest.

The second is the one this script prepares. It is a genuine hypothesis, not an
obvious win: W2 already refuted naive truncation on CLIP (0.3860 → 0.3120), and
the plausible mechanism there — "restore the tail" — turned out to be wrong.

Deterministic and inspectable on purpose: sentence split on terminal
punctuation, keep the first ``--sentences`` sentences, never re-order or
paraphrase. Nothing here calls a model.

    py scripts/aic_shorten_queries.py data/eval/queries_btc_vi.jsonl \\
        -o runs/t3/queries_btc_vi_short1.jsonl --field query_vi --sentences 1
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.atomic_io import atomic_write_text  # noqa: E402
from backend.aic.console import ensure_utf8_console  # noqa: E402
from backend.aic.translate import SENTENCE_SPLIT  # noqa: E402

ensure_utf8_console()


def first_sentences(text: str, count: int) -> str:
    parts = [p.strip() for p in SENTENCE_SPLIT.split(text.strip()) if p.strip()]
    if not parts:
        return text.strip()
    return " ".join(parts[:count])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("queries_file")
    parser.add_argument("-o", "--output", required=True)
    parser.add_argument("--field", default="query_vi", help="field to shorten in place")
    parser.add_argument("--sentences", type=int, default=1)
    args = parser.parse_args()

    rows = [
        json.loads(line)
        for line in Path(args.queries_file).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    kept_words = 0
    orig_words = 0
    unchanged = 0
    with atomic_write_text(args.output, newline="\n") as handle:
        for row in rows:
            text = (row.get(args.field) or "").strip()
            if not text:
                raise SystemExit(f"{row.get('id')}: no {args.field!r}")
            short = first_sentences(text, args.sentences)
            orig_words += len(text.split())
            kept_words += len(short.split())
            unchanged += short == text
            handle.write(json.dumps({**row, args.field: short}, ensure_ascii=False) + "\n")

    print(
        f"[shorten] wrote {args.output}: {len(rows)} queries, first {args.sentences} sentence(s); "
        f"kept {kept_words}/{orig_words} words ({100 * kept_words / max(orig_words, 1):.1f}%), "
        f"{unchanged} already short enough to be unchanged"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
