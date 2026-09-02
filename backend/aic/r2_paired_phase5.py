"""Policy-neutral Round 2 Phase 5 checkpoints and deterministic paired replay.

The neutral payload deliberately contains no evaluation labels.  It stores the
shared pre-policy evidence needed to derive both the frozen 5x1 and 10x1 cuts,
then restores the locked Search V2 interface objects and reuses the current
Phase 5 rematch/X3 functions without any retrieval or model call.
"""

from __future__ import annotations

import hashlib
import json
import math
import statistics
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from backend.aic.corpus import CorpusRow
from backend.aic.frame_identity import AuthoritativeFrameResolver
from backend.aic.fusion import FusedItem
from backend.aic.search_v2.interfaces import (
    AggregationBundleV1,
    RetrievalBundleV1,
    TemporalBundleV1,
)
from backend.aic.search_v2.localization import (
    PHASE5_MAX_ROWS_SCORED,
    Phase3PlusContestOutcome,
    RefinementRuns,
    RefinementTarget,
    RetainedFrame,
    TargetSelection,
    WithinVideoRun,
    apply_verifier_adjustments,
    build_localization_bundle,
    build_refinement_bundle,
    rematch_refinement,
    retain_within_video_candidates,
    select_final_slots,
)
from backend.aic.service import WithinVideoCandidate

NEUTRAL_CHECKPOINT_SCHEMA = "aic.r2.phase5_neutral_checkpoint.v2"
POLICY_OUTPUT_SCHEMA = "aic.r2.phase5_policy_output.v2"
PAIRED_RESULT_SCHEMA = "aic.r2.retrospective_paired_result.v2"
LABEL_KEYS_FORBIDDEN = frozenset(
    {
        "answer",
        "confidence",
        "confidence_rationale",
        "failure_classes",
        "official_gt",
        "reference",
        "silver_gt",
        "silver_reference",
        "source_submission",
    }
)


class PairedPhase5Error(ValueError):
    """The paired benchmark cannot be reconstructed without guessing."""


@dataclass(frozen=True, slots=True)
class Phase5Policy:
    policy_id: str
    max_refinement_videos: int
    max_frames_per_clue: int = 1
    shot_diverse: bool = False

    def to_record(self) -> dict[str, Any]:
        return {
            "policy_id": self.policy_id,
            "max_refinement_videos": self.max_refinement_videos,
            "max_frames_per_clue": self.max_frames_per_clue,
            "shot_diverse": self.shot_diverse,
        }


BASELINE_5X1 = Phase5Policy("BASELINE_5X1", 5)
CANDIDATE_10X1 = Phase5Policy("CANDIDATE_10X1", 10)
PAIRED_POLICIES = (BASELINE_5X1, CANDIDATE_10X1)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise PairedPhase5Error(message)


def canonical_json_bytes(payload: Any) -> bytes:
    return json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def canonical_sha256(payload: Any) -> str:
    return hashlib.sha256(canonical_json_bytes(payload)).hexdigest()


def assert_no_evaluation_labels(payload: Any, *, path: str = "$") -> None:
    """Fail when a neutral payload embeds any known evaluation-label key."""

    if isinstance(payload, Mapping):
        for key, value in payload.items():
            normalized = str(key).strip().lower()
            if normalized in LABEL_KEYS_FORBIDDEN:
                raise PairedPhase5Error(f"evaluation label key {key!r} found at {path}")
            assert_no_evaluation_labels(value, path=f"{path}.{key}")
    elif isinstance(payload, Sequence) and not isinstance(payload, (str, bytes, bytearray)):
        for index, value in enumerate(payload):
            assert_no_evaluation_labels(value, path=f"{path}[{index}]")


def policy_difference_only_max_videos(
    baseline: Phase5Policy = BASELINE_5X1,
    candidate: Phase5Policy = CANDIDATE_10X1,
) -> bool:
    left = baseline.to_record()
    right = candidate.to_record()
    differences = {key for key in left if left[key] != right[key] and key != "policy_id"}
    return differences == {"max_refinement_videos"}


