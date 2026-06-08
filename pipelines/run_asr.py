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

def process_video(video_path: str, video_id: str, model, model_name: str) -> list:
    """Run ASR on a single video."""
    print(f"Transcribing {video_id}...")
    try:
        segments, info = model.transcribe(video_path, language="vi", beam_size=5)
    except Exception as e:
        print(f"Error transcribing {video_id}: {e}")
        return []

    # Load frame metadata to map frame_ids and check audio_status
    metadata_path = f"data/metadata/{video_id}_frames.json"
    frame_list = []
    if os.path.exists(metadata_path):
        with open(metadata_path, 'r', encoding='utf-8') as f:
            meta_data = json.load(f)
            # Skip videos without audio
            if not meta_data.get("has_audio", True):
                print(f"Skipping {video_id} - no audio detected in metadata.")
                return []
            frame_list = meta_data.get("frames", [])

    results = []
    seg_idx = 1
    for segment in segments:
        text_raw = segment.text.strip()
        if not text_raw:
            continue

        text_normalized = normalize_text(text_raw)
        text_unaccent = remove_accents(text_normalized)

        # Check confidence (faster-whisper provides avg_logprob and no_speech_prob)
        # We can approximate confidence as exp(avg_logprob)
        import math
        confidence = math.exp(segment.avg_logprob)
        if confidence < 0.2:
            continue

        start_time = round(segment.start, 2)
        end_time = round(segment.end, 2)

        # Map frames that fall within this segment
        mapped_frames = [
            frm["frame_id"] for frm in frame_list
            if start_time <= frm["timestamp"] <= end_time
        ]

        results.append({
            "video_id": video_id,
            "start_time": start_time,
            "end_time": end_time,
            "transcript": text_raw,
            "transcript_normalized": text_normalized,
            "transcript_unaccent": text_unaccent,
            "frame_id": mapped_frames,
            "confidence": round(confidence, 4),
            "asr_model": model_name,
            "language": "vi"
        })
        seg_idx += 1

    return results

def main():
    parser = argparse.ArgumentParser(description="M04 ASR Pipeline")
    parser.add_argument("--raw-dir", default="data/raw/", help="Thư mục chứa video gốc")
    parser.add_argument("--output-dir", default="data/asr/", help="Thư mục lưu JSON kết quả")
    parser.add_argument("--device", default="cpu", choices=["cpu", "cuda"], help="Device chạy mô hình")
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

        results = process_video(v_path, video_id, model, model_name)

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
        manifest_records.append({"video_id": video_id, "segments": len(results)})

    # Save manifest
    manifest = {
        "model": model_name,
        "total_videos": len(video_paths),
        "total_segments": total_segments,
        "records": manifest_records,
        "elapsed_time_sec": round(time.time() - start_time, 2),
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    with open(os.path.join(args.output_dir, "asr_run_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(f"Done! Processed {len(video_paths)} videos, found {total_segments} segments.")

if __name__ == "__main__":
    main()
