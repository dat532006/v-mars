"""Verifier framework tests against the locked X6 golden bundles.

The X6 fixture is loaded directly through ``from_record`` rather than by running
the Phase 2B runtime, matching ``test_aic_search_v2_aggregation.py``: these are
contract tests over bundle shapes, and standing a real service up would make
them slow without making them stricter.
"""

from __future__ import annotations

import ast
import json
from dataclasses import FrozenInstanceError, replace
from pathlib import Path

import pytest

from backend.aic.search_v2.interfaces import (
    RESERVED_EXTENSION_KEYS,
    VERIFIER_TYPE_ORDER,
    VERIFIER_TYPES,
    InterfaceLockError,
    LocalizationBundleV1,
    LocalizationRecordV1,
    OfficialFrameRefV1,
    RetrievalBundleV1,
    VerifierRequestV1,
    VerifierResultV1,
)
from backend.aic.search_v2.verifiers.framework import (
    INTENT_TO_VERIFIER,
    REASON_EVIDENCE_INSUFFICIENT,
    REASON_NO_EVIDENCE,
    REQUEST_SKIP_NO_CLUE_IDENTITY,
    VERIFIER_NOT_REGISTERED,
    VERIFIER_REASON_CODE_ORDER,
    VERIFIER_REASON_CODES,
    VerifierRegistry,
    abstain_result,
    build_context,
    build_verifier_requests,
    build_verifier_requests_with_skips,
    contradicted_result,
    prepare_bonus_verifier_requests,
    run_verifiers,
    run_verifiers_with_usage,
    select,
    supported_result,
    unavailable_result,
)
from tests.test_aic_search_v2_capability_intents import _actual_for_query

GOLDEN_FIXTURE = Path(__file__).parent / "fixtures" / "aic_search_v2_phase3plus_bundles_v1.jsonl"
GOLDEN_QUERY_IDS = (
    "query-p1-12-kis",
    "query-p1-16-trake",
    "query-p1-17-qa",
    "query-p1-22-kis",
)

#: A video the golden fixture never mentions.  The fixture localizes exactly one
#: video, so any "does it mix two videos" assertion has to introduce the second
#: one itself.
FOREIGN_VIDEO_ID = "L02_V009"


def _golden_pairs() -> dict[str, tuple[RetrievalBundleV1, LocalizationBundleV1]]:
    """Map each golden query to its (retrieval, localization) bundle pair.

    Record discrimination follows the same three-way test the X6 golden test
    uses: a retrieval bundle is the only one carrying ``canonical_digest``, and
    an aggregation bundle is the only one carrying ``videos``.
    """
    retrieval: dict[str, RetrievalBundleV1] = {}
    localization: dict[str, LocalizationBundleV1] = {}
    for line in GOLDEN_FIXTURE.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        query_id = record["query"]["query_id"]
        if "canonical_digest" in record:
            retrieval[query_id] = RetrievalBundleV1.from_record(record)
        elif "videos" not in record:
            localization[query_id] = LocalizationBundleV1.from_record(record)
    return {query_id: (retrieval[query_id], localization[query_id]) for query_id in retrieval}


GOLDEN_PAIRS = _golden_pairs()


def _pair(query_id: str) -> tuple[RetrievalBundleV1, LocalizationBundleV1]:
    return GOLDEN_PAIRS[query_id]


def _requests(query_id: str, verifier_type: str = "count") -> tuple[VerifierRequestV1, ...]:
    refinement, localization = _pair(query_id)
    return build_verifier_requests(localization, refinement, verifier_type, refinement.clues)


def test_the_fixture_supplies_every_golden_query() -> None:
    assert tuple(sorted(GOLDEN_PAIRS)) == tuple(sorted(GOLDEN_QUERY_IDS))


@pytest.mark.parametrize("query_id", GOLDEN_QUERY_IDS)
def test_requests_validate_and_round_trip_for_every_golden_query(query_id: str) -> None:
    requests = _requests(query_id)

    assert requests, f"{query_id} localizes at least one video"
    for request in requests:
        request.validate()
        assert VerifierRequestV1.from_record(request.to_record()) == request
        assert request.query.query_id == query_id
        assert request.verifier_type == "count"


