"""Phase 3 aggregation tests against the locked Search V2 bundles."""

from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from pathlib import Path

import pytest

from backend.aic.fusion import DEFAULT_RRF_K, rrf_detailed
from backend.aic.search_v2.aggregation import (
    DEFAULT_FUSION_STRATEGY,
    DEFAULT_MAX_VIDEOS,
    FUSION_STRATEGIES,
    AggregationError,
    aggregate_retrieval_bundle,
    build_aggregation_bundle,
    build_contributions,
    fuse_video_aggregates,
    group_evidence,
    prepare,
    rrf_weight,
    score_groups,
)
from backend.aic.search_v2.interfaces import (
    INTERFACE_STATUS_ORDER,
    RAW_AUTHORITATIVE_STATUSES,
    AggregationBundleV1,
    ClueContributionV1,
    ClueIdentityV1,
    InterfaceLockError,
    LocalizationBundleV1,
    LocalizationRecordV1,
    RetrievalBundleV1,
    VideoAggregateV1,
)
from backend.aic.search_v2.query_plan import canonical_json_bytes, canonical_payload_sha256
from tests.test_aic_search_v2_interfaces import (
    Q12,
    Q17,
    Q22,
    _bundle,
    _ocr_one_to_many,
    _rows,
)

CURRENT_QUERY_IDS = tuple(_rows())
GOLDEN_QUERY_IDS = (Q12, "query-p1-16-trake", Q17, Q22)
GOLDEN_FIXTURE = Path(__file__).parent / "fixtures" / "aic_search_v2_phase3plus_bundles_v1.jsonl"


def _replace_with_valid_digest(bundle, **changes):
    changed = replace(bundle, **changes)
    return replace(
        changed,
        canonical_digest=canonical_payload_sha256(changed.to_record(include_digest=False)),
    )


@pytest.mark.parametrize("status", INTERFACE_STATUS_ORDER)
def test_prepare_routes_all_locked_statuses(status: str) -> None:
    source = _bundle(Q22 if status == "partial" else Q12)
    changes = {"status": status}
    if status in RAW_AUTHORITATIVE_STATUSES:
        changes.update(candidates=(), evidence=())
    bundle = _replace_with_valid_digest(source, **changes)

    prepared = prepare(bundle)

    assert prepared.permitted is (status not in RAW_AUTHORITATIVE_STATUSES)
    if prepared.permitted:
        assert tuple(prepared.evidence_by_id) == tuple(item.evidence_id for item in bundle.evidence)
        assert tuple(prepared.candidate_by_id) == tuple(
            item.candidate_id for item in bundle.candidates
        )
    else:
        assert prepared.evidence_by_id == {}
        assert prepared.candidate_by_id == {}


def test_prepare_rejects_tampered_canonical_digest() -> None:
    bundle = replace(_bundle(Q12), canonical_digest="0" * 64)

    with pytest.raises(AggregationError, match="canonical_digest"):
        prepare(bundle)


def test_prepare_preserves_producer_order_and_identity() -> None:
    bundle = _bundle(Q12)
    prepared = prepare(bundle)

    assert tuple(prepared.evidence_by_id.values()) == bundle.evidence
    assert tuple(prepared.candidate_by_id.values()) == bundle.candidates


def test_group_evidence_preserves_q17_ocr_one_to_many_lineage() -> None:
    bundle = _bundle(Q17, ocr_runner=_ocr_one_to_many)
    grouped = group_evidence(prepare(bundle))
    sem001 = grouped.groups[("L01_V001", "sem-001")]

    ocr = [item for item in sem001 if item.channel_id == "ocr_b"]
    assert [item.frame.source_n for item in ocr] == [7, 8]
    assert sum(item.channel_id.startswith("arm") for item in sem001) == 3
    assert all(item is bundle.evidence[bundle.evidence.index(item)] for item in sem001)


def test_group_evidence_keeps_partial_visual_union_and_missing_order() -> None:
    bundle = _bundle(Q22)
    grouped = group_evidence(prepare(bundle))

    assert bundle.status == "partial"
    assert tuple(grouped.groups) == (("L01_V001", bundle.clues[0].clue_id),)
    assert all(item.capability == "visual" for item in next(iter(grouped.groups.values())))
    assert grouped.missing_clue_ids_by_video["L01_V001"] == ()


