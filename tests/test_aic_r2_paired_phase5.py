"""Retrospective R2 paired Phase 5 checkpoint and scoring gates."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import pytest

from backend.aic.corpus import CorpusRow
from backend.aic.fusion import FusedItem
from backend.aic.r2_paired_phase5 import (
    BASELINE_5X1,
    CANDIDATE_10X1,
    PairedPhase5Error,
    build_neutral_checkpoint,
    canonical_json_bytes,
    canonical_sha256,
    policy_difference_only_max_videos,
    replay_policy,
    score_paired_outputs,
    validate_checkpoint_set,
    validate_neutral_checkpoint,
)
from backend.aic.search_v2.aggregation import aggregate_retrieval_bundle
from backend.aic.search_v2.localization import (
    RefinementRuns,
    TargetSelection,
    WithinVideoRun,
)
from backend.aic.search_v2.temporal import build_temporal_bundle
from backend.aic.service import WithinVideoCandidate
from tests.test_aic_search_v2_interfaces import Q12, _bundle, _ocr_one_to_many
from tests.test_aic_search_v2_localization import _target


def _neutral_checkpoint() -> dict:
    source = _bundle(Q12, ocr_runner=_ocr_one_to_many)
    aggregation = aggregate_retrieval_bundle(source)
    temporal = build_temporal_bundle(aggregation, source.evidence, clues=source.clues)
    target = _target(Q12, video_id="L21_V001")
    admitted = ("L21_V001",) + tuple(f"L21_V{index:03d}" for index in range(2, 11))
    selection = TargetSelection(
        targets=(target,),
        stop_reasons=(),
        admitted_video_ids=admitted,
    )
    observed_rows = tuple(
        CorpusRow(
            row=index,
            video_id="L21_V001",
            n=index + 1,
            frame_idx=1000 + index,
            pts_time=float(index),
            shot_id=index // 3,
            batch_id="test",
        )
        for index in range(30)
    )
    observed = tuple(
        WithinVideoCandidate(row=row, score=1.0 - index / 100.0)
        for index, row in enumerate(observed_rows)
    )
    runs = RefinementRuns(
        runs=(
            WithinVideoRun(
                target=target,
                frames=(),
                observed_candidates=observed,
                rows_scored=len(observed),
                arm="arm2",
                truncated=True,
            ),
        ),
        rows_scored=len(observed),
        stop_reasons=("PHASE5_ROW_BUDGET_EXHAUSTED",),
        embedding_cache_diagnostics={"hits": 0, "misses": 1},
    )
    legacy_rows = {
        (f"L99_V{index // 20:03d}", 10000 + index): CorpusRow(
            row=1000 + index,
            video_id=f"L99_V{index // 20:03d}",
            n=index + 1,
            frame_idx=10000 + index,
            pts_time=float(index),
            shot_id=index,
            batch_id="test",
        )
        for index in range(100)
    }
    legacy = tuple(
        FusedItem(
            video_id=video_id,
            frame_id=str(frame_idx),
            score=1.0 / (index + 1),
            first_seen_rank0=index,
            arm_ranks=(("arm1", index),),
        )
        for index, (video_id, frame_idx) in enumerate(legacy_rows)
    )
    return build_neutral_checkpoint(
        query_id="q12",
        query_type="QA",
        source=source,
        aggregation=aggregation,
        temporal=temporal,
        selection=selection,
        full_runs=runs,
        legacy_fused=legacy,
        official_row_lookup=lambda video_id, frame_idx: legacy_rows.get((video_id, frame_idx)),
        metadata={"engine_head": "a" * 40},
        generation_cost={"rows_scored": len(observed)},
    )


def _recompute_checkpoint_digests(checkpoint: dict) -> None:
    checkpoint["official_identity_digest"] = canonical_sha256(checkpoint["official_identity_rows"])
    payload = dict(checkpoint)
    payload.pop("checkpoint_digest", None)
    checkpoint["checkpoint_digest"] = canonical_sha256(payload)


def test_neutral_checkpoint_is_complete_and_excludes_evaluation_labels() -> None:
    checkpoint = _neutral_checkpoint()
    gates = validate_neutral_checkpoint(checkpoint)
    assert all(gates.values())
    encoded = canonical_json_bytes(checkpoint)
    assert b'"reference"' not in encoded
    assert b'"silver_gt"' not in encoded
    assert b'"answer"' not in encoded


def test_neutral_checkpoint_rejects_embedded_label() -> None:
    checkpoint = _neutral_checkpoint()
    checkpoint["reference"] = {"video_id": "forbidden"}
    _recompute_checkpoint_digests(checkpoint)
    with pytest.raises(PairedPhase5Error, match="evaluation label"):
        validate_neutral_checkpoint(checkpoint)


def test_both_policies_replay_from_same_checkpoint_deterministically() -> None:
    checkpoint = _neutral_checkpoint()
    baseline_a, _ = replay_policy(checkpoint, BASELINE_5X1)
    baseline_b, _ = replay_policy(checkpoint, BASELINE_5X1)
    candidate_a, _ = replay_policy(checkpoint, CANDIDATE_10X1)
    candidate_b, _ = replay_policy(checkpoint, CANDIDATE_10X1)
    assert canonical_json_bytes(baseline_a) == canonical_json_bytes(baseline_b)
    assert canonical_json_bytes(candidate_a) == canonical_json_bytes(candidate_b)
    assert baseline_a["checkpoint_digest"] == candidate_a["checkpoint_digest"]
    assert policy_difference_only_max_videos()
    assert baseline_a["policy"]["max_refinement_videos"] == 5
    assert candidate_a["policy"]["max_refinement_videos"] == 10


def test_missing_query_invalidates_main_checkpoint_set() -> None:
    checkpoint = _neutral_checkpoint()
    with pytest.raises(PairedPhase5Error, match="missing queries"):
        validate_checkpoint_set({"q12": checkpoint}, ("q12", "q30"))


def test_missing_shot_id_fails_exact_x3_reconstruction() -> None:
    checkpoint = _neutral_checkpoint()
    checkpoint["official_identity_rows"][0]["shot_id"] = -1
    _recompute_checkpoint_digests(checkpoint)
    with pytest.raises(PairedPhase5Error, match="shot ID"):
        validate_neutral_checkpoint(checkpoint)


def test_replay_preserves_official_n_and_frame_identity() -> None:
    output, _ = replay_policy(_neutral_checkpoint(), BASELINE_5X1)
    assert len(output["ranked"]) == 100
    assert all(row["official_n"] >= 1 for row in output["ranked"])
    assert all(row["frame_idx"] >= 0 for row in output["ranked"])


@dataclass(frozen=True)
class _ScoreRecord:
    query_id: str
    query_type: str
    video_id: str
    mapped_frame_ids: tuple[int, ...]


def _output(query_id: str, frame_idx: int, *, rank: int = 1) -> dict:
    rows = [
        {
            "rank": index,
            "video_id": "L21_V001",
            "frame_idx": frame_idx if index == rank else 2000 + index,
            "official_n": index,
            "shot_id": 7 if index == rank else index,
        }
        for index in range(1, 101)
    ]
    return {"query_id": query_id, "ranked": rows}


def test_metric_scoring_is_deterministic_and_excludes_trake() -> None:
    records = (
        _ScoreRecord("q1", "KIS", "L21_V001", (1000,)),
        _ScoreRecord("q7", "QA", "L21_V001", (1000,)),
        _ScoreRecord("q8", "TRAKE", "L21_V009", (50, 60, 70, 80)),
    )
    baseline = {"q1": _output("q1", 1000, rank=5), "q7": _output("q7", 1000, rank=20)}
    candidate = {"q1": _output("q1", 1000, rank=1), "q7": _output("q7", 1000, rank=5)}
    first = score_paired_outputs(
        records,
        baseline,
        candidate,
        reference_shot_map={("L21_V001", 1000): 7},
    )
    second = score_paired_outputs(
        records,
        baseline,
        candidate,
        reference_shot_map={("L21_V001", 1000): 7},
    )
    assert canonical_json_bytes(first) == canonical_json_bytes(second)
    assert first["applicable_query_count"] == 2
    assert first["trake_control_query_ids"] == ["q8"]
    assert first["trake_status"] == "PHASE5_POLICY_NOT_APPLICABLE"


def test_old_invalid_holdout_is_preserved_and_not_reused() -> None:
    protocol = json.loads(
        Path("docs/Reports/Round2/data/r2_retrospective_paired_phase5_protocol_v2.json").read_text(
            encoding="utf-8"
        )
    )
    marker = json.loads(
        Path("runs/r2-silver-calibration/HOLDOUT_OPENED.json").read_text(encoding="utf-8")
    )
    assert protocol["old_holdout_status"] == "CONSUMED_INCOMPLETE"
    assert protocol["old_holdout_reused"] is False
    assert marker["status"] == "CONSUMED_INCOMPLETE"
    assert marker["comparison_valid"] is False


def test_q21_original_source_is_now_exactly_frozen() -> None:
    source = Path("docs/Reports/Round2/data/r2_query_sources/query-p2-21-trake.txt")
    expected = "6107b3d7259557bce1cf044d4b7b6671e51234e508f6286005148afd59872c9c"
    assert hashlib.sha256(source.read_bytes()).hexdigest() == expected