def _target_record(target: RefinementTarget) -> dict[str, Any]:
    return {
        "video_id": target.video_id,
        "clue_id": target.clue_id,
        "clue_excerpt_sha256": target.clue_excerpt_sha256,
        "query_vi": target.query_vi,
        "query_en": target.query_en,
        "query_en_sha256": target.query_en_sha256,
        "binding_provenance": target.binding_provenance,
    }


def _target_from_record(record: Mapping[str, Any]) -> RefinementTarget:
    return RefinementTarget(
        video_id=str(record["video_id"]),
        clue_id=str(record["clue_id"]),
        clue_excerpt_sha256=str(record["clue_excerpt_sha256"]),
        query_vi=str(record["query_vi"]),
        query_en=str(record["query_en"]),
        query_en_sha256=str(record["query_en_sha256"]),
        binding_provenance=str(record["binding_provenance"]),
    )


def _row_record(row: CorpusRow) -> dict[str, Any]:
    return {
        "row": row.row,
        "video_id": row.video_id,
        "official_n": row.n,
        "frame_idx": row.frame_idx,
        "pts_time": row.pts_time,
        "shot_id": row.shot_id,
        "batch_id": row.batch_id,
    }


def _row_from_record(record: Mapping[str, Any]) -> CorpusRow:
    return CorpusRow(
        row=int(record["row"]),
        video_id=str(record["video_id"]),
        n=int(record["official_n"]),
        frame_idx=int(record["frame_idx"]),
        pts_time=float(record["pts_time"]),
        shot_id=int(record["shot_id"]),
        batch_id=str(record.get("batch_id", "")),
    )


def _fused_record(item: FusedItem, row: CorpusRow) -> dict[str, Any]:
    return {
        "video_id": item.video_id,
        "frame_id": item.frame_id,
        "official_n": row.n,
        "shot_id": row.shot_id,
        "score": item.score,
        "first_seen_rank0": item.first_seen_rank0,
        "arm_ranks": [list(value) for value in item.arm_ranks],
    }


def _fused_from_record(record: Mapping[str, Any]) -> FusedItem:
    return FusedItem(
        video_id=str(record["video_id"]),
        frame_id=str(record["frame_id"]),
        score=float(record["score"]),
        first_seen_rank0=int(record["first_seen_rank0"]),
        arm_ranks=tuple((str(name), int(rank)) for name, rank in record["arm_ranks"]),
    )


def build_neutral_checkpoint(
    *,
    query_id: str,
    query_type: str,
    source: RetrievalBundleV1,
    aggregation: AggregationBundleV1,
    temporal: TemporalBundleV1,
    selection: TargetSelection,
    full_runs: RefinementRuns,
    legacy_fused: Sequence[FusedItem],
    official_row_lookup: Callable[[str, int], CorpusRow | None],
    metadata: Mapping[str, Any],
    generation_cost: Mapping[str, Any],
) -> dict[str, Any]:
    """Serialize the single shared 10-video evidence superset without labels."""

    source.validate()
    aggregation.validate()
    temporal.validate()
    identity_rows: dict[tuple[str, int], CorpusRow] = {}
    run_records: list[dict[str, Any]] = []
    for run in full_runs.runs:
        candidates = []
        for candidate in run.observed_candidates:
            row = candidate.row
            existing = identity_rows.get((row.video_id, row.n))
            if existing is not None:
                _require(
                    (existing.frame_idx, existing.shot_id) == (row.frame_idx, row.shot_id),
                    "conflicting official identity in within-video evidence",
                )
            identity_rows[(row.video_id, row.n)] = row
            candidates.append({"row": _row_record(row), "score": float(candidate.score)})
        run_records.append(
            {
                "target": _target_record(run.target),
                "observed_candidates": candidates,
                "rows_scored": run.rows_scored,
                "arm": run.arm,
                "truncated": run.truncated,
            }
        )

    legacy_records: list[dict[str, Any]] = []
    for item in legacy_fused:
        try:
            frame_idx = int(item.frame_id)
        except ValueError as exc:
            raise PairedPhase5Error("legacy Phase5 checkpoint contains non-frame identity") from exc
        row = official_row_lookup(item.video_id, frame_idx)
        _require(
            row is not None, f"legacy official identity unavailable: {item.video_id}/{frame_idx}"
        )
        assert row is not None
        existing = identity_rows.get((row.video_id, row.n))
        if existing is not None:
            _require(
                (existing.frame_idx, existing.shot_id) == (row.frame_idx, row.shot_id),
                "conflicting official identity in legacy evidence",
            )
        identity_rows[(row.video_id, row.n)] = row
        legacy_records.append(_fused_record(item, row))

    ordered_identity_rows = sorted(
        (_row_record(row) for row in identity_rows.values()),
        key=lambda row: (row["video_id"], row["official_n"], row["frame_idx"]),
    )
    payload = {
        "schema": NEUTRAL_CHECKPOINT_SCHEMA,
        "query_id": query_id,
        "query_type": query_type,
        "source": source.to_record(),
        "aggregation": aggregation.to_record(),
        "temporal": temporal.to_record(),
        "target_selection": {
            "targets": [_target_record(target) for target in selection.targets],
            "stop_reasons": list(selection.stop_reasons),
            "admitted_video_ids": list(selection.admitted_video_ids),
        },
        "within_video_runs": run_records,
        "within_video_stop_reasons": list(full_runs.stop_reasons),
        "embedding_cache_diagnostics": dict(full_runs.embedding_cache_diagnostics),
        "legacy_fused": legacy_records,
        "official_identity_rows": ordered_identity_rows,
        "official_identity_digest": canonical_sha256(ordered_identity_rows),
        "metadata": dict(metadata),
        "generation_cost": dict(generation_cost),
    }
    payload["checkpoint_digest"] = canonical_sha256(payload)
    validate_neutral_checkpoint(payload)
    return payload


