"""Bounded Phase 5 localization and contest-cut final selection for Search V2.

This module consumes only locked cross-phase records.  It never re-runs global
retrieval, translates clue text, invents frame identity, or samples rows inside
an admitted video.  The expensive operation remains the existing
``AicSearchService.search_within_video`` call over that video's complete mapped
row set; the contest bound is enforced by admitting at most five videos and
three clues per video.
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from backend.aic.frame_identity import AuthoritativeFrameResolver, FrameIdentityError
from backend.aic.fusion import (
    DEFAULT_RRF_K,
    DEFAULT_TOP,
    FusedItem,
    diversify_by_shot,
    rrf_detailed,
)
from backend.aic.scoring import RANK_THRESHOLDS
from backend.aic.search_v2.aggregation import aggregate_retrieval_bundle
from backend.aic.search_v2.interfaces import (
    DOWNSTREAM_PERMITTED_STATUSES,
    INTERFACE_SCHEMA_VERSION,
    RAW_AUTHORITATIVE_STATUSES,
    CandidateRecordV1,
    ClueIdentityV1,
    EvidenceRecordV1,
    LocalizationBundleV1,
    LocalizationRecordV1,
    OfficialFrameRefV1,
    ProvenanceV1,
    ResourceBoundsV1,
    RetrievalBundleV1,
    TemporalBundleV1,
    VerifierResultV1,
)
from backend.aic.search_v2.query_plan import canonical_payload_sha256
from backend.aic.search_v2.temporal import (
    PHASE4_CONFIG_VERSION,
    PHASE4_SELECTED_BEAM_WIDTH,
    PHASE4_SELECTED_MAX_FRAMES_PER_STEP,
    PHASE4_SELECTED_ORDER_WEIGHT,
    build_temporal_bundle,
)
from backend.aic.search_v2.x3_policy import (
    X3_A0_POLICY_ID,
    X3_A2_BEST_SOURCE_PREFIX_K,
    X3_A2_POLICY_ID,
    X3_PRODUCTION_POLICY_ID,
    X3_SUPPORTED_POLICY_IDS,
)

PHASE5_CONTEST_MAX_REFINEMENT_VIDEOS = 5
PHASE5_CONTEST_MAX_FRAMES_PER_CLUE = 1
PHASE5_CONTEST_MAX_CLUES_PER_VIDEO = 3
PHASE5_MAX_ROWS_SCORED = 9480
PHASE5_PRODUCER = "search-v2-phase5-localization"
PHASE5_VERSION = "phase5-localization-v1"

STOP_CLUE_AUTHORITY_UNAVAILABLE = "PHASE5_CLUE_AUTHORITY_UNAVAILABLE"
STOP_VIDEO_NOT_IN_CORPUS = "PHASE5_VIDEO_NOT_IN_CORPUS"
STOP_ROW_BUDGET_EXHAUSTED = "PHASE5_ROW_BUDGET_EXHAUSTED"
STOP_WITHIN_VIDEO_UNAVAILABLE = "PHASE5_WITHIN_VIDEO_UNAVAILABLE"
STOP_NO_LOCALIZATIONS = "PHASE5_NO_LOCALIZATIONS"
STOP_LOCALIZATION_BOUND_TRUNCATED = "PHASE5_LOCALIZATION_BOUND_TRUNCATED"
STOP_REMATCH_UNAVAILABLE = "PHASE5_REMATCH_UNAVAILABLE"
STOP_X3_FALLBACK = "SEARCH_V2_X3_FALLBACK_TO_LEGACY"
STOP_X3_INSUFFICIENT_BASELINE = "SEARCH_V2_X3_INSUFFICIENT_LEGACY_BASELINE"


class LocalizationError(ValueError):
    """Phase 5 cannot safely localize the supplied locked records."""


class Phase5BudgetError(LocalizationError):
    """Observed within-video work exceeded the locked Phase 2A row budget."""


def _append_reason(reasons: list[str], reason: str) -> None:
    if reason not in reasons:
        reasons.append(reason)


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _temporal_digest(bundle: TemporalBundleV1) -> str:
    return hashlib.sha256(bundle.canonical_bytes()).hexdigest()


@dataclass(frozen=True)
class RefinementTarget:
    """One exact, authority-bound clue to search inside one admitted video."""

    video_id: str
    clue_id: str
    clue_excerpt_sha256: str
    query_vi: str
    query_en: str
    query_en_sha256: str
    binding_provenance: str


@dataclass(frozen=True)
class TargetSelection:
    targets: tuple[RefinementTarget, ...]
    stop_reasons: tuple[str, ...]
    admitted_video_ids: tuple[str, ...]


@dataclass(frozen=True)
class RetainedFrame:
    target: RefinementTarget
    candidate: Any
    rank_within_video: int
    arm: str


@dataclass(frozen=True)
class WithinVideoRun:
    target: RefinementTarget
    frames: tuple[RetainedFrame, ...]
    observed_candidates: tuple[Any, ...]
    rows_scored: int
    arm: str
    truncated: bool


@dataclass(frozen=True)
class RefinementRuns:
    runs: tuple[WithinVideoRun, ...]
    rows_scored: int
    stop_reasons: tuple[str, ...]
    embedding_cache_diagnostics: Mapping[str, Any]


@dataclass(frozen=True)
class RematchOutcome:
    bundle: TemporalBundleV1
    used_original_temporal: bool
    stop_reasons: tuple[str, ...]


@dataclass(frozen=True)
class VerifierWeights:
    supported: float = 1.0
    abstain: float = 1.0
    contradicted: float = 1.0
    unavailable: float = 1.0

    def validate(self) -> None:
        for name in ("supported", "abstain", "contradicted", "unavailable"):
            value = getattr(self, name)
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(float(value))
                or float(value) < 0.0
            ):
                raise LocalizationError(f"verifier weight {name} must be finite and non-negative")

    def to_record(self) -> dict[str, float]:
        self.validate()
        return {
            "supported": float(self.supported),
            "abstain": float(self.abstain),
            "contradicted": float(self.contradicted),
            "unavailable": float(self.unavailable),
        }

    def for_verdict(self, verdict: str) -> float:
        self.validate()
        try:
            return float(getattr(self, verdict))
        except AttributeError as exc:
            raise LocalizationError(f"unsupported verifier verdict {verdict!r}") from exc


CONTEST_NEUTRAL_VERIFIER_WEIGHTS = VerifierWeights()


@dataclass(frozen=True)
class FinalSlotSelection:
    slots: tuple[FusedItem, ...]
    fallback_used: bool
    baseline_used: bool
    stop_reasons: tuple[str, ...]
    policy_id: str = X3_A0_POLICY_ID


@dataclass(frozen=True)
class Phase3PlusContestOutcome:
    source_candidate_count: int
    aggregation: Any
    temporal: TemporalBundleV1
    target_selection: TargetSelection
    refinement_runs: RefinementRuns
    refinement: RetrievalBundleV1
    rematch: TemporalBundleV1
    localization: LocalizationBundleV1
    adjusted_localization: LocalizationBundleV1
    final_selection: FinalSlotSelection


def select_refinement_targets(
    temporal: TemporalBundleV1,
    *,
    source_clues: Sequence[ClueIdentityV1],
    clue_text_by_id: Mapping[str, str],
    resolver: Any,
    max_videos: int = PHASE5_CONTEST_MAX_REFINEMENT_VIDEOS,
    max_clues_per_video: int = PHASE5_CONTEST_MAX_CLUES_PER_VIDEO,
) -> TargetSelection:
    """Select distinct videos by hypothesis rank and resolve exact clue authority.

    Phase 4 emits steps only for ordered clues.  Source clues not represented by
    a step or ``missing_clue_ids`` are appended in their original source order;
    this keeps unordered/context clues from disappearing at the current
    executable boundary while preserving the required step-then-missing order.
    """

    temporal.validate()
    if max_videos < 0 or max_clues_per_video < 0:
        raise LocalizationError("Phase 5 target bounds must be non-negative")
    clue_by_id = {clue.clue_id: clue for clue in source_clues}
    if len(clue_by_id) != len(source_clues):
        raise LocalizationError("source clues contain duplicate clue_id values")

    admitted: list[str] = []
    first_hypothesis_by_video: dict[str, Any] = {}
    for hypothesis in temporal.hypotheses:
        if hypothesis.video_id in first_hypothesis_by_video:
            continue
        if len(admitted) >= max_videos:
            break
        admitted.append(hypothesis.video_id)
        first_hypothesis_by_video[hypothesis.video_id] = hypothesis

    targets: list[RefinementTarget] = []
    reasons = list(temporal.stop_reasons)
    seen: set[tuple[str, str]] = set()
    for video_id in admitted:
        hypothesis = first_hypothesis_by_video[video_id]
        clue_ids: list[str] = []
        for clue_id in (
            *(step.clue_id for step in hypothesis.steps),
            *hypothesis.missing_clue_ids,
            *(clue.clue_id for clue in source_clues),
        ):
            if clue_id not in clue_ids:
                clue_ids.append(clue_id)
        for clue_id in clue_ids[:max_clues_per_video]:
            key = (video_id, clue_id)
            if key in seen:
                continue
            seen.add(key)
            clue = clue_by_id.get(clue_id)
            clue_text = clue_text_by_id.get(clue_id)
            if (
                clue is None
                or clue_text is None
                or _sha256_text(clue_text) != clue.clue_excerpt_sha256
            ):
                _append_reason(reasons, STOP_CLUE_AUTHORITY_UNAVAILABLE)
                continue
            try:
                binding = resolver.resolve(
                    source_plan_digest=temporal.query.source_plan_digest,
                    clue_id=clue.clue_id,
                    clue_excerpt_sha256=clue.clue_excerpt_sha256,
                    clue_text_vi=clue_text,
                )
            except Exception:
                _append_reason(reasons, STOP_CLUE_AUTHORITY_UNAVAILABLE)
                continue
            if (
                binding.source_plan_digest != temporal.query.source_plan_digest
                or binding.clue_id != clue.clue_id
                or binding.clue_excerpt_sha256 != clue.clue_excerpt_sha256
                or _sha256_text(binding.query_en) != binding.query_en_sha256
            ):
                _append_reason(reasons, STOP_CLUE_AUTHORITY_UNAVAILABLE)
                continue
            targets.append(
                RefinementTarget(
                    video_id=video_id,
                    clue_id=clue.clue_id,
                    clue_excerpt_sha256=clue.clue_excerpt_sha256,
                    query_vi=clue_text,
                    query_en=binding.query_en,
                    query_en_sha256=binding.query_en_sha256,
                    binding_provenance=binding.provenance,
                )
            )

    if len(targets) > max_videos * max_clues_per_video:
        raise LocalizationError("Phase 5 target selection exceeded its declared bound")
    return TargetSelection(
        targets=tuple(targets),
        stop_reasons=tuple(reasons),
        admitted_video_ids=tuple(admitted),
    )


def retain_within_video_candidates(
    candidates: Sequence[Any],
    *,
    max_frames_per_clue: int,
    shot_map: Mapping[tuple[str, int], int] | None = None,
    shot_diverse: bool = False,
) -> tuple[tuple[tuple[int, Any], ...], bool]:
    """Retain bounded candidates, optionally preferring distinct known shots.

    Original within-video ranks are preserved in the returned pairs.  Missing
    shot metadata fails neutral and the default remains the historical prefix.
    """

    if max_frames_per_clue < 1:
        raise LocalizationError("max_frames_per_clue must be at least one")
    ranked = tuple((rank, item) for rank, item in enumerate(candidates, start=1))
    if not shot_diverse or shot_map is None:
        return ranked[:max_frames_per_clue], len(ranked) > max_frames_per_clue

    selected: list[tuple[int, Any]] = []
    selected_ranks: set[int] = set()
    seen_shots: set[tuple[str, int]] = set()
    for rank, item in ranked:
        row = item.row
        shot_id = shot_map.get((row.video_id, row.frame_idx))
        if shot_id is None:
            continue
        shot_identity = (row.video_id, shot_id)
        if shot_identity in seen_shots:
            continue
        seen_shots.add(shot_identity)
        selected.append((rank, item))
        selected_ranks.add(rank)
        if len(selected) >= max_frames_per_clue:
            break
    if len(selected) < max_frames_per_clue:
        for rank, item in ranked:
            if rank in selected_ranks:
                continue
            selected.append((rank, item))
            if len(selected) >= max_frames_per_clue:
                break
    return tuple(sorted(selected, key=lambda pair: pair[0])), len(ranked) > max_frames_per_clue


def run_within_video_refinement(
    service: Any,
    selection: TargetSelection,
    *,
    max_frames_per_clue: int = PHASE5_CONTEST_MAX_FRAMES_PER_CLUE,
    max_rows_scored: int = PHASE5_MAX_ROWS_SCORED,
    arm_name: str | None = None,
    embedding_cache: Any | None = None,
    shot_map: Mapping[tuple[str, int], int] | None = None,
    shot_diverse: bool = False,
) -> RefinementRuns:
    """Call the existing full-row within-video engine under the locked budget."""

    if max_rows_scored < 0:
        raise LocalizationError("max_rows_scored must be non-negative")
    if arm_name is None:
        selected_arm = "arm2" if "arm2" in service.arms else next(iter(service.arms), "")
    else:
        selected_arm = arm_name
    arm = service.arms.get(selected_arm)
    if arm is None:
        raise LocalizationError(f"Phase 5 arm {selected_arm!r} is not configured")

    rows_by_video = service.video_rows(arm.corpus_dir)
    rows_scored = 0
    runs: list[WithinVideoRun] = []
    reasons = list(selection.stop_reasons)
    seen: set[tuple[str, str]] = set()
    for target in selection.targets:
        key = (target.video_id, target.clue_id)
        if key in seen:
            continue
        seen.add(key)
        rows = rows_by_video.get(target.video_id)
        if not rows:
            _append_reason(reasons, STOP_VIDEO_NOT_IN_CORPUS)
            continue
        projected = rows_scored + len(rows)
        if projected > max_rows_scored:
            _append_reason(reasons, STOP_ROW_BUDGET_EXHAUSTED)
            continue
        try:
            outcome = service.search_within_video(
                video_id=target.video_id,
                query_vi=target.query_vi,
                query_en=target.query_en,
                query_id=f"{target.video_id}:{target.clue_id}",
                arm_name=selected_arm,
                allow_nmt=False,
                embedding_cache=embedding_cache,
            )
        except KeyError:
            _append_reason(reasons, STOP_VIDEO_NOT_IN_CORPUS)
            continue
        except Exception:
            _append_reason(reasons, STOP_WITHIN_VIDEO_UNAVAILABLE)
            continue
        observed = len(outcome.candidates)
        if observed != len(rows) or rows_scored + observed > max_rows_scored:
            raise Phase5BudgetError(
                "within-video scoring did not match the admitted video's complete official row set"
            )
        rows_scored += observed
        retained, truncated = retain_within_video_candidates(
            outcome.candidates,
            max_frames_per_clue=max_frames_per_clue,
            shot_map=shot_map,
            shot_diverse=shot_diverse,
        )
        runs.append(
            WithinVideoRun(
                target=target,
                frames=tuple(
                    RetainedFrame(
                        target=target,
                        candidate=candidate,
                        rank_within_video=rank,
                        arm=outcome.arm,
                    )
                    for rank, candidate in retained
                ),
                observed_candidates=tuple(outcome.candidates),
                rows_scored=observed,
                arm=outcome.arm,
                truncated=truncated,
            )
        )
    if rows_scored > max_rows_scored:
        raise Phase5BudgetError("Phase 5 exceeded max_rows_scored")
    diagnostics = (
        embedding_cache.diagnostics()
        if embedding_cache is not None and callable(getattr(embedding_cache, "diagnostics", None))
        else {}
    )
    return RefinementRuns(
        runs=tuple(runs),
        rows_scored=rows_scored,
        stop_reasons=tuple(reasons),
        embedding_cache_diagnostics=diagnostics,
    )


def _phase5_provenance(source: ProvenanceV1) -> ProvenanceV1:
    return replace(
        source,
        producer=PHASE5_PRODUCER,
        producer_version=PHASE5_VERSION,
    )


def build_refinement_bundle(
    source: RetrievalBundleV1,
    temporal: TemporalBundleV1,
    refinement: RefinementRuns,
    *,
    frame_resolver: AuthoritativeFrameResolver,
    max_videos: int = PHASE5_CONTEST_MAX_REFINEMENT_VIDEOS,
    max_clues_per_video: int = PHASE5_CONTEST_MAX_CLUES_PER_VIDEO,
    max_frames_per_clue: int = PHASE5_CONTEST_MAX_FRAMES_PER_CLUE,
    max_rows_scored: int = PHASE5_MAX_ROWS_SCORED,
) -> RetrievalBundleV1:
    """Package retained within-video observations as a second locked bundle."""

    source.validate()
    temporal.validate()
    capacity = max_videos * max_clues_per_video * max_frames_per_clue
    reasons = list(refinement.stop_reasons)
    raw_authoritative = source.status in RAW_AUTHORITATIVE_STATUSES
    evidence: list[EvidenceRecordV1] = []
    candidate_evidence: dict[tuple[str, int], list[str]] = {}
    any_truncated = source.bounds.truncated or any(run.truncated for run in refinement.runs)

    if not raw_authoritative:
        for run in refinement.runs:
            for retained in run.frames:
                row = retained.candidate.row
                try:
                    resolved = frame_resolver.resolve(row.video_id, row.n)
                except FrameIdentityError as exc:
                    raise LocalizationError("Phase 5 frame identity cannot be resolved") from exc
                if resolved.frame_idx != row.frame_idx:
                    raise LocalizationError("Phase 5 CorpusRow disagrees with frame resolver")
                evidence_id = f"ev-p5-{len(evidence):06d}"
                target = retained.target
                item = EvidenceRecordV1(
                    evidence_id=evidence_id,
                    query_id=source.query.query_id,
                    source_plan_digest=source.query.source_plan_digest,
                    execution_plan_digest=source.query.execution_plan_digest,
                    clue_id=target.clue_id,
                    clue_excerpt_sha256=target.clue_excerpt_sha256,
                    capability="visual",
                    channel_id=retained.arm,
                    frame=OfficialFrameRefV1(
                        video_id=row.video_id,
                        frame_idx=row.frame_idx,
                        official_n=row.n,
                        source_video_id=row.video_id,
                        source_n=row.n,
                    ),
                    rank=retained.rank_within_video,
                    score=float(retained.candidate.score),
                    query_text_sha256=_sha256_text(target.query_en or target.query_vi),
                    query_en_sha256=target.query_en_sha256,
                    binding_provenance=target.binding_provenance,
                )
                item.validate()
                evidence.append(item)
                candidate_evidence.setdefault((row.video_id, row.frame_idx), []).append(evidence_id)

    if len(evidence) > capacity:
        evidence = evidence[:capacity]
        allowed_ids = {item.evidence_id for item in evidence}
        candidate_evidence = {
            identity: [evidence_id for evidence_id in evidence_ids if evidence_id in allowed_ids]
            for identity, evidence_ids in candidate_evidence.items()
        }
        candidate_evidence = {
            identity: evidence_ids
            for identity, evidence_ids in candidate_evidence.items()
            if evidence_ids
        }
        any_truncated = True
        _append_reason(reasons, STOP_LOCALIZATION_BOUND_TRUNCATED)

    candidates = tuple(
        CandidateRecordV1(
            candidate_id=f"cand-p5-{index:06d}",
            video_id=video_id,
            frame_idx=frame_idx,
            evidence_ids=tuple(evidence_ids),
        )
        for index, ((video_id, frame_idx), evidence_ids) in enumerate(candidate_evidence.items())
    )
    status = source.status
    if status in DOWNSTREAM_PERMITTED_STATUSES and not evidence:
        status = "partial"
        _append_reason(reasons, STOP_NO_LOCALIZATIONS)
    bounds = ResourceBoundsV1(
        max_unique_candidates=capacity,
        max_evidence_records=capacity,
        max_evidence_bytes=source.bounds.max_evidence_bytes,
        max_videos=max_videos,
        max_clues_per_video=max_clues_per_video,
        max_hypotheses=source.bounds.max_hypotheses,
        total_deadline_ms=source.bounds.total_deadline_ms,
        truncated=any_truncated,
    )
    usage = {
        "rows_scored": refinement.rows_scored,
        "max_rows_scored": max_rows_scored,
        "targets_run": len(refinement.runs),
        "retained_frames": len(evidence),
        "embedding_cache": dict(refinement.embedding_cache_diagnostics),
    }
    provisional = RetrievalBundleV1(
        schema_version=INTERFACE_SCHEMA_VERSION,
        interface_version=source.interface_version,
        query=source.query,
        clues=source.clues,
        status=status,
        stop_reasons=tuple(reasons),
        candidates=candidates,
        evidence=tuple(evidence),
        bounds=bounds,
        provenance=_phase5_provenance(source.provenance),
        usage=usage,
        extensions={
            "parent_bundle_digest": source.canonical_digest,
            "temporal_bundle_digest": _temporal_digest(temporal),
            "contest_max_refinement_videos": max_videos,
            "contest_max_frames_per_clue": max_frames_per_clue,
            "max_rows_scored": max_rows_scored,
        },
        canonical_digest="0" * 64,
    )
    bundle = replace(
        provisional,
        canonical_digest=canonical_payload_sha256(provisional.to_record(include_digest=False)),
    )
    bundle.validate()
    return bundle


def rematch_refinement(
    refinement: RetrievalBundleV1,
    original_temporal: TemporalBundleV1,
    *,
    max_videos: int = PHASE5_CONTEST_MAX_REFINEMENT_VIDEOS,
) -> RematchOutcome:
    """Reuse the promoted Phase 3 and Phase 4 engines on denser evidence."""

    reasons = list(refinement.stop_reasons)
    try:
        aggregation = aggregate_retrieval_bundle(
            refinement,
            max_videos=max_videos,
        )
        rematch = build_temporal_bundle(
            aggregation,
            refinement.evidence,
            beam_width=PHASE4_SELECTED_BEAM_WIDTH,
            max_frames_per_step=PHASE4_SELECTED_MAX_FRAMES_PER_STEP,
            order_weight=PHASE4_SELECTED_ORDER_WEIGHT,
            clues=refinement.clues,
        )
        rematch = replace(
            rematch,
            extensions={
                **dict(rematch.extensions),
                "rematch": True,
                "phase4_config": {
                    "beam_width": PHASE4_SELECTED_BEAM_WIDTH,
                    "max_frames_per_step": PHASE4_SELECTED_MAX_FRAMES_PER_STEP,
                    "order_weight": PHASE4_SELECTED_ORDER_WEIGHT,
                    "config_version": PHASE4_CONFIG_VERSION,
                },
            },
        )
        rematch.validate()
        return RematchOutcome(
            bundle=rematch,
            used_original_temporal=False,
            stop_reasons=tuple(reasons),
        )
    except Exception:
        _append_reason(reasons, STOP_REMATCH_UNAVAILABLE)
        return RematchOutcome(
            bundle=original_temporal,
            used_original_temporal=True,
            stop_reasons=tuple(reasons),
        )


def build_localization_bundle(
    refinement: RetrievalBundleV1,
    rematch: RematchOutcome,
    *,
    max_frames_per_clue: int = PHASE5_CONTEST_MAX_FRAMES_PER_CLUE,
) -> LocalizationBundleV1:
    """Emit a producer-bounded ``LocalizationBundleV1`` with exact lineage."""

    refinement.validate()
    rematch.bundle.validate()
    reasons = list(rematch.stop_reasons)
    capacity = (
        refinement.bounds.max_videos * refinement.bounds.max_clues_per_video * max_frames_per_clue
    )
    order_index_by_video_clue: dict[tuple[str, str], int] = {}
    for hypothesis in rematch.bundle.hypotheses:
        for step in hypothesis.steps:
            order_index_by_video_clue.setdefault(
                (hypothesis.video_id, step.clue_id),
                step.order_index,
            )

    grouped: dict[tuple[str, str, int, int | None, int | None], list[EvidenceRecordV1]] = {}
    if refinement.status not in RAW_AUTHORITATIVE_STATUSES:
        for item in refinement.evidence:
            key = (
                item.frame.video_id,
                item.clue_id,
                item.frame.frame_idx,
                item.frame.official_n,
                item.frame.source_n,
            )
            grouped.setdefault(key, []).append(item)

    localizations: list[LocalizationRecordV1] = []
    for items in grouped.values():
        first = items[0]
        localizations.append(
            LocalizationRecordV1(
                localization_id=f"loc-{len(localizations):06d}",
                video_id=first.frame.video_id,
                clue_id=first.clue_id,
                frame=first.frame,
                evidence_ids=tuple(item.evidence_id for item in items),
                score=max(item.score for item in items),
                order_index=order_index_by_video_clue.get((first.frame.video_id, first.clue_id)),
                extensions={
                    "rank_within_video": min(item.rank for item in items),
                    "rematch": not rematch.used_original_temporal,
                },
            )
        )
    was_cut = len(localizations) > capacity
    if was_cut:
        localizations = localizations[:capacity]
        _append_reason(reasons, STOP_LOCALIZATION_BOUND_TRUNCATED)
    status = refinement.status
    if status in DOWNSTREAM_PERMITTED_STATUSES and not localizations:
        status = "partial"
        _append_reason(reasons, STOP_NO_LOCALIZATIONS)
    if status in RAW_AUTHORITATIVE_STATUSES:
        localizations = []

    bundle = LocalizationBundleV1(
        schema_version=INTERFACE_SCHEMA_VERSION,
        interface_version=refinement.interface_version,
        query=refinement.query,
        status=status,
        stop_reasons=tuple(reasons),
        localizations=tuple(localizations),
        bounds=replace(
            refinement.bounds,
            max_unique_candidates=capacity,
            max_evidence_records=capacity,
            truncated=refinement.bounds.truncated or was_cut,
        ),
        provenance=_phase5_provenance(refinement.provenance),
        source_bundle_digest=refinement.canonical_digest,
        extensions={
            "rematch": not rematch.used_original_temporal,
            "phase4_config": {
                "beam_width": PHASE4_SELECTED_BEAM_WIDTH,
                "max_frames_per_step": PHASE4_SELECTED_MAX_FRAMES_PER_STEP,
                "order_weight": PHASE4_SELECTED_ORDER_WEIGHT,
                "config_version": PHASE4_CONFIG_VERSION,
            },
            "contest_max_frames_per_clue": max_frames_per_clue,
            "producer_enforced_bound": capacity,
        },
    )
    if len(bundle.localizations) > capacity:
        raise LocalizationError("localization producer exceeded its finite output bound")
    bundle.validate()
    return bundle


def apply_verifier_adjustments(
    localization: LocalizationBundleV1,
    verifier_results: Sequence[VerifierResultV1] = (),
    *,
    weights: VerifierWeights = CONTEST_NEUTRAL_VERIFIER_WEIGHTS,
) -> LocalizationBundleV1:
    """Apply explicit verdict weights without ever deleting a localization."""

    localization.validate()
    weights.validate()
    results = tuple(verifier_results)
    for result in results:
        result.validate()
        if result.query != localization.query:
            raise LocalizationError("verifier result belongs to a different query")

    if not results:
        output = replace(
            localization,
            extensions={
                **dict(localization.extensions),
                "verifier_adjustment": {
                    "result_count": 0,
                    "weights": weights.to_record(),
                    "empty_results_neutral": True,
                },
            },
        )
        output.validate()
        return output

    adjusted: list[tuple[int, LocalizationRecordV1]] = []
    for index, item in enumerate(localization.localizations):
        applicable = [
            result
            for result in results
            if result.video_id == item.video_id and item.clue_id in result.clue_ids
        ]
        factor = 1.0
        for result in applicable:
            factor *= weights.for_verdict(result.verdict)
        changed = replace(
            item,
            score=item.score * factor,
            extensions={
                **dict(item.extensions),
                "verifier_adjustments": [
                    {
                        "verifier_type": result.verifier_type,
                        "verdict": result.verdict,
                        "confidence": result.confidence,
                        "factor": weights.for_verdict(result.verdict),
                    }
                    for result in applicable
                ],
                "verifier_factor": factor,
            },
        )
        adjusted.append((index, changed))
    adjusted.sort(key=lambda pair: (-pair[1].score, pair[0]))
    output = replace(
        localization,
        localizations=tuple(item for _, item in adjusted),
        extensions={
            **dict(localization.extensions),
            "verifier_adjustment": {
                "result_count": len(results),
                "weights": weights.to_record(),
                "empty_results_neutral": False,
            },
        },
    )
    if len(output.localizations) != len(localization.localizations):
        raise LocalizationError("verifier adjustment deleted a localization")
    output.validate()
    return output


def _x3_identity(item: FusedItem) -> tuple[str, int]:
    try:
        return item.video_id, int(item.frame_id)
    except ValueError as exc:
        raise LocalizationError("X3 requires official integer frame identities") from exc


def _x3_remaining_tier_sizes(prefix_size: int) -> tuple[int, ...]:
    previous = 0
    sizes: list[int] = []
    for threshold in RANK_THRESHOLDS:
        consumed = max(0, min(prefix_size, threshold) - previous)
        remaining = (threshold - previous) - consumed
        if remaining:
            sizes.append(remaining)
        previous = threshold
    if sum(sizes) != DEFAULT_TOP - prefix_size:
        raise LocalizationError("protected prefix exceeded the X3 final bound")
    return tuple(sizes)


def _x3_shot_key(
    item: FusedItem,
    shot_map: Mapping[tuple[str, int], int],
    *,
    unknown_ordinal: int,
) -> tuple[str, int]:
    identity = _x3_identity(item)
    if identity in shot_map:
        return identity[0], int(shot_map[identity])
    return identity[0], -unknown_ordinal


def _x3_diversify_tail(
    protected: Sequence[FusedItem],
    tail: Sequence[FusedItem],
    *,
    shot_map: Mapping[tuple[str, int], int],
) -> list[FusedItem]:
    """Run the existing tier diversity over the tail, seeded by A2's prefix."""

    used_frames = {_x3_identity(item) for item in protected}
    used_shots = {
        _x3_shot_key(item, shot_map, unknown_ordinal=index + 1)
        for index, item in enumerate(protected)
    }
    selected = list(protected)
    tail_items = list(tail)
    for size in _x3_remaining_tier_sizes(len(protected)):
        picked: list[FusedItem] = []
        for index, item in enumerate(tail_items):
            identity = _x3_identity(item)
            shot = _x3_shot_key(
                item,
                shot_map,
                unknown_ordinal=DEFAULT_TOP + index + 1,
            )
            if len(picked) >= size:
                break
            if identity in used_frames or shot in used_shots:
                continue
            picked.append(item)
            used_frames.add(identity)
            used_shots.add(shot)
        if len(picked) < size:
            for item in tail_items:
                identity = _x3_identity(item)
                if len(picked) >= size:
                    break
                if identity in used_frames:
                    continue
                picked.append(item)
                used_frames.add(identity)
        selected.extend(picked)
    return selected


