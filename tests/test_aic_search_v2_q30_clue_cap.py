"""Focused Round 2 q30 clue-cap regression and losslessness checks."""

from __future__ import annotations

import hashlib
import inspect
import json
from pathlib import Path

import backend.aic.search_v2.semantic_structurer as structurer_module
from backend.aic.search_v2.execution_budget import REQUIRED_CLUES_EXCEED_CAP
from backend.aic.search_v2.runtime import build_search_v2_pipeline

R2_FIXTURE = Path(__file__).parent / "fixtures" / "aic_r2_silver_gt_v1.jsonl"
Q30_SHA256 = "56ecbc4fa75371ab17656d7b5e52e60e985d8cdec0c5205d1a0b3cdd90860887"


def _q30() -> dict:
    return json.loads(R2_FIXTURE.read_text(encoding="utf-8").splitlines()[29])


def _pipeline(text: str, *, query_id: str = "query-p2-30-qa"):
    return build_search_v2_pipeline(query_id=query_id, query_type="qa", source_text=text)


def test_exact_q30_reproduces_the_prior_refusal_without_transition_coalescing(
    monkeypatch,
) -> None:
    row = _q30()
    monkeypatch.setattr(
        structurer_module,
        "_coalesce_repeated_qa_transitions",
        lambda _text, blocks: blocks,
    )

    prior = _pipeline(row["query"]["text"])

    assert len(prior.source_plan.semantic_clues) == 5
    assert all(clue.required for clue in prior.source_plan.semantic_clues)
    assert prior.execution_plan.status == "refused"
    assert prior.execution_plan.stop_reasons == (REQUIRED_CLUES_EXCEED_CAP,)


def test_q30_is_losslessly_coalesced_within_the_locked_three_clue_budget() -> None:
    row = _q30()
    text = row["query"]["text"]
    pipeline = _pipeline(text)
    clues = pipeline.source_plan.semantic_clues

    assert hashlib.sha256(text.encode("utf-8")).hexdigest() == Q30_SHA256
    assert row["query"]["sha256"] == Q30_SHA256
    assert pipeline.source_plan.base_plan.source_text == text
    assert pipeline.source_plan.base_plan.source_sha256 == Q30_SHA256
    assert pipeline.source_plan.base_plan.clues[0].source_span == (0, len(text))
    assert pipeline.source_plan.base_plan.clues[0].clue_text == text

    assert [clue.source_span for clue in clues] == [(0, 66), (67, 281), (282, 298)]
    assert [clue.required for clue in clues] == [True, True, True]
    assert [clue.temporal_role for clue in clues] == ["none", "event", "none"]
    assert [constraint.source_span for constraint in clues[1].constraints] == [
        (67, 73),
        (167, 173),
        (205, 211),
    ]
    assert all(
        text[start:end] == clue.clue_text for clue in clues for start, end in [clue.source_span]
    )
    covered = {offset for clue in clues for offset in range(*clue.source_span)}
    assert all(offset in covered or character.isspace() for offset, character in enumerate(text))

    assert pipeline.budget_profile.max_clues == 3
    assert pipeline.execution_plan.status == "complete"
    assert REQUIRED_CLUES_EXCEED_CAP not in pipeline.execution_plan.stop_reasons
    assert pipeline.execution_plan.usage_upper_bounds.planned_clue_count == 3
    assert pipeline.execution_plan.usage_upper_bounds.planned_visual_calls == 9
    assert pipeline.execution_plan.usage_upper_bounds.planned_optional_calls == 0
    assert pipeline.execution_plan.usage_upper_bounds.planned_retrieval_calls == 9
    assert pipeline.execution_plan.usage_upper_bounds.returned_row_upper_bound == 900


def test_genuinely_over_cap_mixed_transition_query_still_fails_closed() -> None:
    text = (
        "Cảnh mở đầu. Sau đó cảnh thứ hai. Ngay sau cảnh thứ ba. "
        "Đoạn clip kết thúc bằng cảnh thứ tư. Hỏi vật thể là gì?"
    )
    pipeline = _pipeline(text, query_id="synthetic-over-cap-qa")

    assert len(pipeline.source_plan.semantic_clues) == 5
    assert pipeline.execution_plan.status == "refused"
    assert pipeline.execution_plan.stop_reasons == (REQUIRED_CLUES_EXCEED_CAP,)


def test_q30_resolution_contains_no_query_specific_identity_gate() -> None:
    implementation = inspect.getsource(structurer_module._coalesce_repeated_qa_transitions)

    assert "q30" not in implementation.lower()
    assert "query-p2-30" not in implementation
    assert Q30_SHA256 not in implementation