def validate_neutral_checkpoint(payload: Mapping[str, Any]) -> dict[str, bool]:
    """Validate the hard completeness gates for one applicable query."""

    assert_no_evaluation_labels(payload)
    _require(payload.get("schema") == NEUTRAL_CHECKPOINT_SCHEMA, "wrong neutral schema")
    _require(payload.get("query_type") in {"KIS", "QA"}, "TRAKE is not Phase5-applicable")
    supplied_digest = str(payload.get("checkpoint_digest", ""))
    digest_input = dict(payload)
    digest_input.pop("checkpoint_digest", None)
    _require(
        supplied_digest == canonical_sha256(digest_input), "neutral checkpoint digest mismatch"
    )

    source = RetrievalBundleV1.from_record(payload["source"])
    aggregation = AggregationBundleV1.from_record(payload["aggregation"])
    temporal = TemporalBundleV1.from_record(payload["temporal"])
    _require(
        aggregation.source_bundle_digest == source.canonical_digest,
        "Phase3 does not bind the stored source bundle",
    )
    _require(bool(temporal.hypotheses), "Phase4 state is empty")

    selection = payload["target_selection"]
    admitted = tuple(str(value) for value in selection["admitted_video_ids"])
    _require(len(admitted) >= 10, "ordered top-10 Phase5 video superset is incomplete")
    _require(len(admitted) == len(set(admitted)), "Phase5 admitted videos are not distinct")
    targets = tuple(_target_from_record(item) for item in selection["targets"])
    _require(targets, "Phase5 target list is empty")
    _require(
        all(target.video_id in admitted for target in targets), "target outside admitted superset"
    )

    identity_rows = tuple(_row_from_record(item) for item in payload["official_identity_rows"])
    _require(identity_rows, "official identity rows are empty")
    _require(
        payload.get("official_identity_digest")
        == canonical_sha256([_row_record(row) for row in identity_rows]),
        "official identity digest mismatch",
    )
    by_frame = {(row.video_id, row.frame_idx): row for row in identity_rows}
    by_ordinal = {(row.video_id, row.n): row for row in identity_rows}
    _require(len(by_ordinal) == len(identity_rows), "ambiguous official ordinal identity")
    _require(all(row.shot_id >= 0 for row in identity_rows), "missing authoritative shot ID")

    legacy = payload["legacy_fused"]
    _require(len(legacy) >= 100, "legacy fused baseline is incomplete")
    for item in legacy:
        key = (str(item["video_id"]), int(item["frame_id"]))
        row = by_frame.get(key)
        _require(row is not None, f"legacy official identity missing for {key!r}")
        _require(int(item["official_n"]) == row.n, "legacy official_n drift")
        _require(int(item["shot_id"]) == row.shot_id, "legacy shot identity drift")

    target_keys = {(target.video_id, target.clue_id) for target in targets}
    seen_runs: set[tuple[str, str]] = set()
    total_rows = 0
    for run in payload["within_video_runs"]:
        target = _target_from_record(run["target"])
        key = (target.video_id, target.clue_id)
        _require(key in target_keys, "within-video run does not bind a frozen target")
        _require(key not in seen_runs, "duplicate within-video run")
        seen_runs.add(key)
        candidates = run["observed_candidates"]
        _require(len(candidates) == int(run["rows_scored"]), "within-video row count drift")
        restored = [(_row_from_record(item["row"]), float(item["score"])) for item in candidates]
        _require(
            restored == sorted(restored, key=lambda item: (-item[1], item[0].n, item[0].frame_idx)),
            "within-video deterministic order drift",
        )
        for row, score in restored:
            _require(math.isfinite(score), "non-finite within-video score")
            official = by_ordinal.get((row.video_id, row.n))
            _require(
                official is not None and official.frame_idx == row.frame_idx,
                "official identity drift",
            )
            _require(official.shot_id == row.shot_id, "within-video shot identity drift")
        total_rows += len(candidates)
    _require(total_rows <= PHASE5_MAX_ROWS_SCORED, "neutral evidence exceeds live row budget")
    missing_targets = target_keys - seen_runs
    stop_reasons = set(str(value) for value in payload["within_video_stop_reasons"])
    if missing_targets:
        _require(
            bool(
                stop_reasons
                & {
                    "PHASE5_ROW_BUDGET_EXHAUSTED",
                    "PHASE5_VIDEO_NOT_IN_CORPUS",
                    "PHASE5_WITHIN_VIDEO_UNAVAILABLE",
                }
            ),
            "within-video evidence silently omits frozen targets",
        )

    return {
        "legacy_baseline_complete": True,
        "phase3_state_complete": True,
        "phase4_state_complete": True,
        "top10_target_superset_complete": True,
        "within_video_evidence_complete": True,
        "shot_ids_complete": True,
        "official_identities_complete": True,
        "identity_hashes_complete": True,
        "no_evaluation_labels": True,
    }