@pytest.mark.parametrize("query_id", GOLDEN_QUERY_IDS)
def test_declared_bounds_cover_the_frames_and_evidence_actually_carried(query_id: str) -> None:
    """The bound is tightened to what the request carries, never below it.

    ``validate()`` raises when ``len(frames)`` exceeds ``max_unique_candidates``,
    so a bound computed before truncation would describe a different request
    than the one being emitted.
    """
    for request in _requests(query_id):
        assert len(request.frames) == request.bounds.max_unique_candidates
        assert len(request.evidence) == request.bounds.max_evidence_records


@pytest.mark.parametrize("query_id", GOLDEN_QUERY_IDS)
def test_payload_is_empty_because_the_framework_knows_no_verifier(query_id: str) -> None:
    for request in _requests(query_id):
        assert request.payload == {}


@pytest.mark.parametrize("query_id", GOLDEN_QUERY_IDS)
def test_evidence_ids_pass_through_verbatim_and_in_source_order(query_id: str) -> None:
    """Evidence keeps the identity Phase 2B gave it.

    Renumbering would sever the link back to the producing record, which is the
    only way an answer can be audited later.
    """
    refinement, _ = _pair(query_id)
    source_order = [item.evidence_id for item in refinement.evidence]

    for request in _requests(query_id):
        carried = [item.evidence_id for item in request.evidence]
        assert carried == [item for item in source_order if item in set(carried)]
        by_id = {item.evidence_id: item for item in refinement.evidence}
        for item in request.evidence:
            assert item == by_id[item.evidence_id]


def _two_video_localization(
    localization: LocalizationBundleV1,
) -> LocalizationBundleV1:
    """Add a second video to a golden localization bundle.

    The frame identity is copied from the first record and only ``video_id`` is
    changed, so the resulting bundle differs from the original in exactly the
    dimension under test.
    """
    first = localization.localizations[0]
    foreign = LocalizationRecordV1(
        localization_id=f"{first.localization_id}-foreign",
        video_id=FOREIGN_VIDEO_ID,
        clue_id=first.clue_id,
        frame=replace(first.frame, video_id=FOREIGN_VIDEO_ID),
        evidence_ids=first.evidence_ids,
        score=first.score,
        order_index=first.order_index,
        extensions={},
    )
    return replace(localization, localizations=(*localization.localizations, foreign))


def test_two_videos_produce_two_requests_and_never_one_mixed_request() -> None:
    refinement, localization = _pair("query-p1-12-kis")
    mixed = _two_video_localization(localization)

    requests = build_verifier_requests(mixed, refinement, "count", refinement.clues)

    assert [request.video_id for request in requests] == ["L01_V001", FOREIGN_VIDEO_ID]
    for request in requests:
        request.validate()
        assert {frame.video_id for frame in request.frames} == {request.video_id}
        assert {item.frame.video_id for item in request.evidence} <= {request.video_id}

    # The fixture holds evidence for L01_V001 only, so the foreign video must
    # come back with none rather than borrowing its neighbour's.
    foreign = requests[1]
    assert foreign.evidence == ()
    assert foreign.bounds.max_evidence_records == 0


def test_a_frame_from_another_video_is_refused_by_the_locked_validator() -> None:
    request = _requests("query-p1-12-kis")[0]

    mixed = replace(
        request,
        frames=(OfficialFrameRefV1(video_id=FOREIGN_VIDEO_ID, frame_idx=5, official_n=1),),
    )

    with pytest.raises(InterfaceLockError, match="different video"):
        mixed.validate()


def test_a_refinement_bundle_for_another_query_is_refused() -> None:
    refinement, _ = _pair("query-p1-12-kis")
    _, localization = _pair("query-p1-17-qa")

    with pytest.raises(InterfaceLockError, match="different queries"):
        build_verifier_requests(localization, refinement, "count", refinement.clues)


def test_an_unknown_verifier_type_is_refused() -> None:
    refinement, localization = _pair("query-p1-12-kis")

    with pytest.raises(InterfaceLockError, match="unknown verifier_type"):
        build_verifier_requests(localization, refinement, "nonexistent", refinement.clues)


def test_a_video_with_no_clue_identity_is_skipped_with_a_named_reason() -> None:
    """A missing clue identity drops the video loudly, not silently.

    ``VerifierRequestV1`` requires at least one clue, so the alternative to
    skipping is emitting a request that cannot validate.
    """
    refinement, localization = _pair("query-p1-12-kis")

    outcome = build_verifier_requests_with_skips(localization, refinement, "count", ())

    assert outcome.requests == ()
    assert [skip.reason_code for skip in outcome.skips] == [REQUEST_SKIP_NO_CLUE_IDENTITY]
    assert outcome.skips[0].video_id == "L01_V001"


