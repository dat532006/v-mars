"""Pydantic models for the AIC operator API (``/api/aic/*``).

Deliberately separate from ``backend/api/models.py``: that module describes the
generic W1–W4 interactive stack (one selected answer per query, SQLite frame
ids, hybrid channel filters). The AIC prequal path is a different shape — a
ranked list of 100 ``(video_id, frame_id)`` slots per query, fused from named
arms — and merging the two schemas would recreate exactly the ``generic_csv``
vs ``aic_ranked_csv`` naming trap that ``backend/aic/submission.py`` warns about.
"""

from __future__ import annotations

import hashlib
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from backend.aic.ocr_provenance import (
    canonical_ocr_evidence,
    canonical_ocr_provenance,
    ocr_provenance_digest,
)
from backend.aic.submission import SAFE_QUERY_ID_RE

QueryType = Literal["kis", "qa", "trake"]
ChunkingMode = Literal["off", "mean", "max"]
ChunkingProfile = Literal["baseline", "all_mean", "max_max_mean", "mean_off_mean"]

#: Ceiling on a TRAKE query's event count. ``depth_plan`` degenerates to depth 1
#: per event past ~6 moments (2^7 > 100 tuples), so a larger N is a typo.
MAX_TRAKE_EVENTS = 12

#: Bounds on the free-text and list fields (R11). Not a security boundary — the
#: API binds to localhost and the operator owns the machine — but a cost one: a
#: measured 5,000-entry ``arms`` list ran 5,000 arms in one request, which on the
#: real corpus is ~50 minutes holding the only worker while the UI hangs. The
#: longest BTC query is a few hundred characters, so 4,000 is generous.
MAX_QUERY_CHARS = 4000
MAX_QUERY_ID_CHARS = 64
MAX_ARMS = 16
#: Rules 2.2 ceiling, enforced again in ``backend/aic/submission``.
MAX_SLOTS = 100
#: One pack cannot sanely exceed a few manifests' worth of queries.
MAX_QUERIES_PER_EXPORT = 500


class AicSemanticSource(BaseModel):
    """Exact decoded text used only by the Search V2 semantic pipeline.

    ``query_vi`` remains the display/retrieval field.  This separate envelope
    prevents benchmark whitespace policy from silently changing semantic-plan
    identity while binding the canonical text to the request's query id.
    """

    model_config = ConfigDict(extra="forbid")

    query_id: str = Field(..., min_length=1, max_length=MAX_QUERY_ID_CHARS)
    text: str = Field(..., min_length=1, max_length=MAX_QUERY_CHARS)
    text_sha256: str = Field(..., pattern=r"^[0-9a-f]{64}$")

    @model_validator(mode="after")
    def _hash_matches_exact_utf8_text(self) -> AicSemanticSource:
        actual = hashlib.sha256(self.text.encode("utf-8")).hexdigest()
        if actual != self.text_sha256:
            raise ValueError("semantic_source.text_sha256 does not match exact UTF-8 text")
        return self