def _restore_checkpoint(payload: Mapping[str, Any]) -> tuple[Any, ...]:
    validate_neutral_checkpoint(payload)
    source = RetrievalBundleV1.from_record(payload["source"])
    aggregation = AggregationBundleV1.from_record(payload["aggregation"])
    temporal = TemporalBundleV1.from_record(payload["temporal"])
    raw_selection = payload["target_selection"]
    selection = TargetSelection(
        targets=tuple(_target_from_record(item) for item in raw_selection["targets"]),
        stop_reasons=tuple(str(value) for value in raw_selection["stop_reasons"]),
        admitted_video_ids=tuple(str(value) for value in raw_selection["admitted_video_ids"]),
    )
    runs = []
    for raw_run in payload["within_video_runs"]:
        target = _target_from_record(raw_run["target"])
        observed = tuple(
            WithinVideoCandidate(
                row=_row_from_record(item["row"]),
                score=float(item["score"]),
            )
            for item in raw_run["observed_candidates"]
        )
        runs.append(
            WithinVideoRun(
                target=target,
                frames=(),
                observed_candidates=observed,
                rows_scored=int(raw_run["rows_scored"]),
                arm=str(raw_run["arm"]),
                truncated=bool(raw_run["truncated"]),
            )
        )
    full_runs = RefinementRuns(
        runs=tuple(runs),
        rows_scored=sum(run.rows_scored for run in runs),
        stop_reasons=tuple(str(value) for value in payload["within_video_stop_reasons"]),
        embedding_cache_diagnostics=dict(payload["embedding_cache_diagnostics"]),
    )
    legacy = tuple(_fused_from_record(item) for item in payload["legacy_fused"])
    identity_rows = tuple(_row_from_record(item) for item in payload["official_identity_rows"])
    resolver = AuthoritativeFrameResolver(identity_rows)
    shot_map = {(row.video_id, row.frame_idx): row.shot_id for row in identity_rows}
    official_n = {(row.video_id, row.frame_idx): row.n for row in identity_rows}
    return (
        source,
        aggregation,
        temporal,
        selection,
        full_runs,
        legacy,
        resolver,
        shot_map,
        official_n,
    )