def test_repeated_frames_within_one_video_are_deduplicated_once() -> None:
    refinement, localization = _pair("query-p1-12-kis")
    first = localization.localizations[0]
    duplicated = replace(
        localization,
        localizations=(
            *localization.localizations,
            replace(first, localization_id=f"{first.localization_id}-again"),
        ),
    )

    requests = build_verifier_requests(duplicated, refinement, "count", refinement.clues)

    assert len(requests) == 1
    assert len(requests[0].frames) == len({_key(frame) for frame in requests[0].frames})
    assert requests[0].frames == _requests("query-p1-12-kis")[0].frames


def _key(frame: OfficialFrameRefV1) -> tuple[int, int, str | None, int | None]:
    return (frame.frame_idx, frame.official_n, frame.source_video_id, frame.source_n)


@pytest.mark.parametrize("query_id", GOLDEN_QUERY_IDS)
def test_building_twice_is_byte_identical(query_id: str) -> None:
    """Determinism is a contract, not an accident: fusion replays these later."""
    first = [request.canonical_bytes() for request in _requests(query_id)]
    second = [request.canonical_bytes() for request in _requests(query_id)]

    assert first == second


# ---------------------------------------------------------------------------
# TVF.2 -- registry and dispatch driven by the Phase 1C intent envelope
# ---------------------------------------------------------------------------


def test_every_verifier_type_is_reachable_from_some_phase1c_intent() -> None:
    """No verifier can be defined that nothing is able to select.

    The reverse direction is deliberately not asserted: retrieval intents such
    as ``visual`` and ``ocr`` describe how to find evidence, not a claim to
    check, so they correctly map to no verifier at all.
    """
    assert set(INTENT_TO_VERIFIER.values()) == set(VERIFIER_TYPES)
    assert len(VERIFIER_TYPES) == 7


def test_a_clue_scope_query_selects_exactly_its_three_verifiers() -> None:
    _, envelope = _actual_for_query("query-p1-1-kis")

    assert select(envelope) == ("count", "relation", "comparison")


def test_a_query_with_only_retrieval_intents_selects_nothing() -> None:
    """visual and asr say how to search, not what to verify."""
    _, envelope = _actual_for_query("query-p1-22-kis")

    assert select(envelope) == ()


def test_plan_scope_and_clue_scope_intents_are_both_consulted() -> None:
    """trake is plan-scope, count is clue-scope; reading one scope drops one."""
    _, envelope = _actual_for_query("query-p1-16-trake")

    assert select(envelope) == ("count", "trake")


def test_selection_is_ordered_by_the_locked_verifier_order() -> None:
    _, envelope = _actual_for_query("query-p1-1-kis")

    selected = select(envelope)

    positions = [VERIFIER_TYPE_ORDER.index(name) for name in selected]
    assert positions == sorted(positions)


def test_an_unregistered_verifier_reports_itself_instead_of_disappearing() -> None:
    """A verifier that does not exist yet still owes a named, partial verdict."""
    request = _requests("query-p1-12-kis", verifier_type="relation")[0]
    registry = VerifierRegistry()

    assert registry.resolve("relation") is None

    result = unavailable_result(request, reason_code=VERIFIER_NOT_REGISTERED)

    result.validate()
    assert result.verdict == "unavailable"
    assert result.status == "partial"
    assert result.reason_code == VERIFIER_NOT_REGISTERED
    assert result.confidence == 0.0
    assert result.request_id == request.request_id
    assert result.clue_ids == tuple(clue.clue_id for clue in request.clues)


def test_an_unavailable_verdict_can_never_be_reported_as_complete() -> None:
    """The expensive confusion is reading "could not check" as "checked, nothing"."""
    request = _requests("query-p1-12-kis")[0]
    result = unavailable_result(request, reason_code=VERIFIER_NOT_REGISTERED)

    with pytest.raises(InterfaceLockError, match="complete status"):
        replace(result, status="complete").validate()


def test_the_registry_resolves_only_what_was_registered() -> None:
    registry = VerifierRegistry()
    sentinel = object()

    registry.register("count", sentinel)

    assert registry.resolve("count") is sentinel
    assert registry.resolve("relation") is None
    assert registry.registered_types() == ("count",)


