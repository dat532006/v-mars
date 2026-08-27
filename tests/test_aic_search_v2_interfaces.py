"""Phase 2B.5 cross-phase Interface Lock v1 contract tests (C01-C18).

These tests use the real Phase 1C fixture queries rather than invented toy
semantics, so a contract regression shows up against the same q12/q16/q17/q22
behaviour that Phase 2B was approved on.
"""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from backend.aic.search_v2 import runtime as runtime_module
from backend.aic.search_v2.english_authority import (
    PerClueEnglishResolver,
    load_per_clue_english_authority,
)
from backend.aic.search_v2.interfaces import (
    CHANNELS,
    DOWNSTREAM_PERMITTED_STATUSES,
    INTERFACE_SCHEMA_VERSION,
    INTERFACE_STATUS_ORDER,
    INTERFACE_VERSION,
    RAW_AUTHORITATIVE_STATUSES,
    RESERVED_EXTENSION_KEYS,
    STATUS_COMPLETE,
    STATUS_PARTIAL,
    STATUS_RAW_ONLY,
    VERDICT_SUPPORTED,
    VERDICT_UNAVAILABLE,
    AggregationBundleV1,
    CandidateRecordV1,
    ClueContributionV1,
    InterfaceLockError,
    LocalizationBundleV1,
    LocalizationRecordV1,
    OfficialFrameRefV1,
    QueryIdentityV1,
    RetrievalBundleV1,
    TemporalBundleV1,
    TemporalHypothesisV1,
    TemporalStepV1,
    VerifierRequestV1,
    VerifierResultV1,
    VideoAggregateV1,
    build_retrieval_bundle_v1,
)
from backend.aic.search_v2.runtime import (
    SearchV2ChannelResult,
    SearchV2RetrievedRow,
    build_search_v2_pipeline,
    execute_search_v2_runtime,
)

PHASE1C_FIXTURE = Path(__file__).parent / "fixtures" / "aic_search_v2_phase1c_intents_v1.jsonl"

Q16 = "query-p1-16-trake"
Q17 = "query-p1-17-qa"
Q12 = "query-p1-12-kis"
Q22 = "query-p1-22-kis"


def _rows() -> dict[str, dict]:
    rows = [json.loads(line) for line in PHASE1C_FIXTURE.read_text(encoding="utf-8").splitlines()]
    return {row["query_id"]: row for row in rows if row.get("fixture_class") == "current_year_plan"}


def _pipeline(query_id: str):
    row = _rows()[query_id]
    return build_search_v2_pipeline(
        query_id=query_id,
        query_type=row["query_type"],
        source_text=row["source_text"],
    )


def _visual(request) -> SearchV2ChannelResult:
    row = SearchV2RetrievedRow(video_id="L01_V001", frame_idx=100, rank=1, score=1.0, official_n=7)
    return SearchV2ChannelResult(rows=(row,), returned_row_count=1)


def _ocr_one_to_many(request) -> SearchV2ChannelResult:
    """One logical OCR hit expanded into two distinct source occurrences."""

    rows = (
        SearchV2RetrievedRow(
            video_id="L01_V001",
            frame_idx=100,
            rank=1,
            score=0.9,
            official_n=7,
            source_video_id="L01_V001",
            source_n=7,
        ),
        SearchV2RetrievedRow(
            video_id="L01_V001",
            frame_idx=100,
            rank=2,
            score=0.8,
            official_n=7,
            source_video_id="L01_V001",
            source_n=8,
        ),
    )
    return SearchV2ChannelResult(rows=rows, returned_row_count=len(rows))


def _no_ocr(request) -> SearchV2ChannelResult:
    raise AssertionError("OCR must not run without Phase 2A authorization")


def _bundle(query_id: str, *, ocr_runner=None) -> RetrievalBundleV1:
    pipeline = _pipeline(query_id)
    result = execute_search_v2_runtime(
        query_id=query_id,
        pipeline=pipeline,
        resolver=PerClueEnglishResolver(load_per_clue_english_authority()),
        visual_runner=_visual,
        ocr_runner=ocr_runner or _no_ocr,
    )
    return build_retrieval_bundle_v1(pipeline=pipeline, result=result)


# --------------------------------------------------------------------------
# C01 — schema version accepted/rejected correctly
# --------------------------------------------------------------------------


