"""Round 2 Silver-GT contracts, metrics, and boundary-loss accounting.

Silver GT is engineering evidence reconstructed from the team's 14.8-point
submission.  It is deliberately never presented as organizer ground truth.
The loader fails closed when those semantics or the frozen split drift.
"""

from __future__ import annotations

import json
import math
import statistics
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

SILVER_GT_SCHEMA = "aic.r2.silver_gt.v1"
SILVER_GT_VERSION = "R2_SILVER_GT_V1"
CONFIDENCE_WEIGHTS = {"HIGH": 1.0, "MEDIUM": 0.5, "SUSPECT": 0.1}
DEV_QUERY_IDS = tuple(
    f"q{value}"
    for value in (1, 2, 3, 5, 6, 7, 8, 10, 12, 13, 14, 15, 16, 17, 18, 19, 23, 25, 26, 29)
)
HOLDOUT_QUERY_IDS = tuple(f"q{value}" for value in (4, 9, 11, 20, 21, 22, 24, 27, 28, 30))

STAGE_ORDER = (
    "raw_arm1",
    "raw_arm2",
    "raw_arm3",
    "legacy_rrf",
    "phase2b",
    "phase3",
    "phase4",
    "phase5_target",
    "within_video_full",
    "phase5_retained",
    "phase5_rematch",
    "x3_final",
)


class SilverGtError(ValueError):
    """The Silver-GT fixture or an observation violates the frozen contract."""


@dataclass(frozen=True, slots=True)
class SilverGtRecord:
    query_id: str
    query_number: int
    query_type: str
    query: Mapping[str, Any]
    reference: Mapping[str, Any]
    confidence: str
    confidence_weight: float
    confidence_rationale: str
    failure_classes: tuple[str, ...]
    split: str
    source_submission: Mapping[str, Any]
    raw: Mapping[str, Any]

    @property
    def video_id(self) -> str:
        return str(self.reference["video_id"])

    @property
    def mapped_frame_ids(self) -> tuple[int, ...]:
        if self.query_type == "TRAKE":
            return tuple(int(item["frame_idx"]) for item in self.reference["official_mapped_tuple"])
        return (int(self.reference["official_mapped_frame_idx"]),)


@dataclass(frozen=True, slots=True)
class StageSnapshot:
    """One observed pipeline boundary; an empty candidate list is meaningful."""

    stage: str
    candidates: tuple[Mapping[str, Any], ...]
    tracks_video: bool = True
    tracks_frame: bool = True
    loss_boundary: bool = True


@dataclass(frozen=True, slots=True)
class RescueLimits:
    max_calls: int = 2
    max_rows: int = 2000
    agreement_threshold: float = 0.34
    clue_coverage_threshold: float = 0.5
    top_margin_threshold: float = 0.03

    def validate(self) -> None:
        _require(0 <= self.max_calls <= 3, "rescue max_calls must be between zero and three")
        _require(0 <= self.max_rows <= 3000, "rescue max_rows must be between zero and 3000")
        for name in (
            "agreement_threshold",
            "clue_coverage_threshold",
            "top_margin_threshold",
        ):
            value = float(getattr(self, name))
            _require(0.0 <= value <= 1.0, f"rescue {name} must be within [0, 1]")


@dataclass(frozen=True, slots=True)
class RescuePlan:
    triggered: bool
    reason_codes: tuple[str, ...]
    extra_calls: int
    extra_rows: int


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise SilverGtError(message)


def plan_video_rescue(
    *,
    cross_arm_agreement: float,
    clue_coverage: float,
    top_rank_margin: float,
    phase3_low_confidence: bool,
    requested_calls: int,
    requested_rows: int,
    limits: RescueLimits = RescueLimits(),
) -> RescuePlan:
    """Plan a tiny existing-capability retry; never execute or exceed hard caps."""

    limits.validate()
    values = (cross_arm_agreement, clue_coverage, top_rank_margin)
    _require(
        all(0.0 <= float(value) <= 1.0 for value in values), "rescue signals must be within [0, 1]"
    )
    _require(
        requested_calls >= 0 and requested_rows >= 0, "requested rescue work must be non-negative"
    )
    reasons: list[str] = []
    if cross_arm_agreement < limits.agreement_threshold:
        reasons.append("LOW_CROSS_ARM_AGREEMENT")
    if clue_coverage < limits.clue_coverage_threshold:
        reasons.append("LOW_CLUE_COVERAGE")
    if top_rank_margin < limits.top_margin_threshold:
        reasons.append("SMALL_TOP_RANK_MARGIN")
    if phase3_low_confidence:
        reasons.append("PHASE3_LOW_CONFIDENCE")
    triggered = bool(reasons) and limits.max_calls > 0 and limits.max_rows > 0
    return RescuePlan(
        triggered=triggered,
        reason_codes=tuple(reasons),
        extra_calls=min(requested_calls, limits.max_calls) if triggered else 0,
        extra_rows=min(requested_rows, limits.max_rows) if triggered else 0,
    )


