"""
ASR Pipeline (M04) - Trích xuất transcript từ Video
Sử dụng faster-whisper. Fallback: large-v3 -> medium (khi OOM).
"""

import argparse
import json
import os
import time
import unicodedata
import warnings
from datetime import datetime, timezone

import cv2

try:
    from faster_whisper import WhisperModel
except ImportError:
    warnings.warn("faster-whisper is not installed.")
    WhisperModel = None

def normalize_text(text: str) -> str:
    """Normalize text: Lowercase and Unicode NFC."""
    text = text.lower().strip()
    return unicodedata.normalize('NFC', text)

def remove_accents(text: str) -> str:
    """Remove Vietnamese accents for BM25 text_unaccent."""
    # NFD separates base characters and combining characters
    nfd_text = unicodedata.normalize('NFD', text)
    no_accents = ''.join(c for c in nfd_text if not unicodedata.combining(c))
    # Remove specific vietnamese characters not handled by combining
    no_accents = no_accents.replace('đ', 'd').replace('Đ', 'D')
    return no_accents

def discover_videos(raw_dir: str):
    """Find all mp4 videos in raw_dir recursively."""
    import glob
    return sorted(glob.glob(os.path.join(raw_dir, "**/*.mp4"), recursive=True))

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

def get_video_duration(video_path: str) -> float:
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return 0.0
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    cap.release()
    if fps <= 0:
        return 0.0
    return frame_count / fps

def process_video(video_path: str, video_id: str, model, model_name: str, min_conf: float) -> tuple[list, int]:
    """Run ASR on a single video."""
    print(f"Transcribing {video_id}...")
    
    video_duration = get_video_duration(video_path)
    max_duration = video_duration + 2.0 if video_duration > 0 else 99999.0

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
        import math
        confidence = math.exp(segment.avg_logprob)
        if confidence < min_conf:
            filtered_count += 1
            continue

        start_time = round(segment.start, 2)
        end_time = round(segment.end, 2)

        # Trim ASR to duration
        if end_time > max_duration:
            print(f"Trimming segment from {end_time}s to {max_duration:.2f}s")
            end_time = round(max_duration, 2)
        if start_time >= end_time:
            filtered_count += 1
            continue

        results.append({
            "video_id": video_id,
            "start_time": start_time,
            "end_time": end_time,
            "transcript": text_raw,
            "transcript_normalized": text_normalized,
            "transcript_unaccent": text_unaccent,
            "confidence": round(confidence, 4),
            "asr_model": model_name,
            "language": language_detect
        })
        seg_idx += 1

    return results, filtered_count

def main():
    parser = argparse.ArgumentParser(description="M04 ASR Pipeline")
    parser.add_argument("--raw-dir", default="data/raw/", help="Thư mục chứa video gốc")
    parser.add_argument("--output-dir", default="data/asr/", help="Thư mục lưu JSON kết quả")
    parser.add_argument("--device", default="cpu", choices=["cpu", "cuda"], help="Device chạy mô hình")
    parser.add_argument("--min-confidence", type=float, default=0.2, help="Ngưỡng confidence tối thiểu")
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
            with open(out_file, 'r', encoding='utf-8') as f:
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
            "created_at": datetime.now(timezone.utc).isoformat()
        }

        with open(out_file, "w", encoding="utf-8") as f:
            json.dump(out_data, f, ensure_ascii=False, indent=2)

        total_segments += len(results)
        manifest_records.append({"video_id": video_id, "segments": len(results), "filtered": filtered})

    # Save manifest
    manifest = {
        "model": model_name,
        "total_videos": len(video_paths),
        "total_segments": total_segments,
        "segments_filtered": total_filtered,
        "records": manifest_records,
        "elapsed_time_sec": round(time.time() - start_time, 2),
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    with open(os.path.join(args.output_dir, "asr_run_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(f"Done! Processed {len(video_paths)} videos, found {total_segments} segments.")

if __name__ == "__main__":
    main()
