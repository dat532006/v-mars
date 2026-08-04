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

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend.aic.scoring import final_score as aic_final_score  # noqa: E402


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
    filters: dict[str, Any] | None = None,
) -> dict:
    """Call POST /api/search and return response.

    When filters is specified, sends the complete search filter set for the
    benchmark config instead of relying on API defaults.
    """
    payload: dict[str, Any] = {"query": query, "top_k": top_k}
    if filters is not None:
        payload["filters"] = filters
    body = json.dumps(payload).encode("utf-8")
    req = Request(
        f"{api_url}/api/search",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    with urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def build_search_filters(config: str | None, use_ocr_arg: str | None) -> dict[str, Any] | None:
    """Build explicit filters for benchmark configs.

    Backward compatibility:
    - `--use-ocr false` now means clean vector-only, disabling ASR/object too.
    - `--use-ocr true` means W3 hybrid intent with OCR/ASR/object enabled.
    """
    if config == "vector_only" or use_ocr_arg == "false":
        return {
            "use_openclip": True,
            "use_siglip": False,
            "use_ocr": False,
            "use_asr": False,
            "use_objects": False,
            "use_caption": False,
        }
    if config == "ocr_only":
        return {
            "use_openclip": False,
            "use_siglip": False,
            "use_ocr": True,
            "use_asr": False,
            "use_objects": False,
            "use_caption": False,
        }
    if config in {"hybrid", "hybrid_rrf"} or use_ocr_arg == "true":
        return {
            "use_openclip": True,
            "use_siglip": False,
            "use_ocr": True,
            "use_asr": True,
            "use_objects": True,
            "use_caption": False,
            "fusion_method": "rrf",
        }
    if config == "hybrid_weighted":
        return {
            "use_openclip": True,
            "use_siglip": False,
            "use_ocr": True,
            "use_asr": True,
            "use_objects": True,
            "use_caption": False,
            "fusion_method": "weighted",
        }
    if config == "visual_siglip":
        return {
            "use_openclip": True,
            "use_siglip": True,
            "use_ocr": False,
            "use_asr": False,
            "use_objects": False,
            "use_caption": False,
            "fusion_method": "weighted",
        }
    return None


def requested_channels(filters: dict[str, Any] | None) -> set[str]:
    """Return non-vector channels explicitly requested by the benchmark config."""
    if filters is None:
        return set()
    channels: set[str] = set()
    if filters.get("use_ocr"):
        channels.add("ocr")
    if filters.get("use_asr"):
        channels.add("asr")
    if filters.get("use_objects"):
        channels.add("object")
    return channels


def missing_requested_channel(
    requested: set[str],
    missing_counts: dict[str, int],
    completed_queries: int,
) -> bool:
    """True when a requested text channel is SYSTEMICALLY missing data.

    W4 (RT-P2-1): hybrid emits `<channel>_data_not_available` when its index/table
    is empty — that hits EVERY query, so systemic absence means
    missing_count == completed_queries. A handful of per-query warnings (e.g. one
    query whose ASR keywords legitimately match nothing) is normal retrieval
    behaviour, not a fallback, and must not poison `quality_claimable`.
    """
    if completed_queries <= 0:
        return False
    return any(
        channel in requested and missing_counts.get(channel, 0) >= completed_queries
        for channel in ("ocr", "asr", "object")
    )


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


def hit_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    """Compute Hit@K: 1.0 if any relevant frame appears in top-K, else 0.0.

    QĐ-W4-1 KPI: with GT median ~2.5 relevant/query the p@10 ceiling is ~0.25,
    so milestone pass/fail uses hit@10 (does the query find *any* answer in top-10)
    + MRR instead of p@k. p@5/p@10 stay reported for config comparison only.
    """
    if not relevant or k == 0:
        return 0.0
    return 1.0 if any(fid in relevant for fid in retrieved[:k]) else 0.0


GT_TARGET = 50  # QĐ-W4-1: milestone KPI requires >=50 verified GT (shot/range).

# A5 fix (strategy doc H5): the BTC rules score on the 5-step Final Score
# ladder (R@1/5/20/50/100 averaged), not on a smooth hit@10/MRR curve — the
# two functions disagree about where investment pays off (see
# docs/Competition/tap_huan_buoi1-3_tong_hop_va_chien_luoc.md §2.2). The gate
# below decides pass/fail on mean Final Score against the official AIC
# scorer instead. hit@10/MRR are kept in the report as reported-only context
# (legacy QĐ-W4-1 numbers, still useful for comparing configs), no longer as
# the thing that decides PASS/FAIL.
FINAL_SCORE_TARGET = 0.50


def evaluate_kpi(
    quality_claimable: bool,
    evaluated_gt_count: int,
    mean_final_score: float | None,
    gt_target: int = GT_TARGET,
    final_score_target: float = FINAL_SCORE_TARGET,
) -> tuple[bool, bool | None]:
    """Return (gt_sufficient, kpi_pass) for the milestone KPI.

    Pass/fail is `mean Final Score >= final_score_target`, measured on
    >= gt_target verified GT. A milestone claim therefore needs BOTH an
    honest real run (`quality_claimable`) AND enough GT. On < gt_target GT —
    even with a good score — `kpi_pass` is None (the milestone can neither
    pass nor fail), never a spurious True/False on a thin relevant set. This
    is the same honesty-gate shape as the original QĐ-W4-1 hit@10/MRR gate;
    only the scored quantity changed (A5 fix, strategy doc H5).
    """
    gt_sufficient = evaluated_gt_count >= gt_target
    if not (quality_claimable and gt_sufficient):
        return gt_sufficient, None
    if mean_final_score is None:
        return gt_sufficient, None
    return gt_sufficient, bool(mean_final_score >= final_score_target)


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
        "--config",
        default=None,
        choices=["vector_only", "ocr_only", "hybrid"],
        help="Explicit benchmark config. Overrides API defaults and avoids accidental channel defaults.",
    )
    parser.add_argument(
        "--label",
        default="smoke",
        help="Config label for the report/experiment log (e.g. smoke, vector_only, hybrid).",
    )
    args = parser.parse_args()

    search_filters = build_search_filters(args.config, args.use_ocr)
    requested_text_channels = requested_channels(search_filters)
    requested_siglip = bool(search_filters and search_filters.get("use_siglip"))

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
    hit10_scores: list[float] = []
    final_scores: list[float] = []  # official AIC R@k aggregation (D-04)
    completed_queries = 0
    failed_queries = 0
    skipped_queries = 0
    fallback_count = 0
    hybrid_used_count = 0
    ocr_engine_not_available_count = 0
    ocr_engine_failed_count = 0
    ocr_data_missing_count = 0
    asr_data_missing_count = 0
    object_data_missing_count = 0
    siglip_data_missing_count = 0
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
            resp = search_api(args.api_url, query_text, args.top_k, filters=search_filters)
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
        if "asr_data_not_available" in warnings:
            asr_data_missing_count += 1
        if "object_data_not_available" in warnings:
            object_data_missing_count += 1
        if "siglip_data_not_available" in warnings:
            siglip_data_missing_count += 1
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
            h10 = hit_at_k(retrieved_ids, relevant, 10)
            # Official AIC 2026 aggregation (rules 2.2), reused as-is from
            # backend/aic/scoring.py: R-Score per rank = 1.0 iff the frame_id
            # is in the relevant set, then Final Score = mean(R@k) over
            # k in {1,5,20,50,100}. This is a proxy (binary set membership
            # stands in for the official [s,e]-range match, since this legacy
            # benchmark's ids are internal keyframe ordinals, not AIC
            # frame_idx), useful for comparing configs by the shape of the
            # real scoring curve. NOTE: with --top-k < 100 (default 20), R@50
            # and R@100 are capped at whatever R@top-k already found — that's
            # an artifact of how many results were fetched, not a quality
            # ceiling; pass --top-k 100 to see the full curve.
            fscore = aic_final_score([1.0 if fid in relevant else 0.0 for fid in retrieved_ids])
            entry.update({"p@5": p5, "p@10": p10, "mrr": rr, "hit@10": h10, "final_score": fscore})
            p5_scores.append(p5)
            p10_scores.append(p10)
            mrr_scores.append(rr)
            hit10_scores.append(h10)
            final_scores.append(fscore)
            print(
                f"-> {len(search_results)} results, {int(elapsed * 1000)}ms, "
                f"P@5={p5:.2f}, Final={fscore:.2f}"
            )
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
    systemic_missing = missing_requested_channel(
        requested_text_channels,
        {
            "ocr": ocr_data_missing_count,
            "asr": asr_data_missing_count,
            "object": object_data_missing_count,
        },
        completed_queries,
    )
    channel_fallback = (
        fallback_count > 0
        or systemic_missing
        or (requested_siglip and siglip_data_missing_count == completed_queries)
        or (bool(requested_text_channels) and hybrid_used_count == 0)
    )
    quality_claimable = bool(has_gt and p5_scores) and not mock_detected and not channel_fallback

    # Milestone KPI: mean Final Score (official AIC ladder) >= FINAL_SCORE_TARGET
    # on >= GT_TARGET verified GT (A5 fix — see evaluate_kpi docstring for why
    # this replaced the old hit@10/MRR gate). hit@10/MRR are still computed and
    # reported below for context, just no longer decisive.
    # evaluated_gt_count = queries that actually had GT and were scored.
    evaluated_gt_count = len(p5_scores)
    mean_hit10 = (sum(hit10_scores) / len(hit10_scores)) if hit10_scores else None
    mean_final_score_val = (sum(final_scores) / len(final_scores)) if final_scores else None
    gt_sufficient, kpi_pass = evaluate_kpi(
        quality_claimable, evaluated_gt_count, mean_final_score_val
    )
    # Milestone-grade claim ("[QUALITY]") needs an honest run AND enough GT.
    kpi_claimable = quality_claimable and gt_sufficient

    report: dict[str, Any] = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "api_url": args.api_url,
        "config_label": args.label,
        "benchmark_config": args.config,
        "queries_file": args.queries,
        "top_k": args.top_k,
        "use_ocr": args.use_ocr,
        "filters": search_filters,
        "requested_text_channels": sorted(requested_text_channels),
        "mock_detected": mock_detected,
        "mock_query_count": mock_query_count,
        "channel_fallback": channel_fallback,
        "quality_claimable": quality_claimable,
        "evaluated_gt_count": evaluated_gt_count,
        "gt_target": GT_TARGET,
        "gt_sufficient": gt_sufficient,
        "kpi_claimable": kpi_claimable,
        "kpi_pass": kpi_pass,
        "kpi_thresholds": {"final_score": FINAL_SCORE_TARGET, "min_gt": GT_TARGET},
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
        "asr_data_missing_count": asr_data_missing_count,
        "object_data_missing_count": object_data_missing_count,
        "siglip_data_missing_count": siglip_data_missing_count,
        "results": results,
    }

    if has_gt and p5_scores:
        report["metrics"] = {
            "mean_p@5": round(sum(p5_scores) / len(p5_scores), 4),
            "mean_p@10": round(sum(p10_scores) / len(p10_scores), 4),
            "mean_hit@10": round(mean_hit10, 4) if mean_hit10 is not None else None,
            "mean_mrr": round(sum(mrr_scores) / len(mrr_scores), 4),
            # Official AIC 2026 Final Score, mean over queries — see comment
            # at the accumulation site above for what this proxy does and does
            # not claim. This does NOT replace the QĐ-W4-1 hit@10/MRR gate
            # (evaluate_kpi below keeps its own fixed thresholds); it's an
            # additional lens so configs can also be compared by the shape of
            # the actual competition scoring curve.
            "mean_final_score": round(sum(final_scores) / len(final_scores), 4)
            if final_scores
            else None,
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
            f"(hybrid_used={hybrid_used_count}, ocr_data_missing={ocr_data_missing_count}, "
            f"asr_data_missing={asr_data_missing_count}, "
            f"object_data_missing={object_data_missing_count}, "
            f"siglip_data_missing={siglip_data_missing_count}) "
            "-> NOT a hybrid quality pass; numbers are vector-only."
        )
    if "metrics" in report:
        m: dict[str, Any] = report["metrics"]
        if kpi_claimable:
            tag = "QUALITY"
        elif quality_claimable:
            tag = f"real-run, GT {evaluated_gt_count}/{GT_TARGET} (KPI not claimable)"
        else:
            tag = "smoke (not claimable)"
        print(
            f"[benchmark] [{tag}] Mean P@5={m['mean_p@5']}, P@10={m['mean_p@10']}, "
            f"hit@10={m['mean_hit@10']}, MRR={m['mean_mrr']}, "
            f"AIC-Final={m['mean_final_score']}"
        )
        if kpi_pass is None:
            if quality_claimable and not gt_sufficient:
                reason = f"GT {evaluated_gt_count}/{GT_TARGET} insufficient"
            else:
                reason = "mock/fallback/no-GT"
            print(
                f"[benchmark] KPI (Final Score>={FINAL_SCORE_TARGET}, GT>={GT_TARGET}): "
                f"N/A ({reason})."
            )
        else:
            verdict = "PASS" if kpi_pass else "FAIL"
            print(
                f"[benchmark] KPI (Final Score>={FINAL_SCORE_TARGET}, GT={evaluated_gt_count}): "
                f"{verdict}"
            )


if __name__ == "__main__":
    main()