def test_the_registry_refuses_an_unknown_or_duplicate_verifier_type() -> None:
    registry = VerifierRegistry()
    registry.register("count", object())

    with pytest.raises(InterfaceLockError, match="unknown verifier_type"):
        registry.register("nonexistent", object())

    with pytest.raises(InterfaceLockError, match="already registered"):
        registry.register("count", object())


# ---------------------------------------------------------------------------
# TVF.3 -- bounded, read-only access to one request's evidence and frames
# ---------------------------------------------------------------------------

VERIFIER_PACKAGE_DIR = (
    Path(__file__).resolve().parents[1] / "backend" / "aic" / "search_v2" / "verifiers"
)

#: A verifier judges only what travelled inside its request.  Reaching the
#: service or the corpus directly would make it unreplayable from a stored
#: bundle, and reading a file would make its verdict depend on the machine it
#: ran on rather than on the evidence.
FORBIDDEN_IMPORT_PREFIXES = (
    "backend.aic.service",
    "backend.api",
    "backend.aic.ocr",
    "backend.aic.corpus",
    "torch",
    "numpy",
)
FORBIDDEN_CALL_NAMES = frozenset({"open", "eval", "exec", "compile"})
FORBIDDEN_ATTRIBUTE_CALLS = frozenset({"read_text", "read_bytes", "open", "iterdir", "glob"})


def _verifier_sources() -> list[Path]:
    sources = sorted(VERIFIER_PACKAGE_DIR.glob("*.py"))
    assert sources, "the verifiers package must contain at least one module"
    return sources


def _imported_modules(tree: ast.AST) -> set[str]:
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
    return modules


@pytest.mark.parametrize("source", _verifier_sources(), ids=lambda path: path.name)
def test_no_verifier_module_reaches_the_service_corpus_or_filesystem(source: Path) -> None:
    """A static scan, because an import that only fires at runtime still counts.

    The concrete DetectionStore is injected rather than imported for exactly
    this reason: it lives behind a Protocol here, so the store can read files
    while no verifier module ever does.
    """
    tree = ast.parse(source.read_text(encoding="utf-8"), filename=str(source))

    for module in _imported_modules(tree):
        assert not module.startswith(FORBIDDEN_IMPORT_PREFIXES), f"{source.name} imports {module}"

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Name):
            assert func.id not in FORBIDDEN_CALL_NAMES, f"{source.name} calls {func.id}()"
        elif isinstance(func, ast.Attribute):
            assert func.attr not in FORBIDDEN_ATTRIBUTE_CALLS, f"{source.name} calls .{func.attr}()"


def test_the_context_indexes_exactly_what_the_request_carries() -> None:
    request = _requests("query-p1-12-kis")[0]

    context = build_context(request)

    assert set(context.evidence_by_id) == {item.evidence_id for item in request.evidence}
    assert set(context.clue_by_id) == {clue.clue_id for clue in request.clues}
    assert context.frames == request.frames
    assert context.bounds == request.bounds
    assert context.detections is None


def test_the_context_cannot_be_mutated_by_the_verifier_it_is_handed_to() -> None:
    """A verifier must not be able to edit the evidence it was asked to judge."""
    request = _requests("query-p1-12-kis")[0]
    context = build_context(request)
    evidence_id = next(iter(context.evidence_by_id))

    with pytest.raises(TypeError):
        context.evidence_by_id["forged"] = context.evidence_by_id[evidence_id]

    with pytest.raises(TypeError):
        del context.clue_by_id[next(iter(context.clue_by_id))]

    with pytest.raises(FrozenInstanceError):
        context.bounds = None


def test_an_unknown_evidence_id_raises_rather_than_returning_a_default() -> None:
    request = _requests("query-p1-12-kis")[0]
    context = build_context(request)

    with pytest.raises(KeyError):
        context.evidence("ev-does-not-exist")

    with pytest.raises(KeyError):
        context.clue("sem-does-not-exist")


def test_a_missing_lookup_becomes_an_abstention_not_a_guess() -> None:
    """The verifier catches KeyError and abstains; it never invents a value."""
    request = _requests("query-p1-12-kis")[0]
    context = build_context(request)

    try:
        context.evidence("ev-does-not-exist")
    except KeyError:
        result = abstain_result(request, reason_code="NO_EVIDENCE")

    result.validate()
    assert result.verdict == "abstain"
    assert result.status == "partial"
    assert result.confidence == 0.0
    assert result.supporting_evidence_ids == ()


