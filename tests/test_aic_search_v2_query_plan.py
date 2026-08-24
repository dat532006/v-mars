"""Phase 1A Query Plan Envelope contract tests."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from collections import OrderedDict
from copy import deepcopy

import pytest

from backend.aic.search_v2.query_plan import (
    EMPTY_SOURCE,
    INVALID_QUERY_ID,
    INVALID_QUERY_TYPE,
    INVALID_SOURCE_SHA256,
    QueryPlanEnvelopeV1,
    QueryPlanValidationError,
    build_query_plan,
    canonical_json_bytes,
    canonical_payload_sha256,
    validate_query_plan_envelope_v1,
)


def _source_sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _build(text: str, *, query_id: str = "query-p1-1-kis", query_type: str = "kis"):
    return build_query_plan(
        query_id=query_id,
        query_type=query_type,
        source_text=text,
        source_sha256=_source_sha(text),
    )


def _mutated_record(plan, mutate):
    record = deepcopy(plan.to_record())
    mutate(record)
    record["canonical_digest"] = canonical_payload_sha256(record)
    return record


def test_exact_vietnamese_text_span_and_excerpt_hash() -> None:
    text = "Cảnh quay: cô bé đội nón đỏ, đứng cạnh hồ sen!"
    plan = _build(text)

    assert plan.status == "complete"
    assert plan.raw_only is True
    assert plan.schema_version == 1
    assert plan.span_unit == "unicode_codepoint_v1"
    assert plan.structurer_version == "raw-envelope-v1"
    assert plan.warnings == ()
    assert len(plan.clues) == 1
    clue = plan.clues[0]
    assert clue.clue_id == "raw-1"
    assert clue.clue_text == text
    assert clue.source_span == (0, len(text))
    assert text[slice(*clue.source_span)] == clue.clue_text
    assert clue.excerpt_sha256 == _source_sha(text)
    assert clue.required is True
    assert clue.origin == "raw_source"


def test_nfc_and_decomposed_combining_text_remain_distinct() -> None:
    precomposed = "Cà phê ở Huế"
    decomposed = "Ca\u0300 phe\u0302 o\u031b Hue\u0301"

    nfc_plan = _build(precomposed, query_id="query-nfc-kis")
    nfd_plan = _build(decomposed, query_id="query-nfd-kis")

    assert nfc_plan.source_text == precomposed
    assert nfd_plan.source_text == decomposed
    assert nfc_plan.clues[0].clue_text != nfd_plan.clues[0].clue_text
    assert nfc_plan.clues[0].excerpt_sha256 != nfd_plan.clues[0].excerpt_sha256
    assert nfd_plan.clues[0].source_span == (0, len(decomposed))


def test_non_bmp_span_uses_python_unicode_code_points_not_utf16_units() -> None:
    text = "Mở đầu 🐉 rồi kết thúc 🎬."
    plan = _build(text)
    utf16_units = len(text.encode("utf-16-le")) // 2

    assert len(text) < utf16_units
    assert plan.clues[0].source_span == (0, len(text))
    assert plan.clues[0].source_span[1] != utf16_units


@pytest.mark.parametrize(
    "text",
    [
        "Dòng một.\nDòng hai.\n",
        "Dòng một.\r\nDòng hai.\r\n",
    ],
)
def test_multiline_newlines_round_trip_exactly(text: str) -> None:
    plan = _build(text)
    assert plan.source_text == text
    assert plan.clues[0].clue_text == text
    assert plan.to_record()["source_text"] == text


def test_leading_and_trailing_whitespace_is_inside_nonempty_raw_clue() -> None:
    text = "  Câu hỏi nguyên bản.\r\n  "
    plan = _build(text)
    assert plan.status == "complete"
    assert plan.source_text == text
    assert plan.clues[0].clue_text == text
    assert plan.clues[0].source_span == (0, len(text))


@pytest.mark.parametrize(
    "mutation,match",
    [
        (lambda r: r["clues"][0].update(source_span=[-1, 2]), "outside"),
        (lambda r: r["clues"][0].update(source_span=[0, 999]), "outside"),
        (lambda r: r["clues"][0].update(source_span=[4, 2]), "outside"),
        (lambda r: r["clues"][0].update(clue_text="khác"), "does not reproduce"),
        (lambda r: r["clues"][0].update(excerpt_sha256="0" * 64), "excerpt_sha256"),
    ],
)
def test_invalid_span_clue_or_excerpt_is_rejected_loudly(mutation, match: str) -> None:
    record = _mutated_record(_build("Một câu hợp lệ."), mutation)
    with pytest.raises(QueryPlanValidationError, match=match):
        validate_query_plan_envelope_v1(record)


@pytest.mark.parametrize("text", ["", "   \t\r\n"])
def test_empty_or_whitespace_only_source_returns_failed_raw_only(text: str) -> None:
    plan = build_query_plan(
        query_id="query-p1-1-kis",
        query_type="kis",
        source_text=text,
        source_sha256=_source_sha(text),
    )
    assert plan.status == "failed"
    assert plan.raw_only is True
    assert plan.clues == ()
    assert plan.warnings == (EMPTY_SOURCE,)
    plan.validate()


@pytest.mark.parametrize(
    "kwargs,code",
    [
        ({"query_id": ""}, INVALID_QUERY_ID),
        ({"query_id": None}, INVALID_QUERY_ID),
        ({"query_type": "KIS"}, INVALID_QUERY_TYPE),
        ({"query_type": "other"}, INVALID_QUERY_TYPE),
        ({"source_sha256": "A" * 64}, INVALID_SOURCE_SHA256),
        ({"source_sha256": "abc"}, INVALID_SOURCE_SHA256),
    ],
)
def test_invalid_identity_type_or_sha_returns_stable_failed_plan(kwargs, code: str) -> None:
    text = "Một câu hợp lệ."
    values = {
        "query_id": "query-p1-1-kis",
        "query_type": "kis",
        "source_text": text,
        "source_sha256": _source_sha(text),
    }
    values.update(kwargs)
    plan = build_query_plan(**values)

    assert plan.status == "failed"
    assert plan.raw_only is True
    assert plan.clues == ()
    assert plan.warnings == (code,)
    plan.validate()


def test_multiple_invalid_inputs_have_stable_warning_order() -> None:
    plan = build_query_plan(query_id=None, query_type="bad", source_text=None, source_sha256="BAD")
    assert plan.warnings == (
        INVALID_QUERY_ID,
        INVALID_QUERY_TYPE,
        INVALID_SOURCE_SHA256,
        EMPTY_SOURCE,
    )
    plan.validate()


def test_digest_and_canonical_bytes_are_deterministic() -> None:
    text = "Câu hỏi có dấu và emoji 🐉."
    first = _build(text)
    second = _build(text)

    assert first == second
    assert first.canonical_digest == second.canonical_digest
    assert first.canonical_bytes() == second.canonical_bytes()
    assert (
        first.canonical_digest
        == hashlib.sha256(first.canonical_bytes(include_digest=False)).hexdigest()
    )


def test_object_key_insertion_order_cannot_change_canonical_bytes_or_digest() -> None:
    left = OrderedDict([("z", "cuối"), ("a", "đầu"), ("nested", {"b": 2, "a": 1})])
    right = OrderedDict([("nested", {"a": 1, "b": 2}), ("a", "đầu"), ("z", "cuối")])

    assert canonical_json_bytes(left) == canonical_json_bytes(right)
    assert (
        hashlib.sha256(canonical_json_bytes(left)).digest()
        == hashlib.sha256(canonical_json_bytes(right)).digest()
    )


def test_canonical_serialization_is_compact_utf8_not_ascii_escaped() -> None:
    plan = _build("Tiếng Việt 🐉")
    encoded = plan.canonical_bytes()
    decoded = encoded.decode("utf-8")

    assert "Tiếng Việt" in decoded
    assert "🐉" in decoded
    assert "\\u" not in decoded
    assert b'": ' not in encoded
    assert b", " not in encoded
    assert json.loads(encoded) == plan.to_record()


def test_digest_excludes_only_canonical_digest() -> None:
    plan = _build("Nguồn bất biến.")
    record = plan.to_record()
    replaced_digest = dict(record, canonical_digest="f" * 64)
    assert canonical_payload_sha256(record) == canonical_payload_sha256(replaced_digest)

    for field, replacement in (
        ("query_id", "query-other-kis"),
        ("source_text", "Nguồn đã đổi."),
        ("warnings", ["SOME_WARNING"]),
        ("clues", []),
    ):
        changed = deepcopy(record)
        changed[field] = replacement
        assert canonical_payload_sha256(changed) != plan.canonical_digest


def test_noncanonical_digest_and_failed_plan_with_clues_are_rejected() -> None:
    plan = _build("Một câu hợp lệ.")
    bad_digest = plan.to_record()
    bad_digest["canonical_digest"] = "0" * 64
    with pytest.raises(QueryPlanValidationError, match="canonical_digest"):
        QueryPlanEnvelopeV1.from_record(bad_digest)

    failed = build_query_plan(
        query_id="",
        query_type="kis",
        source_text="Một câu hợp lệ.",
        source_sha256=_source_sha("Một câu hợp lệ."),
    )
    failed_with_clue = failed.to_record()
    failed_with_clue["clues"] = plan.to_record()["clues"]
    failed_with_clue["canonical_digest"] = canonical_payload_sha256(failed_with_clue)
    with pytest.raises(QueryPlanValidationError, match="failed plan must not carry clues"):
        QueryPlanEnvelopeV1.from_record(failed_with_clue)


@pytest.mark.parametrize(
    "field,value,match",
    [
        ("schema_version", 2, "schema_version"),
        ("span_unit", "utf16_code_unit", "span_unit"),
        ("structurer_version", "semantic-v1", "structurer_version"),
        ("raw_only", False, "raw_only"),
    ],
)
def test_unsupported_contract_versions_units_and_modes_are_rejected(
    field: str, value, match: str
) -> None:
    record = _mutated_record(_build("Một câu hợp lệ."), lambda r: r.update({field: value}))
    with pytest.raises(QueryPlanValidationError, match=match):
        QueryPlanEnvelopeV1.from_record(record)


def test_duplicate_clue_ids_are_rejected_before_digest_acceptance() -> None:
    record = _mutated_record(
        _build("Một câu hợp lệ."),
        lambda r: r["clues"].append(deepcopy(r["clues"][0])),
    )
    with pytest.raises(QueryPlanValidationError, match="duplicate clue_id"):
        QueryPlanEnvelopeV1.from_record(record)


@pytest.mark.parametrize("query_type", ["kis", "qa", "trake"])
def test_all_official_query_types_share_the_same_envelope(query_type: str) -> None:
    plan = _build(
        f"Nội dung nguyên bản cho {query_type}.",
        query_id=f"query-p1-1-{query_type}",
        query_type=query_type,
    )
    assert plan.status == "complete"
    assert plan.query_type == query_type
    assert [clue.clue_id for clue in plan.clues] == ["raw-1"]
    assert plan.clues[0].origin == "raw_source"


def test_package_import_does_not_import_service_api_ocr_or_model_modules() -> None:
    script = """
