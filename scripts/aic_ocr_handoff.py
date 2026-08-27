"""AIC OCR handoff runner.

Produces keyframe-level OCR artifacts without modifying backend/submission paths.

Crash-safe resume. The manifest is the transaction log, not a summary: every
entry carries ``bytes_after`` -- the size of ``ocr_keyframes.jsonl`` once that
video's rows are durably on disk. A run that dies mid-video (or mid-write) is
recovered on the next start by truncating the keyframes file back to the last
recorded offset, so the video is redone from a clean edge instead of having its
rows appended a second time. Without this, every restart of the 10-hour job
risked silently duplicating a video inside the artifact lane A indexes -- the
one failure mode the per-video count gate cannot see, because ``expected ==
got`` still holds for both copies.

Ordering is explicit (``--priority-batches``) rather than plain sorted: if the
job has to be cut short, what survives should be the batches holding the
text-bearing questions, not whatever happened to sort first.

Handoff contract: docs/Reports/Round1/21-8-24GB_OCR_Rerank_Density.md section 3.3-3.6.
"""

import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


#: Directories holding the CUDA 11 / cuDNN 8 DLLs paddlepaddle-gpu 2.6.2 loads
#: at runtime, relative to the repo root and to the running interpreter's
#: site-packages. Paddle resolves these through the process PATH, so a shell
#: that happens not to carry them turns every frame into a
#: "cudnn64_8.dll is not configured correctly" error -- a full-length OCR
#: artifact with empty text, at full speed, with every count gate green.
GPU_DLL_GLOBS = (
    ".deps/*/*/bin",
    ".deps/*/bin",
)
GPU_DLL_SITE_DIRS = (
    "nvidia/cublas/bin",
    "nvidia/cuda_nvrtc/bin",
    "nvidia/cuda_runtime/bin",
    "torch/lib",
)
REQUIRED_GPU_DLLS = ("cudnn64_8.dll", "cublasLt64_11.dll", "zlibwapi.dll")


def prepare_gpu_dll_path():
    """Put the CUDA 11 / cuDNN 8 DLL directories on PATH before paddle loads.

    Returns the list of directories added. Set ``VMARS_OCR_DLL_DIRS``
    (os.pathsep-separated) to override the search entirely. Only runs when
    ``VMARS_OCR_GPU=1``; on CPU paddle needs none of this.
    """
    if os.environ.get("VMARS_OCR_GPU", "0") != "1":
        return []

    override = os.environ.get("VMARS_OCR_DLL_DIRS")
    if override:
        dirs = [Path(p) for p in override.split(os.pathsep) if p]
    else:
        dirs = []
        for pattern in GPU_DLL_GLOBS:
            dirs.extend(sorted(p for p in ROOT.glob(pattern) if p.is_dir()))
        site = Path(sys.prefix) / "Lib" / "site-packages"
        dirs.extend(site / rel for rel in GPU_DLL_SITE_DIRS)

    added = []
    for d in dirs:
        if not d.is_dir():
            continue
        os.environ["PATH"] = str(d) + os.pathsep + os.environ.get("PATH", "")
        if hasattr(os, "add_dll_directory"):
            try:
                os.add_dll_directory(str(d))
            except OSError:
                pass
        added.append(str(d))

    missing = [dll for dll in REQUIRED_GPU_DLLS if not any(Path(d, dll).exists() for d in added)]
    if missing:
        raise SystemExit(
            "ERROR: VMARS_OCR_GPU=1 but these DLLs are on no searched directory: "
            + ", ".join(missing)
            + "\nSearched: "
            + (", ".join(added) if added else "(nothing found)")
            + "\nPoint VMARS_OCR_DLL_DIRS at them, or run with VMARS_OCR_GPU=0."
        )

    return added


def discover_video_ids(frames_dir):
    root = Path(frames_dir)
    return sorted(p.name for p in root.iterdir() if p.is_dir() and any(p.glob("*.jpg")))


def order_videos(video_ids, priority_batches):
    """Priority batches first, in the order given; everything else after, sorted.

    ``priority_batches`` is a list of batch prefixes ("L22", "L30"). A video
    belongs to batch ``L22`` when its id starts with ``L22_``.
    """
    if not priority_batches:
        return sorted(video_ids)

    remaining = set(video_ids)
    ordered = []
    for batch in priority_batches:
        picked = sorted(v for v in remaining if v.startswith(batch + "_"))
        ordered.extend(picked)
        remaining.difference_update(picked)
    ordered.extend(sorted(remaining))
    return ordered


