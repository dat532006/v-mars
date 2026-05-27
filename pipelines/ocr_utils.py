"""
OCR utility functions — shared helpers for M03 OCR pipeline.

Fixes:
- B3: frame_id mapping from M01 metadata (canonical key)
- B4+M2: bbox polygon → [x,y,w,h] int, JSON-safe
"""
import json
import os
import re

import numpy as np
from PIL import Image

# Regex parse timestamp từ filename M01: frame_NNNN_XX.XXXs.jpg
TIMESTAMP_RE = re.compile(r"_(\d+(?:\.\d+)?)s\.jpg$")


def load_frame_index(video_id, metadata_dir="data/metadata/"):
    """Map basename(frame_path) -> (frame_id, timestamp) từ metadata M01.

    Returns dict: {"frame_0000_3.871s.jpg": ("video_001_f0000", 3.871), ...}
    Trả {} nếu file metadata không tồn tại.
    """
    meta_path = os.path.join(metadata_dir, f"{video_id}_frames.json")
    if not os.path.exists(meta_path):
        return {}
    with open(meta_path, encoding="utf-8") as f:
        frames = json.load(f).get("frames", [])
    return {
        os.path.basename(fr["frame_path"]): (fr["frame_id"], fr.get("timestamp", 0.0))
        for fr in frames
        if fr.get("frame_path")
    }


def polygon_to_xywh(box, img_w, img_h):
    """PaddleOCR polygon 4 điểm -> [x, y, w, h] int, clip trong ảnh.

    Khớp api_contract.md:111 và schema.sql:55-58.
    """
    pts = np.array(box, dtype=float)
    x_min, y_min = pts.min(axis=0)
    x_max, y_max = pts.max(axis=0)
    x = int(max(0, x_min))
    y = int(max(0, y_min))
    w = int(min(img_w, x_max) - x)
    h = int(min(img_h, y_max) - y)
    return [x, y, w, h]


def parse_timestamp(filename):
    """Trích xuất timestamp (giây) từ tên file frame — dùng làm fallback."""
    match = TIMESTAMP_RE.search(filename)
    return float(match.group(1)) if match else 0.0


def crop_bbox(img, box):
    """Cắt ảnh theo bbox 4 điểm, trả về PIL Image hoặc None nếu lỗi."""
    import cv2

    pts = np.array(box, dtype=int)
    x_min, y_min = np.clip(pts.min(axis=0), 0, [img.shape[1], img.shape[0]])
    x_max, y_max = np.clip(pts.max(axis=0), 0, [img.shape[1], img.shape[0]])

    if x_max <= x_min or y_max <= y_min:
        return None

    cropped = img[y_min:y_max, x_min:x_max]
    if cropped.size == 0:
        return None

    return Image.fromarray(cv2.cvtColor(cropped, cv2.COLOR_BGR2RGB))


def log_error(error_file, video_id, frame_id, error):
    """Ghi lỗi vào file JSONL (append)."""
    if not error_file:
        return
    entry = {"video_id": video_id, "frame_id": frame_id, "error": str(error)}
    with open(error_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
