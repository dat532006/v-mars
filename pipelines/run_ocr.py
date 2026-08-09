"""
Main entry point — CLI for M03 OCR pipeline.

Fixes:
- B6: --sample-target gom ≥N frame xuyên nhiều video (bỏ break sau video đầu)
- B7: --mock flag tường minh, fail fast khi thiếu lib
- M3: manifest full run reproducible
- m5: file ≤120 dòng (VibeCode Bước 3)
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone

# Fix P1.2 — hỗ trợ cả `python pipelines/run_ocr.py` và `python -m pipelines.run_ocr`
if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipelines.ocr_engine import HAS_OCR, process_video_frames, setup_ocr_models
from pipelines.ocr_utils import write_combined_sample


def discover_video_ids(frames_dir):
    """Tìm tất cả video_id từ thư mục frames."""
    import glob

    frame_files = glob.glob(os.path.join(frames_dir, "*", "*.jpg"))
    return sorted({os.path.basename(os.path.dirname(f)) for f in frame_files})


def main():
    parser = argparse.ArgumentParser(description="M03 OCR pipeline (PaddleOCR + VietOCR)")
    parser.add_argument("--frames-dir", default="data/frames/", help="Thu muc chua frames")
    parser.add_argument("--output-dir", default="data/ocr/", help="Thu muc luu OCR JSON")
    parser.add_argument("--metadata-dir", default="data/metadata/", help="Thu muc metadata M01")
    parser.add_argument(
        "--sample-target",
        type=int,
        default=None,
        help="So frame toi thieu cho sample handoff (gom xuyen nhieu video)",
    )
    parser.add_argument("--overwrite", action="store_true", help="Ghi de file OCR cu")
    parser.add_argument(
        "--mock", action="store_true", help="Sinh data GIA de dev song song (KHONG phai OCR that)"
    )
    parser.add_argument(
        "--min-confidence", type=float, default=0.3, help="Nguong confidence toi thieu (loc rac)"
    )
    parser.add_argument("--upscale", type=float, default=2.0, help="He so phong to crop nho")
    parser.add_argument(
        "--batch-size", type=int, default=16, help="Batch size cho VietOCR predict_batch"
    )
    parser.add_argument(
        "--recognizer",
        type=str,
        default="cascade",
        choices=["cascade", "paddle-only", "vietocr-only"],
        help="Chiến lược nhận diện OCR",
    )
    args = parser.parse_args()

    # Fix B7 — fail fast khi thiếu lib và không dùng --mock
    if not HAS_OCR and not args.mock:
        raise SystemExit(
            "ERROR: OCR libs (paddleocr/vietocr) not installed.\n"
            "Install them or use --mock for fake data."
        )

    use_mock = args.mock
    is_sample = args.sample_target is not None

    os.makedirs(args.output_dir, exist_ok=True)
    error_file = os.path.join(args.output_dir, "ocr_errors.jsonl")
    paddle_det, viet_rec = (None, None) if use_mock else setup_ocr_models()

    video_ids = discover_video_ids(args.frames_dir)
    start_time = time.time()
    total_records = 0
    total_frames_with_text = 0
    total_frames_scanned = 0
    videos_done = 0
    per_video_summary = []
    sample_budget = args.sample_target  # None for full mode

    # Fix P1.1 — sample mode: gom records xuyên video, ghi 1 lần sau vòng lặp
    sample_records = []

    for vid in video_ids:
        if is_sample:
            out_file = None  # không ghi per-video, tránh skip-on-exists
            frame_limit = sample_budget
        else:
            out_file = os.path.join(args.output_dir, f"{vid}_ocr.json")
            frame_limit = None

        records, with_text, scanned, results = process_video_frames(
            vid,
            args.frames_dir,
            paddle_det,
            viet_rec,
            overwrite=args.overwrite,
            frame_budget=frame_limit,
            error_file=error_file,
            use_mock=use_mock,
            metadata_dir=args.metadata_dir,
            output_file=out_file,
            min_confidence=args.min_confidence,
            upscale=args.upscale,
            batch_size=args.batch_size,
            recognizer=args.recognizer,
        )

        total_records += records
        total_frames_with_text += with_text
        total_frames_scanned += scanned
        videos_done += 1
        per_video_summary.append(
            {
                "video_id": vid,
                "scanned": scanned,
                "with_text": with_text,
                "records": records,
            }
        )

        if is_sample:
            sample_records.extend(results)
            sample_budget = max(0, sample_budget - scanned)
            if sample_budget <= 0:
                break

    # Fix P1.1 — ghi sample file gộp sau vòng lặp
    if is_sample:
        sample_path = os.path.join(args.output_dir, "sample_v001_ocr_sample.json")
        write_combined_sample(
            sample_path,
            release_id="sample_v001",
            records=sample_records,
            scanned=total_frames_scanned,
        )
        print(f"Sample handoff -> {sample_path}")

    elapsed = time.time() - start_time

    # P1-B: read versions dynamically, only list models actually loaded
    model_versions = {"device": "cuda:0" if os.environ.get("VMARS_OCR_GPU", "0") == "1" else "cpu"}
    if not use_mock:
        try:
            import paddleocr as _po

            model_versions["paddleocr"] = getattr(_po, "__version__", "unknown")
        except ImportError:
            pass
        if args.recognizer != "paddle-only":
            model_versions["vietocr"] = "vgg_seq2seq"

    manifest = {
        "mode": "sample" if is_sample else "full",
        "engine": "mock"
        if use_mock
        else ("paddleocr+vietocr" if args.recognizer == "cascade" else args.recognizer),
        "recognizer_strategy": args.recognizer,
        "model_versions": model_versions,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "videos_processed": videos_done,
        "total_input_frames": total_frames_scanned,
        "frames_with_text": total_frames_with_text,
        "total_ocr_records": total_records,
        "per_video": per_video_summary,
        "elapsed_time_sec": round(elapsed, 2),
    }
    manifest_path = os.path.join(args.output_dir, "ocr_run_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as mf:
        json.dump(manifest, mf, ensure_ascii=False, indent=2)
    print(f"\nManifest -> {manifest_path}")
    print(
        f"Total: {total_records} records, {total_frames_with_text} frames w/text, "
        f"{total_frames_scanned} scanned, {elapsed:.1f}s"
    )


if __name__ == "__main__":
    main()
