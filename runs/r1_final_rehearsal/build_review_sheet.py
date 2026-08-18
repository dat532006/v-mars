"""One file for the operator to review from -- ranking + centering trace joined.

The Round 1 fallback hands the reviewer ``fused_centered.csv``. On its own that
file cannot answer "what did centering change here, and what was it before?",
which is exactly what gate P0-4 forbids. This joins the centered ranking against
``center_trace.csv`` so every row carries its own history, and adds the
timestamp/deep-link the reviewer needs to open the video at that moment.

    py runs/r1_final_rehearsal/build_review_sheet.py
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
    "query_type",
    "rank",
    "video_id",
    "frame_id",
    "pts_time",
    "was_centered",
    "original_frame_id",
    "original_pts_time",
    "delta_seconds",
    "url",
    "original_url",
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ranked", default=str(ROOT / "fused_centered.csv"))
    parser.add_argument("--trace", default=str(ROOT / "center_trace.csv"))
    parser.add_argument("--manifest", default="runs/a1_rehearsal/query_manifest.jsonl")
    parser.add_argument("--out", default=str(ROOT / "review_sheet.csv"))
    args = parser.parse_args()

    types = {}
    for line in (REPO / args.manifest).read_text(encoding="utf-8").splitlines():
        if line.strip():
            entry = json.loads(line)
            types[entry["query_id"]] = entry.get("type", "")

    trace = {}
    with Path(args.trace).open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            trace[(row["query_id"], int(row["rank"]))] = row

    keymap = KeyframeMap.load(Path(DEFAULT_MAP_KEYFRAMES_DIR))
    media = {
        path.stem: json.loads(path.read_text(encoding="utf-8"))
        for path in sorted(Path(DEFAULT_MEDIA_INFO_DIR).glob("*.json"))
    }

    def pts_of(video_id: str, raw_frame: str) -> float | None:
        video = keymap.videos.get(video_id)
        if video is None or "," in raw_frame:
            return None
        try:
            frame_idx = int(raw_frame)
        except ValueError:
            return None
        match = min(video.keyframes, key=lambda kf: abs(kf.frame_idx - frame_idx))
        return round(match.pts_time, 3) if match.frame_idx == frame_idx else None

    rows = []
    with Path(args.ranked).open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            key = (row["query_id"], int(row["rank"]))
            hit = trace.get(key)
            pts = pts_of(row["video_id"], row["frame_id"])
            base = (media.get(row["video_id"]) or {}).get("watch_url", "")
            rows.append(
                {
                    "query_id": row["query_id"],
                    "query_type": types.get(row["query_id"], ""),
                    "rank": row["rank"],
                    "video_id": row["video_id"],
                    "frame_id": row["frame_id"],
                    "pts_time": pts if pts is not None else "",
                    "was_centered": "yes" if hit else "no",
                    "original_frame_id": hit["original_frame_id"] if hit else "",
                    "original_pts_time": hit["original_pts_time"] if hit else "",
                    "delta_seconds": hit["delta_seconds"] if hit else "",
                    "url": f"{base}&t={int(pts)}s" if base and pts is not None else base,
                    "original_url": hit["original_url"] if hit else "",
                }
            )

    out = Path(args.out)
    with out.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    centered = sum(1 for r in rows if r["was_centered"] == "yes")
    print(json.dumps({
        "rows": len(rows),
        "centered_rows_with_history": centered,
        "rows_missing_pts_time": sum(1 for r in rows if r["pts_time"] == ""),
        "out": str(out).replace("\\", "/"),
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