class AicSearchRequest(BaseModel):
    """POST /api/aic/search."""

    query_vi: str = Field("", max_length=MAX_QUERY_CHARS)
    #: Operator-typed English. When present the NMT is **never** loaded for this
    #: request — the cheapest fix for the 11.5 s/query translation bottleneck
    #: (Plan32GB §2.4 option 1).
    query_en: str = Field("", max_length=MAX_QUERY_CHARS)
    #: Free-form here on purpose: ``/search`` never turns this into a filename.
    #: The canonical-id rule applies at ``/export``, which does.
    query_id: str = Field("q_ui", max_length=MAX_QUERY_ID_CHARS)
    #: Part of the search identity, not a retrieval knob: the reviewed ranking is
    #: bound to ``(query_id, query_type)`` by ``snapshot_id`` so a Q&A list can
    #: never be exported as KIS (R01).
    query_type: QueryType = "kis"
    arms: list[str] = Field(default_factory=list, max_length=MAX_ARMS)
    k: int = 3
    top: int = 100
    chunking: ChunkingMode | None = None
    #: Experimental per-arm variants. Never changes ``DEFAULT_ARMS``.
    chunking_profile: ChunkingProfile | None = None
    #: Opt-in live translation. Off by default: on this CPU it costs ~11.5 s and
    #: would silently turn a 1 s interactive search into a 13 s one.
    allow_nmt: bool = False
    #: TRAKE only: one description per event moment, in order. TRAKE does not
    #: search for a frame, it searches for a *sequence*, so it takes a different
    #: input from KIS/Q&A and runs the two-stage pipeline in
    #: ``scripts/aic_trake.py`` rather than the three-arm fusion.
    events: list[str] = Field(default_factory=list, max_length=MAX_TRAKE_EVENTS)
    #: Explicit language variants for TRAKE. ``events`` remains the legacy,
    #: language-unspecified path; a workspace/importer should use these fields.
    events_vi: list[str] = Field(default_factory=list, max_length=MAX_TRAKE_EVENTS)
    events_en: list[str] = Field(default_factory=list, max_length=MAX_TRAKE_EVENTS)
    trake_prior_weight: float = Field(0.0, ge=0.0, le=10.0)
    trake_fusion: Literal["additive", "rrf"] = "additive"
    #: Experimental global cap. ``None`` preserves the production baseline;
    #: any value marks a workspace search NON-STANDARD and needs Lane B proof
    #: before promotion.
    max_slots_per_video: int | None = Field(None, ge=1, le=MAX_SLOTS)
    #: Opt-in T3.2 experiment. False preserves the production baseline and
    #: does not even load the OCR artifact. Promotion remains benchmark-gated.
    experimental_ocr: bool = False
    #: Opt-in Search V2 Phase 2B supplemental sidecar. The legacy baseline
    #: remains the response ranking and still executes exactly once.
    experimental_search_v2: bool = False
    #: Optional exact semantic input. This is deliberately independent from
    #: ``query_vi``, which remains the legacy display/retrieval field.
    semantic_source: AicSemanticSource | None = None
    #: TRAKE only: the frame count each answer row must have (from the manifest).
    n_events: int | None = Field(None, ge=1, le=MAX_TRAKE_EVENTS)

    @field_validator("events", "events_vi", "events_en")
    @classmethod
    def _events_are_bounded(cls, value: list[str]) -> list[str]:
        for text in value:
            if len(text) > MAX_QUERY_CHARS:
                raise ValueError(f"an event description is {len(text)} chars, over the ceiling")
        return value

    @field_validator("arms")
    @classmethod
    def _dedupe_arms(cls, value: list[str]) -> list[str]:
        """First occurrence wins. A repeated arm used to be *run* again."""
        seen: dict[str, None] = {}
        for name in value:
            seen.setdefault(name, None)
        return list(seen)

    @model_validator(mode="after")
    def _trake_needs_events(self) -> AicSearchRequest:
        if self.chunking is not None and self.chunking_profile is not None:
            raise ValueError("chunking and chunking_profile are mutually exclusive")
        if self.query_type != "trake":
            if self.events or self.events_vi or self.events_en:
                raise ValueError("event fields are only meaningful for query_type='trake'")
            if self.trake_prior_weight or self.trake_fusion != "additive":
                raise ValueError("TRAKE knobs are only meaningful for query_type='trake'")
            return self
        if self.max_slots_per_video is not None:
            raise ValueError("max_slots_per_video is only meaningful for KIS/Q&A")
        if self.experimental_ocr:
            raise ValueError("experimental_ocr is only meaningful for KIS/Q&A")
        variants = [
            [e for e in values if e.strip()]
            for values in (self.events, self.events_vi, self.events_en)
            if values
        ]
        counts = {len(values) for values in variants}
        if len(counts) > 1:
            raise ValueError("events, events_vi and events_en must have the same length")
        count = next(iter(counts), 0)
        if count < 2:
            raise ValueError("a TRAKE query needs at least 2 event descriptions, in order")
        if count > MAX_TRAKE_EVENTS:
            raise ValueError(f"{count} events exceeds the {MAX_TRAKE_EVENTS}-event ceiling")
        if self.n_events is not None and self.n_events != count:
            raise ValueError(
                f"n_events={self.n_events} but {count} event description(s) were given"
            )
        return self

    @model_validator(mode="after")
    def _experimental_channels_do_not_overlap(self) -> AicSearchRequest:
        if self.experimental_search_v2 and self.experimental_ocr:
            raise ValueError(
                "experimental_search_v2 owns its OCR-B work; do not also enable experimental_ocr"
            )
        if self.semantic_source is not None and self.semantic_source.query_id != self.query_id:
            raise ValueError("semantic_source.query_id must match query_id")
        return self

    @field_validator("k")
    @classmethod
    def _k_in_range(cls, value: int) -> int:
        # Upper bound matches the UI's `max={60}` spinner: RRF with k above the
        # list length is a no-op, and k=1_000_000_000 used to be accepted.
        if not 1 <= value <= 60:
            raise ValueError("k must be between 1 and 60")
        return value

    @field_validator("top")
    @classmethod
    def _top_range(cls, value: int) -> int:
        if not 1 <= value <= 100:
            raise ValueError("top must be between 1 and 100 (official ceiling)")
        return value