def select_final_slots(
    localization: LocalizationBundleV1,
    legacy_fused: Sequence[FusedItem],
    *,
    shot_map: Mapping[tuple[str, int], int] | None,
    top: int = DEFAULT_TOP,
    policy_id: str = X3_A0_POLICY_ID,
) -> FinalSlotSelection:
    """Merge localization with legacy using an explicit, versioned X3 policy.

    A0 remains the default for direct callers and deterministic rollback.  The
    real Search V2 orchestrator explicitly selects the reviewed production A2.
    """

    baseline = tuple(legacy_fused)
    reasons: list[str] = []
    try:
        localization.validate()
        if policy_id not in X3_SUPPORTED_POLICY_IDS:
            raise LocalizationError(f"unsupported X3 policy {policy_id!r}")
        if top < 1:
            raise LocalizationError("final slot count must be positive")
        if len(baseline) < top:
            _append_reason(reasons, STOP_X3_INSUFFICIENT_BASELINE)
            raise LocalizationError("legacy baseline cannot fill the requested slot count")

        ranked_localizations = sorted(
            localization.localizations,
            key=lambda item: (
                -item.score,
                item.video_id,
                item.frame.frame_idx,
                item.localization_id,
            ),
        )
        localization_ranked: list[tuple[str, str]] = []
        seen_localization: set[tuple[str, str]] = set()
        for item in ranked_localizations:
            identity = (item.video_id, str(item.frame.frame_idx))
            if identity not in seen_localization:
                seen_localization.add(identity)
                localization_ranked.append(identity)

        if policy_id == X3_A0_POLICY_ID:
            baseline_ranked = [(item.video_id, str(item.frame_id)) for item in baseline]
            merged = rrf_detailed(
                [localization_ranked, baseline_ranked],
                k=DEFAULT_RRF_K,
                top=top,
                names=["search_v2_phase5", "legacy_fused"],
            )
            if shot_map is not None:
                merged = diversify_by_shot(merged, dict(shot_map))
        else:
            if top != DEFAULT_TOP or shot_map is None:
                raise LocalizationError(
                    "K10 rank protection requires the dense official X3 top100 and shot map"
                )
            localization_ranks = {
                (video_id, int(frame_idx)): rank
                for rank, (video_id, frame_idx) in enumerate(localization_ranked, start=1)
            }
            baseline_ranked = []
            baseline_ranks: dict[tuple[str, int], int] = {}
            for item in baseline:
                identity = _x3_identity(item)
                if identity not in baseline_ranks:
                    baseline_ranks[identity] = len(baseline_ranked) + 1
                    baseline_ranked.append((identity[0], str(identity[1])))
            merged = rrf_detailed(
                [localization_ranked, baseline_ranked],
                k=DEFAULT_RRF_K,
                top=top,
                names=["search_v2_phase5", "legacy_fused"],
            )
            if len(merged) != top:
                raise LocalizationError("current X3 pre-diversity list is not dense")
            rank_by_identity = {
                _x3_identity(item): rank for rank, item in enumerate(merged, start=1)
            }

            def best_source_rank(item: FusedItem) -> int:
                identity = _x3_identity(item)
                return min(
                    rank
                    for rank in (
                        localization_ranks.get(identity),
                        baseline_ranks.get(identity),
                    )
                    if rank is not None
                )

            protected = [
                item for item in merged if best_source_rank(item) <= X3_A2_BEST_SOURCE_PREFIX_K
            ]
            protected.sort(
                key=lambda item: (
                    best_source_rank(item),
                    rank_by_identity[_x3_identity(item)],
                )
            )
            protected_ids = {_x3_identity(item) for item in protected}
            tail = [item for item in merged if _x3_identity(item) not in protected_ids]
            pre_diversity_ids = set(rank_by_identity)
            merged = _x3_diversify_tail(protected, tail, shot_map=shot_map)[:top]
            if {_x3_identity(item) for item in merged} != pre_diversity_ids:
                raise LocalizationError("K10 rank protection changed current top100 membership")

        merged = merged[:top]
        identities = [(item.video_id, item.frame_id) for item in merged]
        if len(merged) != top or len(set(identities)) != len(identities):
            raise LocalizationError("X3 did not produce the exact unique final slot count")
        baseline_used = any("legacy_fused" in item.arms for item in merged)
        if not baseline_used:
            raise LocalizationError("X3 final list no longer contains the legacy baseline")
        return FinalSlotSelection(
            slots=tuple(merged),
            fallback_used=False,
            baseline_used=True,
            stop_reasons=tuple(reasons),
            policy_id=policy_id,
        )
    except Exception:
        _append_reason(reasons, STOP_X3_FALLBACK)
        return FinalSlotSelection(
            slots=baseline[:top],
            fallback_used=True,
            baseline_used=bool(baseline),
            stop_reasons=tuple(reasons),
            policy_id=policy_id,
        )


