"""Tests for W2 Vietnamese query expansion utility."""

import pathlib
import re

from backend.utils.translation import (
    _dedupe_or_phrases,
    extract_ocr_keywords,
    generate_query_variants,
    translate_vi_to_en,
)


def test_required_smoke_cases() -> None:
    assert translate_vi_to_en("xe máy đỏ") == "red motorbike"
    assert {"red motorbike", "red motorcycle", "red scooter"}.issubset(
        set(generate_query_variants("xe máy đỏ"))
    )
    assert "Ha Giang" in translate_vi_to_en("đường đèo Hà Giang")
    assert extract_ocr_keywords("biển UBND") == ["UBND"]
    assert translate_vi_to_en("3 người mặc áo xanh") == "three people wearing blue shirts"


def test_no_decomposed_vietnamese_fragments() -> None:
    assert translate_vi_to_en("các con chó mèo") == "cats and dogs"
    assert translate_vi_to_en("biển hiệu UBND phường 5 màu đỏ") == "red UBND ward 5 sign"
    assert translate_vi_to_en("ô tô quan sát mặt tiền nhà") == "car near house facade"


def test_no_accent_vietnamese_queries_are_supported() -> None:
    assert translate_vi_to_en("xe do chay nhanh giua cac toa nha cao tang tai Sai Gon") == (
        "red vehicle riding fast among high-rise buildings in Saigon"
    )
    assert translate_vi_to_en("bien hieu UBND phuong 5 mau do") == "red UBND ward 5 sign"
    assert translate_vi_to_en("o to quan sat mat tien nha") == "car near house facade"


def test_ocr_cue_does_not_over_extract_context() -> None:
    assert extract_ocr_keywords("khung hình có chữ Vietnam hoặc Vietnamese trong bản tin") == [
        "Vietnam",
        "Vietnamese",
    ]


def test_generic_or_dedupe_for_romanized_places() -> None:
    assert (
        translate_vi_to_en("khung hình có chữ Mũi Né hoặc Mui Ne") == "frame containing text Mui Ne"
    )
    assert (
        translate_vi_to_en("khung hình có chữ Hội An hoặc Hoi An") == "frame containing text Hoi An"
    )
    assert (
        translate_vi_to_en("khung hình có chữ Saigon hoặc Sài Gòn")
        == "frame containing text Saigon"
    )
    assert _dedupe_or_phrases("Hanoi or Hanoi") == "Hanoi"


def test_regex_escape_bytes_are_not_control_characters() -> None:
    data = pathlib.Path("backend/utils/translation.py").read_bytes()
    control_bytes = [
        byte for byte in data if byte < 9 or 9 < byte < 10 or 10 < byte < 13 or 13 < byte < 32
    ]
    assert control_bytes == []


def test_compound_phrase_translation_carryover() -> None:
    """LLM-P2-2: verify 5 new compound phrases translate correctly (longest-first)."""
    assert translate_vi_to_en("chất độc màu da cam") == "agent orange"
    assert translate_vi_to_en("chất độc da cam") == "agent orange"
    assert translate_vi_to_en("cựu chiến binh") == "veteran"
    assert translate_vi_to_en("cựu binh") == "veteran"
    assert translate_vi_to_en("sau khi") == "after"


def test_variants_are_three_to_five_and_clean() -> None:
    queries = [
        "các con chó mèo",
        "khung hình có chữ Vietnam hoặc Vietnamese trong bản tin",
        "xe đỏ chạy nhanh",
        "xe máy chạy nhanh giữa các tòa nhà cao tầng tại Sài Gòn",
    ]
    bad_patterns = [
        r"\bph\s+ng\b",
        r"\bt\s+a\s+nh\b",
        r"\bm\s+t\s+ti\s+n\s+nh\b",
        r"\bcon\s+ch\s+m\s+o\b",
    ]
    for query in queries:
        variants = generate_query_variants(query)
        assert 3 <= len(variants) <= 5
        for variant in variants:
            assert all(re.search(pattern, variant.lower()) is None for pattern in bad_patterns)
