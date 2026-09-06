"""The Round Workspace: persistence, the review gates, and what they refuse.

Two halves. The first is the module in isolation — does the state survive a
restart, does a corrupt file fail closed, is ``machine`` really immutable. The
second drives the HTTP surface against the same stub corpus the operator API
tests use, because a gate that only holds in a unit test is a gate the operator
never meets.
"""

from __future__ import annotations

import json
import threading
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.aic import provenance
from backend.aic import workspace as ws
from backend.aic.corpus import Corpus, CorpusRow, save_corpus
from backend.aic.ocr_provenance import ocr_provenance_digest
from backend.aic.service import AicSearchService, ArmSpec
from backend.api import aic_routes, aic_workspace_routes
from backend.api.aic_models import AicSearchV2Phase3
from scripts.aic_import_btc_package import build_rows


@pytest.fixture(autouse=True)
def workspace_root(tmp_path, monkeypatch):
    """Every test gets its own tree. Nothing here touches ``runs/workspaces``."""
    root = tmp_path / "workspaces"
    monkeypatch.setenv(ws.WORKSPACE_ROOT_ENV, str(root))
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    return root


def _slot(rank: int, video: str, frame: int, **extra) -> dict:
    """One review slot in the shape ``loadMachineSlots`` produces."""
    slot = {
        "rank": rank,
        "originalRank": rank,
        "video_id": video,
        "frame_id": frame,
        "frame_ids": [frame],
        "score": 1.0 / rank,
        "arms": ["arm1"],
        "arm_ranks": {"arm1": rank - 1},
        "n": rank,
        "pts_time": float(rank),
        "shot_id": rank,
        "title": "",
        "youtube_url": "",
        "thumbnail_url": "",
        "keyframe_path": "",
        "keyframe_url": "",
        "keyframe_available": False,
        "removed": False,
        "machine": {
            "frameId": frame,
            "frameIds": [frame],
            "n": rank,
            "ptsTime": float(rank),
            "keyframeUrl": "",
            "keyframePath": "",
            "keyframeAvailable": False,
        },
        "centerSuggestedFrameId": None,
        "centerSuggestedMeta": None,
        "approvedFrameId": None,
        "approvalSource": None,
        "collisionGroupId": None,
    }
    slot.update(extra)
    return slot


def _slot_from_result(result: dict) -> dict:
    """The exact shape ``loadMachineSlots`` creates from one API result."""

    return {
        **deepcopy(result),
        "originalRank": result["rank"],
        "removed": False,
        "machine": {
            "videoId": result["video_id"],
            "frameId": result["frame_id"],
            "frameIds": list(result["frame_ids"]),
            "n": result["n"],
            "ptsTime": result["pts_time"],
            "keyframeUrl": result["keyframe_url"],
            "keyframePath": result["keyframe_path"],
            "keyframeAvailable": result["keyframe_available"],
            "ocrEvidence": result.get("ocr_evidence"),
        },
        "centerSuggestedFrameId": result.get("center_suggested_frame_id"),
        "centerSuggestedMeta": (
            {
                "n": result.get("center_suggested_n"),
                "ptsTime": result.get("center_suggested_pts_time"),
                "keyframeUrl": result.get("center_suggested_keyframe_url", ""),
                "keyframePath": result.get("center_suggested_keyframe_path", ""),
            }
            if result.get("center_suggested_frame_id") is not None
            else None
        ),
        "approvedFrameId": None,
        "approvedVideoId": None,
        "approvalSource": None,
        "collisionGroupId": None,
    }


def _ocr_provenance() -> dict:
    return {
        "ocr_enabled": True,
        "ocr_gate_reason": "fixture gate",
        "ocr_gate_config": "aic-ocr-text-gate-v1",
        "ocr_detector_version": "fixture-ocr",
        "ocr_artifact_sha256": "a" * 64,
        "ocr_schema_version": 1,
        "ocr_artifact_complete": True,
        "ocr_score_config": "fixture-score-v1",
    }


def _ocr_evidence(video: str, frame: int) -> dict:
    provenance = _ocr_provenance()
    occurrences = [
        {
            "source_video_id": video,
            "source_n": 7,
            "resolved_frame_idx": frame,
            "ocr_rank": 1,
            "ocr_score": 0.75,
            "ocr_score_contribution": 0.2,
            "ocr_text": "official sign",
            "ocr_conf": 0.9,
            "ocr_n_boxes": 1,
            "selected_for_candidate_score": True,
        },
        {
            "source_video_id": video,
            "source_n": 8,
            "resolved_frame_idx": frame,
            "ocr_rank": 2,
            "ocr_score": 0.5,
            "ocr_score_contribution": 0.0,
            "ocr_text": "same final frame",
            "ocr_conf": 0.8,
            "ocr_n_boxes": 1,
            "selected_for_candidate_score": False,
        },
    ]
    return {
        "schema_version": 2,
        "candidate_video_id": video,
        "candidate_frame_idx": frame,
        "visual_score": 0.55,
        "ocr_score": 0.75,
        "ocr_score_contribution": 0.2,
        "ocr_text": "official sign",
        "ocr_conf": 0.9,
        "ocr_n_boxes": 1,
        "ocr_provenance_digest": ocr_provenance_digest(provenance),
        "occurrences": occurrences,
    }


def _locked_query(query_type: str = "kis", slots: list[dict] | None = None) -> ws.RoundQuery:
    query = ws.RoundQuery(query_id="query-p1-2-" + query_type, query_type=query_type)
    query.locked = True
    query.lock = {"snapshot_id": "snap-1", "degraded": False, "non_standard": False}
    query.slots = slots if slots is not None else [_slot(1, "L21_V001", 100)]
    return query


# --------------------------------------------------------------------------- #
# persistence — Phase A acceptance
# --------------------------------------------------------------------------- #


def test_a_saved_workspace_reloads_with_its_queries(workspace_root) -> None:
    workspace = ws.create(name="round 1", operator="cuong")
    workspace.queries["q1"] = ws.RoundQuery(query_id="q1", query_type="kis", search_text_vi="x")
    ws.save(workspace)

    reloaded = ws.load(workspace.workspace_id)
    assert reloaded.name == "round 1"
    assert reloaded.operator == "cuong"
    assert reloaded.queries["q1"].search_text_vi == "x"


def test_workspace_list_and_switch_are_read_only_and_preserve_review_state(client) -> None:
    first = _new_workspace(client)
    _paste(client, first)
    _search(client, first)
    _lock(client, first)
    before = ws.workspace_path(first).read_bytes()
    second = _new_workspace(client)
    _paste(client, second, query_id="q2")
    second_before = ws.workspace_path(second).read_bytes()
    listing = client.get("/api/aic/workspaces")
    assert listing.status_code == 200
    for workspace_id in (first, second, first):
        assert client.get(f"/api/aic/workspace/{workspace_id}").status_code == 200
    assert ws.workspace_path(first).read_bytes() == before
    assert ws.workspace_path(second).read_bytes() == second_before


def test_the_file_is_replaced_atomically_leaving_no_partial_state(workspace_root) -> None:
    """A crashed write must leave the previous good file, not half of a new one."""
    workspace = ws.create()
    workspace.queries["q1"] = ws.RoundQuery(query_id="q1", query_type="kis")
    ws.save(workspace)
    good = ws.workspace_path(workspace.workspace_id).read_bytes()

    # Fail *mid-serialisation*, after json.dump has already written bytes: a set
    # is not JSON, and `dump` discovers that only once it reaches the value.
    # This is the shape of a power cut — some bytes out, then nothing.
    workspace.queries["q2"] = ws.RoundQuery(query_id="q2", query_type="kis")
    workspace.config_snapshot = {"padding": "x" * 5000, "bad": {"unserialisable"}}
    with pytest.raises(TypeError):
        ws.save(workspace)

    assert ws.workspace_path(workspace.workspace_id).read_bytes() == good
    siblings = list(ws.workspace_dir(workspace.workspace_id).iterdir())
    assert [p.name for p in siblings] == [ws.WORKSPACE_FILE]


def test_an_unknown_schema_version_fails_closed_instead_of_migrating(workspace_root) -> None:
    workspace = ws.create()
    path = ws.workspace_path(workspace.workspace_id)
    raw = json.loads(path.read_text(encoding="utf-8"))
    raw["schema_version"] = 99
    path.write_text(json.dumps(raw), encoding="utf-8")

    with pytest.raises(ws.WorkspaceCorrupt, match="schema_version"):
        ws.load(workspace.workspace_id)


def test_a_truncated_file_is_reported_not_half_parsed(workspace_root) -> None:
    workspace = ws.create()
    path = ws.workspace_path(workspace.workspace_id)
    path.write_text('{"schema_version": 1, "queries": [', encoding="utf-8")

    with pytest.raises(ws.WorkspaceCorrupt, match="not valid JSON"):
        ws.load(workspace.workspace_id)


def test_a_stale_revision_is_refused_rather_than_overwriting(workspace_root) -> None:
    workspace = ws.create()
    ws.save(workspace)
    behind = ws.load(workspace.workspace_id)
    ws.save(workspace)  # somebody else wrote first

    with pytest.raises(ws.WorkspaceConflict, match="moved on"):
        ws.save(behind, expected_revision=behind.revision - 1)


def test_a_workspace_id_cannot_escape_its_directory() -> None:
    with pytest.raises(ws.WorkspaceError, match="safe identifier"):
        ws.workspace_dir("../../etc")


def test_listing_reports_an_unreadable_workspace_instead_of_hiding_it(workspace_root) -> None:
    good = ws.create(name="good")
    bad = ws.create(name="bad")
    ws.workspace_path(bad.workspace_id).write_text("{oops", encoding="utf-8")

    rows = {row["workspace_id"]: row for row in ws.listing()}
    assert rows[good.workspace_id]["readable"] is True
    assert rows[bad.workspace_id]["readable"] is False


def test_the_ledger_is_append_only_across_saves(workspace_root) -> None:
    workspace = ws.create()
    ws.append_ledger(workspace.workspace_id, {"kind": "lock", "query_id": "q1"})
    ws.save(workspace)
    ws.append_ledger(workspace.workspace_id, {"kind": "approval", "query_id": "q1"})

    entries = ws.read_ledger(workspace.workspace_id)
    assert [e["kind"] for e in entries] == ["lock", "approval"]


def test_duplicate_peers_use_whitespace_normalized_sha_and_natural_query_order() -> None:
    workspace = ws.Workspace(workspace_id="ws-test", name="t")
    workspace.queries = {
        "query-p1-14-kis": ws.RoundQuery(
            query_id="query-p1-14-kis", query_type="kis", btc_source_text="cảnh   giống nhau\n"
        ),
        "query-p1-8-kis": ws.RoundQuery(
            query_id="query-p1-8-kis", query_type="kis", btc_source_text="cảnh giống nhau"
        ),
        "query-p1-9-qa": ws.RoundQuery(
            query_id="query-p1-9-qa", query_type="qa", btc_source_text="cảnh giống nhau"
        ),
    }

    assert ws.duplicate_peers(workspace) == {
        "query-p1-8-kis": "query-p1-14-kis",
        "query-p1-14-kis": "query-p1-8-kis",
    }


# --------------------------------------------------------------------------- #
# machine immutability
# --------------------------------------------------------------------------- #


def test_saving_a_reordered_list_is_allowed(workspace_root) -> None:
    query = _locked_query(slots=[_slot(1, "V1", 10), _slot(2, "V1", 20)])
    reordered = [query.slots[1], query.slots[0]]

    ws.save_review(query, reordered, touched=True)

    assert [s["originalRank"] for s in query.slots] == [2, 1]
    assert query.human_touched is True


def test_mapped_human_identity_keeps_machine_immutable_and_changes_export() -> None:
    query = _locked_query(slots=[_slot(1, "V1", 10), _slot(2, "V2", 20)])
    injected = {
        **query.slots[1],
        "approvedVideoId": "V9",
        "approvedFrameId": 90,
        "approvalSource": "manual_injection",
        "frame_id": 90,
        "frame_ids": [90],
    }
    reviewed = [injected, query.slots[0]]

    ws.save_review(query, reviewed, touched=True)

    assert ws.export_video_id(query.slots[0]) == "V9"
    assert ws.export_frame_id(query.slots[0]) == 90
    assert query.slots[0]["machine"]["frameId"] == 20


def test_qa_confirmation_becomes_stale_when_mapped_injection_changes_rank1() -> None:
    query = _locked_query(query_type="qa")
    query.answer = "một"
    query.answer_confirmation = {
        "answer": "một",
        "video_id": "L21_V001",
        "frame_id": 100,
        "snapshot_id": "snap-1",
    }
    query.slots[0].update(
        {
            "approvedVideoId": "L21_V002",
            "approvedFrameId": 1000,
            "approvalSource": "manual_injection",
        }
    )

    assert ws.qa_status(query)[0] == "stale"
    assert "rank 1 is now video L21_V002" in ws.qa_status(query)[1]


def test_a_save_that_edits_a_machine_frame_is_refused_whole(workspace_root) -> None:
    """The point of the three-value model: only ``approved`` is human-writable."""
    query = _locked_query(slots=[_slot(1, "V1", 10), _slot(2, "V1", 20)])
    tampered = [dict(query.slots[0]), dict(query.slots[1])]
    tampered[0]["machine"] = {**tampered[0]["machine"], "frameId": 999}

    with pytest.raises(ws.WorkspaceError, match="changed the machine frame"):
        ws.save_review(query, tampered, touched=True)
    assert query.slots[0]["machine"]["frameId"] == 10


@pytest.mark.parametrize(
    "tamper",
    [
        lambda evidence: evidence["occurrences"][1].update(source_n=9),
        lambda evidence: evidence["occurrences"][1].update(ocr_rank=3),
        lambda evidence: evidence["occurrences"][1].update(ocr_score=0.4),
        lambda evidence: (
            evidence.update(ocr_score_contribution=0.21),
            evidence["occurrences"][0].update(ocr_score_contribution=0.21),
        ),
        lambda evidence: evidence.update(visual_score=0.56),
        lambda evidence: evidence["occurrences"].pop(),
        lambda evidence: evidence["occurrences"].append(
            {
                "source_video_id": "V1",
                "source_n": 9,
                "resolved_frame_idx": 10,
                "ocr_rank": 3,
                "ocr_score": 0.4,
                "ocr_score_contribution": 0.0,
                "ocr_text": "fake",
                "ocr_conf": 0.7,
                "ocr_n_boxes": 1,
                "selected_for_candidate_score": False,
            }
        ),
    ],
    ids=[
        "source-n",
        "ocr-rank",
        "ocr-score",
        "ocr-contribution",
        "visual-score",
        "remove-occurrence",
        "add-occurrence",
    ],
)
def test_post_lock_ocr_machine_evidence_tamper_is_rejected(tamper) -> None:
    evidence = _ocr_evidence("V1", 10)
    query = _locked_query(slots=[_slot(1, "V1", 10)])
    query.slots[0]["ocr_evidence"] = deepcopy(evidence)
    query.slots[0]["machine"]["ocrEvidence"] = deepcopy(evidence)
    query.search_meta["ocr_provenance"] = _ocr_provenance()
    query.lock["machine_evidence_sha256"] = ws.machine_evidence_digest(
        query.slots,
        ocr_provenance=query.search_meta["ocr_provenance"],
    )
    tampered = deepcopy(query.slots)
    tamper(tampered[0]["machine"]["ocrEvidence"])
    tamper(tampered[0]["ocr_evidence"])

    with pytest.raises(ws.WorkspaceError, match="machine frame, ranking, or evidence"):
        ws.save_review(query, tampered, touched=True)