def _validate_record(raw: Mapping[str, Any]) -> SilverGtRecord:
    _require(raw.get("schema") == SILVER_GT_SCHEMA, "unexpected Silver-GT schema")
    _require(raw.get("silver_gt_version") == SILVER_GT_VERSION, "unexpected Silver-GT version")
    flags = raw.get("flags", {})
    _require(
        flags == {"silver_gt": True, "engineering_gt": True, "official_gt": False},
        "Silver GT must remain explicitly non-official",
    )
    query_id = str(raw.get("query_id", ""))
    query_number = int(raw.get("query_number", 0))
    _require(query_id == f"q{query_number}" and 1 <= query_number <= 30, "query identity mismatch")
    query_type = str(raw.get("query_type", ""))
    _require(query_type in {"KIS", "QA", "TRAKE"}, f"unsupported query type for {query_id}")
    confidence = str(raw.get("confidence", ""))
    _require(confidence in CONFIDENCE_WEIGHTS, f"unsupported confidence for {query_id}")
    weight = float(raw.get("confidence_weight", -1))
    _require(
        math.isclose(weight, CONFIDENCE_WEIGHTS[confidence]),
        f"confidence weight mismatch for {query_id}",
    )
    split = str(raw.get("split", ""))
    _require(split in {"dev", "holdout"}, f"invalid split for {query_id}")
    reference = raw.get("reference", {})
    _require(bool(reference.get("video_id")), f"missing reference video for {query_id}")
    if query_type == "TRAKE":
        raw_tuple = tuple(int(value) for value in reference.get("raw_frame_tuple", ()))
        mapped_tuple = tuple(reference.get("official_mapped_tuple", ()))
        _require(
            len(raw_tuple) == 4 == len(mapped_tuple),
            f"TRAKE tuple must contain four frames for {query_id}",
        )
        _require(
            all(left < right for left, right in zip(raw_tuple, raw_tuple[1:])),
            f"TRAKE raw tuple must be monotonic for {query_id}",
        )
        mapped_frames = tuple(int(item["frame_idx"]) for item in mapped_tuple)
        _require(
            all(left < right for left, right in zip(mapped_frames, mapped_frames[1:])),
            f"TRAKE mapped tuple must be monotonic for {query_id}",
        )
    else:
        raw_frame = int(reference.get("raw_frame_idx", -1))
        mapped_frame = int(reference.get("official_mapped_frame_idx", -1))
        _require(raw_frame >= 0 and mapped_frame >= 0, f"missing frame reference for {query_id}")
        _require(
            int(reference.get("delta_from_raw", -1)) == abs(raw_frame - mapped_frame),
            f"mapping delta mismatch for {query_id}",
        )
        if query_type == "QA":
            _require(
                bool(str(reference.get("answer", "")).strip()), f"missing QA answer for {query_id}"
            )
    source = raw.get("source_submission", {})
    _require(source.get("label") == "TEAM_14_8_SUBMISSION", f"wrong source label for {query_id}")
    _require(len(str(source.get("csv_sha256", ""))) == 64, f"missing source hash for {query_id}")
    return SilverGtRecord(
        query_id=query_id,
        query_number=query_number,
        query_type=query_type,
        query=raw.get("query", {}),
        reference=reference,
        confidence=confidence,
        confidence_weight=weight,
        confidence_rationale=str(raw.get("confidence_rationale", "")),
        failure_classes=tuple(str(value) for value in raw.get("failure_classes", ())),
        split=split,
        source_submission=source,
        raw=raw,
    )


