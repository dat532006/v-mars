"""Where does the *correct* video actually rank in TRAKE stage-1?

`aic_trake` only fills slots from the winning video (+ the hedge), so a
submission that misses the target says nothing about *why*. This reuses the
script's own stage-1 functions and prints the target's position in the cheap
prefilter and in the temporal-order DP re-rank, for both event languages.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(r"C:/Users/Admin/Code/AI Challenge")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from backend.aic.corpus import load_corpus  # noqa: E402
from backend.aic.service import build_encoder  # noqa: E402

import aic_trake  # noqa: E402

TARGETS = {"r1q04": "L26_V194", "r1q18": "L26_V012"}
CORPUS = ROOT / "data/aic_corpus_so400m_reshot"
QUERIES = ROOT / "runs/btc_real/queries_trake.jsonl"


def report(tag, qid, target, scores_all, by_video, n_events):
    quick = []
    for vid, rows in by_video.items():
        if len(rows) < n_events:
            continue
        sub = scores_all[[r.row for r in rows], :]
        quick.append((vid, float(sub.max(axis=0).sum())))
    quick.sort(key=lambda t: -t[1])
    names = [v for v, _ in quick]
    pos = names.index(target) + 1 if target in names else None
    print(f"  [{tag}] prefilter rank of {target}: {pos}/{len(names)}  top5={names[:5]}")
    for depth in (50, len(names)):
        ranked = aic_trake.rank_candidate_videos(scores_all, by_video, n_events, depth)
        dp = [v for v, _s, _p in ranked]
        dpp = dp.index(target) + 1 if target in dp else None
        print(f"  [{tag}] DP(stage1={depth}) rank of {target}: {dpp}  top5={dp[:5]}")


def main() -> int:
    corpus = load_corpus(str(CORPUS))
    by_video = aic_trake.group_rows_by_video(corpus)
    encoder = build_encoder("auto", corpus)
    rows = [json.loads(line) for line in QUERIES.open(encoding="utf-8") if line.strip()]

    for row in rows:
        qid = row["id"]
        if qid not in TARGETS:
            continue
        target = TARGETS[qid]
        print(f"=== {qid} -> {target} ===")
        for key in ("events_en", "events_vi"):
            texts = row.get(key)
            if not texts:
                continue
            vecs = np.asarray(encoder.encode(list(texts)))
            scores_all = corpus.features @ vecs.T
            report(key, qid, target, scores_all, by_video, len(texts))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
