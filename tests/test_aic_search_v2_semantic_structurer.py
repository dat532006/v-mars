"""Phase 1B lossless semantic structurer contract and golden tests."""

from __future__ import annotations

import hashlib
import json
from collections import Counter, OrderedDict
from copy import deepcopy
from pathlib import Path

import pytest

import backend.aic.search_v2.semantic_structurer as structurer_module
from backend.aic.search_v2.query_plan import (
    QueryPlanEnvelopeV2,
    QueryPlanValidationError,
    build_query_plan,
    canonical_payload_sha256,
)
from backend.aic.search_v2.semantic_structurer import (
    Phase1BInputError,
    structure_query_plan,
)

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "aic_search_v2_phase1b_structure_v1.jsonl"
APPROVED_FIXTURE_SHA256 = "bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11"


def _fixture_rows() -> list[dict]:
    return [json.loads(line) for line in FIXTURE_PATH.read_text(encoding="utf-8").splitlines()]


FIXTURE_ROWS = _fixture_rows()
FIXTURES_BY_ID = {row["fixture_id"]: row for row in FIXTURE_ROWS}
RUNTIME_GOLDEN_ROWS = [
    row
    for row in FIXTURE_ROWS
    if row["fixture_class"]
    in {"current_year_core_candidate", "synthetic_contract_edge", "synthetic_rule_contract_edge"}
]
INPUT_CONTRACT_ROWS = [
    row for row in FIXTURE_ROWS if row["fixture_class"] == "synthetic_input_contract_edge"
]


def _source_sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _build(
    text: str,
    *,
    query_id: str = "synthetic-test-kis",
    query_type: str = "kis",
    source_sha256: str | None = None,
):
    return build_query_plan(
        query_id=query_id,
        query_type=query_type,
        source_text=text,
        source_sha256=source_sha256 or _source_sha(text),
    )


def _build_fixture_base(row: dict):
    return _build(
        row["exact_source_text"],
        query_id=row["source_query_id"],
        query_type=row["input_query_type"],
        source_sha256=row["source_sha256"],
    )


def _runtime_expected_clues(row: dict) -> list[dict]:
    clues: list[dict] = []
    for expected_clue in row["expected_semantic_clues"]:
        clue = {
            "clue_id": expected_clue["clue_id"],
            "clue_text": expected_clue["clue_text"],
            "source_span": [
                expected_clue["source_span_start"],
                expected_clue["source_span_end"],
            ],
            "excerpt_sha256": expected_clue["excerpt_sha256"],
            "required": expected_clue["required"],
            "temporal_role": expected_clue["temporal_role"],
            "constraints": [],
            "parser_confidence": expected_clue["parser_confidence"],
            "warnings": expected_clue["warnings"],
        }
        for expected_constraint in expected_clue["constraints"]:
            clue["constraints"].append(
                {
                    "constraint_id": expected_constraint["constraint_id"],
                    "kind": expected_constraint["kind"],
                    "operator": expected_constraint["operator"],
                    "value_text": expected_constraint["value_text"],
                    "source_span": [
                        expected_constraint["source_span_start"],
                        expected_constraint["source_span_end"],
                    ],
                    "excerpt_sha256": expected_constraint["excerpt_sha256"],
                }
            )
        clues.append(clue)
    return clues


def test_promoted_fixture_hash_counts_and_authority_tiers_are_exact() -> None:
    assert hashlib.sha256(FIXTURE_PATH.read_bytes()).hexdigest() == APPROVED_FIXTURE_SHA256
    assert len(FIXTURE_ROWS) == 35
    assert Counter(row["fixture_class"] for row in FIXTURE_ROWS) == {
        "current_year_core_candidate": 11,
        "synthetic_contract_edge": 5,
        "synthetic_contract_validator_edge": 1,
        "synthetic_rule_contract_edge": 9,
        "synthetic_input_contract_edge": 3,
        "historical_reference": 6,
    }
    current_year = [
        row for row in FIXTURE_ROWS if row["fixture_class"] == "current_year_core_candidate"
    ]
    assert Counter(row["expected_plan_status"] for row in current_year) == {
        "complete": 6,
        "partial": 5,
    }