@pytest.mark.parametrize(
    ("query_id", "ocr_runner"),
    [(Q12, None), (Q17, _ocr_one_to_many), (Q22, None)],
)
def test_group_evidence_conserves_every_record(query_id: str, ocr_runner) -> None:
    bundle = _bundle(query_id, ocr_runner=ocr_runner)
    grouped = group_evidence(prepare(bundle))

    flattened = [item for items in grouped.groups.values() for item in items]
    assert len(flattened) == len(bundle.evidence)
    assert {item.evidence_id for item in flattened} == {
        item.evidence_id for item in bundle.evidence
    }
    for (video_id, clue_id), items in grouped.groups.items():
        assert items == [
            item
            for item in bundle.evidence
            if item.frame.video_id == video_id and item.clue_id == clue_id
        ]


def test_rrf_weight_has_parity_with_existing_rrf_kernel() -> None:
    target = ("L01_V001", "100")
    ranked_lists = [
        [target],
        [("other", "1"), target],
        [("other", "2"), ("other", "3"), target],
    ]
    fused = rrf_detailed(ranked_lists, k=DEFAULT_RRF_K, top=10)
    observed = next(item.score for item in fused if item.item == target)

    assert observed == pytest.approx(sum(rrf_weight(rank) for rank in (1, 2, 3)), abs=1e-12)


def test_score_groups_keeps_visual_score_when_ocr_channel_is_missing() -> None:
    bundle = _bundle(Q17, ocr_runner=_ocr_one_to_many)
    grouped = group_evidence(prepare(bundle))
    scores = score_groups(grouped)

    visual_score = sum(
        scores.channel_scores[("L01_V001", "sem-002", channel)]
        for channel in ("arm1", "arm2", "arm3")
    )
    assert scores.clue_scores[("L01_V001", "sem-002")] == visual_score


def test_score_groups_counts_distinct_ocr_occurrences() -> None:
    bundle = _bundle(Q17, ocr_runner=_ocr_one_to_many)
    grouped = group_evidence(prepare(bundle))
    scores = score_groups(grouped)

    two_occurrences = scores.channel_scores[("L01_V001", "sem-001", "ocr_b")]
    assert two_occurrences == rrf_weight(1) + rrf_weight(2)
    assert two_occurrences > rrf_weight(1)


def test_score_groups_is_independent_of_raw_score_scale() -> None:
    source = _bundle(Q12)
    changed_evidence = tuple(
        replace(item, score=item.score * 1_000_000) for item in source.evidence
    )
    changed = _replace_with_valid_digest(source, evidence=changed_evidence)

    original_scores = score_groups(group_evidence(prepare(source)))
    changed_scores = score_groups(group_evidence(prepare(changed)))

    assert changed_scores == original_scores


def _contributions(bundle):
    prepared = prepare(bundle)
    grouped = group_evidence(prepared)
    return build_contributions(prepared, grouped, score_groups(grouped))


def test_build_contributions_preserves_complete_lineage_and_round_trips() -> None:
    bundle = _bundle(Q17, ocr_runner=_ocr_one_to_many)
    contributions = _contributions(bundle)["L01_V001"]
    sem001 = next(item for item in contributions if item.clue_id == "sem-001")
    expected_evidence = tuple(
        item.evidence_id for item in bundle.evidence if item.clue_id == "sem-001"
    )

    assert sem001.evidence_ids == expected_evidence
    assert sem001.candidate_ids == ("cand-000001",)
    assert sem001.channel_ids == ("arm1", "arm2", "arm3", "ocr_b")
    assert ClueContributionV1.from_record(sem001.to_record()) == sem001


def test_build_contributions_channel_order_is_deterministic() -> None:
    bundle = _bundle(Q17, ocr_runner=_ocr_one_to_many)

    first = _contributions(bundle)
    second = _contributions(bundle)

    assert first == second
    assert [item.channel_ids for item in first["L01_V001"]] == [
        item.channel_ids for item in second["L01_V001"]
    ]


def test_empty_contribution_evidence_is_rejected() -> None:
    contribution = ClueContributionV1(
        clue_id="sem-001",
        candidate_ids=("cand-000001",),
        evidence_ids=(),
        channel_ids=("arm1",),
        score=1.0,
    )

    with pytest.raises(InterfaceLockError, match="at least one evidence"):
        contribution.validate()


def _contribution(clue_id: str, score: float) -> ClueContributionV1:
    return ClueContributionV1(
        clue_id=clue_id,
        candidate_ids=(f"candidate-{clue_id}",),
        evidence_ids=(f"evidence-{clue_id}",),
        channel_ids=("arm1",),
        score=score,
    )