def test_post_lock_same_evidence_and_human_only_change_are_accepted() -> None:
    query = _locked_query(slots=[_slot(1, "V1", 10)])
    evidence = _ocr_evidence("V1", 10)
    query.slots[0]["ocr_evidence"] = deepcopy(evidence)
    query.slots[0]["machine"]["ocrEvidence"] = deepcopy(evidence)
    query.search_meta["ocr_provenance"] = _ocr_provenance()
    query.lock["machine_evidence_sha256"] = ws.machine_evidence_digest(
        query.slots,
        ocr_provenance=query.search_meta["ocr_provenance"],
    )

    unchanged = deepcopy(query.slots)
    ws.save_review(query, unchanged, touched=False)
    human_only = deepcopy(query.slots)
    human_only[0].update(
        approvedFrameId=44,
        approvalSource="center_suggestion",
        frame_id=44,
        frame_ids=[44],
    )
    ws.save_review(query, human_only, touched=True)

    assert query.slots[0]["machine"]["ocrEvidence"] == _ocr_evidence("V1", 10)
    assert ws.export_frame_id(query.slots[0]) == 44


def test_a_save_that_drops_a_rank_is_refused(workspace_root) -> None:
    query = _locked_query(slots=[_slot(1, "V1", 10), _slot(2, "V1", 20)])

    with pytest.raises(ws.WorkspaceError, match="lost rank"):
        ws.save_review(query, [query.slots[0]], touched=True)


def test_approving_a_frame_does_not_touch_machine(workspace_root) -> None:
    query = _locked_query(slots=[_slot(1, "V1", 10)])
    approved = [dict(query.slots[0], approvedFrameId=44, approvalSource="center_suggestion")]

    ws.save_review(query, approved, touched=True)

    assert query.slots[0]["machine"]["frameId"] == 10
    assert ws.export_frame_id(query.slots[0]) == 44


# --------------------------------------------------------------------------- #
# derived state
# --------------------------------------------------------------------------- #


def test_a_clean_kis_stays_needs_review_until_a_human_confirms(workspace_root) -> None:
    """LOCKED is a badge; the query is still work until somebody says otherwise."""
    query = _locked_query()

    assert ws.query_blockers(query, mapped_only=True) == []
    assert ws.query_state(query, mapped_only=True) == ws.NEEDS_REVIEW
    assert "LOCKED" in ws.query_badges(query)
    # And crucially: no mutation was needed to get here.
    assert query.human_touched is False

    query.human_review_confirmed = True
    assert ws.query_state(query, mapped_only=True) == ws.REVIEWED
    query.in_pack = True
    assert ws.query_state(query, mapped_only=True) == ws.READY


def test_duplicate_identities_are_counted_as_wasted_slots_not_groups() -> None:
    slots = [_slot(1, "V1", 10), _slot(2, "V1", 10), _slot(3, "V1", 10), _slot(4, "V1", 20)]
    # Three rows on one frame waste two slots.
    assert ws.duplicate_slot_count(slots, "kis") == 2


def test_an_excluded_row_stops_counting_as_a_duplicate() -> None:
    slots = [_slot(1, "V1", 10), _slot(2, "V1", 10, removed=True)]
    assert ws.duplicate_slot_count(slots, "kis") == 0


def test_the_same_frame_id_in_two_videos_is_not_a_collision() -> None:
    """Identity is the pair. ``L21_V004/3010`` and ``L30_V017/3010`` differ."""
    slots = [_slot(1, "L21_V004", 3010), _slot(2, "L30_V017", 3010)]
    assert ws.duplicate_slot_count(slots, "kis") == 0


def test_trake_is_excluded_by_type_even_with_one_event() -> None:
    """The rule is ``query.type``, never ``len(frame_ids) > 1``.

    A one-event TRAKE has single-frame rows; typed the wrong way it would fall
    into the KIS collision domain and a legitimate repeat would read as waste.
    """
    slots = [_slot(1, "V1", 10), _slot(2, "V1", 10)]
    assert ws.duplicate_slot_count(slots, "trake") == 0
    assert ws.duplicate_slot_count(slots, "kis") == 1


def test_a_collision_blocks_review(workspace_root) -> None:
    query = _locked_query(slots=[_slot(1, "V1", 10), _slot(2, "V1", 10)])
    codes = [b.code for b in ws.query_blockers(query, mapped_only=True)]
    assert "collision" in codes


# --- Q&A binding ----------------------------------------------------------- #


def _qa_query(video: str = "L21_V004", frame: int = 3010) -> ws.RoundQuery:
    query = _locked_query("qa", slots=[_slot(1, video, frame)])
    query.answer = "hai câu thơ"
    query.answer_confirmation = {
        "answer": "hai câu thơ",
        "video_id": video,
        "frame_id": frame,
        "snapshot_id": "snap-1",
        "confirmed_at": "2026-08-21T00:00:00+00:00",
        "visual_selection_sha256": ws.qa_visual_digest(query.slots),
    }
    return query


def test_a_confirmed_qa_answer_is_ok() -> None:
    assert ws.qa_status(_qa_query())[0] == "ok"


def test_an_empty_qa_answer_blocks() -> None:
    query = _qa_query()
    query.answer = "  "
    assert ws.qa_status(query)[0] == "missing"


def test_changing_the_frame_of_rank_1_makes_the_answer_stale() -> None:
    query = _qa_query()
    query.slots[0]["approvedFrameId"] = 2986
    status, message = ws.qa_status(query)
    assert status == "stale"
    assert "2986" in message


def test_a_different_video_with_the_same_frame_id_is_still_stale() -> None:
    """The case a ``frame_id``-only binding gets wrong.

    Confirmed for ``L21_V004/3010``; rank 1 is now ``L30_V017/3010``. Same
    number, different picture, different video — and the answer that was typed
    about the first one has no claim on the second.
    """
    query = _qa_query(video="L21_V004", frame=3010)
    query.slots[0]["video_id"] = "L30_V017"

    status, message = ws.qa_status(query)
    assert status == "stale"
    assert "L30_V017" in message


def test_editing_the_answer_makes_the_confirmation_stale() -> None:
    query = _qa_query()
    query.answer = "một câu thơ khác"
    assert ws.qa_status(query)[0] == "stale"


def test_a_new_snapshot_invalidates_the_confirmation() -> None:
    query = _qa_query()
    query.lock = {**query.lock, "snapshot_id": "snap-2"}
    status, message = ws.qa_status(query)
    assert status == "stale"
    assert "discarded" in message


def test_qa_status_is_not_applicable_to_kis() -> None:
    assert ws.qa_status(_locked_query("kis"))[0] == "n/a"


# --- TRAKE ----------------------------------------------------------------- #


def _trake_query(n_events: int, widths: list[int]) -> ws.RoundQuery:
    query = _locked_query("trake", slots=[])
    query.n_events = n_events
    query.events = [f"E{i}" for i in range(1, n_events + 1)]
    query.slots = [
        _slot(i + 1, "V1", 100 + i, frame_ids=[100 + i + j for j in range(width)])
        for i, width in enumerate(widths)
    ]
    return query


def test_a_trake_row_with_the_wrong_cardinality_is_an_error() -> None:
    problems = ws.trake_problems(_trake_query(4, [4, 3]))
    assert problems and "4 frame(s)" in problems[0]


@pytest.mark.parametrize("n", [1, 4, 5])
def test_a_complete_trake_tuple_of_any_width_is_valid(n) -> None:
    assert ws.trake_problems(_trake_query(n, [n, n])) == []


def test_moments_out_of_time_order_are_reported() -> None:
    query = _trake_query(3, [3])
    query.slots[0]["frame_ids"] = [300, 200, 400]
    problems = ws.trake_problems(query)
    assert any("time order" in p for p in problems)


def test_trake_problems_do_not_apply_to_kis() -> None:
    assert ws.trake_problems(_locked_query("kis")) == []


# --- mapped-only ----------------------------------------------------------- #


def test_a_decoded_slot_blocks_when_the_round_is_mapped_only() -> None:
    query = _locked_query(
        slots=[_slot(1, "V1", 10, approvedFrameId=11, approvalSource="decoded_manual")]
    )
    codes = [b.code for b in ws.query_blockers(query, mapped_only=True)]
    assert "mapped_only" in codes


def test_the_same_slot_is_allowed_when_the_round_is_not_mapped_only() -> None:
    record = {
        "video_id": "V1",
        "source_video": "V1",
        "decoder_ordinal": 11,
        "serialized_frame_id": 11,
        "serialization_rule": "DECODER_ORDINAL_N",
        "video_stable_identity": "a" * 64,
        "pixel_sha256": "b" * 64,
        "pixel_shape": [2, 2, 3],
        "decoded_pts_time": 0.44,
    }
    provenance.DECODE_LEDGER.clear()
    provenance.DECODE_LEDGER.attest("V1", 11, record)
    query = _locked_query(
        slots=[
            _slot(
                1,
                "V1",
                10,
                approvedFrameId=11,
                approvalSource="decoded_manual",
                videoBackedProvenance=record,
            )
        ]
    )
    assert ws.query_blockers(query, mapped_only=False) == []


def test_an_unreadable_policy_blocks_rather_than_assuming_permission() -> None:
    """Fail closed. ``None`` is not "probably false"."""
    query = _locked_query(
        slots=[_slot(1, "V1", 10, approvedFrameId=11, approvalSource="decoded_manual")]
    )
    codes = [b.code for b in ws.query_blockers(query, mapped_only=None)]
    assert "policy_unknown" in codes


def test_a_non_standard_lock_can_never_be_clean() -> None:
    query = _locked_query()
    query.lock = {**query.lock, "non_standard": True}
    codes = [b.code for b in ws.query_blockers(query, mapped_only=True)]
    assert "non_standard" in codes


def test_a_reopened_gate_drops_the_review_confirmation() -> None:
    query = _locked_query()
    query.human_review_confirmed = True
    query.in_pack = True

    assert ws.invalidate_review_confirmation(query, reason="collision") is True
    assert query.human_review_confirmed is False
    assert query.in_pack is False


def test_discarding_a_lock_keeps_the_btc_source_and_drops_everything_else() -> None:
    query = _locked_query("qa")
    query.btc_source_text = "câu hỏi gốc"
    query.answer = "đáp án"
    query.answer_confirmation = {"answer": "đáp án"}
    query.human_review_confirmed = True

    ws.discard_lock(query)

    assert query.btc_source_text == "câu hỏi gốc"
    # The answer text survives (it is the operator's typing, not a claim about
    # the ranking); the *confirmation* does not, because it named a snapshot.
    assert query.answer == "đáp án"
    assert query.answer_confirmation is None
    assert query.slots == []
    assert query.locked is False
    assert query.search_state == ws.NOT_SEARCHED


def test_round_counts_read_the_same_functions_review_does(workspace_root) -> None:
    workspace = ws.create()
    clean = _locked_query()
    clean.query_id = "clean"
    colliding = _locked_query(slots=[_slot(1, "V1", 10), _slot(2, "V1", 10)])
    colliding.query_id = "colliding"
    workspace.queries = {"clean": clean, "colliding": colliding}

    counts = ws.round_counts(workspace, mapped_only=True)

    assert counts["total"] == 2
    assert counts["needs_review"] == 2
    assert counts["locked_unreviewed"] == 2
    assert counts["unresolved_collisions"] == 1


def test_a_qa_query_nobody_has_searched_is_not_counted_as_an_answer_gap(workspace_root) -> None:
    """The Overview's work counters must equal work that can actually be done.

    A Q&A query with no machine result has no rank 1 to bind an answer to, so
    it carries no blocker — counting it under "answer missing" would put a task
    on the board that the operator cannot start, and the number would disagree
    with the query's own blocker list.
    """
    workspace = ws.create()
    fresh = ws.RoundQuery(query_id="fresh", query_type="qa")
    locked = _locked_query(query_type="qa")
    workspace.queries = {"fresh": fresh, locked.query_id: locked}

    assert ws.query_blockers(fresh, mapped_only=True) == []
    counts = ws.round_counts(workspace, mapped_only=True)

    # Only the locked one, which really is missing an answer.
    assert counts["qa_missing_or_stale"] == 1
    assert counts["not_searched"] == 1


# --------------------------------------------------------------------------- #
# HTTP surface
# --------------------------------------------------------------------------- #


@pytest.fixture
def tiny_corpus_dir(tmp_path):
    rows = [
        CorpusRow(
            row=i,
            video_id="L21_V001" if i < 30 else "L21_V002",
            n=(i % 30) + 1,
            frame_idx=1000 + (i % 30) * 25,
            pts_time=float(i % 30),
            shot_id=(i % 30) // 3,
        )
        for i in range(60)
    ]
    features = np.zeros((len(rows), 2), dtype=np.float32)
    features[:, 0] = np.linspace(1.0, 0.5, len(rows))
    out = tmp_path / "corpus"
    save_corpus(Corpus(features=features, rows=rows), out)
    return str(out)


class _StubEncoder:
    embed_space = "openai-clip-vit-b32"
    handles_vietnamese = True
    max_content_tokens = 8

    def encode_one(self, text: str) -> np.ndarray:
        return np.array([1.0, 0.0], dtype=np.float32)

    def encode(self, texts: list[str]) -> np.ndarray:
        return np.stack([self.encode_one(t) for t in texts])

    def count_tokens(self, text: str) -> int:
        return len(text.split())


@pytest.fixture
def client(tiny_corpus_dir, tmp_path, monkeypatch):
    monkeypatch.setenv("AIC_WARMUP", "0")
    # Keep this workspace/CAS fixture isolated from the production authority
    # corpus.  Shot diversification and centring have their own route tests;
    # leaving them enabled here cold-loads the 177k-row deployment map before
    # a tiny-corpus Search and makes the deterministic Event barrier depend on
    # workstation I/O rather than workspace commit semantics.
    monkeypatch.setenv("AIC_DIVERSIFY", "0")
    monkeypatch.setenv("AIC_CENTER_MAX_RANK", "0")
    monkeypatch.setattr("backend.aic.service.build_encoder", lambda kind, corpus: _StubEncoder())
    media = tmp_path / "media-info"
    media.mkdir()
    for index, video_id in enumerate(("L21_V001", "L21_V002"), start=1):
        (media / f"{video_id}.json").write_text(
            json.dumps({"title": f"stub {video_id}", "watch_url": "", "thumbnail_url": ""}),
            encoding="utf-8",
        )
    service = AicSearchService(
        arms=(
            ArmSpec(name="arm1", label="stub EN", corpus_dir=tiny_corpus_dir, query_source="en"),
            ArmSpec(name="arm3", label="stub VI", corpus_dir=tiny_corpus_dir, query_source="vi"),
        ),
        media_dir=str(media),
    )
    import backend.aic_app as aic_app

    monkeypatch.setattr(aic_app, "WARMUP_ON_STARTUP", False)
    aic_routes.set_service(service)
    with TestClient(aic_app.app) as test_client:
        yield test_client
    aic_routes.set_service(None)


