# tests/test_ocr.py
"""Unit tests for the OCR pipeline modules.
Covers:
- parse_timestamp (utility function)
- process_video_frames in mock mode (no OCR libraries required)
- write_combined_sample helper
"""

import json

import pytest

from pipelines.ocr_utils import load_frame_index, parse_timestamp, write_combined_sample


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


def test_load_frame_index_m01_sidecar(tmp_path):
    """The W2 layout keeps working: sidecar wins and is read unchanged."""
    meta_dir = tmp_path / "metadata"
    meta_dir.mkdir()
    (meta_dir / "video_001_frames.json").write_text(
        json.dumps(
            {
                "frames": [
                    {
                        "frame_path": "a/frame_0000_3.871s.jpg",
                        "frame_id": "video_001_f0000",
                        "timestamp": 3.871,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    index = load_frame_index("video_001", str(meta_dir))
    assert index["frame_0000_3.871s.jpg"] == ("video_001_f0000", 3.871)


def test_load_frame_index_btc_map_keyframes(tmp_path):
    """The AIC layout: BTC map-keyframes CSV keyed by the JPEG's own name.

    Without this the whole BTC batch OCRs to empty text while every count gate
    still reads green, because the frames are *scanned* and then skipped.
    """
    meta_dir = tmp_path / "map-keyframes"
    meta_dir.mkdir()
    (meta_dir / "L22_V029.csv").write_text(
        "n,pts_time,fps,frame_idx\n1,0.0,30.0,0\n2,4.5,30.0,135\n51,120.25,30.0,3607\n",
        encoding="utf-8",
    )
    index = load_frame_index("L22_V029", str(meta_dir))

    # frame_idx is what downstream joins on, not n
    assert index["001.jpg"] == (0, 0.0)
    assert index["002.jpg"] == (135, 4.5)
    assert index["051.jpg"] == (3607, 120.25)
    # a differently zero-padded dump still resolves
    assert index["51.jpg"] == (3607, 120.25)


def test_load_frame_index_missing_both(tmp_path):
    assert load_frame_index("nope", str(tmp_path)) == {}


def test_cascade_indexes_retained_boxes_not_raw_boxes():
    """A skipped small box must not shift where the VietOCR reading lands.

    ``process_cascade_batch`` drops boxes under ``MIN_BOX_AREA`` but used to
    remember the *raw* enumerate index for the crops it sent to VietOCR. One
    skipped box makes the two run apart: the frame either dies with "list
    assignment index out of range" or, when the stale index still fits, the
    VietOCR text is written over a different box's slot -- silently, with a
    confidence to match.
    """
    pytest.importorskip("cv2")
    pytest.importorskip("PIL")
    np = pytest.importorskip("numpy")

    from pipelines.ocr_cascade import process_cascade_batch

    img = np.zeros((100, 100, 3), dtype=np.uint8)
    tiny = [[0, 0], [5, 0], [5, 5], [0, 5]]  # area 25 < MIN_BOX_AREA -> dropped
    wide = [[10, 10], [90, 10], [90, 60], [10, 60]]

    class StubVietOCR:
        def predict_batch(self, crops, return_prob=False):
            return ["CANH BAO co dau"] * len(crops), [0.91] * len(crops)

    texts, confs, crop_meta, sources = process_cascade_batch(
        img,
        [(tiny, ("x", 0.99)), (wide, ("CANH BAO", 0.50))],
        "cascade",
        StubVietOCR(),
        batch_size=8,
        upscale=1.0,
        preprocess_crop_fn=lambda crop, upscale=1.0: crop,
    )

    assert len(texts) == len(confs) == len(crop_meta) == len(sources) == 1
    assert texts[0] == "CANH BAO co dau"
    assert sources[0] == "vietocr"
    assert confs[0] == 0.91


"""Run with: pytest -q tests/test_ocr.py"""
