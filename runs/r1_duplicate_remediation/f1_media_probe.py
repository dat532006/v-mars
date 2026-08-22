"""Is F1 "this machine has no media", or "the rehearsal did not point at it"?

The final rehearsal recorded F1 as a hard limitation: no keyframe images, no
videos, so 212 of the 586 centring moves could not be told apart because both
YouTube deep links round to the same integer second.

That conclusion was drawn from the repo defaults -- ``data/keyframes`` and
``data/videos``, neither of which exists in this checkout. But neither is where
the archives live on this machine: ``backend/aic/keyframes.keyframes_root`` and
``backend/aic/frames.video_root`` both resolve ``AIC_KEYFRAME_DIR`` /
``AIC_VIDEO_DIR`` per call, and those were never set for the rehearsal.

This probe answers the question with the filesystem, not with prose:

1. where the two roots resolve, with and without the environment set;
2. how many of the 873 videos actually have images / an mp4;
3. for the 212 same-second moves, whether the two frames resolve to two real
   JPEGs whose bytes differ -- which is exactly the claim "a local viewer can
   distinguish them" reduces to something checkable.

    AIC_KEYFRAME_DIR=D:/aic_keyframes/keyframes AIC_VIDEO_DIR=D:/aic_videos/videos/video \\
        py runs/r1_duplicate_remediation/f1_media_probe.py
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent.parent
sys.path.insert(0, str(REPO))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

from backend.aic.frames import VIDEO_DIR_ENV, video_root  # noqa: E402
from backend.aic.keyframes import KEYFRAME_DIR_ENV, keyframe_file, keyframes_root  # noqa: E402

CORPUS = REPO / "data/aic_corpus_so400m_reshot"
TRACE = REPO / "runs/r1_final_rehearsal/center_trace.csv"
OUT = ROOT / "f1_media_probe.json"


def ordinals() -> dict[tuple[str, int], int]:
    """``{(video_id, frame_idx): keyframe ordinal n}``.

    The images are named by BTC's 1-based map-keyframes ordinal, not by frame
    index, so a frame id straight out of the submission cannot address a file
    without this table.
    """
    out: dict[tuple[str, int], int] = {}
    with (CORPUS / "rows.jsonl").open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            out[(row["video_id"], int(row["frame_idx"]))] = int(row["n"])
    return out


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    kf_env = os.environ.get(KEYFRAME_DIR_ENV, "")
    vd_env = os.environ.get(VIDEO_DIR_ENV, "")
    kf_root = keyframes_root()
    vd_root = video_root()

    roots = {
        "AIC_KEYFRAME_DIR": kf_env or None,
        "AIC_VIDEO_DIR": vd_env or None,
        "keyframes_root()": str(kf_root).replace("\\", "/"),
        "keyframes_root_exists": kf_root.exists(),
        "video_root()": str(vd_root).replace("\\", "/"),
        "video_root_exists": vd_root.exists(),
        "repo_default_data_keyframes_exists": (REPO / "data/keyframes").exists(),
        "repo_default_data_videos_exists": (REPO / "data/videos").exists(),
    }
    if kf_root.exists():
        dirs = [p for p in kf_root.iterdir() if p.is_dir()]
        roots["keyframe_video_dirs"] = len(dirs)
    if vd_root.exists():
        roots["video_mp4_files"] = len(list(vd_root.glob("*.mp4")))

    ord_map = ordinals()
    with TRACE.open(encoding="utf-8", newline="") as handle:
        trace = list(csv.DictReader(handle))

    same_second = [r for r in trace if r["original_url"] == r["centered_url"]]

    checked = []
    both_present = distinct_bytes = identical_bytes = unresolvable = 0
    for row in same_second:
        video_id = row["video_id"]
        src, dst = int(row["original_frame_id"]), int(row["centered_frame_id"])
        n_src, n_dst = ord_map.get((video_id, src)), ord_map.get((video_id, dst))
        if n_src is None or n_dst is None:
            unresolvable += 1
            continue
        p_src = keyframe_file(video_id, n_src)
        p_dst = keyframe_file(video_id, n_dst)
        if p_src is None or p_dst is None:
            unresolvable += 1
            continue
        both_present += 1
        h_src, h_dst = sha(p_src), sha(p_dst)
        if h_src == h_dst:
            identical_bytes += 1
        else:
            distinct_bytes += 1
        if len(checked) < 10:
            checked.append(
                {
                    "query_id": row["query_id"],
                    "rank": row["rank"],
                    "video_id": video_id,
                    "original": f"{src} (n={n_src})",
                    "centered": f"{dst} (n={n_dst})",
                    "delta_seconds": row["delta_seconds"],
                    "original_image": str(p_src).replace("\\", "/"),
                    "centered_image": str(p_dst).replace("\\", "/"),
                    "bytes_differ": h_src != h_dst,
                    "original_sha256": h_src[:12],
                    "centered_sha256": h_dst[:12],
                }
            )

    # And the same question for every move, not just the ambiguous ones.
    all_resolvable = 0
    for row in trace:
        video_id = row["video_id"]
        n_src = ord_map.get((video_id, int(row["original_frame_id"])))
        n_dst = ord_map.get((video_id, int(row["centered_frame_id"])))
        if n_src and n_dst and keyframe_file(video_id, n_src) and keyframe_file(video_id, n_dst):
            all_resolvable += 1

    report = {
        "roots": roots,
        "moves_in_trace": len(trace),
        "moves_resolvable_to_two_images": all_resolvable,
        "same_second_deep_links": len(same_second),
        "same_second_both_images_present": both_present,
        "same_second_images_byte_distinct": distinct_bytes,
        "same_second_images_byte_identical": identical_bytes,
        "same_second_unresolvable": unresolvable,
        "samples": checked,
        "verdict": (
            "MEDIA PRESENT -- F1 was a rehearsal configuration gap, not a missing archive"
            if both_present and distinct_bytes == both_present
            else "MEDIA ABSENT OR AMBIGUOUS -- F1 stands"
        ),
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {k: v for k, v in report.items() if k != "samples"}, ensure_ascii=False, indent=1
        )
    )
    print("\nfirst samples:")
    for sample in checked[:4]:
        print(json.dumps(sample, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
