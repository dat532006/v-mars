"""Tests for W2 Vietnamese query expansion utility."""

from backend.utils.translation import (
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


def test_no_accent_vietnamese_residual_tokens_are_guarded() -> None:
    assert translate_vi_to_en("xe đỏ chạy nhanh") == "red vehicle riding fast"
    assert (
        translate_vi_to_en("xe máy chạy nhanh giữa các tòa nhà cao tầng tại Sài Gòn")
        == "motorbike riding fast among high-rise buildings in Saigon"
    )


def test_ocr_cue_does_not_over_extract_context() -> None:
    assert extract_ocr_keywords("khung hình có chữ Vietnam hoặc Vietnamese trong bản tin") == [
        "Vietnam",
        "Vietnamese",
    ]


def test_generic_or_dedupe_for_romanized_places() -> None:
    assert translate_vi_to_en("khung hình có chữ Mũi Né hoặc Mui Ne") == "frame containing text Mui Ne"
    assert translate_vi_to_en("khung hình có chữ Hội An hoặc Hoi An") == "frame containing text Hoi An"
    assert translate_vi_to_en("khung hình có chữ Saigon hoặc Sài Gòn") == "frame containing text Saigon"


def test_variants_are_three_to_five_and_clean() -> None:
    queries = [
        "các con chó mèo",
        "khung hình có chữ Vietnam hoặc Vietnamese trong bản tin",
        "xe đỏ chạy nhanh",
        "xe máy chạy nhanh giữa các tòa nhà cao tầng tại Sài Gòn",
    ]
    for query in queries:
        variants = generate_query_variants(query)
        assert 3 <= len(variants) <= 5
        assert all("ph ng" not in variant and "t a" not in variant for variant in variants)
