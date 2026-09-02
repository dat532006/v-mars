"""Production gates for the reviewed Search V2 X3 A2 policy."""

from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path

import backend.aic.search_v2.localization as localization_module
from backend.aic.r2_frame_depth_calibration import BASELINE_5X1, replay_frame_depth_policy
from backend.aic.r2_paired_phase5 import _restore_checkpoint, canonical_json_bytes
from backend.aic.r2_x3_amendment import (
    _aggregate,
    _severe,
    _stage_metrics,
    build_current_x3_stage_ledger,
)
from backend.aic.search_v2.localization import (
    PHASE5_CONTEST_MAX_FRAMES_PER_CLUE,
    PHASE5_CONTEST_MAX_REFINEMENT_VIDEOS,
    PHASE5_MAX_ROWS_SCORED,
    STOP_X3_FALLBACK,
    select_final_slots,
)
from backend.aic.search_v2.x3_policy import (
    X3_A0_POLICY_ID,
    X3_A2_BEST_SOURCE_PREFIX_K,
    X3_A2_POLICY_ID,
    X3_PRODUCTION_POLICY_ID,
)
from backend.api.aic_models import AicSearchRequest
from backend.api.aic_workspace_models import SearchQueryRequest

ROOT = Path(".")
CHECKPOINT_ROOT = ROOT / "runs/r2-retrospective-phase5-paired-closeout-28of28"
FROZEN = ROOT / "runs/r2-x3-causal-amendment-ablation"


@lru_cache(maxsize=None)
def _checkpoint(query_id: str) -> dict:
    return json.loads((CHECKPOINT_ROOT / "neutral" / f"{query_id}.json").read_text("utf-8"))


@lru_cache(maxsize=None)
def _selection(query_id: str, policy_id: str):
    checkpoint = _checkpoint(query_id)
    _, outcome = replay_frame_depth_policy(checkpoint, BASELINE_5X1)
    restored = _restore_checkpoint(checkpoint)
    legacy, shot_map, official_n = restored[5], restored[7], restored[8]
    selection = select_final_slots(
        outcome.adjusted_localization,
        legacy,
        shot_map=shot_map,
        policy_id=policy_id,
    )
    return selection, outcome.adjusted_localization, legacy, shot_map, official_n


def _ranked_record(query_id: str, policy_id: str) -> list[dict]:
    selection, _, _, shot_map, official_n = _selection(query_id, policy_id)
    return [
        {
            "video_id": item.video_id,
            "frame_idx": int(item.frame_id),
            "official_n": official_n[(item.video_id, int(item.frame_id))],
            "shot_id": shot_map[(item.video_id, int(item.frame_id))],
            "rank": rank,
            "score": float(item.score),
            "arms": list(item.arms),
        }
        for rank, item in enumerate(selection.slots, start=1)
    ]


def _rank(query_id: str, video_id: str, frame_idx: int, policy_id: str) -> int | None:
    return next(
        (
            row["rank"]
            for row in _ranked_record(query_id, policy_id)
            if row["video_id"] == video_id and row["frame_idx"] == frame_idx
        ),
        None,
    )


def _reference_metrics(query_id: str) -> tuple[int | None, int | None, int | None]:
    result = json.loads((FROZEN / "paired_result.json").read_text("utf-8"))
    reference = next(row for row in result["query_rows"] if row["query_id"] == query_id)
    ranked = _ranked_record(query_id, X3_PRODUCTION_POLICY_ID)
    targets = tuple(int(value) for value in reference["reference_frames"])
    video_rows = [row for row in ranked if row["video_id"] == reference["reference_video"]]
    exact_rank = min(
        (row["rank"] for row in video_rows if row["frame_idx"] in targets), default=None
    )
    same_shot_rank = min(
        (row["rank"] for row in video_rows if row["shot_id"] == reference["reference_shot"]),
        default=None,
    )
    nearest_delta = min(
        (min(abs(row["frame_idx"] - target) for target in targets) for row in video_rows),
        default=None,
    )
    return exact_rank, same_shot_rank, nearest_delta


def test_production_policy_is_the_exact_reviewed_k10_identity() -> None:
    assert X3_PRODUCTION_POLICY_ID == X3_A2_POLICY_ID
    assert X3_A2_POLICY_ID == "search-v2-x3-best-source-prefix-k10-v1"
    assert X3_A2_BEST_SOURCE_PREFIX_K == 10
    assert X3_A0_POLICY_ID == "search-v2-x3-current-a0-v1"


def test_all_28_production_a2_rankings_match_the_reviewed_a2_bytes() -> None:
    index = json.loads((CHECKPOINT_ROOT / "neutral_checkpoint_index.json").read_text("utf-8"))
    for query_id in index["expected_query_ids"]:
        selection = _selection(query_id, X3_PRODUCTION_POLICY_ID)[0]
        frozen = json.loads(
            (
                FROZEN / "replays/a2_best_source_prefix_protection_k10/run-1" / f"{query_id}.json"
            ).read_text("utf-8")
        )
        assert selection.policy_id == X3_A2_POLICY_ID
        assert selection.fallback_used is False
        assert canonical_json_bytes(_ranked_record(query_id, X3_PRODUCTION_POLICY_ID)) == (
            canonical_json_bytes(frozen["ranked"])
        )