def load_map(metadata_dir, video_id):
    path = Path(metadata_dir) / f"{video_id}.csv"
    if not path.exists():
        raise FileNotFoundError(f"Missing BTC map: {path}")

    rows = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            rows.append(
                {
                    "n": int(r["n"]),
                    "frame_idx": int(r["frame_idx"]),
                    "pts_time": float(r["pts_time"]),
                }
            )
    return rows


def _sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _file_size(path):
    return path.stat().st_size if path.exists() else 0


def _git_head():
    try:
        sha = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=30,
        )
        # Tracked modifications only. The question this field answers is "does
        # the recorded commit describe the code that produced this artifact",
        # and untracked files -- scratch probes, other lanes' run directories,
        # the artifact being written right now -- do not bear on it. Counting
        # them pinned git_dirty to true forever, which is the same as recording
        # nothing.
        dirty = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=no"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=30,
        )
    except Exception:
        return None, None
    if sha.returncode != 0:
        return None, None
    return sha.stdout.strip(), bool(dirty.stdout.strip())


def read_manifest(manifest_path):
    """Manifest entries, dropping a torn trailing line (crash mid-append).

    Returns ``(entries, torn)``. A torn line can only ever be the last one:
    every entry is written with a single flush+fsync, so an interrupted write
    cannot corrupt an earlier line -- and if one is corrupt anyway, that is a
    different fault and this stops rather than guessing.
    """
    if not manifest_path.exists():
        return [], False

    entries = []
    torn = False
    with manifest_path.open("r", encoding="utf-8") as f:
        lines = f.read().splitlines()
    for i, line in enumerate(lines):
        line = line.strip()
        if not line:
            continue
        try:
            entries.append(json.loads(line))
        except Exception:
            if i == len(lines) - 1:
                torn = True
            else:
                raise SystemExit(
                    f"ERROR: manifest line {i + 1} is not JSON and is not the last line. "
                    f"Refusing to guess: inspect {manifest_path}"
                ) from None
    return entries, torn


