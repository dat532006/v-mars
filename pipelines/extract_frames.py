"""
Keyframe Extraction Pipeline (M01)
Usage: python pipelines/extract_frames.py --input data/raw/sample_v001 --manifest data/manifests/sample_manifest.csv ...
"""

import argparse
import csv
import datetime
import json
import shutil
import subprocess
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.console import ensure_utf8_console  # noqa: E402

# See console.ensure_utf8_console's docstring: Windows console streams default
# to a legacy codepage that crashes on Vietnamese text — and this module's own
# --help is Vietnamese, so the crash lands before any work at all.
ensure_utf8_console()

import cv2  # noqa: E402
from scenedetect import ContentDetector, detect  # noqa: E402
from tqdm import tqdm  # noqa: E402


def parse_args():
    parser = argparse.ArgumentParser(description="Keyframe Extraction Pipeline")
    parser.add_argument("--input", type=str, required=True, help="Directory containing raw videos")
    parser.add_argument("--manifest", type=str, required=True, help="Path to manifest CSV file")
    parser.add_argument(
        "--output-frames", type=str, default="data/frames", help="Output directory for full frames"
    )
    parser.add_argument(
        "--output-thumbs",
        type=str,
        default="data/thumbnails",
        help="Output directory for thumbnails",
    )
    parser.add_argument(
        "--output-audio", type=str, default="data/audio", help="Output directory for audio files"
    )
    parser.add_argument(
        "--output-metadata",
        type=str,
        default="data/metadata",
        help="Output directory for JSON metadata",
    )
    parser.add_argument(
        "--threshold", type=float, default=27.0, help="PySceneDetect ContentDetector threshold"
    )
    parser.add_argument(
        "--min-scene-len", type=int, default=15, help="PySceneDetect min scene length (frames)"
    )
    parser.add_argument(
        "--sample-rate", type=int, default=1, help="Sampling rate (fps) for scenes > 10s"
    )
    parser.add_argument("--force", action="store_true", help="Re-process even if metadata exists")
    parser.add_argument(
        "--dense-motion", action="store_true", help="Enable dense sampling in high motion scenes"
    )
    parser.add_argument("--dense-fps", type=int, default=3, help="FPS for dense sampling mode")
    parser.add_argument(
        "--output-frames-dense",
        type=str,
        default="data/frames_dense",
        help="Separate output dir for dense frames (versioned, không lẫn v001)",
    )
    parser.add_argument(
        "--output-thumbs-dense",
        type=str,
        default="data/thumbnails_dense",
        help="Separate output dir for dense thumbnails",
    )
    parser.add_argument(
        "--motion-threshold",
        type=float,
        default=8.0,
        help="Ngưỡng mean abs frame-diff coi là shot chuyển động cao (dense)",
    )
    parser.add_argument(
        "--max-frames",
        type=int,
        default=0,
        help="Storage guard: chặn nếu ước lượng dense > max-frames (0 = tắt)",
    )
    args = parser.parse_args()
    if args.sample_rate <= 0:
        parser.error("--sample-rate must be > 0")
    if args.dense_fps <= 0:
        parser.error("--dense-fps must be > 0")
    return args


