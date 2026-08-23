"""
OCR utility functions — shared helpers for M03 OCR pipeline.

Fixes:
- B3: frame_id mapping from M01 metadata (canonical key)
- B4+M2: bbox polygon → [x,y,w,h] int, JSON-safe
- m.1: write_ocr_output / write_combined_sample helpers (tách từ ocr_engine)
- m.2: lazy import numpy/PIL (--mock không đòi lib nặng)
"""

import csv
import json
import os
import re

TIMESTAMP_RE = re.compile(r"_(\d+(?:\.\d+)?)s\.jpg$")

# Mock keywords cho --mock mode
MOCK_KEYWORDS = [
    "UBND phuong",
    "uy ban nhan dan",
    "Pho bo Nam Dinh",
    "Da Nang",
    "xe may do",
    "VinFast VF8",
    "Bien hieu cua hang",
    "Tin tuc thoi su VTV",
    "Quan pho",
    "Duong Nguyen Trai",
]


def _iou(a, b):
    """Compute IoU between two [x, y, w, h] bounding boxes."""
    ax2, ay2 = a[0] + a[2], a[1] + a[3]
    bx2, by2 = b[0] + b[2], b[1] + b[3]
    ix = max(0, min(ax2, bx2) - max(a[0], b[0]))
    iy = max(0, min(ay2, by2) - max(a[1], b[1]))
    inter = ix * iy
    union = a[2] * a[3] + b[2] * b[3] - inter
    return inter / union if union else 0.0


def has_vietnamese_diacritic(text):
    """Kiem tra xem text co the la tieng Viet co dau khong."""
    if not text:
        return False
    vi_chars = set(
        "áàảãạâấầẩẫậăắằẳẵặéèẻẽẹêếềểễệíìỉĩịóòỏõọôốồổỗộơớờởỡợúùủũụưứừửữựýỳỷỹỵđ"
        "ÁÀẢÃẠÂẤẦẨẪẬĂẮẰẲẴẶÉÈẺẼẸÊẾỀỂỄỆÍÌỈĨỊÓÒỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÚÙỦŨỤƯỨỪỬỮỰÝỲỶỸỴĐ"
    )
    return any(c in vi_chars for c in text)


def load_frame_index(video_id, metadata_dir="data/metadata/"):
    """Map basename(frame_path) -> (frame_id, timestamp), from either layout.

    Two sources, tried in order:

    1. **M01 sidecar** ``{metadata_dir}/{video_id}_frames.json`` — the W2
       pipeline's own layout: ``{"frame_0000_3.871s.jpg": ("video_001_f0000",
       3.871), ...}``.
    2. **BTC map-keyframes** ``{metadata_dir}/{video_id}.csv`` — the AIC layout
       (``scripts/aic_ocr_handoff.py``). ``n`` is the 1-indexed keyframe
       ordinal that *names* the shipped JPEG (``001.jpg``, same convention
       ``backend/aic/objects.py`` documents for ``{n:03d}.json``), ``frame_idx``
       is the frame number inside the source video and is what downstream joins
       on, ``pts_time`` the timestamp.

    Returns ``{}`` when neither exists, which makes every frame log
    "frame_id not in metadata" and be skipped. That is the correct behaviour for
    a genuinely missing index, but it is *silent* at the per-video counting gate
    — ``frames_scanned`` still equals the file count — so a caller running the
    BTC layout without this second source produces a full-length OCR artifact
    in which every ``text`` is empty. Both spellings of the ordinal are keyed
    (``001.jpg`` and ``1.jpg``) so a differently zero-padded dump still matches.
    """
    meta_path = os.path.join(metadata_dir, f"{video_id}_frames.json")
    if os.path.exists(meta_path):
        with open(meta_path, encoding="utf-8") as f:
            frames = json.load(f).get("frames", [])
        return {
            os.path.basename(fr["frame_path"]): (fr["frame_id"], fr.get("timestamp", 0.0))
            for fr in frames
            if fr.get("frame_path")
        }

    csv_path = os.path.join(metadata_dir, f"{video_id}.csv")
    if not os.path.exists(csv_path):
        return {}

    index = {}
    with open(csv_path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            n = int(row["n"])
            entry = (int(row["frame_idx"]), float(row["pts_time"]))
            index[f"{n:03d}.jpg"] = entry
            index[f"{n}.jpg"] = entry
    return index


def polygon_to_xywh(box, img_w, img_h):
    """PaddleOCR polygon 4 điểm -> [x, y, w, h] int, clip trong ảnh.

    Khớp api_contract.md:111 và schema.sql:55-58.
    """
    import numpy as np  # lazy import — m.2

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
    import numpy as np  # lazy import — m.2
    from PIL import Image  # lazy import — m.2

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


def write_ocr_output(output_file, video_id, frame_count, frames_map, ocr_results):
    """Ghi output JSON cho 1 video (tách từ ocr_engine — m.1)."""
    output_data = {
        "video_id": video_id,
        "total_frames_scanned": frame_count,
        "frames_with_text": len(frames_map),
        "total_ocr_records": len(ocr_results),
        "frame_texts": [
            {
                "frame_id": fid,
                "full_text": " ".join(texts["raw"]),
                "full_text_normalized": " ".join(texts["norm"]),
                "full_text_unaccent": " ".join(texts["unacc"]),
            }
            for fid, texts in frames_map.items()
        ],
        "ocr_details": ocr_results,
    }
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)
    print(
        f"  Saved {video_id}: {len(ocr_results)} records, "
        f"{len(frames_map)} frames w/text / {frame_count} scanned -> {output_file}"
    )


def write_combined_sample(output_file, release_id, records, scanned):
    """Ghi output JSON gộp cho sample mode (nhiều video) — P1.1."""
    # Build frames_map từ records gộp
    frames_map = {}
    for r in records:
        fid = r["frame_id"]
        if fid not in frames_map:
            frames_map[fid] = {"raw": [], "norm": [], "unacc": []}
        frames_map[fid]["raw"].append(r["text_raw"])
        frames_map[fid]["norm"].append(r["text_normalized"])
        frames_map[fid]["unacc"].append(r["text_unaccent"])

    output_data = {
        "release_id": release_id,
        "total_frames_scanned": scanned,
        "frames_with_text": len(frames_map),
        "total_ocr_records": len(records),
        "frame_texts": [
            {
                "frame_id": fid,
                "full_text": " ".join(texts["raw"]),
                "full_text_normalized": " ".join(texts["norm"]),
                "full_text_unaccent": " ".join(texts["unacc"]),
            }
            for fid, texts in frames_map.items()
        ],
        "ocr_details": records,
    }
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)
    print(
        f"  Sample saved: {len(records)} records, "
        f"{len(frames_map)} frames w/text / {scanned} scanned -> {output_file}"
    )