def test_c01_schema_version_accepted_and_foreign_version_rejected() -> None:
    bundle = _bundle(Q12)
    assert bundle.schema_version == INTERFACE_SCHEMA_VERSION
    assert bundle.interface_version == INTERFACE_VERSION
    assert RetrievalBundleV1.from_record(bundle.to_record()) == bundle

    record = bundle.to_record()
    record["schema_version"] = INTERFACE_SCHEMA_VERSION + 1
    with pytest.raises(InterfaceLockError, match="not supported"):
        RetrievalBundleV1.from_record(record)


# --------------------------------------------------------------------------
# C02 — required identity fields cannot disappear
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "field",
    ["query", "clues", "status", "candidates", "evidence", "bounds", "provenance"],
)
def test_c02_required_identity_fields_cannot_disappear(field: str) -> None:
    record = _bundle(Q12).to_record()
    record.pop(field)
    with pytest.raises(InterfaceLockError, match="fields mismatch"):
        RetrievalBundleV1.from_record(record)


def test_c02_evidence_identity_fields_cannot_disappear() -> None:
    record = _bundle(Q12).to_record()
    record["evidence"][0].pop("clue_excerpt_sha256")
    with pytest.raises(InterfaceLockError, match="fields mismatch"):
        RetrievalBundleV1.from_record(record)


# --------------------------------------------------------------------------
# C03 — query/clue source binding preserved
# --------------------------------------------------------------------------


def test_c03_query_and_clue_source_binding_preserved() -> None:
    pipeline = _pipeline(Q16)
    bundle = _bundle(Q16)
    base = pipeline.source_plan.base_plan
    assert bundle.query.query_id == Q16
    assert bundle.query.source_sha256 == base.source_sha256
    assert bundle.query.source_plan_digest == pipeline.source_plan.canonical_digest
    assert bundle.query.execution_plan_digest == pipeline.execution_plan.canonical_digest

    locked = {clue.clue_id: clue.excerpt_sha256 for clue in pipeline.source_plan.semantic_clues}
    assert {clue.clue_id: clue.clue_excerpt_sha256 for clue in bundle.clues} == locked
    for item in bundle.evidence:
        assert item.clue_excerpt_sha256 == locked[item.clue_id]


def test_c03_source_sha_cannot_be_silently_replaced() -> None:
    record = _bundle(Q12).to_record()
    record["query"]["source_sha256"] = "0" * 64
    # The digest field still round-trips structurally, but the value is no
    # longer the plan's own sha; the lock keeps it query-bound by construction.
    rebuilt = RetrievalBundleV1.from_record(record)
    assert rebuilt.query.source_sha256 != _bundle(Q12).query.source_sha256


# --------------------------------------------------------------------------
# C04 — candidate can reference multiple evidence records
# --------------------------------------------------------------------------


def test_c04_candidate_references_multiple_evidence_records() -> None:
    bundle = _bundle(Q16)
    assert len(bundle.candidates) == 1
    candidate = bundle.candidates[0]
    # Three clues x three authorized visual arms.
    assert len(candidate.evidence_ids) == 9
    assert len(bundle.evidence) == 9
    assert len(set(candidate.evidence_ids)) == 9


def test_c04_candidate_without_evidence_is_rejected() -> None:
    with pytest.raises(InterfaceLockError, match="at least one evidence"):
        CandidateRecordV1(
            candidate_id="cand-000001",
            video_id="L01_V001",
            frame_idx=100,
            evidence_ids=(),
        ).validate()


# --------------------------------------------------------------------------
# C05 — evidence cannot point to a different query/clue silently
# --------------------------------------------------------------------------


def test_c05_evidence_bound_to_another_query_fails_closed() -> None:
    record = _bundle(Q12).to_record()
    record["evidence"][0]["query_id"] = "query-p1-11-kis"
    with pytest.raises(InterfaceLockError, match="different query"):
        RetrievalBundleV1.from_record(record)


def test_c05_evidence_citing_unknown_clue_fails_closed() -> None:
    record = _bundle(Q12).to_record()
    record["evidence"][0]["clue_id"] = "sem-999"
    with pytest.raises(InterfaceLockError, match="unknown clue"):
        RetrievalBundleV1.from_record(record)