def _new_workspace(client) -> str:
    response = client.post("/api/aic/workspaces", json={"name": "t", "operator": "op"})
    assert response.status_code == 200
    return response.json()["workspace_id"]


def _paste(client, workspace_id: str, **kwargs) -> dict:
    body = {
        "query_id": "query-p1-2-kis",
        "query_type": "kis",
        "btc_source_text": "đàn hổ ở miền Nam",
        "search_text_vi": "đàn hổ ở miền Nam",
        # The stub deployment runs an English arm and a Vietnamese one, and the
        # NMT is off by default. Supplying English keeps the fixture on the
        # *non*-degraded path; the degraded path has tests of its own below.
        "search_text_en": "tigers in southern Vietnam",
    }
    body.update(kwargs)
    return client.post(f"/api/aic/workspace/{workspace_id}/query", json=body).json()


def _query_of(view: dict, query_id: str) -> dict:
    return next(q for q in view["queries"] if q["query_id"] == query_id)


def test_config_publishes_the_round_policy_and_retrieval_profile(client) -> None:
    """The frontend must not hard-code either. Both come from here."""
    body = client.get("/api/aic/config").json()

    assert body["round_policy"]["mapped_only"] is True
    # Published because a set query-files directory makes a partial pack
    # impossible, and the submission screen has to say so before the operator
    # ticks the rehearsal box rather than after a 422.
    assert body["round_policy"]["btc_query_files"] == ""
    # The arms the *running* service has, not a compiled-in list: this fixture
    # deploys two, and a profile naming a third would 422 the first Search.
    assert body["retrieval_profile"]["arms"] == ["arm1", "arm3"]
    assert body["retrieval_profile"]["k"] == 3
    assert body["retrieval_profile"]["top"] == 100
    assert body["retrieval_profile"]["max_slots_per_video"] is None


def test_mapped_only_follows_the_environment_not_a_constant(client, monkeypatch) -> None:
    monkeypatch.setenv("AIC_MAPPED_ONLY", "0")
    assert client.get("/api/aic/config").json()["round_policy"]["mapped_only"] is False


def test_temporal_neighbors_are_centered_bounded_ordered_and_deduped(client) -> None:
    service = aic_routes.get_service()
    rows = service.video_rows(service.default_corpus_dir())["L21_V001"]
    rows.append(rows[10])
    result = client.get(
        "/api/aic/temporal-neighbors/L21_V001",
        params={"center_frame_idx": 1250, "radius": 2},
    )
    assert result.status_code == 200
    body = result.json()
    assert body["source"] == "official_corpus_keyframes"
    assert body["center"]["frame_idx"] == 1250
    assert [item["relative_seconds"] for item in body["items"]] == [-2, -1, 0, 1, 2]
    assert len({(item["video_id"], item["n"]) for item in body["items"]}) == 5
    assert all(item["official_mapped"] and not item["inspect_only"] for item in body["items"])
    assert (
        client.get(
            "/api/aic/temporal-neighbors/L21_V001", params={"center_frame_idx": 1251}
        ).status_code
        == 404
    )


@pytest.mark.parametrize("unsafe", ["../secret", r"C:\Windows", "/etc/passwd"])
def test_keyframe_browser_rejects_arbitrary_paths(client, unsafe) -> None:
    assert client.get("/api/aic/keyframes", params={"path": unsafe}).status_code == 422
    assert client.get("/api/aic/keyframes", params={"video_id": unsafe}).status_code == 422
    assert client.get("/api/aic/keyframes", params={"video_query": unsafe}).status_code == 422


def test_keyframe_browser_uses_configured_root_and_paginated_official_metadata(
    client, tmp_path, monkeypatch
) -> None:
    root = tmp_path / "authorized"
    video = root / "L21_V001"
    video.mkdir(parents=True)
    (video / "011.jpg").write_bytes(b"fixture image")
    monkeypatch.setenv("AIC_KEYFRAME_DIR", str(root))
    body = client.get(
        "/api/aic/keyframes", params={"video_id": "L21_V001", "keyframe_n": 11}
    ).json()
    assert body["authorized_root"] == str(root.resolve())
    assert body["arbitrary_filesystem_access"] is False
    assert body["total"] == 1
    assert body["items"][0]["frame_idx"] == 1250
    assert body["items"][0]["keyframe_available"] is True
    second = client.get("/api/aic/keyframes", params={"page": 2, "page_size": 24}).json()
    assert second["total"] == 60 and len(second["items"]) == 24
    assert client.get("/api/aic/keyframes", params={"video_id": "L99_V999"}).status_code == 404
    assert client.get("/api/aic/keyframes", params={"frame_idx": 999999}).json()["items"] == []


@pytest.mark.parametrize("escape_kind", ["directory", "file"])
def test_keyframe_browser_rejects_symlink_escape(
    client, tmp_path, monkeypatch, escape_kind
) -> None:
    root = tmp_path / "authorized"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    secret = outside / "001.jpg"
    secret.write_bytes(b"not authorized")
    try:
        if escape_kind == "directory":
            (root / "L21_V001").symlink_to(outside, target_is_directory=True)
        else:
            (root / "L21_V001").mkdir()
            (root / "L21_V001" / "001.jpg").symlink_to(secret)
    except OSError as exc:
        pytest.skip(f"host cannot create symbolic links: {exc}")
    monkeypatch.setenv("AIC_KEYFRAME_DIR", str(root))
    body = client.get("/api/aic/keyframes", params={"video_id": "L21_V001", "keyframe_n": 1}).json()
    assert body["items"][0]["keyframe_available"] is False
    assert body["items"][0]["keyframe_url"] == ""
    assert client.get("/api/aic/keyframe/L21_V001/1").status_code == 404


def test_keyframe_browser_filters_inclusive_timestamps_and_rejects_invalid_ranges(client) -> None:
    service = aic_routes.get_service()
    rows = service.video_rows(service.default_corpus_dir())["L21_V001"]
    expected = [row.pts_time for row in rows[9:12]]
    response = client.get(
        "/api/aic/keyframes",
        params={"video_id": "L21_V001", "pts_from": expected[0], "pts_to": expected[-1]},
    )
    assert response.status_code == 200
    assert [item["pts_time"] for item in response.json()["items"]] == expected
    for values in ({"pts_from": 52, "pts_to": 50}, {"pts_from": "nan"}, {"pts_to": "inf"}):
        assert client.get("/api/aic/keyframes", params=values).status_code == 422


def test_manual_keyframe_import_preserves_machine_capacity_and_provenance(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    base = f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis"
    searched = client.post(base + "/search", json={"advanced": True, "top": 5, "auto_lock": True})
    assert searched.status_code == 200
    before = _query_of(searched.json(), "query-p1-2-kis")
    assert before["locked"]
    request = {"video_id": "L21_V002", "frame_idx": 1725, "destination_rank": 2}
    result = client.post(base + "/import-frame", json=request)
    assert result.status_code == 200, result.json()
    query = _query_of(result.json(), "query-p1-2-kis")
    assert len(query["slots"]) == len(before["slots"]) == 5
    imported = query["slots"][1]
    assert ws.export_video_id(imported) == "L21_V002"
    assert ws.export_frame_id(imported) == 1725
    assert imported["approvalSource"] == "manual_keyframe_import"
    assert imported["machine"] == before["slots"][-1]["machine"]
    assert query["human_touched"] is True
    assert query["human_review_confirmed"] is False
    assert query["search_meta"] == before["search_meta"]
    assert query["lock"] == before["lock"]
    duplicate = client.post(base + "/import-frame", json=request)
    assert duplicate.status_code == 409
    assert "Already in candidate list — rank 2" in duplicate.json()["detail"]
    assert (
        client.post(base + "/import-frame", json={**request, "frame_idx": 999999}).status_code
        == 404
    )
    assert (
        client.post(base + "/import-frame", json={**request, "destination_rank": 6}).status_code
        == 422
    )
    assert client.post(base + "/import-frame", json={**request, "revision": 0}).status_code == 409
    entries = client.get(f"/api/aic/workspace/{workspace_id}/ledger").json()["entries"]
    assert entries[-1]["source"] == "manual_keyframe_import"


def test_a_pasted_query_needs_no_file(client) -> None:
    workspace_id = _new_workspace(client)
    view = _paste(client, workspace_id)

    query = _query_of(view, "query-p1-2-kis")
    assert query["state"] == ws.NOT_SEARCHED
    assert query["btc_source_text"] == "đàn hổ ở miền Nam"
    assert query["btc_source_sha256"]


def test_search_in_video_is_bound_to_workspace_query_and_returns_all_mapped_rows(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)

    response = client.post(
        "/api/aic/search-in-video",
        json={
            "workspace_id": workspace_id,
            "query_id": "query-p1-2-kis",
            "video_id": "L21_V002",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["workspace_id"] == workspace_id
    assert body["query_id"] == "query-p1-2-kis"
    assert body["video_id"] == "L21_V002"
    assert body["candidate_count"] == len(body["results"]) == 30
    assert {item["n"] for item in body["results"]} == set(range(1, 31))
    assert all(item["video_id"] == "L21_V002" for item in body["results"])
    assert all(item["official_mapped"] is True for item in body["results"])
    assert all(item["provenance"] == "official_corpus_keyframe" for item in body["results"])
    assert body["results"][0]["image_identity"] == "L21_V002:1"


def test_search_in_video_refuses_text_not_owned_by_named_workspace_query(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)

    response = client.post(
        "/api/aic/search-in-video",
        json={
            "workspace_id": workspace_id,
            "query_id": "different-query",
            "video_id": "L21_V001",
            "query_vi": "unbound text must not be accepted",
        },
    )

    # Extra fields are ignored by Pydantic's compatibility default, but the
    # missing authoritative query identity still fails closed.
    assert response.status_code == 404


def test_a_pasted_query_survives_a_backend_restart(client, tiny_corpus_dir) -> None:
    """The Phase A promise: authority is the file, not the process."""
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)

    # A fresh read through the module — nothing in this process's memory.
    reloaded = ws.load(workspace_id)
    assert "query-p1-2-kis" in reloaded.queries


def test_creating_the_same_query_twice_is_refused_unless_asked(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)

    again = client.post(
        f"/api/aic/workspace/{workspace_id}/query",
        json={"query_id": "query-p1-2-kis", "query_type": "kis", "search_text_vi": "khác"},
    )
    assert again.status_code == 409

    replaced = client.post(
        f"/api/aic/workspace/{workspace_id}/query",
        json={
            "query_id": "query-p1-2-kis",
            "query_type": "kis",
            "search_text_vi": "khác",
            "on_conflict": "replace",
        },
    )
    assert replaced.status_code == 200
    assert _query_of(replaced.json(), "query-p1-2-kis")["search_text_vi"] == "khác"


def test_a_trake_paste_needs_at_least_one_event(client) -> None:
    workspace_id = _new_workspace(client)
    response = client.post(
        f"/api/aic/workspace/{workspace_id}/query",
        json={"query_id": "t1", "query_type": "trake", "search_text_vi": "x", "events": []},
    )
    assert response.status_code == 422


# --- import ---------------------------------------------------------------- #

_IMPORT_FILES = [
    {"filename": "query-p1-2-kis.txt", "content": "đàn hổ ở miền Nam\n"},
    {"filename": "query-p1-19-qa.txt", "content": "Hai câu thơ đó là gì?\n"},
    {
        "filename": "query-p1-16-trake.txt",
        "content": "Đoạn video múa lân:\nE1: một.\nE2: hai.\nE3: ba.\nE4: bốn.\n",
    },
    {"filename": "query-p1-18-trake.txt", "content": "E1: a.\nE2: b.\nE2: c.\nE4: d.\n"},
    {"filename": "readme.md", "content": "not a query"},
]


def test_import_previews_every_file_before_committing_anything(client) -> None:
    workspace_id = _new_workspace(client)
    body = client.post(
        f"/api/aic/workspace/{workspace_id}/import",
        json={"files": _IMPORT_FILES, "commit": False},
    ).json()

    assert body["committed"] is False
    assert len(body["verdicts"]) == len(_IMPORT_FILES)
    assert body["rejected"] == 2
    # Nothing entered the workspace.
    assert client.get(f"/api/aic/workspace/{workspace_id}").json()["queries"] == []


def test_import_commits_the_valid_files_and_names_the_rest(client) -> None:
    workspace_id = _new_workspace(client)
    body = client.post(
        f"/api/aic/workspace/{workspace_id}/import",
        json={"files": _IMPORT_FILES, "commit": True},
    ).json()

    assert sorted(body["imported"]) == [
        "query-p1-16-trake",
        "query-p1-19-qa",
        "query-p1-2-kis",
    ]
    bad = {v["filename"]: v for v in body["verdicts"] if not v["ok"]}
    assert bad["query-p1-18-trake.txt"]["code"] == "MALFORMED_TRAKE"
    assert bad["readme.md"]["code"] == "INVALID_EXTENSION"


def test_an_imported_trake_carries_the_event_count_from_the_file(client) -> None:
    workspace_id = _new_workspace(client)
    client.post(
        f"/api/aic/workspace/{workspace_id}/import",
        json={"files": [_IMPORT_FILES[2]], "commit": True},
    )
    view = client.get(f"/api/aic/workspace/{workspace_id}").json()

    query = _query_of(view, "query-p1-16-trake")
    assert query["n_events"] == 4
    assert query["state"] == ws.NOT_SEARCHED


def test_import_never_silently_overwrites_an_existing_query(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)

    body = client.post(
        f"/api/aic/workspace/{workspace_id}/import",
        json={"files": [_IMPORT_FILES[0]], "commit": True},
    ).json()

    assert body["conflicts"] == ["query-p1-2-kis"]
    assert body["imported"] == []
    verdict = body["verdicts"][0]
    assert verdict["conflict"] == "exists"


def test_import_replaces_only_when_the_operator_named_the_query(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)

    body = client.post(
        f"/api/aic/workspace/{workspace_id}/import",
        json={
            "files": [_IMPORT_FILES[0]],
            "commit": True,
            "replace": ["query-p1-2-kis"],
        },
    ).json()

    assert body["replaced"] == ["query-p1-2-kis"]


def test_typing_the_english_translation_is_recorded_in_the_ledger(client) -> None:
    """The edit that decides whether two of three arms can run at all.

    A round profile with NMT off searches arm1/arm2 on an English vector. A BTC
    ``.txt`` carries Vietnamese only, so whether the operator typed a
    translation is the difference between a three-arm fusion and a one-arm
    DEGRADED run — and it used to leave no trace, so "why did this query search
    that text?" had no answer afterwards.
    """
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)

    client.patch(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis",
        json={"search_text_en": "a herd of tigers"},
    )
    entries = client.get(f"/api/aic/workspace/{workspace_id}/ledger").json()["entries"]
    edits = [e for e in entries if e["kind"] == "query_updated"]

    assert len(edits) == 1
    assert edits[0]["to"] == "search_text_en"
    assert edits[0]["query_id"] == "query-p1-2-kis"

    # Saving the same text again is not a decision and does not add a line.
    client.patch(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis",
        json={"search_text_en": "a herd of tigers"},
    )
    entries = client.get(f"/api/aic/workspace/{workspace_id}/ledger").json()["entries"]
    assert len([e for e in entries if e["kind"] == "query_updated"]) == 1


# --- search, lock, review -------------------------------------------------- #


def _search(client, workspace_id: str, query_id: str = "query-p1-2-kis") -> dict:
    return client.post(f"/api/aic/workspace/{workspace_id}/query/{query_id}/search", json={}).json()


def _x3_phase3(*, offset: int = 0) -> AicSearchV2Phase3:
    slots = [
        {
            "rank": rank,
            "video_id": "L21_V001" if rank % 2 else "L21_V002",
            # Deliberately decreases as rank increases, so sorting by identity
            # cannot accidentally pass the order assertion.
            "frame_idx": offset + 900_000 + (100 - rank),
            "score": float(rank),
            "sources": ["phase5", "arm2" if rank % 2 else "arm3"],
        }
        for rank in range(1, 101)
    ]
    return AicSearchV2Phase3.model_validate(
        {
            "status": "complete",
            "aggregation": {},
            "temporal": {},
            "refinement": {},
            "rematch": {},
            "localization": {},
            "verifier_results": [],
            "verifier_weights": {
                "supported": 1.0,
                "abstain": 1.0,
                "contradicted": 1.0,
                "unavailable": 1.0,
            },
            "final_slots": slots,
            "usage": {
                "phase2b_candidate_count": 100,
                "phase3_video_count": 2,
                "phase4_hypothesis_count": 0,
                "phase5_target_count": 0,
                "rows_scored": 100,
                "localization_count": 0,
                "verifier_result_count": 0,
                "final_slot_count": 100,
            },
            "stop_reasons": [],
            "fallback_used": False,
            "legacy_baseline_used": True,
            "global_retrieval_duplicated": False,
        }
    )


def _install_workspace_search_v2(monkeypatch, phase3):
    real_search = aic_routes.aic_search

    def search_with_phase3(request):
        # Keep the fixture independent from Search V2 authority files. The
        # workspace seam under test receives the same validated X4 model the
        # real route returns after the legacy call has run once.
        legacy = real_search(request.model_copy(update={"experimental_search_v2": False}))
        if not request.experimental_search_v2:
            return legacy
        selected = phase3(request) if callable(phase3) else phase3
        return legacy.model_copy(update={"search_v2_phase3": selected})

    monkeypatch.setattr(aic_routes, "aic_search", search_with_phase3)


def test_duplicate_badge_and_copy_reuse_the_reviewed_order(client) -> None:
    workspace_id = _new_workspace(client)
    prompt = "cùng một mô tả  có khoảng trắng"
    for query_id, text in (
        ("query-p1-8-kis", prompt),
        ("query-p1-14-kis", "cùng một mô tả có khoảng trắng\n"),
    ):
        _paste(
            client,
            workspace_id,
            query_id=query_id,
            btc_source_text=text,
            search_text_vi=text,
            search_text_en="the same description",
        )

    view = client.get(f"/api/aic/workspace/{workspace_id}").json()
    q8 = _query_of(view, "query-p1-8-kis")
    q14 = _query_of(view, "query-p1-14-kis")
    assert q8["duplicate_of"] == "query-p1-14-kis"
    assert q14["duplicate_of"] == "query-p1-8-kis"
    assert "TRÙNG query-p1-8-kis" in q14["badges"]

    _search(client, workspace_id, "query-p1-8-kis")
    _lock(client, workspace_id, "query-p1-8-kis")
    confirmed = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-8-kis/confirm-review",
        json={"confirmed": True},
    )
    assert confirmed.status_code == 200, confirmed.json()

    copied = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-14-kis/copy-review/query-p1-8-kis"
    )
    assert copied.status_code == 200, copied.json()
    source = _query_of(copied.json(), "query-p1-8-kis")
    target = _query_of(copied.json(), "query-p1-14-kis")
    assert target["slots"] == source["slots"]
    assert target["human_review_confirmed"] is False
    assert target["lock"]["copied_from_duplicate"] == "query-p1-8-kis"
    assert target["lock"]["snapshot_id"] != source["lock"]["snapshot_id"]

    ledger = client.get(f"/api/aic/workspace/{workspace_id}/ledger").json()["entries"]
    assert ledger[-1]["kind"] == "duplicate_review_copy"


