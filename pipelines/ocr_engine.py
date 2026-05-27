"""OCR engine — model setup and per-video frame processing logic.

Pha 1 improvements:
- Batch VietOCR recognition (predict_batch)
- Image preprocessing (upscale + CLAHE + denoise)
- Confidence filtering (--min-confidence)
- Angle classification (use_angle_cls=True)
- Vietnamese post-correction (gazetteer fuzzy match)
"""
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
from pipelines.ocr_postcorrect import correct_text_tokens
from pipelines.ocr_preprocess import preprocess_crop
from pipelines.ocr_utils import (
    MOCK_KEYWORDS,
    batch_recognize,
    crop_bbox,
    has_vietnamese_diacritic,
    load_frame_index,
    log_error,
    parse_timestamp,
    polygon_to_xywh,
    write_ocr_output,
)


def setup_ocr_models(det_db_box_thresh=0.4, det_db_unclip_ratio=1.8):
    """Khởi tạo PaddleOCR (detect) và VietOCR (recognize).

    Args:
        det_db_box_thresh: Detection box threshold (lower = more boxes).
        det_db_unclip_ratio: Unclip ratio (higher = larger boxes).
    """
    if not HAS_OCR:
        return None, None

    paddle_det = PaddleOCR(
        use_angle_cls=True, lang="en", use_gpu=False,
        enable_mkldnn=False,
        det_db_box_thresh=det_db_box_thresh,
        det_db_unclip_ratio=det_db_unclip_ratio,
    )

    config = Cfg.load_config_from_name("vgg_seq2seq")
    config["device"] = "cpu"
    viet_rec = Predictor(config)

    return paddle_det, viet_rec


def process_video_frames(
    video_id, frames_dir, paddle_det, viet_rec,
    overwrite=False, frame_budget=None, error_file=None,
    use_mock=False, metadata_dir="data/metadata/",
    output_file=None, min_confidence=0.3, upscale=2.0,
    batch_size=16, recognizer="cascade"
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

            result = paddle_det.ocr(frame_path, det=True, rec=True)
            boxes_and_texts = result[0] if result and len(result) > 0 else []

            if not boxes_and_texts:
                continue

            # Batch: collect crops + metadata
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
                # Chọn crop CẦN VietOCR: có dấu tiếng Việt HOẶC PaddleOCR conf thấp, hoặc vietocr-only
                if recognizer == "vietocr-only" or has_vietnamese_diacritic(text) or conf < 0.8:
                    cropped_pil = crop_bbox(img, box)
                    if cropped_pil is not None:
                        processed = preprocess_crop(cropped_pil, upscale=upscale)
                        vt_crops.append(processed)
                        vt_indices.append(i)

            engine_sources = ["paddleocr_rec"] * len(paddle_texts)

            # Batch VietOCR recognition trên subset
            if vt_crops:
                vt_texts, vt_confs = batch_recognize(viet_rec, vt_crops, batch_size)
                for idx, vtext, vconf in zip(vt_indices, vt_texts, vt_confs):
                    paddle_texts[idx] = vtext
                    paddle_confs[idx] = vconf
                    engine_sources[idx] = "vietocr"

            for text, conf, bbox_xywh, source_engine in zip(paddle_texts, paddle_confs, crop_meta, engine_sources):
                if not text or len(text.strip()) <= 1:
                    continue
                if conf is not None and conf < min_confidence:
                    continue

                # Post-correct Vietnamese diacritics
                text_corrected = correct_text_tokens(text)
                norm_text, unaccent_text = normalize_vietnamese(text_corrected)

                ocr_results.append({
                    "frame_id": frame_id,
                    "video_id": video_id,
                    "timestamp": timestamp,
                    "bbox": bbox_xywh,
                    "text_raw": text,
                    "text_corrected": text_corrected,
                    "text_normalized": norm_text,
                    "text_unaccent": unaccent_text,
                    "confidence": round(conf, 4) if conf is not None else None,
                    "engine": source_engine,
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