@pytest.mark.parametrize(
    "row",
    RUNTIME_GOLDEN_ROWS,
    ids=[row["fixture_id"] for row in RUNTIME_GOLDEN_ROWS],
)
def test_runtime_authority_fixture_is_exact(row: dict) -> None:
    base_plan = _build_fixture_base(row)
    result = structure_query_plan(base_plan)
    record = result.to_record()

    assert record["base_plan"] == base_plan.to_record()
    assert record["schema_version"] == 2
    assert record["semantic_structure_version"] == "lossless-semantic-v1"
    assert record["status"] == row["expected_plan_status"]
    assert record["raw_only"] is row["expected_raw_only"]
    assert record["semantic_clues"] == _runtime_expected_clues(row)
    assert record["warnings"] == row["expected_warnings"]
    assert (
        record["canonical_digest"]
        == hashlib.sha256(result.canonical_bytes(include_digest=False)).hexdigest()
    )
    result.validate()

    source_text = base_plan.source_text
    for clue in record["semantic_clues"]:
        start, end = clue["source_span"]
        assert source_text[start:end] == clue["clue_text"]
        assert clue["excerpt_sha256"] == _source_sha(clue["clue_text"])
        assert clue["warnings"] == []
        for constraint in clue["constraints"]:
            constraint_start, constraint_end = constraint["source_span"]
            assert source_text[constraint_start:constraint_end] == constraint["value_text"]
            assert constraint["excerpt_sha256"] == _source_sha(constraint["value_text"])


@pytest.mark.parametrize(
    "row",
    INPUT_CONTRACT_ROWS,
    ids=[row["fixture_id"] for row in INPUT_CONTRACT_ROWS],
)
def test_input_contract_fixture_has_exact_no_v2_or_failed_v2_outcome(row: dict) -> None:
    expected = row["expected_outcome"]
    if expected["outcome_kind"] == "INVALID_INPUT":
        with pytest.raises(Phase1BInputError) as raised:
            structure_query_plan(row["phase1a_input"])
        assert raised.value.code == "INVALID_BASE_PLAN"
        assert expected == {
            "outcome_kind": "INVALID_INPUT",
            "error_code": "INVALID_BASE_PLAN",
            "v2_record_expected": False,
            "v2_canonical_bytes": "NOT_APPLICABLE",
            "v2_digest": "NOT_APPLICABLE",
        }
    else:
        result = structure_query_plan(row["phase1a_input"])
        assert result.to_record() == expected["v2_record"]
        assert (
            result.canonical_digest
            == "622ae02200c2512105b1aed0c74a23809ec142c8a8bb661df5f027199f52ca62"
        )


def test_validator_only_duplicate_text_fixture_accepts_distinct_spans_and_ids() -> None:
    row = FIXTURES_BY_ID["P1B-E006"]
    base_plan = _build_fixture_base({**row, "input_query_type": "kis"})
    record = {
        "schema_version": 2,
        "base_plan": base_plan.to_record(),
        "semantic_structure_version": "lossless-semantic-v1",
        "status": row["expected_plan_status"],
        "raw_only": row["expected_raw_only"],
        "semantic_clues": _runtime_expected_clues(row),
        "warnings": row["expected_warnings"],
    }
    record["canonical_digest"] = canonical_payload_sha256(record)
    loaded = QueryPlanEnvelopeV2.from_record(record)

    assert [clue.clue_text for clue in loaded.semantic_clues] == ["mèo", "mèo"]
    assert [clue.source_span for clue in loaded.semantic_clues] == [(0, 3), (4, 7)]
    assert structure_query_plan(base_plan).semantic_clues[0].clue_text == "mèo\nmèo"


def test_historical_rows_remain_non_current_authority_only() -> None:
    historical = [row for row in FIXTURE_ROWS if row["fixture_class"] == "historical_reference"]
    assert len(historical) == 6
    for row in historical:
        assert row["authority_scope"] == "architecture_stress_test_only"
        assert row["current_year_gt"] is False
        assert row["source_sha256"] is None
        assert row["expected_plan_status"] == "raw_only"
        assert row["expected_warnings"] == ["HISTORICAL_PATTERN_NOT_AUTHORIZED"]


@pytest.mark.parametrize(
    "text",
    ["abc.def", "abc. def", "abc.\r\ndef", "abc? def", "abc!def", "abc!", "abc?"],
)
def test_finite_sentence_terminator_matrix_keeps_one_exact_whole_source_clue(text: str) -> None:
    result = structure_query_plan(_build(text))
    assert result.status == "complete"
    assert len(result.semantic_clues) == 1
    assert result.semantic_clues[0].clue_text == text
    assert result.semantic_clues[0].source_span == (0, len(text))