def test_search_stores_the_machine_result_on_the_query(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)

    query = _query_of(_search(client, workspace_id), "query-p1-2-kis")

    assert query["state"] == ws.MACHINE_RESULT
    assert query["search_meta"]["snapshot_id"]
    assert query["locked"] is False
    # While the query is unlocked the ranking travels: the machine-only table
    # renders it, and it is what ``loadMachineSlots`` turns into review slots at
    # LOCK. Both copies exist, and they are the same ranking.
    stored = ws.load(workspace_id).queries["query-p1-2-kis"].search_meta["results"]
    assert stored
    assert query["search_meta"]["results"] == stored

    # Once locked, the slots carry everything and the raw ranking stops being
    # sent — a second copy of every ranking on every response is how a 24-query
    # round turns into a multi-megabyte poll.
    locked = _query_of(_lock(client, workspace_id), "query-p1-2-kis")
    assert locked["locked"] is True
    assert "results" not in locked["search_meta"]


def test_auto_lock_reuses_manual_machine_lock_shape_and_order(client) -> None:
    _expand_temporary_corpus_past_global_top(aic_routes.get_service())
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _paste(
        client,
        workspace_id,
        query_id="query-p1-4-kis",
        btc_source_text="đàn hổ ở miền Nam",
        search_text_vi="đàn hổ ở miền Nam",
        search_text_en="tigers in southern Vietnam",
    )

    automatic = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/search",
        json={"auto_lock": True},
    )
    assert automatic.status_code == 200, automatic.json()
    automatic_query = _query_of(automatic.json(), "query-p1-2-kis")
    assert automatic_query["locked"] is True
    assert automatic_query["state"] == ws.NEEDS_REVIEW

    searched = _search(client, workspace_id, "query-p1-4-kis")
    results = _query_of(searched, "query-p1-4-kis")["search_meta"]["results"]
    manual_slots = [_slot_from_result(result) for result in results]
    manual = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-4-kis/lock",
        json={"slots": manual_slots},
    )
    assert manual.status_code == 200, manual.json()
    manual_query = _query_of(manual.json(), "query-p1-4-kis")

    assert automatic_query["slots"] == manual_query["slots"]
    assert len(automatic_query["slots"]) == 100
    assert [
        (slot["machine"]["videoId"], slot["machine"]["frameId"])
        for slot in automatic_query["slots"]
    ] == [(result["video_id"], result["frame_id"]) for result in results]


def test_auto_lock_failure_is_persisted_and_retry_does_not_search_again(
    client, monkeypatch
) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    real_lock = aic_workspace_routes.lock_query

    def refuse_once(workspace_id, query_id, request):
        raise aic_workspace_routes.HTTPException(status_code=409, detail="fixture lock refusal")

    monkeypatch.setattr(aic_workspace_routes, "lock_query", refuse_once)
    searched = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/search",
        json={"auto_lock": True},
    )
    assert searched.status_code == 200, searched.json()
    query = _query_of(searched.json(), "query-p1-2-kis")
    assert query["locked"] is False
    assert query["search_meta"]["auto_lock_error"]["stage"] == "lock"
    assert query["search_meta"]["auto_lock_error"]["category"] == "LOCK_REFUSED"

    snapshot = query["search_meta"]["snapshot_id"]
    monkeypatch.setattr(aic_workspace_routes, "lock_query", real_lock)
    retried = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/lock",
        json={"use_stored_results": True},
    )
    assert retried.status_code == 200, retried.json()
    retried_query = _query_of(retried.json(), "query-p1-2-kis")
    assert retried_query["locked"] is True
    assert retried_query["lock"]["snapshot_id"] == snapshot
    assert "auto_lock_error" not in retried_query["search_meta"]


def test_search_auto_lock_browser_and_import_do_not_read_silver_files(client, monkeypatch) -> None:
    import builtins

    opened: list[str] = []
    original_open = builtins.open
    original_path_open = Path.open

    def record(path) -> None:
        name = str(path).casefold()
        opened.append(name)
        assert "silver" not in name and "14.8" not in name, f"forbidden label access: {name}"

    def guarded_open(file, *args, **kwargs):
        record(file)
        return original_open(file, *args, **kwargs)

    def guarded_path_open(path, *args, **kwargs):
        record(path)
        return original_path_open(path, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", guarded_open)
    monkeypatch.setattr(Path, "open", guarded_path_open)
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    base = f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis"
    assert (
        client.post(
            base + "/search", json={"auto_lock": True, "advanced": True, "top": 5}
        ).status_code
        == 200
    )
    assert client.get("/api/aic/keyframes", params={"video_id": "L21_V002"}).status_code == 200
    assert (
        client.post(
            base + "/import-frame",
            json={"video_id": "L21_V002", "frame_idx": 1725, "destination_rank": 1},
        ).status_code
        == 200
    )
    assert opened


def test_saved_english_bypasses_translator_during_auto_lock_search(client, monkeypatch) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id, search_text_en="the saved English text")
    service = aic_routes.get_service()
    calls = 0

    def forbidden_translate(*args, **kwargs):
        nonlocal calls
        calls += 1
        raise AssertionError("translator must not run for saved query_en")

    monkeypatch.setattr(service, "translate", forbidden_translate)
    response = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/search",
        json={"auto_lock": True},
    )

    assert response.status_code == 200, response.json()
    query = _query_of(response.json(), "query-p1-2-kis")
    assert query["locked"] is True
    assert query["search_meta"]["query_en"] == "the saved English text"
    assert calls == 0


def test_workspace_search_v2_off_keeps_the_exact_legacy_machine_ranking(
    client, monkeypatch
) -> None:
    _install_workspace_search_v2(monkeypatch, _x3_phase3())
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)

    response = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/search",
        json={"experimental_search_v2": False},
    )

    assert response.status_code == 200, response.json()
    query = _query_of(response.json(), "query-p1-2-kis")
    stored = ws.load(workspace_id).queries["query-p1-2-kis"].search_meta["results"]
    assert query["search_meta"]["results"] == stored
    assert query["search_meta"]["machine_result_source"] == "legacy"
    assert query["search_meta"]["experimental_search_v2"] is False
    assert all(result["frame_id"] < 900_000 for result in stored)


def test_workspace_search_v2_on_uses_all_x3_slots_in_received_order_and_identity(
    client, monkeypatch
) -> None:
    phase3 = _x3_phase3()
    _install_workspace_search_v2(monkeypatch, phase3)
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)

    response = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/search",
        json={"experimental_search_v2": True},
    )

    assert response.status_code == 200, response.json()
    query = _query_of(response.json(), "query-p1-2-kis")
    stored = ws.load(workspace_id).queries["query-p1-2-kis"].search_meta["results"]
    expected = [(slot.rank, slot.video_id, slot.frame_idx) for slot in phase3.final_slots]
    actual = [(item["rank"], item["video_id"], item["frame_id"]) for item in stored]
    assert len(stored) == 100
    assert actual == expected
    assert [item["score"] for item in stored] == [slot.score for slot in phase3.final_slots]
    assert [item["arms"] for item in stored] == [slot.sources for slot in phase3.final_slots]
    assert all(item["n"] is None and item["pts_time"] is None for item in stored)
    assert query["search_meta"]["results"] == stored
    assert query["search_meta"]["machine_result_source"] == "search_v2_x3_final_slots"
    assert query["search_meta"]["search_v2_final_slot_count"] == 100


@pytest.mark.parametrize("phase3", [None, {"status": "complete", "final_slots": "bad"}])
def test_workspace_search_v2_missing_or_malformed_output_falls_back_to_legacy(
    client, monkeypatch, phase3
) -> None:
    _install_workspace_search_v2(monkeypatch, phase3)
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)

    response = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/search",
        json={"experimental_search_v2": True},
    )

    assert response.status_code == 200, response.json()
    query = _query_of(response.json(), "query-p1-2-kis")
    results = query["search_meta"]["results"]
    assert results
    assert query["search_meta"]["machine_result_source"] == "legacy_search_v2_fallback"
    assert all(result["frame_id"] < 900_000 for result in results)
    assert any("using legacy slots" in warning for warning in query["search_meta"]["warnings"])


def test_search_v2_slots_still_support_human_reorder_and_exclude(client, monkeypatch) -> None:
    _install_workspace_search_v2(monkeypatch, _x3_phase3())
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    searched = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/search",
        json={"experimental_search_v2": True},
    ).json()
    results = _query_of(searched, "query-p1-2-kis")["search_meta"]["results"]
    slots = [_slot_from_result(result) for result in results]

    locked = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/lock",
        json={"slots": slots},
    )
    assert locked.status_code == 200, locked.json()
    locked_query = _query_of(locked.json(), "query-p1-2-kis")
    reordered = deepcopy(locked_query["slots"])
    reordered[0], reordered[1] = reordered[1], reordered[0]
    moved = client.put(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/review",
        json={"slots": reordered, "kind": "rank", "revision": locked.json()["revision"]},
    )
    assert moved.status_code == 200, moved.json()
    moved_query = _query_of(moved.json(), "query-p1-2-kis")
    assert [slot["originalRank"] for slot in moved_query["slots"][:2]] == [2, 1]

    excluded = deepcopy(moved_query["slots"])
    excluded[0]["removed"] = True
    saved = client.put(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/review",
        json={"slots": excluded, "kind": "exclude", "revision": moved.json()["revision"]},
    )
    assert saved.status_code == 200, saved.json()
    saved_query = _query_of(saved.json(), "query-p1-2-kis")
    assert saved_query["slots"][0]["removed"] is True
    assert saved_query["slots"][0]["machine"]["frameId"] == results[1]["frame_id"]


def test_new_query_does_not_inherit_prior_search_v2_workspace_results(client, monkeypatch) -> None:
    _install_workspace_search_v2(
        monkeypatch,
        lambda request: _x3_phase3(offset=0 if request.query_id == "query-p1-2-kis" else 10_000),
    )
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _paste(
        client,
        workspace_id,
        query_id="query-p1-4-kis",
        btc_source_text="một truy vấn khác",
        search_text_vi="một truy vấn khác",
        search_text_en="a different query",
    )

    _search_v2 = {"experimental_search_v2": True}
    first = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/search", json=_search_v2
    )
    second = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-4-kis/search", json=_search_v2
    )

    assert first.status_code == second.status_code == 200
    view = second.json()
    first_results = _query_of(view, "query-p1-2-kis")["search_meta"]["results"]
    second_results = _query_of(view, "query-p1-4-kis")["search_meta"]["results"]
    assert first_results[0]["frame_id"] == 900_099
    assert second_results[0]["frame_id"] == 910_099
    assert {(item["video_id"], item["frame_id"]) for item in first_results}.isdisjoint(
        {(item["video_id"], item["frame_id"]) for item in second_results}
    )


