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

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace

from backend.aic.search_v2.interfaces import (
    INTERFACE_SCHEMA_VERSION,
    INTERFACE_VERSION,
    VERIFIER_TYPES,
    ClueIdentityV1,
    EvidenceRecordV1,
    InterfaceLockError,
    LocalizationBundleV1,
    LocalizationRecordV1,
    OfficialFrameRefV1,
    RetrievalBundleV1,
    VerifierRequestV1,
)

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


__all__ = [
    "FRAMEWORK_VERSION",
    "REQUEST_SKIP_NO_CLUE_IDENTITY",
    "REQUEST_SKIP_REASONS",
    "REQUEST_SKIP_REASON_ORDER",
    "REQUEST_SKIP_VALIDATION_FAILED",
    "RequestBuildOutcome",
    "RequestBuildSkip",
    "build_verifier_requests",
    "build_verifier_requests_with_skips",
]
