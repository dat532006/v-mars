"""Compile shipped detection JSON into an instance-level detections.jsonl.

    data/objects-aic25-b1/objects/<video_id>/<n>.json
      -> data/aic_corpus/detections.jsonl   {"video_id", "n", "detections": [...]}
      -> data/aic_corpus/detections.meta.json

Unlike ``pipelines/build_aic_objects.py`` this keeps every instance with its
score and box, because counting and spatial-relation verifiers cannot work from
a deduplicated label list.  It writes a *different* artifact and never touches
``objects.jsonl``, which is production retrieval input.

Use ``--videos`` to compile a subset; the full corpus is roughly 177k keyframes
at about 100 detections each, so a subset is the normal way to try this out.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.aic.atomic_io import atomic_write_text  # noqa: E402
from backend.aic.detections import (  # noqa: E402
    DEFAULT_DETECTIONS_INDEX_PATH,
    DEFAULT_RAW_DETECTIONS_DIR,
    DetectionStore,
    write_detections_meta,
)
from backend.aic.objects import DEFAULT_OBJECTS_INDEX_PATH  # noqa: E402


def build(
    objects_dir: Path,
    out_path: Path,
    *,
    videos: tuple[str, ...] | None = None,
) -> dict[str, int]:
    """Compile ``objects_dir`` into ``out_path`` and write its manifest."""
    if out_path.resolve() == DEFAULT_OBJECTS_INDEX_PATH.resolve():
        # objects.jsonl is the retrieval soft-boost index. Overwriting it with a
        # different schema would change production ranking, so refuse rather
        # than trust the caller meant it.
        raise SystemExit(
            f"refusing to overwrite the retrieval object index at {out_path}; "
            "detections are a separate artifact"
        )

    store = DetectionStore.from_raw_dir(objects_dir, videos=videos)
    with atomic_write_text(out_path, newline="\n") as handle:
        for record in store.iter_records():
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    write_detections_meta(out_path)

    return {
        "keyframe_rows_written": len(store),
        "videos_covered": len(store.videos_covered),
        "total_detections": sum(len(record["detections"]) for record in store.iter_records()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compile AIC detection JSON into an instance-level detections.jsonl"
    )
    parser.add_argument("--objects-dir", default=str(DEFAULT_RAW_DETECTIONS_DIR))
    parser.add_argument("--out", default=str(DEFAULT_DETECTIONS_INDEX_PATH))
    parser.add_argument(
        "--videos",
        nargs="*",
        help="build a subset, e.g. --videos L21_V001 L21_V002",
    )
    args = parser.parse_args()

    objects_dir = Path(args.objects_dir)
    out_path = Path(args.out)
    if not objects_dir.is_dir():
        raise SystemExit(
            f"[aic_build_detections] no detection source at {objects_dir}; "
            "download objects-aic25-b1.zip and extract it there"
        )

    started = time.time()
    stats = build(objects_dir, out_path, videos=tuple(args.videos) if args.videos else None)
    elapsed = time.time() - started

    print(f"[aic_build_detections] wrote {out_path}")
    print(
        f"[aic_build_detections] {stats['keyframe_rows_written']} keyframe rows, "
        f"{stats['videos_covered']} videos, "
        f"{stats['total_detections']} detections in {elapsed:.1f}s"
    )
    if not stats["keyframe_rows_written"]:
        print("[aic_build_detections] warning: nothing was written; check --objects-dir")


if __name__ == "__main__":
    main()
