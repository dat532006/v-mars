"""Split an arm's cost into the part that grows with N and the part that does not.

Plan 18/8 V4 asks how much of arm3's ~950 ms is translation and how much is
matmul, because only the second grows when the corpus goes 3,52x. Two things
came out of running the end-to-end bench first:

1. **No part of arm3 is translation.** ``arm3`` has ``query_source="vi"`` and
   feeds raw Vietnamese to a Vietnamese-capable tower; the service only reaches
   for NMT on an arm that wants English *and* has no typed/precomputed English.
   On the competition path (typed EN, or the precomputed column) the translation
   cost inside a search is zero, and the ~13,4 s/query VinAI cost sits outside
   the submission window entirely.
2. **The end-to-end bench cannot resolve the split.** Two 30-query runs on the
   *same* scaled corpus came out 2986 ms and 2118 ms apart -- the B5 batch-noise
   swing is bigger than the effect being measured.

So this measures the two pieces directly and repeatedly instead: encode the same
texts through the same tower (N-independent), then run ``retrieve_candidates``
against the baseline and the 3,52x corpus with a *pre-encoded* vector
(N-dependent). Same function the arms call, no HTTP, no NMT, no slot filling.

    py runs/a1_rehearsal/arm_decomposition.py --repeats 3
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

from backend.aic.corpus import load_corpus  # noqa: E402
from backend.aic.encoder import make_text_encoder  # noqa: E402
from backend.aic.retrieval import retrieve_candidates  # noqa: E402
from backend.aic.service import CANDIDATE_POOL_SIZE, encode_chunked_query  # noqa: E402

BASELINE = REPO_ROOT / "data" / "aic_corpus_so400m_reshot"
SCALED = Path("D:/aic_scale_test/aic_corpus_so400m_x352")
OUT = REPO_ROOT / "runs" / "a1_rehearsal" / "scale" / "arm_decomposition.json"


def p50(values: list[float]) -> float:
    return round(statistics.median(values), 1)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--queries", default="runs/a1_rehearsal/queries_pack.jsonl")
    parser.add_argument("--limit", type=int, default=30)
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()

    queries = [
        json.loads(line)
        for line in (REPO_ROOT / args.queries).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ][: args.limit]

    baseline = load_corpus(BASELINE, verify_hash=True)
    scaled = load_corpus(SCALED, verify_hash=True)
    print(f"baseline rows={len(baseline.rows)}  scaled rows={len(scaled.rows)}")

    encoder = make_text_encoder(baseline.embed_space)
    encoder.encode_one("warm the tower")

    report: dict[str, dict] = {}
    for channel, mode, field in (("arm2_en", "off", "query_en"), ("arm3_vi", "mean", "query_vi")):
        encode_ms: list[float] = []
        vectors = []
        for _ in range(args.repeats):
            for query in queries:
                text = query.get(field, "")
                started = time.perf_counter()
                vec = encode_chunked_query(encoder, text, mode)
                encode_ms.append((time.perf_counter() - started) * 1000)
                vectors.append(vec)
        vectors = vectors[: len(queries)]

        search_ms: dict[str, list[float]] = {"baseline": [], "scaled": []}
        for name, corpus in (("baseline", baseline), ("scaled", scaled)):
            for _ in range(args.repeats):
                for vec in vectors:
                    started = time.perf_counter()
                    retrieve_candidates(vec, corpus, CANDIDATE_POOL_SIZE)
                    search_ms[name].append((time.perf_counter() - started) * 1000)

        report[channel] = {
            "encode_p50_ms": p50(encode_ms),
            "retrieve_baseline_p50_ms": p50(search_ms["baseline"]),
            "retrieve_scaled_p50_ms": p50(search_ms["scaled"]),
            "retrieve_ratio": round(p50(search_ms["scaled"]) / p50(search_ms["baseline"]), 2),
            "translation_ms": 0.0,  # typed/precomputed EN: no NMT on this path at all
            "n_queries": len(queries),
            "repeats": args.repeats,
        }
        print(json.dumps({channel: report[channel]}, indent=1))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"-> {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
