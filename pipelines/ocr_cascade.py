"""
OCR cascade routing and processing module.
"""
import re

from pipelines.ocr_utils import crop_bbox, polygon_to_xywh

_LATIN_NUM = re.compile(r'^[a-zA-Z0-9\s\.,\-\!\?]+$')

def needs_vietocr(paddle_text, conf):
    """
    PaddleOCR(lang=en) bỏ dấu nên KHÔNG route bằng diacritic của nó.
    Mặc định DÙNG VietOCR; chỉ tin PaddleOCR khi text thuần Latin/số (Đề xuất A).
    """
    if paddle_text and _LATIN_NUM.match(paddle_text) and (conf or 0) >= 0.95:
        return False
    return True

def merge_boxes_on_same_line(boxes_and_texts):
    """
    Gộp các box nằm trên cùng một dòng (Đề xuất C).
    boxes_and_texts là list các tuple: (polygon_box, (text, conf))
    """
    if not boxes_and_texts:
        return []

    parsed_items = []
    for item in boxes_and_texts:
        pts = item[0]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        x_min, x_max = min(xs), max(xs)
        y_min, y_max = min(ys), max(ys)
        parsed_items.append({
            "poly": pts,
            "text": item[1][0],
            "conf": item[1][1],
            "x_min": x_min,
            "x_max": x_max,
            "y_min": y_min,
            "y_max": y_max,
            "y_center": (y_min + y_max) / 2
        })

    # Sort primarily by y_center, then x_min
    # Group into lines by y_center proximity
    parsed_items.sort(key=lambda x: x["y_center"])

    lines = []
    for item in parsed_items:
        placed = False
        for line in lines:
            # So sánh với phần tử cuối cùng của line
            last_item = line[-1]
            h1 = last_item["y_max"] - last_item["y_min"]
            h2 = item["y_max"] - item["y_min"]
            # Cùng dòng nếu y_center cách nhau < 60% chiều cao
            if abs(item["y_center"] - last_item["y_center"]) < max(min(h1, h2) * 0.6, 5):
                line.append(item)
                placed = True
                break
        if not placed:
            lines.append([item])

    merged_items = []
    for line in lines:
        # Sort từng dòng theo x_min
        line.sort(key=lambda x: x["x_min"])
        current_group = []
        for item in line:
            if not current_group:
                current_group.append(item)
                continue

            last_item = current_group[-1]
            h1 = last_item["y_max"] - last_item["y_min"]
            h2 = item["y_max"] - item["y_min"]
            x_dist = item["x_min"] - last_item["x_max"]

            # Gộp nếu khoảng cách x < 2 lần chiều cao (2 ký tự)
            if x_dist < max(h1, h2) * 2.0:
                current_group.append(item)
            else:
                merged_items.append(current_group)
                current_group = [item]
        if current_group:
            merged_items.append(current_group)

    result = []
    for group in merged_items:
        if len(group) == 1:
            item = group[0]
            result.append((item["poly"], (item["text"], item["conf"])))
        else:
            xs = []
            ys = []
            texts = []
            confs = []
            for item in group:
                xs.extend([p[0] for p in item["poly"]])
                ys.extend([p[1] for p in item["poly"]])
                texts.append(item["text"])
                if item["conf"] is not None:
                    confs.append(item["conf"])

            new_poly = [
                [min(xs), min(ys)],
                [max(xs), min(ys)],
                [max(xs), max(ys)],
                [min(xs), max(ys)]
            ]
            new_text = " ".join(texts)
            new_conf = sum(confs) / len(confs) if confs else 0.0

            result.append((new_poly, (new_text, new_conf)))

    return result

def batch_recognize(viet_rec, crops, batch_size=16):
    """Batch VietOCR recognition with fallback to individual predict."""
    all_texts, all_confs = [], []
    for i in range(0, len(crops), batch_size):
        batch = crops[i:i + batch_size]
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

def process_cascade_batch(img, boxes_and_texts, recognizer, viet_rec, batch_size, upscale, preprocess_crop_fn):
    """Xử lý routing và batch VietOCR cho các box trong 1 frame."""

    # [Option C] Tính năng Merge Box làm giảm QA (CER tăng 47.6%) do sai lệch IoU. Tắt tạm thời.
    # boxes_and_texts = merge_boxes_on_same_line(boxes_and_texts)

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