def write_manifest(manifest_path, entries):
    tmp = manifest_path.with_suffix(manifest_path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        for e in entries:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(manifest_path)


def append_manifest(manifest_path, entry):
    with manifest_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def backfill_offsets(keyframes_path, manifest_path, entries):
    """Fill ``bytes_after`` on legacy manifest entries, verifying as it goes.

    The checkpoint handed over from the first 20-video run predates the offset
    log. Rather than trusting it, this rebuilds the offsets by scanning the
    keyframes file: rows must appear grouped by video, in manifest order, with
    each group's row count equal to that video's recorded ``got``. Anything
    else is a real inconsistency and stops the run -- fail-closed, the same
    rule as the per-video counting gate (handoff spec section 3.4).
    """
    if not entries or all("bytes_after" in e for e in entries):
        return entries, False

    if not keyframes_path.exists():
        raise SystemExit(
            f"ERROR: manifest has {len(entries)} entries but {keyframes_path} is missing."
        )

    expected_order = [e["video_id"] for e in entries]
    expected_counts = {e["video_id"]: int(e["got"]) for e in entries}

    offsets = {}
    seen_order = []
    counts = defaultdict(int)
    current = None
    pos = 0
    last_pos = 0

    with keyframes_path.open("rb") as f:
        for raw in f:
            pos += len(raw)
            line = raw.decode("utf-8").strip()
            if not line:
                continue
            vid = json.loads(line)["video_id"]
            if vid != current:
                if vid in offsets:
                    raise SystemExit(
                        f"ERROR: rows for {vid} are not contiguous in {keyframes_path} "
                        "(a duplicated append from an earlier crash). Rebuild the artifact."
                    )
                if current is not None:
                    offsets[current] = last_pos
                current = vid
                seen_order.append(vid)
            counts[vid] += 1
            last_pos = pos
        if current is not None:
            offsets[current] = last_pos

    if seen_order != expected_order:
        raise SystemExit(
            "ERROR: keyframes file video order does not match the manifest.\n"
            f"  manifest: {expected_order[:5]} ... ({len(expected_order)} videos)\n"
            f"  file    : {seen_order[:5]} ... ({len(seen_order)} videos)"
        )
    for vid, got in expected_counts.items():
        if counts[vid] != got:
            raise SystemExit(f"ERROR: {vid} has {counts[vid]} rows on disk, manifest says {got}")

    for e in entries:
        e["bytes_after"] = offsets[e["video_id"]]

    write_manifest(manifest_path, entries)
    return entries, True


def recover_partial_tail(keyframes_path, entries):
    """Truncate rows written after the last committed manifest entry.

    Those rows belong to a video whose manifest line never landed, so the video
    is not in ``done`` and is about to be processed again. Dropping the partial
    tail is what makes that reprocessing safe.
    """
    if not keyframes_path.exists():
        return 0

    committed = entries[-1]["bytes_after"] if entries else 0
    size = _file_size(keyframes_path)
    if size <= committed:
        return 0

    orphan = size - committed
    os.truncate(keyframes_path, committed)
    return orphan


def count_video_errors(error_path, video_id):
    if not error_path.exists():
        return 0

    count = 0
    with error_path.open("r", encoding="utf-8") as f:
        for line in f:
            try:
                obj = json.loads(line)
                if obj.get("video_id") == video_id:
                    count += 1
            except Exception:
                continue
    return count


def make_keyframe_rows(video_id, map_rows, results):
    grouped = defaultdict(list)

    for r in results:
        grouped[int(r["frame_id"])].append(r)

    output = []

    for m in map_rows:
        boxes = grouped.get(m["frame_idx"], [])

        text_parts = []
        confs = []

        for b in boxes:
            text = (b.get("text_corrected") or b.get("text_raw") or "").strip()

            if text:
                text_parts.append(text)

            conf = b.get("confidence")
            if conf is not None:
                try:
                    confs.append(float(conf))
                except Exception:
                    pass

        text = " ".join(text_parts).strip()
        conf = round(sum(confs) / len(confs), 4) if confs else None

        output.append(
            {
                "video_id": video_id,
                "n": m["n"],
                "frame_idx": m["frame_idx"],
                "text": text,
                "conf": conf,
                "n_boxes": len(boxes),
            }
        )

    return output


def _versions():
    out = {"python": sys.version.split()[0]}
    for mod in ("torch", "paddle", "paddleocr", "vietocr", "cv2"):
        try:
            out[mod] = getattr(__import__(mod), "__version__", None)
        except Exception:
            out[mod] = None
    return out


def build_meta(args, entries, videos_available, elapsed_run, with_hashes, paths):
    keyframes_path, manifest_path = paths
    commit, dirty = _git_head()

    meta = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "engine": "paddleocr+vietocr",
        "recognizer_strategy": args.recognizer,
        "device": "cuda:0" if os.environ.get("VMARS_OCR_GPU", "0") == "1" else "cpu",
        "argv": sys.argv,
        "params": {
            "frames_dir": args.frames_dir,
            "metadata_dir": args.metadata_dir,
            "min_confidence": args.min_confidence,
            "upscale": args.upscale,
            "batch_size": args.batch_size,
            "recognizer": args.recognizer,
            "priority_batches": args.priority_batches,
            "gpu_dll_dirs": getattr(args, "gpu_dll_dirs", []),
        },
        "git_commit": commit,
        "git_dirty": dirty,
        "versions": _versions(),
        "schema": {
            "video_id": "str",
            "n": "int, BTC keyframe ordinal",
            "frame_idx": "int, original video frame index",
            "text": "str, concatenated OCR text; empty allowed",
            "conf": "mean confidence across retained OCR boxes; null allowed",
            "n_boxes": "number of retained OCR boxes",
        },
        "manifest_schema": {
            "bytes_after": "size of ocr_keyframes.jsonl once this video's rows are durable",
        },
        "videos_available": videos_available,
        "videos_completed": len(entries),
        "total_expected_keyframes": sum(x["keyframes_expected"] for x in entries),
        "total_got": sum(x["got"] for x in entries),
        "total_nonempty": sum(x.get("nonempty", 0) for x in entries),
        "total_errors": sum(x["errors"] for x in entries),
        "ocr_seconds_all_runs": round(sum(x.get("seconds", 0.0) for x in entries), 2),
        "elapsed_this_run_sec": round(elapsed_run, 2),
        "complete": len(entries) == videos_available,
    }

    if with_hashes:
        meta["sha256"] = {
            keyframes_path.name: _sha256(keyframes_path) if keyframes_path.exists() else None,
            manifest_path.name: _sha256(manifest_path) if manifest_path.exists() else None,
        }

    return meta


