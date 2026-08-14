#!/usr/bin/env python
"""Tile real decoded frames into one labelled contact sheet.

Annotating ground truth means answering "at what second does this happen?"
about a 5-minute video. ``aic_frame_probe.py probe`` already decodes a window,
but it writes one JPEG per frame -- fine for confirming a moment you already
found, useless for *finding* it. This walks the whole video (or a range) at a
coarse stride and lays the frames out as a single grid image with the
**submittable ``frame_idx``** burned into each tile, so the search is: read
one sheet, pick the tile, re-run on a narrow range around it, repeat until the
stride is one frame.

Every number on a tile comes from the same place a submission would: fps from
``map-keyframes`` (never ``cv2.CAP_PROP_FPS``), ``pts_time`` read after
``cap.read()``. A tile labelled ``f12345 t=493.80`` is a promise that
submitting frame 12345 submits that picture.

This does not decide anything. It shows frames; a person still reads them.

Usage::

    # whole video, 6x5 grid
    python scripts/aic_contact_sheet.py L30_V040 -o runs/sheets/L30_V040.jpg

    # zoom into 40-60 s at 40 tiles
    python scripts/aic_contact_sheet.py L30_V040 --start 40 --end 60 \\
        --cols 8 --rows 5 -o runs/sheets/L30_V040_40-60.jpg
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.frames import (  # noqa: E402
    VIDEO_DIR_ENV,
    FrameProbeError,
    decode_frames,
    video_file,
    video_fps,
    video_root,
)

EXIT_OK = 0
EXIT_FAIL = 1
EXIT_BLOCKED = 2

#: Tile width in pixels. 320 keeps a 6x5 sheet under ~2000 px wide, which is
#: legible without becoming a multi-megabyte image.
DEFAULT_TILE_W = 320


def frame_count(video_path: Path) -> int:
    import cv2

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise FrameProbeError(f"cannot open {video_path}")
    try:
        return int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    finally:
        cap.release()


def plan_indices(
    fps: float, total_frames: int, start: float, end: float | None, tiles: int
) -> list[int]:
    """Evenly spaced frame indices covering ``[start, end]``.

    Endpoints included: the last tile lands on the last frame of the range, so
    a sheet of the whole video really does show its end.
    """
    lo = max(0, int(round(start * fps)))
    hi = total_frames - 1 if end is None else min(total_frames - 1, int(round(end * fps)))
    if hi <= lo:
        return [lo]
    if tiles <= 1:
        return [lo]
    step = (hi - lo) / (tiles - 1)
    seen: list[int] = []
    for i in range(tiles):
        idx = int(round(lo + i * step))
        if not seen or idx != seen[-1]:
            seen.append(idx)
    return seen


def build_sheet(frames, cols: int, tile_w: int):
    """Grid of tiles, each captioned with its frame index and pts."""
    import cv2
    import numpy as np

    if not frames:
        raise FrameProbeError("no frames decoded")
    h0, w0 = frames[0].image.shape[:2]
    tile_h = max(1, int(round(tile_w * h0 / w0)))
    caption_h = 22
    cell_h = tile_h + caption_h

    rows = (len(frames) + cols - 1) // cols
    sheet = np.zeros((rows * cell_h, cols * tile_w, 3), dtype=np.uint8)

    for i, frame in enumerate(frames):
        r, c = divmod(i, cols)
        small = cv2.resize(frame.image, (tile_w, tile_h), interpolation=cv2.INTER_AREA)
        y0 = r * cell_h
        x0 = c * tile_w
        sheet[y0 : y0 + tile_h, x0 : x0 + tile_w] = small
        label = f"f{frame.frame_idx} t={frame.pts_time:.2f}"
        cv2.putText(
            sheet,
            label,
            (x0 + 4, y0 + tile_h + 16),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )
    return sheet


def build_parser() -> argparse.ArgumentParser:
    """The CLI surface, exposed so a test can check callers against it.

    ``runs/blind_r1/probe_commands.txt`` shipped 273 commands calling
    ``--center-frame``/``--radius``, flags this script did not have; every one
    of them died in argparse. Nothing caught it because no test ever fed a
    generated command back to the parser that has to accept it.
    """
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("video_id")
    ap.add_argument("--start", type=float, default=0.0, help="range start in seconds")
    ap.add_argument(
        "--end", type=float, default=None, help="range end in seconds (default: end of video)"
    )
    ap.add_argument(
        "--center-frame",
        type=int,
        default=None,
        help="centre the sheet on this frame index instead of --start/--end",
    )
    ap.add_argument(
        "--radius",
        type=int,
        default=15,
        help="half-width in frames around --center-frame (default 15)",
    )
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--rows", type=int, default=5)
    ap.add_argument("--tile-width", type=int, default=DEFAULT_TILE_W)
    ap.add_argument("--quality", type=int, default=80)
    ap.add_argument("-o", "--out", required=True, help="output .jpg path")
    ap.add_argument("--root", default=None, help="video root (default: $AIC_VIDEO_DIR)")
    ap.add_argument("--map-dir", default=None, help="map-keyframes dir")
    return ap


def centre_window(center_frame: int, radius: int, fps: float) -> tuple[float, float]:
    """The ``[start, end]`` seconds a frame-centred sheet should cover."""
    if fps <= 0:
        raise FrameProbeError(f"cannot centre on a frame: fps is {fps}")
    return max(0, center_frame - radius) / fps, (center_frame + radius) / fps


def main(argv: list[str] | None = None) -> int:
    ap = build_parser()
    args = ap.parse_args(argv)

    try:
        import cv2  # noqa: F401
    except ImportError:
        print("opencv is required: pip install opencv-python", file=sys.stderr)
        return EXIT_BLOCKED

    path = video_file(args.video_id, args.root)
    if path is None:
        print(
            f"no source video for {args.video_id} under {video_root(args.root)} -- "
            f"set ${VIDEO_DIR_ENV} to the BTC video drive. Nothing was measured.",
            file=sys.stderr,
        )
        return EXIT_BLOCKED

    try:
        fps = video_fps(args.video_id, args.map_dir)
        total = frame_count(path)
        start, end = args.start, args.end
        if args.center_frame is not None:
            # Frames, not seconds, because that is the unit the caller has: a
            # retrieval candidate is a frame index. Converting here (with the
            # same map-keyframes fps a submission uses, never CAP_PROP_FPS)
            # keeps every caller from doing the division itself and getting a
            # different answer.
            start, end = centre_window(args.center_frame, args.radius, fps)
        indices = plan_indices(fps, total, start, end, args.cols * args.rows)
        frames, seek_exact = decode_frames(path, indices, fps=fps, with_images=True)
    except FrameProbeError as exc:
        print(f"{exc}", file=sys.stderr)
        return EXIT_BLOCKED

    frames = [f for f in frames if f.image is not None]
    if not frames:
        print(f"decoded nothing from {path}", file=sys.stderr)
        return EXIT_FAIL

    import cv2

    sheet = build_sheet(frames, args.cols, args.tile_width)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(out), sheet, [int(cv2.IMWRITE_JPEG_QUALITY), args.quality]):
        print(f"could not write {out}", file=sys.stderr)
        return EXIT_FAIL

    summary = {
        "video_id": args.video_id,
        "video_path": str(path),
        "fps": fps,
        "total_frames": total,
        "duration_s": round(total / fps, 2) if fps else None,
        "range": [start, end],
        "center_frame": args.center_frame,
        "tiles": len(frames),
        "seek_exact": seek_exact,
        "stride_s": round((frames[1].pts_time - frames[0].pts_time), 3) if len(frames) > 1 else 0.0,
        "sheet": str(out),
        "first": {"frame_idx": frames[0].frame_idx, "pts_time": frames[0].pts_time},
        "last": {"frame_idx": frames[-1].frame_idx, "pts_time": frames[-1].pts_time},
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
