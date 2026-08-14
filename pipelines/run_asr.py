"""
ASR Pipeline (M04) - Trích xuất transcript từ Video
Sử dụng faster-whisper. Fallback: large-v3 -> medium (khi OOM).
"""

import argparse
import json
import math
import os
import sys
import time
import unicodedata
import warnings
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.console import ensure_utf8_console  # noqa: E402

# See console.ensure_utf8_console's docstring: Windows console streams default
# to a legacy codepage that crashes on Vietnamese text — and this module's own
# --help is Vietnamese, so the crash lands before any work at all.
ensure_utf8_console()

try:
    import cv2
except ImportError:
    warnings.warn("opencv-python is not installed.")
    cv2 = None

try:
    from faster_whisper import WhisperModel
except ImportError:
    warnings.warn("faster-whisper is not installed.")
    WhisperModel = None


def normalize_text(text: str) -> str:
    """Normalize text: Lowercase and Unicode NFC."""
    text = text.lower().strip()
    return unicodedata.normalize("NFC", text)


def remove_accents(text: str) -> str:
    """Remove Vietnamese accents for BM25 text_unaccent."""
    # NFD separates base characters and combining characters
    nfd_text = unicodedata.normalize("NFD", text)
    no_accents = "".join(c for c in nfd_text if not unicodedata.combining(c))
    # Remove specific vietnamese characters not handled by combining
    no_accents = no_accents.replace("đ", "d").replace("Đ", "D")
    return no_accents


def discover_videos(raw_dir: str):
    """Find mp4 videos in raw_dir recursively, dedup theo video_id.

    Chống gốc rễ MM-P1-1: nếu cùng video_id tồn tại cả bản raw lẫn clipped
    (do glob đệ quy nuốt cả hai), ƯU TIÊN bản 'clipped' để ASR không chạy
    trên video gốc dài hơn duration đã cắt.
    """
    import glob

    paths = sorted(glob.glob(os.path.join(raw_dir, "**/*.mp4"), recursive=True))
    by_id: dict[str, str] = {}
    for p in paths:
        vid = os.path.splitext(os.path.basename(p))[0]
        if vid not in by_id or "clipped" in p.replace("\\", "/").lower():
            by_id[vid] = p
    return [by_id[k] for k in sorted(by_id)]


def load_model(device: str = "cpu"):
    """Load faster-whisper model with fallback."""
    if WhisperModel is None:
        raise ImportError("Please install faster-whisper (pip install faster-whisper)")

    print("Loading faster-whisper large-v3...")
    try:
        # Note: If memory is limited, it might throw an error or we can catch it.
        # compute_type "int8" helps a lot with memory.
        model = WhisperModel("large-v3", device=device, compute_type="int8")
        return model, "faster-whisper-large-v3"
    except Exception as e:
        print(f"Failed to load large-v3 ({e}). Fallback to medium...")
        model = WhisperModel("medium", device=device, compute_type="int8")
        return model, "faster-whisper-medium"


def get_video_duration(
    video_path: str, video_id: str = "", metadata_dir: str = "data/metadata"
) -> float:
    """Duration THẬT của video đang transcribe (bound để trim ASR).

    Ưu tiên cv2 trên CHÍNH file (authoritative — ASR transcribe đúng file này).
    Fallback metadata frames JSON nếu cv2 không mở được.
    KHÔNG dùng DB.duration: data audit W4 cho thấy DB sai cho v002/v003/v004/v005.
    """
    if cv2 is not None:
        cap = cv2.VideoCapture(video_path)
        if cap.isOpened():
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
            cap.release()
            if fps > 0 and frame_count > 0:
                return frame_count / fps
        else:
            cap.release()
    if video_id:
        meta = Path(metadata_dir) / f"{video_id}_frames.json"
        if meta.exists():
            try:
                d = float(json.load(open(meta, encoding="utf-8")).get("duration", 0) or 0)
                if d > 0:
                    return d
            except Exception:
                pass
    return 0.0


def clamp_segment(start_time: float, end_time: float, max_duration: float):
    """Trim end_time về max_duration; trả None nếu segment nằm ngoài duration.

    Hàm thuần (không I/O) để unit-test logic trim mà không cần model ASR.
    """
    if end_time > max_duration:
        end_time = round(max_duration, 2)
    if start_time >= end_time:
        return None
    return start_time, end_time