def test_recomputed_production_metrics_match_the_reviewed_aggregate() -> None:
    reviewed = json.loads((FROZEN / "paired_result.json").read_text("utf-8"))
    rows = []
    distinct_shots = 0
    severe_regressions = 0
    for reference in reviewed["query_rows"]:
        query_id = reference["query_id"]
        production_ranked = _ranked_record(query_id, X3_PRODUCTION_POLICY_ID)
        a0_ranked = _ranked_record(query_id, X3_A0_POLICY_ID)
        target_frames = tuple(int(value) for value in reference["reference_frames"])
        scoring_kwargs = {
            "video_id": reference["reference_video"],
            "target_frames": target_frames,
            "target_shot": int(reference["reference_shot"]),
            "rank_key": "rank",
        }
        production_metrics = _stage_metrics(production_ranked, **scoring_kwargs)
        a0_metrics = _stage_metrics(a0_ranked, **scoring_kwargs)
        rows.append({"policies": {X3_PRODUCTION_POLICY_ID: production_metrics}})
        severe_regressions += int(_severe(a0_metrics, production_metrics))
        distinct_shots += len({(row["video_id"], row["shot_id"]) for row in production_ranked})

    aggregate = _aggregate(rows, X3_PRODUCTION_POLICY_ID)
    assert aggregate == reviewed["metrics"]["A2_BEST_SOURCE_PREFIX_PROTECTION_K10"]
    assert aggregate == {
        "reference_video_hit": 27,
        "top1": 1,
        "top5": 5,
        "top20": 6,
        "top50": 9,
        "top100": 13,
        "same_shot_hit": 19,
        "same_shot_top1": 3,
        "same_shot_top5": 7,
        "same_shot_top20": 10,
        "same_shot_top50": 16,
        "same_shot_top100": 19,
        "median_same_shot_rank": 19,
        "median_frame_delta": 13,
        "p90_frame_delta": 422,
    }
    assert distinct_shots == 2566
    assert severe_regressions == 0


def test_production_a2_preserves_membership_identity_and_bounds_for_all_28() -> None:
    index = json.loads((CHECKPOINT_ROOT / "neutral_checkpoint_index.json").read_text("utf-8"))
    for query_id in index["expected_query_ids"]:
        a0 = _ranked_record(query_id, X3_A0_POLICY_ID)
        a2 = _ranked_record(query_id, X3_PRODUCTION_POLICY_ID)
        a0_ids = {(row["video_id"], row["frame_idx"]) for row in a0}
        a2_ids = {(row["video_id"], row["frame_idx"]) for row in a2}
        official_ids = {
            (row["video_id"], row["official_n"], row["frame_idx"], row["shot_id"]) for row in a2
        }
        assert len(a2) == len(a2_ids) == len(official_ids) == 100
        assert a2_ids == a0_ids
        assert any("legacy_fused" in row["arms"] for row in a2)


def test_generic_best_source_rank_protection_is_ordered_and_not_label_driven() -> None:
    index = json.loads((CHECKPOINT_ROOT / "neutral_checkpoint_index.json").read_text("utf-8"))
    protected_total = 0
    for query_id in index["expected_query_ids"]:
        selection, adjusted, legacy, shot_map, official_n = _selection(
            query_id, X3_PRODUCTION_POLICY_ID
        )
        ledger = build_current_x3_stage_ledger(
            adjusted,
            legacy,
            shot_map=shot_map,
            official_n=official_n,
        )
        baseline_rrf_rank = {
            (row["video_id"], row["frame_idx"]): row["rrf_rank"] for row in ledger["candidates"]
        }
        best_source_rank = {
            (row["video_id"], row["frame_idx"]): row["best_source_rank"]
            for row in ledger["candidates"]
        }
        expected = sorted(
            (
                identity
                for identity, rank in best_source_rank.items()
                if rank <= X3_A2_BEST_SOURCE_PREFIX_K and baseline_rrf_rank[identity] is not None
            ),
            key=lambda identity: (best_source_rank[identity], baseline_rrf_rank[identity]),
        )
        actual = [(item.video_id, int(item.frame_id)) for item in selection.slots[: len(expected)]]
        assert actual == expected
        protected_total += len(expected)
    assert protected_total == 433


