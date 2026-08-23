"""Synthetic keyframe-scale performance probe for the ranked BM25 primitive.

This creates no artifact and measures no retrieval quality.  Its default size
matches the 177,321 mapped keyframes in batch 1; timings are observations, not
acceptance thresholds.
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
import time
import tracemalloc
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.aic.console import ensure_utf8_console  # noqa: E402
from backend.aic.lexical import BM25Index, tokenize_ocr  # noqa: E402

DEFAULT_DOCUMENTS = 177_321


def run_smoke(n_documents: int, top_k: int) -> dict:
    """Build/search a deterministic synthetic corpus and return measurements."""
    if n_documents < 1:
        raise ValueError("documents must be positive")
    tracemalloc.start()
    started = time.perf_counter()
    documents = {
        f"kf-{index:06d}": f"common screen token{index % 4096:04d}" for index in range(n_documents)
    }
    index = BM25Index(documents)
    load_s = time.perf_counter() - started

    search_started = time.perf_counter()
    hits = index.search(tokenize_ocr("TOKEN2048"), top_k=top_k)
    search_s = time.perf_counter() - search_started
    current_bytes, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {
        "documents": n_documents,
        "indexed_documents": len(index),
        "top_k": top_k,
        "hits": len(hits),
        "load_seconds": round(load_s, 6),
        "search_seconds": round(search_s, 6),
        "tracemalloc_current_mib": round(current_bytes / (1024 * 1024), 2),
        "tracemalloc_peak_mib": round(peak_bytes / (1024 * 1024), 2),
        "python": platform.python_version(),
        "platform": platform.platform(),
    }


def main() -> int:
    ensure_utf8_console()
    parser = argparse.ArgumentParser()
    parser.add_argument("--documents", type=int, default=DEFAULT_DOCUMENTS)
    parser.add_argument("--top-k", type=int, default=100)
    args = parser.parse_args()
    print(json.dumps(run_smoke(args.documents, args.top_k), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
