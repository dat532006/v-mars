import argparse
import glob
import json
import os
import re
import time

# Tắt OneDNN (MKL-DNN) trước khi import paddle — tránh lỗi fused_conv2d trên Windows
os.environ["FLAGS_use_mkldnn"] = "0"

# Import torch trước tất cả để nạp đúng libiomp5md.dll trên Windows
try:
    import torch  # noqa: F401
except ImportError:
    pass

# Thử import thư viện OCR + image processing, nếu lỗi thì bypass sang chế độ MOCK
try:
    import cv2
    import numpy as np
    from paddleocr import PaddleOCR
    from PIL import Image
    from vietocr.tool.config import Cfg
    from vietocr.tool.predictor import Predictor

    HAS_OCR = True
except (ImportError, OSError) as e:
    HAS_OCR = False
    print(f"WARNING: Lỗi load thư viện ({e}). Chạy ở chế độ MOCK (chỉ sinh JSON schema).")

from backend.utils.text_normalization import normalize_vietnamese

MOCK_KEYWORDS = [
    "UBND phường", "ủy ban nhân dân", "Phở bò Nam Định", "Đà Nẵng",
    "xe máy đỏ", "VinFast VF8", "Biển hiệu cửa hàng",
    "Tin tức thời sự VTV", "Quán phở", "Đường Nguyễn Trãi",
]

# Regex parse timestamp từ filename M01: frame_NNNN_XX.XXXs.jpg
TIMESTAMP_RE = re.compile(r"_(\d+(?:\.\d+)?)s\.jpg$")


def parse_timestamp(filename: str) -> float:
    """Trích xuất timestamp (giây) từ tên file frame."""
    match = TIMESTAMP_RE.search(filename)
    return float(match.group(1)) if match else 0.0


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


def crop_bbox(img, box):
    """Cắt ảnh theo bbox 4 điểm, trả về PIL Image hoặc None nếu lỗi."""
    pts = np.array(box, dtype=int)
    x_min, y_min = np.clip(pts.min(axis=0), 0, [img.shape[1], img.shape[0]])
    x_max, y_max = np.clip(pts.max(axis=0), 0, [img.shape[1], img.shape[0]])

    if x_max <= x_min or y_max <= y_min:
        return None

    cropped = img[y_min:y_max, x_min:x_max]
    if cropped.size == 0:
        return None

    return Image.fromarray(cv2.cvtColor(cropped, cv2.COLOR_BGR2RGB))