def load_silver_gt(path: str | Path, *, split: str | None = None) -> tuple[SilverGtRecord, ...]:
    records: list[SilverGtRecord] = []
    with Path(path).open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                record = _validate_record(json.loads(line))
            except (json.JSONDecodeError, SilverGtError, TypeError, ValueError) as exc:
                raise SilverGtError(f"invalid Silver-GT line {line_number}: {exc}") from exc
            records.append(record)
    ids = tuple(record.query_id for record in records)
    _require(len(ids) == len(set(ids)), "duplicate query id in Silver GT")
    if set(ids) == {f"q{value}" for value in range(1, 31)}:
        actual_dev = tuple(record.query_id for record in records if record.split == "dev")
        actual_holdout = tuple(record.query_id for record in records if record.split == "holdout")
        _require(actual_dev == DEV_QUERY_IDS, "frozen dev split drifted")
        _require(actual_holdout == HOLDOUT_QUERY_IDS, "frozen holdout split drifted")
    if split is not None:
        _require(split in {"dev", "holdout"}, "split must be dev or holdout")
        records = [record for record in records if record.split == split]
    return tuple(records)


def split_query_ids(records: Sequence[SilverGtRecord]) -> tuple[tuple[str, ...], tuple[str, ...]]:
    return (
        tuple(record.query_id for record in records if record.split == "dev"),
        tuple(record.query_id for record in records if record.split == "holdout"),
    )


def _candidate_rank(
    candidates: Sequence[Mapping[str, Any]],
    *,
    video_id: str,
    frame_ids: frozenset[int] | None = None,
) -> int | None:
    for default_rank, candidate in enumerate(candidates, start=1):
        if str(candidate.get("video_id", "")) != video_id:
            continue
        if frame_ids is not None and int(candidate.get("frame_idx", -1)) not in frame_ids:
            continue
        return int(candidate.get("rank", default_rank))
    return None


def build_boundary_ledger(
    record: SilverGtRecord,
    snapshots: Iterable[StageSnapshot],
    *,
    major_rank_factor: float = 2.0,
    major_rank_floor: int = 5,
) -> Mapping[str, Any]:
    """Locate the first observed video/frame loss and material rank regression.

    Missing stages remain ``UNKNOWN``.  An explicitly observed empty stage is a
    real absence, preventing incomplete instrumentation from being called a
    retrieval failure.
    """

    by_stage: dict[str, StageSnapshot] = {}
    for snapshot in snapshots:
        _require(snapshot.stage in STAGE_ORDER, f"unknown boundary stage {snapshot.stage}")
        _require(snapshot.stage not in by_stage, f"duplicate boundary stage {snapshot.stage}")
        by_stage[snapshot.stage] = snapshot
    frame_ids = frozenset(record.mapped_frame_ids)
    stages: list[dict[str, Any]] = []
    first_video_loss: str | None = None
    first_frame_loss: str | None = None
    first_rank_regression: str | None = None
    video_seen = False
    frame_seen = False
    previous_frame_rank: int | None = None
    for stage in STAGE_ORDER:
        snapshot = by_stage.get(stage)
        if snapshot is None:
            stages.append(
                {"stage": stage, "observed": False, "video_rank": None, "frame_rank": None}
            )
            continue
        video_rank = (
            _candidate_rank(snapshot.candidates, video_id=record.video_id)
            if snapshot.tracks_video
            else None
        )
        frame_rank = (
            _candidate_rank(snapshot.candidates, video_id=record.video_id, frame_ids=frame_ids)
            if snapshot.tracks_frame
            else None
        )
        if (
            snapshot.loss_boundary
            and snapshot.tracks_video
            and video_seen
            and video_rank is None
            and first_video_loss is None
        ):
            first_video_loss = stage
        if (
            snapshot.loss_boundary
            and snapshot.tracks_frame
            and frame_seen
            and frame_rank is None
            and first_frame_loss is None
        ):
            first_frame_loss = stage
        if video_rank is not None:
            video_seen = True
        if frame_rank is not None:
            frame_seen = True
            if previous_frame_rank is not None:
                threshold = max(
                    previous_frame_rank + major_rank_floor,
                    math.ceil(previous_frame_rank * major_rank_factor),
                )
                if frame_rank >= threshold and first_rank_regression is None:
                    first_rank_regression = stage
            previous_frame_rank = frame_rank
        stages.append(
            {
                "stage": stage,
                "observed": True,
                "tracks_video": snapshot.tracks_video,
                "tracks_frame": snapshot.tracks_frame,
                "candidate_count": len(snapshot.candidates),
                "video_rank": video_rank,
                "frame_rank": frame_rank,
            }
        )
    raw_observed = [by_stage[name] for name in STAGE_ORDER[:3] if name in by_stage]
    if len(raw_observed) == 3 and all(
        _candidate_rank(item.candidates, video_id=record.video_id) is None for item in raw_observed
    ):
        taxonomy = "RAW_RETRIEVAL_MISS"
    elif first_video_loss is not None:
        taxonomy = f"VIDEO_LOSS_AT_{first_video_loss.upper()}"
    elif first_frame_loss is not None:
        taxonomy = f"FRAME_LOSS_AT_{first_frame_loss.upper()}"
    elif first_rank_regression is not None:
        taxonomy = f"RANK_REGRESSION_AT_{first_rank_regression.upper()}"
    elif "x3_final" in by_stage:
        x3_rank = _candidate_rank(
            by_stage["x3_final"].candidates, video_id=record.video_id, frame_ids=frame_ids
        )
        taxonomy = "X3_BURY" if x3_rank is not None and x3_rank > 20 else "NO_MAJOR_LOSS"
    else:
        taxonomy = "UNKNOWN_INCOMPLETE_LEDGER"
    return {
        "schema": "aic.r2.boundary_ledger.v1",
        "query_id": record.query_id,
        "reference_video_id": record.video_id,
        "reference_mapped_frames": list(record.mapped_frame_ids),
        "first_video_loss_stage": first_video_loss,
        "first_frame_loss_stage": first_frame_loss,
        "first_major_rank_regression_stage": first_rank_regression,
        "failure_taxonomy": taxonomy,
        "stages": stages,
    }