def write_meta(meta_path, meta):
    tmp = meta_path.with_suffix(meta_path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(meta_path)


def main():
    ap = argparse.ArgumentParser(
        description="Keyframe-level OCR handoff runner (resumable, fail-closed)."
    )
    ap.add_argument("--frames-dir", default="data/keyframes")
    ap.add_argument(
        "--metadata-dir",
        default="data/map-keyframes-aic25-b1/map-keyframes",
    )
    ap.add_argument("--output-dir", default="runs/ocr")
    ap.add_argument("--max-videos", type=int, default=None)
    ap.add_argument("--min-confidence", type=float, default=0.3)
    ap.add_argument("--upscale", type=float, default=2.0)
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument(
        "--recognizer",
        default="cascade",
        choices=["cascade", "paddle-only", "vietocr-only"],
    )
    ap.add_argument(
        "--priority-batches",
        default="",
        help="comma-separated batch prefixes to run first, e.g. L22,L30,L21,L26 "
        "(so a job cut short still covers the text-bearing questions)",
    )
    ap.add_argument(
        "--max-video-errors",
        type=int,
        default=0,
        help="stop the run when a video logs more frame errors than this "
        "(default 0: the handoff gate is total_errors == 0)",
    )
    ap.add_argument(
        "--finalize-only",
        action="store_true",
        help="recompute ocr_meta.json (including sha256) for an existing output "
        "dir and exit; loads no OCR model",
    )
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()

    args.priority_batches = [b.strip() for b in args.priority_batches.split(",") if b.strip()]

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    keyframes_path = out_dir / "ocr_keyframes.jsonl"
    manifest_path = out_dir / "ocr_manifest.jsonl"
    meta_path = out_dir / "ocr_meta.json"
    error_path = out_dir / "ocr_errors.jsonl"
    paths = (keyframes_path, manifest_path)

    if args.overwrite:
        for p in [keyframes_path, manifest_path, meta_path, error_path]:
            if p.exists():
                p.unlink()

    entries, torn = read_manifest(manifest_path)
    if torn:
        print("WARNING: dropped a torn trailing manifest line (crash mid-append)")
        write_manifest(manifest_path, entries)

    seen = set()
    for e in entries:
        if e["video_id"] in seen:
            raise SystemExit(
                f"ERROR: {e['video_id']} appears twice in {manifest_path}. "
                "The artifact may contain duplicated rows; rebuild it."
            )
        seen.add(e["video_id"])

    bad = [
        e
        for e in entries
        if e["got"] != e["keyframes_expected"] or e["errors"] > args.max_video_errors
    ]
    if bad:
        # A bad video is already in ``done``, so a naive restart would step over
        # it and carry the gap into the handoff -- exactly the "add up the
        # totals and move on" failure the counting gate exists to prevent.
        raise SystemExit(
            "ERROR: the manifest records videos that did not pass the gate:\n"
            + "\n".join(
                f"  {e['video_id']}: expected {e['keyframes_expected']}, "
                f"got {e['got']}, errors {e['errors']}"
                for e in bad[:10]
            )
            + "\nFix them (delete their rows and manifest lines) before resuming."
        )

    entries, migrated = backfill_offsets(keyframes_path, manifest_path, entries)
    if migrated:
        print(f"Backfilled bytes_after for {len(entries)} legacy manifest entries (verified)")

    orphan = recover_partial_tail(keyframes_path, entries)
    if orphan:
        print(f"WARNING: dropped {orphan} orphan bytes from an interrupted video; it is redone")

    video_ids = discover_video_ids(args.frames_dir)

    if args.finalize_only:
        meta = build_meta(args, entries, len(video_ids), 0.0, True, paths)
        write_meta(meta_path, meta)
        print(f"Meta -> {meta_path}")
        print(
            f"Completed={meta['videos_completed']}/{meta['videos_available']} "
            f"expected={meta['total_expected_keyframes']} got={meta['total_got']} "
            f"errors={meta['total_errors']} complete={meta['complete']}"
        )
        return

    dll_dirs = prepare_gpu_dll_path()
    args.gpu_dll_dirs = dll_dirs
    if dll_dirs:
        print(f"GPU DLL path      : {len(dll_dirs)} dirs prepended (cuDNN 8 / CUDA 11)")

    from pipelines.ocr_engine import HAS_OCR, process_video_frames, setup_ocr_models

    if not HAS_OCR:
        raise SystemExit("ERROR: OCR libraries are unavailable.")

    todo = order_videos([v for v in video_ids if v not in seen], args.priority_batches)

    if args.max_videos is not None:
        todo = todo[: args.max_videos]

    # Counted up front, not extrapolated per video: batches differ in length by
    # 2x (L22 averages ~290 keyframes, L26 ~160), so a videos-remaining ETA is
    # off by hours in either direction on the one number the operator uses to
    # decide whether to cut scope. This also surfaces a missing map file now
    # rather than 9 hours in.
    todo_keyframes = sum(len(load_map(args.metadata_dir, v)) for v in todo)

    print(f"Discovered videos : {len(video_ids)}")
    print(f"Already completed : {len(seen)}")
    print(f"This run          : {len(todo)} videos, {todo_keyframes} keyframes")
    if args.priority_batches:
        print(f"Priority batches  : {','.join(args.priority_batches)}")

    paddle_det, viet_rec = setup_ocr_models()

    run_start = time.time()
    processed = 0
    kf_this_run = 0

    for video_id in todo:
        t0 = time.time()

        map_rows = load_map(args.metadata_dir, video_id)
        expected = len(map_rows)

        records, with_text, scanned, results = process_video_frames(
            video_id,
            args.frames_dir,
            paddle_det,
            viet_rec,
            overwrite=True,
            frame_budget=None,
            error_file=str(error_path),
            use_mock=False,
            metadata_dir=args.metadata_dir,
            output_file=None,
            min_confidence=args.min_confidence,
            upscale=args.upscale,
            batch_size=args.batch_size,
            recognizer=args.recognizer,
        )

        handoff_rows = make_keyframe_rows(video_id, map_rows, results)

        with keyframes_path.open("a", encoding="utf-8") as f:
            for row in handoff_rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())

        errors = count_video_errors(error_path, video_id)
        nonempty = sum(1 for r in handoff_rows if r["text"])

        summary = {
            "video_id": video_id,
            "keyframes_expected": expected,
            "got": scanned,
            "nonempty": nonempty,
            "errors": errors,
            "seconds": round(time.time() - t0, 2),
            "bytes_after": _file_size(keyframes_path),
        }

        append_manifest(manifest_path, summary)
        entries.append(summary)

        processed += 1
        kf_this_run += scanned

        elapsed = time.time() - run_start
        rate = kf_this_run / elapsed if elapsed > 0 else 0.0
        left = len(todo) - processed
        eta_h = ((todo_keyframes - kf_this_run) / rate) / 3600 if rate else 0.0

        print(
            f"[{processed}/{len(todo)}] {video_id} "
            f"expected={expected} got={scanned} "
            f"nonempty={nonempty} errors={errors} "
            f"{summary['seconds']:.1f}s | {rate:.2f} kf/s | ETA {eta_h:.1f}h",
            flush=True,
        )

        if expected != scanned:
            raise SystemExit(
                f"ERROR: {video_id} expected {expected} keyframes, got {scanned}. "
                "Stopping per the fail-closed counting gate instead of carrying a gap forward."
            )

        if errors > args.max_video_errors:
            # Frame errors are the fault the count gate cannot see: a video whose
            # every frame is skipped still reports expected == got, and the run
            # would spend hours writing a full-length artifact with empty text.
            raise SystemExit(
                f"ERROR: {video_id} logged {errors} frame errors "
                f"(limit {args.max_video_errors}); see {error_path}. "
                "The handoff gate is total_errors == 0, so this stops here."
            )

        if len(entries) in (20, 200, 600) or not left:
            print(
                f"MILESTONE videos={len(entries)}/{len(video_ids)} "
                f"keyframes={sum(x['got'] for x in entries)} "
                f"errors={sum(x['errors'] for x in entries)} "
                f"rate={rate:.2f} kf/s ETA={eta_h:.1f}h",
                flush=True,
            )

        write_meta(meta_path, build_meta(args, entries, len(video_ids), elapsed, False, paths))

    meta = build_meta(args, entries, len(video_ids), time.time() - run_start, True, paths)
    write_meta(meta_path, meta)

    print()
    print(f"Keyframes -> {keyframes_path}")
    print(f"Manifest  -> {manifest_path}")
    print(f"Meta      -> {meta_path}")
    print(
        f"Completed={meta['videos_completed']}/{meta['videos_available']} "
        f"expected={meta['total_expected_keyframes']} "
        f"got={meta['total_got']} "
        f"errors={meta['total_errors']} "
        f"complete={meta['complete']}"
    )


if __name__ == "__main__":
    main()
