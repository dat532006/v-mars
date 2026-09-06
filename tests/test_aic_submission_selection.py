"""Submission Selection Layer V2 contracts independent of retrieval."""

from __future__ import annotations

from copy import deepcopy
from zipfile import ZipFile

import pytest
from fastapi import HTTPException

from backend.aic import submission_selection as selection
from backend.aic import workspace as ws
from backend.aic.scoring import KISAnswer
from backend.aic.submission import export_answers_aic_official
from backend.api.aic_workspace_routes import (
    _assert_attempt_three_trake_valid,
    _assert_attempt_two_policy,
    _attempt_state_diff,
    _freeze_selection_snapshot,
)


def _slot(rank: int, *, frame: int | None = None, video: str = "L21_V001", **extra) -> dict:
    frame = frame if frame is not None else 1000 + rank
    return {
        "rank": rank,
        "originalRank": rank,
        "video_id": video,
        "frame_id": frame,
        "frame_ids": [frame],
        "removed": False,
        "machine": {"videoId": video, "frameId": frame, "frameIds": [frame]},
        **extra,
    }


def _policy(mode: str, depth: int, fallback: bool = False) -> dict:
    return {
        "mode": mode,
        "depth": depth,
        "fill_with_machine_fallback": fallback,
    }


def _compose(
    slots: list[dict],
    selected: list[int],
    mode: str,
    depth: int = 100,
    fallback: bool = False,
    query_type: str = "kis",
) -> selection.Composition:
    return selection.compose_submission(
        query_type=query_type,
        slots=slots,
        selected_original_ranks=selected,
        policy=_policy(mode, depth, fallback),
    )


@pytest.mark.parametrize("depth", [1, 5, 10, 20, 50, 100, 17])
def test_top_n_supports_every_required_variable_depth(depth: int) -> None:
    composed = _compose([_slot(rank) for rank in range(1, 101)], [], selection.TOP_N, depth)
    assert len(composed.rows) == depth
    assert [row.submission_rank for row in composed.rows] == list(range(1, depth + 1))


@pytest.mark.parametrize("depth", [0, 101])
def test_depth_outside_one_to_one_hundred_is_blocked(depth: int) -> None:
    with pytest.raises(selection.SelectionError, match="1..100"):
        _compose([_slot(1)], [], selection.TOP_N, depth)


def test_selected_only_packs_exactly_the_three_operator_rows() -> None:
    composed = _compose(
        [_slot(rank) for rank in range(1, 21)],
        [17, 4, 1],
        selection.SELECTED_ONLY,
    )
    assert [row.machine_rank for row in composed.rows] == [17, 4, 1]
    assert [row.submission_rank for row in composed.rows] == [1, 2, 3]


def test_human_first_fills_sixteen_machine_rows_without_reordering_humans() -> None:
    composed = _compose(
        [_slot(rank) for rank in range(1, 101)],
        [17, 8, 4, 2],
        selection.HUMAN_FIRST_WITH_OPTIONAL_MACHINE_TAIL,
        20,
        True,
    )
    assert [row.machine_rank for row in composed.rows[:4]] == [17, 8, 4, 2]
    assert len(composed.rows) == 20
    assert sum(row.selection_source == "machine" for row in composed.rows) == 16


def test_human_first_without_fallback_is_exactly_the_human_list() -> None:
    composed = _compose(
        [_slot(rank) for rank in range(1, 30)],
        [17, 8, 4, 2],
        selection.HUMAN_FIRST_WITH_OPTIONAL_MACHINE_TAIL,
        20,
        False,
    )
    assert [row.machine_rank for row in composed.rows] == [17, 8, 4, 2]


def test_machine_rank_seventeen_remains_evidence_at_submission_rank_one() -> None:
    slot = _slot(17)
    composed = _compose([slot], [17], selection.SELECTED_ONLY)
    assert composed.rows[0].submission_rank == 1
    assert composed.rows[0].machine_rank == 17
    assert slot["originalRank"] == 17


def test_duplicate_effective_identity_is_removed_and_reported_with_ranks() -> None:
    composed = _compose(
        [_slot(1, frame=100), _slot(2, frame=100)],
        [1, 2],
        selection.SELECTED_ONLY,
    )
    assert len(composed.rows) == 1
    assert composed.errors[0]["code"] == "DUPLICATE_CANDIDATE"
    assert composed.errors[0]["identity"] == "L21_V001:100"
    assert composed.errors[0]["affected_ranks"] == [1, 2]


