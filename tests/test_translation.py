"""Tests for W2 Vietnamese query expansion utility."""

import re

from backend.utils.translation import (
    extract_ocr_keywords,
    generate_query_variants,
    translate_vi_to_en,
)

_VI_RE = re.compile(
    r"[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệ"
    r"ìíỉĩịòóỏõọôồốổỗộơờớởỡợ"
    r"ùúủũụưừứửữựỳýỷỹỵđ]",
    re.IGNORECASE,
)


def test_red_motorbike_variants() -> None:
    variants = generate_query_variants("xe máy đỏ")
    assert "red motorbike" in variants
    assert "red motorcycle" in variants
    assert "red scooter" in variants
    assert len(variants) <= 5


def test_ocr_ubnd_preserved() -> None:
    assert "UBND" in extract_ocr_keywords("người phụ nữ đứng trước biển UBND")
    assert translate_vi_to_en("biển UBND") == "UBND sign"


def test_three_people_blue_shirts() -> None:
    query_en = translate_vi_to_en("3 người mặc áo xanh")
    assert query_en == "three people wearing blue shirts"
    assert len(generate_query_variants("3 người mặc áo xanh", query_en)) >= 3


def test_title_case_ocr_after_cue() -> None:
    keywords = extract_ocr_keywords("khung hình có chữ Vietnam hoặc Vietnamese")
    assert "Vietnam" in keywords
    assert "Vietnamese" in keywords


def test_fallback_has_no_residual_vietnamese() -> None:
    query_en = translate_vi_to_en("đường đèo Hà Giang với núi đá và xe máy đi trên đường")
    assert not _VI_RE.search(query_en)
    assert "Ha Giang" in query_en
