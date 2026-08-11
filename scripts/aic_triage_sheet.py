"""Turn a ranked submission CSV into a per-query review sheet for triage.

Bước 3 of the "88 real BTC queries" plan asks a human to decide, per query,
whether the answer video is in the 873-video batch-1 corpus at all. The intended
review surface was the keyframe panel — but ``data/keyframes`` is a ~200 GB BTC
download that is *not* in this checkout (``backend/aic/keyframes.py`` says so in
its own docstring), so there is no picture to look at locally.

What is here: ``map-keyframes`` (authoritative ``pts_time`` per keyframe ordinal)
and ``media-info`` (``watch_url``, ``title``, ``length``). Together they give the
one thing that still works offline-ish — a YouTube link seeked to the exact
second of each candidate keyframe, so the reviewer opens the video *at the
moment the engine is pointing at* instead of scrubbing blind.

The sheet collapses the 100 ranked slots into the top few *videos*, because the
triage question is about the video, not the frame. Rank 1 of a video is what a
reviewer checks first; the slot count is a weak second signal (a video holding 30
of the 100 slots is one the engine is confident about).

Usage::

    py scripts/aic_triage_sheet.py runs/btc_real/fused.csv \\
        --queries data/eval/queries_btc_real_2025.jsonl \\
        --videos 5 -o runs/btc_real/triage_sheet.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.keyframe_map import DEFAULT_MAP_KEYFRAMES_DIR, KeyframeMap  # noqa: E402

DEFAULT_MEDIA_DIR = Path("data/media-info-aic25-b1/media-info")

FIELDNAMES = [
    "query_id",
    "type",
    "video_rank",
    "video_id",
    "best_slot",
    "slots_in_top100",
    "n",
    "pts_time",
    "youtube_url",
    "duration_s",
    "publish_date",
    "title",
    "query_vi",
]


def load_media(media_dir: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for path in sorted(media_dir.glob("*.json")):
        try:
            out[path.stem] = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
    return out


def read_ranked(path: Path) -> dict[str, list[tuple[str, int]]]:
    """``query_id -> [(video_id, frame_id), ...]`` in submitted rank order.

    ``aic_search``/``aic_fuse`` write the reviewable form with a header:
    ``query_id,rank,video_id,frame_id,answer_text``. Rows arrive in rank order
    already; ``rank`` is read back rather than assumed so a re-sorted file still
    produces the right "best slot" per video.
    """
    slots: dict[str, list[tuple[int, str, int]]] = {}
    with open(path, encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"query_id", "rank", "video_id", "frame_id"}
        if not required.issubset(reader.fieldnames or []):
            raise SystemExit(f"[triage_sheet] {path} lacks columns {sorted(required)}")
        for row in reader:
            query_id = (row["query_id"] or "").strip()
            if not query_id:
                continue
            # TRAKE puts every moment of one answer in a single slot, as
            # "f1,f2,f3". The triage question is which *video*, so anchor on the
            # first moment and let the sheet point there.
            first_frame = (row["frame_id"] or "").split(",")[0].strip()
            slots.setdefault(query_id, []).append(
                (int(row["rank"]), (row["video_id"] or "").strip(), int(first_frame))
            )
    return {q: [(v, f) for _r, v, f in sorted(rows)] for q, rows in slots.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description="Ranked CSV -> per-query triage review sheet")
    parser.add_argument("ranked_csv")
    parser.add_argument("--queries", help="JSONL with id/type/query_vi, for context columns")
    parser.add_argument("--map-dir", default=str(DEFAULT_MAP_KEYFRAMES_DIR))
    parser.add_argument("--media-dir", default=str(DEFAULT_MEDIA_DIR))
    parser.add_argument("--videos", type=int, default=5, help="top videos listed per query")
    parser.add_argument("-o", "--output", required=True)
    args = parser.parse_args()

    kmap = KeyframeMap.load(args.map_dir)
    media = load_media(Path(args.media_dir))
    queries: dict[str, dict] = {}
    if args.queries:
        for line in Path(args.queries).read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                queries[row["id"]] = row

    slots = read_ranked(Path(args.ranked_csv))
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    written = 0
    with open(out_path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        writer.writeheader()
        for query_id, ranked in slots.items():
            best: dict[str, tuple[int, int]] = {}
            count: dict[str, int] = {}
            for ix, (video_id, frame_id) in enumerate(ranked, start=1):
                count[video_id] = count.get(video_id, 0) + 1
                if video_id not in best:
                    best[video_id] = (ix, frame_id)
            order = sorted(best.items(), key=lambda kv: kv[1][0])[: args.videos]
            query = queries.get(query_id, {})
            for video_rank, (video_id, (slot, frame_id)) in enumerate(order, start=1):
                info = media.get(video_id, {})
                n = ""
                pts = ""
                url = info.get("watch_url", "")
                video = kmap.get(video_id) if hasattr(kmap, "get") else None
                if video is not None:
                    # frame_id came back from the submission, so find the keyframe
                    # that produced it rather than assuming an ordinal.
                    match = min(video.keyframes, key=lambda kf: abs(kf.frame_idx - frame_id))
                    n = match.n
                    pts = round(match.pts_time, 3)
                    if url:
                        url = f"{url}&t={int(match.pts_time)}s"
                writer.writerow(
                    {
                        "query_id": query_id,
                        "type": query.get("type", ""),
                        "video_rank": video_rank,
                        "video_id": video_id,
                        "best_slot": slot,
                        "slots_in_top100": count[video_id],
                        "n": n,
                        "pts_time": pts,
                        "youtube_url": url,
                        "duration_s": info.get("length", ""),
                        "publish_date": info.get("publish_date", ""),
                        "title": info.get("title", ""),
                        # Trimmed after slicing: a 160-char cut lands mid-word
                        # about as often as not, and the leftover space becomes
                        # trailing whitespace at the end of the CSV line.
                        "query_vi": query.get("query_vi", "")[:160].strip(),
                    }
                )
                written += 1

    print(f"[triage_sheet] wrote {out_path}: {written} rows for {len(slots)} queries")


if __name__ == "__main__":
    main()
