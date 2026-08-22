"""Re-derive every BTC-real ground-truth timestamp from the source video.

Round 7 (Codex F-GT-002). Until now a GT row's evidence was ``t_source``: a
prose sentence, written by the annotator, saying which file was opened and which
frame was read. Prose cannot be checked. A number that disagrees with it — a
``t`` that is not ``frame_idx / fps``, an fps that is not the file's fps, a frame
index past the end of the video — would sit there looking exactly as convincing.

This tool makes the row checkable. Each KIS row carries a ``t_repro`` block:

    "t_repro": {
      "source":        "D:/AIC_Videos/videos/video/L27_V014.mp4",
      "source_bytes":  167426944,
      "source_sha256": "…",
      "frame_idx":     7340,
      "fps":           25.0,
      "command":       "…the command that produced it…"
    }

and this script re-derives ``t`` from it three ways:

  1. arithmetic   ``t == frame_idx / fps``  (always runs, needs nothing)
  2. identity     the file at ``source`` still hashes to ``source_sha256``
  3. decode       open that file, seek to ``frame_idx``, read it, and compare
                  the decoder's own pts against ``t``

Levels 2 and 3 need the BTC mp4s, which are not in the repo and are not
redistributable. Without them the row is reported ``CONSISTENT_METADATA_ONLY``,
never ``VERIFIED`` — an unavailable check is not a passed check.

Usage::

    # arithmetic only — works in CI, no videos needed
    python scripts/aic_gt_verify.py

    # full: hash the sources and re-decode every frame
    python scripts/aic_gt_verify.py --video-root D:/AIC_Videos/videos/video --decode --hash

    # producer: stamp t_repro from a real decode (writes the GT file)
    python scripts/aic_gt_verify.py --video-root D:/AIC_Videos/videos/video --decode --hash --write-repro

Exit 0 if no row FAILS. Missing videos are a skip, not a failure; a row whose
numbers contradict each other is a failure whether or not the video is here.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

DEFAULT_GT = REPO_ROOT / "data" / "eval" / "gt_timestamps_btc_real.jsonl"
#: ``t`` is stored to 2 decimals, so frame/fps can differ in the third.
T_TOLERANCE_S = 0.011
#: Container pts vs nominal frame/fps drift. One frame at 25 fps is 0.04 s;
#: anything past half a frame means the decode landed somewhere else.
PTS_TOLERANCE_S = 0.021

STATUS_VERIFIED = "VERIFIED_BY_DECODE"
STATUS_META = "CONSISTENT_METADATA_ONLY"
STATUS_FAIL = "FAIL"


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(chunk), b""):
            digest.update(block)
    return digest.hexdigest()


def load_rows(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def write_rows(path: Path, rows: list[dict]) -> None:
    body = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    path.write_text(body, encoding="utf-8", newline="\n")


def _source_path(row: dict, video_root: Path | None) -> Path | None:
    """Where this row's video is *now*, which is not always where it was."""
    repro = row.get("t_repro") or {}
    if video_root is not None:
        candidate = video_root / f"{row['video_id']}.mp4"
        return candidate if candidate.is_file() else None
    recorded = repro.get("source")
    if recorded:
        candidate = Path(recorded)
        return candidate if candidate.is_file() else None
    return None


def _repro_command(row: dict, video_root: Path | None) -> str:
    root = str(video_root) if video_root else "<dir holding the BTC mp4s>"
    return (
        f"python scripts/aic_frame_probe.py probe {row['video_id']} "
        f"--center-frame {row['t_repro']['frame_idx']} --radius 0 --limit 1 "
        f'--video-root "{root}" -o runs/gt_recheck/{row["query_id"]}'
    )


def check_row(
    row: dict,
    *,
    video_root: Path | None,
    do_decode: bool,
    do_hash: bool,
) -> dict:
    qid = row.get("query_id", "?")
    result: dict = {
        "query_id": qid,
        "video_id": row.get("video_id"),
        "t": row.get("t"),
        "problems": [],
        "checks": {},
    }
    repro = row.get("t_repro")
    if not isinstance(repro, dict):
        result["problems"].append("no t_repro block: the timestamp is prose-only")
        result["status"] = STATUS_FAIL
        return result

    frame_idx = repro.get("frame_idx")
    fps = repro.get("fps")
    t = row.get("t")
    for name, value in (("frame_idx", frame_idx), ("fps", fps), ("t", t)):
        if value is None:
            result["problems"].append(f"t_repro is missing {name}")
    if result["problems"]:
        result["status"] = STATUS_FAIL
        return result

    # 1. arithmetic
    nominal = float(frame_idx) / float(fps)
    ok_arith = abs(nominal - float(t)) <= T_TOLERANCE_S
    result["checks"]["t_equals_frame_over_fps"] = ok_arith
    result["nominal_t"] = round(nominal, 4)
    if not ok_arith:
        result["problems"].append(
            f"t={t} but frame_idx/fps={nominal:.4f} — the three numbers do not describe one frame"
        )
    if not repro.get("command"):
        result["problems"].append("t_repro has no reproduction command")

    # 2. identity
    source = _source_path(row, video_root)
    result["source_present"] = source is not None
    if source is None:
        result["checks"]["source_identity"] = None
    else:
        size_ok = repro.get("source_bytes") in (None, source.stat().st_size)
        result["checks"]["source_bytes"] = size_ok
        if not size_ok:
            result["problems"].append(
                f"{source} is {source.stat().st_size} bytes, t_repro recorded "
                f"{repro.get('source_bytes')} — not the file this row was made from"
            )
        if do_hash and repro.get("source_sha256"):
            actual = sha256_file(source)
            hash_ok = actual == repro["source_sha256"]
            result["checks"]["source_sha256"] = hash_ok
            if not hash_ok:
                result["problems"].append(
                    f"{source} hashes {actual[:12]}…, t_repro recorded "
                    f"{repro['source_sha256'][:12]}…"
                )

    # 3. decode
    if do_decode and source is not None:
        from backend.aic.frames import decode_frames

        frames, seek_exact = decode_frames(source, [int(frame_idx)], fps=float(fps))
        if not frames:
            result["problems"].append(f"could not decode frame {frame_idx} from {source}")
            result["checks"]["decoded"] = False
        else:
            frame = frames[0]
            pts_ok = abs(frame.pts_time - float(t)) <= PTS_TOLERANCE_S
            result["checks"]["decoded"] = True
            result["checks"]["pts_matches_t"] = pts_ok
            result["decoded_pts_time"] = frame.pts_time
            result["seek_exact"] = seek_exact
            if frame.image is not None:
                from backend.aic.frames import encode_jpeg

                result["decoded_jpeg_sha256"] = hashlib.sha256(encode_jpeg(frame.image)).hexdigest()
            if not pts_ok:
                result["problems"].append(
                    f"decoder reports pts={frame.pts_time}s for frame {frame_idx}, GT says t={t}"
                )

    if result["problems"]:
        result["status"] = STATUS_FAIL
    elif result["checks"].get("decoded"):
        result["status"] = STATUS_VERIFIED
    else:
        result["status"] = STATUS_META
    return result