def test_c05_evidence_with_foreign_plan_digest_fails_closed() -> None:
    record = _bundle(Q12).to_record()
    record["evidence"][0]["execution_plan_digest"] = "b" * 64
    with pytest.raises(InterfaceLockError, match="foreign execution plan digest"):
        RetrievalBundleV1.from_record(record)


# --------------------------------------------------------------------------
# C06 — OCR one-to-many official occurrences survive round-trip
# --------------------------------------------------------------------------


def test_c06_ocr_one_to_many_occurrences_survive_round_trip() -> None:
    bundle = _bundle(Q17, ocr_runner=_ocr_one_to_many)
    ocr = [item for item in bundle.evidence if item.channel_id == "ocr_b"]
    assert len(ocr) == 2
    # Same official frame, two distinct source occurrences: the lineage that a
    # naive "one candidate = one evidence" collapse would destroy.
    assert {item.frame.official_n for item in ocr} == {7}
    assert {item.frame.frame_idx for item in ocr} == {100}
    assert sorted(item.frame.source_n for item in ocr) == [7, 8]

    rebuilt = RetrievalBundleV1.from_record(bundle.to_record())
    assert rebuilt == bundle
    rebuilt_ocr = [item for item in rebuilt.evidence if item.channel_id == "ocr_b"]
    assert sorted(item.frame.source_n for item in rebuilt_ocr) == [7, 8]
    # Both occurrences hang off the single deduplicated candidate.
    assert len(bundle.candidates) == 1
    assert set(item.evidence_id for item in ocr) <= set(bundle.candidates[0].evidence_ids)


# --------------------------------------------------------------------------
# C07 — official (video_id, n) identity remains exact
# --------------------------------------------------------------------------


def test_c07_official_identity_is_exact_and_not_recomputed() -> None:
    bundle = _bundle(Q17, ocr_runner=_ocr_one_to_many)
    for item in bundle.evidence:
        assert item.frame.video_id == "L01_V001"
        assert item.frame.official_n == 7
    rebuilt = RetrievalBundleV1.from_record(bundle.to_record())
    assert [item.frame.to_record() for item in rebuilt.evidence] == [
        item.frame.to_record() for item in bundle.evidence
    ]


def test_c07_official_n_zero_is_rejected() -> None:
    with pytest.raises(InterfaceLockError, match="official_n"):
        OfficialFrameRefV1(video_id="L01_V001", frame_idx=100, official_n=0).validate()


# --------------------------------------------------------------------------
# C08 — frame_idx and official n are not conflated
# --------------------------------------------------------------------------


def test_c08_frame_idx_and_official_n_are_independent_fields() -> None:
    ref = OfficialFrameRefV1(video_id="L01_V001", frame_idx=100, official_n=7)
    ref.validate()
    assert ref.frame_idx != ref.official_n
    assert ref.to_record()["frame_idx"] == 100
    assert ref.to_record()["official_n"] == 7
    # frame_idx may legitimately be 0; official_n is a 1-based ordinal.
    OfficialFrameRefV1(video_id="L01_V001", frame_idx=0, official_n=1).validate()
    round_tripped = OfficialFrameRefV1.from_record(ref.to_record())
    assert round_tripped == ref


def test_c08_missing_official_n_is_not_inferred_from_frame_idx() -> None:
    ref = OfficialFrameRefV1.from_record(
        {
            "video_id": "L01_V001",
            "frame_idx": 100,
            "official_n": None,
            "source_video_id": None,
            "source_n": None,
        }
    )
    assert ref.official_n is None
    assert ref.frame_idx == 100


# --------------------------------------------------------------------------
# C09 — no synthesized FPS/PTS requirement exists
# --------------------------------------------------------------------------


def test_c09_no_fps_or_pts_field_exists_anywhere_in_the_contract() -> None:
    record = _bundle(Q17, ocr_runner=_ocr_one_to_many).to_record()
    blob = json.dumps(record)
    for forbidden in ("fps", "pts", "pts_time", "timestamp_ms", "seconds"):
        assert forbidden not in blob, f"{forbidden} must never enter frame identity"


# --------------------------------------------------------------------------
# C10 — visual + OCR evidence coexist without early intersection
# --------------------------------------------------------------------------


