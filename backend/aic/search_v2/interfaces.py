"""Phase 2B.5 cross-phase Interface Lock v1.

This module freezes the *boundaries* between Search V2 phases.  It does not
implement, and must never implement, Phase 3+ algorithms: no fusion, no score
normalisation, no temporal dynamic programming, no within-video reranking, no
verifier logic, no TRAKE solver, no QA solver, no ASR retrieval.

Everything here is additive and behaviour-neutral for the approved Phase 2B
runtime.  :func:`build_retrieval_bundle_v1` is a pure read-only adapter over an
already-produced :class:`~backend.aic.search_v2.runtime.SearchV2RuntimeResult`;
importing or calling it cannot change production result content or ordering.

Frame identity — read this before touching any frame field
-----------------------------------------------------------
Two distinct integers exist and are deliberately never conflated:

``n``
    The BTC keyframe *ordinal*.  ``(video_id, n)`` is the canonical **source**
    identity and the input to the authoritative mapping performed by
    :class:`~backend.aic.frame_identity.AuthoritativeFrameResolver`.

``frame_idx``
    The exact value shipped in the authoritative
    :class:`~backend.aic.corpus.CorpusRow`, and therefore the value written as
    ``frame_id`` in an official submission row.  This is the **submittable**
    identity.

:class:`OfficialFrameRefV1` carries both, never derives one from the other, and
never synthesises FPS, PTS or timestamps.  A missing ``official_n`` means "this
retrieval arm did not assert a source ordinal", not "zero" and not "unknown but
guessable".
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from backend.aic.search_v2.query_plan import (
    canonical_json_bytes,
    canonical_payload_sha256,
)

INTERFACE_SCHEMA_VERSION = 1
INTERFACE_VERSION = "search-v2-interface-lock-v1"

#: Statuses are re-declared rather than imported so that a later Phase 2B
#: refactor cannot silently change cross-phase meaning.  ``test_interfaces``
#: asserts they stay identical to the runtime constants.
STATUS_COMPLETE = "complete"
STATUS_PARTIAL = "partial"
STATUS_RAW_ONLY = "raw_only"
STATUS_REFUSED = "refused"
STATUS_AUTHORITY_FAILURE = "authority_failure"

INTERFACE_STATUS_ORDER = (
    STATUS_COMPLETE,
    STATUS_PARTIAL,
    STATUS_RAW_ONLY,
    STATUS_REFUSED,
    STATUS_AUTHORITY_FAILURE,
)
INTERFACE_STATUSES = frozenset(INTERFACE_STATUS_ORDER)

#: Downstream phases may consume supplemental content only in these states.
DOWNSTREAM_PERMITTED_STATUSES = frozenset({STATUS_COMPLETE, STATUS_PARTIAL})
#: In these states the legacy raw baseline remains authoritative and the
#: supplemental collections are required to be empty.
RAW_AUTHORITATIVE_STATUSES = frozenset({STATUS_RAW_ONLY, STATUS_REFUSED, STATUS_AUTHORITY_FAILURE})

CAPABILITY_ORDER = ("visual", "ocr", "asr")
CAPABILITIES = frozenset(CAPABILITY_ORDER)
CHANNEL_ORDER = ("arm1", "arm2", "arm3", "ocr_b", "asr")
CHANNELS = frozenset(CHANNEL_ORDER)

VERIFIER_TYPE_ORDER = (
    "count",
    "relation",
    "negation",
    "comparison",
    "symbolic_sequence",
    "trake",
    "qa",
)
VERIFIER_TYPES = frozenset(VERIFIER_TYPE_ORDER)

VERDICT_SUPPORTED = "supported"
VERDICT_CONTRADICTED = "contradicted"
VERDICT_ABSTAIN = "abstain"
VERDICT_UNAVAILABLE = "unavailable"
VERDICT_ORDER = (
    VERDICT_SUPPORTED,
    VERDICT_CONTRADICTED,
    VERDICT_ABSTAIN,
    VERDICT_UNAVAILABLE,
)
VERDICTS = frozenset(VERDICT_ORDER)

#: Core identity may never be smuggled through the untyped extension area.
RESERVED_EXTENSION_KEYS = frozenset(
    {
        "candidate_id",
        "canonical_digest",
        "clue_id",
        "evidence_id",
        "evidence_ids",
        "frame_idx",
        "official_n",
        "query_id",
        "schema_version",
        "video_id",
    }
)


class InterfaceLockError(ValueError):
    """A Phase 2B.5 cross-phase contract was violated."""


def _fields_mismatch(label: str, expected: frozenset[str], record: Mapping[str, Any]) -> str:
    fields = set(record)
    return (
        f"{label} fields mismatch: missing={sorted(expected - fields)}, "
        f"extra={sorted(fields - expected)}"
    )


def _require_mapping(label: str, record: Any, expected: frozenset[str]) -> Mapping[str, Any]:
    if not isinstance(record, Mapping):
        raise InterfaceLockError(f"{label} must be an object")
    if set(record) != expected:
        raise InterfaceLockError(_fields_mismatch(label, expected, record))
    return record


def _require_text(label: str, value: Any) -> str:
    if not isinstance(value, str) or not value:
        raise InterfaceLockError(f"{label} must be a non-empty string")
    return value


def _require_sha256(label: str, value: Any) -> str:
    text = _require_text(label, value)
    if len(text) != 64 or any(char not in "0123456789abcdef" for char in text):
        raise InterfaceLockError(f"{label} must be a lowercase hex sha256 digest")
    return text


def _require_int(label: str, value: Any, *, minimum: int) -> int:
    if type(value) is not int or value < minimum:
        raise InterfaceLockError(f"{label} must be an int >= {minimum}")
    return value


def _require_optional_int(label: str, value: Any, *, minimum: int) -> int | None:
    if value is None:
        return None
    return _require_int(label, value, minimum=minimum)


def _require_bool(label: str, value: Any) -> bool:
    if not isinstance(value, bool):
        raise InterfaceLockError(f"{label} must be a bool")
    return value


def _require_score(label: str, value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InterfaceLockError(f"{label} must be a finite number")
    number = float(value)
    if number != number or number in (float("inf"), float("-inf")):
        raise InterfaceLockError(f"{label} must be a finite number")
    return number


def _require_str_tuple(label: str, value: Any) -> tuple[str, ...]:
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise InterfaceLockError(f"{label} must be a sequence of strings")
    return tuple(_require_text(f"{label} entry", entry) for entry in value)


def _require_extensions(label: str, value: Any) -> dict[str, Any]:
    """Validate the controlled extension area.

    Extensions exist so later algorithms can attach versioned metadata without
    a breaking change.  They may never carry core identity, and they must stay
    canonical-JSON serialisable so a bundle digest remains deterministic.
    """

    if not isinstance(value, Mapping):
        raise InterfaceLockError(f"{label} must be an object")
    extensions: dict[str, Any] = {}
    for key, item in value.items():
        name = _require_text(f"{label} key", key)
        if name in RESERVED_EXTENSION_KEYS:
            raise InterfaceLockError(f"{label} must not redefine core identity field {name!r}")
        extensions[name] = item
    canonical_json_bytes(extensions)
    return extensions


def _require_member(label: str, value: Any, allowed: frozenset[str]) -> str:
    text = _require_text(label, value)
    if text not in allowed:
        raise InterfaceLockError(f"{label} must be one of {sorted(allowed)}")
    return text


def _require_schema_version(label: str, value: Any) -> int:
    """Fail closed on any version this build does not implement."""

    if type(value) is not int:
        raise InterfaceLockError(f"{label} schema_version must be an int")
    if value != INTERFACE_SCHEMA_VERSION:
        raise InterfaceLockError(
            f"{label} schema_version {value} is not supported by interface "
            f"v{INTERFACE_SCHEMA_VERSION}; a breaking change requires a new interface version"
        )
    return value


# ---------------------------------------------------------------------------
# I01 / I02 — query and clue identity
# ---------------------------------------------------------------------------

_QUERY_IDENTITY_FIELDS = frozenset(
    {
        "query_id",
        "query_type",
        "source_sha256",
        "source_plan_digest",
        "execution_plan_digest",
    }
)


@dataclass(frozen=True)
class QueryIdentityV1:
    """Immutable binding between a downstream object and its originating query.

    Every field is copied from Phase 1A/1B/2A output.  No downstream phase may
    regenerate, translate or normalise these values.
    """

    query_id: str
    query_type: str
    source_sha256: str
    source_plan_digest: str
    execution_plan_digest: str

    def to_record(self) -> dict[str, Any]:
        return {
            "query_id": self.query_id,
            "query_type": self.query_type,
            "source_sha256": self.source_sha256,
            "source_plan_digest": self.source_plan_digest,
            "execution_plan_digest": self.execution_plan_digest,
        }

    def validate(self) -> None:
        _require_text("query_id", self.query_id)
        _require_text("query_type", self.query_type)
        _require_sha256("source_sha256", self.source_sha256)
        _require_sha256("source_plan_digest", self.source_plan_digest)
        _require_sha256("execution_plan_digest", self.execution_plan_digest)

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> QueryIdentityV1:
        data = _require_mapping("query identity", record, _QUERY_IDENTITY_FIELDS)
        identity = cls(
            query_id=data["query_id"],
            query_type=data["query_type"],
            source_sha256=data["source_sha256"],
            source_plan_digest=data["source_plan_digest"],
            execution_plan_digest=data["execution_plan_digest"],
        )
        identity.validate()
        return identity


_CLUE_IDENTITY_FIELDS = frozenset({"clue_id", "clue_excerpt_sha256", "required", "temporal_role"})


@dataclass(frozen=True)
class ClueIdentityV1:
    """Exact identity of one semantic clue, bound to its source excerpt.

    ``clue_excerpt_sha256`` is the Phase 1B ``excerpt_sha256``.  Two clues with
    the same ``clue_id`` but different excerpt digests are different clues and
    must never be merged; a downstream phase that needs new text must open a
    new interface version rather than reuse an existing clue identity.
    """

    clue_id: str
    clue_excerpt_sha256: str
    required: bool
    temporal_role: str

    def to_record(self) -> dict[str, Any]:
        return {
            "clue_id": self.clue_id,
            "clue_excerpt_sha256": self.clue_excerpt_sha256,
            "required": self.required,
            "temporal_role": self.temporal_role,
        }

    def validate(self) -> None:
        _require_text("clue_id", self.clue_id)
        _require_sha256("clue_excerpt_sha256", self.clue_excerpt_sha256)
        _require_bool("clue required", self.required)
        _require_text("clue temporal_role", self.temporal_role)

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> ClueIdentityV1:
        data = _require_mapping("clue identity", record, _CLUE_IDENTITY_FIELDS)
        clue = cls(
            clue_id=data["clue_id"],
            clue_excerpt_sha256=data["clue_excerpt_sha256"],
            required=data["required"],
            temporal_role=data["temporal_role"],
        )
        clue.validate()
        return clue


# ---------------------------------------------------------------------------
# I05 — official frame identity
# ---------------------------------------------------------------------------

_FRAME_REF_FIELDS = frozenset(
    {"video_id", "frame_idx", "official_n", "source_video_id", "source_n"}
)


@dataclass(frozen=True)
class OfficialFrameRefV1:
    """Exact frame identity with source provenance, never approximated.

    ``frame_idx`` is the submittable identity (written as ``frame_id`` in an
    official row).  ``official_n`` is the BTC keyframe ordinal asserted by the
    producing arm for the same corpus row, and ``(source_video_id, source_n)``
    records the originating occurrence when a channel expands one logical hit
    into several source occurrences.

    Nothing in this class derives one field from another.  No FPS, PTS, decoded
    frame order or JPEG enumeration is used or permitted.
    """

    video_id: str
    frame_idx: int
    official_n: int | None = None
    source_video_id: str | None = None
    source_n: int | None = None

    def to_record(self) -> dict[str, Any]:
        return {
            "video_id": self.video_id,
            "frame_idx": self.frame_idx,
            "official_n": self.official_n,
            "source_video_id": self.source_video_id,
            "source_n": self.source_n,
        }

    def validate(self) -> None:
        _require_text("frame video_id", self.video_id)
        _require_int("frame_idx", self.frame_idx, minimum=0)
        _require_optional_int("official_n", self.official_n, minimum=1)
        _require_optional_int("source_n", self.source_n, minimum=1)
        if self.source_video_id is not None:
            _require_text("source_video_id", self.source_video_id)

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> OfficialFrameRefV1:
        data = _require_mapping("official frame ref", record, _FRAME_REF_FIELDS)
        ref = cls(
            video_id=data["video_id"],
            frame_idx=data["frame_idx"],
            official_n=data["official_n"],
            source_video_id=data["source_video_id"],
            source_n=data["source_n"],
        )
        ref.validate()
        return ref


# ---------------------------------------------------------------------------
# I04 — evidence
# ---------------------------------------------------------------------------

_EVIDENCE_FIELDS = frozenset(
    {
        "evidence_id",
        "query_id",
        "source_plan_digest",
        "execution_plan_digest",
        "clue_id",
        "clue_excerpt_sha256",
        "capability",
        "channel_id",
        "frame",
        "rank",
        "score",
        "query_text_sha256",
        "query_en_sha256",
        "binding_provenance",
    }
)


@dataclass(frozen=True)
class EvidenceRecordV1:
    """One retrieval observation, first-class and never silently deduplicated.

    Two evidence records that differ in any field — including only in
    ``source_n`` — are distinct observations.  Collapsing them would destroy the
    OCR one-to-many lineage that Phase 3+ needs.
    """

    evidence_id: str
    query_id: str
    source_plan_digest: str
    execution_plan_digest: str
    clue_id: str
    clue_excerpt_sha256: str
    capability: str
    channel_id: str
    frame: OfficialFrameRefV1
    rank: int
    score: float
    query_text_sha256: str
    query_en_sha256: str | None
    binding_provenance: str

    def to_record(self) -> dict[str, Any]:
        return {
            "evidence_id": self.evidence_id,
            "query_id": self.query_id,
            "source_plan_digest": self.source_plan_digest,
            "execution_plan_digest": self.execution_plan_digest,
            "clue_id": self.clue_id,
            "clue_excerpt_sha256": self.clue_excerpt_sha256,
            "capability": self.capability,
            "channel_id": self.channel_id,
            "frame": self.frame.to_record(),
            "rank": self.rank,
            "score": self.score,
            "query_text_sha256": self.query_text_sha256,
            "query_en_sha256": self.query_en_sha256,
            "binding_provenance": self.binding_provenance,
        }

    def validate(self) -> None:
        _require_text("evidence_id", self.evidence_id)
        _require_text("evidence query_id", self.query_id)
        _require_sha256("evidence source_plan_digest", self.source_plan_digest)
        _require_sha256("evidence execution_plan_digest", self.execution_plan_digest)
        _require_text("evidence clue_id", self.clue_id)
        _require_sha256("evidence clue_excerpt_sha256", self.clue_excerpt_sha256)
        _require_member("evidence capability", self.capability, CAPABILITIES)
        _require_member("evidence channel_id", self.channel_id, CHANNELS)
        if not isinstance(self.frame, OfficialFrameRefV1):
            raise InterfaceLockError("evidence frame must be an OfficialFrameRefV1")
        self.frame.validate()
        _require_int("evidence rank", self.rank, minimum=1)
        _require_score("evidence score", self.score)
        _require_sha256("evidence query_text_sha256", self.query_text_sha256)
        if self.query_en_sha256 is not None:
            _require_sha256("evidence query_en_sha256", self.query_en_sha256)
        _require_text("evidence binding_provenance", self.binding_provenance)

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> EvidenceRecordV1:
        data = _require_mapping("evidence", record, _EVIDENCE_FIELDS)
        item = cls(
            evidence_id=data["evidence_id"],
            query_id=data["query_id"],
            source_plan_digest=data["source_plan_digest"],
            execution_plan_digest=data["execution_plan_digest"],
            clue_id=data["clue_id"],
            clue_excerpt_sha256=data["clue_excerpt_sha256"],
            capability=data["capability"],
            channel_id=data["channel_id"],
            frame=OfficialFrameRefV1.from_record(data["frame"]),
            rank=data["rank"],
            score=data["score"],
            query_text_sha256=data["query_text_sha256"],
            query_en_sha256=data["query_en_sha256"],
            binding_provenance=data["binding_provenance"],
        )
        item.validate()
        return item


# ---------------------------------------------------------------------------
# I03 — candidate
# ---------------------------------------------------------------------------

_CANDIDATE_FIELDS = frozenset({"candidate_id", "video_id", "frame_idx", "evidence_ids"})


@dataclass(frozen=True)
class CandidateRecordV1:
    """One deduplicated ``(video_id, frame_idx)`` with all supporting evidence.

    A candidate is explicitly one-to-many over evidence.  ``evidence_ids`` keeps
    producer order and may legitimately contain records from several channels
    and modalities; consumers must not assume one candidate means one evidence.
    """

    candidate_id: str
    video_id: str
    frame_idx: int
    evidence_ids: tuple[str, ...]

    def to_record(self) -> dict[str, Any]:
        return {
            "candidate_id": self.candidate_id,
            "video_id": self.video_id,
            "frame_idx": self.frame_idx,
            "evidence_ids": list(self.evidence_ids),
        }

    def validate(self) -> None:
        _require_text("candidate_id", self.candidate_id)
        _require_text("candidate video_id", self.video_id)
        _require_int("candidate frame_idx", self.frame_idx, minimum=0)
        evidence_ids = _require_str_tuple("candidate evidence_ids", self.evidence_ids)
        if not evidence_ids:
            raise InterfaceLockError("candidate must reference at least one evidence record")
        if len(set(evidence_ids)) != len(evidence_ids):
            raise InterfaceLockError("candidate evidence_ids must be unique")

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> CandidateRecordV1:
        data = _require_mapping("candidate", record, _CANDIDATE_FIELDS)
        raw_ids = data["evidence_ids"]
        if isinstance(raw_ids, (str, bytes)) or not isinstance(raw_ids, Sequence):
            raise InterfaceLockError("candidate evidence_ids must be a sequence")
        candidate = cls(
            candidate_id=data["candidate_id"],
            video_id=data["video_id"],
            frame_idx=data["frame_idx"],
            evidence_ids=tuple(raw_ids),
        )
        candidate.validate()
        return candidate


# ---------------------------------------------------------------------------
# I14 — bounded work
# ---------------------------------------------------------------------------

_BOUNDS_FIELDS = frozenset(
    {
        "max_unique_candidates",
        "max_evidence_records",
        "max_evidence_bytes",
        "max_videos",
        "max_clues_per_video",
        "max_hypotheses",
        "total_deadline_ms",
        "truncated",
    }
)


@dataclass(frozen=True)
class ResourceBoundsV1:
    """Finite work bounds every phase declares and every consumer may rely on.

    Phase 2B.5 locks the *fields and their meaning* only.  Numerical budgets for
    Phase 3+ stay unassigned here and belong to the Phase 3+ detailed plan; the
    values carried at the Phase 2B boundary are the existing Phase 2A authority.
    ``truncated`` is true when a producer hit a bound and dropped work, which is
    a partial-result signal, never a silent success.
    """

    max_unique_candidates: int
    max_evidence_records: int
    max_evidence_bytes: int
    max_videos: int
    max_clues_per_video: int
    max_hypotheses: int
    total_deadline_ms: int
    truncated: bool

    def to_record(self) -> dict[str, Any]:
        return {
            "max_unique_candidates": self.max_unique_candidates,
            "max_evidence_records": self.max_evidence_records,
            "max_evidence_bytes": self.max_evidence_bytes,
            "max_videos": self.max_videos,
            "max_clues_per_video": self.max_clues_per_video,
            "max_hypotheses": self.max_hypotheses,
            "total_deadline_ms": self.total_deadline_ms,
            "truncated": self.truncated,
        }

    def validate(self) -> None:
        for name in (
            "max_unique_candidates",
            "max_evidence_records",
            "max_evidence_bytes",
            "max_videos",
            "max_clues_per_video",
            "max_hypotheses",
            "total_deadline_ms",
        ):
            _require_int(f"bounds {name}", getattr(self, name), minimum=0)
        _require_bool("bounds truncated", self.truncated)

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> ResourceBoundsV1:
        data = _require_mapping("resource bounds", record, _BOUNDS_FIELDS)
        bounds = cls(
            max_unique_candidates=data["max_unique_candidates"],
            max_evidence_records=data["max_evidence_records"],
            max_evidence_bytes=data["max_evidence_bytes"],
            max_videos=data["max_videos"],
            max_clues_per_video=data["max_clues_per_video"],
            max_hypotheses=data["max_hypotheses"],
            total_deadline_ms=data["total_deadline_ms"],
            truncated=data["truncated"],
        )
        bounds.validate()
        return bounds


# ---------------------------------------------------------------------------
# I13 — provenance
# ---------------------------------------------------------------------------

_PROVENANCE_FIELDS = frozenset(
    {
        "producer",
        "producer_version",
        "budget_profile_id",
        "budget_profile_digest",
        "authority_lock_sha",
        "authority_fixture_sha256",
        "authority_manifest_sha256",
        "authority_manifest_digest",
        "authority_freeze_digest",
    }
)


@dataclass(frozen=True)
class ProvenanceV1:
    """Machine-readable link back to the exact authorities that produced data.

    Stable identifiers and digests are carried instead of copied payloads, so a
    final answer can be audited without every downstream object embedding the
    whole plan.
    """

    producer: str
    producer_version: str
    budget_profile_id: str
    budget_profile_digest: str
    authority_lock_sha: str
    authority_fixture_sha256: str
    authority_manifest_sha256: str
    authority_manifest_digest: str
    authority_freeze_digest: str

    def to_record(self) -> dict[str, Any]:
        return {
            "producer": self.producer,
            "producer_version": self.producer_version,
            "budget_profile_id": self.budget_profile_id,
            "budget_profile_digest": self.budget_profile_digest,
            "authority_lock_sha": self.authority_lock_sha,
            "authority_fixture_sha256": self.authority_fixture_sha256,
            "authority_manifest_sha256": self.authority_manifest_sha256,
            "authority_manifest_digest": self.authority_manifest_digest,
            "authority_freeze_digest": self.authority_freeze_digest,
        }

    def validate(self) -> None:
        for name in ("producer", "producer_version", "budget_profile_id", "authority_lock_sha"):
            _require_text(f"provenance {name}", getattr(self, name))
        for name in (
            "budget_profile_digest",
            "authority_fixture_sha256",
            "authority_manifest_sha256",
            "authority_manifest_digest",
            "authority_freeze_digest",
        ):
            _require_sha256(f"provenance {name}", getattr(self, name))

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> ProvenanceV1:
        data = _require_mapping("provenance", record, _PROVENANCE_FIELDS)
        provenance = cls(
            producer=data["producer"],
            producer_version=data["producer_version"],
            budget_profile_id=data["budget_profile_id"],
            budget_profile_digest=data["budget_profile_digest"],
            authority_lock_sha=data["authority_lock_sha"],
            authority_fixture_sha256=data["authority_fixture_sha256"],
            authority_manifest_sha256=data["authority_manifest_sha256"],
            authority_manifest_digest=data["authority_manifest_digest"],
            authority_freeze_digest=data["authority_freeze_digest"],
        )
        provenance.validate()
        return provenance


# ---------------------------------------------------------------------------
# I06 — RetrievalBundle: the Phase 2B -> Phase 3 hard lock
# ---------------------------------------------------------------------------

_RETRIEVAL_BUNDLE_FIELDS = frozenset(
    {
        "schema_version",
        "interface_version",
        "query",
        "clues",
        "status",
        "stop_reasons",
        "candidates",
        "evidence",
        "bounds",
        "provenance",
        "usage",
        "extensions",
        "canonical_digest",
    }
)


@dataclass(frozen=True)
class RetrievalBundleV1:
    """Everything Phase 3 may rely on from Phase 2B, with no hidden state.

    Phase 3 must be able to aggregate purely from this object.  Reaching back
    into Phase 2B internals is a contract violation.

    Modality union is preserved: visual and OCR evidence coexist here and must
    not be intersected before aggregation.  A clue with no evidence from one
    modality keeps its evidence from the others.
    """

    schema_version: int
    interface_version: str
    query: QueryIdentityV1
    clues: tuple[ClueIdentityV1, ...]
    status: str
    stop_reasons: tuple[str, ...]
    candidates: tuple[CandidateRecordV1, ...]
    evidence: tuple[EvidenceRecordV1, ...]
    bounds: ResourceBoundsV1
    provenance: ProvenanceV1
    usage: Mapping[str, Any]
    extensions: Mapping[str, Any]
    canonical_digest: str

    def to_record(self, *, include_digest: bool = True) -> dict[str, Any]:
        record = {
            "schema_version": self.schema_version,
            "interface_version": self.interface_version,
            "query": self.query.to_record(),
            "clues": [clue.to_record() for clue in self.clues],
            "status": self.status,
            "stop_reasons": list(self.stop_reasons),
            "candidates": [candidate.to_record() for candidate in self.candidates],
            "evidence": [item.to_record() for item in self.evidence],
            "bounds": self.bounds.to_record(),
            "provenance": self.provenance.to_record(),
            "usage": dict(self.usage),
            "extensions": dict(self.extensions),
        }
        if include_digest:
            record["canonical_digest"] = self.canonical_digest
        return record

    def canonical_bytes(self, *, include_digest: bool = True) -> bytes:
        return canonical_json_bytes(self.to_record(include_digest=include_digest))

    def validate(self) -> None:
        validate_retrieval_bundle_v1(self)

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> RetrievalBundleV1:
        data = _require_mapping("retrieval bundle", record, _RETRIEVAL_BUNDLE_FIELDS)
        _require_schema_version("retrieval bundle", data["schema_version"])
        for name in ("clues", "candidates", "evidence"):
            value = data[name]
            if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
                raise InterfaceLockError(f"retrieval bundle {name} must be a sequence")
        bundle = cls(
            schema_version=data["schema_version"],
            interface_version=data["interface_version"],
            query=QueryIdentityV1.from_record(data["query"]),
            clues=tuple(ClueIdentityV1.from_record(item) for item in data["clues"]),
            status=data["status"],
            stop_reasons=tuple(data["stop_reasons"]),
            candidates=tuple(CandidateRecordV1.from_record(item) for item in data["candidates"]),
            evidence=tuple(EvidenceRecordV1.from_record(item) for item in data["evidence"]),
            bounds=ResourceBoundsV1.from_record(data["bounds"]),
            provenance=ProvenanceV1.from_record(data["provenance"]),
            usage=dict(data["usage"]) if isinstance(data["usage"], Mapping) else data["usage"],
            extensions=_require_extensions("retrieval bundle extensions", data["extensions"]),
            canonical_digest=data["canonical_digest"],
        )
        bundle.validate()
        return bundle

    def downstream_permitted(self) -> bool:
        """True when Phase 3+ may consume the supplemental collections."""

        return self.status in DOWNSTREAM_PERMITTED_STATUSES


def validate_retrieval_bundle_v1(bundle: RetrievalBundleV1) -> None:
    """Enforce every Phase 2B -> Phase 3 invariant."""

    _require_schema_version("retrieval bundle", bundle.schema_version)
    if bundle.interface_version != INTERFACE_VERSION:
        raise InterfaceLockError(
            f"retrieval bundle interface_version must be {INTERFACE_VERSION!r}"
        )
    bundle.query.validate()
    _require_member("retrieval bundle status", bundle.status, INTERFACE_STATUSES)
    _require_str_tuple("retrieval bundle stop_reasons", bundle.stop_reasons)
    bundle.bounds.validate()
    bundle.provenance.validate()
    if not isinstance(bundle.usage, Mapping):
        raise InterfaceLockError("retrieval bundle usage must be an object")
    _require_extensions("retrieval bundle extensions", bundle.extensions)

    clue_ids: dict[str, str] = {}
    for clue in bundle.clues:
        clue.validate()
        if clue.clue_id in clue_ids:
            raise InterfaceLockError(f"duplicate clue identity {clue.clue_id!r}")
        clue_ids[clue.clue_id] = clue.clue_excerpt_sha256

    evidence_by_id: dict[str, EvidenceRecordV1] = {}
    seen_evidence: set[tuple[Any, ...]] = set()
    for item in bundle.evidence:
        item.validate()
        if item.evidence_id in evidence_by_id:
            raise InterfaceLockError(f"duplicate evidence_id {item.evidence_id!r}")
        # Cross-query and cross-clue contamination must fail closed.
        if item.query_id != bundle.query.query_id:
            raise InterfaceLockError(f"evidence {item.evidence_id!r} is bound to a different query")
        if item.source_plan_digest != bundle.query.source_plan_digest:
            raise InterfaceLockError(
                f"evidence {item.evidence_id!r} carries a foreign source plan digest"
            )
        if item.execution_plan_digest != bundle.query.execution_plan_digest:
            raise InterfaceLockError(
                f"evidence {item.evidence_id!r} carries a foreign execution plan digest"
            )
        if clue_ids and item.clue_id not in clue_ids:
            raise InterfaceLockError(
                f"evidence {item.evidence_id!r} references unknown clue {item.clue_id!r}"
            )
        if clue_ids and clue_ids[item.clue_id] != item.clue_excerpt_sha256:
            raise InterfaceLockError(
                f"evidence {item.evidence_id!r} contradicts the locked clue excerpt digest"
            )
        identity = (
            item.clue_id,
            item.channel_id,
            item.frame.video_id,
            item.frame.frame_idx,
            item.frame.official_n,
            item.frame.source_video_id,
            item.frame.source_n,
            item.rank,
        )
        if identity in seen_evidence:
            raise InterfaceLockError(
                "distinct evidence must not be duplicated; identical observation repeated"
            )
        seen_evidence.add(identity)
        evidence_by_id[item.evidence_id] = item

    seen_candidates: set[tuple[str, int]] = set()
    referenced: set[str] = set()
    for candidate in bundle.candidates:
        candidate.validate()
        key = (candidate.video_id, candidate.frame_idx)
        if key in seen_candidates:
            raise InterfaceLockError(
                f"duplicate candidate identity {candidate.video_id!r}/{candidate.frame_idx}"
            )
        seen_candidates.add(key)
        for evidence_id in candidate.evidence_ids:
            item = evidence_by_id.get(evidence_id)
            if item is None:
                raise InterfaceLockError(
                    f"candidate {candidate.candidate_id!r} references missing evidence"
                )
            if (item.frame.video_id, item.frame.frame_idx) != key:
                raise InterfaceLockError(
                    f"candidate {candidate.candidate_id!r} references evidence for a "
                    "different frame identity"
                )
            referenced.add(evidence_id)

    orphaned = set(evidence_by_id) - referenced
    if orphaned:
        raise InterfaceLockError(f"evidence not reachable from any candidate: {sorted(orphaned)}")

    if bundle.status in RAW_AUTHORITATIVE_STATUSES and (bundle.candidates or bundle.evidence):
        raise InterfaceLockError(
            f"status {bundle.status!r} keeps the raw baseline authoritative and must "
            "carry no supplemental candidates or evidence"
        )
    if len(bundle.candidates) > bundle.bounds.max_unique_candidates:
        raise InterfaceLockError("retrieval bundle exceeds its declared candidate bound")
    if len(bundle.evidence) > bundle.bounds.max_evidence_records:
        raise InterfaceLockError("retrieval bundle exceeds its declared evidence bound")


def build_retrieval_bundle_v1(
    *,
    pipeline: Any,
    result: Any,
    extensions: Mapping[str, Any] | None = None,
) -> RetrievalBundleV1:
    """Adapt an already-produced Phase 2B result into the locked bundle.

    Read-only and behaviour-neutral: this never invokes retrieval, never
    reorders anything, and never mutates ``pipeline`` or ``result``.  It exists
    so Phase 3 can be written against a typed contract instead of against the
    runtime's internal ``Mapping[str, Any]`` rows.
    """

    base = pipeline.source_plan.base_plan
    query = QueryIdentityV1(
        query_id=base.query_id,
        query_type=base.query_type,
        source_sha256=base.source_sha256,
        source_plan_digest=result.source_plan_digest,
        execution_plan_digest=result.execution_plan_digest,
    )
    clues = tuple(
        ClueIdentityV1(
            clue_id=clue.clue_id,
            clue_excerpt_sha256=clue.excerpt_sha256,
            required=clue.required,
            temporal_role=clue.temporal_role,
        )
        for clue in pipeline.source_plan.semantic_clues
    )
    evidence = tuple(
        EvidenceRecordV1(
            evidence_id=str(item["evidence_id"]),
            query_id=str(item["query_id"]),
            source_plan_digest=str(item["source_plan_digest"]),
            execution_plan_digest=str(item["execution_plan_digest"]),
            clue_id=str(item["clue_id"]),
            clue_excerpt_sha256=str(item["clue_excerpt_sha256"]),
            capability=str(item["capability"]),
            channel_id=str(item["channel_id"]),
            frame=OfficialFrameRefV1(
                video_id=str(item["video_id"]),
                frame_idx=int(item["frame_idx"]),
                official_n=item["official_n"],
                source_video_id=item["source_video_id"],
                source_n=item["source_n"],
            ),
            rank=int(item["rank"]),
            score=float(item["score"]),
            query_text_sha256=str(item["query_text_sha256"]),
            query_en_sha256=item["query_en_sha256"],
            binding_provenance=str(item["binding_provenance"]),
        )
        for item in result.evidence
    )
    candidates = tuple(
        CandidateRecordV1(
            candidate_id=str(item["candidate_id"]),
            video_id=str(item["video_id"]),
            frame_idx=int(item["frame_idx"]),
            evidence_ids=tuple(str(value) for value in item["evidence_ids"]),
        )
        for item in result.candidates
    )
    profile = pipeline.budget_profile
    caps = pipeline.execution_plan.downstream_caps
    bounds = ResourceBoundsV1(
        max_unique_candidates=profile.max_unique_candidates,
        max_evidence_records=profile.max_evidence_records,
        max_evidence_bytes=profile.max_evidence_bytes,
        max_videos=caps.max_videos_for_refinement,
        max_clues_per_video=caps.max_clues_per_video,
        max_hypotheses=caps.max_rows_scored,
        total_deadline_ms=profile.total_deadline_ms,
        truncated=bool(result.stop_reasons),
    )
    provenance = ProvenanceV1(
        producer="search-v2-phase2b-runtime",
        producer_version=result.to_record()["runtime_version"],
        budget_profile_id=result.budget_profile_id,
        budget_profile_digest=result.budget_profile_digest,
        authority_lock_sha=result.to_record()["authority_lock_sha"],
        authority_fixture_sha256=result.authority_fixture_sha256,
        authority_manifest_sha256=result.authority_manifest_sha256,
        authority_manifest_digest=result.authority_manifest_digest,
        authority_freeze_digest=result.authority_freeze_digest,
    )
    payload = {
        "schema_version": INTERFACE_SCHEMA_VERSION,
        "interface_version": INTERFACE_VERSION,
        "query": query.to_record(),
        "clues": [clue.to_record() for clue in clues],
        "status": result.status,
        "stop_reasons": list(result.stop_reasons),
        "candidates": [candidate.to_record() for candidate in candidates],
        "evidence": [item.to_record() for item in evidence],
        "bounds": bounds.to_record(),
        "provenance": provenance.to_record(),
        "usage": dict(result.usage),
        "extensions": _require_extensions("retrieval bundle extensions", extensions or {}),
    }
    bundle = RetrievalBundleV1(
        schema_version=INTERFACE_SCHEMA_VERSION,
        interface_version=INTERFACE_VERSION,
        query=query,
        clues=clues,
        status=result.status,
        stop_reasons=tuple(result.stop_reasons),
        candidates=candidates,
        evidence=evidence,
        bounds=bounds,
        provenance=provenance,
        usage=dict(result.usage),
        extensions=dict(payload["extensions"]),
        canonical_digest=canonical_payload_sha256(payload),
    )
    bundle.validate()
    return bundle


# ---------------------------------------------------------------------------
# I07 — Phase 3 aggregation output -> Phase 4
# ---------------------------------------------------------------------------

_CLUE_CONTRIBUTION_FIELDS = frozenset(
    {"clue_id", "candidate_ids", "evidence_ids", "channel_ids", "score"}
)


@dataclass(frozen=True)
class ClueContributionV1:
    """What one clue contributed to one video, with lineage intact."""

    clue_id: str
    candidate_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    channel_ids: tuple[str, ...]
    score: float

    def to_record(self) -> dict[str, Any]:
        return {
            "clue_id": self.clue_id,
            "candidate_ids": list(self.candidate_ids),
            "evidence_ids": list(self.evidence_ids),
            "channel_ids": list(self.channel_ids),
            "score": self.score,
        }

    def validate(self) -> None:
        _require_text("contribution clue_id", self.clue_id)
        _require_str_tuple("contribution candidate_ids", self.candidate_ids)
        ids = _require_str_tuple("contribution evidence_ids", self.evidence_ids)
        if not ids:
            raise InterfaceLockError("clue contribution must cite at least one evidence record")
        for channel in _require_str_tuple("contribution channel_ids", self.channel_ids):
            _require_member("contribution channel_id", channel, CHANNELS)
        _require_score("contribution score", self.score)

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> ClueContributionV1:
        data = _require_mapping("clue contribution", record, _CLUE_CONTRIBUTION_FIELDS)
        contribution = cls(
            clue_id=data["clue_id"],
            candidate_ids=tuple(data["candidate_ids"]),
            evidence_ids=tuple(data["evidence_ids"]),
            channel_ids=tuple(data["channel_ids"]),
            score=data["score"],
        )
        contribution.validate()
        return contribution


_VIDEO_AGGREGATE_FIELDS = frozenset(
    {"video_id", "contributions", "missing_clue_ids", "score", "extensions"}
)


@dataclass(frozen=True)
class VideoAggregateV1:
    """One video's aggregated support.

    ``score`` is an opaque container.  Phase 2B.5 does not prescribe a fusion
    formula, weights or normalisation; any algorithm may fill this field and
    record its own parameters under ``extensions``.
    """

    video_id: str
    contributions: tuple[ClueContributionV1, ...]
    missing_clue_ids: tuple[str, ...]
    score: float
    extensions: Mapping[str, Any]

    def to_record(self) -> dict[str, Any]:
        return {
            "video_id": self.video_id,
            "contributions": [item.to_record() for item in self.contributions],
            "missing_clue_ids": list(self.missing_clue_ids),
            "score": self.score,
            "extensions": dict(self.extensions),
        }

    def validate(self) -> None:
        _require_text("aggregate video_id", self.video_id)
        seen: set[str] = set()
        for contribution in self.contributions:
            contribution.validate()
            if contribution.clue_id in seen:
                raise InterfaceLockError(
                    f"duplicate clue contribution {contribution.clue_id!r} for one video"
                )
            seen.add(contribution.clue_id)
        for clue_id in _require_str_tuple("aggregate missing_clue_ids", self.missing_clue_ids):
            if clue_id in seen:
                raise InterfaceLockError(
                    f"clue {clue_id!r} cannot be both contributing and missing"
                )
        _require_score("aggregate score", self.score)
        _require_extensions("aggregate extensions", self.extensions)

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> VideoAggregateV1:
        data = _require_mapping("video aggregate", record, _VIDEO_AGGREGATE_FIELDS)
        aggregate = cls(
            video_id=data["video_id"],
            contributions=tuple(
                ClueContributionV1.from_record(item) for item in data["contributions"]
            ),
            missing_clue_ids=tuple(data["missing_clue_ids"]),
            score=data["score"],
            extensions=_require_extensions("aggregate extensions", data["extensions"]),
        )
        aggregate.validate()
        return aggregate


_AGGREGATION_BUNDLE_FIELDS = frozenset(
    {
        "schema_version",
        "interface_version",
        "query",
        "status",
        "stop_reasons",
        "videos",
        "bounds",
        "provenance",
        "source_bundle_digest",
        "extensions",
    }
)


@dataclass(frozen=True)
class AggregationBundleV1:
    """Phase 3 output consumed by Phase 4.

    ``source_bundle_digest`` pins the exact :class:`RetrievalBundleV1` this was
    derived from, so provenance survives without copying the whole bundle.
    """

    schema_version: int
    interface_version: str
    query: QueryIdentityV1
    status: str
    stop_reasons: tuple[str, ...]
    videos: tuple[VideoAggregateV1, ...]
    bounds: ResourceBoundsV1
    provenance: ProvenanceV1
    source_bundle_digest: str
    extensions: Mapping[str, Any]

    def to_record(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "interface_version": self.interface_version,
            "query": self.query.to_record(),
            "status": self.status,
            "stop_reasons": list(self.stop_reasons),
            "videos": [video.to_record() for video in self.videos],
            "bounds": self.bounds.to_record(),
            "provenance": self.provenance.to_record(),
            "source_bundle_digest": self.source_bundle_digest,
            "extensions": dict(self.extensions),
        }

    def canonical_bytes(self) -> bytes:
        return canonical_json_bytes(self.to_record())

    def validate(self) -> None:
        _require_schema_version("aggregation bundle", self.schema_version)
        if self.interface_version != INTERFACE_VERSION:
            raise InterfaceLockError("aggregation bundle carries a foreign interface_version")
        self.query.validate()
        _require_member("aggregation status", self.status, INTERFACE_STATUSES)
        _require_str_tuple("aggregation stop_reasons", self.stop_reasons)
        self.bounds.validate()
        self.provenance.validate()
        _require_sha256("aggregation source_bundle_digest", self.source_bundle_digest)
        _require_extensions("aggregation extensions", self.extensions)
        seen: set[str] = set()
        for video in self.videos:
            video.validate()
            if video.video_id in seen:
                raise InterfaceLockError(f"duplicate video aggregate {video.video_id!r}")
            seen.add(video.video_id)
        if len(self.videos) > self.bounds.max_videos:
            raise InterfaceLockError("aggregation bundle exceeds its declared video bound")
        if self.status in RAW_AUTHORITATIVE_STATUSES and self.videos:
            raise InterfaceLockError(
                f"status {self.status!r} keeps the raw baseline authoritative and must "
                "carry no aggregated videos"
            )

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> AggregationBundleV1:
        data = _require_mapping("aggregation bundle", record, _AGGREGATION_BUNDLE_FIELDS)
        _require_schema_version("aggregation bundle", data["schema_version"])
        bundle = cls(
            schema_version=data["schema_version"],
            interface_version=data["interface_version"],
            query=QueryIdentityV1.from_record(data["query"]),
            status=data["status"],
            stop_reasons=tuple(data["stop_reasons"]),
            videos=tuple(VideoAggregateV1.from_record(item) for item in data["videos"]),
            bounds=ResourceBoundsV1.from_record(data["bounds"]),
            provenance=ProvenanceV1.from_record(data["provenance"]),
            source_bundle_digest=data["source_bundle_digest"],
            extensions=_require_extensions("aggregation extensions", data["extensions"]),
        )
        bundle.validate()
        return bundle


# ---------------------------------------------------------------------------
# I08 — Phase 4 temporal output -> Phase 5
# ---------------------------------------------------------------------------

_TEMPORAL_STEP_FIELDS = frozenset(
    {"clue_id", "order_index", "candidate_ids", "evidence_ids", "frame", "score"}
)


@dataclass(frozen=True)
class TemporalStepV1:
    """One ordered clue position inside a temporal hypothesis."""

    clue_id: str
    order_index: int
    candidate_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    frame: OfficialFrameRefV1 | None
    score: float

    def to_record(self) -> dict[str, Any]:
        return {
            "clue_id": self.clue_id,
            "order_index": self.order_index,
            "candidate_ids": list(self.candidate_ids),
            "evidence_ids": list(self.evidence_ids),
            "frame": self.frame.to_record() if self.frame is not None else None,
            "score": self.score,
        }

    def validate(self) -> None:
        _require_text("temporal step clue_id", self.clue_id)
        _require_int("temporal step order_index", self.order_index, minimum=0)
        _require_str_tuple("temporal step candidate_ids", self.candidate_ids)
        _require_str_tuple("temporal step evidence_ids", self.evidence_ids)
        if self.frame is not None:
            self.frame.validate()
        _require_score("temporal step score", self.score)

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> TemporalStepV1:
        data = _require_mapping("temporal step", record, _TEMPORAL_STEP_FIELDS)
        raw_frame = data["frame"]
        step = cls(
            clue_id=data["clue_id"],
            order_index=data["order_index"],
            candidate_ids=tuple(data["candidate_ids"]),
            evidence_ids=tuple(data["evidence_ids"]),
            frame=None if raw_frame is None else OfficialFrameRefV1.from_record(raw_frame),
            score=data["score"],
        )
        step.validate()
        return step


_TEMPORAL_HYPOTHESIS_FIELDS = frozenset(
    {"hypothesis_id", "video_id", "steps", "missing_clue_ids", "score", "extensions"}
)


@dataclass(frozen=True)
class TemporalHypothesisV1:
    """One ordered clue arrangement within a single video.

    Ordering is expressed by ``order_index`` alone.  Phase 2B.5 does not choose
    a temporal algorithm; ``score`` and ``extensions`` are opaque to this lock.
    """

    hypothesis_id: str
    video_id: str
    steps: tuple[TemporalStepV1, ...]
    missing_clue_ids: tuple[str, ...]
    score: float
    extensions: Mapping[str, Any]

    def to_record(self) -> dict[str, Any]:
        return {
            "hypothesis_id": self.hypothesis_id,
            "video_id": self.video_id,
            "steps": [step.to_record() for step in self.steps],
            "missing_clue_ids": list(self.missing_clue_ids),
            "score": self.score,
            "extensions": dict(self.extensions),
        }

    def validate(self) -> None:
        _require_text("hypothesis_id", self.hypothesis_id)
        _require_text("hypothesis video_id", self.video_id)
        indices: list[int] = []
        for step in self.steps:
            step.validate()
            indices.append(step.order_index)
        if len(set(indices)) != len(indices):
            raise InterfaceLockError("temporal hypothesis has duplicate order_index values")
        if indices and sorted(indices) != list(range(len(indices))):
            raise InterfaceLockError("temporal hypothesis order_index must be dense from zero")
        _require_str_tuple("hypothesis missing_clue_ids", self.missing_clue_ids)
        _require_score("hypothesis score", self.score)
        _require_extensions("hypothesis extensions", self.extensions)

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> TemporalHypothesisV1:
        data = _require_mapping("temporal hypothesis", record, _TEMPORAL_HYPOTHESIS_FIELDS)
        hypothesis = cls(
            hypothesis_id=data["hypothesis_id"],
            video_id=data["video_id"],
            steps=tuple(TemporalStepV1.from_record(item) for item in data["steps"]),
            missing_clue_ids=tuple(data["missing_clue_ids"]),
            score=data["score"],
            extensions=_require_extensions("hypothesis extensions", data["extensions"]),
        )
        hypothesis.validate()
        return hypothesis


_TEMPORAL_BUNDLE_FIELDS = frozenset(
    {
        "schema_version",
        "interface_version",
        "query",
        "status",
        "stop_reasons",
        "hypotheses",
        "bounds",
        "provenance",
        "source_bundle_digest",
        "extensions",
    }
)


@dataclass(frozen=True)
class TemporalBundleV1:
    """Phase 4 output consumed by Phase 5."""

    schema_version: int
    interface_version: str
    query: QueryIdentityV1
    status: str
    stop_reasons: tuple[str, ...]
    hypotheses: tuple[TemporalHypothesisV1, ...]
    bounds: ResourceBoundsV1
    provenance: ProvenanceV1
    source_bundle_digest: str
    extensions: Mapping[str, Any]

    def to_record(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "interface_version": self.interface_version,
            "query": self.query.to_record(),
            "status": self.status,
            "stop_reasons": list(self.stop_reasons),
            "hypotheses": [item.to_record() for item in self.hypotheses],
            "bounds": self.bounds.to_record(),
            "provenance": self.provenance.to_record(),
            "source_bundle_digest": self.source_bundle_digest,
            "extensions": dict(self.extensions),
        }

    def canonical_bytes(self) -> bytes:
        return canonical_json_bytes(self.to_record())

    def validate(self) -> None:
        _require_schema_version("temporal bundle", self.schema_version)
        if self.interface_version != INTERFACE_VERSION:
            raise InterfaceLockError("temporal bundle carries a foreign interface_version")
        self.query.validate()
        _require_member("temporal status", self.status, INTERFACE_STATUSES)
        _require_str_tuple("temporal stop_reasons", self.stop_reasons)
        self.bounds.validate()
        self.provenance.validate()
        _require_sha256("temporal source_bundle_digest", self.source_bundle_digest)
        _require_extensions("temporal extensions", self.extensions)
        seen: set[str] = set()
        for hypothesis in self.hypotheses:
            hypothesis.validate()
            if hypothesis.hypothesis_id in seen:
                raise InterfaceLockError(f"duplicate hypothesis_id {hypothesis.hypothesis_id!r}")
            seen.add(hypothesis.hypothesis_id)
        if len(self.hypotheses) > self.bounds.max_hypotheses:
            raise InterfaceLockError("temporal bundle exceeds its declared hypothesis bound")

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> TemporalBundleV1:
        data = _require_mapping("temporal bundle", record, _TEMPORAL_BUNDLE_FIELDS)
        _require_schema_version("temporal bundle", data["schema_version"])
        bundle = cls(
            schema_version=data["schema_version"],
            interface_version=data["interface_version"],
            query=QueryIdentityV1.from_record(data["query"]),
            status=data["status"],
            stop_reasons=tuple(data["stop_reasons"]),
            hypotheses=tuple(TemporalHypothesisV1.from_record(item) for item in data["hypotheses"]),
            bounds=ResourceBoundsV1.from_record(data["bounds"]),
            provenance=ProvenanceV1.from_record(data["provenance"]),
            source_bundle_digest=data["source_bundle_digest"],
            extensions=_require_extensions("temporal extensions", data["extensions"]),
        )
        bundle.validate()
        return bundle


# ---------------------------------------------------------------------------
# I09 — Phase 5 localization output
# ---------------------------------------------------------------------------

_LOCALIZATION_FIELDS = frozenset(
    {
        "localization_id",
        "video_id",
        "clue_id",
        "frame",
        "evidence_ids",
        "score",
        "order_index",
        "extensions",
    }
)


@dataclass(frozen=True)
class LocalizationRecordV1:
    """One exact official frame proposed for one clue in one video."""

    localization_id: str
    video_id: str
    clue_id: str
    frame: OfficialFrameRefV1
    evidence_ids: tuple[str, ...]
    score: float
    order_index: int | None
    extensions: Mapping[str, Any]

    def to_record(self) -> dict[str, Any]:
        return {
            "localization_id": self.localization_id,
            "video_id": self.video_id,
            "clue_id": self.clue_id,
            "frame": self.frame.to_record(),
            "evidence_ids": list(self.evidence_ids),
            "score": self.score,
            "order_index": self.order_index,
            "extensions": dict(self.extensions),
        }

    def validate(self) -> None:
        _require_text("localization_id", self.localization_id)
        _require_text("localization video_id", self.video_id)
        _require_text("localization clue_id", self.clue_id)
        if not isinstance(self.frame, OfficialFrameRefV1):
            raise InterfaceLockError("localization frame must be an OfficialFrameRefV1")
        self.frame.validate()
        if self.frame.video_id != self.video_id:
            raise InterfaceLockError("localization frame belongs to a different video")
        ids = _require_str_tuple("localization evidence_ids", self.evidence_ids)
        if not ids:
            raise InterfaceLockError("localization must cite at least one evidence record")
        _require_score("localization score", self.score)
        _require_optional_int("localization order_index", self.order_index, minimum=0)
        _require_extensions("localization extensions", self.extensions)

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> LocalizationRecordV1:
        data = _require_mapping("localization", record, _LOCALIZATION_FIELDS)
        localization = cls(
            localization_id=data["localization_id"],
            video_id=data["video_id"],
            clue_id=data["clue_id"],
            frame=OfficialFrameRefV1.from_record(data["frame"]),
            evidence_ids=tuple(data["evidence_ids"]),
            score=data["score"],
            order_index=data["order_index"],
            extensions=_require_extensions("localization extensions", data["extensions"]),
        )
        localization.validate()
        return localization


_LOCALIZATION_BUNDLE_FIELDS = frozenset(
    {
        "schema_version",
        "interface_version",
        "query",
        "status",
        "stop_reasons",
        "localizations",
        "bounds",
        "provenance",
        "source_bundle_digest",
        "extensions",
    }
)


@dataclass(frozen=True)
class LocalizationBundleV1:
    """Phase 5 output consumed by Phase 6 and by specialized verifiers."""

    schema_version: int
    interface_version: str
    query: QueryIdentityV1
    status: str
    stop_reasons: tuple[str, ...]
    localizations: tuple[LocalizationRecordV1, ...]
    bounds: ResourceBoundsV1
    provenance: ProvenanceV1
    source_bundle_digest: str
    extensions: Mapping[str, Any]

    def to_record(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "interface_version": self.interface_version,
            "query": self.query.to_record(),
            "status": self.status,
            "stop_reasons": list(self.stop_reasons),
            "localizations": [item.to_record() for item in self.localizations],
            "bounds": self.bounds.to_record(),
            "provenance": self.provenance.to_record(),
            "source_bundle_digest": self.source_bundle_digest,
            "extensions": dict(self.extensions),
        }

    def canonical_bytes(self) -> bytes:
        return canonical_json_bytes(self.to_record())

    def validate(self) -> None:
        _require_schema_version("localization bundle", self.schema_version)
        if self.interface_version != INTERFACE_VERSION:
            raise InterfaceLockError("localization bundle carries a foreign interface_version")
        self.query.validate()
        _require_member("localization status", self.status, INTERFACE_STATUSES)
        _require_str_tuple("localization stop_reasons", self.stop_reasons)
        self.bounds.validate()
        self.provenance.validate()
        _require_sha256("localization source_bundle_digest", self.source_bundle_digest)
        _require_extensions("localization bundle extensions", self.extensions)
        seen: set[str] = set()
        for item in self.localizations:
            item.validate()
            if item.localization_id in seen:
                raise InterfaceLockError(f"duplicate localization_id {item.localization_id!r}")
            seen.add(item.localization_id)

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> LocalizationBundleV1:
        data = _require_mapping("localization bundle", record, _LOCALIZATION_BUNDLE_FIELDS)
        _require_schema_version("localization bundle", data["schema_version"])
        bundle = cls(
            schema_version=data["schema_version"],
            interface_version=data["interface_version"],
            query=QueryIdentityV1.from_record(data["query"]),
            status=data["status"],
            stop_reasons=tuple(data["stop_reasons"]),
            localizations=tuple(
                LocalizationRecordV1.from_record(item) for item in data["localizations"]
            ),
            bounds=ResourceBoundsV1.from_record(data["bounds"]),
            provenance=ProvenanceV1.from_record(data["provenance"]),
            source_bundle_digest=data["source_bundle_digest"],
            extensions=_require_extensions("localization bundle extensions", data["extensions"]),
        )
        bundle.validate()
        return bundle


# ---------------------------------------------------------------------------
# I10 / I11 — common verifier request and result
# ---------------------------------------------------------------------------

_VERIFIER_REQUEST_FIELDS = frozenset(
    {
        "schema_version",
        "interface_version",
        "request_id",
        "verifier_type",
        "query",
        "clues",
        "video_id",
        "frames",
        "evidence",
        "bounds",
        "provenance",
        "source_bundle_digest",
        "payload",
    }
)


@dataclass(frozen=True)
class VerifierRequestV1:
    """The single input shape every specialized verifier receives.

    Count, relation, negation, comparison, symbolic-sequence, TRAKE and QA all
    consume this.  Task-specific inputs go in ``payload``; nothing task-specific
    is added to the core fields, so a new verifier never forces a breaking
    change on the others.
    """

    schema_version: int
    interface_version: str
    request_id: str
    verifier_type: str
    query: QueryIdentityV1
    clues: tuple[ClueIdentityV1, ...]
    video_id: str
    frames: tuple[OfficialFrameRefV1, ...]
    evidence: tuple[EvidenceRecordV1, ...]
    bounds: ResourceBoundsV1
    provenance: ProvenanceV1
    source_bundle_digest: str
    payload: Mapping[str, Any]

    def to_record(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "interface_version": self.interface_version,
            "request_id": self.request_id,
            "verifier_type": self.verifier_type,
            "query": self.query.to_record(),
            "clues": [clue.to_record() for clue in self.clues],
            "video_id": self.video_id,
            "frames": [frame.to_record() for frame in self.frames],
            "evidence": [item.to_record() for item in self.evidence],
            "bounds": self.bounds.to_record(),
            "provenance": self.provenance.to_record(),
            "source_bundle_digest": self.source_bundle_digest,
            "payload": dict(self.payload),
        }

    def canonical_bytes(self) -> bytes:
        return canonical_json_bytes(self.to_record())

    def validate(self) -> None:
        _require_schema_version("verifier request", self.schema_version)
        if self.interface_version != INTERFACE_VERSION:
            raise InterfaceLockError("verifier request carries a foreign interface_version")
        _require_text("verifier request_id", self.request_id)
        _require_member("verifier_type", self.verifier_type, VERIFIER_TYPES)
        self.query.validate()
        _require_text("verifier request video_id", self.video_id)
        if not self.clues:
            raise InterfaceLockError("verifier request must name at least one clue")
        clue_ids = set()
        for clue in self.clues:
            clue.validate()
            clue_ids.add(clue.clue_id)
        for frame in self.frames:
            frame.validate()
            if frame.video_id != self.video_id:
                raise InterfaceLockError("verifier request frame belongs to a different video")
        for item in self.evidence:
            item.validate()
            if item.query_id != self.query.query_id:
                raise InterfaceLockError("verifier request evidence is bound to another query")
            if item.clue_id not in clue_ids:
                raise InterfaceLockError("verifier request evidence cites an unnamed clue")
            if item.frame.video_id != self.video_id:
                raise InterfaceLockError("verifier request evidence is from another video")
        self.bounds.validate()
        self.provenance.validate()
        _require_sha256("verifier request source_bundle_digest", self.source_bundle_digest)
        _require_extensions("verifier request payload", self.payload)
        if len(self.frames) > self.bounds.max_unique_candidates:
            raise InterfaceLockError("verifier request exceeds its declared frame bound")
        if len(self.evidence) > self.bounds.max_evidence_records:
            raise InterfaceLockError("verifier request exceeds its declared evidence bound")

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> VerifierRequestV1:
        data = _require_mapping("verifier request", record, _VERIFIER_REQUEST_FIELDS)
        _require_schema_version("verifier request", data["schema_version"])
        request = cls(
            schema_version=data["schema_version"],
            interface_version=data["interface_version"],
            request_id=data["request_id"],
            verifier_type=data["verifier_type"],
            query=QueryIdentityV1.from_record(data["query"]),
            clues=tuple(ClueIdentityV1.from_record(item) for item in data["clues"]),
            video_id=data["video_id"],
            frames=tuple(OfficialFrameRefV1.from_record(item) for item in data["frames"]),
            evidence=tuple(EvidenceRecordV1.from_record(item) for item in data["evidence"]),
            bounds=ResourceBoundsV1.from_record(data["bounds"]),
            provenance=ProvenanceV1.from_record(data["provenance"]),
            source_bundle_digest=data["source_bundle_digest"],
            payload=_require_extensions("verifier request payload", data["payload"]),
        )
        request.validate()
        return request


_VERIFIER_RESULT_FIELDS = frozenset(
    {
        "schema_version",
        "interface_version",
        "request_id",
        "verifier_type",
        "verifier_version",
        "query",
        "video_id",
        "clue_ids",
        "verdict",
        "status",
        "reason_code",
        "confidence",
        "supporting_evidence_ids",
        "contradicting_evidence_ids",
        "frames",
        "payload",
    }
)


@dataclass(frozen=True)
class VerifierResultV1:
    """The single output shape every specialized verifier returns.

    ``verdict``, ``reason_code`` and ``confidence`` are machine-readable so
    later fusion never has to parse human prose.  ``contradicting_evidence_ids``
    is retained deliberately: accuracy-first keeps contradictions rather than
    discarding them.
    """

    schema_version: int
    interface_version: str
    request_id: str
    verifier_type: str
    verifier_version: str
    query: QueryIdentityV1
    video_id: str
    clue_ids: tuple[str, ...]
    verdict: str
    status: str
    reason_code: str
    confidence: float
    supporting_evidence_ids: tuple[str, ...]
    contradicting_evidence_ids: tuple[str, ...]
    frames: tuple[OfficialFrameRefV1, ...]
    payload: Mapping[str, Any]

    def to_record(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "interface_version": self.interface_version,
            "request_id": self.request_id,
            "verifier_type": self.verifier_type,
            "verifier_version": self.verifier_version,
            "query": self.query.to_record(),
            "video_id": self.video_id,
            "clue_ids": list(self.clue_ids),
            "verdict": self.verdict,
            "status": self.status,
            "reason_code": self.reason_code,
            "confidence": self.confidence,
            "supporting_evidence_ids": list(self.supporting_evidence_ids),
            "contradicting_evidence_ids": list(self.contradicting_evidence_ids),
            "frames": [frame.to_record() for frame in self.frames],
            "payload": dict(self.payload),
        }

    def canonical_bytes(self) -> bytes:
        return canonical_json_bytes(self.to_record())

    def validate(self) -> None:
        _require_schema_version("verifier result", self.schema_version)
        if self.interface_version != INTERFACE_VERSION:
            raise InterfaceLockError("verifier result carries a foreign interface_version")
        _require_text("verifier result request_id", self.request_id)
        _require_member("verifier result verifier_type", self.verifier_type, VERIFIER_TYPES)
        _require_text("verifier_version", self.verifier_version)
        self.query.validate()
        _require_text("verifier result video_id", self.video_id)
        clue_ids = _require_str_tuple("verifier result clue_ids", self.clue_ids)
        if not clue_ids:
            raise InterfaceLockError("verifier result must name at least one clue")
        _require_member("verifier verdict", self.verdict, VERDICTS)
        _require_member("verifier result status", self.status, INTERFACE_STATUSES)
        _require_text("verifier reason_code", self.reason_code)
        confidence = _require_score("verifier confidence", self.confidence)
        if not 0.0 <= confidence <= 1.0:
            raise InterfaceLockError("verifier confidence must lie in [0, 1]")
        supporting = _require_str_tuple(
            "verifier supporting_evidence_ids", self.supporting_evidence_ids
        )
        contradicting = _require_str_tuple(
            "verifier contradicting_evidence_ids", self.contradicting_evidence_ids
        )
        overlap = set(supporting) & set(contradicting)
        if overlap:
            raise InterfaceLockError(
                f"evidence cannot both support and contradict: {sorted(overlap)}"
            )
        for frame in self.frames:
            frame.validate()
            if frame.video_id != self.video_id:
                raise InterfaceLockError("verifier result frame belongs to a different video")
        _require_extensions("verifier result payload", self.payload)
        if self.verdict == VERDICT_SUPPORTED and not supporting:
            raise InterfaceLockError("a supported verdict must cite supporting evidence")
        if self.verdict == VERDICT_UNAVAILABLE and self.status == STATUS_COMPLETE:
            raise InterfaceLockError(
                "an unavailable verdict must not be reported as a complete status"
            )

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> VerifierResultV1:
        data = _require_mapping("verifier result", record, _VERIFIER_RESULT_FIELDS)
        _require_schema_version("verifier result", data["schema_version"])
        result = cls(
            schema_version=data["schema_version"],
            interface_version=data["interface_version"],
            request_id=data["request_id"],
            verifier_type=data["verifier_type"],
            verifier_version=data["verifier_version"],
            query=QueryIdentityV1.from_record(data["query"]),
            video_id=data["video_id"],
            clue_ids=tuple(data["clue_ids"]),
            verdict=data["verdict"],
            status=data["status"],
            reason_code=data["reason_code"],
            confidence=data["confidence"],
            supporting_evidence_ids=tuple(data["supporting_evidence_ids"]),
            contradicting_evidence_ids=tuple(data["contradicting_evidence_ids"]),
            frames=tuple(OfficialFrameRefV1.from_record(item) for item in data["frames"]),
            payload=_require_extensions("verifier result payload", data["payload"]),
        )
        result.validate()
        return result


__all__ = [
    "CAPABILITIES",
    "CAPABILITY_ORDER",
    "CHANNELS",
    "CHANNEL_ORDER",
    "DOWNSTREAM_PERMITTED_STATUSES",
    "INTERFACE_SCHEMA_VERSION",
    "INTERFACE_STATUSES",
    "INTERFACE_STATUS_ORDER",
    "INTERFACE_VERSION",
    "RAW_AUTHORITATIVE_STATUSES",
    "RESERVED_EXTENSION_KEYS",
    "STATUS_AUTHORITY_FAILURE",
    "STATUS_COMPLETE",
    "STATUS_PARTIAL",
    "STATUS_RAW_ONLY",
    "STATUS_REFUSED",
    "VERDICTS",
    "VERDICT_ABSTAIN",
    "VERDICT_CONTRADICTED",
    "VERDICT_ORDER",
    "VERDICT_SUPPORTED",
    "VERDICT_UNAVAILABLE",
    "VERIFIER_TYPES",
    "VERIFIER_TYPE_ORDER",
    "AggregationBundleV1",
    "CandidateRecordV1",
    "ClueContributionV1",
    "ClueIdentityV1",
    "EvidenceRecordV1",
    "InterfaceLockError",
    "LocalizationBundleV1",
    "LocalizationRecordV1",
    "OfficialFrameRefV1",
    "ProvenanceV1",
    "QueryIdentityV1",
    "ResourceBoundsV1",
    "RetrievalBundleV1",
    "TemporalBundleV1",
    "TemporalHypothesisV1",
    "TemporalStepV1",
    "VerifierRequestV1",
    "VerifierResultV1",
    "VideoAggregateV1",
    "build_retrieval_bundle_v1",
    "validate_retrieval_bundle_v1",
]
