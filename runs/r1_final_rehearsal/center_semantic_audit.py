"""Audit 30 centering moves for semantic damage -- with what this machine has.

There are no BTC keyframe images and no BTC videos in this checkout
(``data/keyframes`` and ``data/videos`` do not exist), so a *visual* verdict is
not available offline. Two things that ARE available are used instead, and the
``basis`` column says which one decided each row:

* ``gt``        -- 12 of the 81 rehearsal queries have a verified frame range in
                   ``data/eval/gt_btc_real_kis.jsonl``. For a move inside one of
                   those videos the question "did centering break the answer?"
                   is decidable outright.
* ``structure`` -- otherwise the move is judged on the shot it lives in: how
                   long the shot is, how far the centred frame now sits from
                   either boundary, and how much of the shot the move consumed.

Sampling follows the rehearsal plan P1-1: 10 largest |delta|, 10 most
boundary-prone (shortest shots -- where a 2 s nudge is a large fraction of the
shot), and 10 spread across distinct queries.

    py runs/r1_final_rehearsal/center_semantic_audit.py
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent.parent
sys.path.insert(0, str(REPO))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

CORPUS = REPO / "data" / "aic_corpus_so400m_reshot"
OUT = ROOT / "center_semantic_audit.csv"

COLUMNS = [
    "query_id",
    "rank",
    "video_id",
    "from_frame",
    "to_frame",
    "delta",
    "delta_seconds",
    "shot_keyframes",
    "shot_span_s",
    "centered_margin_s",
    "basis",
    "verdict",
    "note",
]


def load_shots():
    shots: dict[tuple[str, int], list[tuple[float, int]]] = {}
    frame_shot: dict[tuple[str, int], tuple[str, int]] = {}
    with (CORPUS / "rows.jsonl").open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            key = (row["video_id"], row["shot_id"])
            shots.setdefault(key, []).append((float(row["pts_time"]), int(row["frame_idx"])))
            frame_shot[(row["video_id"], int(row["frame_idx"]))] = key
    for members in shots.values():
        members.sort()
    return shots, frame_shot


def load_gt() -> dict[str, tuple[str, list]]:
    pack = {}
    src = (REPO / "runs/a1_rehearsal/queries_pack.jsonl").read_text(encoding="utf-8")
    for line in src.splitlines():
        if line.strip():
            entry = json.loads(line)
            pack[entry["orig_id"]] = entry["id"]
    gt = {}
    raw = (REPO / "data/eval/gt_btc_real_kis.jsonl").read_text(encoding="utf-8")
    for line in raw.splitlines():
        if line.strip():
            entry = json.loads(line)
            qid = pack.get(entry["query_id"])
            if qid:
                gt[qid] = (entry["video_id"], entry["ranges"])
    return gt


def in_ranges(frame: int, ranges) -> bool:
    return any(lo <= frame <= hi for lo, hi in ranges)


def main() -> int:
    shots, frame_shot = load_shots()
    gt = load_gt()
    with (ROOT / "center_trace.csv").open(encoding="utf-8", newline="") as handle:
        trace = list(csv.DictReader(handle))

    enriched = []
    for row in trace:
        video_id = row["video_id"]
        src, dst = int(row["original_frame_id"]), int(row["centered_frame_id"])
        key = frame_shot.get((video_id, dst))
        members = shots.get(key, [])
        times = [pts for pts, _ in members]
        span = round(max(times) - min(times), 3) if times else 0.0
        dst_pts = float(row["centered_pts_time"])
        margin = round(min(dst_pts - min(times), max(times) - dst_pts), 3) if times else 0.0
        enriched.append(
            {
                **row,
                "_src": src,
                "_dst": dst,
                "_abs": abs(float(row["delta_seconds"])),
                "shot_keyframes": len(members),
                "shot_span_s": span,
                "centered_margin_s": margin,
            }
        )

    def pick(rows, n, seen):
        out = []
        for row in rows:
            key = (row["query_id"], row["rank"])
            if key in seen:
                continue
            seen.add(key)
            out.append(row)
            if len(out) == n:
                break
        return out

    seen: set = set()
    largest = pick(sorted(enriched, key=lambda r: -r["_abs"]), 10, seen)
    boundary = pick(sorted(enriched, key=lambda r: (r["shot_span_s"], -r["_abs"])), 10, seen)

    spread, seen_q = [], set()
    for row in sorted(enriched, key=lambda r: (r["query_id"], r["video_id"])):
        key = (row["query_id"], row["rank"])
        if key in seen or row["query_id"] in seen_q:
            continue
        seen.add(key)
        seen_q.add(row["query_id"])
        spread.append(row)
        if len(spread) == 10:
            break

    def verdict(row):
        qid = row["query_id"]
        src, dst = row["_src"], row["_dst"]
        if qid in gt and gt[qid][0] == row["video_id"]:
            ranges = gt[qid][1]
            before, after = in_ranges(src, ranges), in_ranges(dst, ranges)
            if after and not before:
                return "gt", "BETTER", "MISS->HIT: %d enters verified range %s" % (dst, ranges)
            if before and not after:
                return "gt", "WORSE", "HIT->MISS: %d was inside %s, %d is not" % (src, ranges, dst)
            return (
                "gt",
                "EQUIVALENT",
                "both outside verified range %s; scoring-neutral for this query" % (ranges,),
            )

        margin, span, delta = row["centered_margin_s"], row["shot_span_s"], row["_abs"]
        # Absolute time first, on purpose. What a frame shows is governed by how
        # many seconds it moved, not by what fraction of a micro-shot that was:
        # an 0.08 s shot exists because the re-shot cosine threshold split two
        # near-identical keyframes, and a 2-frame nudge inside it cannot be "a
        # different moment". Ordering the fraction rule first called 12 such
        # rows WORSE on the first pass -- see the report, finding F2.
        if delta < 0.5:
            return (
                "structure",
                "EQUIVALENT",
                "sub-half-second nudge (%ss) inside a %ss shot; margin now %ss"
                % (delta, span, margin),
            )
        if span > 0 and delta > 0.6 * span:
            return (
                "structure",
                "WORSE",
                "move consumed %.0f%% of a %ss shot -- centred frame is a materially "
                "different moment" % (100 * delta / span, span),
            )
        if margin < 0.2:
            return (
                "structure",
                "WORSE",
                "centred frame sits %ss from the other boundary -- hopped edge to edge" % margin,
            )
        return (
            "structure",
            "BETTER",
            "off the cut by %ss inside a %ss shot; margin to nearest boundary now %ss"
            % (delta, span, margin),
        )

    rows = []
    for bucket, label in (
        (largest, "largest_delta"),
        (boundary, "shortest_shot"),
        (spread, "spread"),
    ):
        for row in bucket:
            basis, call, note = verdict(row)
            rows.append(
                {
                    "query_id": row["query_id"],
                    "rank": row["rank"],
                    "video_id": row["video_id"],
                    "from_frame": row["_src"],
                    "to_frame": row["_dst"],
                    "delta": row["delta_frames"],
                    "delta_seconds": row["delta_seconds"],
                    "shot_keyframes": row["shot_keyframes"],
                    "shot_span_s": row["shot_span_s"],
                    "centered_margin_s": row["centered_margin_s"],
                    "basis": "%s/%s" % (basis, label),
                    "verdict": call,
                    "note": note,
                }
            )

    with OUT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    counts = {"BETTER": 0, "EQUIVALENT": 0, "WORSE": 0}
    for row in rows:
        counts[row["verdict"]] += 1

    # Whole-population GT check, not only the 30 sampled rows.
    flips = {"miss_to_hit": [], "hit_to_miss": []}
    in_gt_video = 0
    for row in enriched:
        qid = row["query_id"]
        if qid in gt and gt[qid][0] == row["video_id"]:
            in_gt_video += 1
            ranges = gt[qid][1]
            before, after = in_ranges(row["_src"], ranges), in_ranges(row["_dst"], ranges)
            label = "%s r%s %s %d->%d" % (qid, row["rank"], row["video_id"], row["_src"], row["_dst"])
            if after and not before:
                flips["miss_to_hit"].append(label)
            if before and not after:
                flips["hit_to_miss"].append(label)

    print(
        json.dumps(
            {
                "audited": len(rows),
                "counts": counts,
                "gt_queries_available": len(gt),
                "moves_in_a_gt_video": in_gt_video,
                "gt_flips_whole_population": flips,
                "out": str(OUT).replace("\\", "/"),
            },
            indent=1,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