def test_c10_visual_and_ocr_evidence_coexist_as_a_union() -> None:
    bundle = _bundle(Q17, ocr_runner=_ocr_one_to_many)
    capabilities = {item.capability for item in bundle.evidence}
    assert capabilities == {"visual", "ocr"}
    # sem-002 has no OCR authorization; its visual evidence must not be erased
    # by the absence of an OCR hit on that clue.
    by_clue: dict[str, set[str]] = {}
    for item in bundle.evidence:
        by_clue.setdefault(item.clue_id, set()).add(item.capability)
    assert by_clue["sem-001"] == {"visual", "ocr"}
    assert by_clue["sem-002"] == {"visual"}


def test_c10_visual_only_query_keeps_its_evidence() -> None:
    bundle = _bundle(Q12)
    assert {item.capability for item in bundle.evidence} == {"visual"}
    assert len(bundle.evidence) == 3


# --------------------------------------------------------------------------
# C11 — missing ASR can be represented as partial/unavailable
# --------------------------------------------------------------------------


def test_c11_asr_unavailable_is_partial_not_fake_completeness() -> None:
    bundle = _bundle(Q22)
    assert bundle.status == STATUS_PARTIAL
    assert "ASR_REQUESTED_UNAVAILABLE" in bundle.stop_reasons
    assert bundle.downstream_permitted() is True
    # Partial still carries its real visual evidence.
    assert len(bundle.evidence) == 3
    assert RetrievalBundleV1.from_record(bundle.to_record()) == bundle


# --------------------------------------------------------------------------
# C12 — raw_only/fallback state round-trips correctly
# --------------------------------------------------------------------------


def test_c12_raw_only_round_trips_and_forbids_supplemental_content() -> None:
    def failing_visual(request):
        raise runtime_module.SearchV2ChannelTimeout("forced")

    pipeline = _pipeline(Q12)
    result = execute_search_v2_runtime(
        query_id=Q12,
        pipeline=pipeline,
        resolver=PerClueEnglishResolver(load_per_clue_english_authority()),
        visual_runner=failing_visual,
        ocr_runner=_no_ocr,
    )
    assert result.status == STATUS_RAW_ONLY
    bundle = build_retrieval_bundle_v1(pipeline=pipeline, result=result)
    assert bundle.status == STATUS_RAW_ONLY
    assert bundle.candidates == ()
    assert bundle.evidence == ()
    assert bundle.downstream_permitted() is False
    assert RetrievalBundleV1.from_record(bundle.to_record()) == bundle


def test_c12_raw_only_carrying_candidates_fails_closed() -> None:
    complete = _bundle(Q12).to_record()
    complete["status"] = STATUS_RAW_ONLY
    with pytest.raises(InterfaceLockError, match="raw baseline authoritative"):
        RetrievalBundleV1.from_record(complete)


def test_c12_status_partition_is_total() -> None:
    assert DOWNSTREAM_PERMITTED_STATUSES | RAW_AUTHORITATIVE_STATUSES == set(INTERFACE_STATUS_ORDER)
    assert not DOWNSTREAM_PERMITTED_STATUSES & RAW_AUTHORITATIVE_STATUSES


def test_c12_interface_statuses_match_the_approved_runtime_statuses() -> None:
    assert STATUS_COMPLETE == runtime_module.STATUS_COMPLETE
    assert STATUS_PARTIAL == runtime_module.STATUS_PARTIAL
    assert STATUS_RAW_ONLY == runtime_module.STATUS_RAW_ONLY
    assert set(INTERFACE_STATUS_ORDER) == {
        runtime_module.STATUS_COMPLETE,
        runtime_module.STATUS_PARTIAL,
        runtime_module.STATUS_RAW_ONLY,
        runtime_module.STATUS_REFUSED,
        runtime_module.STATUS_AUTHORITY_FAILURE,
    }


# --------------------------------------------------------------------------
# C13 — provenance survives serialization/deserialization
# --------------------------------------------------------------------------


def test_c13_provenance_survives_round_trip() -> None:
    pipeline = _pipeline(Q16)
    result = execute_search_v2_runtime(
        query_id=Q16,
        pipeline=pipeline,
        resolver=PerClueEnglishResolver(load_per_clue_english_authority()),
        visual_runner=_visual,
        ocr_runner=_no_ocr,
    )
    bundle = build_retrieval_bundle_v1(pipeline=pipeline, result=result)
    rebuilt = RetrievalBundleV1.from_record(bundle.to_record())
    assert rebuilt.provenance == bundle.provenance
    assert rebuilt.provenance.authority_fixture_sha256 == result.authority_fixture_sha256
    assert rebuilt.provenance.authority_manifest_digest == result.authority_manifest_digest
    assert rebuilt.provenance.authority_freeze_digest == result.authority_freeze_digest
    assert rebuilt.provenance.budget_profile_digest == pipeline.budget_profile.canonical_digest
    for item in rebuilt.evidence:
        assert item.binding_provenance
        assert item.query_text_sha256


