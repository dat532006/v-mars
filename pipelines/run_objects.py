"""
Object Detection Pipeline (M05)
Sử dụng YOLOv8. Output 1 row / instance.
"""

import argparse
import json
import os
import time
import warnings
from datetime import datetime, timezone

try:
    import cv2
    import numpy as np
    from ultralytics import YOLO
except ImportError:
    warnings.warn("opencv-python, numpy, and ultralytics are required.")
    YOLO = None
    cv2 = None
    np = None

COLORS = {
    "red": (0, 0, 255),
    "green": (0, 255, 0),
    "blue": (255, 0, 0),
    "white": (255, 255, 255),
    "black": (0, 0, 0),
    "gray": (128, 128, 128),
    "yellow": (0, 255, 255),
    "cyan": (255, 255, 0),
    "magenta": (255, 0, 255),
    "orange": (0, 165, 255),
    "brown": (42, 42, 165)
}

def get_closest_color(bgr_tuple):
    """Tìm màu cơ bản gần nhất dựa trên khoảng cách Euclidean."""
    if bgr_tuple is None:
        return "unknown"
    min_dist = float('inf')
    closest_name = "unknown"
    for name, c_bgr in COLORS.items():
        # Euclidean distance
        dist = sum((bgr_tuple[i] - c_bgr[i]) ** 2 for i in range(3))
        if dist < min_dist:
            min_dist = dist
            closest_name = name
    return closest_name

def extract_dominant_color(image, bbox):
    """Lấy màu chủ đạo bằng cách lấy pixel trung tâm (cho tốc độ cao)."""
    x, y, w, h = bbox
    cx = int(x + w/2)
    cy = int(y + h/2)
    
    img_h, img_w = image.shape[:2]
    if 0 <= cx < img_w and 0 <= cy < img_h:
        bgr = image[cy, cx]
        return get_closest_color(bgr)
    return "unknown"

def get_position(bbox, img_w):
    """Xác định vị trí theo chiều ngang (left/center/right)."""
    x, y, w, h = bbox
    cx = x + w/2
    if cx < img_w * 0.33:
        return "left"
    elif cx > img_w * 0.67:
        return "right"
    return "center"

def process_video_frames(video_id: str, frames_dir: str, model, min_conf: float):
    """Chạy object detection cho tất cả frames của 1 video."""
    video_frame_dir = os.path.join(frames_dir, video_id)
    if not os.path.isdir(video_frame_dir):
        return []

    import glob
    frame_files = sorted(glob.glob(os.path.join(video_frame_dir, "*.jpg")))
    
    results_list = []
    
    for f_path in frame_files:
        frame_id = os.path.splitext(os.path.basename(f_path))[0]
        # Remove any suffix like _12.5s if it exists but usually frame_id is canonical
        if "_" in frame_id and "s" in frame_id.split("_")[-1]:
             # It's like frame_0001_12.5s. Need video_xxx_fNNNN format?
             # Let's keep it simple or extract frame_id as requested
             pass
             
        # Convert video_001 + frame_0001_12.5s -> video_001_f0001
        # Assumes canonical name is derived. For now just use filename base.
        # Actually in W2, frame_id was usually `video_001_f0001` or we parse it.
        parts = frame_id.split('_')
        # If parts has "frame", "0001", "12.5s", we build canonical:
        try:
            f_num = parts[1] # "0001"
            canonical_frame_id = f"{video_id}_f{f_num}"
        except:
            canonical_frame_id = frame_id # fallback
            
        img = cv2.imread(f_path)
        if img is None:
            continue
            
        img_h, img_w = img.shape[:2]
        img_area = img_w * img_h
        
        # Inference
        preds = model(img, verbose=False)
        for r in preds:
            for box in r.boxes:
                conf = float(box.conf[0])
                if conf < min_conf:
                    continue
                
                cls_id = int(box.cls[0])
                label = model.names[cls_id]
                
                # xywh format
                bx, by, bw, bh = box.xywh[0].tolist()
                bx_topleft = bx - bw/2
                by_topleft = by - bh/2
                
                # area ratio
                box_area = bw * bh
                area_ratio = box_area / img_area
                
                # properties
                bbox = [bx_topleft, by_topleft, bw, bh]
                position = get_position(bbox, img_w)
                color = extract_dominant_color(img, bbox)
                
                results_list.append({
                    "frame_id": canonical_frame_id,
                    "video_id": video_id,
                    "label": label,
                    "bbox_x": round(bx_topleft, 2),
                    "bbox_y": round(by_topleft, 2),
                    "bbox_w": round(bw, 2),
                    "bbox_h": round(bh, 2),
                    "confidence": round(conf, 4),
                    "color_primary": color,
                    "area_ratio": round(area_ratio, 4),
                    "position": position,
                    "detector": "yolov8m"
                })
                
    return results_list

def main():
    parser = argparse.ArgumentParser(description="M05 Object Detection Pipeline")
    parser.add_argument("--frames-dir", default="data/frames/", help="Thư mục chứa frames")
    parser.add_argument("--output-dir", default="data/objects/", help="Thư mục lưu JSON kết quả")
    parser.add_argument("--model", default="yolov8m.pt", help="YOLOv8 model file")
    parser.add_argument("--min-confidence", type=float, default=0.5, help="Ngưỡng confidence tối thiểu")
    parser.add_argument("--overwrite", action="store_true", help="Ghi đè file cũ")
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)
    
    if YOLO is None:
        raise ImportError("ultralytics is not installed.")
        
    print(f"Loading {args.model}...")
    model = YOLO(args.model)
    
    # Lấy danh sách video từ thư mục frames
    import glob
    video_dirs = sorted(glob.glob(os.path.join(args.frames_dir, "*")))
    video_ids = [os.path.basename(d) for d in video_dirs if os.path.isdir(d)]
    
    if not video_ids:
        print("No frame directories found in", args.frames_dir)
        return

    start_time = time.time()
    total_objects = 0
    manifest_records = []
    
    for vid in video_ids:
        out_file = os.path.join(args.output_dir, f"{vid}_objects.json")
        
        if os.path.exists(out_file) and not args.overwrite:
            print(f"Skipping {vid}, already exists.")
            with open(out_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                total_objects += data.get("total_objects", 0)
            continue
            
        print(f"Processing video {vid}...")
        objects = process_video_frames(vid, args.frames_dir, model, args.min_confidence)
        
        out_data = {
            "video_id": vid,
            "objects": objects,
            "total_objects": len(objects),
            "detector": "yolov8m",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        with open(out_file, "w", encoding="utf-8") as f:
            json.dump(out_data, f, ensure_ascii=False, indent=2)
            
        total_objects += len(objects)
        manifest_records.append({"video_id": vid, "objects": len(objects)})
        
    # Save manifest
    manifest = {
        "model": "yolov8m",
        "total_videos": len(video_ids),
        "total_objects": total_objects,
        "records": manifest_records,
        "elapsed_time_sec": round(time.time() - start_time, 2),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    with open(os.path.join(args.output_dir, "objects_run_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        
    print(f"Done! Processed {len(video_ids)} videos, found {total_objects} objects.")

if __name__ == "__main__":
    main()