def test_an_injected_detection_store_is_reachable_without_being_imported() -> None:
    class _StubDetections:
        def get(self, video_id: str, n: int) -> tuple[object, ...]:
            return ()

    request = _requests("query-p1-12-kis")[0]
    store = _StubDetections()

    context = build_context(request, detections=store)

    assert context.detections is store
    assert context.detections.get("L01_V001", 7) == ()


# ---------------------------------------------------------------------------
# TVF.4 -- unsupported / failure / fallback
# ---------------------------------------------------------------------------


def _evidence_ids(request: VerifierRequestV1) -> tuple[str, ...]:
    return tuple(item.evidence_id for item in request.evidence)


def test_a_supported_verdict_must_cite_the_evidence_that_supports_it() -> None:
    request = _requests("query-p1-12-kis")[0]
    supporting = _evidence_ids(request)
    assert supporting, "the golden request carries evidence"

    result = supported_result(request, supporting_evidence_ids=supporting, confidence=0.9)

    result.validate()
    assert result.verdict == "supported"
    assert result.status == "complete"
    assert result.supporting_evidence_ids == supporting

    with pytest.raises(InterfaceLockError, match="must cite supporting evidence"):
        replace(result, supporting_evidence_ids=()).validate()


def test_evidence_can_never_both_support_and_contradict() -> None:
    request = _requests("query-p1-12-kis")[0]
    shared = _evidence_ids(request)[:1]

    with pytest.raises(InterfaceLockError, match="both support and contradict"):
        supported_result(
            request,
            supporting_evidence_ids=shared,
            contradicting_evidence_ids=shared,
            confidence=0.5,
        )


def test_abstain_and_contradicted_stay_distinct_verdicts() -> None:
    """Silence and disagreement must not collapse into one another.

    An abstention should leave a video's ranking alone; a contradiction is a
    finding and is allowed to move it. Fusion can only honour that difference
    if the two arrive as different verdicts.
    """
    request = _requests("query-p1-12-kis")[0]
    contradicting = _evidence_ids(request)[:1]

    abstained = abstain_result(request, reason_code=REASON_NO_EVIDENCE)
    contradicted = contradicted_result(
        request, contradicting_evidence_ids=contradicting, confidence=0.8
    )

    assert abstained.verdict == "abstain"
    assert contradicted.verdict == "contradicted"
    assert abstained.verdict != contradicted.verdict
    assert abstained.status == "partial"
    assert contradicted.status == "complete"
    assert abstained.confidence == 0.0


def test_an_abstention_still_carries_contradicting_evidence_when_it_has_some() -> None:
    """Accuracy-first keeps contradictions rather than discarding them."""
    request = _requests("query-p1-12-kis")[0]
    contradicting = _evidence_ids(request)[:1]

    result = abstain_result(
        request,
        reason_code=REASON_EVIDENCE_INSUFFICIENT,
        contradicting_evidence_ids=contradicting,
    )

    result.validate()
    assert result.contradicting_evidence_ids == contradicting
    assert result.supporting_evidence_ids == ()


def test_a_reason_code_outside_the_closed_vocabulary_is_refused() -> None:
    """An unrecognised code would reach fusion as an unhandled branch."""
    request = _requests("query-p1-12-kis")[0]

    with pytest.raises(InterfaceLockError, match="unknown verifier reason_code"):
        abstain_result(request, reason_code="MADE_UP_REASON")

    with pytest.raises(InterfaceLockError, match="unknown verifier reason_code"):
        unavailable_result(request, reason_code="MADE_UP_REASON")


def test_the_reason_vocabulary_is_exactly_the_seven_documented_codes() -> None:
    assert VERIFIER_REASON_CODE_ORDER == (
        "OK",
        "NO_EVIDENCE",
        "EVIDENCE_INSUFFICIENT",
        "CAPABILITY_UNAVAILABLE",
        "VERIFIER_NOT_REGISTERED",
        "BOUND_EXHAUSTED",
        "CONTRADICTORY_EVIDENCE",
    )
    assert VERIFIER_REASON_CODES == set(VERIFIER_REASON_CODE_ORDER)


# ---------------------------------------------------------------------------
# TVF.5 -- the shared harness every T7/T8 verifier is tested through
# ---------------------------------------------------------------------------
#
# Six verifiers writing six harnesses would drift apart, and the invariants
# that matter most here are exactly the ones a verifier author is least likely
# to re-derive: that a missing lookup abstains rather than contradicts, and
# that two runs agree byte for byte. Importing these helpers is how a new
# verifier inherits them.