def log_error(error_file: str, video_id: str, frame_id: str, error: str):
    """Ghi lỗi vào file JSONL (append)."""
    entry = {"video_id": video_id, "frame_id": frame_id, "error": str(error)}
    with open(error_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def process_video_frames(
    video_id, frames_dir, output_file, paddle_det, viet_rec,
    overwrite=False, sample_limit=None, error_file=None,
):
    """Xử lý OCR cho tất cả keyframes của 1 video."""
    if os.path.exists(output_file) and not overwrite:
        print(f"Bỏ qua {video_id} vì đã có output (dùng --overwrite để chạy lại).")
        return 0

    frame_files = sorted(glob.glob(os.path.join(frames_dir, video_id, "*.jpg")))
    if not frame_files:
        return 0

    if sample_limit:
        frame_files = frame_files[:sample_limit]

    ocr_results = []
    frame_count = 0

    for frame_path in frame_files:
        filename = os.path.basename(frame_path)
        frame_id = filename.replace(".jpg", "")
        timestamp = parse_timestamp(filename)
        frame_count += 1

        if HAS_OCR:
            try:
                img = cv2.imread(frame_path)
                if img is None:
                    log_error(error_file, video_id, frame_id, "cv2.imread trả về None")
                    continue

                result = paddle_det.ocr(frame_path, det=True, rec=False)
                boxes = result[0] if result and len(result) > 0 else []

                if not boxes:
                    continue  # Skip frame không có text

                for box in boxes:
                    cropped_pil = crop_bbox(img, box)
                    if cropped_pil is None:
                        continue

                    text = viet_rec.predict(cropped_pil)
                    # VietOCR predict() trả về string hoặc (string, prob)
                    if isinstance(text, tuple):
                        text, conf = text[0], float(text[1])
                    else:
                        conf = 0.0

                    if not text or not text.strip():
                        continue

                    norm_text, unaccent_text = normalize_vietnamese(text)
                    ocr_results.append({
                        "frame_id": frame_id,
                        "video_id": video_id,
                        "timestamp": timestamp,
                        "bbox": box,
                        "text_raw": text,
                        "text_normalized": norm_text,
                        "text_unaccent": unaccent_text,
                        "confidence": round(conf, 4),
                        "engine": "paddle_det+vietocr_rec",
                    })
            except Exception as e:
                if error_file:
                    log_error(error_file, video_id, frame_id, str(e))
                continue
        else:
            # Realistic Mock Mode — giữ lại để team khác dev song song
            mock_text = MOCK_KEYWORDS[frame_count % len(MOCK_KEYWORDS)]
            norm_text, unaccent_text = normalize_vietnamese(mock_text)
            ocr_results.append({
                "frame_id": frame_id,
                "video_id": video_id,
                "timestamp": timestamp,
                "bbox": [[0, 0], [100, 0], [100, 50], [0, 50]],
                "text_raw": mock_text,
                "text_normalized": norm_text,
                "text_unaccent": unaccent_text,
                "confidence": 0.95,
                "engine": "realistic_mock",
            })

    # Tổng hợp full_text theo frame (Task 2.1B)
    frames_map = {}
    for r in ocr_results:
        fid = r["frame_id"]
        if fid not in frames_map:
            frames_map[fid] = {"raw": [], "norm": [], "unacc": []}
        frames_map[fid]["raw"].append(r["text_raw"])
        frames_map[fid]["norm"].append(r["text_normalized"])
        frames_map[fid]["unacc"].append(r["text_unaccent"])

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
    print(f"Đã lưu OCR {video_id} ({len(ocr_results)} records, "
          f"{len(frames_map)} frames có chữ / {frame_count} frames) -> {output_file}")
    return len(ocr_results)


def main():
    parser = argparse.ArgumentParser(description="Chạy OCR trên keyframes (M03)")
    parser.add_argument("--frames-dir", default="data/frames/", help="Thư mục chứa frames")
    parser.add_argument("--output-dir", default="data/ocr/", help="Thư mục lưu OCR JSON")
    parser.add_argument("--sample-only", action="store_true", help="Chỉ chạy 100 frames đầu")
    parser.add_argument("--overwrite", action="store_true", help="Ghi đè file OCR cũ")
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)
    error_file = os.path.join(args.output_dir, "ocr_errors.jsonl")
    paddle_det, viet_rec = setup_ocr_models()

    frame_files = glob.glob(os.path.join(args.frames_dir, "*", "*.jpg"))
    video_ids = sorted({os.path.basename(os.path.dirname(f)) for f in frame_files})

    start_time = time.time()
    total_records = 0
    videos_done = 0
    sample_limit = 100 if args.sample_only else None

    for vid in video_ids:
        out_file = os.path.join(args.output_dir, f"{vid}_ocr.json")
        if args.sample_only:
            out_file = os.path.join(args.output_dir, "sample_v001_ocr_sample.json")

        records = process_video_frames(
            vid, args.frames_dir, out_file, paddle_det, viet_rec,
            overwrite=args.overwrite, sample_limit=sample_limit, error_file=error_file,
        )
        total_records += records
        videos_done += 1

        if args.sample_only:
            break

    elapsed = time.time() - start_time
    manifest = {
        "model": "paddle_det+vietocr_rec" if HAS_OCR else "mock",
        "videos_processed": videos_done,
        "total_input_frames": len(frame_files) if not args.sample_only else "sample",
        "total_ocr_records": total_records,
        "elapsed_time_sec": round(elapsed, 2),
        "sample_only": args.sample_only,
    }
    manifest_path = os.path.join(args.output_dir, "ocr_run_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as mf:
        json.dump(manifest, mf, ensure_ascii=False, indent=2)
    print(f"\nManifest -> {manifest_path} | Tổng: {total_records} records, {elapsed:.1f}s")


if __name__ == "__main__":
    main()