def test_hard_anchors_and_reviewed_regression_guards_hold_on_production_policy() -> None:
    assert _rank("q4", "L30_V072", 700, X3_A0_POLICY_ID) == 100
    assert _rank("q4", "L30_V072", 700, X3_PRODUCTION_POLICY_ID) == 3
    assert _rank("q26", "L25_V062", 13950, X3_A0_POLICY_ID) == 96
    assert _rank("q26", "L25_V062", 13950, X3_PRODUCTION_POLICY_ID) == 13
    assert _reference_metrics("q11") == (26, 26, 0)
    assert _reference_metrics("q28") == (2, 2, 0)
    assert _reference_metrics("q24") == (None, 83, 352)
    assert _reference_metrics("q2") == (None, 28, 60)
    assert _reference_metrics("q23") == (24, 24, 0)
    assert _reference_metrics("q1") == (92, 19, 0)
    assert _reference_metrics("q29") == (None, 37, 25)


def test_production_a2_runs_seeded_shot_diversity_on_the_tail(monkeypatch) -> None:
    called = False
    real = localization_module._x3_diversify_tail

    def spy(protected, tail, *, shot_map):
        nonlocal called
        called = True
        return real(protected, tail, shot_map=shot_map)

    monkeypatch.setattr(localization_module, "_x3_diversify_tail", spy)
    checkpoint = _checkpoint("q4")
    _, outcome = replay_frame_depth_policy(checkpoint, BASELINE_5X1)
    restored = _restore_checkpoint(checkpoint)
    selected = select_final_slots(
        outcome.adjusted_localization,
        restored[5],
        shot_map=restored[7],
        policy_id=X3_PRODUCTION_POLICY_ID,
    )
    assert called is True
    assert selected.fallback_used is False


def test_production_a2_failures_return_the_exact_authorized_legacy_prefix(monkeypatch) -> None:
    _, adjusted, legacy, shot_map, _ = _selection("q4", X3_PRODUCTION_POLICY_ID)
    cases = (
        (adjusted, legacy[:10], shot_map, 100),
        (adjusted, legacy, None, 100),
        (object(), legacy, shot_map, 100),
        (adjusted, legacy, shot_map, 99),
    )
    for candidate, baseline, shots, top in cases:
        selected = select_final_slots(
            candidate,
            baseline,
            shot_map=shots,
            top=top,
            policy_id=X3_PRODUCTION_POLICY_ID,
        )
        assert selected.fallback_used is True
        assert selected.slots == tuple(baseline[:top])
        assert STOP_X3_FALLBACK in selected.stop_reasons

    monkeypatch.setattr(
        localization_module,
        "_x3_diversify_tail",
        lambda protected, tail, *, shot_map: [protected[0]] * 100,
    )
    duplicate = select_final_slots(
        adjusted,
        legacy,
        shot_map=shot_map,
        policy_id=X3_PRODUCTION_POLICY_ID,
    )
    assert duplicate.fallback_used is True
    assert duplicate.slots == tuple(legacy[:100])


def test_a0_is_an_explicit_exact_rollback_policy() -> None:
    frozen = json.loads((FROZEN / "replays/a0_current_x3/run-1/q4.json").read_text("utf-8"))
    selected = _selection("q4", X3_A0_POLICY_ID)[0]
    assert selected.policy_id == X3_A0_POLICY_ID
    assert selected.fallback_used is False
    assert canonical_json_bytes(_ranked_record("q4", X3_A0_POLICY_ID)) == canonical_json_bytes(
        frozen["ranked"]
    )


def test_promotion_scope_keeps_defaults_phase5_service_trake_and_qa_unchanged() -> None:
    assert AicSearchRequest.model_fields["experimental_search_v2"].default is False
    assert SearchQueryRequest.model_fields["experimental_search_v2"].default is False
    assert PHASE5_CONTEST_MAX_REFINEMENT_VIDEOS == 5
    assert PHASE5_CONTEST_MAX_FRAMES_PER_CLUE == 1
    assert PHASE5_MAX_ROWS_SCORED == 9480

    service = (ROOT / "backend/aic/service.py").read_bytes()
    assert hashlib.sha256(service).hexdigest() == (
        "096b761e3bad4b2d28788fcbe2fc80915ed836c41d7ffe468a586ef678786597"
    )
    frontend = (ROOT / "frontend/src/aic/screens/ReviewScreen.tsx").read_text("utf-8")
    assert "const [searchV2, setSearchV2] = useState(false);" in frontend
    assert 'searchV2 && query.query_type !== "trake"' in frontend
    workspace = (ROOT / "backend/api/aic_workspace_routes.py").read_text("utf-8")
    assert "def set_answer(" in workspace


def test_production_modules_have_no_r2_label_or_identity_specific_runtime_logic() -> None:
    sources = "\n".join(
        path.read_text("utf-8").lower()
        for path in (
            ROOT / "backend/aic/search_v2/localization.py",
            ROOT / "backend/aic/search_v2/x3_policy.py",
        )
    )
    for forbidden in (
        "silver",
        "q4",
        "q26",
        "l30_v072",
        "l25_v062",
        "r2_x3_amendment",
        "query_hash",
    ):
        assert forbidden not in sources