def test_lock_is_refused_when_a_slot_claims_a_frame_the_engine_never_returned(client) -> None:
    """Forgery check: ``loadMachineSlots`` is wired, but it is also verified."""
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _search(client, workspace_id)
    stored = ws.load(workspace_id).queries["query-p1-2-kis"].search_meta["results"]

    slots = [
        _slot(r["rank"], r["video_id"], r["frame_id"], frame_ids=r["frame_ids"]) for r in stored
    ]
    slots[0]["machine"] = {**slots[0]["machine"], "frameId": 424242}

    response = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/lock", json={"slots": slots}
    )
    assert response.status_code == 422
    assert "not something a client may author" in response.json()["detail"]


def test_lock_is_refused_when_client_tampers_with_machine_rank(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _search(client, workspace_id)
    stored = ws.load(workspace_id).queries["query-p1-2-kis"].search_meta["results"]

    slots = [
        _slot(r["rank"], r["video_id"], r["frame_id"], frame_ids=r["frame_ids"]) for r in stored
    ]
    slots[0]["originalRank"] = 99

    response = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/lock", json={"slots": slots}
    )
    assert response.status_code == 422
    assert "not something a client may author" in response.json()["detail"]


def test_lock_is_refused_when_client_tampers_with_stored_ocr_provenance(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _search(client, workspace_id)
    workspace = ws.load(workspace_id)
    query = workspace.queries["query-p1-2-kis"]
    first_result = query.search_meta["results"][0]
    evidence = _ocr_evidence(first_result["video_id"], first_result["frame_id"])
    query.search_meta["results"][0]["ocr_evidence"] = evidence
    query.search_meta["ocr_provenance"] = _ocr_provenance()
    ws.save(workspace)

    slots = [
        _slot(result["rank"], result["video_id"], result["frame_id"], frame_ids=result["frame_ids"])
        for result in query.search_meta["results"]
    ]
    slots[0]["machine"]["ocrEvidence"] = deepcopy(evidence)
    slots[0]["ocr_evidence"] = deepcopy(evidence)
    slots[0]["machine"]["ocrEvidence"]["occurrences"][1]["source_n"] = 9
    response = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/lock", json={"slots": slots}
    )
    assert response.status_code == 422
    assert "not something a client may author" in response.json()["detail"]


def test_review_endpoint_rejects_post_lock_ocr_occurrence_tamper(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _search(client, workspace_id)
    workspace = ws.load(workspace_id)
    query = workspace.queries["query-p1-2-kis"]
    first_result = query.search_meta["results"][0]
    evidence = _ocr_evidence(first_result["video_id"], first_result["frame_id"])
    first_result["ocr_evidence"] = evidence
    query.search_meta["ocr_provenance"] = _ocr_provenance()
    ws.save(workspace)

    slots = [
        _slot(result["rank"], result["video_id"], result["frame_id"], frame_ids=result["frame_ids"])
        for result in query.search_meta["results"]
    ]
    slots[0]["ocr_evidence"] = deepcopy(evidence)
    slots[0]["machine"]["ocrEvidence"] = deepcopy(evidence)
    locked = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/lock",
        json={"slots": slots},
    )
    assert locked.status_code == 200, locked.json()
    locked_query = _query_of(locked.json(), "query-p1-2-kis")
    assert locked_query["lock"]["machine_evidence_sha256"]

    tampered = deepcopy(locked_query["slots"])
    tampered[0]["machine"]["ocrEvidence"]["occurrences"][1]["source_n"] = 9
    tampered[0]["ocr_evidence"]["occurrences"][1]["source_n"] = 9
    response = client.put(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/review",
        json={"slots": tampered, "kind": "rank"},
    )

    assert response.status_code == 422
    assert "machine frame, ranking, or evidence" in response.json()["detail"]


def _lock(client, workspace_id: str, query_id: str = "query-p1-2-kis", **kwargs) -> dict:
    stored = ws.load(workspace_id).queries[query_id].search_meta["results"]
    slots = [
        _slot(r["rank"], r["video_id"], r["frame_id"], frame_ids=r["frame_ids"]) for r in stored
    ]
    body = {"slots": slots}
    body.update(kwargs)
    response = client.post(f"/api/aic/workspace/{workspace_id}/query/{query_id}/lock", json=body)
    assert response.status_code == 200, response.json()
    return response.json()


def test_locking_freezes_the_ranking_and_leaves_the_query_needing_review(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _search(client, workspace_id)

    query = _query_of(_lock(client, workspace_id), "query-p1-2-kis")

    assert query["locked"] is True
    assert "LOCKED" in query["badges"]
    assert query["state"] == ws.NEEDS_REVIEW
    assert all(s["machine"] is not None for s in query["slots"])
    kinds = [
        e["kind"] for e in client.get(f"/api/aic/workspace/{workspace_id}/ledger").json()["entries"]
    ]
    assert "lock" in kinds


def test_searching_a_locked_query_is_refused(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _search(client, workspace_id)
    _lock(client, workspace_id)

    response = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/search", json={}
    )
    assert response.status_code == 409
    assert "Discard the lock" in response.json()["detail"]


def test_editing_the_search_text_of_a_locked_query_is_refused(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _search(client, workspace_id)
    _lock(client, workspace_id)

    response = client.patch(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis",
        json={"search_text_vi": "một truy vấn khác"},
    )
    assert response.status_code == 409


def test_discarding_a_lock_returns_the_query_to_not_searched(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _search(client, workspace_id)
    _lock(client, workspace_id)

    view = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/discard-lock", json={}
    ).json()

    query = _query_of(view, "query-p1-2-kis")
    assert query["locked"] is False
    assert query["state"] == ws.NOT_SEARCHED
    assert query["slots"] == []


def test_marking_reviewed_needs_no_mutation_at_all(client) -> None:
    """A KIS the engine got right is confirmed, not fiddled with.

    ``HUMAN_REVIEW_CONFIRMED`` is a separate thing from ``HUMAN_TOUCHED``
    precisely so nobody has to approve a row they were already happy with just
    to turn a gate green.
    """
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _search(client, workspace_id)
    _lock(client, workspace_id)

    view = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/confirm-review",
        json={"confirmed": True},
    ).json()

    query = _query_of(view, "query-p1-2-kis")
    assert query["state"] == ws.REVIEWED
    assert query["human_touched"] is False
    assert query["human_review_confirmed"] is True


def test_a_mutation_that_reopens_a_gate_sends_the_query_back_to_needs_review(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _search(client, workspace_id)
    view = _lock(client, workspace_id)
    client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/confirm-review",
        json={"confirmed": True},
    )

    # Approve rank 2 onto rank 1's identity: a collision the human just made.
    slots = _query_of(view, "query-p1-2-kis")["slots"]
    slots[1] = {
        **slots[1],
        "video_id": slots[0]["video_id"],
        "approvedFrameId": slots[0]["frame_id"],
        "approvalSource": "group_reassignment",
    }
    # The machine record must travel unchanged; only `approved` moves.
    slots[1]["machine"] = _query_of(view, "query-p1-2-kis")["slots"][1]["machine"]

    after = client.put(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/review",
        json={"slots": slots, "kind": "approval", "source": "group_reassignment"},
    )
    assert after.status_code == 200, after.json()
    query = _query_of(after.json(), "query-p1-2-kis")
    assert query["state"] == ws.NEEDS_REVIEW
    assert query["human_review_confirmed"] is False
    assert any(b["code"] == "collision" for b in query["blockers"])


def test_manual_injection_accepts_only_mapped_identity_and_records_ledger(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _search(client, workspace_id)
    _lock(client, workspace_id)
    client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/confirm-review",
        json={"confirmed": True},
    )
    current = client.get(f"/api/aic/workspace/{workspace_id}").json()
    query = _query_of(current, "query-p1-2-kis")
    slots = query["slots"]
    carrier = {
        **slots[-1],
        "approvedVideoId": "L21_V002",
        "approvedFrameId": 1725,
        "approvalSource": "manual_injection",
        "frame_id": 1725,
        "frame_ids": [1725],
    }
    injected = [carrier, *slots[:-1]]

    response = client.put(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/review",
        json={
            "slots": injected,
            "kind": "manual_injection",
            "rank": 1,
            "source": "manual_injection",
            "revision": current["revision"],
        },
    )

    assert response.status_code == 200, response.json()
    saved = _query_of(response.json(), "query-p1-2-kis")
    assert saved["slots"][0]["approvalSource"] == "manual_injection"
    assert saved["human_review_confirmed"] is False
    entries = client.get(f"/api/aic/workspace/{workspace_id}/ledger").json()["entries"]
    assert entries[-1]["kind"] == "manual_injection"
    assert entries[-1]["source"] == "manual_injection"


def test_within_video_choice_records_source_and_invalidates_review_confirmation(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _search(client, workspace_id)
    _lock(client, workspace_id)
    client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/confirm-review",
        json={"confirmed": True},
    )
    current = client.get(f"/api/aic/workspace/{workspace_id}").json()
    slots = _query_of(current, "query-p1-2-kis")["slots"]
    slots[0] = {
        **slots[0],
        "approvedVideoId": slots[0]["video_id"],
        "approvedFrameId": slots[0]["frame_id"],
        "approvalSource": "within_video_search",
    }

    response = client.put(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/review",
        json={
            "slots": slots,
            "kind": "within_video_search",
            "rank": 1,
            "source": "within_video_search",
            "revision": current["revision"],
        },
    )

    assert response.status_code == 200, response.json()
    saved = _query_of(response.json(), "query-p1-2-kis")
    assert saved["slots"][0]["approvalSource"] == "within_video_search"
    assert saved["human_review_confirmed"] is False
    entries = client.get(f"/api/aic/workspace/{workspace_id}/ledger").json()["entries"]
    assert entries[-1]["kind"] == "within_video_search"
    assert entries[-1]["source"] == "within_video_search"

    bad = [dict(slot) for slot in saved["slots"]]
    bad[0] = {
        **bad[0],
        "approvedFrameId": int(bad[0]["approvedFrameId"]) + 1,
        "frame_id": int(bad[0]["approvedFrameId"]) + 1,
    }
    rejected = client.put(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/review",
        json={
            "slots": bad,
            "kind": "manual_injection",
            "source": "manual_injection",
            "revision": response.json()["revision"],
        },
    )
    assert rejected.status_code == 422
    assert "not an official mapped frame" in rejected.json()["detail"]


def test_confirming_a_query_that_still_has_blockers_is_refused(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id, query_id="query-p1-19-qa", query_type="qa")
    _search(client, workspace_id, "query-p1-19-qa")
    _lock(client, workspace_id, "query-p1-19-qa")

    response = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-19-qa/confirm-review",
        json={"confirmed": True},
    )
    assert response.status_code == 409
    assert "empty answer scores 0" in response.json()["detail"]


def test_a_qa_answer_confirms_against_rank_1_identity(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id, query_id="query-p1-19-qa", query_type="qa")
    _search(client, workspace_id, "query-p1-19-qa")
    view = _lock(client, workspace_id, "query-p1-19-qa")
    rank1 = _query_of(view, "query-p1-19-qa")["slots"][0]

    after = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-19-qa/answer",
        json={"answer": "hai câu thơ", "confirm": True},
    ).json()

    query = _query_of(after, "query-p1-19-qa")
    assert query["qa_status"] == "ok"
    assert query["answer_confirmation"]["video_id"] == rank1["video_id"]
    assert query["answer_confirmation"]["frame_id"] == rank1["frame_id"]
    assert query["answer_confirmation"]["snapshot_id"] == query["lock"]["snapshot_id"]


def test_qa_rank1_timeline_change_requires_reconfirm_before_pack(client) -> None:
    """E2E 4: changing rank 1 makes Q&A stale until the human confirms again."""
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id, query_id="q9", query_type="qa")
    service = aic_routes.get_service()
    _expand_temporary_corpus_past_global_top(service)
    _search(client, workspace_id, "q9")
    _lock(client, workspace_id, "q9")
    answered = client.post(
        f"/api/aic/workspace/{workspace_id}/query/q9/answer",
        json={"answer": "hai câu thơ", "confirm": True},
    )
    assert answered.status_code == 200, answered.json()
    confirmed = client.post(
        f"/api/aic/workspace/{workspace_id}/query/q9/confirm-review",
        json={"confirmed": True},
    )
    assert confirmed.status_code == 200, confirmed.json()
    current = confirmed.json()
    slots = _query_of(current, "q9")["slots"]
    occupied = {(slot["video_id"], slot["frame_id"]) for slot in slots}
    video_id = slots[0]["video_id"]
    target = next(
        row
        for row in service.video_rows(service.default_corpus_dir())[video_id]
        if (video_id, row.frame_idx) not in occupied
    )
    slots[0] = {
        **slots[0],
        "approvedVideoId": video_id,
        "approvedFrameId": target.frame_idx,
        "approvalSource": "within_video_search",
        "frame_id": target.frame_idx,
        "frame_ids": [target.frame_idx],
        "n": target.n,
        "pts_time": target.pts_time,
    }
    changed = client.put(
        f"/api/aic/workspace/{workspace_id}/query/q9/review",
        json={
            "slots": slots,
            "kind": "within_video_search",
            "rank": 1,
            "source": "within_video_search",
            "revision": current["revision"],
        },
    )
    assert changed.status_code == 200, changed.json()
    changed_query = _query_of(changed.json(), "q9")
    assert changed_query["qa_status"] == "stale"
    assert changed_query["human_review_confirmed"] is False

    refused = client.post(
        f"/api/aic/workspace/{workspace_id}/query/q9/pack", json={"in_pack": True}
    )
    assert refused.status_code == 409

    reconfirmed = client.post(
        f"/api/aic/workspace/{workspace_id}/query/q9/answer",
        json={"confirm": True},
    )
    assert reconfirmed.status_code == 200, reconfirmed.json()
    reviewed_again = client.post(
        f"/api/aic/workspace/{workspace_id}/query/q9/confirm-review",
        json={"confirmed": True},
    )
    assert reviewed_again.status_code == 200, reviewed_again.json()
    packed = client.post(f"/api/aic/workspace/{workspace_id}/query/q9/pack", json={"in_pack": True})
    assert packed.status_code == 200, packed.json()


def test_an_answer_over_the_official_ceiling_is_refused(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id, query_id="query-p1-19-qa", query_type="qa")
    response = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-19-qa/answer",
        json={"answer": "x" * 101},
    )
    assert response.status_code == 422


