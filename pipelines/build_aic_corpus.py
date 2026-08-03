"""Build the AIC 2026 corpus artifact from Tier-0 data (one-time, CPU-only).

Reads:
    data/map-keyframes-aic25-b1/map-keyframes/*.csv
    data/clip-features-32-aic25-b1/clip-features-32/*.npy

Writes:
    data/aic_corpus/{features.npy, rows.jsonl, meta.json}

Usage:
    py pipelines/build_aic_corpus.py
    py pipelines/build_aic_corpus.py --features-dir ... --map-dir ... --out ...
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

# Allow running as a plain script (python pipelines/build_aic_corpus.py).
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.corpus import (  # noqa: E402
    DEFAULT_CORPUS_DIR,
    DEFAULT_FEATURES_DIR,
    build_corpus,
    save_corpus,
)
from backend.aic.keyframe_map import DEFAULT_MAP_KEYFRAMES_DIR, KeyframeMap  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Build AIC 2026 corpus artifact")
    parser.add_argument("--map-dir", default=str(DEFAULT_MAP_KEYFRAMES_DIR))
    parser.add_argument("--features-dir", default=str(DEFAULT_FEATURES_DIR))
    parser.add_argument("--out", default=str(DEFAULT_CORPUS_DIR))
    args = parser.parse_args()

    t0 = time.time()
    print(f"[build] loading keyframe map from {args.map_dir} ...")
    kmap = KeyframeMap.load(args.map_dir)
    print(f"[build] {len(kmap)} videos, {kmap.total_keyframes()} keyframes")

    print(f"[build] assembling features from {args.features_dir} ...")
    corpus = build_corpus(kmap, features_dir=args.features_dir)

    meta = save_corpus(corpus, out_dir=args.out)
    dt = time.time() - t0
    print(f"[build] wrote {args.out}")
    print(f"[build] meta: {meta}")
    print(f"[build] done in {dt:.1f}s")


if __name__ == "__main__":
    main()
