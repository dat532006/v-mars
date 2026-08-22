"""P2 synthetic load test: does a 3,52x corpus still fit and still answer in time?

Plan 18/8 V4. The dense-1s candidate makes the so400m corpus ~3,52x bigger, and
two GO/NO-GO numbers depend on that size and nothing else: ``p50 fusion <=
3000 ms`` and ``peak <= 20 GB``. This answers both a day before the real corpus
arrives, by tiling the features we already have.

What this corpus is and is not:

* it is a **load-test corpus**. Feature rows are repeated, so every query has
  3-4 exact duplicates of every hit. Recall numbers off it are meaningless and
  are not computed here;
* the 873 video ids are **kept**, and each repetition gets its own ``frame_idx``
  and ``shot_id`` block, so ``by_video`` / ``by_frame`` indexing, the media-info
  metadata boost and ``slots.py`` shot-diversity all run on realistic shapes
  rather than degenerate ones;
* arm1 stays on the real BTC CLIP corpus. That is the candidate design (memo
  §7.1: CLIP embeddings are BTC's and are not being re-made), so fusion here
  fuses one baseline-size list with two big ones, exactly as it would on the
  night.

``DEFAULT_ARMS`` is not touched: the service is constructed with a custom
``ArmSpec`` tuple, which is the same code path the API uses.

Two runs, one script, so the N-dependent part of the cost can be separated from
the fixed part::

    py runs/a1_rehearsal/scale_test.py build --factor 3.52
    py runs/a1_rehearsal/scale_test.py bench --corpus baseline
    py runs/a1_rehearsal/scale_test.py bench --corpus scaled

Translation is deliberately typed (``query_en`` from the query file), so no NMT
runs and arm3's time is encode + matmul only -- the split the plan asks for
comes from comparing the two runs, not from a stopwatch inside the arm.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

from backend.aic.corpus import Corpus, CorpusRow, load_corpus, save_corpus  # noqa: E402
from backend.aic.service import DEFAULT_ARMS, AicSearchService  # noqa: E402

SOURCE_CORPUS = REPO_ROOT / "data" / "aic_corpus_so400m_reshot"
SCALE_DIR = Path("D:/aic_scale_test/aic_corpus_so400m_x352")
OUT_DIR = REPO_ROOT / "runs" / "a1_rehearsal" / "scale"


def build(factor: float) -> None:
    source = load_corpus(SOURCE_CORPUS, verify_hash=True)
    n_src = len(source.rows)
    n_out = int(round(n_src * factor))
    reps = -(-n_out // n_src)  # ceil
    print(f"source {n_src} rows x{factor} -> {n_out} rows ({reps} tiled repetitions)")

    features = np.tile(source.features, (reps, 1))[:n_out]
    print(f"features {features.shape} {features.dtype} = {features.nbytes / 1e9:.2f} GB")

    max_frame = max(r.frame_idx for r in source.rows) + 1
    max_shot = max(r.shot_id for r in source.rows) + 1
    max_n = max(r.n for r in source.rows) + 1
    rows: list[CorpusRow] = []
    for i in range(n_out):
        src = source.rows[i % n_src]
        rep = i // n_src
        rows.append(
            CorpusRow(
                row=i,
                video_id=src.video_id,
                # Distinct identity per repetition: duplicate (video_id, n) or
                # (video_id, frame_idx) pairs are exactly what load_corpus
                # fails closed on, and rightly so.
                n=src.n + rep * max_n,
                frame_idx=src.frame_idx + rep * max_frame,
                pts_time=src.pts_time + rep * 100000.0,
                shot_id=src.shot_id + rep * max_shot,
                batch_id=src.batch_id,
            )
        )
    corpus = Corpus(
        features=features,
        rows=rows,
        model_name=source.model_name,
        embed_space=source.embed_space,
    )
    SCALE_DIR.mkdir(parents=True, exist_ok=True)
    meta = save_corpus(corpus, SCALE_DIR)
    print(f"wrote {SCALE_DIR}: {meta['n_rows']} rows, {meta['n_videos']} videos, "
          f"{meta['n_shots']} shots, dim {meta['dim']}")

    check = load_corpus(SCALE_DIR, verify_hash=True)
    print(f"reload with verify_hash=True: OK, {check.features.shape}, space={check.embed_space!r}")


def bench(which: str, limit: int, queries_path: Path) -> None:
    corpus_dir = str(SCALE_DIR) if which == "scaled" else str(SOURCE_CORPUS)
    arms = tuple(
        spec if spec.name == "arm1" else replace(spec, corpus_dir=corpus_dir)
        for spec in DEFAULT_ARMS
    )
    for spec in arms:
        print(f"  {spec.name}: {spec.corpus_dir}")

    queries = [
        json.loads(line)
        for line in queries_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ][:limit]

    service = AicSearchService(arms=arms)
    warm_started = time.perf_counter()
    service.warmup()
    warm_s = time.perf_counter() - warm_started
    print(f"warmup: {warm_s:.1f}s")

    per_arm: dict[str, list[float]] = {"arm1": [], "arm2": [], "arm3": []}
    totals: list[float] = []
    fusion_only: list[float] = []
    degraded = 0
    for i, query in enumerate(queries, start=1):
        started = time.perf_counter()
        outcome = service.search(
            query_vi=query.get("query_vi", ""),
            query_en=query.get("query_en", ""),
            query_id=query["id"],
            k=3,
            top=100,
        )
        elapsed_ms = (time.perf_counter() - started) * 1000
        totals.append(elapsed_ms)
        arm_ms = 0.0
        for arm in outcome.arms:
            arm_elapsed_ms = arm.elapsed_s * 1000
            per_arm.setdefault(arm.name, []).append(arm_elapsed_ms)
            arm_ms += arm_elapsed_ms
        # Everything the fused answer costs that is not the arms themselves.
        fusion_only.append(max(elapsed_ms - arm_ms, 0.0))
        if outcome.degraded:
            degraded += 1
        if i % 10 == 0:
            print(f"  {i}/{len(queries)}", flush=True)

    def p(values: list[float], q: float) -> float:
        return round(statistics.quantiles(values, n=100)[int(q) - 1], 1) if len(values) > 1 else round(values[0], 1)

    report = {
        "corpus": which,
        "corpus_dir": corpus_dir,
        "n_queries": len(queries),
        "warmup_s": round(warm_s, 1),
        "degraded_queries": degraded,
        "total_p50_ms": p(totals, 50),
        "total_p95_ms": p(totals, 95),
        "total_mean_ms": round(statistics.fmean(totals), 1),
        "fusion_overhead_p50_ms": p(fusion_only, 50),
        "arms": {
            name: {
                "p50_ms": p(values, 50),
                "p95_ms": p(values, 95),
                "mean_ms": round(statistics.fmean(values), 1),
            }
            for name, values in per_arm.items()
            if values
        },
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"scale_bench_{which}.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=1))
    print(f"-> {out}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("phase", choices=["build", "bench"])
    parser.add_argument("--factor", type=float, default=3.52)
    parser.add_argument("--corpus", choices=["baseline", "scaled"], default="scaled")
    parser.add_argument("--limit", type=int, default=30)
    parser.add_argument("--queries", default="runs/a1_rehearsal/queries_pack.jsonl")
    args = parser.parse_args()

    if args.phase == "build":
        build(args.factor)
        return 0
    bench(args.corpus, args.limit, REPO_ROOT / args.queries)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
