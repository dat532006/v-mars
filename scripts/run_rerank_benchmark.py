"""Run W4 rerank benchmark on a GPU runtime.

This script is intended for Kaggle/GPU after setting ENABLE_VLM_RERANK=true.
It does not install model dependencies and is not meant to be run in sandbox.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Both imports below are repo-root-absolute (``backend.``/``scripts.``), which
# only resolve when the repo root is on sys.path — running this file directly
# put ``scripts/`` there instead, so ``py scripts/run_rerank_benchmark.py``
# died on ModuleNotFoundError before argparse ever ran.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.search.rerank import rerank_results  # noqa: E402
from scripts.benchmark import (  # noqa: E402
    hit_at_k,
    load_ground_truth,
    load_queries,
    mrr,
    precision_at_k,
)


def _query_id(query: dict[str, Any], index: int) -> str:
    return str(query.get("query_id") or query.get("id") or f"q{index + 1:03d}")


def _query_text(query: dict[str, Any]) -> str:
    return str(query.get("query_vi") or query.get("query") or query.get("query_en") or "")


def _load_baseline_results(path: Path) -> dict[str, list[dict[str, Any]]]:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def evaluate_mode(
    queries: list[dict[str, Any]],
    ground_truth: dict[str, list[str]],
    baseline_results: dict[str, list[dict[str, Any]]],
    mode: str,
    top_k: int,
) -> dict[str, Any]:
    p5_values: list[float] = []
    p10_values: list[float] = []
    hit10_values: list[float] = []
    mrr_values: list[float] = []
    skipped = 0
    for index, query in enumerate(queries):
        qid = _query_id(query, index)
        results = baseline_results.get(qid, [])
        out = rerank_results(
            results,
            query_text=_query_text(query),
            rerank_mode=mode,
            top_k=top_k,
            enabled=True,
        )
        skipped += int(bool(out["meta"].get("rerank_skipped")))
        retrieved = [str(item.get("frame_id")) for item in out["results"]]
        relevant = set(ground_truth.get(qid, []))
        p5_values.append(precision_at_k(retrieved, relevant, 5))
        p10_values.append(precision_at_k(retrieved, relevant, 10))
        hit10_values.append(hit_at_k(retrieved, relevant, 10))
        mrr_values.append(mrr(retrieved, relevant))
    count = len(queries) or 1
    # Milestone gate (QĐ-W4-1) = hit@10 >= 0.5 AND MRR >= 0.4; p@5/p@10 only
    # compare configs (GT ceiling ~0.25). Keep metric names consistent with
    # scripts/benchmark.py so rerank numbers feed the same KPI gate.
    return {
        "mode": mode,
        "queries": len(queries),
        "skipped": skipped,
        "p@5": sum(p5_values) / count,
        "p@10": sum(p10_values) / count,
        "hit@10": sum(hit10_values) / count,
        "mrr": sum(mrr_values) / count,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--queries", default="data/eval/queries.jsonl")
    parser.add_argument("--ground-truth", default="data/eval/ground_truth_w2_verified.jsonl")
    parser.add_argument(
        "--baseline-results",
        required=True,
        help="JSON mapping query_id -> fused SearchResult list produced before rerank.",
    )
    parser.add_argument("--top-k", type=int, default=30)
    parser.add_argument("--out-dir", default="data/eval/reports")
    args = parser.parse_args()

    if os.getenv("ENABLE_VLM_RERANK", "false").lower() != "true":
        raise SystemExit("Set ENABLE_VLM_RERANK=true before running real VLM benchmark")

    queries = load_queries(args.queries)
    ground_truth = load_ground_truth(args.ground_truth)
    baseline_results = _load_baseline_results(Path(args.baseline_results))
    report = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "top_k": args.top_k,
        "results": [
            evaluate_mode(queries, ground_truth, baseline_results, "frame", args.top_k),
            evaluate_mode(queries, ground_truth, baseline_results, "clip", args.top_k),
        ],
    }

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"rerank_benchmark_w4_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