def test_the_review_endpoint_refuses_a_stale_revision(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _search(client, workspace_id)
    view = _lock(client, workspace_id)

    response = client.put(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/review",
        json={
            "slots": _query_of(view, "query-p1-2-kis")["slots"],
            "kind": "rank",
            "revision": view["revision"] - 5,
        },
    )
    assert response.status_code == 409


# --- degraded retrieval ---------------------------------------------------- #


def test_a_query_with_no_english_comes_back_degraded_and_cannot_be_locked(client) -> None:
    """P0-4: one arm down is not a reason to freeze an answer.

    The stub deployment runs an English arm and a Vietnamese one with the NMT
    off, so a Vietnamese-only query really does lose an arm — the same shape as
    a tower failing to load on the night.
    """
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id, search_text_en="")
    view = _search(client, workspace_id)

    query = _query_of(view, "query-p1-2-kis")
    assert query["state"] == ws.MACHINE_RESULT_DEGRADED
    assert "DEGRADED" in query["badges"]

    stored = ws.load(workspace_id).queries["query-p1-2-kis"].search_meta["results"]
    slots = [
        _slot(r["rank"], r["video_id"], r["frame_id"], frame_ids=r["frame_ids"]) for r in stored
    ]
    refused = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/lock", json={"slots": slots}
    )
    assert refused.status_code == 409
    assert "degraded run" in refused.json()["detail"]


def test_debug_lock_is_the_only_way_through_and_it_marks_the_query_forever(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id, search_text_en="")
    _search(client, workspace_id)

    view = _lock(client, workspace_id, debug_lock=True)

    query = _query_of(view, "query-p1-2-kis")
    assert query["locked"] is True
    assert "NON-STANDARD" in query["badges"]
    assert "DEGRADED" in query["badges"]
    # And it can never be clean, so it can never reach the pack.
    assert any(b["code"] == "non_standard" for b in query["blockers"])
    refused = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/confirm-review",
        json={"confirmed": True},
    )
    assert refused.status_code == 409


def test_an_advanced_search_marks_the_ranking_non_standard(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    view = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/search",
        json={"advanced": True, "k": 17},
    ).json()

    query = _query_of(view, "query-p1-2-kis")
    assert query["search_meta"]["non_standard"] is True
    assert query["search_meta"]["profile_used"]["k"] == 17

    locked = _lock(client, workspace_id)
    assert "NON-STANDARD" in _query_of(locked, "query-p1-2-kis")["badges"]


def test_video_cap_experiment_is_recorded_and_cannot_enter_official_pack(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    response = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/search",
        json={"advanced": True, "max_slots_per_video": 3},
    )

    assert response.status_code == 200, response.json()
    query = _query_of(response.json(), "query-p1-2-kis")
    assert query["search_meta"]["non_standard"] is True
    assert query["search_meta"]["profile_used"]["max_slots_per_video"] == 3
    counts: dict[str, int] = {}
    for item in query["search_meta"]["results"]:
        counts[item["video_id"]] = counts.get(item["video_id"], 0) + 1
    assert max(counts.values()) <= 3

    locked = _lock(client, workspace_id)
    locked_query = _query_of(locked, "query-p1-2-kis")
    assert "NON-STANDARD" in locked_query["badges"]
    assert any(blocker["code"] == "non_standard" for blocker in locked_query["blockers"])


# --- freeze / pack --------------------------------------------------------- #


@pytest.fixture
def one_query_round(tmp_path, monkeypatch):
    """Install a one-query official manifest so a one-query pack can be complete.

    In production these two facts come from the environment and default to
    ``data/eval/query_manifest_btc.jsonl`` / 100. A test that wants a pack to
    reach ``upload_ready`` has to install its fixture manifest deliberately —
    since R4-01 no manifest is official merely by being passed in the request.
    """
    path = tmp_path / "manifest.jsonl"
    path.write_text(
        json.dumps(
            {"query_id": "query-p1-2-kis", "type": "kis", "source_filename": "query-p1-2-kis.txt"}
        )
        + "\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(aic_routes, "REPO_ROOT", tmp_path.resolve())
    monkeypatch.setattr(aic_routes, "OFFICIAL_MANIFEST", path)
    monkeypatch.setattr(
        aic_routes, "OFFICIAL_MANIFEST_SHA256_PIN", aic_routes.official.sha256_file(path)
    )
    monkeypatch.setattr(aic_routes, "EXPECTED_QUERY_COUNT", 1)
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    return path


def test_freeze_is_refused_when_the_pack_is_short_of_the_manifest(client) -> None:
    """The default round expects 100 queries; a one-query pack is not coverage."""
    workspace_id = _new_workspace(client)
    _reviewed_and_packed(client, workspace_id)

    response = client.post(f"/api/aic/workspace/{workspace_id}/freeze", json={})
    assert response.status_code == 409
    assert "No trusted manifest is bound" in response.json()["detail"]


@pytest.fixture
def two_query_round(tmp_path, monkeypatch):
    """A round of two queries, of which the workspace will only answer one.

    The point of the fixture is the *gap*: a one-query manifest makes a
    one-query pack complete, which is the state this test is not about.
    """
    path = tmp_path / "manifest2.jsonl"
    path.write_text(
        "".join(
            json.dumps({"query_id": qid, "type": "kis", "source_filename": qid + ".txt"}) + chr(10)
            for qid in ("query-p1-2-kis", "query-p1-3-kis")
        ),
        encoding="utf-8",
    )
    # Only the answered query has a file here. With BTC's real directory the
    # export refuses a file that has no answer — right on submission night, and
    # a separate subject from the coverage waiver under test.
    files = tmp_path / "btc_pkg"
    files.mkdir()
    (files / "query-p1-2-kis.txt").write_text("mô tả câu hỏi", encoding="utf-8")
    monkeypatch.setattr(aic_routes, "REPO_ROOT", tmp_path.resolve())
    monkeypatch.setattr(aic_routes, "OFFICIAL_MANIFEST", path)
    monkeypatch.setattr(
        aic_routes, "OFFICIAL_MANIFEST_SHA256_PIN", aic_routes.official.sha256_file(path)
    )
    monkeypatch.setattr(aic_routes, "EXPECTED_QUERY_COUNT", 2)
    monkeypatch.setattr(aic_routes, "BTC_QUERY_FILES_DIR", str(files))
    return path


@pytest.fixture
def one_query_pack_round(tmp_path, monkeypatch):
    """Canonical query id plus isolated export root for an upload-ready E2E."""
    path = tmp_path / "manifest-pack.jsonl"
    path.write_text(json.dumps({"query_id": "q1", "type": "kis"}) + "\n", encoding="utf-8")
    monkeypatch.setattr(aic_routes, "REPO_ROOT", tmp_path.resolve())
    monkeypatch.setattr(aic_routes, "OFFICIAL_MANIFEST", path)
    monkeypatch.setattr(
        aic_routes, "OFFICIAL_MANIFEST_SHA256_PIN", aic_routes.official.sha256_file(path)
    )
    monkeypatch.setattr(aic_routes, "EXPECTED_QUERY_COUNT", 1)
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    return path


def test_an_incomplete_freeze_is_possible_but_can_never_be_upload_ready(
    two_query_round, client
) -> None:
    """The rehearsal path, and the promise that it cannot be mistaken for a submission.

    Without ``allow_incomplete`` a partial round cannot reach Pack at all, so
    the debug-export switch on the next screen is unreachable and the last step
    of the night gets rehearsed live. With it, coverage is waived — and nothing
    else is: every packed query is still locked, REVIEWED, baseline and
    blocker-free, and the resulting pack is stamped so it can never come back
    ``upload_ready``.
    """
    workspace_id = _new_workspace(client)
    _reviewed_and_packed(client, workspace_id)

    refused = client.post(f"/api/aic/workspace/{workspace_id}/freeze", json={})
    assert refused.status_code == 409
    assert "coverage is 1/2" in refused.json()["detail"]

    body = client.post(
        f"/api/aic/workspace/{workspace_id}/freeze",
        json={"allow_incomplete": True, "note": "rehearsal"},
    )
    assert body.status_code == 200, body.json()
    freeze = body.json()["freeze"]
    assert freeze["incomplete"] is True

    packed = client.post(
        f"/api/aic/workspace/{workspace_id}/pack",
        json={
            "expect_reviewed_sha256": freeze["reviewed_sha256"],
            "require_complete": False,
            "debug_export": True,
        },
    )
    assert packed.status_code == 200, packed.json()
    submission = packed.json()["submission"]
    assert submission["from_incomplete_freeze"] is True
    assert submission["upload_ready"] is False
    assert submission["coverage_ok"] is False


def test_the_freeze_records_the_revision_it_is_saved_at(two_query_round, client) -> None:
    """Off by one and the round is unpackable.

    The freeze is itself a write, so recording ``workspace.revision`` before the
    save left the record one behind the workspace the moment it existed. The
    submission screen reads "freeze.revision != revision" as *the round moved
    since the freeze* — so every freeze was born stale and Pack was never
    reachable, no matter how correct the round was.
    """
    workspace_id = _new_workspace(client)
    _reviewed_and_packed(client, workspace_id)

    view = client.post(
        f"/api/aic/workspace/{workspace_id}/freeze",
        json={"allow_incomplete": True},
    ).json()

    assert view["freeze"]["revision"] == view["revision"]


def test_an_unreviewed_query_stays_out_of_the_pack_unless_asked_for(client) -> None:
    """The waiver is opt-in per query, never a side effect of the freeze switch.

    ``allow_incomplete`` waives the REVIEWED *gate*; it does not sweep queries
    into the pack on the operator's behalf. A round where nobody has packed
    anything is still an empty pack, and an empty pack is still refused.
    """
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _search(client, workspace_id)
    _lock(client, workspace_id)

    response = client.post(
        f"/api/aic/workspace/{workspace_id}/freeze", json={"allow_incomplete": True}
    )
    assert response.status_code == 409
    assert "pack is empty" in response.json()["detail"]


def test_packing_an_unreviewed_query_says_out_loud_what_it_costs(client) -> None:
    """Refused by default, and the refusal names the two flags that allow it."""
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _search(client, workspace_id)
    _lock(client, workspace_id)

    refused = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/pack",
        json={"in_pack": True},
    )
    assert refused.status_code == 409
    detail = refused.json()["detail"]
    assert "allow_unreviewed" in detail and "allow_incomplete" in detail
    assert "never be upload_ready" in detail


def test_the_safety_pack_needs_no_review_and_can_never_be_upload_ready(
    two_query_round, client
) -> None:
    """SoiMat §3, 19g55: a machine-only pack, before anybody has looked.

    The runbook schedules this an hour and a half before the review round ends,
    as insurance against losing the night. While REVIEWED was mandatory the only
    ways to produce it were to press REVIEWED on queries nobody had seen — the
    overclaim every gate here exists to prevent — or to leave the UI for the
    CLI. So the waiver exists, it is asked for explicitly at both ends, and what
    it buys can never be mistaken for the reviewed article.
    """
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _search(client, workspace_id)
    _lock(client, workspace_id)

    packed = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/pack",
        json={"in_pack": True, "allow_unreviewed": True},
    )
    assert packed.status_code == 200, packed.json()

    frozen = client.post(
        f"/api/aic/workspace/{workspace_id}/freeze",
        json={"allow_incomplete": True, "note": "safety pack, unreviewed"},
    )
    assert frozen.status_code == 200, frozen.json()
    freeze = frozen.json()["freeze"]
    assert freeze["incomplete"] is True
    assert freeze["unreviewed"] == ["query-p1-2-kis"]

    submission = client.post(
        f"/api/aic/workspace/{workspace_id}/pack",
        json={
            "expect_reviewed_sha256": freeze["reviewed_sha256"],
            "require_complete": False,
            "debug_export": True,
        },
    ).json()["submission"]
    assert submission["from_incomplete_freeze"] is True
    assert submission["upload_ready"] is False


def test_the_waiver_does_not_touch_any_other_gate(client) -> None:
    """A Q&A with no answer is still refused — the waiver is about review only."""
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id, query_id="query-p1-9-qa", query_type="qa")
    _search(client, workspace_id, "query-p1-9-qa")
    _lock(client, workspace_id, "query-p1-9-qa")

    refused = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-9-qa/pack",
        json={"in_pack": True, "allow_unreviewed": True},
    )
    assert refused.status_code == 409
    assert "answer" in refused.json()["detail"].lower()


def test_explicit_test_zip_allows_unreviewed_and_partial_btc_names_but_final_refuses(
    two_query_round, client, tmp_path, monkeypatch
) -> None:
    # The real BTC directory contains unanswered queries too. A deliberate Test
    # ZIP may omit those, but never invent an answer or an alternative filename.
    files = Path(aic_routes.BTC_QUERY_FILES_DIR)
    (files / "query-p1-3-kis.txt").write_text("unanswered fixture", encoding="utf-8")
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _search(client, workspace_id)
    _lock(client, workspace_id)
    client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/pack",
        json={"in_pack": True, "allow_unreviewed": True},
    )
    base = f"/api/aic/workspace/{workspace_id}"
    freeze = client.post(base + "/freeze", json={"allow_incomplete": True}).json()["freeze"]
    assert freeze["rehearsal"] is True
    final = client.post(
        base + "/pack",
        json={
            "expect_reviewed_sha256": freeze["reviewed_sha256"],
            "package_mode": "final",
        },
    )
    assert final.status_code == 409 and "REVIEWED" in final.json()["detail"]
    result = client.post(
        base + "/pack",
        json={
            "expect_reviewed_sha256": freeze["reviewed_sha256"],
            "package_mode": "test",
        },
    )
    assert result.status_code == 200, result.json()
    submission = result.json()["submission"]
    assert submission["package_mode"] == "test"
    assert submission["upload_ready"] is False
    assert Path(submission["zip_path"]).name == "submission_TEST_DO_NOT_UPLOAD.zip"
    assert Path(submission["zip_path"]).is_file()
    portable = json.loads(
        (Path(submission["out_dir"]) / "export_manifest.json").read_text(encoding="utf-8")
    )
    assert portable["package_mode"] == "test" and portable["upload_ready"] is False
    assert portable["unreviewed_queries"] == ["query-p1-2-kis"]
    assert ws.read_ledger(workspace_id)[-1]["upload_ready"] is False


def test_even_complete_reviewed_rehearsal_cannot_be_final(client, one_query_pack_round) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id, query_id="q1")
    _expand_temporary_corpus_past_global_top(aic_routes.get_service())
    _search(client, workspace_id, "q1")
    _lock(client, workspace_id, "q1")
    _finish_reviewed_pack(client, workspace_id, "q1")
    base = f"/api/aic/workspace/{workspace_id}"
    freeze = client.post(base + "/freeze", json={"allow_incomplete": True}).json()["freeze"]
    assert freeze["rehearsal"] is True
    assert freeze["incomplete"] is False
    response = client.post(
        base + "/pack",
        json={
            "expect_reviewed_sha256": freeze["reviewed_sha256"],
            "package_mode": "final",
        },
    )
    assert response.status_code == 409
    final_freeze = client.post(base + "/freeze", json={}).json()["freeze"]
    result = client.post(
        base + "/pack",
        json={
            "expect_reviewed_sha256": final_freeze["reviewed_sha256"],
            "package_mode": "final",
        },
    )
    assert result.status_code == 200, result.json()
    assert result.json()["submission"]["package_mode"] == "final"
    assert result.json()["submission"]["upload_ready"] is True