def replay_policy(
    checkpoint: Mapping[str, Any],
    policy: Phase5Policy,
) -> tuple[dict[str, Any], Phase3PlusContestOutcome]:
    """Apply one frozen policy using only restored checkpoint evidence."""

    _require(policy in PAIRED_POLICIES, "only the frozen 5x1 and 10x1 policies are allowed")
    _require(policy.max_frames_per_clue == 1, "paired replay must remain one frame per clue")
    _require(policy.shot_diverse is False, "paired replay must keep shot diversity disabled")
    (
        source,
        aggregation,
        temporal,
        selection,
        full_runs,
        legacy,
        resolver,
        shot_map,
        official_n,
    ) = _restore_checkpoint(checkpoint)

    admitted_ids = selection.admitted_video_ids[: policy.max_refinement_videos]
    admitted = frozenset(admitted_ids)
    cut_selection = TargetSelection(
        targets=tuple(target for target in selection.targets if target.video_id in admitted),
        stop_reasons=selection.stop_reasons,
        admitted_video_ids=admitted_ids,
    )
    derived_runs = []
    for run in full_runs.runs:
        if run.target.video_id not in admitted:
            continue
        retained, truncated = retain_within_video_candidates(
            run.observed_candidates,
            max_frames_per_clue=policy.max_frames_per_clue,
            shot_map=shot_map,
            shot_diverse=policy.shot_diverse,
        )
        derived_runs.append(
            replace(
                run,
                frames=tuple(
                    RetainedFrame(
                        target=run.target,
                        candidate=candidate,
                        rank_within_video=rank,
                        arm=run.arm,
                    )
                    for rank, candidate in retained
                ),
                truncated=truncated,
            )
        )
    runs = RefinementRuns(
        runs=tuple(derived_runs),
        rows_scored=sum(run.rows_scored for run in derived_runs),
        stop_reasons=full_runs.stop_reasons,
        embedding_cache_diagnostics=full_runs.embedding_cache_diagnostics,
    )
    refinement = build_refinement_bundle(
        source,
        temporal,
        runs,
        frame_resolver=resolver,
        max_videos=policy.max_refinement_videos,
        max_frames_per_clue=policy.max_frames_per_clue,
        max_rows_scored=PHASE5_MAX_ROWS_SCORED,
    )
    rematch = rematch_refinement(
        refinement,
        temporal,
        max_videos=policy.max_refinement_videos,
    )
    localization = build_localization_bundle(
        refinement,
        rematch,
        max_frames_per_clue=policy.max_frames_per_clue,
    )
    adjusted = apply_verifier_adjustments(localization, ())
    final = select_final_slots(adjusted, legacy, shot_map=shot_map)
    outcome = Phase3PlusContestOutcome(
        source_candidate_count=len(source.candidates),
        aggregation=aggregation,
        temporal=temporal,
        target_selection=cut_selection,
        refinement_runs=runs,
        refinement=refinement,
        rematch=rematch.bundle,
        localization=localization,
        adjusted_localization=adjusted,
        final_selection=final,
    )
    ranked = []
    for rank, item in enumerate(final.slots, start=1):
        key = (item.video_id, int(item.frame_id))
        _require(key in official_n, f"final slot lost official identity: {key!r}")
        _require(key in shot_map, f"final slot lost shot identity: {key!r}")
        ranked.append(
            {
                "rank": rank,
                "video_id": item.video_id,
                "frame_idx": int(item.frame_id),
                "official_n": official_n[key],
                "shot_id": shot_map[key],
                "score": item.score,
                "arms": list(item.arms),
            }
        )
    output = {
        "schema": POLICY_OUTPUT_SCHEMA,
        "query_id": str(checkpoint["query_id"]),
        "query_type": str(checkpoint["query_type"]),
        "checkpoint_digest": str(checkpoint["checkpoint_digest"]),
        "policy": policy.to_record(),
        "ranked": ranked,
        "cost": {
            "target_videos": len(cut_selection.admitted_video_ids),
            "within_video_calls": len(runs.runs),
            "rows_scored": runs.rows_scored,
            "truncated": refinement.bounds.truncated,
            "stop_reasons": list(runs.stop_reasons),
        },
        "fallback_used": final.fallback_used,
        "baseline_used": final.baseline_used,
        "stop_reasons": list(final.stop_reasons),
    }
    return output, outcome