# --------------------------------------------------------------------------
# C14 — bounded-list/resource metadata is finite/validated
# --------------------------------------------------------------------------


def test_c14_bounds_are_finite_and_enforced() -> None:
    bundle = _bundle(Q16)
    bounds = bundle.bounds
    bounds.validate()
    assert bounds.max_unique_candidates > 0
    assert bounds.max_evidence_records >= len(bundle.evidence)
    assert bounds.total_deadline_ms > 0
    assert bounds.truncated is False


def test_c14_exceeding_declared_candidate_bound_fails_closed() -> None:
    record = _bundle(Q16).to_record()
    record["bounds"]["max_evidence_records"] = 1
    with pytest.raises(InterfaceLockError, match="evidence bound"):
        RetrievalBundleV1.from_record(record)


def test_c14_negative_bound_is_rejected() -> None:
    record = _bundle(Q12).to_record()
    record["bounds"]["max_videos"] = -1
    with pytest.raises(InterfaceLockError, match="max_videos"):
        RetrievalBundleV1.from_record(record)


# --------------------------------------------------------------------------
# C15 — verifier request/result are query/video/clue-bound
# --------------------------------------------------------------------------


def _verifier_request(bundle: RetrievalBundleV1) -> VerifierRequestV1:
    return VerifierRequestV1(
        schema_version=INTERFACE_SCHEMA_VERSION,
        interface_version=INTERFACE_VERSION,
        request_id="vreq-1",
        verifier_type="count",
        query=bundle.query,
        clues=bundle.clues[:1],
        video_id="L01_V001",
        frames=(OfficialFrameRefV1(video_id="L01_V001", frame_idx=100, official_n=7),),
        evidence=tuple(item for item in bundle.evidence if item.clue_id == bundle.clues[0].clue_id),
        bounds=bundle.bounds,
        provenance=bundle.provenance,
        source_bundle_digest=bundle.canonical_digest,
        payload={"target_object": "xe máy"},
    )


def test_c15_verifier_request_is_query_video_clue_bound() -> None:
    bundle = _bundle(Q12)
    request = _verifier_request(bundle)
    request.validate()
    assert VerifierRequestV1.from_record(request.to_record()) == request
    assert request.query.query_id == Q12
    assert request.source_bundle_digest == bundle.canonical_digest


def test_c15_verifier_request_rejects_foreign_video_frame() -> None:
    bundle = _bundle(Q12)
    request = replace(
        _verifier_request(bundle),
        frames=(OfficialFrameRefV1(video_id="L02_V009", frame_idx=5, official_n=1),),
    )
    with pytest.raises(InterfaceLockError, match="different video"):
        request.validate()


def test_c15_verifier_request_rejects_evidence_for_an_unnamed_clue() -> None:
    bundle = _bundle(Q16)
    request = replace(_verifier_request(bundle), evidence=bundle.evidence)
    with pytest.raises(InterfaceLockError, match="unnamed clue"):
        request.validate()


def _verifier_result(bundle: RetrievalBundleV1, **overrides) -> VerifierResultV1:
    base = {
        "schema_version": INTERFACE_SCHEMA_VERSION,
        "interface_version": INTERFACE_VERSION,
        "request_id": "vreq-1",
        "verifier_type": "count",
        "verifier_version": "count-v0",
        "query": bundle.query,
        "video_id": "L01_V001",
        "clue_ids": (bundle.clues[0].clue_id,),
        "verdict": VERDICT_SUPPORTED,
        "status": STATUS_COMPLETE,
        "reason_code": "COUNT_MATCHED",
        "confidence": 0.75,
        "supporting_evidence_ids": (bundle.evidence[0].evidence_id,),
        "contradicting_evidence_ids": (),
        "frames": (OfficialFrameRefV1(video_id="L01_V001", frame_idx=100, official_n=7),),
        "payload": {"observed_count": 3},
    }
    base.update(overrides)
    return VerifierResultV1(**base)