def ranking_metrics(
    records: Sequence[SilverGtRecord],
    ranked: Mapping[str, Sequence[Mapping[str, Any]]],
    *,
    shot_map: Mapping[tuple[str, int], int] | None = None,
) -> Mapping[str, float | int | None]:
    """Compute video/frame recall and mapped-frame distance over supplied rows."""

    counts = {f"video_at_{cut}": 0 for cut in (1, 5, 10)} | {
        f"frame_at_{cut}": 0 for cut in (1, 5, 20, 50, 100)
    }
    deltas: list[int] = []
    same_shot_hits = 0
    same_shot_evaluated = 0
    evaluated = 0
    for record in records:
        candidates = ranked.get(record.query_id)
        if candidates is None:
            continue
        evaluated += 1
        video_rank = _candidate_rank(candidates, video_id=record.video_id)
        frame_rank = _candidate_rank(
            candidates, video_id=record.video_id, frame_ids=frozenset(record.mapped_frame_ids)
        )
        for cut in (1, 5, 10):
            counts[f"video_at_{cut}"] += int(video_rank is not None and video_rank <= cut)
        for cut in (1, 5, 20, 50, 100):
            counts[f"frame_at_{cut}"] += int(frame_rank is not None and frame_rank <= cut)
        query_deltas = [
            min(abs(int(candidate["frame_idx"]) - target) for target in record.mapped_frame_ids)
            for candidate in candidates
            if str(candidate.get("video_id", "")) == record.video_id
            and candidate.get("frame_idx") is not None
        ]
        if query_deltas:
            deltas.append(min(query_deltas))
        if shot_map is not None:
            target_shots = {
                shot_map[(record.video_id, frame_idx)]
                for frame_idx in record.mapped_frame_ids
                if (record.video_id, frame_idx) in shot_map
            }
            if target_shots:
                same_shot_evaluated += 1
                same_shot_hits += int(
                    any(
                        str(candidate.get("video_id", "")) == record.video_id
                        and candidate.get("frame_idx") is not None
                        and shot_map.get((record.video_id, int(candidate["frame_idx"])))
                        in target_shots
                        for candidate in candidates
                    )
                )
    result: dict[str, float | int | None] = {"evaluated_queries": evaluated}
    for name, value in counts.items():
        result[name] = value / evaluated if evaluated else None
    result["median_frame_delta"] = statistics.median(deltas) if deltas else None
    if deltas:
        ordered = sorted(deltas)
        result["p90_frame_delta"] = ordered[max(0, math.ceil(0.9 * len(ordered)) - 1)]
    else:
        result["p90_frame_delta"] = None
    result["same_shot_hit_rate"] = (
        same_shot_hits / same_shot_evaluated if same_shot_evaluated else None
    )
    return result