def read_manifest(csv_path: str) -> dict:
    manifest_data = {}
    with open(csv_path, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if "video_id" in row:
                manifest_data[row["video_id"]] = row
    return manifest_data


def extract_audio(video_path: Path, output_path: Path) -> bool:
    """Extract audio track from video to 16kHz mono WAV.

    Returns True if extraction succeeded, False otherwise.
    """
    import os

    ffmpeg_cmd = "ffmpeg.exe" if os.path.exists("ffmpeg.exe") else "ffmpeg"
    cmd = [
        ffmpeg_cmd,
        "-i",
        str(video_path),
        "-vn",
        "-acodec",
        "pcm_s16le",
        "-ar",
        "16000",
        "-ac",
        "1",
        str(output_path),
        "-y",
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
    except FileNotFoundError:
        # ffmpeg không có trên PATH -> fail-soft, không crash cả video (C3)
        print("  [WARN] ffmpeg not found on PATH; bỏ qua audio extraction.")
        return False
    if result.returncode != 0:
        print(f"  [WARN] ffmpeg failed (code {result.returncode}): {result.stderr[:200]}")
        return False
    if not output_path.exists() or output_path.stat().st_size == 0:
        print(f"  [WARN] Audio output missing or empty: {output_path}")
        return False
    return True


def compute_ssim_gray(img1, img2) -> float:
    """Compute SSIM between two BGR images using pure OpenCV."""
    g1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY).astype("float64")
    g2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY).astype("float64")

    C1 = (0.01 * 255) ** 2
    C2 = (0.03 * 255) ** 2

    mu1 = cv2.GaussianBlur(g1, (11, 11), 1.5)
    mu2 = cv2.GaussianBlur(g2, (11, 11), 1.5)

    sigma1_sq = cv2.GaussianBlur(g1**2, (11, 11), 1.5) - mu1**2
    sigma2_sq = cv2.GaussianBlur(g2**2, (11, 11), 1.5) - mu2**2
    sigma12 = cv2.GaussianBlur(g1 * g2, (11, 11), 1.5) - mu1 * mu2

    numerator = (2 * mu1 * mu2 + C1) * (2 * sigma12 + C2)
    denominator = (mu1**2 + mu2**2 + C1) * (sigma1_sq + sigma2_sq + C2)

    ssim_map = numerator / denominator
    return float(ssim_map.mean())


def is_duplicate(img1, img2, threshold: float = 0.95) -> bool:
    """Check if two frames are near-duplicates using SSIM."""
    if img1 is None or img2 is None:
        return False
    return compute_ssim_gray(img1, img2) > threshold


def shot_motion_score(cap, start_frame: int, end_frame: int, sample_every: int = 5) -> float:
    """Điểm chuyển động của shot = mean abs frame-diff (grayscale, downscaled).

    Dùng để chỉ dense-sample ở shot CHUYỂN ĐỘNG CAO (T0.3), bỏ shot tĩnh.
    """
    prev = None
    diffs = []
    for f in range(start_frame, end_frame, max(1, sample_every)):
        cap.set(cv2.CAP_PROP_POS_FRAMES, f)
        ok, fr = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(cv2.resize(fr, (160, 90)), cv2.COLOR_BGR2GRAY)
        if prev is not None:
            diffs.append(float(cv2.absdiff(g, prev).mean()))
        prev = g
    return sum(diffs) / len(diffs) if diffs else 0.0


