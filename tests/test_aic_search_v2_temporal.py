"""Phase 4 coarse typed temporal reasoning tests (G-4.1 ... G-4.8).

These run against the real Phase 1C fixture queries so a regression shows up
against the same q12/q16/q22/q24 clue shapes Phase 3 was promoted on, rather
than against invented toy semantics.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from pathlib import Path

import pytest

from backend.aic.corpus import CorpusRow
from backend.aic.retrieval import Candidate
from backend.aic.search_v2.aggregation import (
    CLUES_EXTENSION_KEY,
    DEFAULT_MAX_VIDEOS,
    aggregate_retrieval_bundle,
)
from backend.aic.search_v2.english_authority import (
    PerClueEnglishResolver,
    load_per_clue_english_authority,
)
from backend.aic.search_v2.interfaces import (
    RAW_AUTHORITATIVE_STATUSES,
    ClueIdentityV1,
    OfficialFrameRefV1,
    TemporalBundleV1,
    build_retrieval_bundle_v1,
)
from backend.aic.search_v2.query_plan import canonical_json_bytes, canonical_payload_sha256
from backend.aic.search_v2.runtime import (
    SearchV2ChannelResult,
    SearchV2RetrievedRow,
    build_search_v2_pipeline,
    execute_search_v2_runtime,
)
from backend.aic.search_v2.temporal import (
    ORDER_WEIGHTS,
    PHASE4_CONFIG_VERSION,
    PHASE4_SELECTED_BEAM_WIDTH,
    PHASE4_SELECTED_MAX_FRAMES_PER_STEP,
    PHASE4_SELECTED_ORDER_WEIGHT,
    TEMPORAL_PRODUCER,
    TEMPORAL_VERSION,
    OrderedClueModel,
    TemporalError,
    apply_order_weight,
    build_ordered_clue_model,
    build_temporal_bundle,
    candidate_frames,
    clues_from_aggregation,
    frame_time_key,
    generate_video_hypotheses,
)
from backend.aic.trake import _time_key
from tests.test_aic_search_v2_interfaces import (
    Q12,
    Q16,
    Q17,
    Q22,
    _no_ocr,
    _ocr_one_to_many,
    _rows,
    _visual,
)

Q1 = "query-p1-1-kis"
Q24 = "query-p1-24-kis"
PHASE4_BOUND_TRUNCATED = "PHASE4_HYPOTHESIS_BOUND_TRUNCATED"
INHERITED_PHASE2A_ROW_BUDGET = 9480

#: Three videos with deliberately different temporal shapes for the same clues:
#: V001 advances in frame order, V002 runs backwards, V003 repeats one clue at
#: three separate positions far apart.
TEMPORAL_PLAN: dict[str, dict[str, list[tuple[int, int | None]]]] = {
    "sem-001": {
        "L01_V001": [(100, 7)],
        "L01_V002": [(900, 30)],
        "L01_V003": [(1_000, 40), (11_000, 140), (21_000, 240)],
    },
    "sem-002": {
        "L01_V001": [(200, 12), (250, 14)],
        "L01_V002": [(500, 20)],
        "L01_V003": [(31_000, 340)],
    },
    "sem-003": {
        "L01_V001": [(300, 18)],
        "L01_V002": [(100, 5)],
        "L01_V003": [(41_000, 440)],
    },
}


def _plan_runner(plan: dict[str, dict[str, list[tuple[int, int | None]]]]):
    def runner(request) -> SearchV2ChannelResult:
        rows: list[SearchV2RetrievedRow] = []
        for video_id, frames in plan.get(request.clue_id, {}).items():
            for frame_idx, official_n in frames:
                rank = len(rows) + 1
                rows.append(
                    SearchV2RetrievedRow(
                        video_id=video_id,
                        frame_idx=frame_idx,
                        rank=rank,
                        score=1.0 / rank,
                        official_n=official_n,
                    )
                )
        return SearchV2ChannelResult(rows=tuple(rows), returned_row_count=len(rows))

    return runner


def _retrieval(query_id: str, *, visual_runner=None, ocr_runner=None):
    row = _rows()[query_id]
    pipeline = build_search_v2_pipeline(
        query_id=query_id,
        query_type=row["query_type"],
        source_text=row["source_text"],
    )
    result = execute_search_v2_runtime(
        query_id=query_id,
        pipeline=pipeline,
        resolver=PerClueEnglishResolver(load_per_clue_english_authority()),
        visual_runner=visual_runner or _visual,
        ocr_runner=ocr_runner or _no_ocr,
    )
    return build_retrieval_bundle_v1(pipeline=pipeline, result=result)


def _phase4(
    query_id: str,
    *,
    beam_width: int = 2,
    max_frames_per_step: int = 2,
    order_weight: str = "neutral",
    plan: dict | None = None,
) -> tuple[TemporalBundleV1, object]:
    source = _retrieval(query_id, visual_runner=_plan_runner(plan) if plan else None)
    aggregation = aggregate_retrieval_bundle(source)
    bundle = build_temporal_bundle(
        aggregation,
        source.evidence,
        beam_width=beam_width,
        max_frames_per_step=max_frames_per_step,
        order_weight=order_weight,
    )
    return bundle, source


# ---------------------------------------------------------------------------
# G-4.1 — shared frame ordering primitive
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("frame_idx", "n"),
    [(100, 7), (1725, 402), (0, 1), (41_000, 440)],
)
def test_g41_frame_time_key_matches_trake_time_key(frame_idx: int, n: int) -> None:
    row = CorpusRow(row=0, video_id="L01_V001", n=n, frame_idx=frame_idx, pts_time=0.0, shot_id=0)
    candidate = Candidate(row=row, score=1.0)
    frame = OfficialFrameRefV1(video_id="L01_V001", frame_idx=frame_idx, official_n=n)

    assert frame_time_key(frame) == _time_key(candidate)


def test_g41_same_frame_idx_orders_deterministically_by_official_n() -> None:
    lower = OfficialFrameRefV1(video_id="L01_V001", frame_idx=100, official_n=7)
    higher = OfficialFrameRefV1(video_id="L01_V001", frame_idx=100, official_n=8)

    assert frame_time_key(lower) < frame_time_key(higher)
    assert sorted([higher, lower], key=frame_time_key) == [lower, higher]


def test_g41_absent_official_n_sorts_without_inventing_an_ordinal() -> None:
    unasserted = OfficialFrameRefV1(video_id="L01_V001", frame_idx=100, official_n=None)
    asserted = OfficialFrameRefV1(video_id="L01_V001", frame_idx=100, official_n=1)

    assert frame_time_key(unasserted) == (100, 0)
    assert frame_time_key(unasserted) < frame_time_key(asserted)
    # The sentinel is for sorting only and is never written back as an ordinal.
    assert unasserted.official_n is None


def test_g41_module_uses_no_frame_rate_or_timestamp_synthesis() -> None:
    source = Path("backend/aic/search_v2/temporal.py").read_text(encoding="utf-8")
    lowered = source.lower()

    for banned in ("pts_time", "pts", "fps", "frame_rate", "timestamp", "wall_clock"):
        assert banned not in lowered.replace("presentation timestamp", ""), banned


# ---------------------------------------------------------------------------
# G-4.2 — ordered clue model
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("query_id", "expected_ordered", "expected_unordered"),
    [
        (Q24, ("sem-002", "sem-003"), ("sem-001",)),
        (Q16, ("sem-001", "sem-002", "sem-003"), ()),
        (Q12, ("sem-001",), ()),
        (Q1, (), ("sem-001",)),
    ],
)
def test_g42_ordered_clue_model_matches_fixture_shapes(
    query_id: str,
    expected_ordered: tuple[str, ...],
    expected_unordered: tuple[str, ...],
) -> None:
    source = _retrieval(query_id)
    model = build_ordered_clue_model(source.clues)

    assert model.ordered == expected_ordered
    assert model.unordered == expected_unordered


def test_g42_context_clue_never_joins_the_order_constraint() -> None:
    source = _retrieval(Q24)
    context = [clue for clue in source.clues if clue.temporal_role == "context"]

    assert [clue.clue_id for clue in context] == ["sem-001"]
    model = build_ordered_clue_model(source.clues)
    assert all(clue.clue_id not in model.ordered for clue in context)


def test_g42_source_order_survives_a_score_descending_clue_list() -> None:
    source = _retrieval(Q16)
    reversed_clues = tuple(reversed(source.clues))

    assert build_ordered_clue_model(source.clues).ordered == ("sem-001", "sem-002", "sem-003")
    # The model reads the sequence it is handed; it never re-sorts by score.
    assert build_ordered_clue_model(reversed_clues).ordered == ("sem-003", "sem-002", "sem-001")


def test_g42_phase3_forwards_clue_identities_for_phase4() -> None:
    source = _retrieval(Q24)
    aggregation = aggregate_retrieval_bundle(source)

    forwarded = clues_from_aggregation(aggregation)
    assert forwarded == source.clues
    assert [item["clue_id"] for item in aggregation.extensions[CLUES_EXTENSION_KEY]] == [
        "sem-001",
        "sem-002",
        "sem-003",
    ]


def test_g42_missing_forwarded_clues_fails_closed() -> None:
    source = _retrieval(Q16)
    aggregation = aggregate_retrieval_bundle(source)
    stripped = replace(aggregation, extensions={})

    with pytest.raises(TemporalError, match="does not forward"):
        clues_from_aggregation(stripped)
    with pytest.raises(TemporalError, match="does not forward"):
        build_temporal_bundle(
            stripped,
            source.evidence,
            beam_width=1,
            max_frames_per_step=1,
            order_weight="neutral",
        )


def test_g42_unknown_temporal_role_is_refused_not_guessed() -> None:
    clue = ClueIdentityV1(
        clue_id="sem-001",
        clue_excerpt_sha256="a" * 64,
        required=True,
        temporal_role="before",
    )

    with pytest.raises(TemporalError, match="unsupported temporal_role"):
        build_ordered_clue_model((clue,))


# ---------------------------------------------------------------------------
# G-4.3 — bounded beam
# ---------------------------------------------------------------------------


def test_g43_budget_parameters_have_no_silent_default() -> None:
    """Omitting a budget selects the recorded human decision, never a guess."""

    source = _retrieval(Q16, visual_runner=_plan_runner(TEMPORAL_PLAN))
    aggregation = aggregate_retrieval_bundle(source)
    model = build_ordered_clue_model(source.clues)
    evidence_by_id = {item.evidence_id: item for item in source.evidence}

    # The beam itself still refuses to run without explicit budgets, so no inner
    # code path can acquire a default the human never approved.
    with pytest.raises(TypeError):
        generate_video_hypotheses(  # type: ignore[call-arg]
            aggregation.videos[0], model, evidence_by_id, order_weight="neutral"
        )

    # The entrypoint resolves to the promoted configuration, and to nothing else.
    implicit = build_temporal_bundle(aggregation, source.evidence)
    explicit = build_temporal_bundle(
        aggregation,
        source.evidence,
        beam_width=PHASE4_SELECTED_BEAM_WIDTH,
        max_frames_per_step=PHASE4_SELECTED_MAX_FRAMES_PER_STEP,
        order_weight=PHASE4_SELECTED_ORDER_WEIGHT,
    )
    assert implicit.canonical_bytes() == explicit.canonical_bytes()
    assert implicit.extensions["beam_width"] == PHASE4_SELECTED_BEAM_WIDTH
    assert implicit.extensions["max_frames_per_step"] == PHASE4_SELECTED_MAX_FRAMES_PER_STEP
    assert implicit.extensions["order_weight"] == PHASE4_SELECTED_ORDER_WEIGHT

    with pytest.raises(TemporalError, match="beam_width"):
        build_temporal_bundle(
            aggregation,
            source.evidence,
            beam_width=0,
            max_frames_per_step=1,
            order_weight="neutral",
        )


def test_g43_promoted_configuration_matches_the_human_decision() -> None:
    """The seam records exactly what the human selected from T4.7, nothing else."""

    assert PHASE4_SELECTED_BEAM_WIDTH == 2
    assert PHASE4_SELECTED_MAX_FRAMES_PER_STEP == 2
    assert PHASE4_SELECTED_ORDER_WEIGHT == "neutral"
    assert PHASE4_SELECTED_ORDER_WEIGHT in ORDER_WEIGHTS
    assert PHASE4_CONFIG_VERSION == "phase4-config-v1"

    # Every selected value must be one the T4.7 grid actually measured.
    assert PHASE4_SELECTED_BEAM_WIDTH in (1, 2, 4, 8)
    assert PHASE4_SELECTED_MAX_FRAMES_PER_STEP in (1, 2, 4)

    # max_frames_per_step must exceed 1, or beam_width would be inert.
    assert PHASE4_SELECTED_MAX_FRAMES_PER_STEP > 1

    bundle, _ = _phase4(
        Q16,
        beam_width=PHASE4_SELECTED_BEAM_WIDTH,
        max_frames_per_step=PHASE4_SELECTED_MAX_FRAMES_PER_STEP,
        order_weight=PHASE4_SELECTED_ORDER_WEIGHT,
        plan=TEMPORAL_PLAN,
    )
    assert bundle.extensions["config_version"] == PHASE4_CONFIG_VERSION
    assert bundle.bounds.max_hypotheses == DEFAULT_MAX_VIDEOS * PHASE4_SELECTED_BEAM_WIDTH
    # The promoted weight is the neutral one, so ranking stays evidence-driven.
    for hypothesis in bundle.hypotheses:
        assert hypothesis.extensions["order_weight_multiplier"] == 1.0


@pytest.mark.parametrize("beam_width", [1, 2, 4])
def test_g43_beam_width_caps_hypotheses_per_video(beam_width: int) -> None:
    bundle, _ = _phase4(Q16, beam_width=beam_width, max_frames_per_step=4, plan=TEMPORAL_PLAN)

    per_video: dict[str, int] = {}
    for hypothesis in bundle.hypotheses:
        per_video[hypothesis.video_id] = per_video.get(hypothesis.video_id, 0) + 1
    assert per_video
    assert max(per_video.values()) <= beam_width


def test_g43_order_violating_branch_survives_instead_of_being_dropped() -> None:
    bundle, _ = _phase4(Q16, beam_width=4, max_frames_per_step=4, plan=TEMPORAL_PLAN)

    backwards = [item for item in bundle.hypotheses if item.video_id == "L01_V002"]
    assert backwards, "the reverse-ordered video must still produce a hypothesis"
    violating = [item for item in backwards if item.extensions["order_violation"]]
    assert violating
    assert violating[0].extensions["order_term"] == 0.0
    assert len(violating[0].steps) == 3


def test_g43_order_index_is_dense_from_zero_on_q16() -> None:
    bundle, _ = _phase4(Q16, beam_width=2, max_frames_per_step=2, plan=TEMPORAL_PLAN)

    forward = [item for item in bundle.hypotheses if item.video_id == "L01_V001"]
    assert forward
    assert [step.order_index for step in forward[0].steps] == [0, 1, 2]
    assert [step.clue_id for step in forward[0].steps] == ["sem-001", "sem-002", "sem-003"]


def test_g43_clue_without_evidence_becomes_missing_without_a_fabricated_step() -> None:
    partial_plan = {
        "sem-001": {"L01_V001": [(100, 7)]},
        "sem-003": {"L01_V001": [(300, 18)]},
    }
    bundle, _ = _phase4(Q16, beam_width=2, max_frames_per_step=2, plan=partial_plan)

    hypotheses = [item for item in bundle.hypotheses if item.video_id == "L01_V001"]
    assert hypotheses
    hypothesis = hypotheses[0]
    assert hypothesis.missing_clue_ids == ("sem-002",)
    assert [step.clue_id for step in hypothesis.steps] == ["sem-001", "sem-003"]
    assert [step.order_index for step in hypothesis.steps] == [0, 1]


def test_g43_work_stays_inside_the_declared_product_bound() -> None:
    source = _retrieval(Q16, visual_runner=_plan_runner(TEMPORAL_PLAN))
    aggregation = aggregate_retrieval_bundle(source)
    model = build_ordered_clue_model(source.clues)
    evidence_by_id = {item.evidence_id: item for item in source.evidence}
    beam_width, max_frames_per_step = 4, 4

    for aggregate in aggregation.videos:
        branches = generate_video_hypotheses(
            aggregate,
            model,
            evidence_by_id,
            beam_width=beam_width,
            max_frames_per_step=max_frames_per_step,
            order_weight="neutral",
        )
        assert len(branches) <= beam_width
        assert len(model.ordered) <= 3
        for steps, _ in branches:
            assert len(steps) <= len(model.ordered)


# ---------------------------------------------------------------------------
# G-4.4 — soft scoring
# ---------------------------------------------------------------------------


def test_g44_correct_order_outranks_violated_order_under_a_shaped_weight() -> None:
    bundle, _ = _phase4(
        Q16, beam_width=1, max_frames_per_step=1, order_weight="linear", plan=TEMPORAL_PLAN
    )

    by_video = {item.video_id: item for item in bundle.hypotheses}
    forward = by_video["L01_V001"]
    backwards = by_video["L01_V002"]

    assert forward.extensions["order_term"] == 1.0
    assert backwards.extensions["order_term"] == 0.0
    assert forward.score > backwards.score
    # Soft, not a filter: the violating arrangement is still emitted in full.
    assert len(backwards.steps) == 3
    assert backwards in bundle.hypotheses


def test_g44_neutral_weight_leaves_ranking_identical_to_evidence_only() -> None:
    bundle, _ = _phase4(
        Q16, beam_width=2, max_frames_per_step=2, order_weight="neutral", plan=TEMPORAL_PLAN
    )

    for hypothesis in bundle.hypotheses:
        assert hypothesis.extensions["order_weight_multiplier"] == 1.0
        assert pytest.approx(hypothesis.score) == (
            hypothesis.extensions["evidence_term"] + hypothesis.extensions["unordered_term"]
        )


def test_g44_partial_coverage_is_a_valid_result() -> None:
    partial_plan = {"sem-001": {"L01_V001": [(100, 7)]}}
    bundle, _ = _phase4(Q16, beam_width=2, max_frames_per_step=2, plan=partial_plan)

    hypothesis = bundle.hypotheses[0]
    assert hypothesis.missing_clue_ids == ("sem-002", "sem-003")
    assert hypothesis.extensions["coverage_term"] == pytest.approx(1 / 3)
    assert len(hypothesis.steps) == 1
    hypothesis.validate()


def test_g44_every_scoring_component_is_recorded_in_extensions() -> None:
    bundle, _ = _phase4(Q24, beam_width=2, max_frames_per_step=2, plan=TEMPORAL_PLAN)

    for hypothesis in bundle.hypotheses:
        for name in (
            "evidence_term",
            "order_term",
            "coverage_term",
            "unordered_term",
            "order_weight",
            "order_weight_multiplier",
            "temporal_version",
        ):
            assert name in hypothesis.extensions, name
        assert hypothesis.extensions["temporal_version"] == TEMPORAL_VERSION


def test_g44_unordered_clue_contributes_without_becoming_a_step() -> None:
    bundle, _ = _phase4(Q24, beam_width=2, max_frames_per_step=2, plan=TEMPORAL_PLAN)

    hypothesis = next(item for item in bundle.hypotheses if item.video_id == "L01_V001")
    assert hypothesis.extensions["unordered_clue_ids"] == ["sem-001"]
    assert hypothesis.extensions["unordered_term"] > 0.0
    assert all(step.clue_id != "sem-001" for step in hypothesis.steps)


@pytest.mark.parametrize("name", ORDER_WEIGHTS)
def test_g44_named_order_weights_are_explicit_and_bounded(name: str) -> None:
    assert apply_order_weight(name, 1.0) == 1.0
    assert 0.0 <= apply_order_weight(name, 0.5) <= 1.0
    with pytest.raises(TemporalError, match="unknown order_weight"):
        apply_order_weight("intuition", 1.0)


# ---------------------------------------------------------------------------
# G-4.5 — repeated events and multi-shot
# ---------------------------------------------------------------------------


def test_g45_two_steps_never_share_one_frame_idx() -> None:
    for beam_width in (1, 2, 4):
        bundle, _ = _phase4(Q16, beam_width=beam_width, max_frames_per_step=4, plan=TEMPORAL_PLAN)
        for hypothesis in bundle.hypotheses:
            frame_ids = [step.frame.frame_idx for step in hypothesis.steps if step.frame]
            assert len(set(frame_ids)) == len(frame_ids)


def test_g45_repeated_clue_positions_are_counted_not_collapsed() -> None:
    bundle, _ = _phase4(Q16, beam_width=4, max_frames_per_step=4, plan=TEMPORAL_PLAN)

    repeating = next(item for item in bundle.hypotheses if item.video_id == "L01_V003")
    assert repeating.extensions["repeat_candidates"]["sem-001"] == 3
    assert repeating.extensions["repeat_candidates"]["sem-002"] == 1


def test_g45_one_clue_can_occupy_different_positions_across_hypotheses() -> None:
    bundle, _ = _phase4(Q16, beam_width=4, max_frames_per_step=4, plan=TEMPORAL_PLAN)

    positions = {
        step.frame.frame_idx
        for hypothesis in bundle.hypotheses
        if hypothesis.video_id == "L01_V003"
        for step in hypothesis.steps
        if step.clue_id == "sem-001"
    }
    assert len(positions) > 1


def test_g45_no_maximum_gap_between_steps() -> None:
    bundle, _ = _phase4(Q16, beam_width=1, max_frames_per_step=4, plan=TEMPORAL_PLAN)

    multi_shot = next(item for item in bundle.hypotheses if item.video_id == "L01_V003")
    keys = [frame_time_key(step.frame) for step in multi_shot.steps if step.frame]
    assert max(keys)[0] - min(keys)[0] >= 20_000
    assert not multi_shot.extensions["order_violation"]


def test_g45_ocr_one_to_many_positions_count_once() -> None:
    """Two source occurrences of one moment are one temporal position."""

    source = _retrieval(Q17, ocr_runner=_ocr_one_to_many)
    aggregation = aggregate_retrieval_bundle(source)
    evidence_by_id = {item.evidence_id: item for item in source.evidence}
    aggregate = aggregation.videos[0]

    candidates = candidate_frames(aggregate, "sem-001", evidence_by_id)
    assert candidates
    assert len({frame_time_key(item.frame) for item in candidates}) == 1


# ---------------------------------------------------------------------------
# G-4.6 — TemporalBundleV1 emission
# ---------------------------------------------------------------------------


def test_g46_hypothesis_bound_is_phase4_owned_not_inherited() -> None:
    bundle, _ = _phase4(Q16, beam_width=2, max_frames_per_step=2, plan=TEMPORAL_PLAN)

    assert bundle.bounds.max_hypotheses == DEFAULT_MAX_VIDEOS * 2
    assert bundle.bounds.max_hypotheses != INHERITED_PHASE2A_ROW_BUDGET
    assert bundle.extensions["max_hypotheses_derivation"] == "max_videos * beam_width"
    assert len(bundle.hypotheses) <= bundle.bounds.max_hypotheses


def test_g46_source_bundle_digest_pins_aggregation_canonical_bytes() -> None:
    source = _retrieval(Q16, visual_runner=_plan_runner(TEMPORAL_PLAN))
    aggregation = aggregate_retrieval_bundle(source)
    bundle = build_temporal_bundle(
        aggregation,
        source.evidence,
        beam_width=2,
        max_frames_per_step=2,
        order_weight="neutral",
    )

    assert bundle.source_bundle_digest == hashlib.sha256(aggregation.canonical_bytes()).hexdigest()
    # AggregationBundleV1 has no canonical_digest field; the digest is computed.
    assert not hasattr(aggregation, "canonical_digest")


@pytest.mark.parametrize("status", sorted(RAW_AUTHORITATIVE_STATUSES))
def test_g46_raw_authoritative_status_emits_no_hypotheses(status: str) -> None:
    source = _retrieval(Q16, visual_runner=_plan_runner(TEMPORAL_PLAN))
    aggregation = aggregate_retrieval_bundle(source)
    raw = replace(aggregation, status=status, videos=())
    raw.validate()

    bundle = build_temporal_bundle(
        raw,
        source.evidence,
        beam_width=4,
        max_frames_per_step=4,
        order_weight="neutral",
    )

    assert bundle.hypotheses == ()
    assert "PHASE4_NO_HYPOTHESIS" in bundle.stop_reasons


def test_g46_hypothesis_ids_and_sort_order_are_deterministic() -> None:
    first, _ = _phase4(Q16, beam_width=4, max_frames_per_step=4, plan=TEMPORAL_PLAN)
    second, _ = _phase4(Q16, beam_width=4, max_frames_per_step=4, plan=TEMPORAL_PLAN)

    assert first.canonical_bytes() == second.canonical_bytes()
    assert [item.hypothesis_id for item in first.hypotheses] == [
        f"hyp-{index:06d}" for index in range(len(first.hypotheses))
    ]
    scores = [item.score for item in first.hypotheses]
    assert scores == sorted(scores, reverse=True)
    assert TemporalBundleV1.from_record(json.loads(first.canonical_bytes())) == first


def test_g46_provenance_chains_the_authority_digests() -> None:
    source = _retrieval(Q16, visual_runner=_plan_runner(TEMPORAL_PLAN))
    aggregation = aggregate_retrieval_bundle(source)
    bundle = build_temporal_bundle(
        aggregation,
        source.evidence,
        beam_width=1,
        max_frames_per_step=1,
        order_weight="neutral",
    )

    assert bundle.provenance.producer == TEMPORAL_PRODUCER
    assert bundle.provenance.producer_version == TEMPORAL_VERSION
    for name in (
        "budget_profile_id",
        "budget_profile_digest",
        "authority_lock_sha",
        "authority_fixture_sha256",
        "authority_manifest_sha256",
        "authority_manifest_digest",
        "authority_freeze_digest",
    ):
        assert getattr(bundle.provenance, name) == getattr(aggregation.provenance, name)


def test_g46_bound_cut_sets_truncation_signals() -> None:
    """The cut path is defensive: a valid bundle cannot over-fill its own bound."""

    from backend.aic.search_v2.temporal import _bound_hypotheses

    bundle, _ = _phase4(Q16, beam_width=4, max_frames_per_step=4, plan=TEMPORAL_PLAN)
    kept, was_cut = _bound_hypotheses(bundle.hypotheses, 1)

    assert was_cut is True
    assert len(kept) == 1
    assert kept[0].score == max(item.score for item in bundle.hypotheses)
    assert _bound_hypotheses(bundle.hypotheses, len(bundle.hypotheses))[1] is False


# ---------------------------------------------------------------------------
# G-4.8 — 25-query integration
# ---------------------------------------------------------------------------

CURRENT_YEAR_QUERY_IDS = tuple(_rows())


def test_g48_fixture_carries_the_expected_25_current_year_queries() -> None:
    assert len(CURRENT_YEAR_QUERY_IDS) == 25


@pytest.mark.parametrize("query_id", CURRENT_YEAR_QUERY_IDS)
def test_g48_every_current_year_query_produces_a_valid_temporal_bundle(query_id: str) -> None:
    bundle, source = _phase4(query_id, beam_width=2, max_frames_per_step=2, plan=TEMPORAL_PLAN)
    bundle.validate()

    evidence_ids = {item.evidence_id for item in source.evidence}
    for hypothesis in bundle.hypotheses:
        assert hypothesis.video_id
        for step in hypothesis.steps:
            assert step.evidence_ids
            for evidence_id in step.evidence_ids:
                assert evidence_id in evidence_ids
    assert len(bundle.hypotheses) <= bundle.bounds.max_hypotheses


@pytest.mark.parametrize(
    ("query_id", "ordered_count", "unordered_count"),
    [
        (Q16, 3, 0),
        (Q24, 2, 1),
        (Q12, 1, 0),
        (Q1, 0, 1),
        ("query-p1-2-kis", 2, 0),
        ("query-p1-4-kis", 2, 0),
        ("query-p1-5-kis", 2, 0),
        ("query-p1-7-kis", 2, 0),
        ("query-p1-8-kis", 2, 0),
        ("query-p1-14-kis", 2, 0),
        ("query-p1-20-kis", 2, 0),
        ("query-p1-21-kis", 2, 0),
    ],
)
def test_g48_documented_order_shapes_hold(
    query_id: str, ordered_count: int, unordered_count: int
) -> None:
    source = _retrieval(query_id)
    model = build_ordered_clue_model(source.clues)

    assert len(model.ordered) == ordered_count
    assert len(model.unordered) == unordered_count


def test_g48_partial_status_query_still_produces_a_bounded_bundle() -> None:
    bundle, _ = _phase4(Q22, beam_width=2, max_frames_per_step=2)

    assert bundle.status == "partial"
    assert len(bundle.hypotheses) <= bundle.bounds.max_hypotheses
    bundle.validate()


def test_g48_ordered_clue_model_is_a_pure_projection_of_the_clue_list() -> None:
    source = _retrieval(Q24)
    model = build_ordered_clue_model(source.clues)

    assert isinstance(model, OrderedClueModel)
    assert set(model.ordered) | set(model.unordered) == {clue.clue_id for clue in source.clues}
    assert not set(model.ordered) & set(model.unordered)


def test_g48_phase3_promoted_configuration_is_untouched() -> None:
    """Phase 4 must not quietly move the human-selected Phase 3 configuration."""

    from backend.aic.search_v2.aggregation import DEFAULT_FUSION_STRATEGY

    assert DEFAULT_MAX_VIDEOS == 50
    assert DEFAULT_FUSION_STRATEGY == "normalized_soft_coverage"

    source = _retrieval(Q16, visual_runner=_plan_runner(TEMPORAL_PLAN))
    aggregation = aggregate_retrieval_bundle(source)
    assert aggregation.bounds.max_videos == 50
    assert aggregation.videos[0].extensions["fusion_strategy"] == "normalized_soft_coverage"
    assert (
        canonical_payload_sha256(aggregation.to_record())
        == hashlib.sha256(canonical_json_bytes(aggregation.to_record())).hexdigest()
    )


@pytest.mark.parametrize("query_id", CURRENT_YEAR_QUERY_IDS)
def test_g48_every_step_candidate_id_resolves_to_the_source_bundle(query_id: str) -> None:
    bundle, source = _phase4(query_id, beam_width=2, max_frames_per_step=2, plan=TEMPORAL_PLAN)

    candidate_ids = {item.candidate_id for item in source.candidates}
    for hypothesis in bundle.hypotheses:
        for step in hypothesis.steps:
            assert step.candidate_ids
            for candidate_id in step.candidate_ids:
                assert candidate_id in candidate_ids


@pytest.mark.parametrize("query_id", CURRENT_YEAR_QUERY_IDS)
def test_g48_every_step_frame_belongs_to_its_own_video(query_id: str) -> None:
    bundle, source = _phase4(query_id, beam_width=2, max_frames_per_step=2, plan=TEMPORAL_PLAN)

    evidence_by_id = {item.evidence_id: item for item in source.evidence}
    for hypothesis in bundle.hypotheses:
        for step in hypothesis.steps:
            assert step.frame is not None
            assert step.frame.video_id == hypothesis.video_id
            for evidence_id in step.evidence_ids:
                assert evidence_by_id[evidence_id].frame.video_id == hypothesis.video_id
                assert evidence_by_id[evidence_id].clue_id == step.clue_id


@pytest.mark.parametrize(
    ("beam_width", "max_frames_per_step", "order_weight"),
    [(1, 1, "neutral"), (2, 2, "neutral"), (4, 4, "linear"), (8, 4, "quadratic")],
)
def test_g48_all_25_queries_stay_bounded_across_swept_configurations(
    beam_width: int, max_frames_per_step: int, order_weight: str
) -> None:
    for query_id in CURRENT_YEAR_QUERY_IDS:
        bundle, _ = _phase4(
            query_id,
            beam_width=beam_width,
            max_frames_per_step=max_frames_per_step,
            order_weight=order_weight,
            plan=TEMPORAL_PLAN,
        )
        bundle.validate()
        assert bundle.bounds.max_hypotheses == DEFAULT_MAX_VIDEOS * beam_width
        assert len(bundle.hypotheses) <= bundle.bounds.max_hypotheses
        assert PHASE4_BOUND_TRUNCATED not in bundle.stop_reasons


def test_g48_missing_clue_ids_never_overlap_the_emitted_steps() -> None:
    for query_id in CURRENT_YEAR_QUERY_IDS:
        bundle, _ = _phase4(query_id, beam_width=2, max_frames_per_step=2, plan=TEMPORAL_PLAN)
        for hypothesis in bundle.hypotheses:
            step_clue_ids = {step.clue_id for step in hypothesis.steps}
            assert not step_clue_ids.intersection(hypothesis.missing_clue_ids)