@pytest.mark.parametrize(
    "text,clue_count,constraint_values",
    [
        ("ABC. Sau đó, cảnh mới.", 2, ["Sau đó"]),
        ("ABC. Sau đó cảnh mới.", 2, ["Sau đó"]),
        ("ABC. Sau đóX cảnh mới.", 1, []),
        ("ABC. sau đó, cảnh mới.", 1, ["sau đó"]),
        ("X Sau đó, cảnh mới.", 1, ["Sau đó"]),
        ("  Sau đó, cảnh mới.", 1, ["Sau đó"]),
        ("Sau đó,", 1, ["Sau đó"]),
        ("Sau đóX", 1, []),
        ("sau đó", 1, ["sau đó"]),
    ],
)
def test_prefix_boundaries_case_and_leading_whitespace_are_exact(
    text: str,
    clue_count: int,
    constraint_values: list[str],
) -> None:
    result = structure_query_plan(_build(text))
    assert len(result.semantic_clues) == clue_count
    assert [
        constraint.value_text for clue in result.semantic_clues for constraint in clue.constraints
    ] == constraint_values
    if text.startswith("  "):
        assert result.semantic_clues[0].clue_text.startswith("  ")
        assert result.semantic_clues[0].source_span[0] == 0


def test_h001_precedes_all_block_rules_and_never_resumes() -> None:
    initial = structure_query_plan(_build("Trước đó, cảnh cũ."))
    assert initial.status == "raw_only"
    assert initial.raw_only is True
    assert initial.semantic_clues == ()
    assert initial.warnings == ("AMBIGUOUS_TEMPORAL_LINK", "UNSTRUCTURED_SUFFIX")

    later = structure_query_plan(_build("ABC. Trước đó, cảnh cũ. Sau đó, cảnh mới."))
    assert later.status == "partial"
    assert [clue.clue_text for clue in later.semantic_clues] == ["ABC."]
    assert later.warnings == ("AMBIGUOUS_TEMPORAL_LINK", "UNSTRUCTURED_SUFFIX")


def test_whole_source_warnings_survive_hard_stop_and_are_plan_only() -> None:
    text = "ABC. Trước đó, cảnh của họ. Không tính bảng phụ, có bao nhiêu?"
    result = structure_query_plan(_build(text, query_type="qa"))
    assert result.warnings == (
        "AMBIGUOUS_TEMPORAL_LINK",
        "UNSUPPORTED_NEGATION_SCOPE",
        "UNRESOLVED_COREFERENCE",
        "UNSTRUCTURED_SUFFIX",
    )
    assert all(clue.warnings == () for clue in result.semantic_clues)


def test_single_terminal_qa_sentence_never_creates_an_empty_block() -> None:
    result = structure_query_plan(_build("Bao nhiêu người?", query_type="qa"))
    assert result.status == "complete"
    assert [clue.clue_text for clue in result.semantic_clues] == ["Bao nhiêu người?"]
    assert result.semantic_clues[0].temporal_role == "none"


def test_q16_trake_path_is_query_type_gated_and_keeps_three_exact_e_lines() -> None:
    row = FIXTURES_BY_ID["P1B-C007"]
    trake = structure_query_plan(_build_fixture_base(row))
    kis = structure_query_plan(
        _build(
            row["exact_source_text"],
            query_id=row["source_query_id"],
            query_type="kis",
            source_sha256=row["source_sha256"],
        )
    )

    assert len(trake.semantic_clues) == 3
    assert all(clue.clue_text.startswith(("E1 ", "E2 ", "E3 ")) for clue in trake.semantic_clues)
    assert trake.warnings == ("EXTERNAL_CONTEXT_EVENT_POLICY_REQUIRED",)
    assert len(kis.semantic_clues) == 1
    assert kis.semantic_clues[0].clue_text == row["exact_source_text"]


def test_source_sha256_remains_intake_lineage_not_decoded_text_hash() -> None:
    text = "Nội dung exact không đổi."
    intake_sha = "0" * 64
    base_plan = _build(text, source_sha256=intake_sha)
    result = structure_query_plan(base_plan)
    assert result.base_plan.source_sha256 == intake_sha
    assert result.base_plan.source_sha256 != _source_sha(text)
    assert result.semantic_clues[0].excerpt_sha256 == _source_sha(text)