def process_video(video_path: Path, manifest_info: dict, args) -> dict | None:
    video_id = manifest_info["video_id"]
    if args.dense_motion:
        metadata_out_path = Path(args.output_metadata) / f"{video_id}_frames_dense.json"
    else:
        metadata_out_path = Path(args.output_metadata) / f"{video_id}_frames.json"

    # 1. Resume mechanism — validate existing outputs before skipping
    if not args.force and metadata_out_path.exists():
        try:
            with open(metadata_out_path, "r", encoding="utf-8") as mf:
                existing = json.load(mf)

            frames = existing.get("frames", [])
            if not frames or existing.get("total_frames_extracted", 0) == 0:
                raise ValueError("Metadata contains no frames")

            for fr in frames:
                if not Path(fr["frame_path"]).exists():
                    raise FileNotFoundError(f"Missing frame: {fr['frame_path']}")
                if not Path(fr["thumbnail_path"]).exists():
                    raise FileNotFoundError(f"Missing thumbnail: {fr['thumbnail_path']}")

            if existing.get("has_audio"):
                audio_path = Path(args.output_audio) / f"{video_id}.wav"
                if not audio_path.exists() or audio_path.stat().st_size == 0:
                    raise FileNotFoundError(f"Missing or empty audio file: {audio_path}")

            return None  # Valid, skip
        except (json.JSONDecodeError, KeyError, ValueError, FileNotFoundError) as e:
            print(f"  [WARN] Corrupt/incomplete output for {video_id}, re-processing: {e}")

    # Create video specific output dirs.
    # Dense → thư mục RIÊNG (data/frames_dense), tuyệt đối không lẫn/đè v001.
    if args.dense_motion:
        frames_dir = Path(args.output_frames_dense) / video_id
        thumbs_dir = Path(args.output_thumbs_dense) / video_id
    else:
        frames_dir = Path(args.output_frames) / video_id
        thumbs_dir = Path(args.output_thumbs) / video_id

    # Clean up stale files (an toàn: frames_dir/thumbs_dir đã trỏ đúng theo mode,
    # dense dir tách biệt nên không bao giờ rmtree v001).
    if frames_dir.exists():
        shutil.rmtree(frames_dir)
    if thumbs_dir.exists():
        shutil.rmtree(thumbs_dir)

    frames_dir.mkdir(parents=True, exist_ok=True)
    thumbs_dir.mkdir(parents=True, exist_ok=True)
    Path(args.output_audio).mkdir(parents=True, exist_ok=True)

    # 2. Extract Audio (only if not dense motion)
    audio_out_path = Path(args.output_audio) / f"{video_id}.wav"
    has_audio = manifest_info.get("has_audio", "true").lower() == "true"
    audio_status = "no_audio"
    if has_audio and not args.dense_motion:
        success = extract_audio(video_path, audio_out_path)
        audio_status = "ok" if success else "failed"

    # 3. Detect Scenes
    scenes = detect(
        str(video_path), ContentDetector(threshold=args.threshold, min_scene_len=args.min_scene_len)
    )

    # 4 & 5. Extract Frames and Deduplicate
    cap = cv2.VideoCapture(str(video_path))
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        fps = 25.0

    # Storage guard (dense): ước lượng frame & chặn nếu vượt --max-frames (risk "Cao")
    if args.dense_motion and args.max_frames > 0:
        total_sec = cap.get(cv2.CAP_PROP_FRAME_COUNT) / fps if fps > 0 else 0
        est_frames = int(total_sec * args.dense_fps)
        print(f"  [DENSE] {video_id}: ~{est_frames} frame @ {args.dense_fps}fps ({total_sec:.0f}s)")
        if est_frames > args.max_frames:
            cap.release()
            raise SystemExit(
                f"[DENSE] {video_id} ước lượng {est_frames} frame > --max-frames="
                f"{args.max_frames}; dừng để tránh phình storage."
            )

    extracted_frames_info = []
    scenes_info = []

    frame_idx_counter = 0
    last_saved_img = None

    # If no scenes detected (e.g., short or static video), treat whole video as one scene
    if not scenes:
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if total_frames > 0:
            scenes = [((0,), (total_frames,))]  # Dummy scene tuple format for fallback

    for j, scene in enumerate(scenes):
        start_frame = scene[0].get_frames() if hasattr(scene[0], "get_frames") else scene[0]
        end_frame = scene[1].get_frames() if hasattr(scene[1], "get_frames") else scene[1]

        # Handle tuple fallback case
        if isinstance(start_frame, tuple):
            start_frame = start_frame[0]
        if isinstance(end_frame, tuple):
            end_frame = end_frame[0]

        scene_len_frames = end_frame - start_frame
        scene_len_sec = scene_len_frames / fps

        scenes_info.append(
            {
                "shot_id": f"shot_{j:03d}",
                "start_frame": start_frame,
                "end_frame": end_frame,
                "duration_sec": round(scene_len_sec, 2),
            }
        )

        frames_to_extract = []
        middle_frame = start_frame + scene_len_frames // 2

        # Dense mode: chỉ sample dày ở shot CHUYỂN ĐỘNG CAO (motion >= ngưỡng),
        # shot tĩnh giữ keyframe đơn — đúng T0.3 "ở shot chuyển động cao".
        if args.dense_motion:
            score = shot_motion_score(cap, start_frame, end_frame)
            if score >= args.motion_threshold:
                step = max(1, int(round(fps / args.dense_fps)))
                frames_to_extract.extend(range(start_frame, end_frame, step))
            else:
                frames_to_extract.append(middle_frame)
        else:
            frames_to_extract.append(middle_frame)
            if scene_len_sec > 10:
                # Add 1fps sampling for long scenes
                step = max(1, int(round(fps / args.sample_rate)))
                for f in range(start_frame, end_frame, step):
                    if abs(f - middle_frame) > fps:  # avoid extracting near middle frame again
                        frames_to_extract.append(f)

        frames_to_extract.sort()

        for f in frames_to_extract:
            cap.set(cv2.CAP_PROP_POS_FRAMES, f)
            ret, frame = cap.read()
            if not ret:
                continue

            # Resize full and thumb for SSIM & saving
            frame_resized_ssim = cv2.resize(frame, (336, 336))

            # Deduplicate (BỎ QUA ở dense mode để giữ đủ frame N fps, deterministic)
            if (
                (not args.dense_motion)
                and last_saved_img is not None
                and is_duplicate(last_saved_img, frame_resized_ssim, threshold=0.95)
            ):
                continue

            thumb_resized = cv2.resize(frame, (150, 150))
            last_saved_img = frame_resized_ssim

            timestamp_sec = round(f / fps, 3)

            if args.dense_motion:
                frame_id = f"{video_id}_f{frame_idx_counter:04d}_dense"
                frame_name = f"frame_{frame_idx_counter:04d}_{timestamp_sec:.3f}s_dense.jpg"
                thumb_name = f"thumb_{frame_idx_counter:04d}_dense.jpg"
            else:
                frame_id = f"{video_id}_f{frame_idx_counter:04d}"
                frame_name = f"frame_{frame_idx_counter:04d}_{timestamp_sec:.3f}s.jpg"
                thumb_name = f"thumb_{frame_idx_counter:04d}.jpg"

            frame_path = frames_dir / frame_name
            thumb_path = thumbs_dir / thumb_name

            cv2.imwrite(str(frame_path), frame)  # lưu ảnh gốc (full resolution)
            cv2.imwrite(str(thumb_path), thumb_resized)

            extracted_frames_info.append(
                {
                    "frame_id": frame_id,
                    "timestamp": timestamp_sec,
                    "shot_id": f"shot_{j:03d}",
                    "frame_path": str(frame_path).replace("\\", "/"),
                    "thumbnail_path": str(thumb_path).replace("\\", "/"),
                }
            )

            frame_idx_counter += 1

    cap.release()

    # 7. Lưu metadata JSON
    metadata = {
        "video_id": video_id,
        "filename": manifest_info.get("filename", ""),
        "release_id": (
            f"{manifest_info.get('release_id', 'sample_v001')}_dense"
            if args.dense_motion
            else manifest_info.get("release_id", "sample_v001")
        ),
        "source_url": manifest_info.get("source_url", ""),
        "license": manifest_info.get("license", ""),
        "has_audio": has_audio,
        "audio_status": audio_status,
        "duration": float(
            manifest_info.get("duration", 0) if manifest_info.get("duration") else 0.0
        ),
        "fps": fps,
        "total_frames_extracted": len(extracted_frames_info),
        "scenes": scenes_info,
        "frames": extracted_frames_info,
    }

    Path(args.output_metadata).mkdir(parents=True, exist_ok=True)
    with open(metadata_out_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)

    return metadata