def make_request(
    verifier_type: str = "count",
    *,
    query_id: str = "query-p1-12-kis",
    with_evidence: bool = True,
) -> VerifierRequestV1:
    """One golden VerifierRequestV1, optionally stripped of its evidence.

    Built from the X6 fixture rather than from a hand-written bundle, so every
    verifier is exercised against the same evidence Phase 3 actually emitted.
    ``with_evidence=False`` produces the no-evidence case every verifier must
    abstain on; the bound is retightened to match, because validate() compares
    the evidence count against it.
    """
    request = _requests(query_id, verifier_type=verifier_type)[0]
    if with_evidence:
        return request
    stripped = replace(
        request,
        evidence=(),
        bounds=replace(request.bounds, max_evidence_records=0),
    )
    stripped.validate()
    return stripped


def assert_verifier_contract(impl, request: VerifierRequestV1, *, detections=None):
    """Run one verifier and assert every invariant shared across all of them.

    Returns the result so a caller can make its own verifier-specific
    assertions on top.
    """
    context = build_context(request, detections=detections)
    result = impl.verify(request, context)

    result.validate()

    # The result must answer the request it was given, not a neighbouring one.
    assert result.request_id == request.request_id
    assert result.video_id == request.video_id
    assert result.verifier_type == request.verifier_type
    assert result.query.query_id == request.query.query_id

    # A verifier may narrow the frames it reports but never invent one.
    assert len(result.frames) <= request.bounds.max_unique_candidates
    assert {_key(frame) for frame in result.frames} <= {_key(f) for f in request.frames}
    assert {frame.video_id for frame in result.frames} <= {request.video_id}

    # Cited evidence must come from the request; nothing may be conjured.
    known = {item.evidence_id for item in request.evidence}
    assert set(result.supporting_evidence_ids) <= known
    assert set(result.contradicting_evidence_ids) <= known

    assert result.reason_code in VERIFIER_REASON_CODES

    # Determinism: a fresh context over the same request must agree byte for
    # byte, because X2 replays these results when it adjusts ranking.
    again = impl.verify(request, build_context(request, detections=detections))
    assert again.canonical_bytes() == result.canonical_bytes()

    return result


def assert_abstains_without_evidence(impl, verifier_type: str = "count") -> None:
    """No verifier may reach a conclusion from an empty evidence set.

    Absence of evidence is not evidence of absence: a verdict of supported or
    contradicted here would be an assertion nothing in the request backs.
    """
    request = make_request(verifier_type, with_evidence=False)

    result = assert_verifier_contract(impl, request)

    assert result.verdict in {"abstain", "unavailable"}
    assert result.status == "partial"
    assert result.supporting_evidence_ids == ()


class _StubVerifier:
    """A minimal verifier used to prove the contract suite actually bites."""

    verifier_type = "count"
    verifier_version = "stub-verifier-v1"

    def verify(self, request: VerifierRequestV1, context) -> VerifierResultV1:
        supporting = tuple(context.evidence_by_id)
        if not supporting:
            return abstain_result(
                request,
                reason_code=REASON_NO_EVIDENCE,
                verifier_version=self.verifier_version,
            )
        return supported_result(
            request,
            supporting_evidence_ids=supporting,
            confidence=1.0,
            verifier_version=self.verifier_version,
        )


def test_the_stub_verifier_passes_the_whole_shared_contract() -> None:
    result = assert_verifier_contract(_StubVerifier(), make_request())

    assert result.verdict == "supported"
    assert result.verifier_version == "stub-verifier-v1"


def test_the_stub_verifier_abstains_when_the_request_carries_no_evidence() -> None:
    assert_abstains_without_evidence(_StubVerifier())


@pytest.mark.parametrize("query_id", GOLDEN_QUERY_IDS)
def test_the_shared_contract_holds_on_every_golden_query(query_id: str) -> None:
    assert_verifier_contract(_StubVerifier(), make_request(query_id=query_id))


def test_the_contract_catches_a_verifier_that_invents_evidence() -> None:
    """The suite must fail a bad verifier, or it proves nothing about a good one."""

    class _FabricatingVerifier:
        verifier_type = "count"
        verifier_version = "fabricating-v1"

        def verify(self, request: VerifierRequestV1, context) -> VerifierResultV1:
            return replace(
                supported_result(
                    request,
                    supporting_evidence_ids=tuple(context.evidence_by_id),
                    confidence=1.0,
                ),
                supporting_evidence_ids=("ev-fabricated",),
            )

    with pytest.raises(AssertionError):
        assert_verifier_contract(_FabricatingVerifier(), make_request())