def test_manually_overlapping_serialized_constraints_are_rejected() -> None:
    base = structure_query_plan(_build("Cảnh mở đầu. Ngay sau đó, cảnh mới."))
    record = deepcopy(base.to_record())
    record["semantic_clues"][1]["constraints"].append(
        {
            "constraint_id": "sem-002-k002",
            "kind": "temporal_marker",
            "operator": "after_marker",
            "value_text": "sau đó",
            "source_span": [18, 24],
            "excerpt_sha256": _source_sha("sau đó"),
        }
    )
    record["canonical_digest"] = canonical_payload_sha256(record)
    with pytest.raises(QueryPlanValidationError, match="overlap"):
        QueryPlanEnvelopeV2.from_record(record)


@pytest.mark.parametrize(
    "mutation,match",
    [
        (lambda record: record["warnings"].append("UNKNOWN_WARNING"), "unknown"),
        (lambda record: record.update(extra_field=True), "fields mismatch"),
        (
            lambda record: record["semantic_clues"][0]["constraints"].append(
                {
                    "constraint_id": "sem-001-k001",
                    "kind": "temporal_marker",
                    "operator": "before_marker",
                    "value_text": "ABC",
                    "source_span": [0, 3],
                    "excerpt_sha256": _source_sha("ABC"),
                }
            ),
            "unsupported operator",
        ),
    ],
)
def test_low_level_v2_validator_rejects_unknown_schema_data(mutation, match: str) -> None:
    record = structure_query_plan(_build("ABC.")).to_record()
    mutation(record)
    record["canonical_digest"] = canonical_payload_sha256(record)
    with pytest.raises(QueryPlanValidationError, match=match):
        QueryPlanEnvelopeV2.from_record(record)


def test_canonical_v2_bytes_and_digest_repeat_and_ignore_dict_insertion_order() -> None:
    base = _build("ABC. Sau đó, cảnh mới.")
    expected = structure_query_plan(base)
    reversed_mapping = OrderedDict(reversed(list(base.to_record().items())))

    for _ in range(100):
        repeated = structure_query_plan(reversed_mapping)
        assert repeated.to_record() == expected.to_record()
        assert repeated.canonical_bytes() == expected.canonical_bytes()
        assert repeated.canonical_digest == expected.canonical_digest
    decoded = expected.canonical_bytes().decode("utf-8")
    assert "Sau đó" in decoded
    assert "\\u" not in decoded


def test_constraint_matcher_registry_iteration_order_cannot_change_selection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    base = _build("Cảnh mở đầu. Ngay sau đó, cảnh mới.")
    expected = structure_query_plan(base)
    monkeypatch.setattr(
        structurer_module,
        "_TEMPORAL_LITERAL_REGISTRY",
        tuple(reversed(structurer_module._TEMPORAL_LITERAL_REGISTRY)),
    )
    actual = structure_query_plan(base)
    assert actual.to_record() == expected.to_record()
    assert [
        constraint.value_text for clue in actual.semantic_clues for constraint in clue.constraints
    ] == ["Ngay sau"]
    assert actual.semantic_clues[1].constraints[0].constraint_id == "sem-002-k001"


def test_warning_detector_iteration_order_cannot_change_warning_bytes_or_digest(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    base = _build(
        "Cảnh trong đó có hai điểm. Không tính chú giải, trong đó có bao nhiêu điểm?",
        query_type="qa",
    )
    expected = structure_query_plan(base)
    monkeypatch.setattr(
        structurer_module,
        "_WHOLE_SOURCE_WARNING_DETECTORS",
        tuple(reversed(structurer_module._WHOLE_SOURCE_WARNING_DETECTORS)),
    )
    actual = structure_query_plan(base)
    assert actual.to_record() == expected.to_record()
    assert actual.warnings == ("UNSUPPORTED_NEGATION_SCOPE", "UNRESOLVED_COREFERENCE")


def test_internal_bug_propagates_instead_of_returning_base_or_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def explode(_source_text: str):
        raise RuntimeError("implementation bug")

    monkeypatch.setattr(structurer_module, "_generic_blocks", explode)
    with pytest.raises(RuntimeError, match="implementation bug"):
        structure_query_plan(_build("ABC."))