def _fusion_order(
    contributions_by_video,
    missing_by_video,
    clues,
    strategy: str,
    *,
    penalty: float = 1.0,
) -> tuple[str, ...]:
    aggregates = fuse_video_aggregates(
        contributions_by_video,
        missing_by_video,
        clues,
        strategy=strategy,
        required_clue_penalty=penalty,
    )
    return tuple(
        item.video_id for item in sorted(aggregates, key=lambda item: (-item.score, item.video_id))
    )


def test_three_named_fusion_strategies_can_produce_distinct_orders() -> None:
    source_clues = _bundle(Q17, ocr_runner=_ocr_one_to_many).clues
    clues = (
        replace(source_clues[0], required=True),
        replace(source_clues[1], required=False),
    )
    contributions = {
        "A": (_contribution(clues[0].clue_id, 20.0),),
        "B": (
            _contribution(clues[0].clue_id, 8.0),
            _contribution(clues[1].clue_id, 8.0),
        ),
        "C": (_contribution(clues[1].clue_id, 30.0),),
    }
    missing = {
        "A": (clues[1].clue_id,),
        "B": (),
        "C": (clues[0].clue_id,),
    }

    s1 = _fusion_order(contributions, missing, clues, "clue_rrf_sum")
    s2 = _fusion_order(contributions, missing, clues, "normalized_soft_coverage")
    s3 = _fusion_order(
        contributions,
        missing,
        clues,
        "weighted_coverage_penalty",
        penalty=0.5,
    )

    assert s1 == ("C", "A", "B")
    assert s2 == ("B", "C", "A")
    assert s3 == ("B", "A", "C")


def test_soft_coverage_can_rank_full_coverage_above_a_high_single_clue() -> None:
    clues: tuple[ClueIdentityV1, ...] = _bundle(Q17, ocr_runner=_ocr_one_to_many).clues
    contributions = {
        "single": (_contribution(clues[0].clue_id, 20.0),),
        "complete": (
            _contribution(clues[0].clue_id, 8.0),
            _contribution(clues[1].clue_id, 8.0),
        ),
    }
    missing = {"single": (clues[1].clue_id,), "complete": ()}

    assert _fusion_order(contributions, missing, clues, "normalized_soft_coverage")[0] == "complete"


def test_fusion_extensions_are_explicit_valid_and_deterministic() -> None:
    bundle = _bundle(Q17, ocr_runner=_ocr_one_to_many)
    prepared = prepare(bundle)
    grouped = group_evidence(prepared)
    contributions = build_contributions(prepared, grouped, score_groups(grouped))

    first = fuse_video_aggregates(
        contributions,
        grouped.missing_clue_ids_by_video,
        bundle.clues,
        strategy="clue_rrf_sum",
    )
    second = fuse_video_aggregates(
        contributions,
        grouped.missing_clue_ids_by_video,
        bundle.clues,
        strategy="clue_rrf_sum",
    )

    assert first == second
    assert first[0].extensions["fusion_strategy"] == "clue_rrf_sum"
    assert first[0].extensions["fusion_version"] == "phase3-fusion-v1"
    assert not set(first[0].extensions).intersection(
        {"query_id", "video_id", "clue_id", "evidence_ids"}
    )


def test_unknown_fusion_strategy_fails_closed() -> None:
    with pytest.raises(AggregationError, match="unknown"):
        fuse_video_aggregates({}, {}, (), strategy="automatic")


def test_aggregation_bundle_is_bounded_and_signals_truncation() -> None:
    source = _bundle(Q12)
    prepared = prepare(source)
    contribution = _contributions(source)["L01_V001"]
    videos = tuple(
        VideoAggregateV1(
            video_id=f"video-{index}",
            contributions=contribution,
            missing_clue_ids=(),
            score=float(10 - index),
            extensions={"fusion_strategy": "clue_rrf_sum"},
        )
        for index in range(6)
    )

    output = build_aggregation_bundle(prepared, videos, max_videos=5)

    assert len(output.videos) == 5
    assert output.bounds.max_videos == 5
    assert output.bounds.truncated is True
    assert "PHASE3_VIDEO_BOUND_TRUNCATED" in output.stop_reasons
    assert [item.video_id for item in output.videos] == [f"video-{index}" for index in range(5)]


