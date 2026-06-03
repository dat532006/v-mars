"""V-MARS Benchmark — evaluate search quality against API.

Usage:
    py scripts/benchmark.py
    py scripts/benchmark.py --queries data/eval/sample_queries.jsonl
    py scripts/benchmark.py --ground-truth data/eval/ground_truth.jsonl
    py scripts/benchmark.py --api-url http://localhost:8000 --top-k 20
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen


def load_queries(path: str) -> list[dict]:
    """Load queries from JSONL file."""
    queries = []
    with Path(path).open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                queries.append(json.loads(line))
    return queries


def load_ground_truth(path: str) -> dict[str, list[str]]:
    """Load ground truth: query_id -> list of relevant frame_ids."""
    gt = {}
    with Path(path).open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                item = json.loads(line)
                gt[item["query_id"]] = item.get("relevant_frames", [])
    return gt


def search_api(
    api_url: str,
    query: str,
    top_k: int,
    use_ocr: bool | None = None,
) -> dict:
    """Call POST /api/search and return response.

    When use_ocr is specified, sends filters.use_ocr explicitly.
    When None, uses the API default (currently True).
    """
    payload: dict[str, Any] = {"query": query, "top_k": top_k}
    if use_ocr is not None:
        payload["filters"] = {"use_ocr": use_ocr}
    body = json.dumps(payload).encode("utf-8")
    req = Request(
        f"{api_url}/api/search",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    with urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_query_id(query: dict, index: int) -> str:
    """Get query id from either benchmark or evaluation schema."""
    return str(query.get("query_id") or query.get("id") or f"q{index + 1:03d}")


def get_query_text(query: dict) -> str:
    """Get query text from either benchmark or evaluation schema."""
    return str(
        query.get("query")
        or query.get("query_en")
        or query.get("query_vi")
        or query.get("query_text")
        or ""
    )


def precision_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    """Compute Precision@K."""
    if not relevant or k == 0:
        return 0.0
    top_k = retrieved[:k]
    hits = sum(1 for fid in top_k if fid in relevant)
    return hits / k


def mrr(retrieved: list[str], relevant: set[str]) -> float:
    """Compute Mean Reciprocal Rank."""
    for i, fid in enumerate(retrieved):
        if fid in relevant:
            return 1.0 / (i + 1)
    return 0.0


def classify_ocr_status(
    use_ocr_arg: str | None,
    warnings: list[str],
    models_used: list[str],
) -> str:
    """Classify whether an OCR benchmark call used OCR or fell back."""
    if use_ocr_arg == "false":
        return "disabled"
    if "ocr_engine_not_available" in warnings:
        return "fallback_vector_only"
    if "ocr_engine_failed" in warnings:
        return "fallback_vector_only"
    if "ocr_data_not_available" in warnings:
        return "fallback_data_missing"
    if any("ocr" in model.lower() for model in models_used):
        return "hybrid_used"
    if use_ocr_arg == "true":
        return "unknown_no_ocr_evidence"
    return "api_default"


def main() -> None:
    # Vietnamese query text crashes a cp1252 Windows console; force UTF-8 output.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="V-MARS Benchmark")
    parser.add_argument("--queries", default="data/eval/queries.jsonl")
    parser.add_argument("--ground-truth", default=None, help="Ground truth JSONL (optional)")
    parser.add_argument("--api-url", default="http://localhost:8000")
    parser.add_argument("--top-k", type=int, default=20)
    parser.add_argument("--output-dir", default="data/eval/reports")
    parser.add_argument(
        "--use-ocr",
        type=str,
        default=None,
        choices=["true", "false"],
        help="Explicit use_ocr filter. Omit to use API default.",
    )
    parser.add_argument(
        "--label",
        default="smoke",
        help="Config label for the report/experiment log (e.g. smoke, vector_only, hybrid).",
    )
    args = parser.parse_args()

    ocr_flag: bool | None = None
    if args.use_ocr is not None:
        ocr_flag = args.use_ocr == "true"

    # Check API connection
    try:
        health_req = Request(f"{args.api_url}/api/health")
        with urlopen(health_req, timeout=5) as resp:
            health = json.loads(resp.read().decode("utf-8"))
        print(f"[benchmark] API connected: {health.get('data', {}).get('status', '?')}")
    except (URLError, OSError) as e:
        print(f"[benchmark] ERROR: Cannot connect to API at {args.api_url}")
        print(f"  {e}")
        print("  Start the server first: py -m uvicorn backend.app:app --port 8000")
        sys.exit(1)

    queries = load_queries(args.queries)
    print(f"[benchmark] Loaded {len(queries)} queries from {args.queries}")

    gt = {}
    has_gt = False
    if args.ground_truth and Path(args.ground_truth).exists():
        gt = load_ground_truth(args.ground_truth)
        has_gt = True
        print(f"[benchmark] Ground truth loaded: {len(gt)} queries")

    results = []
    total_time = 0.0
    p5_scores, p10_scores, mrr_scores = [], [], []
    completed_queries = 0
    failed_queries = 0
    skipped_queries = 0
    fallback_count = 0
    hybrid_used_count = 0
    ocr_engine_not_available_count = 0
    ocr_engine_failed_count = 0
    ocr_data_missing_count = 0
    mock_query_count = 0

    for index, q in enumerate(queries):
        qid = get_query_id(q, index)
        query_text = get_query_text(q)
        if not query_text:
            print(f"  [{qid}] SKIP: empty query text")
            skipped_queries += 1
            results.append(
                {
                    "query_id": qid,
                    "status": "skipped",
                    "error": "empty query text",
                }
            )
            continue
        print(f"  [{qid}] {query_text[:50]}...", end=" ")

        start = time.time()
        try:
            resp = search_api(args.api_url, query_text, args.top_k, use_ocr=ocr_flag)
        except Exception as e:
            print(f"ERROR: {e}")
            failed_queries += 1
            results.append(
                {
                    "query_id": qid,
                    "query": query_text,
                    "status": "request_failed",
                    "error": str(e),
                }
            )
            continue
        elapsed = time.time() - start
        data = resp.get("data") or {}
        meta = resp.get("meta") or {}
        warnings = list(meta.get("warnings") or [])
        models_used = list(meta.get("models_used") or [])
        query_plan = data.get("query_plan") or {}
        ocr_status = classify_ocr_status(args.use_ocr, warnings, models_used)

        if "ocr_engine_not_available" in warnings:
            ocr_engine_not_available_count += 1
        if "ocr_engine_failed" in warnings:
            ocr_engine_failed_count += 1
        if "ocr_data_not_available" in warnings:
            ocr_data_missing_count += 1
        if ocr_status == "fallback_vector_only":
            fallback_count += 1
        if ocr_status == "hybrid_used":
            hybrid_used_count += 1
        if any("mock" in model.lower() for model in models_used):
            mock_query_count += 1

        success = bool(resp.get("success", True))
        if not success:
            failed_queries += 1
            entry = {
                "query_id": qid,
                "query": query_text,
                "status": "api_failed",
                "success": False,
                "message": resp.get("message", ""),
                "warnings": warnings,
                "models_used": models_used,
                "query_plan": query_plan,
                "ocr_status": ocr_status,
                "latency_ms": int(elapsed * 1000),
            }
            results.append(entry)
            print(f"API_FAILED, {int(elapsed * 1000)}ms")
            continue

        total_time += elapsed
        completed_queries += 1

        search_results = data.get("results", [])
        retrieved_ids = [
            str(r.get("frame_id")) for r in search_results if r.get("frame_id") is not None
        ]

        entry = {
            "query_id": qid,
            "query": query_text,
            "status": "completed",
            "success": True,
            "message": resp.get("message", ""),
            "warnings": warnings,
            "models_used": models_used,
            "query_plan": query_plan,
            "ocr_status": ocr_status,
            "num_results": len(search_results),
            "latency_ms": int(elapsed * 1000),
            "top5_frames": retrieved_ids[:5],
        }

        if has_gt and qid in gt:
            relevant = set(gt[qid])
            p5 = precision_at_k(retrieved_ids, relevant, 5)
            p10 = precision_at_k(retrieved_ids, relevant, 10)
            rr = mrr(retrieved_ids, relevant)
            entry.update({"p@5": p5, "p@10": p10, "mrr": rr})
            p5_scores.append(p5)
            p10_scores.append(p10)
            mrr_scores.append(rr)
            print(f"-> {len(search_results)} results, {int(elapsed * 1000)}ms, P@5={p5:.2f}")
        else:
            print(f"-> {len(search_results)} results, {int(elapsed * 1000)}ms")

        results.append(entry)

    # Build report
    # Honesty gate: p@k is claimable only on a clean real run.
    #  - mock vector  -> smoke only
    #  - a config that requested OCR/hybrid (use_ocr=true) but fell back to
    #    vector-only (engine missing/failed or no OCR data, no hybrid contribution)
    #    must NOT claim quality for that config: the numbers are vector-only in disguise.
    mock_detected = mock_query_count > 0
    multichannel_intended = args.use_ocr == "true"
    channel_fallback = fallback_count > 0 or (
        multichannel_intended and (hybrid_used_count == 0 or ocr_data_missing_count > 0)
    )
    quality_claimable = bool(has_gt and p5_scores) and not mock_detected and not channel_fallback

    report: dict[str, Any] = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "api_url": args.api_url,
        "config_label": args.label,
        "queries_file": args.queries,
        "top_k": args.top_k,
        "use_ocr": args.use_ocr,
        "mock_detected": mock_detected,
        "mock_query_count": mock_query_count,
        "channel_fallback": channel_fallback,
        "quality_claimable": quality_claimable,
        "total_queries": len(queries),
        "completed_queries": completed_queries,
        "failed_queries": failed_queries,
        "skipped_queries": skipped_queries,
        "avg_latency_ms": int(total_time / max(completed_queries, 1) * 1000),
        "fallback_count": fallback_count,
        "hybrid_used_count": hybrid_used_count,
        "ocr_engine_not_available_count": ocr_engine_not_available_count,
        "ocr_engine_failed_count": ocr_engine_failed_count,
        "ocr_data_missing_count": ocr_data_missing_count,
        "results": results,
    }

    if has_gt and p5_scores:
        report["metrics"] = {
            "mean_p@5": round(sum(p5_scores) / len(p5_scores), 4),
            "mean_p@10": round(sum(p10_scores) / len(p10_scores), 4),
            "mean_mrr": round(sum(mrr_scores) / len(mrr_scores), 4),
        }

    # Export
    Path(args.output_dir).mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = f"{args.output_dir}/benchmark_report_{ts}.json"
    Path(out_path).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\n[benchmark] Report saved: {out_path}")
    print(f"[benchmark] Label: {args.label} | Avg latency: {report['avg_latency_ms']}ms")
    if mock_detected:
        print(
            f"[benchmark] WARNING: mock vector in {mock_query_count} queries -> SMOKE ONLY, "
            "do NOT claim quality (p@k below is not a quality pass)."
        )
    if channel_fallback and not mock_detected:
        print(
            "[benchmark] WARNING: requested OCR/hybrid fell back to vector-only "
            f"(hybrid_used={hybrid_used_count}, ocr_data_missing={ocr_data_missing_count}) "
            "-> NOT a hybrid quality pass; numbers are vector-only."
        )
    if "metrics" in report:
        m: dict[str, Any] = report["metrics"]
        tag = "QUALITY" if quality_claimable else "smoke (not claimable)"
        print(f"[benchmark] [{tag}] Mean P@5={m['mean_p@5']}, P@10={m['mean_p@10']}, MRR={m['mean_mrr']}")


if __name__ == "__main__":
    main()
