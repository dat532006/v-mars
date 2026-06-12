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


"""Run with: pytest -q tests/test_ocr.py"""
