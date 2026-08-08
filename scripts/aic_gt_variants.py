"""Generate anti-bias ground-truth variants to stress-test mapped-only scoring.

Why this exists (docs/Reports/home_eval_2026-08-08.md, §2): the internal GT was
annotated by *opening a shipped keyframe image and reading its timestamp*, so
86/100 GT centers land exactly on a keyframe and 100/100 within one frame. BTC's
real GT marks an arbitrary moment in the original video, with no such pull toward
the keyframe subset. The consequence is that the internal eval **structurally
cannot see the cost of mapped-only submission**: our answers are keyframes, and
the GT sits on keyframes, so the two are aligned by construction, not by merit.

This tool re-centers each GT moment relative to the surrounding keyframes so the
alignment is broken deliberately, and lets the window width be swept — turning a
single score into a sensitivity curve. It reads the same
``{query_id, type, video_id, t, w}`` timestamp file ``aic_make_gt`` consumes and
writes the same official ``[s, e]`` GT schema (round-tripped through the real
parser), so the output drops straight into ``aic_eval.py``.

Center modes (per KIS/QA moment; TRAKE events are shifted the same way):
    keyframe  keep t as-is -> reproduces the biased internal GT (identity check)
    midpoint  move t to the midpoint between its two nearest keyframes -> the
              worst case for mapped-only: the marked moment is maximally far
              from any shipped keyframe
    random    move t to a uniformly random point within the gap around it
              (seeded, so a run is reproducible) -> the realistic case

Width (``--width-seconds``) overrides every row's ``w`` so a single file can be
regenerated across a window sweep (0.2s ~ the <10-frame TRAKE window, 2.0s, 4.0s).

Usage:
    py scripts/aic_gt_variants.py data/eval/gt_timestamps_btc.jsonl \\
        --center midpoint --width-seconds 0.4 \\
        -o data/eval/variants/gt_midpoint_w0.4.jsonl
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

from backend.aic.groundtruth import GroundTruthEntry, GroundTruthStore  # noqa: E402
from backend.aic.keyframe_map import DEFAULT_MAP_KEYFRAMES_DIR, KeyframeMap  # noqa: E402
from scripts.aic_make_gt import build_entry  # noqa: E402

CENTER_MODES = ("keyframe", "midpoint", "random")


def _keyframe_times(kmap: KeyframeMap, video_id: str) -> list[float]:
    """Sorted keyframe timestamps (seconds) for a video, from frame_idx / fps."""
    video = kmap[video_id]
    fps = video.fps
    return sorted((kf.frame_idx / fps) for kf in video.keyframes)


def _bracket(times: list[float], t: float) -> tuple[float, float]:
    """The keyframe-time gap ``[lo, hi]`` that ``t`` falls in (clamped at ends).

    A center sitting *exactly* on an interior keyframe (86/100 of the real GT)
    takes the **forward** gap ``[K, next]`` rather than the backward one, so a
    midpoint/random shift always has a real gap to move within — otherwise the
    most common case (on-keyframe) would collapse to a degenerate zero-width
    bracket and every shift would silently no-op, reproducing the very bias
    this tool exists to break. Uses ``lo <= t < nxt`` to pick that forward gap.
    """
    if not times:
        return (t, t)
    if t <= times[0]:
        return (times[0], times[1] if len(times) > 1 else times[0])
    if t >= times[-1]:
        return (times[-2] if len(times) > 1 else times[-1], times[-1])
    lo = times[0]
    for nxt in times[1:]:
        if lo <= t < nxt:
            return (lo, nxt)
        lo = nxt
    return (times[-1], times[-1])


def shift_center(t: float, kf_times: list[float], mode: str, rng: random.Random) -> float:
    """Move ``t`` off the keyframe grid per ``mode`` (see module docstring)."""
    if mode == "keyframe" or not kf_times:
        return t
    lo, hi = _bracket(kf_times, t)
    if hi <= lo:
        return t
    if mode == "midpoint":
        return (lo + hi) / 2.0
    if mode == "random":
        return rng.uniform(lo, hi)
    raise ValueError(f"unknown center mode {mode!r} (use one of {CENTER_MODES})")


def _apply(
    row: dict, kmap: KeyframeMap, mode: str, width: float | None, rng: random.Random
) -> dict:
    """Return a copy of a timestamp row with its center(s) shifted / width set."""
    out = dict(row)
    kf_times = _keyframe_times(kmap, row["video_id"]) if row["video_id"] in kmap else []
    if row.get("type") == "trake":
        out["events"] = [
            {
                **ev,
                "t": shift_center(float(ev["t"]), kf_times, mode, rng),
                **({"w": width} if width is not None else {}),
            }
            for ev in row.get("events", [])
        ]
    else:
        if "t" in row:
            out["t"] = shift_center(float(row["t"]), kf_times, mode, rng)
        if width is not None:
            out["w"] = width
    return out


def build_variant(
    rows: list[dict],
    kmap: KeyframeMap,
    mode: str,
    width: float | None,
    seed: int,
) -> tuple[dict[str, GroundTruthEntry], list[str]]:
    """Build shifted GT entries; returns (entries, problems) without writing."""
    rng = random.Random(seed)
    entries: dict[str, GroundTruthEntry] = {}
    problems: list[str] = []
    for line_no, row in enumerate(rows, start=1):
        try:
            entry = build_entry(_apply(row, kmap, mode, width, rng), kmap)
        except (KeyError, ValueError) as exc:
            problems.append(f"row {line_no} ({row.get('query_id', '?')}): {exc}")
            continue
        entries[entry.query_id] = entry
    return entries, problems


def main() -> None:
    parser = argparse.ArgumentParser(description="Anti-bias GT variant generator")
    parser.add_argument("timestamps_file", help="JSONL of {query_id, type, video_id, t, w, ...}")
    parser.add_argument("-o", "--output", required=True)
    parser.add_argument("--center", choices=CENTER_MODES, default="midpoint")
    parser.add_argument(
        "--width-seconds",
        type=float,
        default=None,
        help="override every row's half-width w (seconds); omit to keep each row's own w",
    )
    parser.add_argument("--seed", type=int, default=0, help="RNG seed for --center random")
    parser.add_argument("--map-dir", default=str(DEFAULT_MAP_KEYFRAMES_DIR))
    args = parser.parse_args()

    kmap = KeyframeMap.load(args.map_dir)
    rows = [
        json.loads(line)
        for line in Path(args.timestamps_file).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    entries, problems = build_variant(rows, kmap, args.center, args.width_seconds, args.seed)
    for p in problems:
        print(f"[aic_gt_variants]   PROBLEM: {p}")
    if problems:
        print(f"[aic_gt_variants] FAIL: {len(problems)} bad row(s); no output written")
        sys.exit(1)

    GroundTruthStore(entries).save(args.output)
    width_note = f"w={args.width_seconds}s" if args.width_seconds is not None else "w=per-row"
    print(
        f"[aic_gt_variants] wrote {args.output}: {len(entries)} queries, "
        f"center={args.center}, {width_note}, seed={args.seed}"
    )


if __name__ == "__main__":
    main()
