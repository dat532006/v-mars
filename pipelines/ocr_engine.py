"""OCR engine — model setup and per-video frame processing logic."""
import glob
import os
import sys

# UTF-8 stdout/stderr + tắt OneDNN trước khi import paddle

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except AttributeError:
    pass
os.environ["FLAGS_use_mkldnn"] = "0"

try:
    import torch  # noqa: F401 — nạp libiomp5md.dll trước paddle
except ImportError:
    pass

# Thử import thư viện OCR
try:
    import cv2  # noqa: F401
    import numpy as np  # noqa: F401
    from paddleocr import PaddleOCR
    from vietocr.tool.config import Cfg
    from vietocr.tool.predictor import Predictor

    HAS_OCR = True
except (ImportError, OSError) as e:
    HAS_OCR = False
    print(f"WARNING: OCR libs not available ({e}).")

from backend.utils.text_normalization import normalize_vietnamese
from pipelines.ocr_utils import (
    crop_bbox,
    load_frame_index,
    log_error,
    parse_timestamp,
    polygon_to_xywh,
    write_ocr_output,
)

# Engine string khớp schema.sql:61 default
ENGINE_NAME = "paddleocr+vietocr"

# Mock keywords cho --mock mode tường minh
MOCK_KEYWORDS = [
    "UBND phuong", "uy ban nhan dan", "Pho bo Nam Dinh", "Da Nang",
    "xe may do", "VinFast VF8", "Bien hieu cua hang",
    "Tin tuc thoi su VTV", "Quan pho", "Duong Nguyen Trai",
]


def setup_ocr_models():
    """Khởi tạo mô hình PaddleOCR (detect) và VietOCR (recognize)."""
    if not HAS_OCR:
        return None, None

    paddle_det = PaddleOCR(
        use_angle_cls=False, lang="en", use_gpu=False,
        enable_mkldnn=False,
    )

    config = Cfg.load_config_from_name("vgg_seq2seq")
    config["device"] = "cpu"
    viet_rec = Predictor(config)

    return paddle_det, viet_rec


def process_video_frames(
    video_id, frames_dir, paddle_det, viet_rec,
    overwrite=False, frame_budget=None, error_file=None,
    use_mock=False, metadata_dir="data/metadata/",
    output_file=None,
):
    """Xử lý OCR cho tất cả keyframes của 1 video.

    Returns:
        tuple: (records_count, frames_with_text, frames_scanned, ocr_results_list)
    """
    if output_file and os.path.exists(output_file) and not overwrite:
        print(f"  Skip {video_id} (output exists, use --overwrite).")
        return 0, 0, 0, []

    frame_files = sorted(glob.glob(os.path.join(frames_dir, video_id, "*.jpg")))
    if not frame_files:
        return 0, 0, 0, []

    if frame_budget is not None:
        frame_files = frame_files[:frame_budget]

    # Fix B3 — load frame_id mapping từ metadata M01
    frame_index = load_frame_index(video_id, metadata_dir)

    ocr_results = []
    frame_count = 0

    for frame_path in frame_files:
        filename = os.path.basename(frame_path)
        frame_count += 1

        # Fix B3 + P2.4 — map frame_id từ metadata
        mapped = frame_index.get(filename)
        if mapped:
            frame_id, timestamp = mapped
        elif use_mock:
            # Chỉ mock mode mới fallback filename
            frame_id = filename.replace(".jpg", "")
            timestamp = parse_timestamp(filename)
        else:
            # Real mode: skip + log, không tái tạo key sai
            log_error(error_file, video_id, filename,
                      "frame_id not in metadata — skip (real mode)")
            continue

        if use_mock:
            mock_text = MOCK_KEYWORDS[frame_count % len(MOCK_KEYWORDS)]
            norm_text, unaccent_text = normalize_vietnamese(mock_text)
            ocr_results.append({
                "frame_id": frame_id,
                "video_id": video_id,
                "timestamp": timestamp,
                "bbox": [0, 0, 100, 50],
                "text_raw": mock_text,
                "text_normalized": norm_text,
                "text_unaccent": unaccent_text,
                "confidence": None,
                "engine": "mock",
            })
            continue

        # Real OCR path
        try:
            img = cv2.imread(frame_path)
            if img is None:
                log_error(error_file, video_id, frame_id, "cv2.imread returned None")
                continue

            result = paddle_det.ocr(frame_path, det=True, rec=False)
            boxes = result[0] if result and len(result) > 0 else []

            if not boxes:
                continue

            for box in boxes:
                cropped_pil = crop_bbox(img, box)
                if cropped_pil is None:
                    continue

                # Fix B5 — confidence thật từ VietOCR
                try:
                    text, conf = viet_rec.predict(cropped_pil, return_prob=True)
                    conf = float(conf) if conf is not None else None
                except TypeError:
                    text = viet_rec.predict(cropped_pil)
                    conf = None

                if not text or len(text.strip()) <= 1:  # Fix m4 — lọc text rác
                    continue

                norm_text, unaccent_text = normalize_vietnamese(text)

                # Fix B4 — bbox polygon → [x,y,w,h] int
                bbox_xywh = polygon_to_xywh(box, img.shape[1], img.shape[0])

                ocr_results.append({
                    "frame_id": frame_id,
                    "video_id": video_id,
                    "timestamp": timestamp,
                    "bbox": bbox_xywh,
                    "text_raw": text,
                    "text_normalized": norm_text,
                    "text_unaccent": unaccent_text,
                    "confidence": round(conf, 4) if conf is not None else None,
                    "engine": ENGINE_NAME,  # Fix m6
                })
        except Exception as e:
            log_error(error_file, video_id, frame_id, str(e))
            continue

    # Tổng hợp full_text theo frame (Task 2.1B)
    frames_map = {}
    for r in ocr_results:
        fid = r["frame_id"]
        if fid not in frames_map:
            frames_map[fid] = {"raw": [], "norm": [], "unacc": []}
        frames_map[fid]["raw"].append(r["text_raw"])
        frames_map[fid]["norm"].append(r["text_normalized"])
        frames_map[fid]["unacc"].append(r["text_unaccent"])

    # Ghi output JSON nếu có output_file (m.1 — dùng helper từ ocr_utils)
    if output_file:
        write_ocr_output(output_file, video_id, frame_count, frames_map, ocr_results)

    return len(ocr_results), len(frames_map), frame_count, ocr_results
