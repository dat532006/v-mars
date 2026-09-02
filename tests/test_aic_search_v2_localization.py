"""Phase 5 contest-cut tests over the locked bundles and existing service fixture."""

from __future__ import annotations

import hashlib
from dataclasses import replace
from types import SimpleNamespace

import pytest

from backend.aic.frame_identity import AuthoritativeFrameResolver
from backend.aic.fusion import FusedItem
from backend.aic.request_embeddings import RequestEmbeddingCache
from backend.aic.search_v2.aggregation import aggregate_retrieval_bundle
from backend.aic.search_v2.english_authority import ResolvedEnglishBinding
from backend.aic.search_v2.localization import (
    CONTEST_NEUTRAL_VERIFIER_WEIGHTS,
    PHASE5_CONTEST_MAX_FRAMES_PER_CLUE,
    PHASE5_CONTEST_MAX_REFINEMENT_VIDEOS,
    PHASE5_MAX_ROWS_SCORED,
    RefinementTarget,
    TargetSelection,
    apply_verifier_adjustments,
    build_localization_bundle,
    build_refinement_bundle,
    rematch_refinement,
    retain_within_video_candidates,
    run_within_video_refinement,
    select_final_slots,
    select_refinement_targets,
)
from backend.aic.search_v2.query_plan import canonical_payload_sha256
from backend.aic.search_v2.runtime import build_search_v2_pipeline
from backend.aic.search_v2.temporal import build_temporal_bundle
from tests.test_aic_search_v2_interfaces import (
    Q12,
    Q16,
    Q17,
    Q22,
    _bundle,
    _ocr_one_to_many,
    _rows,
)

pytest_plugins = ("tests.test_aic_service_api",)

Q24 = "query-p1-24-kis"


class _Resolver:
    def resolve(
        self,
        *,
        source_plan_digest: str,
        clue_id: str,
        clue_excerpt_sha256: str,
        clue_text_vi: str,
        deadline_monotonic=None,
    ) -> ResolvedEnglishBinding:
        del deadline_monotonic
        query_en = f"exact english for {clue_id}: {clue_text_vi}"
        return ResolvedEnglishBinding(
            source_plan_digest=source_plan_digest,
            clue_id=clue_id,
            clue_excerpt_sha256=clue_excerpt_sha256,
            query_en=query_en,
            query_en_sha256=hashlib.sha256(query_en.encode("utf-8")).hexdigest(),
            provenance="EXACT_TEST_AUTHORITY",
            authority_binding_digest=None,
        )


def _pipeline(query_id: str):
    row = _rows()[query_id]
    return build_search_v2_pipeline(
        query_id=query_id,
        query_type=row["query_type"],
        source_text=row["source_text"],
    )


def _clue_texts(query_id: str) -> dict[str, str]:
    return {clue.clue_id: clue.clue_text for clue in _pipeline(query_id).source_plan.semantic_clues}


def _temporal(query_id: str):
    source = _bundle(query_id, ocr_runner=_ocr_one_to_many)
    aggregation = aggregate_retrieval_bundle(source)
    return source, build_temporal_bundle(aggregation, source.evidence, clues=source.clues)


def _target(query_id: str, *, video_id: str = "L21_V001") -> RefinementTarget:
    source = _bundle(query_id, ocr_runner=_ocr_one_to_many)
    clue = source.clues[0]
    clue_text = _clue_texts(query_id)[clue.clue_id]
    binding = _Resolver().resolve(
        source_plan_digest=source.query.source_plan_digest,
        clue_id=clue.clue_id,
        clue_excerpt_sha256=clue.clue_excerpt_sha256,
        clue_text_vi=clue_text,
    )
    return RefinementTarget(
        video_id=video_id,
        clue_id=clue.clue_id,
        clue_excerpt_sha256=clue.clue_excerpt_sha256,
        query_vi=clue_text,
        query_en=binding.query_en,
        query_en_sha256=binding.query_en_sha256,
        binding_provenance=binding.provenance,
    )


def _legacy_100() -> list[FusedItem]:
    return [
        FusedItem(
            video_id=f"L99_V{index // 20:03d}",
            frame_id=str(10000 + index),
            score=1.0 / (index + 1),
            first_seen_rank0=index,
            arm_ranks=(("arm1", index),),
        )
        for index in range(100)
    ]


def test_contest_constants_are_the_human_selected_structural_cut() -> None:
    assert PHASE5_CONTEST_MAX_REFINEMENT_VIDEOS == 5
    assert PHASE5_CONTEST_MAX_FRAMES_PER_CLUE == 1
    assert PHASE5_MAX_ROWS_SCORED == 9480
    assert CONTEST_NEUTRAL_VERIFIER_WEIGHTS.to_record() == {
        "supported": 1.0,
        "abstain": 1.0,
        "contradicted": 1.0,
        "unavailable": 1.0,
    }