def test_test_zip_without_btc_names_is_diagnostic_and_uses_safe_query_ids(
    client, tmp_path, monkeypatch
) -> None:
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id, query_id="query-p2-1-kis")
    _search(client, workspace_id, "query-p2-1-kis")
    _lock(client, workspace_id, "query-p2-1-kis")
    base = f"/api/aic/workspace/{workspace_id}"
    client.post(
        base + "/query/query-p2-1-kis/pack", json={"in_pack": True, "allow_unreviewed": True}
    )
    freeze = client.post(base + "/freeze", json={"allow_incomplete": True}).json()["freeze"]
    result = client.post(
        base + "/pack",
        json={"expect_reviewed_sha256": freeze["reviewed_sha256"], "package_mode": "test"},
    )
    assert result.status_code == 200, result.json()
    submission = result.json()["submission"]
    assert submission["upload_ready"] is False
    assert submission["package_mode"] == "test"
    from zipfile import ZipFile

    with ZipFile(submission["zip_path"]) as archive:
        assert "submission/query-p2-1-kis.csv" in archive.namelist()


def test_freeze_is_refused_while_a_query_is_unreviewed(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _search(client, workspace_id)
    _lock(client, workspace_id)

    response = client.post(f"/api/aic/workspace/{workspace_id}/freeze", json={})
    assert response.status_code == 409
    assert "pack is empty" in response.json()["detail"]


def test_a_query_cannot_enter_the_pack_before_it_is_reviewed(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _search(client, workspace_id)
    _lock(client, workspace_id)

    response = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/pack", json={"in_pack": True}
    )
    assert response.status_code == 409
    assert "REVIEWED" in response.json()["detail"]


def _reviewed_and_packed(client, workspace_id: str) -> dict:
    _paste(client, workspace_id)
    _search(client, workspace_id)
    _lock(client, workspace_id)
    client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/confirm-review",
        json={"confirmed": True},
    )
    return client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/pack",
        json={"in_pack": True},
    ).json()


def test_freeze_writes_the_reviewed_rows_and_hashes_them_server_side(
    client, one_query_round
) -> None:
    """U3: the ``--expect-ranked-sha256`` value is computed here, never in a browser."""
    workspace_id = _new_workspace(client)
    _reviewed_and_packed(client, workspace_id)

    view = client.post(f"/api/aic/workspace/{workspace_id}/freeze", json={"note": "t"})
    assert view.status_code == 200, view.json()
    freeze = view.json()["freeze"]

    assert len(freeze["reviewed_sha256"]) == 64
    from pathlib import Path

    from backend.aic import official

    assert official.sha256_file(Path(freeze["ranked_csv"])) == freeze["reviewed_sha256"]
    assert Path(freeze["freeze_json"]).exists()


def _expand_temporary_corpus_past_global_top(service) -> None:
    """Give one test's synthetic two-video corpus more than 100 official rows."""
    corpus_path = next(iter(service.arms.values())).corpus_dir
    rows = [
        CorpusRow(
            row=index,
            video_id="L21_V001" if index < 120 else "L21_V002",
            n=(index % 120) + 1,
            frame_idx=1000 + (index % 120) * 25,
            pts_time=float(index % 120),
            shot_id=(index % 120) // 3,
        )
        for index in range(240)
    ]
    features = np.zeros((len(rows), 2), dtype=np.float32)
    features[:, 0] = np.linspace(1.0, 0.2, len(rows))
    save_corpus(Corpus(features=features, rows=rows), corpus_path)


def _finish_reviewed_pack(client, workspace_id: str, query_id: str) -> dict:
    confirmed = client.post(
        f"/api/aic/workspace/{workspace_id}/query/{query_id}/confirm-review",
        json={"confirmed": True, "operator": "e2e"},
    )
    assert confirmed.status_code == 200, confirmed.json()
    picked = client.post(
        f"/api/aic/workspace/{workspace_id}/query/{query_id}/pack",
        json={"in_pack": True},
    )
    assert picked.status_code == 200, picked.json()
    frozen = client.post(f"/api/aic/workspace/{workspace_id}/freeze", json={})
    assert frozen.status_code == 200, frozen.json()
    freeze = frozen.json()["freeze"]
    packed = client.post(
        f"/api/aic/workspace/{workspace_id}/pack",
        json={
            "expect_reviewed_sha256": freeze["reviewed_sha256"],
            "require_complete": True,
        },
    )
    assert packed.status_code == 200, packed.json()
    return packed.json()["submission"]


def test_normal_kis_import_translation_to_upload_ready_pack(client, tmp_path, monkeypatch) -> None:
    """E2E 1: package import -> generated EN -> search/review/freeze/pack."""
    source = tmp_path / "btc-package"
    source.mkdir()
    original_vi = "một người dẫn chương trình đứng trước bản tin\n"
    (source / "query-p1-1-kis.txt").write_text(original_vi, encoding="utf-8", newline="")
    imported = build_rows(source, translator=lambda texts: ["a news anchor" for _ in texts])
    assert len(imported) == 1
    row = imported[0]
    assert row["query_vi"] == original_vi
    assert row["query_en"] == "a news anchor"

    from backend.aic.query_manifest import build_query_manifest

    manifest = tmp_path / "manifest-imported.jsonl"
    manifest.write_text(
        "".join(
            json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n"
            for item in build_query_manifest(source)
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(aic_routes, "REPO_ROOT", tmp_path.resolve())
    monkeypatch.setattr(aic_routes, "OFFICIAL_MANIFEST", manifest)
    monkeypatch.setattr(
        aic_routes, "OFFICIAL_MANIFEST_SHA256_PIN", aic_routes.official.sha256_file(manifest)
    )
    monkeypatch.setattr(aic_routes, "EXPECTED_QUERY_COUNT", 1)
    monkeypatch.setattr(aic_routes, "BTC_QUERY_FILES_DIR", str(source))
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")

    workspace_id = _new_workspace(client)
    _expand_temporary_corpus_past_global_top(aic_routes.get_service())
    _paste(
        client,
        workspace_id,
        query_id=row["id"],
        btc_source_text=row["query_vi"],
        search_text_vi=row["query_vi"],
        search_text_en=row["query_en"],
    )
    _search(client, workspace_id, row["id"])
    _lock(client, workspace_id, row["id"])
    submission = _finish_reviewed_pack(client, workspace_id, row["id"])

    assert submission["validator_valid"] is True
    assert submission["ranked_valid"] is True
    assert submission["upload_ready"] is True, submission


def test_manual_mapped_rescue_reaches_valid_upload_ready_pack(client, one_query_pack_round) -> None:
    """E2E 2: locator -> official snap -> manual injection -> valid pack."""
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id, query_id="q1")
    service = aic_routes.get_service()
    _expand_temporary_corpus_past_global_top(service)
    _search(client, workspace_id, "q1")
    locked = _lock(client, workspace_id, "q1")
    slots = _query_of(locked, "q1")["slots"]
    global_identities = {(slot["video_id"], slot["frame_id"]) for slot in slots}
    selected_video = slots[0]["video_id"]
    official_rows = service.video_rows(service.default_corpus_dir())[selected_video]
    target = next(
        row for row in official_rows if (row.video_id, row.frame_idx) not in global_identities
    )

    preview = client.get(
        f"/api/aic/mapped-preview/{selected_video}",
        params={"timestamp": target.pts_time},
    )
    assert preview.status_code == 200, preview.json()
    mapped = preview.json()["data"]
    assert mapped["official_mapped"] is True
    assert mapped["snapped_frame_idx"] == target.frame_idx

    carrier = {
        **slots[-1],
        "approvedVideoId": selected_video,
        "approvedFrameId": target.frame_idx,
        "approvalSource": "manual_injection",
        "frame_id": target.frame_idx,
        "frame_ids": [target.frame_idx],
        "n": mapped["target"]["n"],
        "pts_time": mapped["target"]["pts_time"],
        "keyframe_path": mapped["target"]["keyframe_path"],
        "keyframe_url": mapped["target"]["keyframe_url"],
        "keyframe_available": mapped["target"]["keyframe_available"],
    }
    injected = [carrier, *slots[:-1]]
    reviewed = client.put(
        f"/api/aic/workspace/{workspace_id}/query/q1/review",
        json={
            "slots": injected,
            "kind": "manual_injection",
            "rank": 1,
            "source": "manual_injection",
            "revision": locked["revision"],
        },
    )
    assert reviewed.status_code == 200, reviewed.json()

    submission = _finish_reviewed_pack(client, workspace_id, "q1")
    assert submission["validator_valid"] is True
    assert submission["ranked_valid"] is True
    assert submission["upload_ready"] is True
    assert Path(submission["zip_path"]).exists()


def test_within_video_rescue_reaches_valid_upload_ready_pack(client, one_query_pack_round) -> None:
    """E2E 3: a frame outside global survivors can still become official bytes."""
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id, query_id="q1")
    # This test needs more official frames than the global submission ceiling.
    # Expand only this test's temporary corpus before its first load.
    service = aic_routes.get_service()
    _expand_temporary_corpus_past_global_top(service)
    _search(client, workspace_id, "q1")
    locked = _lock(client, workspace_id, "q1")
    query = _query_of(locked, "q1")
    slots = query["slots"]
    global_identities = {(slot["video_id"], slot["frame_id"]) for slot in slots}
    selected_video = slots[0]["video_id"]

    local = client.post(
        "/api/aic/search-in-video",
        json={
            "workspace_id": workspace_id,
            "query_id": "q1",
            "video_id": selected_video,
        },
    )
    assert local.status_code == 200, local.json()
    candidate = next(
        item
        for item in local.json()["results"]
        if (item["video_id"], item["frame_id"]) not in global_identities
    )

    slots[0] = {
        **slots[0],
        "approvedVideoId": candidate["video_id"],
        "approvedFrameId": candidate["frame_id"],
        "approvalSource": "within_video_search",
        "frame_id": candidate["frame_id"],
        "frame_ids": [candidate["frame_id"]],
        "n": candidate["n"],
        "pts_time": candidate["pts_time"],
        "keyframe_path": candidate["keyframe_path"],
        "keyframe_url": candidate["keyframe_url"],
        "keyframe_available": candidate["keyframe_available"],
    }
    reviewed = client.put(
        f"/api/aic/workspace/{workspace_id}/query/q1/review",
        json={
            "slots": slots,
            "kind": "within_video_search",
            "rank": 1,
            "source": "within_video_search",
            "revision": locked["revision"],
        },
    )
    assert reviewed.status_code == 200, reviewed.json()
    submission = _finish_reviewed_pack(client, workspace_id, "q1")
    assert submission["validator_valid"] is True
    assert submission["ranked_valid"] is True
    assert submission["upload_ready"] is True
    assert Path(submission["zip_path"]).exists()


def test_pack_refuses_a_sha_that_is_not_the_frozen_one(client, one_query_round) -> None:
    workspace_id = _new_workspace(client)
    _reviewed_and_packed(client, workspace_id)
    client.post(f"/api/aic/workspace/{workspace_id}/freeze", json={})

    response = client.post(
        f"/api/aic/workspace/{workspace_id}/pack",
        json={"expect_reviewed_sha256": "0" * 64, "require_complete": False},
    )
    assert response.status_code == 409
    assert "freeze again" in response.json()["detail"]


def test_pack_refuses_when_the_frozen_rows_changed_on_disk(client, one_query_round) -> None:
    workspace_id = _new_workspace(client)
    _reviewed_and_packed(client, workspace_id)
    view = client.post(f"/api/aic/workspace/{workspace_id}/freeze", json={}).json()
    from pathlib import Path

    Path(view["freeze"]["ranked_csv"]).write_text("tampered\n", encoding="utf-8")

    response = client.post(
        f"/api/aic/workspace/{workspace_id}/pack",
        json={
            "expect_reviewed_sha256": view["freeze"]["reviewed_sha256"],
            "require_complete": False,
        },
    )
    assert response.status_code == 409
    assert "nobody approved" in response.json()["detail"]


def test_pack_refuses_when_a_query_was_unpicked_after_the_freeze(client, one_query_round) -> None:
    workspace_id = _new_workspace(client)
    _reviewed_and_packed(client, workspace_id)
    view = client.post(f"/api/aic/workspace/{workspace_id}/freeze", json={}).json()
    client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/pack", json={"in_pack": False}
    )

    response = client.post(
        f"/api/aic/workspace/{workspace_id}/pack",
        json={
            "expect_reviewed_sha256": view["freeze"]["reviewed_sha256"],
            "require_complete": False,
        },
    )
    assert response.status_code == 409
    assert "changed since the freeze" in response.json()["detail"]


def test_a_new_freeze_clears_the_previous_submission_card(client, one_query_round) -> None:
    """Otherwise the ZIP on screen belongs to the state before the last fixes."""
    workspace_id = _new_workspace(client)
    _reviewed_and_packed(client, workspace_id)
    first = client.post(f"/api/aic/workspace/{workspace_id}/freeze", json={}).json()
    assert first["submission"] is None

    second = client.post(f"/api/aic/workspace/{workspace_id}/freeze", json={}).json()
    assert second["submission"] is None
    assert second["freeze"]["reviewed_sha256"] == first["freeze"]["reviewed_sha256"]


def _selection_policy(mode: str, depth: int, fallback: bool = False) -> dict:
    return {
        "mode": mode,
        "depth": depth,
        "fill_with_machine_fallback": fallback,
    }


def _set_query_selection_policy(client, workspace_id: str, policy: dict | None) -> dict:
    response = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/submission-policy",
        json={"policy": policy},
    )
    assert response.status_code == 200, response.json()
    return response.json()


def _select_machine_rank(client, workspace_id: str, action: str, rank: int) -> dict:
    response = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/submission-selection",
        json={"action": action, "original_rank": rank},
    )
    assert response.status_code == 200, response.json()
    return response.json()


def test_submission_membership_actions_preserve_the_machine_pool(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _search(client, workspace_id)
    locked = _lock(client, workspace_id)
    before = deepcopy(_query_of(locked, "query-p1-2-kis")["slots"])
    _set_query_selection_policy(client, workspace_id, _selection_policy("SELECTED_ONLY", 100))

    for rank in (17, 4, 1):
        view = _select_machine_rank(client, workspace_id, "add", rank)
    query = _query_of(view, "query-p1-2-kis")
    assert query["selected_for_submission"] == [17, 4, 1]
    assert [row["machine_rank"] for row in query["submission_preview"]["final_order"]] == [
        17,
        4,
        1,
    ]
    assert query["human_review_confirmed"] is False
    assert query["human_touched"] is False
    assert query["slots"] == before

    view = _select_machine_rank(client, workspace_id, "move_first", 1)
    assert _query_of(view, "query-p1-2-kis")["selected_for_submission"] == [1, 17, 4]
    view = _select_machine_rank(client, workspace_id, "move_down", 1)
    assert _query_of(view, "query-p1-2-kis")["selected_for_submission"] == [17, 1, 4]
    view = _select_machine_rank(client, workspace_id, "remove", 1)
    assert _query_of(view, "query-p1-2-kis")["selected_for_submission"] == [17, 4]
    response = client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/submission-selection",
        json={"action": "restore_machine"},
    )
    assert response.status_code == 200, response.json()
    query = _query_of(response.json(), "query-p1-2-kis")
    assert query["selected_for_submission"] == [4, 17]
    assert query["slots"] == before