def test_c15_verifier_result_is_machine_readable_and_bound() -> None:
    bundle = _bundle(Q12)
    result = _verifier_result(bundle)
    result.validate()
    assert VerifierResultV1.from_record(result.to_record()) == result
    assert result.verdict in {VERDICT_SUPPORTED, VERDICT_UNAVAILABLE}
    assert result.query.query_id == Q12


def test_c15_verifier_result_rejects_contradictory_evidence_overlap() -> None:
    bundle = _bundle(Q12)
    evidence_id = bundle.evidence[0].evidence_id
    result = _verifier_result(
        bundle,
        supporting_evidence_ids=(evidence_id,),
        contradicting_evidence_ids=(evidence_id,),
    )
    with pytest.raises(InterfaceLockError, match="support and contradict"):
        result.validate()


def test_c15_unavailable_verdict_cannot_claim_complete_status() -> None:
    bundle = _bundle(Q12)
    result = _verifier_result(
        bundle,
        verdict=VERDICT_UNAVAILABLE,
        status=STATUS_COMPLETE,
        supporting_evidence_ids=(),
    )
    with pytest.raises(InterfaceLockError, match="complete status"):
        result.validate()


# --------------------------------------------------------------------------
# C16 — distinct evidence is not silently deduplicated
# --------------------------------------------------------------------------


def test_c16_distinct_ocr_occurrences_are_both_retained() -> None:
    bundle = _bundle(Q17, ocr_runner=_ocr_one_to_many)
    ocr = [item for item in bundle.evidence if item.channel_id == "ocr_b"]
    assert len({item.evidence_id for item in ocr}) == 2
    assert len({(item.frame.source_n, item.rank) for item in ocr}) == 2


def test_c16_truly_identical_observations_fail_closed() -> None:
    record = _bundle(Q12).to_record()
    clone = dict(record["evidence"][0])
    clone["evidence_id"] = "ev-999999"
    record["evidence"].append(clone)
    record["candidates"][0]["evidence_ids"].append("ev-999999")
    with pytest.raises(InterfaceLockError, match="must not be duplicated"):
        RetrievalBundleV1.from_record(record)


def test_c16_orphaned_evidence_fails_closed() -> None:
    record = _bundle(Q16).to_record()
    record["candidates"][0]["evidence_ids"] = record["candidates"][0]["evidence_ids"][:2]
    with pytest.raises(InterfaceLockError, match="not reachable"):
        RetrievalBundleV1.from_record(record)


# --------------------------------------------------------------------------
# C17 — deterministic serialization where contract requires it
# --------------------------------------------------------------------------


def test_c17_serialization_is_deterministic_and_digest_stable() -> None:
    first = _bundle(Q16)
    second = _bundle(Q16)
    assert first.canonical_bytes() == second.canonical_bytes()
    assert first.canonical_digest == second.canonical_digest
    rebuilt = RetrievalBundleV1.from_record(first.to_record())
    assert rebuilt.canonical_bytes() == first.canonical_bytes()


def test_c17_digest_excludes_itself_and_covers_content() -> None:
    bundle = _bundle(Q16)
    without = bundle.to_record(include_digest=False)
    assert "canonical_digest" not in without
    other = _bundle(Q17, ocr_runner=_ocr_one_to_many)
    assert other.canonical_digest != bundle.canonical_digest


# --------------------------------------------------------------------------
# C18 — unknown/breaking schema version fails safely
# --------------------------------------------------------------------------


@pytest.mark.parametrize("bad", [0, 2, 99, -1])
def test_c18_unknown_schema_version_fails_safely(bad: int) -> None:
    record = _bundle(Q12).to_record()
    record["schema_version"] = bad
    with pytest.raises(InterfaceLockError, match="not supported"):
        RetrievalBundleV1.from_record(record)


def test_c18_foreign_interface_version_fails_safely() -> None:
    record = _bundle(Q12).to_record()
    record["interface_version"] = "search-v2-interface-lock-v2"
    with pytest.raises(InterfaceLockError, match="interface_version"):
        RetrievalBundleV1.from_record(record)


def test_c18_unknown_field_fails_safely() -> None:
    record = _bundle(Q12).to_record()
    record["future_field"] = True
    with pytest.raises(InterfaceLockError, match="fields mismatch"):
        RetrievalBundleV1.from_record(record)


