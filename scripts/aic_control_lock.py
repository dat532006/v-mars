"""Lock the ranking of the 18 non-text questions, so the OCR channel can be
proved to have left them alone.

The acceptance wording for T3.2 is "7 câu text-bearing tăng, 18 câu còn lại
**không giảm**" (PlanSauDot1 section 7.4). Scoring "not decreasing" needs a
label for each of the 18, and only 4 of them have one. But the channel is also
specified to stay **silent** on a question with no on-screen text -- and silence
is checkable without any label at all: the ranking must come back byte-for-byte
identical. That is a stronger claim than "did not decrease", and it needs no
adjudication.

This locks the reference bytes now, before the channel exists
(``grep -i ocr backend/aic/`` is empty), and lane A verifies against them after.

**Two channels, because there are two orderings.** ``aic_arm_raw.py`` writes raw
RRF; ``backend/api/aic_routes.py`` re-applies :func:`diversify_by_shot` after
fusion by default. Measured on the committed baseline, that moves 24 of 25
questions and 1954 of 2500 positions -- so a gate on one ordering says nothing
about the other. ``production_order`` is derived here **offline**, by importing
the same function the route calls, rather than by driving a live server: a byte
contract cannot depend on a uvicorn being up, and ``aic_service_bench.py``
records no git state, no hashes and no argv.

Centring is *not* a third channel: ``aic_routes.py`` passes ``center_to`` as a
side-band suggestion and leaves ``frame_id`` alone, so production order equals
``diversify(raw)`` under this projection.

**Corpus identity is part of the lock.** Without it the gate is unfalsifiable --
a later run could pass by pointing at a different corpus. ``data/*`` is
gitignored, so git pins the path string and nothing behind it.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

from backend.aic.corpus import load_shot_map  # noqa: E402
from backend.aic.fusion import FusedItem, diversify_by_shot  # noqa: E402
from backend.aic.official import sha256_file  # noqa: E402
from scripts.aic_eval_common import (  # noqa: E402
    RankedFormatError,
    canonical_lines,
    canonical_sha256,
    corpus_identity,
    effective_env,
    git_state,
    read_ranked_rows,
    split_by_capability,
)

DEFAULT_BENCHMARK = ROOT / "data" / "eval" / "benchmark_r1.jsonl"
DEFAULT_LOCK = ROOT / "data" / "eval" / "control_lock_r1.json"

CHANNELS = ("raw_core", "production_order")
CANONICAL_FORM = "v1"
SCHEMA_VERSION = 1

EXIT_OK = 0
EXIT_GATE_RED = 1
EXIT_BLOCKED = 2


def load_benchmark(path: Path) -> list[dict]:
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def diversified_rows(
    rows_by_query: dict[str, list[tuple[int, str, str]]], shot_map: dict
) -> dict[str, list[tuple[int, str, str]]]:
    """Re-order each query the way the operator route does after fusion.

    Ranks are re-assigned 1..N over the new order, matching
    ``aic_routes.py``'s ``enumerate(fused, start=1)``. ``score`` and
    ``arm_ranks`` are not consulted by :func:`diversify_by_shot` -- it walks the
    tiers on ``(video_id, frame_id)`` and the shot map alone -- so the
    placeholders here cannot change the result.
    """
    out: dict[str, list[tuple[int, str, str]]] = {}
    for qid, rows in rows_by_query.items():
        items = [
            FusedItem(
                video_id=video_id,
                frame_id=frame,
                score=0.0,
                first_seen_rank0=index,
                arm_ranks=(),
            )
            for index, (_rank, video_id, frame) in enumerate(rows)
        ]
        ordered = diversify_by_shot(items, shot_map)
        out[qid] = [
            (rank, item.video_id, str(item.frame_id)) for rank, item in enumerate(ordered, start=1)
        ]
    return out


def channel_rows(
    ranked_csv: Path, channel: str, corpus_dir: Path | None
) -> dict[str, list[tuple[int, str, str]]]:
    rows = read_ranked_rows(ranked_csv)
    if channel == "raw_core":
        return rows
    if channel != "production_order":
        raise SystemExit(f"unknown channel {channel!r}; expected one of {CHANNELS}")
    if corpus_dir is None:
        raise SystemExit("--corpus-dir is required for the production_order channel")
    return diversified_rows(rows, load_shot_map(corpus_dir))


def build_channel(
    *,
    ranked_csv: Path,
    bench_rows: list[dict],
    channel: str,
    corpus_dir: Path | None,
    label: str,
    argv: list[str],
) -> dict:
    """The hashes and the context needed to make them falsifiable."""
    text_ids, control_ids = split_by_capability(bench_rows)
    rows = channel_rows(ranked_csv, channel, corpus_dir)

    per_query = {
        qid: canonical_sha256(canonical_lines(rows, [qid]))
        for qid in [row["query_id"] for row in bench_rows]
    }
    slots = {qid: len(rows[qid]) for qid in per_query}
    top = max(set(slots.values()), key=list(slots.values()).count)
    commit, dirty = git_state()

    return {
        "label": label,
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "git_commit": commit,
        "git_dirty": dirty,
        "env": effective_env(),
        "argv": list(argv),
        "ranked_path": ranked_csv.as_posix(),
        "ranked_sha256": sha256_file(ranked_csv),
        "corpus": corpus_identity(corpus_dir) if corpus_dir else None,
        "top": top,
        # Only the queries that disagree with ``top``; a per-query slot table
        # would double this file's line count for no extra information.
        "slots_exceptions": {qid: n for qid, n in slots.items() if n != top},
        "control_ids": control_ids,
        "text_ids": text_ids,
        "control_sha256": canonical_sha256(canonical_lines(rows, control_ids)),
        "text_sha256": canonical_sha256(canonical_lines(rows, text_ids)),
        "per_query": per_query,
    }


def cmd_lock(args: argparse.Namespace) -> int:
    bench_rows = load_benchmark(Path(args.benchmark))
    lock_path = Path(args.out)
    record = (
        json.loads(lock_path.read_text(encoding="utf-8"))
        if lock_path.exists()
        else {
            "schema_version": SCHEMA_VERSION,
            "canonical_form": CANONICAL_FORM,
            "benchmark_path": Path(args.benchmark).as_posix(),
            "benchmark_sha256": sha256_file(Path(args.benchmark)),
            "channels": {},
        }
    )
    if record.get("benchmark_sha256") != sha256_file(Path(args.benchmark)):
        print("BLOCKED: benchmark bytes differ from the ones this lock was opened with")
        return EXIT_BLOCKED

    if args.channel in record["channels"] and not args.replace:
        old = record["channels"][args.channel]["control_sha256"]
        print(f"BLOCKED: channel {args.channel} already locked (control {old[:12]}…)")
        print("         pass --replace to overwrite it deliberately")
        return EXIT_BLOCKED

    corpus_dir = Path(args.corpus_dir) if args.corpus_dir else None
    channel = build_channel(
        ranked_csv=Path(args.ranked),
        bench_rows=bench_rows,
        channel=args.channel,
        corpus_dir=corpus_dir,
        label=args.label,
        argv=sys.argv,
    )
    record["channels"][args.channel] = channel
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(
        f"locked {args.channel}: {len(channel['control_ids'])} controls, {len(channel['text_ids'])} text"
    )
    print(f"  control_sha256 {channel['control_sha256']}")
    print(f"  text_sha256    {channel['text_sha256']}  (recorded, not gated)")
    if channel["corpus"]:
        corpus = channel["corpus"]
        print(f"  corpus         {corpus['corpus_dir']}  {corpus['n_shots']} shots")
        if not corpus["meta_matches_bytes"]:
            print("  WARNING: corpus meta.json disagrees with rows.jsonl bytes")
    print(f"wrote {lock_path}")
    return EXIT_OK


def _diff_report(
    qid: str,
    got: dict[str, list[tuple[int, str, str]]],
    baseline: dict[str, list[tuple[int, str, str]]] | None,
) -> tuple[int, str]:
    """``(changed_positions, first_divergence)`` for one question.

    The lock stores hashes, not rows, so a real row-level diff needs the
    baseline CSV as well. When it is unavailable the caller still gets the
    slot count and an explicit "baseline not available" note -- a gate that
    quietly printed nothing there would look like a passing question.
    """
    after = got.get(qid, [])
    if baseline is None or qid not in baseline:
        return len(after), "baseline bytes not available for a row-level diff"
    before = baseline[qid]
    changed = sum(1 for a, b in zip(after, before) if (a[1], a[2]) != (b[1], b[2])) + abs(
        len(after) - len(before)
    )
    for (rank, video_id, frame), (_, was_video, was_frame) in zip(after, before):
        if (video_id, frame) != (was_video, was_frame):
            return changed, f"rank {rank}: locked {was_video}/{was_frame} → got {video_id}/{frame}"
    return changed, "same rows; lengths differ" if changed else "no row-level difference"


def cmd_verify(args: argparse.Namespace) -> int:
    lock_path = Path(args.lock)
    if not lock_path.exists():
        print(f"BLOCKED: no lock at {lock_path}")
        return EXIT_BLOCKED
    record = json.loads(lock_path.read_text(encoding="utf-8"))
    if record.get("canonical_form") != CANONICAL_FORM:
        print(f"BLOCKED: lock uses canonical form {record.get('canonical_form')!r}")
        return EXIT_BLOCKED
    channel = record["channels"].get(args.channel)
    if channel is None:
        print(f"BLOCKED: lock has no channel {args.channel!r}")
        return EXIT_BLOCKED

    corpus_dir = Path(args.corpus_dir) if args.corpus_dir else None
    if corpus_dir is None and channel.get("corpus"):
        corpus_dir = Path(channel["corpus"]["corpus_dir"])

    # Establish corpus identity BEFORE any ranking is compared. A control ratio
    # taken across two corpora compares nothing: production_order is re-derived
    # through diversify_by_shot, so a different shot grouping moves the ranking
    # by itself and the ratio reads as a ranking regression that never happened.
    # Reporting "4/18" in that state is worse than reporting nothing.
    corpus_note = "not pinned"
    corpus_ok = True
    locked = channel.get("corpus")
    if locked and corpus_dir:
        now = corpus_identity(corpus_dir)
        corpus_ok = now["rows_sha256_actual"] == locked["rows_sha256_actual"]
        drift = "matches lock" if corpus_ok else "DIFFERS FROM LOCK"
        off_calibration = (
            ""
            if now.get("shot_granularity_ok", True)
            else (
                f"; NOT the calibrated granularity for {now['embed_space']} "
                f"(calibrated: {now['expected_shots_calibrated']} shots)"
            )
        )
        corpus_note = f"{now['corpus_dir']} {now['n_shots']} shots ({drift}){off_calibration}"
        if not corpus_ok and not args.allow_corpus_drift:
            print(f"channel        {args.channel}")
            print(f"corpus         {corpus_note}")
            print("BLOCKED: the corpus under test is not the one the lock was taken on.")
            print(
                f"  lock: {locked['corpus_dir']} {locked.get('n_shots')} shots "
                f"rows={locked['rows_sha256_actual'][:16]}…"
            )
            print(
                f"  here: {now['corpus_dir']} {now['n_shots']} shots "
                f"rows={now['rows_sha256_actual'][:16]}…"
            )
            print("  Re-lock on this corpus, or pass --allow-corpus-drift to see the diff.")
            return EXIT_BLOCKED
    try:
        rows = channel_rows(Path(args.ranked), args.channel, corpus_dir)
    except RankedFormatError as exc:
        print(f"BLOCKED: {exc}")
        return EXIT_BLOCKED

    control_ids = channel["control_ids"]
    missing = [qid for qid in control_ids if qid not in rows]
    if missing:
        print(f"BLOCKED: ranked file has no rows for {missing}")
        return EXIT_BLOCKED

    slot_problems = []
    for qid in control_ids:
        expected = channel["slots_exceptions"].get(qid, channel["top"])
        if len(rows[qid]) != expected:
            slot_problems.append(f"{qid}: {expected} -> {len(rows[qid])}")
    if slot_problems:
        print("BLOCKED: RANK_COUNT_CHANGED")
        for line in slot_problems:
            print(f"  {line}")
        return EXIT_BLOCKED

    got_control = canonical_sha256(canonical_lines(rows, control_ids))
    got_text = canonical_sha256(canonical_lines(rows, channel["text_ids"]))
    differing = [
        qid
        for qid in control_ids
        if canonical_sha256(canonical_lines(rows, [qid])) != channel["per_query"][qid]
    ]

    # Row-level diffs need the bytes the lock was taken from. Fall back to the
    # path the lock recorded, which is usually still in the evidence tree.
    #
    # The baseline must be re-derived through the corpus the LOCK used, not the
    # one under test. Passing the corpus under test put both sides of the diff
    # through the same wrong shot map, so they matched and every differing
    # control reported "0 positions changed — no row-level difference": the diff
    # was comparing the run against itself in exactly the case it was needed.
    baseline_path = Path(args.baseline) if args.baseline else Path(channel["ranked_path"])
    baseline_corpus = corpus_dir
    if locked and locked.get("corpus_dir"):
        candidate = Path(locked["corpus_dir"])
        if candidate.exists():
            baseline_corpus = candidate
    baseline = None
    if differing and baseline_path.exists():
        try:
            baseline = channel_rows(baseline_path, args.channel, baseline_corpus)
        except RankedFormatError:
            baseline = None

    text_moved = got_text != channel["text_sha256"]
    green = not differing and corpus_ok
    print(f"channel        {args.channel}")
    print(f"corpus         {corpus_note}")
    print(f"controls       {len(control_ids) - len(differing)}/{len(control_ids)} byte-identical")
    print(f"text-bearing   {'changed' if text_moved else 'unchanged'}  (recorded, not gated)")
    if differing:
        print("differing controls:")
        for qid in differing:
            count, first = _diff_report(qid, rows, baseline)
            print(f"  {qid}: {count} positions changed — {first}")
    print("GATE GREEN" if green else "GATE RED")

    if args.report:
        _write_report(
            Path(args.report),
            channel_name=args.channel,
            channel=channel,
            got_control=got_control,
            got_text=got_text,
            differing=differing,
            rows=rows,
            baseline=baseline,
            corpus_note=corpus_note,
            text_moved=text_moved,
            green=green,
            ranked=Path(args.ranked),
        )
        print(f"wrote {args.report}")
    return EXIT_OK if green else EXIT_GATE_RED


def _write_report(path: Path, **kw) -> None:
    channel = kw["channel"]
    commit, dirty = git_state()
    lines = [
        f"# Cổng byte-equality 18 câu control — kênh `{kw['channel_name']}`",
        "",
        f"**Ngày:** {datetime.now(timezone.utc).isoformat(timespec='seconds')} · "
        f"`git_commit` khi verify: `{(commit or 'UNKNOWN')[:7]}` · `git_dirty={dirty}`",
        "",
        f"**Ranked được kiểm:** `{kw['ranked'].as_posix()}`",
        f"**Corpus:** {kw['corpus_note']}",
        "",
        "## Kết quả",
        "",
        "| | khóa | đo được | |",
        "|---|---|---|---|",
        f"| control (18 câu) | `{channel['control_sha256'][:16]}…` | `{kw['got_control'][:16]}…` | "
        f"{'XANH' if not kw['differing'] else 'ĐỎ'} |",
        f"| text-bearing (7 câu) | `{channel['text_sha256'][:16]}…` | `{kw['got_text'][:16]}…` | "
        f"{'đổi' if kw['text_moved'] else 'không đổi'} (ghi nhận, không gác) |",
        "",
    ]
    if kw["differing"]:
        lines += [
            "## Câu control lệch",
            "",
            "| câu | vị trí đổi | phân kỳ đầu tiên |",
            "|---|---:|---|",
        ]
        for qid in kw["differing"]:
            count, first = _diff_report(qid, kw["rows"], kw["baseline"])
            lines.append(f"| `{qid}` | {count} | {first} |")
        lines.append("")
    lines += [
        "## Đọc kết quả",
        "",
        "Kênh OCR được đặc tả là **im lặng** trên câu không có chữ trên hình. Cổng này",
        "không chấm điểm — nó hỏi một câu chặt hơn: thứ hạng có trở về **đúng từng byte**",
        "không. 18 câu không đổi *và* 7 câu đổi là bằng chứng khẳng định kênh đã chạy và",
        "đã đúng phạm vi. Cả hai cùng không đổi nghĩa là kênh tắt hoặc trơ.",
        "",
        "**GATE GREEN**" if kw["green"] else "**GATE RED**",
        "",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def cmd_export(args: argparse.Namespace) -> int:
    """Materialise the production_order channel as a CSV, for human review.

    ``lock`` and ``verify`` never read this file -- both re-derive
    production_order from raw ``ranked.csv`` on every call, so the gate cannot
    drift from the transform. This exists only so a reviewer can open the
    production ordering with ordinary tools instead of trusting an in-memory
    diversify_by_shot pass, and so its bytes can be hashed into the evidence
    tree alongside the raw arms.
    """
    corpus_dir = Path(args.corpus_dir)
    rows = channel_rows(Path(args.ranked), "production_order", corpus_dir)
    out_rows = [
        {"query_id": qid, "rank": rank, "video_id": video_id, "frame_id": frame, "answer_text": ""}
        for qid, items in rows.items()
        for rank, video_id, frame in items
    ]
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=["query_id", "rank", "video_id", "frame_id", "answer_text"]
        )
        writer.writeheader()
        writer.writerows(out_rows)
    print(f"wrote {out_path}  ({len(out_rows)} rows)")
    print(f"  sha256 {sha256_file(out_path)}")
    return EXIT_OK


def cmd_canon(args: argparse.Namespace) -> int:
    """Print canonical lines so lane A can diff two runs with ordinary tools."""
    bench_rows = load_benchmark(Path(args.benchmark))
    text_ids, control_ids = split_by_capability(bench_rows)
    subset = {
        "control": control_ids,
        "text": text_ids,
        "all": [row["query_id"] for row in bench_rows],
    }[args.subset]
    corpus_dir = Path(args.corpus_dir) if args.corpus_dir else None
    rows = channel_rows(Path(args.ranked), args.channel, corpus_dir)
    for line in canonical_lines(rows, subset):
        print(line)
    return EXIT_OK


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    lock = sub.add_parser("lock", help="record the reference hashes for one channel")
    lock.add_argument("--ranked", required=True)
    lock.add_argument("--benchmark", default=str(DEFAULT_BENCHMARK))
    lock.add_argument("--corpus-dir", default=None)
    lock.add_argument("--channel", required=True, choices=CHANNELS)
    lock.add_argument("--label", default="")
    lock.add_argument("--out", default=str(DEFAULT_LOCK))
    lock.add_argument("--replace", action="store_true")
    lock.set_defaults(func=cmd_lock)

    verify = sub.add_parser("verify", help="check a later run against the lock")
    verify.add_argument("--lock", default=str(DEFAULT_LOCK))
    verify.add_argument("--ranked", required=True)
    verify.add_argument("--channel", required=True, choices=CHANNELS)
    verify.add_argument("--corpus-dir", default=None)
    verify.add_argument(
        "--baseline",
        default=None,
        help="ranked CSV the lock was taken from, for row-level diffs "
        "(defaults to the path recorded in the lock)",
    )
    verify.add_argument("--report", default=None)
    verify.add_argument(
        "--allow-corpus-drift",
        action="store_true",
        help=(
            "compare anyway when the corpus differs from the lock. Diagnostic only: "
            "the control ratio it prints is not a statement about the ranking code."
        ),
    )
    verify.set_defaults(func=cmd_verify)

    export = sub.add_parser("export", help="write the production_order channel as a CSV for review")
    export.add_argument("--ranked", required=True, help="raw ranked.csv (not pre-diversified)")
    export.add_argument("--corpus-dir", required=True)
    export.add_argument("--out", required=True)
    export.set_defaults(func=cmd_export)

    canon = sub.add_parser("canon", help="print the canonical lines for external diffing")
    canon.add_argument("--ranked", required=True)
    canon.add_argument("--benchmark", default=str(DEFAULT_BENCHMARK))
    canon.add_argument("--channel", default="raw_core", choices=CHANNELS)
    canon.add_argument("--corpus-dir", default=None)
    canon.add_argument("--subset", default="control", choices=("control", "text", "all"))
    canon.set_defaults(func=cmd_canon)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