def test_t51_q24_keeps_context_and_event_clues_without_self_translation() -> None:
    source, temporal = _temporal(Q24)
    selection = select_refinement_targets(
        temporal,
        source_clues=source.clues,
        clue_text_by_id=_clue_texts(Q24),
        resolver=_Resolver(),
    )

    assert len(selection.admitted_video_ids) <= 5
    assert len(selection.targets) <= 15
    assert {target.clue_id for target in selection.targets} == {
        clue.clue_id for clue in source.clues
    }
    assert any(clue.temporal_role == "context" for clue in source.clues)
    assert all(
        target.query_en_sha256 == hashlib.sha256(target.query_en.encode()).hexdigest()
        for target in selection.targets
    )


def test_t52_reuses_existing_full_row_engine_and_request_embedding_cache(service) -> None:
    first = _target(Q12, video_id="L21_V001")
    second = replace(first, video_id="L21_V002")
    cache = RequestEmbeddingCache()
    runs = run_within_video_refinement(
        service,
        TargetSelection(
            targets=(first, second),
            stop_reasons=(),
            admitted_video_ids=(first.video_id, second.video_id),
        ),
        embedding_cache=cache,
    )

    assert runs.rows_scored == 60
    assert len(runs.runs) == 2
    assert all(run.rows_scored == 30 for run in runs.runs)
    assert all(len(run.frames) == 1 and run.truncated for run in runs.runs)
    assert cache.misses == 1
    assert cache.hits == 1
    assert all(frame.candidate.row.n >= 1 for run in runs.runs for frame in run.frames)
    assert all(frame.candidate.row.frame_idx >= 0 for run in runs.runs for frame in run.frames)


def test_phase5_multi_frame_retention_preserves_original_ranks_and_bound() -> None:
    candidates = tuple(
        SimpleNamespace(row=SimpleNamespace(video_id="L21_V001", frame_idx=value))
        for value in (10, 20, 30, 40, 50, 60)
    )
    retained, truncated = retain_within_video_candidates(candidates, max_frames_per_clue=3)
    assert [rank for rank, _ in retained] == [1, 2, 3]
    assert [item.row.frame_idx for _, item in retained] == [10, 20, 30]
    assert truncated is True


def test_phase5_shot_diverse_retention_prefers_distinct_known_shots() -> None:
    candidates = tuple(
        SimpleNamespace(row=SimpleNamespace(video_id="L21_V001", frame_idx=value))
        for value in (10, 20, 30, 40, 50)
    )
    shot_map = {
        ("L21_V001", 10): 1,
        ("L21_V001", 20): 1,
        ("L21_V001", 30): 2,
        ("L21_V001", 40): 2,
        ("L21_V001", 50): 3,
    }
    retained, truncated = retain_within_video_candidates(
        candidates,
        max_frames_per_clue=3,
        shot_map=shot_map,
        shot_diverse=True,
    )
    assert [rank for rank, _ in retained] == [1, 3, 5]
    assert truncated is True


def test_phase5_rows_bound_skips_whole_video_instead_of_partial_scoring(service) -> None:
    target = _target(Q12, video_id="L21_V001")
    runs = run_within_video_refinement(
        service,
        TargetSelection(targets=(target,), stop_reasons=(), admitted_video_ids=(target.video_id,)),
        max_frames_per_clue=5,
        max_rows_scored=29,
    )
    assert runs.rows_scored == 0
    assert runs.runs == ()
    assert "PHASE5_ROW_BUDGET_EXHAUSTED" in runs.stop_reasons


@pytest.mark.parametrize("query_id", (Q12, Q16, Q17, Q22, Q24))
def test_t58_locked_chain_validates_and_preserves_authoritative_rows(
    service, query_id: str
) -> None:
    source, temporal = _temporal(query_id)
    targets: list[RefinementTarget] = []
    for clue in source.clues:
        clue_text = _clue_texts(query_id)[clue.clue_id]
        binding = _Resolver().resolve(
            source_plan_digest=source.query.source_plan_digest,
            clue_id=clue.clue_id,
            clue_excerpt_sha256=clue.clue_excerpt_sha256,
            clue_text_vi=clue_text,
        )
        targets.append(
            RefinementTarget(
                video_id="L21_V001",
                clue_id=clue.clue_id,
                clue_excerpt_sha256=clue.clue_excerpt_sha256,
                query_vi=clue_text,
                query_en=binding.query_en,
                query_en_sha256=binding.query_en_sha256,
                binding_provenance=binding.provenance,
            )
        )
    cache = RequestEmbeddingCache()
    runs = run_within_video_refinement(
        service,
        TargetSelection(
            targets=tuple(targets),
            stop_reasons=temporal.stop_reasons,
            admitted_video_ids=("L21_V001",),
        ),
        embedding_cache=cache,
    )
    arm = service.arms[next(iter(service.arms))]
    resolver = AuthoritativeFrameResolver(service.corpus(arm.corpus_dir).rows)
    refinement = build_refinement_bundle(
        source,
        temporal,
        runs,
        frame_resolver=resolver,
    )
    rematch = rematch_refinement(refinement, temporal)
    localization = build_localization_bundle(refinement, rematch)

    refinement.validate()
    rematch.bundle.validate()
    localization.validate()
    assert runs.rows_scored <= PHASE5_MAX_ROWS_SCORED
    assert localization.source_bundle_digest == refinement.canonical_digest
    evidence_by_id = {item.evidence_id: item for item in refinement.evidence}
    for item in localization.localizations:
        evidence = evidence_by_id[item.evidence_ids[0]]
        assert item.frame == evidence.frame
        row = resolver.resolve(item.video_id, item.frame.official_n)
        assert row.frame_idx == item.frame.frame_idx
        clue = next(clue for clue in source.clues if clue.clue_id == item.clue_id)
        assert evidence.clue_excerpt_sha256 == clue.clue_excerpt_sha256
    assert len(localization.localizations) <= 5 * 3 * 1