class AicArmStatus(BaseModel):
    """What one arm did for this query — including how it failed."""

    name: str
    label: str
    ok: bool
    slots: int = 0
    elapsed_ms: int = 0
    vector_lang: str = ""
    chunking: str = "off"
    error: str = ""
    warnings: list[str] = Field(default_factory=list)


class AicOcrProvenance(BaseModel):
    """Run-level OCR identity for an opt-in T3.2 search."""

    model_config = ConfigDict(extra="forbid")

    ocr_enabled: bool
    ocr_gate_reason: str
    ocr_gate_config: str
    ocr_detector_version: str
    ocr_artifact_sha256: str
    ocr_schema_version: int | None
    ocr_artifact_complete: bool
    ocr_score_config: str

    @model_validator(mode="after")
    def _valid_contract(self) -> AicOcrProvenance:
        canonical_ocr_provenance(self.model_dump())
        return self


class AicOcrEvidenceOccurrence(BaseModel):
    """One source ``(video_id, n)`` contributing to a final candidate."""

    model_config = ConfigDict(extra="forbid")

    source_video_id: str
    source_n: int
    resolved_frame_idx: int
    ocr_rank: int
    ocr_score: float
    ocr_score_contribution: float
    ocr_text: str
    ocr_conf: float | None
    ocr_n_boxes: int
    selected_for_candidate_score: bool


class AicOcrEvidence(BaseModel):
    """Canonical one-to-many OCR evidence frozen with the machine answer."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[2]
    candidate_video_id: str
    candidate_frame_idx: int
    visual_score: float
    ocr_score: float
    ocr_score_contribution: float
    ocr_text: str
    ocr_conf: float | None
    ocr_n_boxes: int
    ocr_provenance_digest: str
    occurrences: list[AicOcrEvidenceOccurrence]

    @model_validator(mode="after")
    def _valid_contract(self) -> AicOcrEvidence:
        canonical_ocr_evidence(self.model_dump())
        return self


class AicResultItem(BaseModel):
    """One fused slot, with the provenance an operator needs to trust it."""

    rank: int
    video_id: str
    #: The slot's frame. For TRAKE this is the tuple's first event moment, kept
    #: so the review panel has something to open; ``frame_ids`` is the answer.
    frame_id: int
    #: Every frame in this slot: one for KIS/Q&A, ``n_events`` for TRAKE.
    frame_ids: list[int] = Field(default_factory=list)
    score: float
    #: Arms that returned this frame, in arm order.
    arms: list[str] = Field(default_factory=list)
    #: 0-based rank the frame held inside each contributing arm.
    arm_ranks: dict[str, int] = Field(default_factory=dict)
    n: int | None = None
    pts_time: float | None = None
    shot_id: int | None = None
    title: str = ""
    youtube_url: str = ""
    thumbnail_url: str = ""
    #: Where this image sits inside BTC's archive — shown to the operator when
    #: the file is not on this machine, so it can be found in the download.
    keyframe_path: str = ""
    #: ``/api/aic/keyframe/...`` when the JPEG is really on disk, else empty.
    #: Empty is the UI's signal to draw a placeholder instead of a broken image.
    keyframe_url: str = ""
    keyframe_available: bool = False
    #: ``aic_center_in_shot``'s proposal for this slot: a frame nearer the middle
    #: of the same shot, so a hit is not thrown out for sitting on a cut. None
    #: when this slot is already central, is outside the centring band, or is a
    #: TRAKE tuple (which centring never touches).
    #:
    #: **Advisory.** It reaches the exported CSV only if a human clicks it. That
    #: is the whole difference from the CLI's rewrite mode, which decides row by
    #: row while ``(video_id, frame_id)`` uniqueness is a property of the whole
    #: query — and put 44 duplicate slots into the Round 1 pack (F3).
    center_suggested_frame_id: int | None = None
    #: Keyframe record of that proposal, so approving it is synchronous and the
    #: row never shows the engine frame's ordinal beside a different frame id.
    center_suggested_n: int | None = None
    center_suggested_pts_time: float | None = None
    center_suggested_keyframe_url: str = ""
    center_suggested_keyframe_path: str = ""
    #: Present only when the opt-in OCR channel contributed this identity.
    ocr_evidence: AicOcrEvidence | None = None


class AicSearchV2Usage(BaseModel):
    """Actual bounded Phase 2B usage; raw baseline is counted separately."""

    model_config = ConfigDict(extra="forbid")

    raw_baseline_invocation_count: int
    supplemental_retrieval_call_count: int
    per_channel_calls: dict[str, int]
    returned_rows: int
    unique_candidates: int
    evidence_records: int
    evidence_bytes: int
    timeouts: int
    unavailable_channels: dict[str, int]


class AicSearchV2Candidate(BaseModel):
    """Representation-only candidate union; no Phase 3 score or rank."""

    model_config = ConfigDict(extra="forbid")

    candidate_id: str
    video_id: str
    frame_idx: int
    evidence_ids: list[str]


class AicSearchV2Evidence(BaseModel):
    """One channel/source occurrence retained by the supplemental sidecar."""

    model_config = ConfigDict(extra="forbid")

    evidence_id: str
    query_id: str
    source_plan_digest: str
    execution_plan_digest: str
    clue_id: str
    clue_excerpt_sha256: str
    capability: Literal["visual", "ocr"]
    channel_id: Literal["arm1", "arm2", "arm3", "ocr_b"]
    video_id: str
    frame_idx: int
    official_n: int | None
    source_video_id: str | None
    source_n: int | None
    rank: int
    score: float
    query_text_sha256: str
    query_en_sha256: str | None
    binding_provenance: str


class AicSearchV2Sidecar(BaseModel):
    """Experimental Phase 2B result that never replaces legacy order."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1]
    runtime_version: Literal["search-v2-phase2b-runtime-v1"]
    status: Literal["complete", "partial", "raw_only", "refused", "authority_failure"]
    source_plan_digest: str
    execution_plan_digest: str
    budget_profile_id: str
    budget_profile_digest: str
    authority_lock_sha: str
    authority_fixture_sha256: str
    authority_manifest_sha256: str
    authority_manifest_digest: str
    authority_freeze_digest: str
    usage: AicSearchV2Usage
    stop_reasons: list[str]
    candidates: list[AicSearchV2Candidate]
    evidence: list[AicSearchV2Evidence]
    production_order_replaced: Literal[False]
    early_modality_intersection_used: Literal[False]
    phase3_fusion_applied: Literal[False]
    asr_runtime_call_count: Literal[0]


