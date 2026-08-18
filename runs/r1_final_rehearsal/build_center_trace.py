"""Make every centered row traceable back to its original frame DURING review.

``center_report.json`` records the moves, but a JSON blob of 586 objects is not
something an operator consults while working through a ranking -- so the gate
P0-4 asks for a surface they will actually open. This joins the report against
``map-keyframes`` (authoritative ``pts_time``) and ``media-info`` (``watch_url``)
and writes one row per move with **both** deep links, so the reviewer can watch
the original second and the centered second back to back and decide.

It reads the same two production stores ``scripts/aic_triage_sheet.py`` reads;
nothing here re-derives timing on its own.

    py runs/r1_final_rehearsal/build_center_trace.py
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent.parent
sys.path.insert(0, str(REPO))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

from backend.aic.keyframe_map import DEFAULT_MAP_KEYFRAMES_DIR, KeyframeMap  # noqa: E402
from backend.aic.media_info import DEFAULT_MEDIA_INFO_DIR  # noqa: E402

COLUMNS = [
    "query_id",
    "rank",
    "video_id",
    "original_frame_id",
    "centered_frame_id",
    "delta_frames",
    "original_pts_time",
    "centered_pts_time",
    "delta_seconds",
    "original_url",
    "centered_url",
]


def load_media(media_dir: Path) -> dict[str, dict]:
    store: dict[str, dict] = {}
    for path in sorted(media_dir.glob("*.json")):
        try:
            store[path.stem] = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
    return store


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--report", default=str(ROOT / "center_report.json"))
    parser.add_argument("--out", default=str(ROOT / "center_trace.csv"))
    parser.add_argument("--map-keyframes-dir", default=str(DEFAULT_MAP_KEYFRAMES_DIR))
    parser.add_argument("--media-dir", default=str(DEFAULT_MEDIA_INFO_DIR))
    args = parser.parse_args()

    report = json.loads(Path(args.report).read_text(encoding="utf-8"))
    moves = report["moves"]
    keymap = KeyframeMap.load(Path(args.map_keyframes_dir))
    media = load_media(Path(args.media_dir))

    def pts_of(video_id: str, frame_idx: int) -> float | None:
        video = keymap.videos.get(video_id)
        if video is None or not video.keyframes:
            return None
        match = min(video.keyframes, key=lambda kf: abs(kf.frame_idx - frame_idx))
        return round(match.pts_time, 3) if match.frame_idx == frame_idx else None

    def url_of(video_id: str, pts: float | None) -> str:
        base = (media.get(video_id) or {}).get("watch_url", "")
        if not base or pts is None:
            return base
        return f"{base}&t={int(pts)}s"

    rows, unresolved = [], []
    for move in moves:
        video_id = move["video_id"]
        src, dst = int(move["from"]), int(move["to"])
        src_pts, dst_pts = pts_of(video_id, src), pts_of(video_id, dst)
        if src_pts is None or dst_pts is None:
            unresolved.append((move["query_id"], move["rank"], video_id, src, dst))
        rows.append(
            {
                "query_id": move["query_id"],
                "rank": move["rank"],
                "video_id": video_id,
                "original_frame_id": src,
                "centered_frame_id": dst,
                "delta_frames": dst - src,
                "original_pts_time": src_pts if src_pts is not None else "",
                "centered_pts_time": dst_pts if dst_pts is not None else "",
                "delta_seconds": (
                    round(dst_pts - src_pts, 3)
                    if src_pts is not None and dst_pts is not None
                    else ""
                ),
                "original_url": url_of(video_id, src_pts),
                "centered_url": url_of(video_id, dst_pts),
            }
        )

    rows.sort(key=lambda r: (r["query_id"], int(r["rank"])))
    out = Path(args.out)
    with out.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    linked = sum(1 for r in rows if r["original_url"] and r["centered_url"])
    print(
        json.dumps(
            {
                "moves_in_report": len(moves),
                "trace_rows": len(rows),
                "rows_with_both_timestamps": len(rows) - len(unresolved),
                "rows_with_both_deep_links": linked,
                "unresolved": unresolved[:5],
                "out": str(out).replace("\\", "/"),
            },
            indent=1,
        )
    )
    return 1 if unresolved else 0


if __name__ == "__main__":
    raise SystemExit(main())