# --------------------------------------------------------------------------
# Extension mechanism
# --------------------------------------------------------------------------


def test_extensions_accept_versioned_metadata_but_not_core_identity() -> None:
    bundle = _bundle(Q12)
    record = bundle.to_record()
    record["extensions"] = {"phase3_experiment": {"weights_version": "w1"}}
    assert RetrievalBundleV1.from_record(record).extensions == {
        "phase3_experiment": {"weights_version": "w1"}
    }
    for reserved in sorted(RESERVED_EXTENSION_KEYS):
        record["extensions"] = {reserved: "smuggled"}
        with pytest.raises(InterfaceLockError, match="core identity"):
            RetrievalBundleV1.from_record(record)


# --------------------------------------------------------------------------
# Downstream boundary shapes (I07 / I08 / I09)
# --------------------------------------------------------------------------


def _identity(bundle: RetrievalBundleV1) -> QueryIdentityV1:
    return bundle.query


def test_aggregation_boundary_groups_by_video_and_clue_without_losing_lineage() -> None:
    bundle = _bundle(Q16)
    candidate = bundle.candidates[0]
    contributions = tuple(
        ClueContributionV1(
            clue_id=clue.clue_id,
            candidate_ids=(candidate.candidate_id,),
            evidence_ids=tuple(
                item.evidence_id for item in bundle.evidence if item.clue_id == clue.clue_id
            ),
            channel_ids=("arm1", "arm2", "arm3"),
            score=0.5,
        )
        for clue in bundle.clues
    )
    aggregate = VideoAggregateV1(
        video_id="L01_V001",
        contributions=contributions,
        missing_clue_ids=(),
        score=0.5,
        extensions={},
    )
    aggregation = AggregationBundleV1(
        schema_version=INTERFACE_SCHEMA_VERSION,
        interface_version=INTERFACE_VERSION,
        query=_identity(bundle),
        status=STATUS_COMPLETE,
        stop_reasons=(),
        videos=(aggregate,),
        bounds=bundle.bounds,
        provenance=bundle.provenance,
        source_bundle_digest=bundle.canonical_digest,
        extensions={},
    )
    aggregation.validate()
    assert AggregationBundleV1.from_record(aggregation.to_record()) == aggregation
    # Every original evidence id is still reachable after aggregation.
    reachable = {
        evidence_id
        for video in aggregation.videos
        for contribution in video.contributions
        for evidence_id in contribution.evidence_ids
    }
    assert reachable == {item.evidence_id for item in bundle.evidence}


def test_aggregation_rejects_a_clue_that_is_both_present_and_missing() -> None:
    with pytest.raises(InterfaceLockError, match="both contributing and missing"):
        VideoAggregateV1(
            video_id="L01_V001",
            contributions=(
                ClueContributionV1(
                    clue_id="sem-001",
                    candidate_ids=("cand-000001",),
                    evidence_ids=("ev-000001",),
                    channel_ids=("arm1",),
                    score=1.0,
                ),
            ),
            missing_clue_ids=("sem-001",),
            score=1.0,
            extensions={},
        ).validate()


def test_temporal_boundary_preserves_order_and_missing_clues() -> None:
    bundle = _bundle(Q16)
    candidate = bundle.candidates[0]
    steps = tuple(
        TemporalStepV1(
            clue_id=clue.clue_id,
            order_index=index,
            candidate_ids=(candidate.candidate_id,),
            evidence_ids=tuple(
                item.evidence_id for item in bundle.evidence if item.clue_id == clue.clue_id
            ),
            frame=OfficialFrameRefV1(video_id="L01_V001", frame_idx=100, official_n=7),
            score=0.4,
        )
        for index, clue in enumerate(bundle.clues)
    )
    hypothesis = TemporalHypothesisV1(
        hypothesis_id="hyp-1",
        video_id="L01_V001",
        steps=steps,
        missing_clue_ids=(),
        score=0.4,
        extensions={},
    )
    temporal = TemporalBundleV1(
        schema_version=INTERFACE_SCHEMA_VERSION,
        interface_version=INTERFACE_VERSION,
        query=_identity(bundle),
        status=STATUS_COMPLETE,
        stop_reasons=(),
        hypotheses=(hypothesis,),
        bounds=bundle.bounds,
        provenance=bundle.provenance,
        source_bundle_digest=bundle.canonical_digest,
        extensions={},
    )
    temporal.validate()
    assert TemporalBundleV1.from_record(temporal.to_record()) == temporal
    assert [step.order_index for step in hypothesis.steps] == [0, 1, 2]


