"""Shared verifier framework for Search V2 Phase 7 / 8.

Every specialized verifier -- count, relation, negation, comparison, TRAKE, QA --
receives a :class:`VerifierRequestV1` and returns a :class:`VerifierResultV1`.
This module owns the part of that contract which is identical for all of them:
turning one Phase 5 :class:`LocalizationBundleV1` into per-video requests.

The fan-out here *groups, filters and truncates*.  It never infers.  A verifier
request is a restatement of evidence Phase 2B already produced and Phase 5
already localized, narrowed to one video, so nothing in this module invents a
frame, a clue, an evidence record or a score.

Clue identities arrive as an explicit argument rather than being read back out
of the localization bundle, because :class:`LocalizationRecordV1` carries only
``clue_id`` as a bare string while :meth:`VerifierRequestV1.validate` requires
full :class:`ClueIdentityV1` records.  ``RetrievalBundleV1.clues`` is the
authority for those, which is why the refinement bundle is a required input
rather than an optional one.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Any, Protocol

from backend.aic.search_v2.capability_intents import CapabilityIntentEnvelopeV1
from backend.aic.search_v2.interfaces import (
    INTERFACE_SCHEMA_VERSION,
    INTERFACE_VERSION,
    STATUS_COMPLETE,
    STATUS_PARTIAL,
    VERDICT_ABSTAIN,
    VERDICT_CONTRADICTED,
    VERDICT_SUPPORTED,
    VERDICT_UNAVAILABLE,
    VERIFIER_TYPE_ORDER,
    VERIFIER_TYPES,
    ClueIdentityV1,
    EvidenceRecordV1,
    InterfaceLockError,
    LocalizationBundleV1,
    LocalizationRecordV1,
    OfficialFrameRefV1,
    ResourceBoundsV1,
    RetrievalBundleV1,
    VerifierRequestV1,
    VerifierResultV1,
)
from backend.aic.search_v2.query_plan import SemanticClueV1

FRAMEWORK_VERSION = "verifier-framework-v1"

#: Reasons a video group produced no request at all.  These are *build-time*
#: outcomes and are deliberately kept apart from the verdict reason codes a
#: verifier reports: no request exists here, so no verdict exists either, and
#: collapsing the two vocabularies would let "we never asked" be read as "we
#: asked and the evidence was thin".  Skips are returned rather than logged so
#: that a caller cannot silently lose a video.
REQUEST_SKIP_NO_CLUE_IDENTITY = "REQUEST_SKIP_NO_CLUE_IDENTITY"
REQUEST_SKIP_VALIDATION_FAILED = "REQUEST_SKIP_VALIDATION_FAILED"
REQUEST_SKIP_REASON_ORDER = (
    REQUEST_SKIP_NO_CLUE_IDENTITY,
    REQUEST_SKIP_VALIDATION_FAILED,
)
REQUEST_SKIP_REASONS = frozenset(REQUEST_SKIP_REASON_ORDER)


@dataclass(frozen=True)
class RequestBuildSkip:
    """One video that was dropped while fanning a localization bundle out."""

    video_id: str
    reason_code: str
    detail: str

    def to_record(self) -> dict[str, str]:
        return {
            "video_id": self.video_id,
            "reason_code": self.reason_code,
            "detail": self.detail,
        }


@dataclass(frozen=True)
class RequestBuildOutcome:
    """Requests that were built, plus every video that did not produce one."""

    requests: tuple[VerifierRequestV1, ...]
    skips: tuple[RequestBuildSkip, ...]


def _frame_key(frame: OfficialFrameRefV1) -> tuple[int, int, str | None, int | None]:
    """Identity of a frame within one video.

    ``video_id`` is deliberately absent: this key is only ever compared inside a
    single video group, and folding it in would hide a grouping bug rather than
    surface one.
    """
    return (frame.frame_idx, frame.official_n, frame.source_video_id, frame.source_n)


def _group_videos(
    localization: LocalizationBundleV1,
) -> dict[str, list[LocalizationRecordV1]]:
    """Group localizations by video, keeping first-appearance order.

    Phase 5 emits localizations best-first, so first-appearance order *is* the
    ranking.  ``dict`` preserves insertion order, so no sort is needed and none
    is applied -- re-sorting here would silently discard that ranking.
    """
    grouped: dict[str, list[LocalizationRecordV1]] = {}
    for record in localization.localizations:
        grouped.setdefault(record.video_id, []).append(record)
    return grouped


def _select_frames(
    records: Sequence[LocalizationRecordV1],
) -> tuple[OfficialFrameRefV1, ...]:
    """Distinct frames of one video, in localization order.

    ``frame_idx`` and ``official_n`` pass through untouched: they are the
    submittable identity, and Phase 5 took them from an authoritative resolver.
    """
    seen: set[tuple[int, int, str | None, int | None]] = set()
    frames: list[OfficialFrameRefV1] = []
    for record in records:
        key = _frame_key(record.frame)
        if key in seen:
            continue
        seen.add(key)
        frames.append(record.frame)
    return tuple(frames)


def _select_evidence(
    refinement: RetrievalBundleV1,
    video_id: str,
    clue_ids: frozenset[str],
) -> tuple[EvidenceRecordV1, ...]:
    """Evidence for one video, restricted to clues the request actually names.

    Both filters are load-bearing.  :meth:`VerifierRequestV1.validate` rejects an
    evidence record whose ``clue_id`` is not among the request's clues, so
    filtering on the video alone would build a request that cannot validate.
    ``evidence_id`` is carried through verbatim; renumbering it would break the
    link back to the Phase 2B record that produced it.
    """
    return tuple(
        item
        for item in refinement.evidence
        if item.frame.video_id == video_id and item.clue_id in clue_ids
    )


def build_verifier_requests_with_skips(
    localization: LocalizationBundleV1,
    refinement: RetrievalBundleV1,
    verifier_type: str,
    clues: Iterable[ClueIdentityV1],
) -> RequestBuildOutcome:
    """Fan one localization bundle out into one request per video.

    Returns the skips alongside the requests so that a dropped video stays
    visible to the caller.  :func:`build_verifier_requests` is the same
    computation with the skips discarded.
    """
    if verifier_type not in VERIFIER_TYPES:
        raise InterfaceLockError(f"unknown verifier_type {verifier_type!r}")
    if refinement.query.query_id != localization.query.query_id:
        raise InterfaceLockError(
            "refinement bundle and localization bundle describe different queries: "
            f"{refinement.query.query_id!r} != {localization.query.query_id!r}"
        )

    clue_by_id = {clue.clue_id: clue for clue in clues}
    requests: list[VerifierRequestV1] = []
    skips: list[RequestBuildSkip] = []

    for video_id, records in _group_videos(localization).items():
        # Clues follow localization order too, so two runs over one bundle emit
        # byte-identical requests.
        selected_clues: list[ClueIdentityV1] = []
        seen_clue_ids: set[str] = set()
        for record in records:
            clue = clue_by_id.get(record.clue_id)
            if clue is None or clue.clue_id in seen_clue_ids:
                continue
            seen_clue_ids.add(clue.clue_id)
            selected_clues.append(clue)

        if not selected_clues:
            named = sorted({record.clue_id for record in records})
            skips.append(
                RequestBuildSkip(
                    video_id=video_id,
                    reason_code=REQUEST_SKIP_NO_CLUE_IDENTITY,
                    detail=(
                        f"no ClueIdentityV1 supplied for clue_ids {named}; "
                        "a request naming no clue cannot validate"
                    ),
                )
            )
            continue

        clue_ids = frozenset(seen_clue_ids)
        frames = _select_frames(records)
        evidence = _select_evidence(refinement, video_id, clue_ids)

        # The bound is tightened *after* truncation, never before: validate()
        # compares len(frames) against max_unique_candidates, so a bound written
        # first would describe work this request does not actually carry.
        bounds = replace(
            localization.bounds,
            max_unique_candidates=len(frames),
            max_evidence_records=len(evidence),
        )

        request = VerifierRequestV1(
            schema_version=INTERFACE_SCHEMA_VERSION,
            interface_version=INTERFACE_VERSION,
            request_id=f"vr-{verifier_type}-{video_id}-{len(requests):04d}",
            verifier_type=verifier_type,
            query=localization.query,
            clues=tuple(selected_clues),
            video_id=video_id,
            frames=frames,
            evidence=evidence,
            bounds=bounds,
            provenance=localization.provenance,
            source_bundle_digest=localization.source_bundle_digest,
            # The framework does not know any verifier's payload shape, and
            # identity may never be smuggled here: _require_extensions rejects
            # every RESERVED_EXTENSION_KEYS name outright.
            payload={},
        )
        try:
            request.validate()
        except InterfaceLockError as exc:
            skips.append(
                RequestBuildSkip(
                    video_id=video_id,
                    reason_code=REQUEST_SKIP_VALIDATION_FAILED,
                    detail=str(exc),
                )
            )
            continue
        requests.append(request)

    return RequestBuildOutcome(requests=tuple(requests), skips=tuple(skips))


def build_verifier_requests(
    localization: LocalizationBundleV1,
    refinement: RetrievalBundleV1,
    verifier_type: str,
    clues: Iterable[ClueIdentityV1],
) -> tuple[VerifierRequestV1, ...]:
    """One validated :class:`VerifierRequestV1` per video in ``localization``."""
    return build_verifier_requests_with_skips(
        localization, refinement, verifier_type, clues
    ).requests


# ---------------------------------------------------------------------------
# TVF.2 -- registry and dispatch driven by the Phase 1C intent envelope
# ---------------------------------------------------------------------------

#: Phase 1C already decides which capabilities a query needs, so verifier
#: selection is a lookup rather than a second detector.  Building a new trigger
#: layer here would let two components disagree about the same query, and the
#: one that never saw the authority would win half the time.
#:
#: Only intents that name a *verifiable claim* appear.  ``visual``, ``ocr``,
#: ``asr``, ``temporal`` and ``multi_shot`` describe how to retrieve evidence,
#: not a proposition to check, so they map to nothing.
INTENT_TO_VERIFIER = {
    "count": "count",
    "relation": "relation",
    "negation": "negation",
    "comparison": "comparison",
    "symbolic": "symbolic_sequence",
    "trake": "trake",
    "qa": "qa",
}

#: The whole reason vocabulary a verdict may cite.  A free-text reason would be
#: unusable by fusion, which has to act on the distinction between "no evidence
#: reached me" and "evidence reached me and disagreed" without parsing prose.
REASON_OK = "OK"
REASON_NO_EVIDENCE = "NO_EVIDENCE"
REASON_EVIDENCE_INSUFFICIENT = "EVIDENCE_INSUFFICIENT"
REASON_CAPABILITY_UNAVAILABLE = "CAPABILITY_UNAVAILABLE"
VERIFIER_NOT_REGISTERED = "VERIFIER_NOT_REGISTERED"
REASON_BOUND_EXHAUSTED = "BOUND_EXHAUSTED"
REASON_CONTRADICTORY_EVIDENCE = "CONTRADICTORY_EVIDENCE"
VERIFIER_REASON_CODE_ORDER = (
    REASON_OK,
    REASON_NO_EVIDENCE,
    REASON_EVIDENCE_INSUFFICIENT,
    REASON_CAPABILITY_UNAVAILABLE,
    VERIFIER_NOT_REGISTERED,
    REASON_BOUND_EXHAUSTED,
    REASON_CONTRADICTORY_EVIDENCE,
)
VERIFIER_REASON_CODES = frozenset(VERIFIER_REASON_CODE_ORDER)


def select(envelope: CapabilityIntentEnvelopeV1) -> tuple[str, ...]:
    """Verifier types the Phase 1C envelope asks for, in locked order.

    Plan-scope and clue-scope intents are both consulted: ``qa``, ``trake`` and
    ``symbolic`` are properties of the whole query, while ``count``,
    ``relation``, ``comparison`` and ``negation`` are raised per clue.  Reading
    only one scope would silently drop half the vocabulary.

    The result is ordered by ``VERIFIER_TYPE_ORDER`` rather than by discovery,
    so the same envelope always selects the same sequence.
    """
    selected: set[str] = set()
    for record in envelope.plan_intents:
        if record.enabled and record.intent in INTENT_TO_VERIFIER:
            selected.add(INTENT_TO_VERIFIER[record.intent])
    for clue_set in envelope.clue_intents:
        for record in clue_set.intents:
            if record.enabled and record.intent in INTENT_TO_VERIFIER:
                selected.add(INTENT_TO_VERIFIER[record.intent])
    return tuple(name for name in VERIFIER_TYPE_ORDER if name in selected)


# ---------------------------------------------------------------------------
# X1 -- prepare bounded Count/Relation requests from existing semantic authority
# ---------------------------------------------------------------------------

BONUS_VERIFIER_TYPE_ORDER = ("count", "relation")
X1_COUNT_PAYLOAD_VERSION = "x1-count-source-constraints-v1"


def _enabled_clue_ids(
    envelope: CapabilityIntentEnvelopeV1,
    verifier_type: str,
) -> frozenset[str]:
    """Clues whose Phase 1C authority enables ``verifier_type``.

    Count and relation are clue-scope intents. Looking only at the aggregate
    selection would attach one clue's constraint to every clue in the request,
    so X1 keeps the clue-level authority boundary intact.
    """
    enabled: set[str] = set()
    for clue_set in envelope.clue_intents:
        if any(
            record.enabled and INTENT_TO_VERIFIER.get(record.intent) == verifier_type
            for record in clue_set.intents
        ):
            enabled.add(clue_set.clue_id)
    return frozenset(enabled)


def _semantic_clues_by_id(
    semantic_clues: Iterable[SemanticClueV1],
) -> dict[str, SemanticClueV1]:
    by_id: dict[str, SemanticClueV1] = {}
    for clue in semantic_clues:
        if clue.clue_id in by_id:
            raise InterfaceLockError(f"duplicate semantic clue authority {clue.clue_id!r}")
        by_id[clue.clue_id] = clue
    return by_id


def _count_payload(
    request: VerifierRequestV1,
    *,
    semantic_by_id: Mapping[str, SemanticClueV1],
    enabled_clue_ids: frozenset[str],
) -> dict[str, Any]:
    """Copy quantity authority without interpreting its source literal.

    The executable Phase 1B lock currently permits only
    ``quantity_marker/operator=literal``. X1 therefore preserves ``operator``
    and ``value_text`` exactly, but does not turn Vietnamese text into a number,
    comparator or detector label. CountVerifier will abstain until a future
    controlled authority supplies those machine-readable fields.
    """
    constraints: list[dict[str, str]] = []
    for clue_identity in request.clues:
        if clue_identity.clue_id not in enabled_clue_ids:
            continue
        semantic = semantic_by_id.get(clue_identity.clue_id)
        if semantic is None:
            continue
        if semantic.excerpt_sha256 != clue_identity.clue_excerpt_sha256:
            raise InterfaceLockError(
                f"semantic authority digest mismatch for clue {clue_identity.clue_id!r}"
            )
        for constraint in semantic.constraints:
            if constraint.kind != "quantity_marker":
                continue
            constraints.append(
                {
                    "constraint_ref": constraint.constraint_id,
                    "operator": constraint.operator,
                    "value_text": constraint.value_text,
                }
            )
    if not constraints:
        return {}
    return {
        "payload_version": X1_COUNT_PAYLOAD_VERSION,
        "quantity_constraints": constraints,
    }


def prepare_bonus_verifier_requests(
    localization: LocalizationBundleV1,
    refinement: RetrievalBundleV1,
    envelope: CapabilityIntentEnvelopeV1,
    semantic_clues: Iterable[SemanticClueV1],
) -> tuple[VerifierRequestV1, ...]:
    """Prepare X1 requests for the authorized Count/Relation bonus lane.

    This is deliberately narrower than a future all-verifier X1 integration:
    tonight's lane owns only Count and Relation. Relation intent is currently
    lexical authority without typed subject/object/relation fields, so its
    request remains payload-empty and the verifier must abstain. No query text
    is reparsed here.
    """
    envelope.validate()
    if envelope.source_plan_digest != localization.query.source_plan_digest:
        raise InterfaceLockError("intent envelope and localization use different source plans")
    if refinement.query.source_plan_digest != localization.query.source_plan_digest:
        raise InterfaceLockError("refinement and localization use different source plans")

    semantic_by_id = _semantic_clues_by_id(semantic_clues)
    selected = tuple(
        verifier_type
        for verifier_type in select(envelope)
        if verifier_type in BONUS_VERIFIER_TYPE_ORDER
    )
    prepared: list[VerifierRequestV1] = []
    for verifier_type in selected:
        enabled_clues = _enabled_clue_ids(envelope, verifier_type)
        for request in build_verifier_requests(
            localization,
            refinement,
            verifier_type,
            refinement.clues,
        ):
            payload = (
                _count_payload(
                    request,
                    semantic_by_id=semantic_by_id,
                    enabled_clue_ids=enabled_clues,
                )
                if verifier_type == "count"
                else {}
            )
            prepared_request = replace(request, payload=payload)
            prepared_request.validate()
            prepared.append(prepared_request)

    cap = len(BONUS_VERIFIER_TYPE_ORDER) * localization.bounds.max_videos
    if len(prepared) > cap:
        raise InterfaceLockError(
            f"X1 prepared {len(prepared)} requests, exceeding its declared cap {cap}"
        )
    return tuple(prepared)


class VerifierRegistry:
    """Maps a verifier type to the callable that implements it.

    An instance rather than module-level state, so one test registering a stub
    cannot change what another test resolves.
    """

    def __init__(self) -> None:
        self._impls: dict[str, object] = {}

    def register(self, verifier_type: str, impl: object) -> None:
        if verifier_type not in VERIFIER_TYPES:
            raise InterfaceLockError(f"unknown verifier_type {verifier_type!r}")
        if verifier_type in self._impls:
            raise InterfaceLockError(f"verifier_type {verifier_type!r} is already registered")
        self._impls[verifier_type] = impl

    def resolve(self, verifier_type: str) -> object | None:
        """The registered implementation, or ``None`` if there is not one.

        Returning ``None`` rather than raising keeps "not built yet" a reportable
        outcome: the caller turns it into an ``unavailable`` result that names
        itself, instead of an exception that ends the whole run.
        """
        return self._impls.get(verifier_type)

    def registered_types(self) -> tuple[str, ...]:
        return tuple(name for name in VERIFIER_TYPE_ORDER if name in self._impls)


def unavailable_result(
    request: VerifierRequestV1,
    *,
    reason_code: str,
    verifier_version: str = FRAMEWORK_VERSION,
) -> VerifierResultV1:
    """A verdict of ``unavailable``, reported as ``partial``, never ``complete``.

    ``unavailable`` means the question was never actually asked.  Reporting it
    as a complete status would let a later fusion step read "we could not check"
    as "we checked and found nothing", which is the single most expensive
    confusion available in this pipeline.  The locked validator refuses the
    combination outright; this helper simply never constructs it.
    """
    return _build_result(
        request,
        verdict=VERDICT_UNAVAILABLE,
        status=STATUS_PARTIAL,
        reason_code=reason_code,
        confidence=0.0,
        verifier_version=verifier_version,
    )


# ---------------------------------------------------------------------------
# TVF.3 -- bounded, read-only access to one request's evidence and frames
# ---------------------------------------------------------------------------


class DetectionSource(Protocol):
    """The only external store a verifier may reach, and it is injected.

    Declared structurally on purpose.  Importing ``backend.aic.detections``
    here would pull the corpus layer into every verifier and break the package
    purity contract, so the concrete store is passed in by the caller and this
    module never names it.
    """

    def get(self, video_id: str, n: int) -> tuple[Any, ...]:  # pragma: no cover - protocol
        ...


@dataclass(frozen=True)
class VerifierContext:
    """Read-only view of exactly one :class:`VerifierRequestV1`.

    Built once per request and never refreshed.  It holds no reference to a
    service, a corpus or a session: everything a verifier is allowed to see
    already travelled inside the request, which is what makes a verifier
    replayable from a stored bundle alone.

    Lookup by an unknown id raises :class:`KeyError` rather than returning a
    default.  A verifier catches that and abstains; inventing a neutral value
    would let a missing record read as a present one.
    """

    evidence_by_id: Mapping[str, EvidenceRecordV1]
    frames: tuple[OfficialFrameRefV1, ...]
    clue_by_id: Mapping[str, ClueIdentityV1]
    bounds: ResourceBoundsV1
    detections: DetectionSource | None = None

    def evidence(self, evidence_id: str) -> EvidenceRecordV1:
        return self.evidence_by_id[evidence_id]

    def clue(self, clue_id: str) -> ClueIdentityV1:
        return self.clue_by_id[clue_id]


def build_context(
    request: VerifierRequestV1,
    *,
    detections: DetectionSource | None = None,
) -> VerifierContext:
    """Index one request once, behind read-only mappings.

    ``MappingProxyType`` is used rather than a plain ``dict`` so a verifier
    cannot edit the evidence it was asked to judge, even by accident.
    """
    return VerifierContext(
        evidence_by_id=MappingProxyType({item.evidence_id: item for item in request.evidence}),
        frames=request.frames,
        clue_by_id=MappingProxyType({clue.clue_id: clue for clue in request.clues}),
        bounds=request.bounds,
        detections=detections,
    )


def abstain_result(
    request: VerifierRequestV1,
    *,
    reason_code: str,
    verifier_version: str = FRAMEWORK_VERSION,
    contradicting_evidence_ids: tuple[str, ...] = (),
) -> VerifierResultV1:
    """A verdict of ``abstain``: asked, but the evidence does not decide it.

    ``abstain`` is not ``contradicted``.  Abstaining says the evidence is
    insufficient; contradiction says the evidence actively disagrees. Collapsing
    them would make fusion penalise a correct video for a question nobody could
    answer, so the two stay distinct all the way to the verdict.

    ``confidence`` is 0.0 because an abstention asserts nothing.
    ``contradicting_evidence_ids`` is still carried when the caller has some:
    accuracy-first keeps contradictions rather than discarding them.
    """
    return _build_result(
        request,
        verdict=VERDICT_ABSTAIN,
        status=STATUS_PARTIAL,
        reason_code=reason_code,
        confidence=0.0,
        contradicting_evidence_ids=contradicting_evidence_ids,
        verifier_version=verifier_version,
    )


# ---------------------------------------------------------------------------
# TVF.4 -- the one place a verdict, status and reason code are decided
# ---------------------------------------------------------------------------


def _build_result(
    request: VerifierRequestV1,
    *,
    verdict: str,
    status: str,
    reason_code: str,
    confidence: float,
    supporting_evidence_ids: tuple[str, ...] = (),
    contradicting_evidence_ids: tuple[str, ...] = (),
    verifier_version: str = FRAMEWORK_VERSION,
    payload: Mapping[str, Any] | None = None,
    frames: tuple[OfficialFrameRefV1, ...] | None = None,
) -> VerifierResultV1:
    """Construct and validate every :class:`VerifierResultV1` the framework emits.

    Every builder below routes through here so the verdict/status/reason triple
    is decided in exactly one place.  Four verifiers each deciding it privately
    is four chances to emit a combination the locked validator forbids, and to
    discover it only once a real query runs.

    ``reason_code`` is checked against the closed vocabulary before the record is
    built: an unrecognised code would reach fusion as an unhandled branch and be
    treated as whatever its fallback happens to be.
    """
    if reason_code not in VERIFIER_REASON_CODES:
        raise InterfaceLockError(
            f"unknown verifier reason_code {reason_code!r}; "
            f"expected one of {sorted(VERIFIER_REASON_CODES)}"
        )
    result = VerifierResultV1(
        schema_version=INTERFACE_SCHEMA_VERSION,
        interface_version=INTERFACE_VERSION,
        request_id=request.request_id,
        verifier_type=request.verifier_type,
        verifier_version=verifier_version,
        query=request.query,
        video_id=request.video_id,
        clue_ids=tuple(clue.clue_id for clue in request.clues),
        verdict=verdict,
        status=status,
        reason_code=reason_code,
        confidence=confidence,
        supporting_evidence_ids=supporting_evidence_ids,
        contradicting_evidence_ids=contradicting_evidence_ids,
        frames=request.frames if frames is None else frames,
        payload=dict(payload or {}),
    )
    result.validate()
    return result


def supported_result(
    request: VerifierRequestV1,
    *,
    supporting_evidence_ids: tuple[str, ...],
    confidence: float,
    reason_code: str = REASON_OK,
    contradicting_evidence_ids: tuple[str, ...] = (),
    verifier_version: str = FRAMEWORK_VERSION,
    payload: Mapping[str, Any] | None = None,
    frames: tuple[OfficialFrameRefV1, ...] | None = None,
) -> VerifierResultV1:
    """A verdict of ``supported``, which must cite the evidence supporting it.

    The locked validator rejects a supported verdict with no supporting
    evidence, so a claim can never be asserted here without something to point
    at.  Contradicting ids may accompany it: evidence that mostly agrees and
    partly disagrees is a real state, and flattening it would throw away the
    disagreement a reviewer most needs to see.
    """
    return _build_result(
        request,
        verdict=VERDICT_SUPPORTED,
        status=STATUS_COMPLETE,
        reason_code=reason_code,
        confidence=confidence,
        supporting_evidence_ids=supporting_evidence_ids,
        contradicting_evidence_ids=contradicting_evidence_ids,
        verifier_version=verifier_version,
        payload=payload,
        frames=frames,
    )


def contradicted_result(
    request: VerifierRequestV1,
    *,
    contradicting_evidence_ids: tuple[str, ...],
    confidence: float,
    reason_code: str = REASON_CONTRADICTORY_EVIDENCE,
    verifier_version: str = FRAMEWORK_VERSION,
    payload: Mapping[str, Any] | None = None,
    frames: tuple[OfficialFrameRefV1, ...] | None = None,
) -> VerifierResultV1:
    """A verdict of ``contradicted``: the evidence was read and it disagrees.

    Distinct from ``abstain`` in the one way that matters downstream. An
    abstention is silence and should leave a video's ranking alone; a
    contradiction is a finding and is allowed to move it.
    """
    return _build_result(
        request,
        verdict=VERDICT_CONTRADICTED,
        status=STATUS_COMPLETE,
        reason_code=reason_code,
        confidence=confidence,
        contradicting_evidence_ids=contradicting_evidence_ids,
        verifier_version=verifier_version,
        payload=payload,
        frames=frames,
    )


# ---------------------------------------------------------------------------
# TVF.6 -- collect VerifierResultV1, deterministically and without fusing
# ---------------------------------------------------------------------------


class Verifier(Protocol):
    """What a registered verifier must offer.  Structural, so nothing imports it."""

    verifier_type: str
    verifier_version: str

    def verify(  # pragma: no cover - protocol
        self, request: VerifierRequestV1, context: VerifierContext
    ) -> VerifierResultV1: ...


@dataclass(frozen=True)
class VerifierRunFailure:
    """One verifier that raised, recorded so the failure is never silent."""

    request_id: str
    verifier_type: str
    exception_type: str
    detail: str


@dataclass(frozen=True)
class VerifierRunUsage:
    """How much verification actually happened, counted rather than estimated."""

    requests_seen: int
    verifiers_run: int
    supported: int
    contradicted: int
    abstained: int
    unavailable: int
    requests_over_cap: int

    def to_record(self) -> dict[str, int]:
        return {
            "requests_seen": self.requests_seen,
            "verifiers_run": self.verifiers_run,
            "supported": self.supported,
            "contradicted": self.contradicted,
            "abstained": self.abstained,
            "unavailable": self.unavailable,
            "requests_over_cap": self.requests_over_cap,
        }


@dataclass(frozen=True)
class VerifierRunOutcome:
    """Results in locked order, plus the usage and failures behind them."""

    results: tuple[VerifierResultV1, ...]
    usage: VerifierRunUsage
    failures: tuple[VerifierRunFailure, ...]


def _run_order(request: VerifierRequestV1) -> tuple[int, str, str]:
    """Sort key: verifier type first, then video, then request id.

    Determinism is required rather than tidy.  X2 consumes these results to
    adjust ranking, so a run whose order depended on dict iteration or on which
    verifier happened to be registered first would make a ranking irreproducible
    from the same bundle.
    """
    return (VERIFIER_TYPE_ORDER.index(request.verifier_type), request.video_id, request.request_id)


def run_verifiers_with_usage(
    requests: Sequence[VerifierRequestV1],
    registry: VerifierRegistry,
    *,
    detections: DetectionSource | None = None,
) -> VerifierRunOutcome:
    """Run every selected verifier and collect the results.

    This function decides *nothing* about ranking.  Turning a verdict into a
    score change is X2's job, and keeping the two apart is what stops a
    collection bug from silently becoming a ranking change.

    One verifier raising does not end the run: the exception becomes an
    ``unavailable`` result for that request and every other verifier still
    executes.  The exception is recorded in ``failures`` rather than discarded,
    so an isolated failure is contained but never silent.
    """
    ordered = sorted(requests, key=_run_order)

    # 7 verifier types x the video bound the bundle already declared.  Derived
    # from data that is already locked, so there is no new number to calibrate.
    max_videos = max((request.bounds.max_videos for request in ordered), default=0)
    cap = len(VERIFIER_TYPE_ORDER) * max_videos

    results: list[VerifierResultV1] = []
    failures: list[VerifierRunFailure] = []
    counts = {VERDICT_SUPPORTED: 0, VERDICT_CONTRADICTED: 0, VERDICT_ABSTAIN: 0}
    unavailable = 0
    verifiers_run = 0

    for request in ordered[:cap]:
        impl = registry.resolve(request.verifier_type)
        if impl is None:
            results.append(unavailable_result(request, reason_code=VERIFIER_NOT_REGISTERED))
            unavailable += 1
            continue

        verifier_version = getattr(impl, "verifier_version", FRAMEWORK_VERSION)
        try:
            result = impl.verify(request, build_context(request, detections=detections))
            # Validate even a registered verifier's own output: an invalid
            # result must not reach fusion just because something returned it.
            result.validate()
        except Exception as exc:  # noqa: BLE001 - isolation is the whole point
            failures.append(
                VerifierRunFailure(
                    request_id=request.request_id,
                    verifier_type=request.verifier_type,
                    exception_type=type(exc).__name__,
                    detail=str(exc),
                )
            )
            results.append(
                unavailable_result(
                    request,
                    reason_code=REASON_CAPABILITY_UNAVAILABLE,
                    verifier_version=verifier_version,
                )
            )
            unavailable += 1
            continue

        verifiers_run += 1
        if result.verdict == VERDICT_UNAVAILABLE:
            unavailable += 1
        else:
            counts[result.verdict] += 1
        results.append(result)

    usage = VerifierRunUsage(
        requests_seen=len(ordered),
        verifiers_run=verifiers_run,
        supported=counts[VERDICT_SUPPORTED],
        contradicted=counts[VERDICT_CONTRADICTED],
        abstained=counts[VERDICT_ABSTAIN],
        unavailable=unavailable,
        requests_over_cap=max(0, len(ordered) - cap),
    )
    return VerifierRunOutcome(results=tuple(results), usage=usage, failures=tuple(failures))


def run_verifiers(
    requests: Sequence[VerifierRequestV1],
    registry: VerifierRegistry,
    *,
    detections: DetectionSource | None = None,
) -> tuple[VerifierResultV1, ...]:
    """Results only, in locked order.  See :func:`run_verifiers_with_usage`."""
    return run_verifiers_with_usage(requests, registry, detections=detections).results


__all__ = [
    "BONUS_VERIFIER_TYPE_ORDER",
    "FRAMEWORK_VERSION",
    "INTENT_TO_VERIFIER",
    "REASON_BOUND_EXHAUSTED",
    "REASON_CAPABILITY_UNAVAILABLE",
    "REASON_CONTRADICTORY_EVIDENCE",
    "REASON_EVIDENCE_INSUFFICIENT",
    "REASON_NO_EVIDENCE",
    "REASON_OK",
    "VERIFIER_REASON_CODES",
    "VERIFIER_REASON_CODE_ORDER",
    "X1_COUNT_PAYLOAD_VERSION",
    "DetectionSource",
    "Verifier",
    "VerifierContext",
    "VerifierRunFailure",
    "VerifierRunOutcome",
    "VerifierRunUsage",
    "abstain_result",
    "build_context",
    "contradicted_result",
    "prepare_bonus_verifier_requests",
    "run_verifiers",
    "run_verifiers_with_usage",
    "supported_result",
    "REQUEST_SKIP_NO_CLUE_IDENTITY",
    "REQUEST_SKIP_REASONS",
    "REQUEST_SKIP_REASON_ORDER",
    "REQUEST_SKIP_VALIDATION_FAILED",
    "VERIFIER_NOT_REGISTERED",
    "RequestBuildOutcome",
    "RequestBuildSkip",
    "VerifierRegistry",
    "build_verifier_requests",
    "build_verifier_requests_with_skips",
    "select",
    "unavailable_result",
]