def test_machine_fallback_duplicate_is_skipped_but_not_silently_ready() -> None:
    composed = _compose(
        [_slot(1, frame=100), _slot(2, frame=100), _slot(3, frame=300)],
        [],
        selection.TOP_N,
        3,
        True,
    )
    assert [row.identity for row in composed.rows] == [
        ("L21_V001", (100,)),
        ("L21_V001", (300,)),
    ]
    assert composed.warnings[0]["code"] == "DUPLICATE_CANDIDATE"
    assert composed.preview()["ready"] is False


@pytest.mark.parametrize(
    "mode",
    [selection.TOP_N, selection.HUMAN_FIRST_WITH_OPTIONAL_MACHINE_TAIL],
)
def test_selected_carrier_is_skipped_by_machine_fallback_without_self_collision(
    mode: str,
) -> None:
    composed = _compose(
        [_slot(rank) for rank in range(1, 101)],
        [17],
        mode,
        100,
        True,
    )

    assert len(composed.rows) == 100
    assert [row.machine_rank for row in composed.rows].count(17) == 1
    assert composed.preview()["ready"] is True
    assert composed.blocking_issues == ()


def test_mixed_mapped_and_intermediate_preserves_attestation_and_actual_frame() -> None:
    attestation = {"decoder_ordinal": 1075, "pixel_sha256": "trusted"}
    intermediate = _slot(
        2,
        frame=1074,
        approvedFrameId=1075,
        approvedVideoId="L24_V035",
        approvalSource="decoded_manual",
        pickedFrame=True,
        pickedFrameIds=[1075],
        videoBackedProvenance=attestation,
    )
    composed = _compose([_slot(1), intermediate], [1, 2], selection.SELECTED_ONLY)
    assert [row.preview()["frame_kind"] for row in composed.rows] == [
        "MAP_KEYFRAME",
        "VIDEO_BACKED_INTERMEDIATE",
    ]
    assert composed.rows[1].identity == ("L24_V035", (1075,))
    assert composed.rows[1].slot["videoBackedProvenance"] == attestation


def test_safe_policy_checks_only_final_submission_rows() -> None:
    workspace = ws.Workspace(workspace_id="ws-selection")
    query = ws.RoundQuery(
        query_id="q1",
        query_type="kis",
        locked=True,
        slots=[
            _slot(1),
            _slot(
                2,
                approvedFrameId=1003,
                approvalSource="decoded_manual",
                pickedFrame=True,
                pickedFrameIds=[1003],
            ),
        ],
        selected_for_submission=[1],
        submission_policy_override=_policy(selection.SELECTED_ONLY, 100),
    )
    composed = ws.compose_query_submission(workspace, query)
    assert ws.query_blockers(query, mapped_only=True, submission_rows=composed.slots) == []
    query.selected_for_submission = [2]
    composed = ws.compose_query_submission(workspace, query)
    assert [
        blocker.code
        for blocker in ws.query_blockers(query, mapped_only=True, submission_rows=composed.slots)
    ] == ["mapped_only"]


def test_trake_identity_is_the_whole_tuple_and_cardinality_is_preserved() -> None:
    slots = [
        _slot(1, frame_ids=[100, 200, 300]),
        _slot(2, frame_ids=[100, 200, 301]),
    ]
    composed = _compose(slots, [1, 2], selection.SELECTED_ONLY, query_type="trake")
    assert len(composed.rows) == 2
    assert composed.rows[0].identity == ("L21_V001", (100, 200, 300))


def test_zero_selected_rows_is_a_final_blocker() -> None:
    composed = _compose([_slot(1)], [], selection.SELECTED_ONLY)
    assert composed.preview()["ready"] is False
    assert [error["code"] for error in composed.errors] == ["ZERO_SUBMISSION_ROWS"]


def test_legacy_reviewed_order_migrates_to_selected_only_without_machine_rewrite() -> None:
    query = ws.RoundQuery(
        query_id="q1",
        query_type="kis",
        slots=[_slot(17), _slot(1), _slot(4, removed=True)],
        human_touched=True,
    )
    raw = query.to_dict()
    for key in (
        "selected_for_submission",
        "submission_policy_override",
        "submission_selection_explicit",
    ):
        raw.pop(key)
    loaded = ws.RoundQuery.from_dict(raw)
    assert loaded.selected_for_submission == [17, 1]
    assert loaded.submission_policy_override["mode"] == selection.SELECTED_ONLY
    assert [slot["originalRank"] for slot in loaded.slots] == [17, 1, 4]


