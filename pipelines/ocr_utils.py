"""
OCR utility functions — shared helpers for M03 OCR pipeline.

Fixes:
- B3: frame_id mapping from M01 metadata (canonical key)
- B4+M2: bbox polygon → [x,y,w,h] int, JSON-safe
- m.1: write_ocr_output / write_combined_sample helpers (tách từ ocr_engine)
- m.2: lazy import numpy/PIL (--mock không đòi lib nặng)
"""
import json
import os
import re

TIMESTAMP_RE = re.compile(r"_(\d+(?:\.\d+)?)s\.jpg$")

# Mock keywords cho --mock mode
MOCK_KEYWORDS = [
    "UBND phuong", "uy ban nhan dan", "Pho bo Nam Dinh", "Da Nang",
    "xe may do", "VinFast VF8", "Bien hieu cua hang",
    "Tin tuc thoi su VTV", "Quan pho", "Duong Nguyen Trai",
]

_LATIN_NUM = re.compile(r"^[A-Za-z0-9 .,\-/&%:()#'\"]+$")


def _iou(a, b):
    """Compute IoU between two [x, y, w, h] bounding boxes."""
    ax2, ay2 = a[0] + a[2], a[1] + a[3]
    bx2, by2 = b[0] + b[2], b[1] + b[3]
    ix = max(0, min(ax2, bx2) - max(a[0], b[0]))
    iy = max(0, min(ay2, by2) - max(a[1], b[1]))
    inter = ix * iy
    union = a[2] * a[3] + b[2] * b[3] - inter
    return inter / union if union else 0.0


def needs_vietocr(paddle_text, conf):
    """PaddleOCR(lang=en) bỏ dấu nên KHÔNG route bằng diacritic của nó.
    Mặc định DÙNG VietOCR; chỉ tin PaddleOCR khi text thuần Latin/số + conf cao."""
    if paddle_text and _LATIN_NUM.match(paddle_text) and (conf or 0) >= 0.95:
        return False
    return True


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
    print(f"  Saved {video_id}: {len(ocr_results)} records, "
          f"{len(frames_map)} frames w/text / {frame_count} scanned -> {output_file}")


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
    print(f"  Sample saved: {len(records)} records, "
          f"{len(frames_map)} frames w/text / {scanned} scanned -> {output_file}")


def batch_recognize(viet_rec, crops, batch_size=16):
    """Batch VietOCR recognition with fallback to individual predict.

    Args:
        viet_rec: VietOCR Predictor instance.
        crops: List of PIL Images.
        batch_size: Max crops per batch call.

    Returns:
        tuple: (texts, confs) — parallel lists.
    """
    all_texts, all_confs = [], []
    for i in range(0, len(crops), batch_size):
        batch = crops[i:i + batch_size]
        try:
            # predict_batch returns (sents_list, probs_list) — two parallel lists
            sents, probs = viet_rec.predict_batch(batch, return_prob=True)
            for text, conf in zip(sents, probs):
                all_texts.append(text)
                all_confs.append(float(conf) if conf is not None else None)
        except (TypeError, AttributeError):
            # Fallback: predict one by one
            for crop in batch:
                try:
                    result = viet_rec.predict(crop, return_prob=True)
                    if isinstance(result, tuple) and len(result) == 2:
                        text, conf = result
                        all_confs.append(float(conf) if conf is not None else None)
                    else:
                        text = result
                        all_confs.append(None)
                    all_texts.append(text)
                except TypeError:
                    text = viet_rec.predict(crop)
                    all_texts.append(text)
                    all_confs.append(None)
    return all_texts, all_confs


def process_cascade_batch(img, boxes_and_texts, recognizer, viet_rec, batch_size, upscale, preprocess_crop_fn):
    """Xử lý routing và batch VietOCR cho các box trong 1 frame."""
    crop_meta = []
    paddle_texts = []
    paddle_confs = []
    vt_crops = []
    vt_indices = []

    for i, item in enumerate(boxes_and_texts):
        box = item[0]
        text, conf = item[1]
        bbox_xywh = polygon_to_xywh(box, img.shape[1], img.shape[0])

        crop_meta.append(bbox_xywh)
        paddle_texts.append(text)
        paddle_confs.append(conf)

        if recognizer == "paddle-only":
            continue
        
        # C1: Sử dụng needs_vietocr thay vì has_vietnamese_diacritic
        if recognizer == "vietocr-only" or needs_vietocr(text, conf):
            cropped_pil = crop_bbox(img, box)
            if cropped_pil is not None:
                processed = preprocess_crop_fn(cropped_pil, upscale=upscale)
                vt_crops.append(processed)
                vt_indices.append(i)

    engine_sources = ["paddleocr_rec"] * len(paddle_texts)

    if vt_crops and viet_rec is not None:
        vt_texts, vt_confs = batch_recognize(viet_rec, vt_crops, batch_size)
        for idx, vtext, vconf in zip(vt_indices, vt_texts, vt_confs):
            paddle_texts[idx] = vtext
            paddle_confs[idx] = vconf
            engine_sources[idx] = "vietocr"
            
    return paddle_texts, paddle_confs, crop_meta, engine_sources
