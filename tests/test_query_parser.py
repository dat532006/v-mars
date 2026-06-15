"""Tests for W3 QueryPlan parser."""

from backend.search.query_parser import build_search_payload, parse_query

EXPECTED_TYPES = [
    ("xe máy đỏ", "object", "frame"),
    ("biển hiệu UBND phường 5 màu đỏ", "mixed", "frame"),
    ("khung hình có chữ Vietnam hoặc Vietnamese trong bản tin", "mixed", "frame"),
    ("người nói về biến đổi khí hậu", "asr", "frame"),
    ("ai đang phát biểu trong video", "mixed", "text"),
    ("khi xe đỏ chạy qua tòa nhà cao tầng", "mixed", "segment"),
    ("tìm frame có 3 người mặc áo xanh", "mixed", "frame"),
    ("video nào có cảnh chợ truyền thống Việt Nam", "kis", "frame"),
    ("ở đâu có vịnh Hạ Long", "qa", "text"),
    ("chuỗi cảnh xe di chuyển trên đường núi", "temporal", "segment"),
    ("logo VTV xuất hiện trên bản tin", "ocr", "frame"),
    ("một chiếc ô tô ở sát cửa hàng hoặc mặt tiền nhà", "object", "frame"),
    ("đường đèo Hà Giang", "visual", "frame"),
    ("ba người mặc áo xanh đứng trước biển UBND", "mixed", "frame"),
    ("nghe thấy âm thanh lễ hội", "asr", "frame"),
    ("khung hình nào có text PBS", "mixed", "frame"),
    ("bao nhiêu người xuất hiện trong cảnh", "qa", "text"),
    ("sau khi thuyền đi qua mặt nước", "temporal", "segment"),
    ("VinFast VF9 màu trắng được trưng bày", "mixed", "frame"),
    ("cảnh phong cảnh du lịch ngắn", "visual", "frame"),
]


EXPECTED_SCHEMA = {
    "original_query",
    "query_vi",
    "query_en",
    "query_variants",
    "query_variants_en",
    "ocr_keywords",
    "asr_keywords",
    "objects",
    "object_counts",
    "attributes",
    "scene",
    "action",
    "temporal_hint",
    "query_type",
    "answer_mode",
    "scope_id",
    "search_strategy",
    "parse_method",
    "parse_warnings",
}


def test_parse_query_schema_and_type_accuracy() -> None:
    correct = 0
    for query, expected_type, expected_mode in EXPECTED_TYPES:
        plan = parse_query(query, scope_id="sample_v001")
        assert set(plan) == EXPECTED_SCHEMA
        assert plan["original_query"] == query
        assert plan["query_vi"] == query
        assert plan["query_en"]
        assert 1 <= len(plan["query_variants"]) <= 5
        assert 1 <= len(plan["query_variants_en"]) <= 5
        assert plan["query_variants_en"][0] == plan["query_en"]
        assert plan["scope_id"] == "sample_v001"
        assert plan["parse_method"] == "regex_fallback"
        assert plan["answer_mode"] == expected_mode
        if plan["query_type"] == expected_type:
            correct += 1
    assert correct == len(EXPECTED_TYPES)


def test_ocr_keywords_and_objects_are_extracted() -> None:
    plan = parse_query("có 3 người mặc áo xanh đứng trước biển hiệu UBND")
    assert plan["query_type"] == "mixed"
    assert plan["ocr_keywords"] == ["UBND"]
    assert "person" in plan["objects"]
    assert plan["object_counts"]["person"] == 3
    assert plan["attributes"]["color"] == "blue"
    assert plan["search_strategy"]["boost_ocr"] == 1.5


def test_build_search_payload_matches_w2_handoff_fields() -> None:
    payload = build_search_payload("biển hiệu UBND phường 5 màu đỏ", scope_id="all")
    assert payload["query_vi"] == "biển hiệu UBND phường 5 màu đỏ"
    assert payload["query_en"] == "red UBND ward 5 sign"
    assert payload["query_variants_en"][0] == payload["query_en"]
    assert payload["ocr_keywords"] == ["UBND"]
    assert payload["query_plan"]["scope_id"] == "all"


def test_residual_vietnamese_translation_adds_warning() -> None:
    plan = parse_query("xe máy chạy qua ngã tư ban đêm")
    assert "translation_degraded" in plan["parse_warnings"]


def test_temporal_strategy_and_hint_match_contract() -> None:
    plan = parse_query("sau khi thuyền đi qua mặt nước")
    assert plan["query_type"] == "temporal"
    assert plan["answer_mode"] == "segment"
    assert plan["temporal_hint"] == "sau khi thuyền đi qua mặt nước"
    assert plan["search_strategy"] == {
        "boost_visual": 1.0,
        "boost_ocr": 0.5,
        "boost_asr": 0.5,
        "boost_object": 0.5,
        "use_vlm_rerank": False,
    }


def test_object_map_only_emits_supported_detector_labels() -> None:
    from backend.search.query_parser_lexicon import (
        ABSTRACT_ALLOWED_OBJECT_LABELS,
        COCO_EMITTED_OBJECT_LABELS,
        OBJECT_MAP,
    )

    allowed = COCO_EMITTED_OBJECT_LABELS | ABSTRACT_ALLOWED_OBJECT_LABELS
    assert set(OBJECT_MAP.values()) <= allowed


def test_motorcycle_query_does_not_emit_generic_vehicle() -> None:
    plan = parse_query("xe máy màu đỏ")

    assert "motorcycle" in plan["objects"]
    assert "motorbike" not in plan["objects"]
    assert "vehicle" not in plan["objects"]


def test_person_gender_terms_map_to_supported_person_label() -> None:
    woman_plan = parse_query("một phụ nữ mặc áo đỏ")
    man_plan = parse_query("một nam giới đang phát biểu")

    assert "person" in woman_plan["objects"]
    assert "woman" not in woman_plan["objects"]
    assert "person" in man_plan["objects"]
    assert "man" not in man_plan["objects"]


def test_asr_keywords_emitted_and_empty_without_cue() -> None:
    # Câu có cue ASR → asr_keywords phải non-empty
    payload_cue = build_search_payload("nghe thấy nhắc đến chất độc da cam")
    assert payload_cue["asr_keywords"], (
        f"Expected non-empty asr_keywords, got {payload_cue['asr_keywords']!r}"
    )

    # Câu không có cue ASR → asr_keywords phải rỗng (không tokenize toàn câu)
    payload_no_cue = build_search_payload("xe máy màu đỏ chạy trên đường")
    assert payload_no_cue["asr_keywords"] == [], (
        f"Expected [] for no-cue query, got {payload_no_cue['asr_keywords']!r}"
    )
