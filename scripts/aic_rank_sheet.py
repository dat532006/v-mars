#!/usr/bin/env python
"""Tile the top ranks of ONE query into a single labelled sheet.

``aic_contact_sheet.py`` answers "when inside this video?" -- it decodes one
video and lays its frames out in time order. This answers the other question,
the one the operator screen asks 24 times a night: **which of these hundred
candidates is it?** The tiles here are BTC keyframes named by a ranked CSV, in
rank order, across whatever videos the engine returned.

Why one sheet instead of a hundred URLs: a reviewer who reads text -- banners,
lower-thirds, station logos, subtitles -- is reading the one channel CLIP/SigLIP
is worst at, and that channel is what ~7/24 queries and 3/3 Q&A hang on
(``docs/Reports/Round1/SoiMat_24Cau_Dem_21_8_2026.md`` §5). A person does that across a
grid of thumbnails at a glance. An assistant working over the CLI does it one
image at a time unless the images arrive pre-tiled, which is what this writes:
20 candidates in one file, each tile captioned with its rank and the
**submittable** ``frame_id``.

Nothing here decides anything and nothing here reaches a submission: it reads a
ranked CSV and some JPEGs, and writes a JPEG plus a JSON index. A keyframe that
is not on this machine becomes a black tile captioned ``MISSING`` and a line in
``missing_images`` -- never a silently shorter sheet, because a sheet that
quietly dropped rank 3 would be read as "rank 3 was not a candidate".

Usage::

    # top 20 of q5, 5 across, from the fused ranking
    py scripts/aic_rank_sheet.py runs/d1/fused.csv --query q5 \
        -o runs/d1/sheets/q5.jpg

    # what the operator's own reviewed order looks like now
    py scripts/aic_rank_sheet.py runs/<export>/reviewed_ranked.csv --query q5 \
        --top 10 --cols 5 -o runs/d1/sheets/q5_reviewed.jpg
"""

from __future__ import annotations

import argparse
import bisect
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.console import ensure_utf8_console  # noqa: E402
from backend.aic.keyframe_map import DEFAULT_MAP_KEYFRAMES_DIR, KeyframeMap  # noqa: E402
from backend.aic.keyframes import keyframe_file, keyframes_root  # noqa: E402

EXIT_OK = 0
EXIT_FAIL = 1
EXIT_BLOCKED = 2

DEFAULT_MEDIA_DIR = Path("data/media-info-aic25-b1/media-info")

#: 360 px keeps a 5-wide sheet near 1800 px -- wide enough that a lower-third
#: survives the downscale, which is the whole point of the sheet.
DEFAULT_TILE_W = 360


def nearest_keyframe(video, frame_id: int) -> tuple[int, float, bool]:
    """``(n, pts_time, exact)`` for the keyframe closest to ``frame_id``.

    ``exact`` is False when the row names a frame BTC never extracted -- a
    decoded pick from the filmstrip. The tile then shows the neighbouring
    keyframe and says so, rather than showing nothing: the reviewer still wants
    to see roughly where that pick landed.
    """
    idxs = [kf.frame_idx for kf in video.keyframes]
    pos = bisect.bisect_left(idxs, frame_id)
    if pos < len(idxs) and idxs[pos] == frame_id:
        kf = video.keyframes[pos]
        return kf.n, kf.pts_time, True
    best: tuple[int, object] | None = None
    for cand in (pos - 1, pos):
        if 0 <= cand < len(idxs):
            distance = abs(idxs[cand] - frame_id)
            if best is None or distance < best[0]:
                best = (distance, video.keyframes[cand])
    if best is None:
        raise KeyError(f"{video.video_id} has no keyframes")
    return best[1].n, best[1].pts_time, False


def load_rows(csv_path: Path, query_id: str | None, top: int) -> list[dict]:
    with csv_path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValueError(f"{csv_path} has no rows")
    ids = sorted({row["query_id"] for row in rows})
    if query_id is None:
        if len(ids) != 1:
            raise ValueError(
                f"{csv_path} holds {len(ids)} queries; pass --query (one of {ids[:5]})"
            )
        query_id = ids[0]
    picked = [row for row in rows if row["query_id"] == query_id]
    if not picked:
        raise ValueError(f"no rows for query {query_id!r} in {csv_path} (have {ids[:10]})")
    picked.sort(key=lambda row: int(row["rank"]))
    return picked[:top]


def media_title(video_id: str, media_dir: Path) -> tuple[str, str]:
    """``(title, watch_url)`` from media-info -- the only words a video carries.

    No channel in this system reads audio, so the reporter naming the place or
    the event out loud is unreachable. The title and the watch URL are the
    nearest written substitute, which is why they ride along in the JSON index.
    """
    path = media_dir / f"{video_id}.json"
    if not path.is_file():
        return "", ""
    try:
        blob = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return "", ""
    return str(blob.get("title", "")), str(blob.get("watch_url", ""))


def seeked_url(watch_url: str, pts_time: float) -> str:
    """The watch URL wound forward to this keyframe's second."""
    if not watch_url:
        return ""
    separator = "&" if "?" in watch_url else "?"
    return f"{watch_url}{separator}t={int(pts_time)}s"