def test_legacy_untouched_query_keeps_machine_top_one_hundred_default() -> None:
    workspace = ws.Workspace(workspace_id="ws-legacy")
    raw = workspace.to_dict()
    raw.pop("submission_policy")
    query = ws.RoundQuery(
        query_id="q1",
        query_type="kis",
        locked=True,
        slots=[_slot(rank) for rank in range(1, 101)],
    ).to_dict()
    for key in (
        "selected_for_submission",
        "submission_policy_override",
        "submission_selection_explicit",
    ):
        query.pop(key)
    raw["queries"] = [query]
    loaded = ws.Workspace.from_dict(raw)
    composed = ws.compose_query_submission(loaded, loaded.queries["q1"])
    assert loaded.queries["q1"].selected_for_submission == []
    assert len(composed.rows) == 100


def test_freeze_snapshot_captures_policy_order_provenance_and_answer() -> None:
    workspace = ws.Workspace(workspace_id="ws-freeze")
    query = ws.RoundQuery(
        query_id="q1",
        query_type="qa",
        locked=True,
        lock={"snapshot_id": "snapshot"},
        slots=[_slot(1), _slot(2)],
        selected_for_submission=[2, 1],
        submission_policy_override=_policy(selection.SELECTED_ONLY, 100),
        answer="forty two",
    )
    workspace.queries[query.query_id] = query
    frozen = _freeze_selection_snapshot(workspace, [query])["q1"]
    assert frozen["selected_for_submission"] == [2, 1]
    assert [row["machine_rank"] for row in frozen["rows"]] == [2, 1]
    assert frozen["answer"] == "forty two"
    assert frozen["mode"] == selection.SELECTED_ONLY


def test_composer_never_mutates_the_review_or_machine_pool() -> None:
    slots = [_slot(rank) for rank in range(1, 5)]
    before = deepcopy(slots)
    _compose(slots, [4, 1], selection.TOP_N, 3, True)
    assert slots == before


def _attempt_query(
    rows: list[tuple[int, str, list[int], str]],
    *,
    selected: list[int],
    mode: str = selection.SELECTED_ONLY,
    depth: int = 100,
    fallback: bool = False,
) -> dict:
    return {
        "type": "qa",
        "selection": {
            "mode": mode,
            "depth": depth,
            "fill_with_machine_fallback": fallback,
            "selected_for_submission": selected,
        },
        "rows": [
            {
                "rank": rank,
                "video_id": video,
                "frame_ids": frames,
                "answer_text": answer,
            }
            for rank, video, frames, answer in rows
        ],
    }


def test_attempt_state_diff_detects_every_selection_dimension() -> None:
    baseline = {
        "q1": _attempt_query(
            [(1, "V1", [10], "old"), (2, "V2", [20], "old")],
            selected=[1, 2],
        )
    }
    current = {
        "q1": _attempt_query(
            [(1, "V3", [30], "new")],
            selected=[3],
            mode=selection.HUMAN_FIRST_WITH_OPTIONAL_MACHINE_TAIL,
            depth=5,
            fallback=True,
        )
    }

    changes = {entry["change"] for entry in _attempt_state_diff(baseline, current)}
    assert {
        "selection_mode",
        "selection_depth",
        "machine_fallback",
        "selection_membership",
        "row_count",
        "row_membership",
        "video",
        "frame_identity",
        "answer",
    } <= changes


def test_attempt_state_diff_detects_submission_rank_reorder() -> None:
    baseline = {
        "q1": _attempt_query(
            [(1, "V1", [10], "answer"), (2, "V2", [20], "answer")],
            selected=[1, 2],
        )
    }
    current = {
        "q1": _attempt_query(
            [(1, "V2", [20], "answer"), (2, "V1", [10], "answer")],
            selected=[2, 1],
        )
    }

    changes = _attempt_state_diff(baseline, current)
    assert any(entry["change"] == "selection_order" for entry in changes)
    assert sum(entry["change"] == "rank" for entry in changes) == 2


def _attempt_two_snapshots(changed_queries: int, total: int | None = None) -> tuple[dict, dict]:
    size = changed_queries if total is None else total
    baseline: dict[str, dict] = {}
    current: dict[str, dict] = {}
    for index in range(size):
        query_id = f"q{index}"
        base_row = {
            "rank": 1,
            "machine_rank": 1,
            "selection_source": "human",
            "video_id": f"L21_V{index:03d}",
            "frame_ids": [100],
            "answer_text": "",
            "frame_kind": "MAP_KEYFRAME",
            "has_intermediate_attestation": False,
        }
        next_row = deepcopy(base_row)
        if index < changed_queries:
            next_row.update(
                frame_ids=[101],
                frame_kind="VIDEO_BACKED_INTERMEDIATE",
                has_intermediate_attestation=True,
            )
        selection_state = {
            "mode": selection.SELECTED_ONLY,
            "depth": 100,
            "fill_with_machine_fallback": False,
            "selected_for_submission": [1],
        }
        baseline[query_id] = {
            "type": "kis",
            "selection": deepcopy(selection_state),
            "rows": [base_row],
        }
        current[query_id] = {
            "type": "kis",
            "selection": deepcopy(selection_state),
            "rows": [next_row],
        }
    return baseline, current