def validate_checkpoint_set(
    checkpoints: Mapping[str, Mapping[str, Any]],
    expected_query_ids: Sequence[str],
) -> None:
    expected = set(expected_query_ids)
    actual = set(checkpoints)
    missing = sorted(expected - actual)
    extra = sorted(actual - expected)
    _require(not missing, f"neutral checkpoint set is missing queries: {missing}")
    _require(not extra, f"neutral checkpoint set has unexpected queries: {extra}")
    for query_id in expected_query_ids:
        _require(checkpoints[query_id].get("query_id") == query_id, "checkpoint key drift")
        validate_neutral_checkpoint(checkpoints[query_id])


def _nearest_row(record: Any, ranked: Sequence[Mapping[str, Any]]) -> Mapping[str, Any]:
    same_video = [row for row in ranked if str(row["video_id"]) == record.video_id]
    if not same_video:
        return {
            "video_present": False,
            "exact_rank": None,
            "nearest_rank": None,
            "nearest_delta": None,
            "same_shot": False,
        }
    target_frames = tuple(record.mapped_frame_ids)
    exact_rank = next(
        (int(row["rank"]) for row in same_video if int(row["frame_idx"]) in target_frames),
        None,
    )
    nearest = min(
        same_video,
        key=lambda row: (
            min(abs(int(row["frame_idx"]) - target) for target in target_frames),
            int(row["rank"]),
        ),
    )
    nearest_delta = min(abs(int(nearest["frame_idx"]) - target) for target in target_frames)
    return {
        "video_present": True,
        "exact_rank": exact_rank,
        "nearest_rank": int(nearest["rank"]),
        "nearest_delta": nearest_delta,
        "same_shot": False,
    }


def _winner(left: Mapping[str, Any], right: Mapping[str, Any]) -> str:
    def quality(value: Mapping[str, Any]) -> tuple[int, int, int]:
        exact = value["exact_rank"]
        delta = value["nearest_delta"]
        near_rank = value["nearest_rank"]
        return (
            0 if exact is not None else 1,
            int(exact) if exact is not None else (int(delta) if delta is not None else 10**12),
            int(near_rank) if near_rank is not None else 10**12,
        )

    left_quality = quality(left)
    right_quality = quality(right)
    if left_quality == right_quality:
        return "TIE"
    return "CANDIDATE_WIN" if right_quality < left_quality else "BASELINE_WIN"