def stamp_repro(row: dict, video_root: Path | None, do_hash: bool) -> bool:
    """Fill ``t_repro`` from what the annotator already recorded, plus the file.

    This does not invent a timestamp: ``_frame_idx`` and ``_local_fps`` were
    written when the frame was decoded by hand. It moves them into a block a
    machine can check, and adds the file identity so "the same video" stops
    being an assumption.
    """
    frame_idx = row.get("_frame_idx")
    fps = row.get("_local_fps")
    if frame_idx is None or fps is None or row.get("t") is None:
        return False
    repro = dict(row.get("t_repro") or {})
    repro["frame_idx"] = int(frame_idx)
    repro["fps"] = float(fps)
    source = _source_path(row, video_root)
    if source is not None:
        repro["source"] = source.as_posix()
        repro["source_bytes"] = source.stat().st_size
        if do_hash:
            repro["source_sha256"] = sha256_file(source)
    row["t_repro"] = repro
    row["t_repro"]["command"] = _repro_command(row, video_root)
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--gt", default=str(DEFAULT_GT), help="ground-truth JSONL")
    parser.add_argument("--video-root", default=None, help="directory holding the BTC mp4s")
    parser.add_argument("--decode", action="store_true", help="re-decode each frame")
    parser.add_argument("--hash", action="store_true", help="sha256 the source videos")
    parser.add_argument(
        "--write-repro",
        action="store_true",
        help="producer mode: stamp t_repro into the GT file from the recorded decode",
    )
    parser.add_argument("--out", help="write the full report as JSON here")
    args = parser.parse_args(argv)

    gt_path = Path(args.gt)
    rows = load_rows(gt_path)
    video_root = Path(args.video_root) if args.video_root else None
    kis = [r for r in rows if r.get("type") == "kis"]

    if args.write_repro:
        stamped = sum(1 for row in kis if stamp_repro(row, video_root, args.hash))
        write_rows(gt_path, rows)
        print(f"stamped t_repro on {stamped}/{len(kis)} KIS row(s) -> {gt_path}")

    results = [
        check_row(row, video_root=video_root, do_decode=args.decode, do_hash=args.hash)
        for row in kis
    ]
    for r in results:
        mark = {STATUS_VERIFIED: "OK ", STATUS_META: "META", STATUS_FAIL: "BAD"}[r["status"]]
        print(f"  [{mark}] {r['query_id']:<6} {r['video_id']:<9} t={r['t']} {r['status']}")
        for problem in r["problems"]:
            print(f"        {problem}")

    # TRAKE rows are deliberately t=null (blocker B1/B2); they are counted, not
    # checked, so a reader can see the GT is not all one kind of row.
    trake = [r for r in rows if r.get("type") == "trake"]
    verified = sum(1 for r in results if r["status"] == STATUS_VERIFIED)
    meta = sum(1 for r in results if r["status"] == STATUS_META)
    failed = [r for r in results if r["status"] == STATUS_FAIL]

    print("")
    print(f"KIS rows            : {len(results)}")
    print(f"verified by decode  : {verified}")
    print(f"metadata-only       : {meta} (source video not available here)")
    print(f"failed              : {len(failed)}")
    print(f"TRAKE rows (t=null) : {len(trake)} — no timestamp to verify, see blocker B1/B2")

    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "gt": gt_path.as_posix(),
            "decode": bool(args.decode),
            "hash": bool(args.hash),
            "kis_rows": len(results),
            "verified_by_decode": verified,
            "metadata_only": meta,
            "failed": len(failed),
            "trake_rows_without_timestamps": len(trake),
            "rows": results,
        }
        out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"wrote {out}")

    if failed:
        print(f"FAIL: {len(failed)} row(s) do not re-derive")
        return 1
    print("PASS: every KIS row re-derives from its own metadata")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