class AicSearchV2Phase3Slot(BaseModel):
    """One official frame in the bounded X3 contest output."""

    model_config = ConfigDict(extra="forbid")

    rank: int = Field(..., ge=1, le=MAX_SLOTS)
    video_id: str
    frame_idx: int = Field(..., ge=0)
    score: float
    sources: list[str]


class AicSearchV2Phase3Usage(BaseModel):
    """Observable work and output counts for the Phase 3+ contest cut."""

    model_config = ConfigDict(extra="forbid")

    phase2b_candidate_count: int = Field(..., ge=0)
    phase3_video_count: int = Field(..., ge=0, le=50)
    phase4_hypothesis_count: int = Field(..., ge=0)
    phase5_target_count: int = Field(..., ge=0, le=15)
    rows_scored: int = Field(..., ge=0, le=9480)
    localization_count: int = Field(..., ge=0, le=15)
    verifier_result_count: int = Field(..., ge=0)
    final_slot_count: int = Field(..., ge=0, le=MAX_SLOTS)


class AicSearchV2VerifierWeights(BaseModel):
    """Explicit X2 weights; the contest path uses the all-neutral record."""

    model_config = ConfigDict(extra="forbid")

    supported: float = Field(..., ge=0)
    abstain: float = Field(..., ge=0)
    contradicted: float = Field(..., ge=0)
    unavailable: float = Field(..., ge=0)