def score_paired_outputs(
    records: Sequence[Any],
    baseline_outputs: Mapping[str, Mapping[str, Any]],
    candidate_outputs: Mapping[str, Mapping[str, Any]],
    *,
    reference_shot_map: Mapping[tuple[str, int], int] | None = None,
) -> dict[str, Any]:
    """Score frozen outputs; TRAKE records remain explicit controls only."""

    applicable = tuple(record for record in records if record.query_type in {"KIS", "QA"})
    controls = tuple(record.query_id for record in records if record.query_type == "TRAKE")
    expected = {record.query_id for record in applicable}
    _require(set(baseline_outputs) == expected, "baseline output coverage is incomplete")
    _require(set(candidate_outputs) == expected, "candidate output coverage is incomplete")
    rows = []
    for record in applicable:
        baseline_ranked = baseline_outputs[record.query_id]["ranked"]
        candidate_ranked = candidate_outputs[record.query_id]["ranked"]
        baseline = dict(_nearest_row(record, baseline_ranked))
        candidate = dict(_nearest_row(record, candidate_ranked))
        if reference_shot_map is not None:
            target_shots = {
                reference_shot_map[(record.video_id, frame_idx)]
                for frame_idx in record.mapped_frame_ids
                if (record.video_id, frame_idx) in reference_shot_map
            }
            for values, ranked in ((baseline, baseline_ranked), (candidate, candidate_ranked)):
                values["same_shot"] = bool(target_shots) and any(
                    str(item["video_id"]) == record.video_id
                    and int(item["shot_id"]) in target_shots
                    for item in ranked
                )
        winner = _winner(baseline, candidate)
        severe = bool(
            (baseline["exact_rank"] is not None and baseline["exact_rank"] <= 20)
            and (candidate["exact_rank"] is None or candidate["exact_rank"] > 100)
        )
        rows.append(
            {
                "query_id": record.query_id,
                "query_type": record.query_type,
                "silver_reference_video": record.video_id,
                "silver_reference_frame": record.mapped_frame_ids[0],
                "baseline_video_present": baseline["video_present"],
                "candidate_video_present": candidate["video_present"],
                "baseline_nearest_frame_delta": baseline["nearest_delta"],
                "candidate_nearest_frame_delta": candidate["nearest_delta"],
                "baseline_final_rank": baseline["exact_rank"],
                "candidate_final_rank": candidate["exact_rank"],
                "baseline_top5": baseline["exact_rank"] is not None and baseline["exact_rank"] <= 5,
                "candidate_top5": candidate["exact_rank"] is not None
                and candidate["exact_rank"] <= 5,
                "baseline_top20": baseline["exact_rank"] is not None
                and baseline["exact_rank"] <= 20,
                "candidate_top20": candidate["exact_rank"] is not None
                and candidate["exact_rank"] <= 20,
                "baseline_top100": baseline["exact_rank"] is not None
                and baseline["exact_rank"] <= 100,
                "candidate_top100": candidate["exact_rank"] is not None
                and candidate["exact_rank"] <= 100,
                "baseline_same_shot": baseline["same_shot"],
                "candidate_same_shot": candidate["same_shot"],
                "winner": winner,
                "regression_severity": "SEVERE" if severe else "NONE",
                "notes": "",
            }
        )

    def aggregate(prefix: str) -> dict[str, Any]:
        key = prefix.lower()
        deltas = [
            int(row[f"{key}_nearest_frame_delta"])
            for row in rows
            if row[f"{key}_nearest_frame_delta"] is not None
        ]
        ordered = sorted(deltas)
        return {
            "reference_video_hit": sum(bool(row[f"{key}_video_present"]) for row in rows),
            "top1": sum(row[f"{key}_final_rank"] == 1 for row in rows),
            "top5": sum(bool(row[f"{key}_top5"]) for row in rows),
            "top20": sum(bool(row[f"{key}_top20"]) for row in rows),
            "top50": sum(
                row[f"{key}_final_rank"] is not None and row[f"{key}_final_rank"] <= 50
                for row in rows
            ),
            "top100": sum(bool(row[f"{key}_top100"]) for row in rows),
            "median_frame_delta": statistics.median(deltas) if deltas else None,
            "p90_frame_delta": ordered[max(0, math.ceil(0.9 * len(ordered)) - 1)]
            if ordered
            else None,
            "same_shot_hit": sum(bool(row[f"{key}_same_shot"]) for row in rows),
        }

    return {
        "schema": PAIRED_RESULT_SCHEMA,
        "applicable_query_count": len(applicable),
        "trake_control_query_ids": list(controls),
        "trake_status": "PHASE5_POLICY_NOT_APPLICABLE",
        "paired_rows": rows,
        "baseline": aggregate("baseline"),
        "candidate": aggregate("candidate"),
        "candidate_win_count": sum(row["winner"] == "CANDIDATE_WIN" for row in rows),
        "baseline_win_count": sum(row["winner"] == "BASELINE_WIN" for row in rows),
        "tie_count": sum(row["winner"] == "TIE" for row in rows),
        "unresolved_count": sum(row["winner"] == "UNRESOLVED" for row in rows),
        "severe_candidate_regressions": sum(row["regression_severity"] == "SEVERE" for row in rows),
    }
