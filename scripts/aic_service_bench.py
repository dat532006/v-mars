"""Drive the live operator API over a query set: CLI parity + latency evidence.

This is the runtime proof for T1.7. It is deliberately an *HTTP* client, not an
in-process call, so what it measures is what the operator's browser actually
experiences — service boundary, JSON serialization and all.

It answers three questions with artifacts, not assertions:

1. **Parity** — does the fused list the service returns equal the list the CLI
   produced? Written out as an ``aic_ranked_csv`` so ``scripts/aic_eval.py`` can
   score it with the same scorer used for every other number in the reports.
2. **Latency** — p50/p95 per query, split by whether translation was already
   available (the operator typed English / cache hit) or had to run the NMT.
3. **Hot models** — total wall time across N queries; a service reloading the
   so400m tower per request would show ~29.7 s per query rather than ~1 s.

    py scripts/aic_service_bench.py --queries data/eval/queries_btc_vi.jsonl \\
        --english data/eval/queries_btc_vi2en_vinai.jsonl \\
        --out-dir runs/t1_service
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib import error, request

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

from backend.aic.official import sha256_file  # noqa: E402
from backend.aic.scoring import KISAnswer  # noqa: E402
from backend.aic.submission import export_answers_aic_ranked_csv  # noqa: E402
from scripts.aic_eval_common import effective_env, git_state  # noqa: E402

DEFAULT_BASE = "http://127.0.0.1:8010"


def _post(base: str, path: str, payload: dict, timeout: float = 900.0) -> dict:
    body = json.dumps(payload).encode("utf-8")
    req = request.Request(
        base + path, data=body, headers={"Content-Type": "application/json"}, method="POST"
    )
    with request.urlopen(req, timeout=timeout) as response:  # noqa: S310 - localhost only
        return json.loads(response.read().decode("utf-8"))


def _get(base: str, path: str, timeout: float = 60.0) -> dict:
    with request.urlopen(base + path, timeout=timeout) as response:  # noqa: S310
        return json.loads(response.read().decode("utf-8"))


def _read_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, round((pct / 100.0) * (len(ordered) - 1))))
    return ordered[index]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", default=DEFAULT_BASE)
    parser.add_argument("--queries", default="data/eval/queries_btc_vi.jsonl")
    parser.add_argument(
        "--english",
        default="data/eval/queries_btc_vi2en_vinai.jsonl",
        help="JSONL with a precomputed query_en column; '' to force live NMT",
    )
    parser.add_argument("--out-dir", default="runs/t1_service")
    parser.add_argument("--arms", default="arm1,arm2,arm3")
    parser.add_argument("--k", type=int, default=3)
    parser.add_argument("--top", type=int, default=100)
    parser.add_argument("--limit", type=int, default=0, help="0 = all queries")
    parser.add_argument("--allow-nmt", action="store_true")
    parser.add_argument(
        "--max-slots-per-video",
        type=int,
        default=0,
        help="experimental global cap; 0 preserves the production baseline",
    )
    parser.add_argument(
        "--chunking-profile",
        choices=["baseline", "all_mean", "max_max_mean", "mean_off_mean"],
        help="experimental per-arm profile; does not promote the service default",
    )
    parser.add_argument("--tag", default="fused")
    args = parser.parse_args()

    queries = _read_jsonl(Path(args.queries))
    if args.limit:
        queries = queries[: args.limit]
    english: dict[str, str] = {}
    if args.english:
        for row in _read_jsonl(Path(args.english)):
            qid = row.get("id") or row.get("query_id")
            if qid and row.get("query_en"):
                english[str(qid)] = row["query_en"]

    try:
        status = _get(args.base, "/api/aic/status")["data"]
    except error.URLError as exc:
        print(f"[bench] cannot reach {args.base}: {exc}", file=sys.stderr)
        return 2
    hot = [a["name"] for a in status["arms"] if a["encoder_loaded"]]
    print(f"[bench] service up; towers hot: {hot or 'none (will load lazily)'}")

    arms = [a.strip() for a in args.arms.split(",") if a.strip()]
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    answers: dict[str, list] = {}
    records: list[dict] = []
    started_all = time.perf_counter()
    started_all_epoch = time.time()

    for i, entry in enumerate(queries, start=1):
        qid = str(entry.get("id") or entry.get("query_id"))
        query_vi = entry.get("query_vi") or entry.get("query") or ""
        query_en = english.get(qid, "")
        t0 = time.perf_counter()
        t0_epoch = time.time()
        payload = _post(
            args.base,
            "/api/aic/search",
            {
                "query_vi": query_vi,
                "query_en": query_en,
                "query_id": qid,
                "arms": arms,
                "k": args.k,
                "top": args.top,
                "allow_nmt": args.allow_nmt,
                "chunking_profile": args.chunking_profile,
                "max_slots_per_video": args.max_slots_per_video or None,
            },
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        answers[qid] = [KISAnswer(r["video_id"], int(r["frame_id"])) for r in payload["results"]]
        records.append(
            {
                "query_id": qid,
                # Absolute wall-clock start, so a slow query can be joined against
                # whatever else the machine was doing at that instant (B5): without
                # this, per-query timings cannot be aligned with a process sampler
                # and any "something else was hogging the CPU" claim stays a guess.
                "started_at": datetime.fromtimestamp(t0_epoch, tz=timezone.utc).isoformat(
                    timespec="milliseconds"
                ),
                "client_ms": round(elapsed_ms, 1),
                "server_ms": payload["elapsed_ms"],
                "translation_source": payload["translation_source"],
                "degraded": payload["degraded"],
                "slots": len(payload["results"]),
                "arms": {a["name"]: a["elapsed_ms"] for a in payload["arms"]},
                "arms_failed": [a["name"] for a in payload["arms"] if not a["ok"]],
            }
        )
        if i % 10 == 0 or i == len(queries):
            print(f"[bench] {i}/{len(queries)}  last={elapsed_ms:.0f} ms", flush=True)

    total_s = time.perf_counter() - started_all

    csv_path = out_dir / f"service_{args.tag}.csv"
    export_answers_aic_ranked_csv(answers, csv_path)

    client = [r["client_ms"] for r in records]
    by_source: dict[str, list[float]] = {}
    for r in records:
        by_source.setdefault(r["translation_source"], []).append(r["client_ms"])

    git_commit, git_dirty = git_state()
    summary = {
        # Provenance, so a service run can be used as a cross-check of the
        # offline production-order transform rather than just as a latency
        # number. Without these a CSV from here is unattributable.
        "git_commit": git_commit,
        "git_dirty": git_dirty,
        "argv": sys.argv,
        "env": effective_env(),
        "base_url": args.base,
        "queries": len(records),
        "arms": arms,
        "k": args.k,
        "top": args.top,
        "allow_nmt": args.allow_nmt,
        "chunking_profile": args.chunking_profile,
        "max_slots_per_video": args.max_slots_per_video or None,
        "started_at": datetime.fromtimestamp(started_all_epoch, tz=timezone.utc).isoformat(
            timespec="milliseconds"
        ),
        "finished_at": datetime.fromtimestamp(
            started_all_epoch + total_s, tz=timezone.utc
        ).isoformat(timespec="milliseconds"),
        "total_wall_s": round(total_s, 2),
        "mean_ms": round(statistics.fmean(client), 1) if client else 0.0,
        "p50_ms": round(_percentile(client, 50), 1),
        "p95_ms": round(_percentile(client, 95), 1),
        "max_ms": round(max(client), 1) if client else 0.0,
        "by_translation_source": {
            source: {
                "n": len(values),
                "p50_ms": round(_percentile(values, 50), 1),
                "p95_ms": round(_percentile(values, 95), 1),
            }
            for source, values in sorted(by_source.items())
        },
        "degraded_queries": [r["query_id"] for r in records if r["degraded"]],
        "output_csv": str(csv_path),
        "output_csv_sha256": sha256_file(csv_path),
        "inputs": {
            name: sha256_file(Path(value))
            for name, value in (("queries", args.queries), ("english", args.english))
            if value and Path(value).is_file()
        },
    }
    (out_dir / f"latency_{args.tag}.json").write_text(
        json.dumps({"summary": summary, "per_query": records}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"[bench] wrote {csv_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