def test_the_contract_catches_a_nondeterministic_verifier() -> None:
    class _DriftingVerifier:
        verifier_type = "count"
        verifier_version = "drifting-v1"

        def __init__(self) -> None:
            self._calls = 0

        def verify(self, request: VerifierRequestV1, context) -> VerifierResultV1:
            self._calls += 1
            return supported_result(
                request,
                supporting_evidence_ids=tuple(context.evidence_by_id),
                confidence=1.0 / self._calls,
            )

    with pytest.raises(AssertionError):
        assert_verifier_contract(_DriftingVerifier(), make_request())


# ---------------------------------------------------------------------------
# TVF.6 -- collecting results, deterministically and without fusing
# ---------------------------------------------------------------------------


class _RaisingVerifier:
    verifier_type = "relation"
    verifier_version = "raising-v1"

    def verify(self, request: VerifierRequestV1, context) -> VerifierResultV1:
        raise RuntimeError("detector exploded")


def _registry(**impls) -> VerifierRegistry:
    registry = VerifierRegistry()
    for verifier_type, impl in impls.items():
        registry.register(verifier_type, impl)
    return registry


def _mixed_requests() -> tuple[VerifierRequestV1, ...]:
    """One request per verifier type, deliberately built out of locked order."""
    return (
        make_request("qa"),
        make_request("count"),
        make_request("relation"),
    )


def test_one_verifier_raising_does_not_end_the_run() -> None:
    """An isolated failure stays isolated, and is recorded rather than swallowed."""
    requests = _mixed_requests()
    registry = _registry(count=_StubVerifier(), relation=_RaisingVerifier())

    outcome = run_verifiers_with_usage(requests, registry)

    by_type = {result.verifier_type: result for result in outcome.results}
    assert by_type["relation"].verdict == "unavailable"
    assert by_type["relation"].reason_code == "CAPABILITY_UNAVAILABLE"
    assert by_type["relation"].status == "partial"

    # The other two still ran: the failure did not spread.
    assert by_type["count"].verdict == "supported"
    assert by_type["qa"].reason_code == VERIFIER_NOT_REGISTERED

    assert [failure.exception_type for failure in outcome.failures] == ["RuntimeError"]
    assert outcome.failures[0].detail == "detector exploded"
    assert outcome.failures[0].verifier_type == "relation"


def test_results_come_back_in_locked_verifier_order() -> None:
    """Order must not depend on input order or on registration order.

    X2 replays these to adjust ranking, so an order that varied per run would
    make a ranking irreproducible from the same bundle.
    """
    requests = _mixed_requests()
    registry = _registry(count=_StubVerifier())

    results = run_verifiers(requests, registry)

    assert [result.verifier_type for result in results] == ["count", "relation", "qa"]

    shuffled = run_verifiers(tuple(reversed(requests)), registry)
    assert [result.canonical_bytes() for result in shuffled] == [
        result.canonical_bytes() for result in results
    ]


def test_usage_counts_what_actually_happened() -> None:
    requests = _mixed_requests()
    registry = _registry(count=_StubVerifier(), relation=_RaisingVerifier())

    usage = run_verifiers_with_usage(requests, registry).usage

    assert usage.requests_seen == 3
    # Only the stub completed; the raiser and the unregistered type did not.
    assert usage.verifiers_run == 1
    assert usage.supported == 1
    assert usage.unavailable == 2
    assert usage.abstained == 0
    assert usage.contradicted == 0
    assert usage.requests_over_cap == 0


def test_an_abstention_is_counted_apart_from_an_unavailable_result() -> None:
    registry = _registry(count=_StubVerifier())

    usage = run_verifiers_with_usage((make_request("count", with_evidence=False),), registry).usage

    assert usage.abstained == 1
    assert usage.unavailable == 0
    assert usage.verifiers_run == 1


def test_every_collected_result_validates() -> None:
    requests = _mixed_requests()
    registry = _registry(count=_StubVerifier(), relation=_RaisingVerifier())

    for result in run_verifiers(requests, registry):
        result.validate()