def run_phase3_plus_contest_cut(
    service: Any,
    *,
    source: RetrievalBundleV1,
    clue_text_by_id: Mapping[str, str],
    resolver: Any,
    legacy_fused: Sequence[FusedItem],
    frame_resolver: AuthoritativeFrameResolver,
    shot_map: Mapping[tuple[str, int], int] | None,
    embedding_cache: Any | None = None,
    arm_name: str | None = None,
    max_refinement_videos: int = PHASE5_CONTEST_MAX_REFINEMENT_VIDEOS,
    max_clues_per_video: int = PHASE5_CONTEST_MAX_CLUES_PER_VIDEO,
    max_frames_per_clue: int = PHASE5_CONTEST_MAX_FRAMES_PER_CLUE,
    max_rows_scored: int = PHASE5_MAX_ROWS_SCORED,
    shot_diverse: bool = False,
) -> Phase3PlusContestOutcome:
    """Run Phase 3→4→5→neutral X2→X3 from one existing retrieval bundle."""

    source.validate()
    aggregation = aggregate_retrieval_bundle(source)
    temporal = build_temporal_bundle(aggregation, source.evidence, clues=source.clues)
    selection = select_refinement_targets(
        temporal,
        source_clues=source.clues,
        clue_text_by_id=clue_text_by_id,
        resolver=resolver,
        max_videos=max_refinement_videos,
        max_clues_per_video=max_clues_per_video,
    )
    runs = run_within_video_refinement(
        service,
        selection,
        embedding_cache=embedding_cache,
        arm_name=arm_name,
        max_frames_per_clue=max_frames_per_clue,
        max_rows_scored=max_rows_scored,
        shot_map=shot_map,
        shot_diverse=shot_diverse,
    )
    refinement = build_refinement_bundle(
        source,
        temporal,
        runs,
        frame_resolver=frame_resolver,
        max_videos=max_refinement_videos,
        max_clues_per_video=max_clues_per_video,
        max_frames_per_clue=max_frames_per_clue,
        max_rows_scored=max_rows_scored,
    )
    rematch = rematch_refinement(refinement, temporal, max_videos=max_refinement_videos)
    localization = build_localization_bundle(
        refinement,
        rematch,
        max_frames_per_clue=max_frames_per_clue,
    )
    adjusted = apply_verifier_adjustments(localization, ())
    final = select_final_slots(
        adjusted,
        legacy_fused,
        shot_map=shot_map,
        top=DEFAULT_TOP,
        policy_id=X3_PRODUCTION_POLICY_ID,
    )
    return Phase3PlusContestOutcome(
        source_candidate_count=len(source.candidates),
        aggregation=aggregation,
        temporal=temporal,
        target_selection=selection,
        refinement_runs=runs,
        refinement=refinement,
        rematch=rematch.bundle,
        localization=localization,
        adjusted_localization=adjusted,
        final_selection=final,
    )


