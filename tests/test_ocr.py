# tests/test_ocr.py
"""Unit tests for the OCR pipeline modules.
Covers:
- parse_timestamp (utility function)
- process_video_frames in mock mode (no OCR libraries required)
- write_combined_sample helper
"""

import json

from pipelines.ocr_utils import parse_timestamp, write_combined_sample


def test_parse_timestamp():
    # Valid filename
    assert parse_timestamp("frame_12.34s.jpg") == 12.34
    # Missing timestamp
    assert parse_timestamp("frame_no_timestamp.jpg") == 0.0


def test_process_video_frames_mock(tmp_path):
    """Test process_video_frames in --mock mode (no OCR libs needed)."""
    from pipelines.ocr_engine import process_video_frames

    video_id = "sample_v001"
    frames_dir = tmp_path / "frames"
    vid_dir = frames_dir / video_id
    vid_dir.mkdir(parents=True)

    # Create dummy frame files with timestamp naming
    for i in range(5):
        (vid_dir / f"frame_{i}.00s.jpg").write_text("")

    output_path = tmp_path / "out.json"
    error_file = tmp_path / "errors.jsonl"

    records, with_text, scanned, results = process_video_frames(
        video_id=video_id,
        frames_dir=str(frames_dir),
        paddle_det=None,
        viet_rec=None,
        overwrite=True,
        error_file=str(error_file),
        use_mock=True,
        metadata_dir=str(tmp_path / "metadata"),
        output_file=str(output_path),
    )
    assert scanned == 5
    assert records == 5  # One mock record per frame
    data = json.loads(output_path.read_text(encoding="utf-8"))
    assert data["video_id"] == video_id
    assert data["total_frames_scanned"] == 5
    assert len(data["ocr_details"]) == 5


def test_write_combined_sample(tmp_path):
    sample_path = tmp_path / "sample.json"
    records = [
        {
            "frame_id": "v001_f0001",
            "text_raw": "Hello",
            "text_normalized": "hello",
            "text_unaccent": "hello",
        }
    ]
    write_combined_sample(str(sample_path), "sample_v001", records, scanned=1)
    assert sample_path.exists()
    content = json.loads(sample_path.read_text(encoding="utf-8"))
    assert content["release_id"] == "sample_v001"
    assert content["total_ocr_records"] == 1


def test_cascade_index_alignment_with_skipped_small_box():
    """F-2 (P0-4): vt_indices must reference positions in the FILTERED paddle_texts list.

    Repro: a tiny box (below MIN_BOX_AREA) at enumerate-index 0 was being skipped,
    then vt_indices was storing the original enumerate index 1 / 2 for subsequent
    boxes.  Those indices were used to assign VietOCR output back into paddle_texts,
    causing IndexError (index out of range) or wrong text↔bbox alignment.
    """
    import numpy as np

    from pipelines.ocr_cascade import process_cascade_batch

    # Build a fake 400x400 image
    img = np.zeros((400, 400, 3), dtype=np.uint8)

    # Box 0: tiny 5x5 → area=25, below MIN_BOX_AREA (200) → must be skipped
    tiny_box = [[10, 10], [15, 10], [15, 15], [10, 15]]
    # Box 1: large box, PaddleOCR low-conf Latin → routes to VietOCR
    box_a = [[0, 0], [200, 0], [200, 50], [0, 50]]
    # Box 2: large box, PaddleOCR low-conf Latin → routes to VietOCR
    box_b = [[0, 100], [200, 100], [200, 150], [0, 150]]

    boxes_and_texts = [
        (tiny_box, ("abc", 0.50)),  # skipped (tiny)
        (box_a, ("abc", 0.50)),     # routed to VietOCR
        (box_b, ("xyz", 0.50)),     # routed to VietOCR
    ]

    vietocr_results = [("Chữ A", 0.90), ("Chữ B", 0.85)]
    call_count = {"n": 0}

    def fake_preprocess(crop, upscale=True):
        return crop  # pass-through

    class FakeVietRec:
        def predict_batch(self, crops, return_prob=True):
            texts = [vietocr_results[call_count["n"] + i][0] for i in range(len(crops))]
            probs = [vietocr_results[call_count["n"] + i][1] for i in range(len(crops))]
            call_count["n"] += len(crops)
            return texts, probs

    # Use recognizer="cascade" logic path (not "paddle-only"/"vietocr-only")
    paddle_texts, paddle_confs, crop_meta, engine_sources = process_cascade_batch(
        img=img,
        boxes_and_texts=boxes_and_texts,
        recognizer="cascade",
        viet_rec=FakeVietRec(),
        batch_size=16,
        upscale=True,
        preprocess_crop_fn=fake_preprocess,
    )

    # Only 2 boxes survive (tiny skipped); VietOCR must write to both correctly.
    assert len(paddle_texts) == 2, f"Expected 2 texts, got {len(paddle_texts)}: {paddle_texts}"
    assert paddle_texts[0] == "Chữ A", f"Box A got wrong VietOCR text: {paddle_texts[0]}"
    assert paddle_texts[1] == "Chữ B", f"Box B got wrong VietOCR text: {paddle_texts[1]}"
    assert engine_sources == ["vietocr", "vietocr"]


"""Run with: pytest -q tests/test_ocr.py"""
