"""
Keyframe Extraction Pipeline (M01)
Usage: python pipelines/extract_frames.py --input data/raw/sample_v001 --manifest data/manifests/sample_manifest.csv ...
"""

import argparse
import subprocess
import json
import csv
import cv2
import traceback
from pathlib import Path
from tqdm import tqdm
from scenedetect import detect, ContentDetector


def parse_args():
    parser = argparse.ArgumentParser(description="Keyframe Extraction Pipeline")
    parser.add_argument("--input", type=str, required=True, help="Directory containing raw videos")
    parser.add_argument("--manifest", type=str, required=True, help="Path to manifest CSV file")
    parser.add_argument("--output-frames", type=str, default="data/frames", help="Output directory for full frames")
    parser.add_argument("--output-thumbs", type=str, default="data/thumbnails", help="Output directory for thumbnails")
    parser.add_argument("--output-audio", type=str, default="data/audio", help="Output directory for audio files")
    parser.add_argument("--output-metadata", type=str, default="data/metadata", help="Output directory for JSON metadata")
    parser.add_argument("--threshold", type=float, default=27.0, help="PySceneDetect ContentDetector threshold")
    parser.add_argument("--min-scene-len", type=int, default=15, help="PySceneDetect min scene length (frames)")
    parser.add_argument("--sample-rate", type=int, default=1, help="Sampling rate (fps) for scenes > 10s")
    return parser.parse_args()