def phase3_plus_record(outcome: Phase3PlusContestOutcome) -> dict[str, Any]:
    """Return the bounded API record for X4 without changing sidecar semantics."""

    stop_reasons: list[str] = []
    for collection in (
        outcome.temporal.stop_reasons,
        outcome.refinement.stop_reasons,
        outcome.localization.stop_reasons,
        outcome.final_selection.stop_reasons,
    ):
        for reason in collection:
            _append_reason(stop_reasons, reason)
    slots = [
        {
            "rank": rank,
            "video_id": item.video_id,
            "frame_idx": int(item.frame_id),
            "score": item.score,
            "sources": list(item.arms),
        }
        for rank, item in enumerate(outcome.final_selection.slots, start=1)
    ]
    return {
        "status": outcome.localization.status,
        "x3_policy_id": outcome.final_selection.policy_id,
        "aggregation": outcome.aggregation.to_record(),
        "temporal": outcome.temporal.to_record(),
        "refinement": outcome.refinement.to_record(),
        "rematch": outcome.rematch.to_record(),
        "localization": outcome.adjusted_localization.to_record(),
        "verifier_results": [],
        "verifier_weights": CONTEST_NEUTRAL_VERIFIER_WEIGHTS.to_record(),
        "final_slots": slots,
        "usage": {
            "phase2b_candidate_count": outcome.source_candidate_count,
            "phase3_video_count": len(outcome.aggregation.videos),
            "phase4_hypothesis_count": len(outcome.temporal.hypotheses),
            "phase5_target_count": len(outcome.target_selection.targets),
            "rows_scored": outcome.refinement_runs.rows_scored,
            "localization_count": len(outcome.adjusted_localization.localizations),
            "verifier_result_count": 0,
            "final_slot_count": len(slots),
        },
        "stop_reasons": stop_reasons,
        "fallback_used": outcome.final_selection.fallback_used,
        "legacy_baseline_used": outcome.final_selection.baseline_used,
        "global_retrieval_duplicated": False,
    }


__all__ = [
    "CONTEST_NEUTRAL_VERIFIER_WEIGHTS",
    "PHASE5_CONTEST_MAX_FRAMES_PER_CLUE",
    "PHASE5_CONTEST_MAX_REFINEMENT_VIDEOS",
    "PHASE5_MAX_ROWS_SCORED",
    "FinalSlotSelection",
    "LocalizationError",
    "Phase3PlusContestOutcome",
    "Phase5BudgetError",
    "RefinementRuns",
    "RefinementTarget",
    "RematchOutcome",
    "TargetSelection",
    "VerifierWeights",
    "X3_A0_POLICY_ID",
    "X3_A2_BEST_SOURCE_PREFIX_K",
    "X3_A2_POLICY_ID",
    "X3_PRODUCTION_POLICY_ID",
    "apply_verifier_adjustments",
    "build_localization_bundle",
    "build_refinement_bundle",
    "phase3_plus_record",
    "rematch_refinement",
    "retain_within_video_candidates",
    "run_phase3_plus_contest_cut",
    "run_within_video_refinement",
    "select_final_slots",
    "select_refinement_targets",
]