@pytest.mark.parametrize("changed_queries", [1, 5, 6, 12])
def test_attempt_two_has_no_fixed_maximum_for_valid_kis_qa_changes(
    changed_queries: int,
) -> None:
    baseline, current = _attempt_two_snapshots(changed_queries)
    assert len(_assert_attempt_two_policy(baseline, current)) == changed_queries


def test_attempt_two_requires_at_least_one_improvement() -> None:
    baseline, current = _attempt_two_snapshots(0, total=1)
    with pytest.raises(HTTPException, match="at least one"):
        _assert_attempt_two_policy(baseline, current)


def test_attempt_two_blocks_an_unattested_intermediate() -> None:
    baseline, current = _attempt_two_snapshots(1)
    current["q0"]["rows"][0]["has_intermediate_attestation"] = False
    with pytest.raises(HTTPException, match="no attestation"):
        _assert_attempt_two_policy(baseline, current)


def _trake_attempt(frame_ids: list[int], *, kind: str = "MAP_KEYFRAME") -> dict:
    return {
        "trake": {
            "type": "trake",
            "selection": {
                "mode": selection.SELECTED_ONLY,
                "depth": 100,
                "fill_with_machine_fallback": False,
                "selected_for_submission": [1],
            },
            "rows": [
                {
                    "rank": 1,
                    "machine_rank": 1,
                    "selection_source": "human",
                    "video_id": "L21_V001",
                    "frame_ids": frame_ids,
                    "answer_text": "",
                    "frame_kind": kind,
                    "has_intermediate_attestation": kind != "MAP_KEYFRAME",
                }
            ],
        }
    }


def test_attempt_three_allows_operator_directed_valid_mapped_trake_change() -> None:
    _assert_attempt_three_trake_valid(_trake_attempt([1, 2, 3]), _trake_attempt([1, 2, 4]))


@pytest.mark.parametrize(
    ("frames", "message"),
    [([3, 2, 1], "temporal order"), ([1, 2], "2/3 events")],
)
def test_attempt_three_blocks_invalid_trake_tuple(frames: list[int], message: str) -> None:
    with pytest.raises(HTTPException, match=message):
        _assert_attempt_three_trake_valid(_trake_attempt([1, 2, 3]), _trake_attempt(frames))


def test_attempt_three_keeps_trake_mapped_only() -> None:
    with pytest.raises(HTTPException, match="mapped-only"):
        _assert_attempt_three_trake_valid(
            _trake_attempt([1, 2, 3]),
            _trake_attempt([1, 2, 4], kind="VIDEO_BACKED_INTERMEDIATE"),
        )


def test_attempt_three_requires_reviewed_selected_live_trake() -> None:
    query = ws.RoundQuery(
        query_id="trake",
        query_type="trake",
        locked=True,
        human_review_confirmed=False,
        in_pack=True,
        n_events=3,
    )
    workspace = ws.Workspace(workspace_id="ws-attempt-3", queries={"trake": query})
    with pytest.raises(HTTPException, match="locked, reviewed and selected"):
        _assert_attempt_three_trake_valid(
            _trake_attempt([1, 2, 3]),
            _trake_attempt([1, 2, 4]),
            workspace=workspace,
        )


def test_heterogeneous_official_zip_keeps_each_querys_exact_depth(tmp_path) -> None:
    depths = [1, 5, 10, 20, 50, 100]
    query_answers: dict[str, list[KISAnswer]] = {}
    query_types: dict[str, str] = {}
    filenames: dict[str, str] = {}
    for index, depth in enumerate(depths, start=1):
        query_id = f"q{index}"
        composed = _compose(
            [_slot(rank, video=f"L21_V{index:03d}") for rank in range(1, 101)],
            [],
            selection.TOP_N,
            depth,
        )
        query_answers[query_id] = [
            KISAnswer(row.identity[0], row.identity[1][0]) for row in composed.rows
        ]
        query_types[query_id] = "kis"
        filenames[query_id] = f"query-{index}-kis.csv"

    zip_path = tmp_path / "heterogeneous.zip"
    export_answers_aic_official(
        query_answers,
        query_types,
        tmp_path / "official",
        filenames=filenames,
        zip_path=zip_path,
    )

    with ZipFile(zip_path) as archive:
        for index, depth in enumerate(depths, start=1):
            payload = archive.read(f"submission/query-{index}-kis.csv")
            assert len(payload.decode("utf-8").splitlines()) == depth