def test_t56_raw_authoritative_status_emits_no_localizations(service) -> None:
    source, temporal = _temporal(Q12)
    target = _target(Q12)
    runs = run_within_video_refinement(
        service,
        TargetSelection(targets=(target,), stop_reasons=(), admitted_video_ids=(target.video_id,)),
    )
    arm = service.arms[next(iter(service.arms))]
    resolver = AuthoritativeFrameResolver(service.corpus(arm.corpus_dir).rows)
    refinement = build_refinement_bundle(source, temporal, runs, frame_resolver=resolver)
    raw = replace(refinement, status="raw_only", candidates=(), evidence=())
    raw = replace(
        raw,
        canonical_digest=canonical_payload_sha256(raw.to_record(include_digest=False)),
    )
    raw.validate()

    localization = build_localization_bundle(raw, rematch_refinement(raw, temporal))

    assert localization.localizations == ()
    assert localization.status == "raw_only"


def test_x2_empty_results_is_identity_on_scores_order_and_candidate_count(service) -> None:
    source, temporal = _temporal(Q12)
    target = _target(Q12)
    runs = run_within_video_refinement(
        service,
        TargetSelection(targets=(target,), stop_reasons=(), admitted_video_ids=(target.video_id,)),
    )
    arm = service.arms[next(iter(service.arms))]
    refinement = build_refinement_bundle(
        source,
        temporal,
        runs,
        frame_resolver=AuthoritativeFrameResolver(service.corpus(arm.corpus_dir).rows),
    )
    localization = build_localization_bundle(refinement, rematch_refinement(refinement, temporal))

    adjusted = apply_verifier_adjustments(localization, ())

    assert adjusted.localizations == localization.localizations
    assert [item.score for item in adjusted.localizations] == [
        item.score for item in localization.localizations
    ]
    assert adjusted.extensions["verifier_adjustment"]["empty_results_neutral"] is True


def test_x3_returns_100_unique_official_slots_and_keeps_legacy_baseline(service) -> None:
    source, temporal = _temporal(Q12)
    target = _target(Q12)
    runs = run_within_video_refinement(
        service,
        TargetSelection(targets=(target,), stop_reasons=(), admitted_video_ids=(target.video_id,)),
    )
    arm = service.arms[next(iter(service.arms))]
    refinement = build_refinement_bundle(
        source,
        temporal,
        runs,
        frame_resolver=AuthoritativeFrameResolver(service.corpus(arm.corpus_dir).rows),
    )
    localization = build_localization_bundle(refinement, rematch_refinement(refinement, temporal))

    selected = select_final_slots(localization, _legacy_100(), shot_map=None)

    assert selected.fallback_used is False
    assert selected.baseline_used is True
    assert len(selected.slots) == 100
    assert len({(item.video_id, item.frame_id) for item in selected.slots}) == 100
    assert any("search_v2_phase5" in item.arms for item in selected.slots)
    assert any("legacy_fused" in item.arms for item in selected.slots)


def test_x3_failure_falls_back_to_exact_legacy_order() -> None:
    source, temporal = _temporal(Q12)
    empty = build_localization_bundle(
        replace(
            source,
            status="raw_only",
            candidates=(),
            evidence=(),
            canonical_digest=canonical_payload_sha256(
                replace(source, status="raw_only", candidates=(), evidence=()).to_record(
                    include_digest=False
                )
            ),
        ),
        rematch_refinement(
            replace(
                source,
                status="raw_only",
                candidates=(),
                evidence=(),
                canonical_digest=canonical_payload_sha256(
                    replace(source, status="raw_only", candidates=(), evidence=()).to_record(
                        include_digest=False
                    )
                ),
            ),
            temporal,
        ),
    )
    baseline = _legacy_100()

    selected = select_final_slots(empty, baseline[:10], shot_map=None)

    assert selected.fallback_used is True
    assert list(selected.slots) == baseline[:10]