def test_global_policy_and_visible_per_query_override_have_distinct_effects(client) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _search(client, workspace_id)
    locked = _lock(client, workspace_id)
    global_response = client.post(
        f"/api/aic/workspace/{workspace_id}/submission-policy",
        json={
            "policy": _selection_policy("TOP_N", 5, True),
            "revision": locked["revision"],
        },
    )
    assert global_response.status_code == 200, global_response.json()
    query = _query_of(global_response.json(), "query-p1-2-kis")
    assert query["submission_policy_source"] == "global"
    assert query["submission_preview"]["final_rows"] == 5

    override = _set_query_selection_policy(
        client, workspace_id, _selection_policy("SELECTED_ONLY", 3)
    )
    query = _query_of(override, "query-p1-2-kis")
    assert query["submission_policy_source"] == "query_override"
    assert query["submission_preview"]["final_rows"] == 0
    assert query["submission_preview"]["ready"] is False

    inherited = _set_query_selection_policy(client, workspace_id, None)
    query = _query_of(inherited, "query-p1-2-kis")
    assert query["submission_policy_source"] == "global"
    assert query["submission_preview"]["final_rows"] == 5


def test_selection_changes_keep_immutable_freeze_evidence_but_mark_it_stale(
    client, one_query_round
) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _search(client, workspace_id)
    _lock(client, workspace_id)
    _set_query_selection_policy(client, workspace_id, _selection_policy("SELECTED_ONLY", 100))
    for rank in (1, 2):
        _select_machine_rank(client, workspace_id, "add", rank)
    client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/confirm-review",
        json={"confirmed": True},
    )
    client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/pack",
        json={"in_pack": True},
    )
    frozen = client.post(f"/api/aic/workspace/{workspace_id}/freeze", json={}).json()
    frozen_revision = frozen["freeze"]["revision"]

    changed = _select_machine_rank(client, workspace_id, "move_first", 2)
    assert changed["freeze"]["revision"] == frozen_revision
    assert changed["revision"] > frozen_revision
    assert changed["submission"] is None
    response = client.post(
        f"/api/aic/workspace/{workspace_id}/pack",
        json={
            "expect_reviewed_sha256": frozen["freeze"]["reviewed_sha256"],
            "package_mode": "final",
        },
    )
    assert response.status_code == 409
    assert "revision changed since the freeze" in response.json()["detail"]

    fresh = client.post(f"/api/aic/workspace/{workspace_id}/freeze", json={}).json()
    changed = _set_query_selection_policy(
        client,
        workspace_id,
        _selection_policy("HUMAN_FIRST_WITH_OPTIONAL_MACHINE_TAIL", 5, True),
    )
    assert changed["freeze"]["revision"] == fresh["freeze"]["revision"]
    assert changed["revision"] > changed["freeze"]["revision"]


def test_preview_freeze_and_final_pack_have_exact_same_three_rows(
    client, one_query_round, tmp_path, monkeypatch
) -> None:
    btc_files = tmp_path / "btc-selection"
    btc_files.mkdir()
    (btc_files / "query-p1-2-kis.txt").write_text("query", encoding="utf-8")
    monkeypatch.setattr(aic_routes, "BTC_QUERY_FILES_DIR", str(btc_files))
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _search(client, workspace_id)
    _lock(client, workspace_id)
    _set_query_selection_policy(client, workspace_id, _selection_policy("SELECTED_ONLY", 100))
    for rank in (17, 4, 1):
        view = _select_machine_rank(client, workspace_id, "add", rank)
    preview = _query_of(view, "query-p1-2-kis")["submission_preview"]
    assert preview["final_rows"] == 3
    assert [row["submission_rank"] for row in preview["final_order"]] == [1, 2, 3]

    client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/confirm-review",
        json={"confirmed": True},
    )
    client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/pack",
        json={"in_pack": True},
    )
    frozen = client.post(f"/api/aic/workspace/{workspace_id}/freeze", json={}).json()
    freeze = frozen["freeze"]
    assert freeze["rows"] == 3
    frozen_rows = freeze["selection_snapshot"]["query-p1-2-kis"]["rows"]
    assert [row["identity"] for row in frozen_rows] == [
        row["identity"] for row in preview["final_order"]
    ]

    packed = client.post(
        f"/api/aic/workspace/{workspace_id}/pack",
        json={
            "expect_reviewed_sha256": freeze["reviewed_sha256"],
            "package_mode": "final",
        },
    )
    assert packed.status_code == 200, packed.json()
    submission = packed.json()["submission"]
    assert submission["total_rows"] == 3
    assert Path(freeze["ranked_csv"]).read_bytes() == Path(submission["ranked_csv"]).read_bytes()


def test_test_and_final_zip_share_exact_selection_semantics(
    client, one_query_round, tmp_path, monkeypatch
) -> None:
    btc_files = tmp_path / "btc-test-final-selection"
    btc_files.mkdir()
    (btc_files / "query-p1-2-kis.txt").write_text("query", encoding="utf-8")
    monkeypatch.setattr(aic_routes, "BTC_QUERY_FILES_DIR", str(btc_files))
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id)
    _search(client, workspace_id)
    _lock(client, workspace_id)
    _set_query_selection_policy(client, workspace_id, _selection_policy("SELECTED_ONLY", 100))
    for rank in (17, 4, 1):
        _select_machine_rank(client, workspace_id, "add", rank)
    client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/confirm-review",
        json={"confirmed": True},
    )
    client.post(
        f"/api/aic/workspace/{workspace_id}/query/query-p1-2-kis/pack",
        json={"in_pack": True},
    )

    test_freeze = client.post(f"/api/aic/workspace/{workspace_id}/freeze", json={}).json()["freeze"]
    test_pack = client.post(
        f"/api/aic/workspace/{workspace_id}/pack",
        json={
            "expect_reviewed_sha256": test_freeze["reviewed_sha256"],
            "package_mode": "test",
        },
    )
    assert test_pack.status_code == 200, test_pack.json()
    test_submission = test_pack.json()["submission"]

    final_freeze = client.post(f"/api/aic/workspace/{workspace_id}/freeze", json={}).json()[
        "freeze"
    ]
    final_pack = client.post(
        f"/api/aic/workspace/{workspace_id}/pack",
        json={
            "expect_reviewed_sha256": final_freeze["reviewed_sha256"],
            "package_mode": "final",
        },
    )
    assert final_pack.status_code == 200, final_pack.json()
    final_submission = final_pack.json()["submission"]

    assert test_submission["total_rows"] == final_submission["total_rows"] == 3
    assert (
        Path(test_submission["ranked_csv"]).read_bytes()
        == Path(final_submission["ranked_csv"]).read_bytes()
    )


# --------------------------------------------------------------------------- #
# R3 remaining-audit regressions: concurrency, counters and early TRAKE gates
# --------------------------------------------------------------------------- #


def _held_search(monkeypatch, query_ids: set[str]):
    """Hold retrieval after each route loaded its workspace, without sleeping."""

    original = aic_routes.aic_search
    entered = {query_id: threading.Event() for query_id in query_ids}
    release = threading.Event()

    def held(request):
        entered[request.query_id].set()
        assert release.wait(timeout=10), "test did not release held retrieval"
        return original(request)

    monkeypatch.setattr(aic_routes, "aic_search", held)
    return entered, release


def _post_search(client, workspace_id: str, query_id: str):
    return client.post(f"/api/aic/workspace/{workspace_id}/query/{query_id}/search", json={})


def _prepare_two_queries(client) -> str:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id, query_id="query-a")
    _paste(client, workspace_id, query_id="query-b")
    return workspace_id


def test_search_commit_preserves_query_created_while_inference_is_held(client, monkeypatch) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id, query_id="query-a")
    entered, release = _held_search(monkeypatch, {"query-a"})

    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(_post_search, client, workspace_id, "query-a")
        assert entered["query-a"].wait(timeout=10)
        created = _paste(client, workspace_id, query_id="query-b")
        assert _query_of(created, "query-b")["query_id"] == "query-b"
        release.set()
        assert pending.result(timeout=10).status_code == 200

    final = client.get(f"/api/aic/workspace/{workspace_id}").json()
    assert _query_of(final, "query-a")["search_meta"]["results"]
    assert _query_of(final, "query-b")["query_id"] == "query-b"


def test_search_commit_preserves_other_query_review_while_inference_is_held(
    client, monkeypatch
) -> None:
    workspace_id = _prepare_two_queries(client)
    _search(client, workspace_id, "query-b")
    locked = _lock(client, workspace_id, "query-b")
    before = _query_of(locked, "query-b")
    reviewed_slots = list(reversed(deepcopy(before["slots"])))
    entered, release = _held_search(monkeypatch, {"query-a"})

    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(_post_search, client, workspace_id, "query-a")
        assert entered["query-a"].wait(timeout=10)
        reviewed = client.put(
            f"/api/aic/workspace/{workspace_id}/query/query-b/review",
            json={"slots": reviewed_slots, "kind": "rank", "reason": "barrier regression"},
        )
        assert reviewed.status_code == 200, reviewed.json()
        release.set()
        assert pending.result(timeout=10).status_code == 200

    final = client.get(f"/api/aic/workspace/{workspace_id}").json()
    assert (
        _query_of(final, "query-b")["slots"][0]["originalRank"] == reviewed_slots[0]["originalRank"]
    )


def test_search_commit_preserves_other_query_selection_while_inference_is_held(
    client, monkeypatch
) -> None:
    workspace_id = _prepare_two_queries(client)
    _search(client, workspace_id, "query-b")
    _lock(client, workspace_id, "query-b")
    entered, release = _held_search(monkeypatch, {"query-a"})

    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(_post_search, client, workspace_id, "query-a")
        assert entered["query-a"].wait(timeout=10)
        selected = client.post(
            f"/api/aic/workspace/{workspace_id}/query/query-b/submission-selection",
            json={"action": "add", "original_rank": 17},
        )
        assert selected.status_code == 200, selected.json()
        release.set()
        assert pending.result(timeout=10).status_code == 200

    final = client.get(f"/api/aic/workspace/{workspace_id}").json()
    assert _query_of(final, "query-b")["selected_for_submission"] == [17]


def test_overlapping_search_commits_preserve_both_results(client, monkeypatch) -> None:
    workspace_id = _prepare_two_queries(client)
    entered, release = _held_search(monkeypatch, {"query-a", "query-b"})

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(_post_search, client, workspace_id, "query-a")
        second = pool.submit(_post_search, client, workspace_id, "query-b")
        assert entered["query-a"].wait(timeout=10)
        assert entered["query-b"].wait(timeout=10)
        release.set()
        assert first.result(timeout=10).status_code == 200
        assert second.result(timeout=10).status_code == 200

    final = client.get(f"/api/aic/workspace/{workspace_id}").json()
    assert _query_of(final, "query-a")["search_meta"]["results"]
    assert _query_of(final, "query-b")["search_meta"]["results"]


def test_search_conflicts_when_its_own_query_changes_during_inference(client, monkeypatch) -> None:
    workspace_id = _new_workspace(client)
    _paste(client, workspace_id, query_id="query-a")
    entered, release = _held_search(monkeypatch, {"query-a"})

    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(_post_search, client, workspace_id, "query-a")
        assert entered["query-a"].wait(timeout=10)
        changed = client.patch(
            f"/api/aic/workspace/{workspace_id}/query/query-a",
            json={"search_text_en": "operator changed this while search was running"},
        )
        assert changed.status_code == 200, changed.json()
        release.set()
        conflict = pending.result(timeout=10)

    assert conflict.status_code == 409
    final = client.get(f"/api/aic/workspace/{workspace_id}").json()
    assert _query_of(final, "query-a")["search_text_en"] == (
        "operator changed this while search was running"
    )


def test_round_counts_separate_confirmed_review_progress_from_ready_state() -> None:
    workspace = ws.Workspace(workspace_id="ws-counts")
    reviewed = _locked_query(slots=[_slot(1, "V1", 10)])
    reviewed.query_id = "reviewed"
    reviewed.human_review_confirmed = True
    ready = _locked_query(slots=[_slot(1, "V2", 20)])
    ready.query_id = "ready"
    ready.human_review_confirmed = True
    ready.in_pack = True
    not_reviewed = _locked_query(slots=[_slot(1, "V3", 30)])
    not_reviewed.query_id = "not-reviewed"
    workspace.queries = {q.query_id: q for q in (reviewed, ready, not_reviewed)}

    counts = ws.round_counts(workspace, mapped_only=True)

    assert counts["confirmed_review_count"] == 2
    assert counts[ws.REVIEWED] == 1
    assert counts[ws.READY] == 1


def test_round_counts_report_all_twelve_ready_queries_as_human_reviewed() -> None:
    workspace = ws.Workspace(workspace_id="ws-counts-twelve")
    for index in range(12):
        ready = _locked_query(slots=[_slot(1, f"V{index + 1}", 100 + index)])
        ready.query_id = f"q{index + 1}"
        ready.human_review_confirmed = True
        ready.in_pack = True
        workspace.queries[ready.query_id] = ready

    counts = ws.round_counts(workspace, mapped_only=True)

    assert counts["confirmed_review_count"] == 12
    assert counts[ws.READY] == 12
    assert counts[ws.REVIEWED] == 0


def test_trake_reverse_frame_tuple_is_invalid_without_optional_pts_times() -> None:
    query = _trake_query(3, [3])
    query.slots[0]["frame_ids"] = [300, 200, 100]
    query.slots[0].pop("event_pts_times", None)

    assert any("out of time order" in problem for problem in ws.trake_problems(query))


def test_reversed_trake_is_explicitly_invalid_and_cannot_confirm_or_freeze(client) -> None:
    workspace = ws.create(name="trake-order", operator="op")
    query = _trake_query(3, [3])
    query.query_id = "query-trake"
    query.in_pack = True
    workspace.queries[query.query_id] = query
    ws.save(workspace)
    reversed_slots = deepcopy(query.slots)
    reversed_slots[0]["frame_ids"] = [300, 200, 100]

    reviewed = client.put(
        f"/api/aic/workspace/{workspace.workspace_id}/query/{query.query_id}/review",
        json={"slots": reversed_slots, "kind": "trake_event"},
    )
    assert reviewed.status_code == 200, reviewed.json()
    invalid = _query_of(reviewed.json(), query.query_id)
    assert invalid["state"] == ws.NEEDS_REVIEW
    assert any(blocker["code"] == "trake_invalid" for blocker in invalid["blockers"])

    confirmed = client.post(
        f"/api/aic/workspace/{workspace.workspace_id}/query/{query.query_id}/confirm-review",
        json={"confirmed": True},
    )
    assert confirmed.status_code == 409
    frozen = client.post(f"/api/aic/workspace/{workspace.workspace_id}/freeze", json={})
    assert frozen.status_code == 409
