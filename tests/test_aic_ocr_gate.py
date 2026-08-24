"""Canonical 7/18 text-bearing query gate, without OCR retrieval wiring."""

from __future__ import annotations

import json
from pathlib import Path

from backend.aic.ocr_gate import (
    is_text_bearing_query,
    load_ocr_text_gate_contract,
    normalize_query_vi,
    ocr_query_text,
)
from scripts.aic_generate_ocr_gate_contract import (
    FRONTEND_CONTRACT_PATH,
    render_typescript_contract,
)

ROOT = Path(__file__).resolve().parents[1]
BENCHMARK = ROOT / "data" / "eval" / "benchmark_r1.jsonl"


def test_round1_truth_table_is_exactly_seven_enabled_and_eighteen_disabled() -> None:
    rows = [json.loads(line) for line in BENCHMARK.read_text(encoding="utf-8").splitlines()]
    actual = {row["query_id"] for row in rows if is_text_bearing_query(row["query_vi"])}
    expected = set(load_ocr_text_gate_contract().round1_enabled_query_ids)

    assert len(rows) == 25
    assert (
        actual
        == expected
        == {
            "query-p1-3-qa",
            "query-p1-4-kis",
            "query-p1-9-qa",
            "query-p1-12-kis",
            "query-p1-15-qa",
            "query-p1-17-qa",
            "query-p1-23-kis",
        }
    )
    assert len(actual) == 7
    assert len(rows) - len(actual) == 18
    assert "query-p1-13-kis" not in actual


def test_false_positive_boundaries_do_not_activate_the_gate() -> None:
    for query_vi in ("dùng máy quay ghi hình", "tình huống nghiêm trọng", "hình ảnh giáo viên"):
        assert is_text_bearing_query(query_vi) is False


def test_normalization_is_nfc_collapsed_and_case_insensitive() -> None:
    assert normalize_query_vi("  GIA\u0301   HIỂN THỊ  ") == "giá hiển thị"
    assert is_text_bearing_query("  GIA\u0301   HIỂN THỊ  ") is True


def test_frontend_consumer_is_generated_from_the_same_canonical_contract() -> None:
    assert FRONTEND_CONTRACT_PATH.read_text(encoding="utf-8") == render_typescript_contract()


def test_ocr_query_focus_uses_the_same_gate_and_keeps_q12s_rare_term() -> None:
    query = (
        "Bốn tài xế đứng trong trạm xăng. Trước đó một người đậy nắp bình. "
        "Có thông tin về giá dầu mazut được hiển thị trong khung hình."
    )

    assert ocr_query_text(query) == (
        "có thông tin về giá dầu mazut được hiển thị trong khung hình."
    )
    assert ocr_query_text("hình ảnh giáo viên") == "hình ảnh giáo viên"