def test_a_verifier_returning_an_invalid_result_is_contained_not_propagated() -> None:
    """An invalid result must not reach fusion just because something returned it."""

    class _InvalidVerifier:
        verifier_type = "count"
        verifier_version = "invalid-v1"

        def verify(self, request: VerifierRequestV1, context) -> VerifierResultV1:
            # supported with no supporting evidence -- forbidden by the lock.
            return replace(
                supported_result(
                    request,
                    supporting_evidence_ids=tuple(context.evidence_by_id),
                    confidence=1.0,
                ),
                supporting_evidence_ids=(),
            )

    registry = _registry(count=_InvalidVerifier())

    outcome = run_verifiers_with_usage((make_request("count"),), registry)

    assert outcome.results[0].verdict == "unavailable"
    assert outcome.failures[0].exception_type == "InterfaceLockError"


def test_the_run_is_capped_at_seven_verifiers_per_video_bound() -> None:
    """The cap is derived from a bound already locked, not a new number."""
    request = make_request("count")
    tiny = replace(request, bounds=replace(request.bounds, max_videos=0))
    tiny.validate()

    outcome = run_verifiers_with_usage((tiny,), _registry(count=_StubVerifier()))

    assert outcome.results == ()
    assert outcome.usage.requests_over_cap == 1
    assert outcome.usage.verifiers_run == 0


def test_running_verifiers_does_not_touch_ranking() -> None:
    """Collection is separate from use; X2 owns the score change, not this."""
    requests = _mixed_requests()
    registry = _registry(count=_StubVerifier())

    results = run_verifiers(requests, registry)

    # Nothing here carries a rank or a score adjustment: a result names a
    # verdict and its evidence, and stops there.
    for result in results:
        assert not hasattr(result, "rank")
        assert not hasattr(result, "score_delta")
        assert result.payload == {}


# ---------------------------------------------------------------------------
# X1 preparation -- authority-only payloads before real Phase 5 integration
# ---------------------------------------------------------------------------


def _payload_keys(value) -> set[str]:
    keys: set[str] = set()
    if isinstance(value, dict):
        keys.update(value)
        for item in value.values():
            keys.update(_payload_keys(item))
    elif isinstance(value, list):
        for item in value:
            keys.update(_payload_keys(item))
    return keys


def test_x1_prepares_only_selected_bonus_verifiers_with_bounded_identity() -> None:
    refinement, localization = _pair("query-p1-12-kis")
    source, envelope = _actual_for_query("query-p1-12-kis")

    requests = prepare_bonus_verifier_requests(
        localization,
        refinement,
        envelope,
        source.semantic_clues,
    )

    assert {request.verifier_type for request in requests} == {"count", "relation"}
    assert len(requests) <= 2 * localization.bounds.max_videos
    for request in requests:
        request.validate()
        assert request.video_id == localization.localizations[0].video_id
        assert len(request.frames) <= request.bounds.max_unique_candidates
        assert len(request.evidence) <= request.bounds.max_evidence_records


def test_x1_copies_quantity_authority_but_does_not_invent_numeric_semantics() -> None:
    refinement, localization = _pair("query-p1-12-kis")
    source, envelope = _actual_for_query("query-p1-12-kis")

    requests = prepare_bonus_verifier_requests(
        localization,
        refinement,
        envelope,
        source.semantic_clues,
    )
    count_request = next(request for request in requests if request.verifier_type == "count")

    assert count_request.payload["payload_version"] == "x1-count-source-constraints-v1"
    constraints = count_request.payload["quantity_constraints"]
    assert constraints
    assert all(item["operator"] == "literal" for item in constraints)
    assert all(set(item) == {"constraint_ref", "operator", "value_text"} for item in constraints)
    assert all("value" not in item and "concept" not in item for item in constraints)


def test_x1_relation_fails_closed_when_authority_has_no_typed_relation() -> None:
    refinement, localization = _pair("query-p1-12-kis")
    source, envelope = _actual_for_query("query-p1-12-kis")

    requests = prepare_bonus_verifier_requests(
        localization,
        refinement,
        envelope,
        source.semantic_clues,
    )
    relation_request = next(request for request in requests if request.verifier_type == "relation")

    assert relation_request.payload == {}


def test_x1_payload_never_hides_core_identity_in_extensions() -> None:
    refinement, localization = _pair("query-p1-12-kis")
    source, envelope = _actual_for_query("query-p1-12-kis")

    requests = prepare_bonus_verifier_requests(
        localization,
        refinement,
        envelope,
        source.semantic_clues,
    )

    for request in requests:
        assert _payload_keys(request.payload).isdisjoint(RESERVED_EXTENSION_KEYS)