class AicSearchV2Phase3(BaseModel):
    """Separate Phase 3+ result; the locked Phase 2B sidecar stays unchanged."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["complete", "partial", "raw_only", "refused", "authority_failure"]
    x3_policy_id: Literal[
        "search-v2-x3-current-a0-v1",
        "search-v2-x3-best-source-prefix-k10-v1",
    ] = "search-v2-x3-current-a0-v1"
    aggregation: dict[str, Any]
    temporal: dict[str, Any]
    refinement: dict[str, Any]
    rematch: dict[str, Any]
    localization: dict[str, Any]
    verifier_results: list[dict[str, Any]]
    verifier_weights: AicSearchV2VerifierWeights
    final_slots: list[AicSearchV2Phase3Slot]
    usage: AicSearchV2Phase3Usage
    stop_reasons: list[str]
    fallback_used: bool
    legacy_baseline_used: bool
    global_retrieval_duplicated: Literal[False]

    @model_validator(mode="after")
    def _final_slots_match_declared_usage(self) -> AicSearchV2Phase3:
        if len(self.final_slots) != self.usage.final_slot_count:
            raise ValueError("Phase 3+ final slot count does not match usage")
        if [item.rank for item in self.final_slots] != list(range(1, len(self.final_slots) + 1)):
            raise ValueError("Phase 3+ final slot ranks must be dense from one")
        identities = {(item.video_id, item.frame_idx) for item in self.final_slots}
        if len(identities) != len(self.final_slots):
            raise ValueError("Phase 3+ final slots contain a duplicate official frame")
        return self


class AicSearchResponse(BaseModel):
    query_id: str
    query_type: QueryType = "kis"
    #: Identity token for this exact run — see ``backend/aic/snapshot.py``. The
    #: UI carries it through review and hands it back at export time, which is
    #: what stops one query's reviewed order becoming another query's answer.
    snapshot_id: str = ""
    query_vi: str
    query_en: str
    translation_source: str
    k: int
    top: int
    #: True when any requested arm did not contribute. A degraded fusion is NOT
    #: the measured 0.5240 configuration and the UI says so in red.
    degraded: bool
    elapsed_ms: int
    arms: list[AicArmStatus] = Field(default_factory=list)
    results: list[AicResultItem] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    #: Present only for an activated OCR gate or its explicit degraded state.
    ocr_provenance: AicOcrProvenance | None = None
    #: Present only when ``experimental_search_v2=true``.
    search_v2: AicSearchV2Sidecar | None = None
    #: Separate bounded Phase 3+ output. The Phase 2B sidecar schema is unchanged.
    search_v2_phase3: AicSearchV2Phase3 | None = None

    @model_validator(mode="after")
    def _ocr_evidence_matches_run(self) -> AicSearchResponse:
        evidence_present = any(item.ocr_evidence is not None for item in self.results)
        if evidence_present and (
            self.ocr_provenance is None
            or not self.ocr_provenance.ocr_enabled
            or not self.ocr_provenance.ocr_artifact_complete
        ):
            raise ValueError("OCR result evidence requires an enabled, complete OCR provenance")
        if evidence_present and self.ocr_provenance is not None:
            expected_digest = ocr_provenance_digest(self.ocr_provenance.model_dump())
            if any(
                item.ocr_evidence is not None
                and item.ocr_evidence.ocr_provenance_digest != expected_digest
                for item in self.results
            ):
                raise ValueError("OCR result evidence does not match run-level provenance")
        return self


class AicWithinVideoRequest(BaseModel):
    """POST /api/aic/search-in-video.

    Query text is resolved from the named workspace/query on the server.  The
    client supplies identity, not an unbound string that could be searched and
    then written into some other query's review ledger.
    """

    workspace_id: str = Field(..., min_length=1, max_length=128)
    query_id: str = Field(..., min_length=1, max_length=MAX_QUERY_ID_CHARS)
    video_id: str = Field(..., min_length=1, max_length=64)
    arm: str = Field("", max_length=64)
    mode: Literal["semantic"] = "semantic"
    chunking: ChunkingMode | None = None
    allow_nmt: bool = False


class AicWithinVideoItem(AicResultItem):
    """One official keyframe from the selected video's complete timeline."""

    official_mapped: Literal[True] = True
    image_identity: str
    provenance: Literal["official_corpus_keyframe"] = "official_corpus_keyframe"