def test_phase3_owns_its_video_bound_instead_of_inheriting_phase2a() -> None:
    source = _bundle(Q12)
    prepared = prepare(source)
    contribution = _contributions(source)["L01_V001"]
    videos = tuple(
        VideoAggregateV1(
            video_id=f"video-{index:03d}",
            contributions=contribution,
            missing_clue_ids=(),
            score=float(100 - index),
            extensions={"fusion_strategy": DEFAULT_FUSION_STRATEGY},
        )
        for index in range(60)
    )

    output = build_aggregation_bundle(prepared, videos)

    # Phase 2A's max_videos_for_refinement is a Phase 5 budget, not the Phase 3
    # funnel width.  The promoted Phase 3 bound must not track it.
    assert source.bounds.max_videos == 5
    assert DEFAULT_MAX_VIDEOS == 50
    assert output.bounds.max_videos == 50
    assert len(output.videos) == 50
    assert output.bounds.truncated is True
    assert "PHASE3_VIDEO_BOUND_TRUNCATED" in output.stop_reasons


def test_promoted_default_fusion_strategy_is_normalized_soft_coverage() -> None:
    source = _bundle(Q17, ocr_runner=_ocr_one_to_many)

    output = aggregate_retrieval_bundle(source)

    assert DEFAULT_FUSION_STRATEGY == "normalized_soft_coverage"
    assert DEFAULT_FUSION_STRATEGY in FUSION_STRATEGIES
    assert output.videos
    for video in output.videos:
        assert video.extensions["fusion_strategy"] == "normalized_soft_coverage"
        assert video.extensions["fusion_version"] == "phase3-fusion-v1"
        assert video.extensions["required_clue_penalty"] == 1.0


def test_aggregation_bundle_chains_digest_and_authority_provenance() -> None:
    source = _bundle(Q17, ocr_runner=_ocr_one_to_many)
    output = aggregate_retrieval_bundle(source)

    assert output.source_bundle_digest == source.canonical_digest
    assert output.provenance.producer == "search-v2-phase3-aggregation"
    assert output.provenance.producer_version == "phase3-aggregation-v1"
    assert output.provenance.budget_profile_digest == source.provenance.budget_profile_digest
    assert output.provenance.authority_freeze_digest == source.provenance.authority_freeze_digest


def test_raw_authoritative_status_emits_valid_empty_aggregation() -> None:
    source = _bundle(Q12)
    raw = _replace_with_valid_digest(source, status="raw_only", candidates=(), evidence=())

    output = aggregate_retrieval_bundle(raw)

    assert output.status == "raw_only"
    assert output.videos == ()
    output.validate()


def test_aggregation_bundle_bytes_are_deterministic() -> None:
    source = _bundle(Q17, ocr_runner=_ocr_one_to_many)

    first = aggregate_retrieval_bundle(source)
    second = aggregate_retrieval_bundle(source)

    assert first.canonical_bytes() == second.canonical_bytes()
    assert len(first.videos) <= first.bounds.max_videos


def test_calibration_can_override_output_bound_without_mutating_source() -> None:
    source = _bundle(Q12)

    output = aggregate_retrieval_bundle(source, max_videos=50)

    assert source.bounds.max_videos == 5
    assert output.bounds.max_videos == 50
    assert output.source_bundle_digest == source.canonical_digest


@pytest.mark.parametrize("query_id", CURRENT_QUERY_IDS)
def test_all_25_current_year_queries_aggregate_losslessly(query_id: str) -> None:
    source = _bundle(query_id, ocr_runner=_ocr_one_to_many)

    first = aggregate_retrieval_bundle(source)
    second = aggregate_retrieval_bundle(source)

    first.validate()
    assert first.canonical_bytes() == second.canonical_bytes()
    assert len(first.videos) <= first.bounds.max_videos
    cited_ids = [
        evidence_id
        for video in first.videos
        for contribution in video.contributions
        for evidence_id in contribution.evidence_ids
    ]
    assert len(cited_ids) == len(source.evidence)
    assert set(cited_ids) == {item.evidence_id for item in source.evidence}


def test_q24_context_clue_survives_aggregation() -> None:
    source = _bundle("query-p1-24-kis", ocr_runner=_ocr_one_to_many)
    context_ids = {clue.clue_id for clue in source.clues if clue.temporal_role == "context"}
    output = aggregate_retrieval_bundle(source)

    assert context_ids
    assert context_ids.issubset(
        {contribution.clue_id for video in output.videos for contribution in video.contributions}
    )


