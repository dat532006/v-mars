"""Frame-exact probe — pull real frames out of a source video (Plan §A3).

Two jobs, one file:

``probe``
    Decode a window of frames around a moment and write them out with their
    **submittable** ``frame_idx``. This is what an annotator uses to put a real
    number in ``gt_timestamps_btc_real.jsonl`` instead of a keyframe's timestamp,
    and what the operator UI's filmstrip calls into (``/api/aic/filmstrip``).

``verify``
    The acceptance gate. For a BTC keyframe ordinal ``n`` we know the official
    ``frame_idx``; decode the video at that index and check the picture is the
    one BTC shipped. If our index convention were off by one — or off by the
    ``pts_time × fps`` rounding this repo has forbidden since D-01 — the nearest
    match would be a neighbour, and every submission we have ever produced would
    be pointing one frame away from where we think.

    The check is deliberately **relative**: among frames ``[idx-r, idx+r]``, the
    closest to BTC's JPEG must be offset 0. No absolute distance threshold, so
    no constant to tune, and JPEG quality cannot buy a pass.

Neither mode can invent data. The videos are a 77.3 GB BTC download and the
keyframe archive is ~200 GB; when they are absent this exits **2** with the path
it looked for. That is `BLOCKED`, and it is not the same as a failure — but it
is very much not a pass.

Usage::

    # a window of ±2 s around keyframe-mapped frame 37566, at 1-frame stride
    py scripts/aic_frame_probe.py probe L21_V001 --center-frame 37566 \\
        --radius 2.0 --stride 1 -o runs/probe/L21_V001

    # the acceptance gate on three videos with different fps
    py scripts/aic_frame_probe.py verify L21_V001 L25_V004 L24_V044 --keyframes 1,50,100
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.console import ensure_utf8_console  # noqa: E402

# See console.ensure_utf8_console's docstring: Windows console streams default
# to a legacy codepage that crashes on non-ASCII text — this module's own
# subcommand help carries U+2194, so the crash lands before any work at all.
ensure_utf8_console()

from backend.aic.frames import (  # noqa: E402
    VIDEO_DIR_ENV,
    FrameProbeError,
    keyframe_parity,
    probe,
    video_file,
    video_root,
)
from backend.aic.keyframe_map import DEFAULT_MAP_KEYFRAMES_DIR  # noqa: E402
from backend.aic.keyframes import KEYFRAME_DIR_ENV  # noqa: E402

#: Exit codes. 2 means "could not measure", which is not 1 ("measured, failed").
EXIT_OK = 0
EXIT_FAIL = 1
EXIT_BLOCKED = 2


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--video-root", default=None, help=f"overrides ${VIDEO_DIR_ENV}")
    parser.add_argument("--map-dir", default=str(DEFAULT_MAP_KEYFRAMES_DIR))


def cmd_probe(args: argparse.Namespace) -> int:
    try:
        result = probe(
            args.video_id,
            center_frame=args.center_frame,
            center_time=args.center_time,
            radius_seconds=args.radius,
            stride=args.stride,
            limit=args.limit,
            root=args.video_root,
            map_dir=args.map_dir,
            with_images=not args.no_images,
        )
    except FrameProbeError as exc:
        print(f"[frame_probe] BLOCKED: {exc}", file=sys.stderr)
        return EXIT_BLOCKED

    frames = result["frames"]
    out_dir = Path(args.output) if args.output else None
    written: list[dict] = []
    if out_dir is not None:
        import cv2

        out_dir.mkdir(parents=True, exist_ok=True)
    for frame in frames:
        row = {
            "frame_idx": frame.frame_idx,
            "pts_time": frame.pts_time,
            "nominal_time": frame.nominal_time,
        }
        if out_dir is not None and frame.image is not None:
            name = f"{args.video_id}_f{frame.frame_idx:07d}.jpg"
            cv2.imwrite(str(out_dir / name), frame.image)
            row["file"] = name
        written.append(row)

    payload = {
        "video_id": result["video_id"],
        "video_path": result["video_path"],
        "fps": result["fps"],
        "fps_source": result["fps_source"],
        "center_frame": result["center_frame"],
        "radius_frames": result["radius_frames"],
        "stride": result["stride"],
        "requested": len(result["requested"]),
        "decoded": len(frames),
        # Surfaced, not swallowed: False means the fast seek was refused and the
        # file was read from frame 0. Correct either way, but much slower, and
        # an operator waiting 40 s deserves to know why.
        "seek_exact": result["seek_exact"],
        "frames": written,
    }
    if out_dir is not None:
        (out_dir / "frames.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if len(frames) < len(result["requested"]):
        print(
            f"[frame_probe] WARNING: asked for {len(result['requested'])} frames, "
            f"decoded {len(frames)} — the window may run past the end of the video",
            file=sys.stderr,
        )
    return EXIT_OK


def _parse_ordinals(raw: str) -> list[int]:
    return [int(part) for part in raw.replace(" ", "").split(",") if part]


def cmd_verify(args: argparse.Namespace) -> int:
    ordinals = _parse_ordinals(args.keyframes)
    if not ordinals:
        print("[frame_probe] --keyframes needs at least one ordinal", file=sys.stderr)
        return EXIT_BLOCKED

    missing = [vid for vid in args.video_ids if video_file(vid, args.video_root) is None]
    if missing:
        print(
            f"[frame_probe] BLOCKED: no source video for {', '.join(missing)} under "
            f"{video_root(args.video_root)} — set ${VIDEO_DIR_ENV} to the drive holding "
            f"the BTC videos. Parity is UNVERIFIED, not passed.",
            file=sys.stderr,
        )
        return EXIT_BLOCKED

    rows: list[dict] = []
    blocked: list[str] = []
    failures = 0
    for video_id in args.video_ids:
        for n in ordinals:
            try:
                result = keyframe_parity(
                    video_id,
                    n,
                    search_radius=args.search_radius,
                    root=args.video_root,
                    map_dir=args.map_dir,
                    keyframes_root=args.keyframes_root,
                )
            except FrameProbeError as exc:
                blocked.append(f"{video_id} n={n}: {exc}")
                continue
            except KeyError:
                blocked.append(f"{video_id} n={n}: no such keyframe ordinal")
                continue
            failures += 0 if result.matched else 1
            rows.append(
                {
                    "video_id": result.video_id,
                    "n": result.n,
                    "frame_idx": result.frame_idx,
                    "fps": result.fps,
                    "best_offset": result.best_offset,
                    "distance_at_0": round(result.distance, 4),
                    "matched": result.matched,
                    "distances": {str(k): round(v, 4) for k, v in sorted(result.distances.items())},
                }
            )

    for line in blocked:
        print(f"[frame_probe] BLOCKED: {line}", file=sys.stderr)
    if not rows:
        print("[frame_probe] nothing could be measured — parity UNVERIFIED", file=sys.stderr)
        return EXIT_BLOCKED

    print(json.dumps({"comparisons": rows, "blocked": blocked}, ensure_ascii=False, indent=2))
    fps_values = sorted({row["fps"] for row in rows})
    print(
        f"[frame_probe] {len(rows) - failures}/{len(rows)} keyframes matched at offset 0 "
        f"across fps {fps_values}",
        file=sys.stderr,
    )
    if failures:
        print(
            f"[frame_probe] FAIL: {failures} keyframe(s) matched a neighbouring frame — "
            f"the frame_id convention is off, and every submission built so far points "
            f"at the wrong frame",
            file=sys.stderr,
        )
        return EXIT_FAIL
    if len(fps_values) < args.min_fps_variants:
        print(
            f"[frame_probe] INCOMPLETE: gate asks for {args.min_fps_variants} distinct fps, "
            f"measured {len(fps_values)} ({fps_values})",
            file=sys.stderr,
        )
        return EXIT_BLOCKED
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    p_probe = sub.add_parser("probe", help="decode a window of real frames")
    p_probe.add_argument("video_id")
    centre = p_probe.add_mutually_exclusive_group(required=True)
    centre.add_argument("--center-frame", type=int, help="original-video frame index")
    centre.add_argument("--center-time", type=float, help="seconds; converted with BTC fps")
    p_probe.add_argument("--radius", type=float, default=2.0, help="seconds either side")
    p_probe.add_argument("--stride", type=int, default=1, help="frames between samples")
    p_probe.add_argument("--limit", type=int, default=0, help="cap frames, nearest-first")
    p_probe.add_argument("-o", "--output", help="directory for JPEGs + frames.json")
    p_probe.add_argument("--no-images", action="store_true", help="index/time list only")
    _add_common(p_probe)
    p_probe.set_defaults(func=cmd_probe)

    p_verify = sub.add_parser("verify", help="BTC keyframe ↔ decoded frame parity gate")
    p_verify.add_argument("video_ids", nargs="+")
    p_verify.add_argument("--keyframes", default="1,50,100", help="comma-separated ordinals n")
    p_verify.add_argument("--search-radius", type=int, default=5, help="± frames compared")
    p_verify.add_argument(
        "--min-fps-variants",
        type=int,
        default=3,
        help="distinct fps required for the gate to count as complete",
    )
    p_verify.add_argument(
        "--keyframes-root",
        default=None,
        help=f"directory holding <video_id>/<n:03d>.jpg; overrides ${KEYFRAME_DIR_ENV} "
        "(default data/keyframes). The BTC archive is ~200 GB and lives outside the "
        "checkout, so without this the gate can only ever report BLOCKED on a machine "
        "that keeps it on another drive.",
    )
    _add_common(p_verify)
    p_verify.set_defaults(func=cmd_verify)

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
