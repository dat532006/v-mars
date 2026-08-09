"""Compile BTC's per-keyframe object-detection JSON into one filtered index (A6).

Single-batch, reads (tolerant of missing videos -- objects are optional
Tier-1 data, and extraction may still be in progress):
    data/objects-aic25-b1/objects/<video_id>/<n>.json

Multi-batch (``--manifest``), reads the same CSV as
``pipelines/build_aic_corpus.py`` (``data/manifests/aic_batches.csv``) and
writes every batch's rows into one combined index (A7 fix).

Writes:
    data/aic_corpus/objects.jsonl   {"video_id", "n", "labels": [...]}

Usage:
    py pipelines/build_aic_objects.py
    py pipelines/build_aic_objects.py --objects-dir ... --out ... --min-score 0.3 --top-n 10
    py pipelines/build_aic_objects.py --manifest data/manifests/aic_batches.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path
from typing import IO

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.keyframe_map import DEFAULT_MAP_KEYFRAMES_DIR, KeyframeMap  # noqa: E402
from backend.aic.objects import (  # noqa: E402
    DEFAULT_MIN_SCORE,
    DEFAULT_OBJECTS_DIR,
    DEFAULT_OBJECTS_INDEX_PATH,
    DEFAULT_TOP_N,
    parse_object_labels,
    write_objects_meta,
)


def _write_batch_rows(
    kmap: KeyframeMap,
    objects_dir: Path,
    handle: IO[str],
    min_score: float,
    top_n: int,
) -> dict:
    """Write one batch's rows to an already-open file handle; return its coverage stats.

    Tolerant of a video missing from ``objects_dir`` entirely (extraction may
    still be in progress — see strategy doc §7 Tier 1) and of individual
    malformed files; both are skipped and counted, never raised.
    """
    covered_videos = 0
    total_keyframes_written = 0
    missing_videos: list[str] = []
    corrupt_files = 0
    unknown_ordinals = 0  # a JSON file whose n is not a real keyframe ordinal

    for video in kmap.iter_videos():
        video_dir = objects_dir / video.video_id
        if not video_dir.exists():
            missing_videos.append(video.video_id)
            continue
        covered_videos += 1
        valid_ns = {kf.n for kf in video.keyframes}
        for json_path in sorted(video_dir.glob("*.json")):
            try:
                n = int(json_path.stem)
            except ValueError:
                corrupt_files += 1  # unexpected filename -- count, do not guess
                continue
            if n not in valid_ns:
                # An ordinal with no matching keyframe means the objects export
                # and the keyframe map disagree — a real inconsistency, not just
                # "missing optional data". Count it distinctly (P2-03).
                unknown_ordinals += 1
                continue
            try:
                data = json.loads(json_path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                corrupt_files += 1
                continue
            labels = parse_object_labels(data, min_score, top_n)
            if not labels:
                continue
            handle.write(
                json.dumps(
                    {"video_id": video.video_id, "n": n, "labels": list(labels)},
                    ensure_ascii=False,
                )
                + "\n"
            )
            total_keyframes_written += 1

    return {
        "total_videos": len(kmap),
        "covered_videos": covered_videos,
        "missing_videos": missing_videos,
        "keyframe_rows_written": total_keyframes_written,
        "corrupt_files": corrupt_files,
        "unknown_ordinals": unknown_ordinals,
    }


def build_objects_jsonl(
    kmap: KeyframeMap,
    objects_dir: Path,
    out_path: Path,
    min_score: float = DEFAULT_MIN_SCORE,
    top_n: int = DEFAULT_TOP_N,
) -> dict:
    """Compile one batch's raw per-keyframe object JSON into ``out_path``."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as handle:
        stats = _write_batch_rows(kmap, objects_dir, handle, min_score, top_n)
    write_objects_meta(out_path)
    return stats