class AicWithinVideoResponse(BaseModel):
    workspace_id: str
    query_id: str
    query_type: QueryType
    video_id: str
    mode: Literal["semantic"] = "semantic"
    query_vi: str
    query_en: str
    vector_text: str
    vector_lang: str
    translation_source: str
    arm: str
    corpus_dir: str
    candidate_count: int
    elapsed_ms: int
    results: list[AicWithinVideoItem] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class AicExportAnswer(BaseModel):
    """One reviewed slot, in the operator's final order.

    ``video_id`` and the frame ids are bounded here because this is the earliest
    gate on the path to a submission byte. Without them a row of ``("", -1)``
    travelled all the way to an ``upload_ready: true`` ZIP (R3-01): the official
    validator's frame check was ``cell.lstrip("-").isdigit()``, which accepts
    ``-1``, and it never looked at the video field at all.
    """

    video_id: str = Field(min_length=1, max_length=MAX_QUERY_ID_CHARS)
    frame_id: int = Field(ge=0)
    #: TRAKE only: the whole event tuple. Empty means ``[frame_id]``.
    frame_ids: list[int] = Field(default_factory=list, max_length=MAX_TRAKE_EVENTS)
    answer_text: str = ""
    #: A4: set by the UI when this row's frame came from a decode the operator
    #: looked at (``framePick.pickFrame``), not just a re-ranked keyframe.
    #:
    #: This is a **request** for decoded provenance, not a grant of it. The
    #: server intersects it with ``provenance.DECODE_LEDGER`` — what this process
    #: actually decoded out of a video file — so a client that sets it on a frame
    #: nobody decoded gets nothing (F-PROV-002).
    picked_frame: bool = False
    #: Which frames of this row were decode-picked, for a TRAKE tuple where only
    #: some moments were. Empty means "all of ``frames``", which is unambiguous
    #: for the single-frame KIS/Q&A row and **refused** for a multi-frame one:
    #: picking event 2 of 4 used to set one boolean covering the whole tuple, and
    #: ``/export`` wrote all four frames into the provenance log, blessing three
    #: frames nobody had looked at (F-PROV-002).
    picked_frame_ids: list[int] = Field(default_factory=list, max_length=MAX_TRAKE_EVENTS)

    @field_validator("video_id")
    @classmethod
    def _video_id_is_real(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("video_id is blank — a row with no video scores 0")
        if value.lower().endswith(".mp4"):
            raise ValueError(f"video_id {value!r} must not carry the .mp4 extension")
        return value

    @field_validator("frame_ids")
    @classmethod
    def _frames_are_non_negative(cls, value: list[int]) -> list[int]:
        negative = [f for f in value if f < 0]
        if negative:
            raise ValueError(f"frame id(s) {negative[:3]} are negative")
        return value

    @model_validator(mode="after")
    def _picked_frames_are_named_and_real(self) -> AicExportAnswer:
        """A pick must name the frame it applies to, and that frame must be here.

        Fail-closed on both halves. A ``picked_frame`` with no ``picked_frame_ids``
        on a tuple is ambiguous, and the old code resolved the ambiguity the
        generous way — every frame in the row. There is no safe default for "which
        of these four moments did you look at", so the request is refused instead
        of guessed.
        """
        stray = [f for f in self.picked_frame_ids if f not in self.frames]
        if stray:
            raise ValueError(
                f"picked_frame_ids {stray[:3]} are not frames of this row "
                f"({self.frames[:5]}) — provenance is per frame, not per row"
            )
        if self.picked_frame and not self.picked_frame_ids and len(self.frames) > 1:
            raise ValueError(
                "picked_frame=true on a multi-frame row must say which frames were "
                "decoded: set picked_frame_ids. One boolean for a whole TRAKE tuple "
                "would grant provenance to events nobody looked at"
            )
        return self

    @property
    def frames(self) -> list[int]:
        return self.frame_ids or [self.frame_id]

    @property
    def claimed_decoded_frames(self) -> list[int]:
        """Frames this row *claims* were decode-picked. Still has to be attested."""
        if self.picked_frame_ids:
            return list(self.picked_frame_ids)
        return list(self.frames) if self.picked_frame else []


class AicExportQuery(BaseModel):
    query_id: str
    type: QueryType = "kis"
    #: The ``snapshot_id`` ``/search`` issued for this ranking. Required, and
    #: checked against ``(query_id, type)`` before a single byte is written: a
    #: ranking reviewed under one query id must not be exportable under another
    #: (R01). A client that has no snapshot has not searched, and a list nobody
    #: searched for has no business becoming a submission.
    snapshot_id: str = Field(max_length=MAX_QUERY_ID_CHARS)
    #: Where the ranking came from. ``"search"`` is the default and the only
    #: value anything sends today: the CLI-pin path that used to put a ranked
    #: CSV's path here was removed on 2026-08-21 with the rest of
    #: ``ranked CSV -> /review/pin -> pinned UI``.
    #:
    #: Kept as optional request fields rather than deleted because they are the
    #: lineage slot, and the workspace flow being built next has something true
    #: to put in it -- the BTC query file a round was imported from, which
    #: ``scripts/aic_import_btc_package.py`` already records under exactly these
    #: two names. Nothing server-side reads them right now; they are declared,
    #: accepted and unused, not silently trusted.
    source: str = Field("search", max_length=512)
    #: sha256 of whatever ``source`` names. Advisory only: no code path has ever
    #: trusted this value, and the server re-hashes the file for itself.
    source_sha256: str = Field("", max_length=64)
    answers: list[AicExportAnswer] = Field(default_factory=list, max_length=MAX_SLOTS)

    @field_validator("query_id")
    @classmethod
    def _canonical_query_id(cls, value: str) -> str:
        """Reject anything that is not a safe filename component (R07).

        Applied at the edge so a malformed id cannot reach the filesystem at
        all: ``"safe/../../pwned"`` used to write a CSV outside the export
        root, and ``"q104 "`` used to produce ``query-q104 -kis.csv``, which
        the old validator regex accepted. Deliberately *not* the narrower
        ``QUERY_ID_RE`` the exporter guesses official filenames with — a 2026
        id carries a phase prefix (``query-p1-5-kis``) that regex cannot parse
        at all, and this is the edge, not the place to decide whether a
        filename can be guessed. That question is still asked, just later: an
        id this check lets through still gets no official CSV unless it is
        either digits-only-parseable or covered by BTC's own shipped filenames
        (see ``backend.aic.submission.SAFE_QUERY_ID_RE``).
        """
        if SAFE_QUERY_ID_RE.match(value) is None:
            raise ValueError(
                f"query_id {value!r} is not a safe query id "
                f"(letters, digits, '-', '_' only, starting with a letter or digit)"
            )
        return value

    @model_validator(mode="after")
    def _answers_match_the_task_type(self) -> AicExportQuery:
        """Per-type invariants, enforced before the route touches the disk.

        Q&A: an empty answer scores 0 even on a perfect frame, so a blank one
        cannot produce a directory or a ZIP at all (NEW-01). The same rule is
        enforced again in ``backend/aic/submission._validate_official`` for the
        CLI path and in ``validate_official_submission`` for a pack that arrives
        from anywhere else.

        TRAKE: every row is one candidate tuple for the same N-moment query, so
        the rows must agree on N. The check against the manifest's ``n_events``
        happens in the route, which is where the manifest is.
        """
        if self.type == "qa":
            blank = [i for i, a in enumerate(self.answers, start=1) if not a.answer_text.strip()]
            if blank:
                raise ValueError(
                    f"{self.query_id}: {len(blank)} Q&A row(s) have an empty answer "
                    f"(first at rank {blank[0]}) — an empty answer scores 0"
                )
        if self.type == "trake":
            widths = {len(a.frames) for a in self.answers}
            if widths and min(widths) < 1:
                raise ValueError(f"{self.query_id}: a TRAKE row has no frames")
            if len(widths) > 1:
                raise ValueError(
                    f"{self.query_id}: TRAKE rows disagree on the event count "
                    f"({sorted(widths)}) — every row answers the same N-moment query"
                )
        return self


class AicExportRequest(BaseModel):
    """POST /api/aic/export — reviewed UI order → official ZIP.

    There is intentionally **no** client-supplied output path: the server mints
    ``runs/ui_export_<UTC timestamp>/`` itself. An operator UI that could name
    its own write target is a path-traversal surface for zero operational gain,
    and a fresh directory per export also satisfies the never-overwrite-evidence
    rule.
    """

    queries: list[AicExportQuery] = Field(max_length=MAX_QUERIES_PER_EXPORT)
    #: Manifest the pack is checked against. To reach ``upload_ready`` it must be
    #: *the* official manifest (``aic_routes.OFFICIAL_MANIFEST``) at the expected
    #: query count; anything else needs ``debug_export`` (R4-01).
    manifest_path: str = Field("data/eval/query_manifest_btc.jsonl", max_length=512)
    #: Hard coverage gate. The official validator only *warns* about a missing
    #: query file, so a subset ZIP passes it with exit 0 — combined with the
    #: 2025 `Force_Last` rule that is a score-destroying trap
    #: (docs/Reports/Round1/_archive/tongketfinaltest.md §11.1). Default on for the UI path.
    require_complete: bool = True
    #: "I know this pack is not being judged against the official manifest."
    #:
    #: R4-01: coverage used to be measured against whatever path was in the box,
    #: so a one-query pack checked against a one-query *debug* manifest came back
    #: ``upload_ready`` — with ``require_complete`` either way, because the gate
    #: only ever asked "is anything missing from **this** manifest". Exporting
    #: against a non-official manifest is a real need (debugging one query), so
    #: it stays possible, but it must be *said out loud* and it can never produce
    #: an upload-ready verdict. Without this flag such an export is refused
    #: outright rather than emitted with a softer verdict, because the artifact
    #: on disk outlives the response that explained it.
    debug_export: bool = False
    #: Explicit non-uploadable operator test package. Allows safe query-id
    #: filenames when a BTC filename authority has not been configured yet.
    test_package: bool = False
    label: str = Field("", max_length=MAX_QUERY_ID_CHARS)
    #: Fail-closed by default.  Only the explicit experimental value can grant
    #: server-attested non-map provenance, and only for KIS/Q&A.
    submission_frame_policy: Literal["SAFE_MAPPED_ONLY", "VALIDATED_INTERMEDIATE_KIS_QA"] = (
        "SAFE_MAPPED_ONLY"
    )

    @field_validator("queries")
    @classmethod
    def _non_empty(cls, value: list[AicExportQuery]) -> list[AicExportQuery]:
        if not value:
            raise ValueError("export needs at least one query")
        return value


class AicExportResponse(BaseModel):
    out_dir: str
    ranked_csv: str
    zip_path: str
    zip_sha256: str
    files: int
    total_rows: int
    manifest_queries: int
    #: sha256 of the manifest bytes the verdict was computed against, "" when
    #: there was none. Lets an acceptance step pin *which* manifest was used
    #: instead of trusting a path string that any box could hold.
    manifest_sha256: str = ""
    #: The manifest was the configured official one **and** held exactly
    #: ``expected_queries`` queries. Required for ``upload_ready`` (R4-01).
    manifest_is_official: bool = False
    #: How many queries the official manifest must contain for this competition.
    expected_queries: int = 0
    #: Echo of the request flag, so the artifact and the response agree about
    #: whether anyone ever intended this pack to be submittable.
    debug_export: bool = False
    missing_queries: list[str] = Field(default_factory=list)
    validator_valid: bool
    validator_errors: list[dict] = Field(default_factory=list)
    validator_warnings: list[str] = Field(default_factory=list)
    #: ``validate_aic_ranked_csv`` over the reviewed rows — the stricter internal
    #: profile. Run alongside the official one so the two can never disagree
    #: about the same pack (the export path used to run only the weaker of them).
    ranked_valid: bool = True
    ranked_errors: list[dict] = Field(default_factory=list)
    #: Every submitted frame is either a BTC keyframe or a frame this server
    #: attested it decoded (F-PROV-001). The other two validators check *shape*;
    #: this one checks what the numbers refer to, which is why a 100-query pack
    #: full of interpolated ``--density`` ids used to come back upload-ready.
    provenance_valid: bool = True
    provenance_errors: list[dict] = Field(default_factory=list)
    #: ``{"mapped": n, "decoded": n, "synthetic": n}`` over every packed frame.
    provenance_counts: dict[str, int] = Field(default_factory=dict)
    #: How many frames carry server-attested decoded provenance in this pack.
    decoded_frames_count: int = 0
    #: Frames the client claimed were decode-picked that this server never
    #: decoded — they get no provenance. Non-empty means a pick did not count.
    decoded_frames_refused: list[list] = Field(default_factory=list)
    #: True only when a manifest was supplied **and** every one of its queries
    #: has a file. "No manifest" is not coverage, it is an unmeasured pack, and
    #: it reads false here for that reason. Note it says nothing about *which*
    #: manifest — that is ``manifest_is_official``, and both are needed.
    coverage_ok: bool
    #: The single field an operator is allowed to act on: true only when the
    #: official validator, the internal ranked validator, the **frame-provenance
    #: gate**, the coverage gate AND the manifest-identity gate all passed, on an
    #: export nobody flagged debug.
    upload_ready: bool


class AicConfigResponse(BaseModel):
    """What ``/export`` currently treats as "official" (R5-02).

    Before this, the frontend's manifest-path border hint was a compiled-in
    constant (``exportGate.ts: OFFICIAL_MANIFEST``) duplicating the server's
    env-driven ``aic_routes.OFFICIAL_MANIFEST`` by hand. Changing
    ``AIC_OFFICIAL_MANIFEST`` — the documented way to point at a different
    manifest on competition day — desynced the two: the UI kept showing the
    old path as "correct" while the server judged against the new one. This
    endpoint is the one source both sides read from.
    """

    official_manifest: str
    expected_queries: int
    #: "" when no content pin is configured (the default) — see
    #: ``backend.aic.official.OfficialConfig.sha256_pin``.
    official_manifest_sha256_pin: str = ""
    #: What this round *permits*, as opposed to what it is measured against.
    #: Currently ``{"mapped_only": bool}``. Published because the alternative is
    #: a constant in a React component: the operator screen used to print
    #: "mapped-only" as a hard-coded string in its header while nothing in the
    #: API carried the flag, so the label and the policy could not disagree
    #: visibly even when they did.
    round_policy: dict = Field(default_factory=dict)
    #: The retrieval baseline this round runs, read off the values retrieval
    #: really uses (``service.DEFAULT_ARMS`` and the request defaults). Lets the
    #: UI show a locked profile instead of free-text arm/k/top boxes, without
    #: restating the numbers anywhere they can drift.
    retrieval_profile: dict = Field(default_factory=dict)
