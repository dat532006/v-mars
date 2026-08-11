"""Build AIC-format ground truth from human-noted YouTube timestamps.

This is the Tier-0 path to a real evaluation set (P1-05) that needs **zero**
extra downloads. Every batch-1 video already ships a ``watch_url`` in
``media-info`` and a real per-video ``fps`` in ``map-keyframes``. So a human
can, per query:

    1. open the video's ``watch_url`` (``aic_search --review-out`` already
       emits a ``youtube_url`` seeked to each reviewable keyframe),
    2. scrub to the moment the query describes and read the timestamp ``t``
       (seconds; YouTube shows it, or hover the scrubber),
    3. record ``t`` here with a half-width ``w`` (in seconds).

This tool turns each ``(query_id, type, video_id, t, w)`` into the official
``[s, e]`` frame range that ``groundtruth.py`` / ``aic_eval.py`` consume:

    frame = round(t * fps)                    # fps from map-keyframes, verbatim
    [s, e] = [round((t - w) * fps), round((t + w) * fps)]  # clamped to >= 0

``fps`` is read from the video's own ``map-keyframes`` CSV — never assumed 25
or 30 (batch 1 has 25.0, 29.97, 30.0, 26.44). We compute the frame index from
the timestamp here because the moment a human marks is almost never exactly on
a shipped keyframe; that is the whole point (the GT range is defined on the
original video's frame axis, not on the keyframe subset — rules 2.1.1 and BTC
Q&A row 11/§3). The keyframe CSV is used only for its authoritative ``fps``.

Input (JSONL, one object per line)::

    {"query_id": "q1", "type": "kis", "video_id": "L21_V001", "t": 42.5, "w": 2.0}
    {"query_id": "q2", "type": "qa",  "video_id": "L22_V010", "t": 12.0, "w": 1.5,
     "answers": ["màu đỏ"]}
    {"query_id": "t1", "type": "trake", "video_id": "L10_V010",
     "events": [{"t": 4.0, "w_frames": 4}, {"t": 6.2, "w_frames": 4}]}

Rows may — and under ``--require-provenance`` must — also carry ``t_source``
(how the timestamp was obtained, e.g. ``"youtube_seek, đọc trên thanh thời
gian"``) and ``youtube_duration`` (seconds, from ``media-info``). Those two are
what let a reviewer re-check the file months later, and their absence is why
nobody could re-check the 50-query set.

Three integrity gates run over the whole file: a warning when a query's
timestamps all sit on a round 5 s grid, a warning when the corpus as a whole
does, and a **hard failure** when two queries on different videos share a
timestamp vector. See :data:`GRID_SECONDS`.

``w`` is a half-width in **seconds**; ``w_frames`` is a half-width in **frames**
and takes priority where both appear. Use ``w`` for KIS/QA (BTC's own Q&A example
spans 101 frames, which is what ``w = 2.0`` gives) and ``w_frames`` for TRAKE,
whose tolerance BTC states in frames -- ``w_frames = 4`` is 9 frames on 25.0,
26.44, 29.97 and 30.0 fps alike, where ``w`` would silently differ per video.

Output: ``data/eval/aic_ground_truth.jsonl`` in the exact schema
``GroundTruthStore.load`` parses — validated on the way out, so a bad row
fails here instead of at eval time.

Usage::

    py scripts/aic_make_gt.py data/eval/gt_timestamps.jsonl \\
        -o data/eval/aic_ground_truth.jsonl
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.groundtruth import (  # noqa: E402
    GroundTruthEntry,
    GroundTruthStore,
    parse_ground_truth_line,
)
from backend.aic.keyframe_map import DEFAULT_MAP_KEYFRAMES_DIR, KeyframeMap  # noqa: E402

DEFAULT_OUT = Path("data/eval/aic_ground_truth.jsonl")

#: Integrity gates, added after ``data/eval/synthetic_gt_timestamps_qa_trake.jsonl``
#: was found to be mostly *generated* rather than annotated: 48 of its 50 rows
#: sit on a round multiple of 10 s, three different videos share the timestamp
#: vector ``150, 350, 550, 750, 950``, and two more share ``100, 300, ..., 900``.
#: Scrubbing a video by hand does not produce that. Both gates below would have
#: caught it on the day it was written, which is the only reason to have them.
GRID_SECONDS = 5.0

#: Share of annotated moments landing exactly on the grid that stops looking
#: like coincidence. Reading a timestamp off YouTube gives whole seconds at
#: best, so a truthful file lands on a 5 s multiple about 20% of the time; half
#: the file doing it is a pattern, not luck.
GRID_ALERT_RATIO = 0.5


def _on_grid(t: float, grid: float = GRID_SECONDS) -> bool:
    return abs(t / grid - round(t / grid)) < 1e-9


def moment_times(row: dict) -> list[float]:
    """Every annotated ``t`` in one timestamps row, in order."""
    if row.get("type") == "trake":
        return [float(ev["t"]) for ev in (row.get("events") or []) if ev.get("t") is not None]
    if row.get("t") is None:
        return []
    return [float(row["t"])]


def check_timestamp_grid(annotated: list[tuple[str, str, list[float]]]) -> list[str]:
    """Non-fatal warnings about timestamps that look generated, not annotated.

    Per query: every moment of a multi-moment query on the same 5 s grid. One
    lone timestamp on the grid means nothing (5:40 is a real place in a video),
    so single-moment rows are only counted towards the corpus-wide ratio.
    """
    warnings: list[str] = []
    on_grid = total = 0
    for query_id, _video_id, times in annotated:
        if not times:
            continue
        total += len(times)
        on_grid += sum(1 for t in times if _on_grid(t))
        if len(times) >= 2 and all(_on_grid(t) for t in times):
            warnings.append(
                f"{query_id}: all {len(times)} timestamps are exact multiples of "
                f"{GRID_SECONDS:g}s ({', '.join(f'{t:g}' for t in times)}) -- "
                "hand-scrubbed moments do not line up like that"
            )
    if total >= 10 and on_grid / total >= GRID_ALERT_RATIO:
        warnings.append(
            f"corpus: {on_grid}/{total} moments ({on_grid / total:.0%}) sit on the "
            f"{GRID_SECONDS:g}s grid -- expected ~20% for timestamps read off a player"
        )
    return warnings


def check_timestamp_collisions(annotated: list[tuple[str, str, list[float]]]) -> list[str]:
    """Fatal: the same multi-moment timestamp vector on two different videos.

    Two people scrubbing two unrelated videos do not land on the same five
    moments. One vector shared across videos means the numbers were written
    without opening the video, and everything measured on them is void.
    """
    by_vector: dict[tuple[float, ...], list[tuple[str, str]]] = {}
    for query_id, video_id, times in annotated:
        if len(times) >= 2:
            by_vector.setdefault(tuple(times), []).append((query_id, video_id))

    problems: list[str] = []
    for vector, owners in sorted(by_vector.items()):
        if len({video_id for _q, video_id in owners}) < 2:
            continue
        who = ", ".join(f"{q} ({v})" for q, v in owners)
        problems.append(
            f"timestamp vector {', '.join(f'{t:g}' for t in vector)} is shared by "
            f"queries on different videos: {who}"
        )
    return problems


def check_provenance(row: dict, times: list[float], *, required: bool) -> list[str]:
    """``t_source`` / ``youtube_duration`` checks for one row.

    ``youtube_duration`` is what makes a GT re-checkable months later: it pins
    which cut of the video the annotator was looking at, and a ``t`` past the
    end of it is proof the number was never read off that video. Presence is
    only enforced under ``--require-provenance``; the range check runs whenever
    a duration is there at all.
    """
    query_id = row.get("query_id", "?")
    problems: list[str] = []
    if required:
        if not str(row.get("t_source") or "").strip():
            problems.append(f"{query_id}: missing 't_source' (how the timestamp was obtained)")
        if row.get("youtube_duration") is None:
            problems.append(f"{query_id}: missing 'youtube_duration' (seconds, from media-info)")
    duration = row.get("youtube_duration")
    if duration is not None:
        try:
            duration = float(duration)
        except (TypeError, ValueError):
            return problems + [f"{query_id}: youtube_duration must be a number, got {duration!r}"]
        for t in times:
            if t > duration:
                problems.append(
                    f"{query_id}: t={t:g}s is past the end of the video "
                    f"(youtube_duration={duration:g}s)"
                )
    return problems


def time_to_range(t: float, w: float, fps: float) -> list[int]:
    """``[s, e]`` official frame range for a moment at ``t`` +/- ``w`` seconds.

    Clamped so ``s >= 0``; ``e`` is left unclamped on the high side (the caller
    does not know the video's last frame here, and an over-long ``e`` only ever
    makes the range more forgiving, never wrong-way inverted).
    """
    if w < 0:
        raise ValueError(f"half-width w must be >= 0, got {w}")
    s = max(0, round((t - w) * fps))
    e = round((t + w) * fps)
    if e < s:  # only possible via a rounding edge at t≈0
        e = s
    return [s, e]


def frames_to_range(t: float, w_frames: int, fps: float) -> list[int]:
    """``[s, e]`` for a moment at ``t`` +/- ``w_frames`` **frames** (fps-independent).

    ``w`` is in seconds, so the same ``w`` yields a different number of frames on
    every fps in the batch (25.0 / 26.44 / 29.97 / 30.0) -- but BTC states the
    TRAKE tolerance in *frames* ("usually under 10", btc_email:19). Expressing the
    half-width in frames makes the window mean the same thing on every video:
    ``w_frames=4`` is exactly 9 frames everywhere.
    """
    if w_frames < 0:
        raise ValueError(f"half-width w_frames must be >= 0, got {w_frames}")
    center = round(t * fps)
    return [max(0, center - w_frames), center + w_frames]


def _half_width_frames(spec: dict, query_id: str) -> int | None:
    """Validated ``w_frames`` from a row/event, or None if it does not use one."""
    raw = spec.get("w_frames")
    if raw is None:
        return None
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise ValueError(f"{query_id}: w_frames must be a number, got {raw!r}")
    if float(raw) != int(raw):
        # Half a frame does not exist; rounding one silently would quietly widen
        # or narrow the window the whole TRAKE score depends on.
        raise ValueError(f"{query_id}: w_frames must be a whole number of frames, got {raw!r}")
    return int(raw)


def moment_to_range(spec: dict, fps: float, query_id: str) -> list[int]:
    """``[s, e]`` for one annotated moment, ``w_frames`` taking priority over ``w``."""
    t = float(spec["t"])
    w_frames = _half_width_frames(spec, query_id)
    if w_frames is not None:
        return frames_to_range(t, w_frames, fps)
    return time_to_range(t, float(spec.get("w", 0.0)), fps)


def build_entry(row: dict, kmap: KeyframeMap) -> GroundTruthEntry:
    """Convert one timestamp row into a validated GroundTruthEntry."""
    query_id = row["query_id"]
    qtype = row["type"]
    video_id = row["video_id"]

    if video_id not in kmap:
        raise ValueError(f"{query_id}: video_id {video_id!r} not in map-keyframes")
    fps = kmap[video_id].fps
    if fps <= 0:
        raise ValueError(f"{query_id}: video {video_id!r} has no usable fps")

    if qtype in ("kis", "qa"):
        if row.get("t") is None:
            raise ValueError(f"{query_id}: 't' is null -- still awaiting annotation")
        ranges = [moment_to_range(row, fps, query_id)]
        out: dict = {"query_id": query_id, "type": qtype, "video_id": video_id, "ranges": ranges}
        if qtype == "qa":
            answers = row.get("answers") or []
            if not answers:
                raise ValueError(f"{query_id}: qa row needs a non-empty 'answers' list")
            out["answers"] = list(answers)
    elif qtype == "trake":
        events = row.get("events") or []
        if not events:
            raise ValueError(f"{query_id}: trake row needs a non-empty 'events' list")
        for ix, ev in enumerate(events):
            if ev.get("t") is None:
                raise ValueError(f"{query_id}: event {ix} 't' is null -- still awaiting annotation")
        event_ranges = [moment_to_range(ev, fps, query_id) for ev in events]
        out = {
            "query_id": query_id,
            "type": qtype,
            "video_id": video_id,
            "event_ranges": event_ranges,
        }
    else:
        raise ValueError(f"{query_id}: unknown type {qtype!r} (kis|qa|trake)")

    # Round-trip through the real parser so this file can never emit a row the
    # evaluator would reject — same schema, same validation, one source of truth.
    return parse_ground_truth_line(out)


def main() -> None:
    parser = argparse.ArgumentParser(description="Timestamps -> AIC ground truth JSONL")
    parser.add_argument("timestamps_file", help="JSONL of {query_id, type, video_id, t, w, ...}")
    parser.add_argument("-o", "--output", default=str(DEFAULT_OUT))
    parser.add_argument("--map-dir", default=str(DEFAULT_MAP_KEYFRAMES_DIR))
    parser.add_argument(
        "--only-type",
        choices=("kis", "qa", "trake"),
        default=None,
        help="emit only rows of this type, so one timestamp file can produce a "
        "per-type GT. aic_eval averages over every entry in the GT it is given, "
        "so scoring a qa-only run against a mixed qa+trake GT divides by the wrong "
        "denominator. Filtering happens before validation: rows of other types are "
        "skipped entirely, not merely dropped from the output.",
    )
    parser.add_argument(
        "--require-provenance",
        action="store_true",
        help="fail unless every row carries 't_source' and 'youtube_duration'. On for "
        "any GT that claims to be annotated from real video; leaving it off is how "
        "gt_timestamps_btc_qa_trake.jsonl became un-recheckable.",
    )
    args = parser.parse_args()

    print(f"[aic_make_gt] loading map-keyframes from {args.map_dir} ...")
    kmap = KeyframeMap.load(args.map_dir)
    print(f"[aic_make_gt] {len(kmap)} videos in map")

    entries: dict[str, GroundTruthEntry] = {}
    problems: list[str] = []
    annotated: list[tuple[str, str, list[float]]] = []
    with open(args.timestamps_file, encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
                if args.only_type is not None and row.get("type") != args.only_type:
                    continue
                entry = build_entry(row, kmap)
            except (json.JSONDecodeError, KeyError, ValueError) as exc:
                problems.append(f"line {line_no}: {exc}")
                continue
            if entry.query_id in entries:
                problems.append(f"line {line_no}: duplicate query_id {entry.query_id!r}")
                continue
            entries[entry.query_id] = entry
            times = moment_times(row)
            annotated.append((entry.query_id, row["video_id"], times))
            problems.extend(check_provenance(row, times, required=args.require_provenance))

    for w in check_timestamp_grid(annotated):
        print(f"[aic_make_gt]   WARNING: {w}")
    problems.extend(check_timestamp_collisions(annotated))

    for p in problems:
        print(f"[aic_make_gt]   PROBLEM: {p}")
    if problems:
        print(f"[aic_make_gt] FAIL: {len(problems)} bad row(s); no output written")
        sys.exit(1)

    store = GroundTruthStore(entries)
    store.save(args.output)
    by_type: dict[str, int] = {}
    for e in entries.values():
        by_type[e.query_type] = by_type.get(e.query_type, 0) + 1
    counts = ", ".join(f"{t}={n}" for t, n in sorted(by_type.items()))
    print(f"[aic_make_gt] wrote {args.output} ({len(entries)} queries: {counts})")


if __name__ == "__main__":
    main()
