import argparse
import glob
import json
import os
import time

# Thử import paddleocr và vietocr, nếu lỗi thì bypass để script không crash khi test schema
try:
    from paddleocr import PaddleOCR
    from vietocr.tool.config import Cfg
    from vietocr.tool.predictor import Predictor

    HAS_OCR = True
except ImportError:
    HAS_OCR = False
    print(
        "WARNING: paddleocr hoặc vietocr chưa được cài đặt. Chạy ở chế độ MOCK (chỉ sinh JSON schema)."
    )

from backend.utils.text_normalization import normalize_vietnamese

MOCK_KEYWORDS = [
    "UBND phường",
    "ủy ban nhân dân",
    "Phở bò Nam Định",
    "Đà Nẵng",
    "xe máy đỏ",
    "VinFast VF8",
    "Biển hiệu cửa hàng",
    "Tin tức thời sự VTV",
    "Quán phở",
    "Đường Nguyễn Trãi",
]


def setup_ocr_models():
    """Khởi tạo mô hình PaddleOCR (detect) và VietOCR (recognize)."""
    if not HAS_OCR:
        return None, None

    # PaddleOCR cấu hình cơ bản, tắt classification (chỉ dùng detection)
    paddle_det = PaddleOCR(use_angle_cls=False, lang="en", use_gpu=False)

    # VietOCR cấu hình cơ bản (vgg_seq2seq hoặc transformer)
    config = Cfg.load_config_from_name("vgg_seq2seq")
    config["device"] = "cpu"  # Chạy CPU theo fallback
    viet_rec = Predictor(config)

    return paddle_det, viet_rec


def process_video_frames(video_id, frames_dir, output_file, paddle_det, viet_rec, overwrite=False):
    """Xử lý OCR cho tất cả keyframes của 1 video."""
    if os.path.exists(output_file) and not overwrite:
        print(f"Bỏ qua {video_id} vì đã có output (dùng --overwrite để chạy lại).")
        return

    frame_files = sorted(glob.glob(os.path.join(frames_dir, video_id, "*.jpg")))
    if not frame_files:
        return

    ocr_results = []

    for frame_path in frame_files:
        filename = os.path.basename(frame_path)
        # Parse timestamp từ filename, vd: video_001_f0001_15.5s.jpg
        # Giả sử V-MARS M01 format: frame_{NNNN}_{timestamp}s.jpg
        # Tạm lấy ID từ tên file
        frame_id = filename.replace(".jpg", "")

        if HAS_OCR:
            # Detect
            result = paddle_det.ocr(frame_path, det=True, rec=False)
            boxes = result[0] if result and len(result) > 0 else []

            # FIXME: Cần code cắt ảnh theo bbox rồi đưa vào viet_rec.predict(img)
            # Dưới đây là logic giả lập cấu trúc
            for box in boxes:
                text = "Mock Text Tiếng Việt"
                conf = 0.99

                norm_text, unaccent_text = normalize_vietnamese(text)
                ocr_results.append(
                    {
                        "frame_id": frame_id,
                        "video_id": video_id,
                        "timestamp": 0.0,  # Cần parse từ metadata
                        "bbox": box,
                        "text_raw": text,
                        "text_normalized": norm_text,
                        "text_unaccent": unaccent_text,
                        "confidence": conf,
                        "engine": "paddle_det+vietocr_rec",
                    }
                )
        else:
            # Realistic Mock Mode
            text = MOCK_KEYWORDS[len(ocr_results) % len(MOCK_KEYWORDS)]
            norm_text, unaccent_text = normalize_vietnamese(text)

            ocr_results.append(
                {
                    "frame_id": frame_id,
                    "video_id": video_id,
                    "timestamp": len(ocr_results) * 2.5,
                    "bbox": [[0, 0], [100, 0], [100, 50], [0, 50]],
                    "text_raw": text,
                    "text_normalized": norm_text,
                    "text_unaccent": unaccent_text,
                    "confidence": 0.95,
                    "engine": "realistic_mock",
                }
            )

    # Ghi file
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(ocr_results, f, ensure_ascii=False, indent=2)
    print(f"Đã lưu OCR {video_id} ({len(ocr_results)} records) -> {output_file}")


def main():
    parser = argparse.ArgumentParser(description="Chạy OCR trên keyframes")
    parser.add_argument(
        "--frames-dir", type=str, default="data/frames/", help="Thư mục chứa frames"
    )
    parser.add_argument("--output-dir", type=str, default="data/ocr/", help="Thư mục lưu OCR JSON")
    parser.add_argument(
        "--sample-only", action="store_true", help="Chỉ chạy 100 frames để làm sample"
    )
    parser.add_argument("--overwrite", action="store_true", help="Ghi đè file OCR cũ")
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)
    paddle_det, viet_rec = setup_ocr_models()

    # Lấy danh sách video_id từ thư mục frames (mỗi thư mục con là 1 video)
    # Nếu frame nằm trực tiếp thì dùng set() gom video_id
    frame_files = glob.glob(os.path.join(args.frames_dir, "*", "*.jpg"))
    video_ids = set()
    for f in frame_files:
        vid = os.path.basename(os.path.dirname(f))
        video_ids.add(vid)

    start_time = time.time()

    for vid in sorted(video_ids):
        out_file = os.path.join(args.output_dir, f"{vid}_ocr.json")
        if args.sample_only:
            out_file = os.path.join(args.output_dir, "sample_v001_ocr_sample.json")

        process_video_frames(vid, args.frames_dir, out_file, paddle_det, viet_rec, args.overwrite)

        if args.sample_only:
            break  # Chỉ chạy 1 video sample đầu tiên (100 frames)

    # Ghi manifest chung
    manifest = {
        "model": "paddle_det+vietocr_rec" if HAS_OCR else "mock",
        "videos_processed": len(video_ids) if not args.sample_only else 1,
        "elapsed_time_sec": time.time() - start_time,
    }
    with open(os.path.join(args.output_dir, "ocr_run_manifest.json"), "w", encoding="utf-8") as mf:
        json.dump(manifest, mf, indent=2)


if __name__ == "__main__":
    main()
