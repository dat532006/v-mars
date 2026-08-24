"""Two-tier identity guard for the OCR handoff, and the duplicate-frame list.

The payload has no defect here; what was missing is a contract. The artifact
carries two keys that are *not* interchangeable::

    OCR source/index key        (video_id, n)          177 321 unique, 0 duplicate
    Candidate/export identity   (video_id, frame_idx)  176 707 unique, 614 duplicated

BTC ships the same ``frame_idx`` twice in a video when two keyframes round to
it. So ``frame_idx`` is the authoritative submission identity but must never be
used as the OCR index key: keyed that way, 614 rows silently overwrite another.

Lane A has to choose an aggregation rule for those 614 before integrating, and
cannot choose one it has never been shown. This writes the list.

``pts_time`` comes from the map, never recomputed -- the map is what the
submission is graded against.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

from backend.aic.keyframe_map import KeyframeMap  # noqa: E402
from backend.aic.official import sha256_file  # noqa: E402
from scripts.aic_eval_common import git_state  # noqa: E402

DEFAULT_OCR_DIR = ROOT / "runs" / "ocr"
DEFAULT_MAP_DIR = ROOT / "data" / "map-keyframes-aic25-b1" / "map-keyframes"

EXIT_OK, EXIT_GATE_RED = 0, 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-dir", default=str(DEFAULT_OCR_DIR), help="where ocr_keyframes.jsonl is")
    ap.add_argument("--map-dir", default=str(DEFAULT_MAP_DIR))
    ap.add_argument("--report-dir", default=None, help="where to write the duplicate list")
    args = ap.parse_args()

    ocr_path = Path(args.out_dir) / "ocr_keyframes.jsonl"
    if not ocr_path.exists():
        raise SystemExit(f"ERROR: no OCR artifact at {ocr_path}")

    by_n: dict[tuple[str, int], int] = {}
    by_frame: dict[tuple[str, int], list[int]] = defaultdict(list)
    dup_index_keys: list[str] = []
    rows = 0
    with ocr_path.open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            rows += 1
            key = (row["video_id"], int(row["n"]))
            if key in by_n:
                dup_index_keys.append(f"{key[0]}#{key[1]}")
            by_n[key] = int(row["frame_idx"])
            by_frame[(row["video_id"], int(row["frame_idx"]))].append(int(row["n"]))

    print(f"rows                       {rows}")
    print(f"unique (video_id,n)        {len(by_n)}")
    print(f"duplicate (video_id,n)     {len(dup_index_keys)}")

    kmap = KeyframeMap.load(Path(args.map_dir))
    mismatches: list[str] = []
    unmapped: list[str] = []
    for (video_id, n), frame_idx in by_n.items():
        video = kmap.videos.get(video_id)
        if video is None:
            unmapped.append(f"{video_id}#{n}: video not in map")
            continue
        mapped = video.frame_idx_for_n(n)
        if mapped is None:
            unmapped.append(f"{video_id}#{n}: ordinal not in map")
        elif mapped != frame_idx:
            mismatches.append(f"{video_id}#{n}: OCR {frame_idx} vs map {mapped}")

    print(f"unique (video_id,frame_idx) {len(by_frame)}")
    dup_groups = {key: sorted(ns) for key, ns in by_frame.items() if len(ns) > 1}
    print(f"duplicate frame groups     {len(dup_groups)}")
    print(f"map mismatches             {len(mismatches)}")
    print(f"unmapped keyframes         {len(unmapped)}")

    report_dir = Path(
        args.report_dir
        or ROOT / "runs" / f"ocr_identity_{datetime.now(timezone.utc):%Y%m%d-%H%M%S}"
    )
    report_dir.mkdir(parents=True, exist_ok=True)
    sizes: dict[int, int] = defaultdict(int)
    groups = []
    for (video_id, frame_idx), ns in sorted(dup_groups.items()):
        sizes[len(ns)] += 1
        video = kmap.videos.get(video_id)
        groups.append(
            {
                "video_id": video_id,
                "frame_idx": frame_idx,
                "n": ns,
                # From the map, never recomputed: the map is what the submission
                # is graded against.
                "pts_time": [
                    video.keyframes[i - 1].pts_time
                    if video and 0 < i <= len(video.keyframes)
                    else None
                    for i in ns
                ],
            }
        )
    commit, dirty = git_state()
    payload = {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "git_commit": commit,
        "git_dirty": dirty,
        "source": ocr_path.as_posix(),
        "source_sha256": sha256_file(ocr_path),
        "contract": {
            "ocr_index_key": "(video_id, n)",
            "export_identity": "(video_id, frame_idx)",
            "frame_idx": "authoritative payload field, never an OCR index key",
            "pts_time": "taken from the map, not recomputed",
        },
        "totals": {
            "rows": rows,
            "unique_video_n": len(by_n),
            "duplicate_video_n": len(dup_index_keys),
            "unique_video_frame_idx": len(by_frame),
            "duplicate_frame_groups": len(dup_groups),
            "group_size_histogram": dict(sorted(sizes.items())),
            "map_mismatches": len(mismatches),
            "unmapped": len(unmapped),
        },
        "groups": groups,
    }
    out = report_dir / "duplicate_frame_groups.json"
    out.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"\nwrote {out}  ({len(groups)} groups, sizes {dict(sorted(sizes.items()))})")

    problems = dup_index_keys or mismatches or unmapped
    if problems:
        print("\nGATE RED")
        for line in (dup_index_keys + mismatches + unmapped)[:10]:
            print(f"  {line}")
        return EXIT_GATE_RED
    print("\nGATE GREEN — index key unique, every OCR row agrees with the map")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
