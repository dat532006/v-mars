"""
OCR cascade routing and processing module.
"""

import re

from pipelines.ocr_utils import crop_bbox, polygon_to_xywh

_LATIN_NUM = re.compile(r"^[a-zA-Z0-9\s\.,\-\!\?]+$")


def needs_vietocr(paddle_text, conf):
    """Routing Latin/Vietnamese.

    - Latin + conf>=0.95 -> trust PaddleOCR (genuinely Latin)
    - Latin + conf<0.95  -> retry VietOCR (may be stripped Vietnamese)
    - Non-Latin          -> always VietOCR
    """
    if paddle_text and _LATIN_NUM.match(paddle_text):
        if (conf or 0) >= 0.95:
            return False  # high-conf Latin -> trust PaddleOCR
        return True  # low-conf Latin -> retry with VietOCR
    return True


def batch_recognize(viet_rec, crops, batch_size=16):
    """Batch VietOCR recognition with fallback to individual predict."""
    all_texts, all_confs = [], []
    for i in range(0, len(crops), batch_size):
        batch = crops[i : i + batch_size]
        try:
            sents, probs = viet_rec.predict_batch(batch, return_prob=True)
            for text, conf in zip(sents, probs):
                all_texts.append(text)
                all_confs.append(float(conf) if conf is not None else None)
        except (TypeError, AttributeError):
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


MIN_BOX_AREA = 200  # Q3 — skip tiny boxes below this pixel area


def process_cascade_batch(
    img, boxes_and_texts, recognizer, viet_rec, batch_size, upscale, preprocess_crop_fn
):
    """Xử lý routing và batch VietOCR cho các box trong 1 frame."""

    crop_meta = []
    paddle_texts = []
    paddle_confs = []
    vt_crops = []
    vt_indices = []

    for item in boxes_and_texts:
        box = item[0]
        text, conf = item[1]
        bbox_xywh = polygon_to_xywh(box, img.shape[1], img.shape[0])

        # Q3 — skip boxes too small to contain readable text
        if bbox_xywh[2] * bbox_xywh[3] < MIN_BOX_AREA:
            continue

        crop_meta.append(bbox_xywh)
        paddle_texts.append(text)
        paddle_confs.append(conf)

        if recognizer == "paddle-only":
            continue

        if recognizer == "vietocr-only" or needs_vietocr(text, conf):
            cropped_pil = crop_bbox(img, box)
            if cropped_pil is not None:
                processed = preprocess_crop_fn(cropped_pil, upscale=upscale)
                vt_crops.append(processed)
                # Index into the *retained* lists, not into boxes_and_texts.
                # Every skipped small box shifts the two apart, and the drift
                # either crashes the frame ("list assignment index out of
                # range") or -- worse, when it stays in range -- writes the
                # VietOCR reading of one box over a different box's text.
                vt_indices.append(len(paddle_texts) - 1)

    engine_sources = ["paddleocr_rec"] * len(paddle_texts)

    if vt_crops and viet_rec is not None:
        vt_texts, vt_confs = batch_recognize(viet_rec, vt_crops, batch_size)
        for idx, vtext, vconf in zip(vt_indices, vt_texts, vt_confs):
            paddle_texts[idx] = vtext
            paddle_confs[idx] = vconf
            engine_sources[idx] = "vietocr"

    return paddle_texts, paddle_confs, crop_meta, engine_sources