def test_q22_partial_status_survives_aggregation() -> None:
    output = aggregate_retrieval_bundle(_bundle(Q22, ocr_runner=_ocr_one_to_many))

    assert output.status == "partial"
    assert output.videos


def test_q16_all_three_clues_survive_aggregation() -> None:
    source = _bundle("query-p1-16-trake", ocr_runner=_ocr_one_to_many)
    output = aggregate_retrieval_bundle(source)

    assert len(source.clues) == 3
    assert {item.clue_id for item in output.videos[0].contributions} == {
        item.clue_id for item in source.clues
    }


def test_q17_ocr_occurrences_survive_complete_aggregation() -> None:
    source = _bundle(Q17, ocr_runner=_ocr_one_to_many)
    output = aggregate_retrieval_bundle(source)
    cited = {
        evidence_id
        for video in output.videos
        for contribution in video.contributions
        for evidence_id in contribution.evidence_ids
    }

    assert {item.evidence_id for item in source.evidence if item.channel_id == "ocr_b"}.issubset(
        cited
    )


def _localization_fixture_bundle(
    source: RetrievalBundleV1,
    aggregation: AggregationBundleV1,
) -> LocalizationBundleV1:
    evidence_by_id = {item.evidence_id: item for item in source.evidence}
    localizations: list[LocalizationRecordV1] = []
    if aggregation.videos:
        for order_index, contribution in enumerate(aggregation.videos[0].contributions):
            frame = evidence_by_id[contribution.evidence_ids[0]].frame
            localization = LocalizationRecordV1(
                localization_id=f"loc-{order_index + 1:03d}",
                video_id=aggregation.videos[0].video_id,
                clue_id=contribution.clue_id,
                frame=frame,
                evidence_ids=contribution.evidence_ids,
                score=contribution.score,
                order_index=order_index,
                extensions={"fixture_role": "phase5-contract-shape"},
            )
            localization.validate()
            localizations.append(localization)
    bundle = LocalizationBundleV1(
        schema_version=aggregation.schema_version,
        interface_version=aggregation.interface_version,
        query=aggregation.query,
        status=aggregation.status,
        stop_reasons=aggregation.stop_reasons,
        localizations=tuple(localizations),
        bounds=aggregation.bounds,
        provenance=replace(
            aggregation.provenance,
            producer="search-v2-phase5-golden-fixture",
            producer_version="phase5-localization-fixture-v1",
        ),
        source_bundle_digest=hashlib.sha256(aggregation.canonical_bytes()).hexdigest(),
        extensions={"fixture_role": "24gb-lane-contract"},
    )
    bundle.validate()
    return bundle


def _golden_records() -> list[dict]:
    records: list[dict] = []
    for query_id in GOLDEN_QUERY_IDS:
        source = _bundle(query_id, ocr_runner=_ocr_one_to_many)
        aggregation = aggregate_retrieval_bundle(source)
        localization = _localization_fixture_bundle(source, aggregation)
        records.extend((source.to_record(), aggregation.to_record(), localization.to_record()))
    return records


def test_x6_golden_fixture_has_12_canonical_valid_stable_records() -> None:
    fixture_bytes = GOLDEN_FIXTURE.read_bytes()
    expected_bytes = b"".join(canonical_json_bytes(record) + b"\n" for record in _golden_records())

    assert b"\r" not in fixture_bytes
    assert fixture_bytes.endswith(b"\n")
    assert fixture_bytes == expected_bytes

    records = [json.loads(line) for line in fixture_bytes.decode("utf-8").splitlines()]
    assert len(records) == 12
    query_ids: list[str] = []
    type_counts = {"retrieval": 0, "aggregation": 0, "localization": 0}
    for record in records:
        query_ids.append(record["query"]["query_id"])
        if "canonical_digest" in record:
            bundle = RetrievalBundleV1.from_record(record)
            assert bundle.canonical_digest == canonical_payload_sha256(
                bundle.to_record(include_digest=False)
            )
            type_counts["retrieval"] += 1
        elif "videos" in record:
            bundle = AggregationBundleV1.from_record(record)
            type_counts["aggregation"] += 1
        else:
            bundle = LocalizationBundleV1.from_record(record)
            type_counts["localization"] += 1
        bundle.validate()

    assert type_counts == {"retrieval": 4, "aggregation": 4, "localization": 4}
    assert query_ids == [query_id for query_id in GOLDEN_QUERY_IDS for _ in range(3)]