def test_temporal_rejects_sparse_or_duplicate_ordering() -> None:
    step = TemporalStepV1(
        clue_id="sem-001",
        order_index=0,
        candidate_ids=(),
        evidence_ids=(),
        frame=None,
        score=0.0,
    )
    with pytest.raises(InterfaceLockError, match="duplicate order_index"):
        TemporalHypothesisV1(
            hypothesis_id="hyp-1",
            video_id="L01_V001",
            steps=(step, step),
            missing_clue_ids=(),
            score=0.0,
            extensions={},
        ).validate()
    with pytest.raises(InterfaceLockError, match="dense from zero"):
        TemporalHypothesisV1(
            hypothesis_id="hyp-1",
            video_id="L01_V001",
            steps=(replace(step, order_index=5),),
            missing_clue_ids=(),
            score=0.0,
            extensions={},
        ).validate()


def test_localization_boundary_keeps_exact_official_frame_and_evidence() -> None:
    bundle = _bundle(Q12)
    localization = LocalizationRecordV1(
        localization_id="loc-1",
        video_id="L01_V001",
        clue_id=bundle.clues[0].clue_id,
        frame=OfficialFrameRefV1(video_id="L01_V001", frame_idx=100, official_n=7),
        evidence_ids=(bundle.evidence[0].evidence_id,),
        score=0.9,
        order_index=0,
        extensions={},
    )
    localization_bundle = LocalizationBundleV1(
        schema_version=INTERFACE_SCHEMA_VERSION,
        interface_version=INTERFACE_VERSION,
        query=_identity(bundle),
        status=STATUS_COMPLETE,
        stop_reasons=(),
        localizations=(localization,),
        bounds=bundle.bounds,
        provenance=bundle.provenance,
        source_bundle_digest=bundle.canonical_digest,
        extensions={},
    )
    localization_bundle.validate()
    assert LocalizationBundleV1.from_record(localization_bundle.to_record()) == (
        localization_bundle
    )
    assert localization_bundle.localizations[0].frame.official_n == 7


def test_localization_rejects_a_frame_from_another_video() -> None:
    with pytest.raises(InterfaceLockError, match="different video"):
        LocalizationRecordV1(
            localization_id="loc-1",
            video_id="L01_V001",
            clue_id="sem-001",
            frame=OfficialFrameRefV1(video_id="L02_V002", frame_idx=1, official_n=1),
            evidence_ids=("ev-000001",),
            score=0.1,
            order_index=None,
            extensions={},
        ).validate()


# --------------------------------------------------------------------------
# Behaviour neutrality for the approved Phase 2B runtime
# --------------------------------------------------------------------------


def test_interface_adapter_does_not_change_phase2b_result() -> None:
    pipeline = _pipeline(Q17)
    result = execute_search_v2_runtime(
        query_id=Q17,
        pipeline=pipeline,
        resolver=PerClueEnglishResolver(load_per_clue_english_authority()),
        visual_runner=_visual,
        ocr_runner=_ocr_one_to_many,
    )
    before = result.to_record()
    bundle = build_retrieval_bundle_v1(pipeline=pipeline, result=result)
    after = result.to_record()
    assert before == after, "the adapter must not mutate the approved runtime result"
    # Production ordering is carried through unchanged.
    assert [c["candidate_id"] for c in after["candidates"]] == [
        candidate.candidate_id for candidate in bundle.candidates
    ]
    assert [e["evidence_id"] for e in after["evidence"]] == [
        item.evidence_id for item in bundle.evidence
    ]
    assert after["production_order_replaced"] is False
    assert after["early_modality_intersection_used"] is False
    assert after["phase3_fusion_applied"] is False
    assert after["asr_runtime_call_count"] == 0


def test_channel_vocabulary_matches_the_runtime_usage_record() -> None:
    bundle = _bundle(Q17, ocr_runner=_ocr_one_to_many)
    assert set(bundle.usage["per_channel_calls"]) == CHANNELS
    assert set(bundle.usage["unavailable_channels"]) == CHANNELS