import json
import sys
import backend.aic.search_v2
forbidden = [
    name for name in sys.modules
    if name in {"torch", "numpy"}
    or name.startswith("backend.api")
    or name.startswith("backend.aic.service")
    or name.startswith("backend.aic.ocr")
]
print(json.dumps(sorted(forbidden)))
"""
    completed = subprocess.run(
        [sys.executable, "-c", script],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert json.loads(completed.stdout) == []


@pytest.mark.parametrize(
    "left_id,right_id,text",
    [
        (
            "query-r2-3-qa",
            "query-r2-4-qa",
            "Thông tin địa điểm được ghi bằng chữ màu xanh lá cây.",
        ),
        (
            "query-p1-8-kis",
            "query-p1-14-kis",
            "Người đầu bếp sắp xếp các nguyên liệu xen kẽ quanh đĩa.",
        ),
    ],
)
def test_duplicate_dataset_texts_remain_independent_source_records(
    left_id: str, right_id: str, text: str
) -> None:
    left = _build(text, query_id=left_id)
    right = _build(text, query_id=right_id)

    assert left.query_id != right.query_id
    assert left.source_text == right.source_text
    assert left.clues[0].clue_text == right.clues[0].clue_text
    assert left.canonical_digest != right.canonical_digest


def test_missing_r1_old_numbering_is_not_synthesized() -> None:
    source_ids = ("query-r1-old-1-kis", "query-r1-old-2-kis", "query-r1-old-4-trake")
    plans = [_build(f"Nguồn {query_id}.", query_id=query_id) for query_id in source_ids]

    assert tuple(plan.query_id for plan in plans) == source_ids
    assert all(tuple(clue.clue_id for clue in plan.clues) == ("raw-1",) for plan in plans)
    assert all("query-r1-old-3" not in plan.canonical_bytes().decode("utf-8") for plan in plans)