def read_manifest(csv_path: str) -> dict:
    manifest_data = {}
    with open(csv_path, mode='r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if 'video_id' in row:
                manifest_data[row['video_id']] = row
    return manifest_data


def extract_audio(video_path: Path, output_path: Path):
    import os
    ffmpeg_cmd = "ffmpeg.exe" if os.path.exists("ffmpeg.exe") else "ffmpeg"
    cmd = [
        ffmpeg_cmd, "-i", str(video_path),
        "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1",
        str(output_path), "-y"
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def is_duplicate(img1, img2, threshold: float = 0.95) -> bool:
    if img1 is None or img2 is None:
        return False
    # Use OpenCV Correlation Histogram comparison to avoid external dependencies like scikit-image
    # Convert to HSV and compute histogram for Hue and Saturation
    hsv1 = cv2.cvtColor(img1, cv2.COLOR_BGR2HSV)
    hsv2 = cv2.cvtColor(img2, cv2.COLOR_BGR2HSV)
    
    hist1 = cv2.calcHist([hsv1], [0, 1], None, [50, 60], [0, 180, 0, 256])
    hist2 = cv2.calcHist([hsv2], [0, 1], None, [50, 60], [0, 180, 0, 256])
    
    cv2.normalize(hist1, hist1, 0, 1, cv2.NORM_MINMAX)
    cv2.normalize(hist2, hist2, 0, 1, cv2.NORM_MINMAX)
    
    score = cv2.compareHist(hist1, hist2, cv2.HISTCMP_CORREL)
    return score > threshold


def process_video(video_path: Path, manifest_info: dict, args) -> dict | None:
    video_id = manifest_info['video_id']
    metadata_out_path = Path(args.output_metadata) / f"{video_id}_frames.json"
    
    # 1. Resume mechanism
    if metadata_out_path.exists():
        return None  # Already processed
        
    # Create video specific output dirs
    frames_dir = Path(args.output_frames) / video_id
    thumbs_dir = Path(args.output_thumbs) / video_id
    frames_dir.mkdir(parents=True, exist_ok=True)
    thumbs_dir.mkdir(parents=True, exist_ok=True)
    Path(args.output_audio).mkdir(parents=True, exist_ok=True)
    
    # 2. Extract Audio
    audio_out_path = Path(args.output_audio) / f"{video_id}.wav"
    has_audio = manifest_info.get('has_audio', 'true').lower() == 'true'
    if has_audio:
        extract_audio(video_path, audio_out_path)
        
    # 3. Detect Scenes
    scenes = detect(str(video_path), ContentDetector(threshold=args.threshold, min_scene_len=args.min_scene_len))
    
    # 4 & 5. Extract Frames and Deduplicate
    cap = cv2.VideoCapture(str(video_path))
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        fps = 25.0
        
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
        start_frame = scene[0].get_frames() if hasattr(scene[0], 'get_frames') else scene[0]
        end_frame = scene[1].get_frames() if hasattr(scene[1], 'get_frames') else scene[1]
        
        # Handle tuple fallback case
        if isinstance(start_frame, tuple):
            start_frame = start_frame[0]
        if isinstance(end_frame, tuple):
            end_frame = end_frame[0]
            
        scene_len_frames = end_frame - start_frame
        scene_len_sec = scene_len_frames / fps
        
        scenes_info.append({
            "shot_id": f"shot_{j:03d}",
            "start_frame": start_frame,
            "end_frame": end_frame,
            "duration_sec": round(scene_len_sec, 2)
        })
        
        frames_to_extract = []
        middle_frame = start_frame + scene_len_frames // 2
        frames_to_extract.append(middle_frame)
        
        if scene_len_sec > 10:
            # Add 1fps sampling for long scenes
            step = int(fps / args.sample_rate)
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
            frame_resized = cv2.resize(frame, (336, 336))
            
            # Deduplicate
            if last_saved_img is not None and is_duplicate(last_saved_img, frame_resized, threshold=0.95):
                continue
                
            thumb_resized = cv2.resize(frame, (150, 150))
            last_saved_img = frame_resized
            
            timestamp_sec = int(f / fps)
            frame_id = f"{video_id}_f{frame_idx_counter:04d}"
            
            frame_name = f"frame_{frame_idx_counter:04d}_{timestamp_sec}s.jpg"
            thumb_name = f"thumb_{frame_idx_counter:04d}.jpg"
            
            frame_path = frames_dir / frame_name
            thumb_path = thumbs_dir / thumb_name
            
            cv2.imwrite(str(frame_path), frame_resized)
            cv2.imwrite(str(thumb_path), thumb_resized)
            
            extracted_frames_info.append({
                "frame_id": frame_id,
                "timestamp": timestamp_sec,
                "shot_id": f"shot_{j:03d}",
                "frame_path": str(frame_path).replace("\\", "/"),
                "thumbnail_path": str(thumb_path).replace("\\", "/")
            })
            
            frame_idx_counter += 1
            
    cap.release()
    
    # 7. Lưu metadata JSON
    metadata = {
        "video_id": video_id,
        "filename": manifest_info.get("filename", ""),
        "release_id": manifest_info.get("release_id", "sample_v001"),
        "source_url": manifest_info.get("source_url", ""),
        "license": manifest_info.get("license", ""),
        "has_audio": has_audio,
        "duration": float(manifest_info.get("duration", 0) if manifest_info.get("duration") else 0.0),
        "fps": fps,
        "total_frames_extracted": len(extracted_frames_info),
        "scenes": scenes_info,
        "frames": extracted_frames_info
    }
    
    Path(args.output_metadata).mkdir(parents=True, exist_ok=True)
    with open(metadata_out_path, 'w', encoding='utf-8') as f:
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
    
    for video_path in tqdm(video_files, desc="Processing Videos"):
        video_id = video_path.stem
        manifest_info = manifest_data.get(video_id)
        
        if not manifest_info:
            print(f"\nWarning: {video_id} not found in manifest. Using default metadata.")
            manifest_info = {
                "video_id": video_id,
                "filename": video_path.name
            }
            
        try:
            res = process_video(video_path, manifest_info, args)
            if res is not None:
                processed_count += 1
        except Exception as e:
            print(f"\nError processing {video_id}: {str(e)}")
            traceback.print_exc()
            error_count += 1
            
    print(f"\nPipeline completed! Processed: {processed_count}, Errors: {error_count}")


if __name__ == "__main__":
    main()