def main():
    args = parse_args()

    # Read manifest
    manifest_data = read_manifest(args.manifest)

    input_dir = Path(args.input)
    if not input_dir.exists():
        print(f"Error: Input directory {input_dir} does not exist.")
        return

    video_files = list(input_dir.glob("*.mp4"))
    if not video_files:
        print(f"No .mp4 videos found in {input_dir}.")
        return

    print(f"Found {len(video_files)} videos. Starting extraction pipeline...")

    processed_count = 0
    error_count = 0
    error_log_path = Path(args.output_metadata)
    error_log_path.mkdir(parents=True, exist_ok=True)
    error_log_path = error_log_path / "extraction_errors.jsonl"

    for video_path in tqdm(video_files, desc="Processing Videos"):
        video_id = video_path.stem
        manifest_info = manifest_data.get(video_id)

        if not manifest_info:
            print(f"\nWarning: {video_id} not found in manifest. Using default metadata.")
            manifest_info = {"video_id": video_id, "filename": video_path.name}

        try:
            res = process_video(video_path, manifest_info, args)
            if res is not None:
                processed_count += 1
        except Exception as e:
            error_entry = {
                "timestamp": datetime.datetime.now().isoformat(),
                "video_id": video_id,
                "video_path": str(video_path),
                "error": str(e),
                "traceback": traceback.format_exc(),
            }
            with open(error_log_path, "a", encoding="utf-8") as ef:
                ef.write(json.dumps(error_entry, ensure_ascii=False) + "\n")
            print(f"\nError processing {video_id}: {str(e)}")
            traceback.print_exc()
            error_count += 1

    print(f"\nPipeline completed! Processed: {processed_count}, Errors: {error_count}")


if __name__ == "__main__":
    main()