def process_video(
    video_path: str, video_id: str, model, model_name: str, min_conf: float
) -> tuple[list, int]:
    """Run ASR on a single video."""
    print(f"Transcribing {video_id}...")

    video_duration = get_video_duration(video_path, video_id)
    if video_duration <= 0:
        raise RuntimeError(
            f"[{video_id}] Không xác định được duration — TỪ CHỐI bỏ qua trim "
            f"(tránh tái phát MM-P1-1). Kiểm tra codec/path: {video_path}"
        )
    max_duration = video_duration + 2.0

    try:
        segments, info = model.transcribe(video_path, beam_size=5)
        language_detect = info.language
        print(f"Detected language: {language_detect}, Video duration: {video_duration:.2f}s")
    except Exception as e:
        print(f"Error transcribing {video_id}: {e}")
        return [], 0

    results = []
    filtered_count = 0
    seg_idx = 1
    for segment in segments:
        text_raw = segment.text.strip()
        if not text_raw:
            continue

        text_normalized = normalize_text(text_raw)
        text_unaccent = remove_accents(text_normalized)

        # Check confidence
        confidence = math.exp(segment.avg_logprob)
        if confidence < min_conf:
            filtered_count += 1
            continue

        start_time = round(segment.start, 2)
        end_time = round(segment.end, 2)

        # Trim ASR to authoritative duration (đóng MM-P1-1)
        clamped = clamp_segment(start_time, end_time, max_duration)
        if clamped is None:
            filtered_count += 1
            continue
        start_time, end_time = clamped

        results.append(
            {
                "video_id": video_id,
                "start_time": start_time,
                "end_time": end_time,
                "transcript": text_raw,
                "transcript_normalized": text_normalized,
                "transcript_unaccent": text_unaccent,
                "confidence": round(confidence, 4),
                "asr_model": model_name,
                "language": language_detect,
            }
        )
        seg_idx += 1

    return results, filtered_count


def main():
    parser = argparse.ArgumentParser(description="M04 ASR Pipeline")
    parser.add_argument("--raw-dir", default="data/raw/", help="Thư mục chứa video gốc")
    parser.add_argument("--output-dir", default="data/asr/", help="Thư mục lưu JSON kết quả")
    parser.add_argument(
        "--device", default="cpu", choices=["cpu", "cuda"], help="Device chạy mô hình"
    )
    parser.add_argument(
        "--min-confidence", type=float, default=0.2, help="Ngưỡng confidence tối thiểu"
    )
    parser.add_argument("--overwrite", action="store_true", help="Ghi đè file cũ")
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)
    video_paths = discover_videos(args.raw_dir)

    if not video_paths:
        print("No videos found in", args.raw_dir)
        return

    model, model_name = load_model(device=args.device)

    manifest_records = []
    total_segments = 0
    total_filtered = 0
    start_time = time.time()

    for v_path in video_paths:
        video_id = os.path.splitext(os.path.basename(v_path))[0]
        out_file = os.path.join(args.output_dir, f"{video_id}_asr.json")

        if os.path.exists(out_file) and not args.overwrite:
            print(f"Skipping {video_id}, already exists.")
            with open(out_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                total_segments += len(data.get("segments", []))
            continue

        results, filtered = process_video(v_path, video_id, model, model_name, args.min_confidence)
        total_filtered += filtered

        # Lọc các đoạn tự tin quá thấp nếu cần, ở đây giữ tất cả để Index quyết định
        out_data = {
            "video_id": video_id,
            "segments": results,
            "total_segments": len(results),
            "model": model_name,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        with open(out_file, "w", encoding="utf-8") as f:
            json.dump(out_data, f, ensure_ascii=False, indent=2)

        total_segments += len(results)
        manifest_records.append(
            {"video_id": video_id, "segments": len(results), "filtered": filtered}
        )

    # Save manifest (ghi version package đã chạy batch — MM-P2-2)
    try:
        import importlib.metadata as _md

        fw_version = _md.version("faster-whisper")
    except Exception:
        fw_version = "unknown"

    manifest = {
        "model": model_name,
        "faster_whisper_version": fw_version,
        "total_videos": len(video_paths),
        "total_segments": total_segments,
        "segments_filtered": total_filtered,
        "records": manifest_records,
        "elapsed_time_sec": round(time.time() - start_time, 2),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    with open(os.path.join(args.output_dir, "asr_run_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(f"Done! Processed {len(video_paths)} videos, found {total_segments} segments.")


if __name__ == "__main__":
    main()
