"""Score a ranked list against the silver labels, and say how it failed (T2.3).

Reads a ranked export (``query_id, rank, video_id, frame_id``) -- the shape both
``reviewed_ranked.csv`` from the operator UI and a fresh arm dump come in -- and
reports Video@k, Moment@k, top-1 temporal error, and one failure class per
question.

The failure class is the point. "q19 scored 0" is not actionable; "the right
video ranked 15 but its answer frame never entered the top 100" says the fix is
candidate generation, not ranking, and rules out every reranker. Round 1 could
not tell those apart, and a document then spent a schedule slot on the wrong one.

**Replay gate.** Before any number here is worth reading, the harness has to
reproduce two ranks that were measured independently from round 1: q12's answer
frame at 97, and q19's video at 15/42/50/89/100. A benchmark that cannot replay
a known baseline is measuring something else, and the plan's instruction is to
stop rather than publish. ``--no-gate`` skips the check for scoring a *new* run,
where those ranks are not expected to hold.

Usage:
    py scripts/aic_bench.py --ranked <reviewed_ranked.csv>
    py scripts/aic_bench.py --ranked <new_run.csv> --no-gate --out runs/bench_x
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.aic.console import ensure_utf8_console  # noqa: E402
from scripts.aic_eval_common import is_text_bearing  # noqa: E402

DEFAULT_SILVER = ROOT / "data" / "eval" / "silver_r1.jsonl"
DEFAULT_BENCHMARK = ROOT / "data" / "eval" / "benchmark_r1.jsonl"
DEFAULT_MAP_DIR = ROOT / "data" / "map-keyframes-aic25-b1" / "map-keyframes"

CUTOFFS = (1, 5, 20, 50, 100)

#: Ranks measured from round 1 by a separate analysis. Reproducing them is the
#: only evidence that this harness and that analysis are looking at the same run.
REPLAY_GATE = {
    "query-p1-12-kis": {"answer_frame": 6261, "rank": 97},
    "query-p1-19-kis": {"video": "L24_V035", "ranks": [15, 42, 50, 89, 100]},
}

GRADED = ("HIGH", "MEDIUM")


def load_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def load_ranked(path: Path) -> dict[str, list[dict]]:
    """Rows keyed by query. ``frame_ids`` is always a list.

    A TRAKE answer is one row carrying every event frame in a single cell
    (``6695,6820,8867,15500``), so a scorer that assumes one frame per row
    crashes on the one question type where the moment *is* several moments.
    """
    out: dict[str, list[dict]] = {}
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            raw = (row.get("frame_id") or "").strip()
            frames = [int(part) for part in raw.split(",") if part.strip().isdigit()]
            out.setdefault(row["query_id"], []).append(
                {
                    "rank": int(row["rank"]),
                    "video_id": row["video_id"],
                    "frame_ids": frames,
                    "frame_id": frames[0] if frames else None,
                }
            )
    for rows in out.values():
        rows.sort(key=lambda r: r["rank"])
    return out


def load_times(map_dir: Path, video_id: str) -> dict[int, float]:
    path = map_dir / f"{video_id}.csv"
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return {int(r["frame_idx"]): float(r["pts_time"]) for r in csv.DictReader(handle)}


def window_frames(label: dict, times: dict[int, float], map_dir: Path) -> set[int]:
    """Frame indices the label accepts as the right moment."""
    video_id = label["expected_video"]
    path = map_dir / f"{video_id}.csv"
    if not path.exists():
        return set()
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = [
            {"n": int(r["n"]), "frame_idx": int(r["frame_idx"]), "pts_time": float(r["pts_time"])}
            for r in csv.DictReader(handle)
        ]

    if label.get("window_kf"):
        lo, hi = label["window_kf"]
        return {r["frame_idx"] for r in rows if lo <= r["n"] <= hi}
    if label.get("window_time_s"):
        lo, hi = label["window_time_s"]
        return {r["frame_idx"] for r in rows if lo <= r["pts_time"] <= hi}
    if label.get("preferred_frame_idx"):
        return {label["preferred_frame_idx"]}
    return set()


def window_seconds(label: dict, map_dir: Path) -> tuple[float, float] | None:
    if label.get("window_time_s"):
        return tuple(label["window_time_s"])  # type: ignore[return-value]
    frames = None
    if label.get("window_kf"):
        path = map_dir / f"{label['expected_video']}.csv"
        if path.exists():
            with path.open("r", encoding="utf-8-sig", newline="") as handle:
                lo, hi = label["window_kf"]
                frames = [
                    float(r["pts_time"]) for r in csv.DictReader(handle) if lo <= int(r["n"]) <= hi
                ]
    if frames:
        return min(frames), max(frames)
    if label.get("preferred_time_s") is not None:
        t = label["preferred_time_s"]
        return t, t
    return None


def classify(label: dict, bench: dict, rows: list[dict], accepted: set[int]) -> str:
    """One failure class per question, most upstream cause first.

    Order matters: a question whose video never surfaced cannot also be a
    ranking problem, and calling it one sends the fix to the wrong place.
    """
    video_id = label["expected_video"]
    video_ranks = [r["rank"] for r in rows if r["video_id"] == video_id]
    moment_ranks = [
        r["rank"]
        for r in rows
        if r["video_id"] == video_id and any(f in accepted for f in r["frame_ids"])
    ]
    capability = bench.get("capability", [])

    if not video_ranks:
        base = "VIDEO_MISS_TOP100"
    elif not moment_ranks:
        base = "MOMENT_MISS_TOP100"
    elif moment_ranks[0] > 1:
        base = "MOMENT_RANKING_FAILURE" if video_ranks[0] == 1 else "VIDEO_RANKING_FAILURE"
    else:
        return "OK"

    if not accepted:
        return "NO_EXACT_MAPPED_FRAME"
    if "trake" in capability:
        return "TRAKE_EVENT_FAILURE"
    # Same predicate the OCR-gate fixture and the 18-control byte gate use, so
    # the scorer and the channel cannot disagree about which questions need OCR.
    if is_text_bearing(bench):
        return f"{base}+OCR_TEXT_FAILURE"
    if "counting" in capability:
        return f"{base}+COUNT_ATTRIBUTE_FAILURE"
    return base


def main() -> int:
    ensure_utf8_console()

    ap = argparse.ArgumentParser(description="Score a ranked list against silver labels.")
    ap.add_argument("--ranked", required=True, help="CSV: query_id, rank, video_id, frame_id")
    ap.add_argument("--silver", default=str(DEFAULT_SILVER))
    ap.add_argument("--benchmark", default=str(DEFAULT_BENCHMARK))
    ap.add_argument("--map-dir", default=str(DEFAULT_MAP_DIR))
    ap.add_argument("--out", default=None, help="run dir (default runs/bench_<utc>)")
    ap.add_argument("--label", default="", help="short name for this run, recorded in the report")
    ap.add_argument("--no-gate", action="store_true", help="skip the round-1 replay assertion")
    ap.add_argument(
        "--graded-only",
        action="store_true",
        help="score only HIGH/MEDIUM labels (default also scores LOW, flagged)",
    )
    ap.add_argument(
        "--acceptance",
        action="store_true",
        help="fail closed instead of shrinking the denominator: every label must "
        "score, no label may carry a FAIL check, and ranks must be contiguous. "
        "Diagnostic mode (the default) keeps the old skip-and-continue behaviour",
    )
    args = ap.parse_args()

    map_dir = Path(args.map_dir)
    ranked = load_ranked(Path(args.ranked))
    silver = {r["query_id"]: r for r in load_jsonl(Path(args.silver))}
    bench = {r["query_id"]: r for r in load_jsonl(Path(args.benchmark))}

    scored = []
    # Every label that does not reach `scored`, and why. The report used to state
    # only the surviving count, so a --graded-only run and a full run printed the
    # same-shaped table over different populations with nothing to tell them
    # apart (LB-P102). Two of the three skips below were silent.
    skipped: list[dict] = []
    for qid, label in sorted(silver.items(), key=lambda kv: kv[1]["n"]):
        if not label.get("expected_video"):
            skipped.append({"query_id": qid, "reason": "no expected_video"})
            continue
        if args.graded_only and label["confidence"] not in GRADED:
            skipped.append({"query_id": qid, "reason": f"confidence {label['confidence']}"})
            continue
        rows = ranked.get(qid, [])
        if not rows:
            print(f"[warn] {qid}: no rows in the ranked file, skipping")
            skipped.append({"query_id": qid, "reason": "no rows in the ranked file"})
            continue
        ranks = [r["rank"] for r in rows]
        if ranks != list(range(1, len(ranks) + 1)):
            skipped.append({"query_id": qid, "reason": f"ranks not 1..{len(ranks)} contiguous"})
            if args.acceptance:
                continue
        # LB-P105: aic_make_silver demotes only labels already in HIGH/MEDIUM, so
        # a LOW label whose own check reads FAIL still ships and is still scored
        # by default. q3 is exactly that. In acceptance mode a FAIL is fatal at
        # every tier -- the label claims to have been verified.
        failed = [k for k, v in (label.get("verification") or {}).items() if v.startswith("FAIL")]
        if failed and args.acceptance:
            skipped.append({"query_id": qid, "reason": f"verification FAIL: {failed}"})
            continue

        accepted = window_frames(label, {}, map_dir)
        video_id = label["expected_video"]
        video_ranks = [r["rank"] for r in rows if r["video_id"] == video_id]
        moment_ranks = [
            r["rank"]
            for r in rows
            if r["video_id"] == video_id and any(f in accepted for f in r["frame_ids"])
        ]

        times = load_times(map_dir, video_id)
        window = window_seconds(label, map_dir)
        top1 = rows[0]
        temporal = None
        if window and top1["video_id"] == video_id and top1["frame_id"] in times:
            t = times[top1["frame_id"]]
            temporal = (
                0.0 if window[0] <= t <= window[1] else min(abs(t - window[0]), abs(t - window[1]))
            )

        scored.append(
            {
                "query_id": qid,
                "n": label["n"],
                "confidence": label["confidence"],
                "expected_video": video_id,
                "video_rank": video_ranks[0] if video_ranks else None,
                "moment_rank": moment_ranks[0] if moment_ranks else None,
                "accepted_frames": len(accepted),
                "top1_video": top1["video_id"],
                "top1_frame": top1["frame_id"],
                "temporal_error_s": temporal,
                "failure_class": classify(label, bench.get(qid, {}), rows, accepted),
                "capability": bench.get(qid, {}).get("capability", []),
            }
        )

    if not scored:
        raise SystemExit("ERROR: nothing to score")

    n = len(scored)
    out_dir = (
        Path(args.out)
        if args.out
        else ROOT / "runs" / ("bench_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    )
    out_dir.mkdir(parents=True, exist_ok=True)

    lines = []

    def emit(text: str = "") -> None:
        print(text)
        lines.append(text)

    emit(f"# Benchmark replay — {args.label or Path(args.ranked).name}")
    emit()
    emit(f"ranked file : {args.ranked}")
    emit(
        f"labels      : {n} scored ({sum(1 for s in scored if s['confidence'] in GRADED)} HIGH/MEDIUM)"
    )
    emit(f"labels      : {len(silver)} in the silver file, {len(skipped)} not scored")
    emit(f"mode        : {'acceptance (fail-closed)' if args.acceptance else 'diagnostic'}")
    emit()
    if skipped:
        # Named, so a table over 7 labels is never mistaken for a table over 9.
        emit("## Nhãn không được chấm")
        emit()
        emit("| câu | lý do |")
        emit("|---|---|")
        for item in skipped:
            emit(f"| `{item['query_id']}` | {item['reason']} |")
        emit()

    emit("## Video@k / Moment@k")
    emit()
    emit("| k | Video@k | Moment@k |")
    emit("|---:|---:|---:|")
    for k in CUTOFFS:
        v = sum(1 for s in scored if s["video_rank"] and s["video_rank"] <= k)
        m = sum(1 for s in scored if s["moment_rank"] and s["moment_rank"] <= k)
        emit(f"| {k} | {v}/{n} | {m}/{n} |")
    emit()

    errors = [s["temporal_error_s"] for s in scored if s["temporal_error_s"] is not None]
    emit("## Temporal error của top-1")
    emit()
    if errors:
        buckets = [("<=1s", 1), ("<=2s", 2), ("<=5s", 5), ("<=10s", 10)]
        emit(f"- n = {len(errors)}/{n} (chỉ câu mà top-1 rơi đúng video)")
        emit(f"- trung vị {statistics.median(errors):.1f}s")
        # ``statistics.quantiles`` defaults to the exclusive method, which
        # extrapolates past the observed range: on this very run, two points
        # (0.4s and 521.4s) produced a "P90" of 886.2s -- a statistic larger
        # than anything measured. Inclusive stays inside the data, and below
        # five points even that is theatre, so it is not printed at all.
        if len(errors) >= 5:
            emit(f"- P90 {statistics.quantiles(errors, n=10, method='inclusive')[-1]:.1f}s")
        else:
            emit(
                f"- P90 chưa in: n={len(errors)} quá nhỏ (cần ≥5), max quan sát {max(errors):.1f}s"
            )
        for name, limit in buckets:
            emit(f"- {name}: {sum(1 for e in errors if e <= limit)}/{len(errors)}")
        emit(f"- >10s: {sum(1 for e in errors if e > 10)}/{len(errors)}")
    else:
        emit("- không câu nào có top-1 rơi đúng video đang xét")
    emit()

    emit("## Failure class từng câu")
    emit()
    emit("| câu | nhãn | video | hạng video | hạng moment | top-1 | lớp lỗi |")
    emit("|---|---|---|---:|---:|---|---|")
    for s in scored:
        emit(
            f"| q{s['n']} | {s['confidence']} | {s['expected_video']} | "
            f"{s['video_rank'] or '—'} | {s['moment_rank'] or '—'} | "
            f"{s['top1_video']}/{s['top1_frame']} | `{s['failure_class']}` |"
        )
    emit()

    (out_dir / "per_query.jsonl").write_text(
        "\n".join(json.dumps(s, ensure_ascii=False) for s in scored) + "\n", encoding="utf-8"
    )

    problems = []
    if not args.no_gate:
        for qid, expect in REPLAY_GATE.items():
            rows = ranked.get(qid, [])
            if "answer_frame" in expect:
                got = [r["rank"] for r in rows if expect["answer_frame"] in r["frame_ids"]]
                if got[:1] != [expect["rank"]]:
                    problems.append(
                        f"{qid}: answer frame at {got or 'absent'}, expected {expect['rank']}"
                    )
            if "ranks" in expect:
                got = [r["rank"] for r in rows if r["video_id"] == expect["video"]]
                if got != expect["ranks"]:
                    problems.append(
                        f"{qid}: {expect['video']} at {got}, expected {expect['ranks']}"
                    )

    emit("## Cổng replay")
    emit()
    if args.no_gate:
        emit("Bỏ qua (`--no-gate`) — đang chấm một lần chạy mới, không phải baseline đợt 1.")
    elif problems:
        emit("**GATE RED** — benchmark không tái lập được baseline đợt 1:")
        for p in problems:
            emit(f"- {p}")
        emit()
        emit("Theo kế hoạch T2.3: không tái lập được thì benchmark sai, **dừng**.")
    else:
        emit("**GATE GREEN** — q12 frame đáp án ở hạng 97, q19 video ở 15/42/50/89/100.")
        emit()
        emit(
            "Hạng 97 ở đây và `hạng moment 9` trong bảng trên **không mâu thuẫn**: "
            "97 là hạng của đúng frame 6261, còn 9 là hạng của dòng *đầu tiên* rơi "
            "vào cửa sổ kf53–55 mà nhãn silver chấp nhận. Cổng replay cố tình soi "
            "frame đơn lẻ vì đó là con số đợt 1 đã đo được độc lập."
        )

    if args.acceptance and skipped:
        emit()
        emit("**ACCEPTANCE RED** — chế độ nghiệm thu không cho co mẫu số:")
        for item in skipped:
            emit(f"- `{item['query_id']}`: {item['reason']}")

    (out_dir / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out_dir / "skipped.jsonl").write_text(
        "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in skipped),
        encoding="utf-8",
        newline="\n",
    )
    print()
    print(f"wrote {out_dir / 'REPORT.md'}")
    print(f"wrote {out_dir / 'per_query.jsonl'}")
    print(f"wrote {out_dir / 'skipped.jsonl'}  ({len(skipped)} not scored)")
    if args.acceptance and skipped:
        return 1
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