def load_manifest(path: Path | str) -> list[dict[str, str]]:
    with Path(path).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def build_objects_jsonl_from_manifest(
    manifest_rows: list[dict[str, str]],
    out_path: Path,
    min_score: float = DEFAULT_MIN_SCORE,
    top_n: int = DEFAULT_TOP_N,
) -> dict:
    """Compile every batch's objects into one combined ``out_path``; aggregate stats."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    total_videos = covered_videos = keyframe_rows_written = 0
    corrupt_files = unknown_ordinals = 0
    missing_videos: list[str] = []

    with out_path.open("w", encoding="utf-8") as handle:
        for row in manifest_rows:
            kmap = KeyframeMap.load(row["map_keyframes_dir"])
            stats = _write_batch_rows(kmap, Path(row["objects_dir"]), handle, min_score, top_n)
            total_videos += stats["total_videos"]
            covered_videos += stats["covered_videos"]
            keyframe_rows_written += stats["keyframe_rows_written"]
            missing_videos.extend(stats["missing_videos"])
            corrupt_files += stats["corrupt_files"]
            unknown_ordinals += stats["unknown_ordinals"]

    write_objects_meta(out_path)
    return {
        "total_videos": total_videos,
        "covered_videos": covered_videos,
        "missing_videos": missing_videos,
        "keyframe_rows_written": keyframe_rows_written,
        "corrupt_files": corrupt_files,
        "unknown_ordinals": unknown_ordinals,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compile AIC object-detection JSON into objects.jsonl"
    )
    parser.add_argument("--objects-dir", default=str(DEFAULT_OBJECTS_DIR))
    parser.add_argument("--map-dir", default=str(DEFAULT_MAP_KEYFRAMES_DIR))
    parser.add_argument("--out", default=str(DEFAULT_OBJECTS_INDEX_PATH))
    parser.add_argument("--min-score", type=float, default=DEFAULT_MIN_SCORE)
    parser.add_argument("--top-n", type=int, default=DEFAULT_TOP_N)
    parser.add_argument(
        "--manifest", help="CSV of batch_id,map_keyframes_dir,objects_dir,... (multi-batch build)"
    )
    args = parser.parse_args()

    t0 = time.time()
    out_path = Path(args.out)
    if args.manifest:
        manifest_rows = load_manifest(args.manifest)
        print(f"[build_aic_objects] {len(manifest_rows)} batch(es) from {args.manifest}")
        stats = build_objects_jsonl_from_manifest(
            manifest_rows, out_path, args.min_score, args.top_n
        )
    else:
        print(f"[build_aic_objects] loading keyframe map from {args.map_dir} ...")
        kmap = KeyframeMap.load(args.map_dir)
        stats = build_objects_jsonl(
            kmap, Path(args.objects_dir), out_path, args.min_score, args.top_n
        )
    dt = time.time() - t0

    coverage = stats["covered_videos"] / stats["total_videos"] if stats["total_videos"] else 0.0
    print(f"[build_aic_objects] wrote {out_path}")
    print(
        f"[build_aic_objects] coverage: {stats['covered_videos']}/{stats['total_videos']} videos "
        f"({coverage:.1%}), {stats['keyframe_rows_written']} keyframe rows"
    )
    missing_videos = stats["missing_videos"]
    if missing_videos:
        preview = ", ".join(missing_videos[:5])
        more = f" (+{len(missing_videos) - 5} more)" if len(missing_videos) > 5 else ""
        print(
            f"[build_aic_objects] missing objects for {len(missing_videos)} videos: {preview}{more}"
        )
    if stats.get("corrupt_files") or stats.get("unknown_ordinals"):
        print(
            f"[build_aic_objects] data issues: {stats.get('corrupt_files', 0)} corrupt file(s), "
            f"{stats.get('unknown_ordinals', 0)} unknown ordinal(s) not in the keyframe map"
        )
    print(f"[build_aic_objects] done in {dt:.1f}s")


if __name__ == "__main__":
    main()
