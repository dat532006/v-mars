# tests/test_ocr.py
"""Unit tests for the OCR pipeline modules.
Covers:
- parse_timestamp (utility function)
- process_video in mock mode (no OCR libraries required)
- write_manifest helper
"""

import json
from pathlib import Path

from pipelines.ocr_manifest import write_manifest

# Import modules directly (scripts add their directory to sys.path)
from pipelines.ocr_process import parse_timestamp, process_video


def test_parse_timestamp():
    # Valid filename
    assert parse_timestamp("frame_12.34s.jpg") == 12.34
    # Missing timestamp
    assert parse_timestamp("frame_no_timestamp.jpg") == 0.0


def test_process_video_mock(tmp_path, monkeypatch):
    # Force mock mode by ensuring HAS_OCR is False
    # Monkeypatch the has_ocr flag inside ocr_process (it's derived from ocr_setup)
    # The process_video function uses the paddle_det and viet_rec arguments; pass None for mock.
    video_id = "sample_v001"
    frames_dir = str(tmp_path)
    output_path = tmp_path / "out.json"
    # Create dummy frame files with timestamp naming
    for i in range(5):
        (tmp_path / video_id).mkdir(parents=True, exist_ok=True)
        (tmp_path / video_id / f"frame_{i}.00s.jpg").write_text("")
    # Run processing in mock mode (paddle_det=None, viet_rec=None)
    records = process_video(
        video_id=video_id,
        frames_dir=str(frames_dir),
        output_path=str(output_path),
        paddle_det=None,
        viet_rec=None,
        overwrite=True,
        sample_limit=None,
        error_file=str(tmp_path / "errors.jsonl"),
    )
    assert records == 5  # One record per frame
    data = json.loads(output_path.read_text())
    assert data["video_id"] == video_id
    assert data["total_frames_scanned"] == 5
    assert len(data["ocr_details"]) == 5


def test_write_manifest(tmp_path):
    manifest_path = write_manifest(
        output_dir=str(tmp_path),
        model="mock",
        videos_processed=1,
        total_input_frames=5,
        total_ocr_records=5,
        elapsed_time_sec=1.23,
        sample_only=True,
    )
    assert Path(manifest_path).exists()
    content = json.loads(Path(manifest_path).read_text())
    assert content["model"] == "mock"
    assert content["sample_only"] is True


"""Run with: pytest -q tests/test_ocr.py"""