def build_sheet(tiles: list[dict], cols: int, tile_w: int):
    """Grid of keyframes, each captioned ``r03 L21_V024 n087 f19530``."""
    import cv2
    import numpy as np

    images = [tile["_image"] for tile in tiles if tile["_image"] is not None]
    if not images:
        raise ValueError("not one keyframe image was found")
    h0, w0 = images[0].shape[:2]
    tile_h = max(1, int(round(tile_w * h0 / w0)))
    caption_h = 22
    cell_h = tile_h + caption_h
    rows = (len(tiles) + cols - 1) // cols
    sheet = np.zeros((rows * cell_h, cols * tile_w, 3), dtype=np.uint8)

    for i, tile in enumerate(tiles):
        row, col = divmod(i, cols)
        y0, x0 = row * cell_h, col * tile_w
        image = tile["_image"]
        if image is not None:
            small = cv2.resize(image, (tile_w, tile_h), interpolation=cv2.INTER_AREA)
            sheet[y0 : y0 + tile_h, x0 : x0 + tile_w] = small
        approx = "" if tile["exact"] else "~"
        label = (
            f"r{tile['rank']:02d} {tile['video_id']} n{approx}{tile['n']:03d} f{tile['frame_id']}"
        )
        if image is None:
            label += "  MISSING"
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
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("ranked_csv", help="query_id,rank,video_id,frame_id,answer_text")
    ap.add_argument("--query", default=None, help="query_id to draw (default: the only one)")
    ap.add_argument("--top", type=int, default=20, help="how many ranks (default 20)")
    ap.add_argument("--cols", type=int, default=5)
    ap.add_argument("--tile-width", type=int, default=DEFAULT_TILE_W)
    ap.add_argument("--quality", type=int, default=85)
    ap.add_argument("-o", "--out", required=True, help="output .jpg path")
    ap.add_argument("--keyframe-root", default=None, help="default: $AIC_KEYFRAME_DIR")
    ap.add_argument("--map-dir", default=str(DEFAULT_MAP_KEYFRAMES_DIR))
    ap.add_argument("--media-dir", default=str(DEFAULT_MEDIA_DIR))
    ap.add_argument("--json-out", default=None, help="also write the JSON index here")
    return ap


def main(argv: list[str] | None = None) -> int:
    # The JSON index carries Vietnamese media-info titles; on the operator's
    # cp1252 console printing one would crash *after* the sheet was written.
    ensure_utf8_console()
    ap = build_parser()
    args = ap.parse_args(argv)

    try:
        import cv2
    except ImportError:
        print("opencv is required: pip install opencv-python", file=sys.stderr)
        return EXIT_BLOCKED

    root = Path(args.keyframe_root) if args.keyframe_root else None
    try:
        rows = load_rows(Path(args.ranked_csv), args.query, args.top)
        kmap = KeyframeMap.load(args.map_dir)
    except (ValueError, FileNotFoundError, OSError) as exc:
        print(f"{exc}", file=sys.stderr)
        return EXIT_BLOCKED

    media_dir = Path(args.media_dir)
    tiles: list[dict] = []
    missing: list[str] = []
    for row in rows:
        video_id = row["video_id"]
        frame_id = int(row["frame_id"])
        if video_id in kmap:
            n, pts_time, exact = nearest_keyframe(kmap[video_id], frame_id)
        else:
            n, pts_time, exact = 0, 0.0, False
        path = keyframe_file(video_id, n, root) if n else None
        image = cv2.imread(str(path)) if path is not None else None
        if image is None:
            missing.append(f"{video_id}/{n:03d}")
        title, watch_url = media_title(video_id, media_dir)
        tiles.append(
            {
                "rank": int(row["rank"]),
                "video_id": video_id,
                "frame_id": frame_id,
                "n": n,
                "pts_time": round(pts_time, 3),
                "exact": exact,
                "image": image is not None,
                "title": title,
                "youtube_url": seeked_url(watch_url, pts_time),
                "answer_text": row.get("answer_text", ""),
                "_image": image,
            }
        )

    try:
        sheet = build_sheet(tiles, args.cols, args.tile_width)
    except ValueError as exc:
        print(
            f"{exc} -- keyframe root looked at: {keyframes_root(root)}. "
            f"Set $AIC_KEYFRAME_DIR to the drive holding the BTC keyframes.",
            file=sys.stderr,
        )
        return EXIT_BLOCKED

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(out), sheet, [int(cv2.IMWRITE_JPEG_QUALITY), args.quality]):
        print(f"could not write {out}", file=sys.stderr)
        return EXIT_FAIL

    summary = {
        "query_id": rows[0]["query_id"],
        "ranked_csv": str(args.ranked_csv),
        "sheet": str(out),
        "keyframe_root": str(keyframes_root(root)),
        "tiles": len(tiles),
        "cols": args.cols,
        "missing_images": missing,
        "rows": [{k: v for k, v in tile.items() if not k.startswith("_")} for tile in tiles],
    }
    if args.json_out:
        json_out = Path(args.json_out)
        json_out.parent.mkdir(parents=True, exist_ok=True)
        json_out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
