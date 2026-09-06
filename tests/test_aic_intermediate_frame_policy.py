"""Narrow contracts for the ±1-gated KIS/QA intermediate-frame mode."""

from __future__ import annotations

from copy import deepcopy

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from backend.aic import frames, provenance
from backend.aic import workspace as ws
from backend.api.aic_models import AicExportAnswer, AicExportRequest
from backend.api.aic_workspace_routes import (
    _assert_attempt_is_new,
    _assert_final_frame_authority,
    _attempt_diff,
    _bind_video_backed_provenance,
    _revalidate_workspace_attestations,
)


def _decoded_slot(frame: int = 101) -> dict:
    return {
        "rank": 1,
        "originalRank": 1,
        "video_id": "L21_V001",
        "frame_id": frame,
        "frame_ids": [frame],
        "removed": False,
        "machine": {
            "videoId": "L21_V001",
            "frameId": 100,
            "frameIds": [100],
        },
        "approvedFrameId": frame,
        "approvedVideoId": "L21_V001",
        "approvalSource": "decoded_manual",
        "pickedFrame": True,
        "pickedFrameIds": [frame],
    }


def _attestation(frame: int = 101, *, video: str = "L21_V001", **overrides) -> dict:
    return {
        "video_id": video,
        "source_video": video,
        "decoder_ordinal": frame,
        "serialized_frame_id": frame,
        "serialization_rule": "DECODER_ORDINAL_N",
        "numbering_evidence_class": "VIDEO_BACKED_N_OR_N_PLUS_1",
        "video_stable_identity": "a" * 64,
        "pixel_sha256": "b" * 64,
        "pixel_shape": [2, 2, 3],
        "decoded_pts_time": 4.04,
        "parent_mapped_anchor": {"video_id": video, "frame_id": 100, "rank": 1},
        **overrides,
    }


def _query(kind: str, frame: int = 101) -> ws.RoundQuery:
    slot = _decoded_slot(frame)
    record = _attestation(frame)
    slot["videoBackedProvenance"] = record
    provenance.DECODE_LEDGER.attest("L21_V001", frame, record)
    return ws.RoundQuery(
        query_id=f"q-{kind}",
        query_type=kind,
        locked=True,
        lock={"snapshot_id": "s"},
        slots=[slot],
        human_review_confirmed=True,
        answer="answer" if kind == "qa" else "",
        answer_confirmation=(
            {
                "answer": "answer",
                "video_id": "L21_V001",
                "frame_id": frame,
                "snapshot_id": "s",
                "visual_selection_sha256": ws.qa_visual_digest([slot]),
            }
            if kind == "qa"
            else None
        ),
        n_events=1 if kind == "trake" else None,
    )


def test_old_workspace_defaults_to_safe_policy() -> None:
    raw = ws.Workspace(workspace_id="ws-old").to_dict()
    raw.pop("submission_frame_policy")
    raw.pop("submission_attempts")
    loaded = ws.Workspace.from_dict(raw)
    assert loaded.submission_frame_policy == ws.SAFE_MAPPED_ONLY
    assert loaded.submission_attempts == []


@pytest.mark.parametrize("kind", ["kis", "qa"])
def test_kis_qa_decoded_frame_is_safe_blocked_and_experimental_allowed(kind: str) -> None:
    query = _query(kind)
    assert "mapped_only" in [b.code for b in ws.query_blockers(query, mapped_only=True)]
    assert ws.query_blockers(query, mapped_only=False) == []


def test_trake_non_map_is_blocked_even_under_experimental_policy() -> None:
    query = _query("trake")
    assert "intermediate_trake" in [b.code for b in ws.query_blockers(query, mapped_only=False)]


def test_export_policy_is_fail_closed_and_explicit() -> None:
    queries = [
        {
            "query_id": "q1",
            "type": "kis",
            "snapshot_id": "snapshot",
            "answers": [{"video_id": "L21_V001", "frame_id": 100}],
        }
    ]
    assert AicExportRequest(queries=queries).submission_frame_policy == ws.SAFE_MAPPED_ONLY
    assert (
        AicExportRequest(
            queries=queries, submission_frame_policy=ws.VALIDATED_INTERMEDIATE_KIS_QA
        ).submission_frame_policy
        == ws.VALIDATED_INTERMEDIATE_KIS_QA
    )


def test_frame_bounds_are_rejected_at_the_api_model() -> None:
    with pytest.raises(ValidationError):
        AicExportAnswer(video_id="L21_V001", frame_id=-1)


def test_decode_ledger_keeps_server_metadata_and_serializes_ordinal_n() -> None:
    ledger = provenance.DecodeLedger(capacity=2)
    ledger.attest("L21_V001", 101, {"pixel_sha256": "abc", "decoded_pts_time": 4.04})
    record = ledger.metadata("L21_V001", 101)
    assert record is not None
    assert record["decoder_ordinal"] == 101
    assert record["serialized_frame_id"] == 101
    assert record["serialization_rule"] == "DECODER_ORDINAL_N"
    assert record["pixel_sha256"] == "abc"
    assert frames.MAX_CONCURRENT_DECODES == 2


def test_review_binds_trusted_human_provenance_and_parent_anchor() -> None:
    provenance.DECODE_LEDGER.clear()
    trusted = _attestation(pixel_sha256="c" * 64)
    provenance.DECODE_LEDGER.attest("L21_V001", 101, trusted)
    slot = _decoded_slot()
    slot["videoBackedProvenance"] = {"pixel_sha256": "forged"}
    workspace = ws.Workspace(workspace_id="ws-policy", operator="operator")
    previous = _decoded_slot()
    previous["approvalSource"] = "original"
    for field in ("approvedFrameId", "approvedVideoId", "pickedFrame", "pickedFrameIds"):
        previous.pop(field, None)
    query = ws.RoundQuery(
        query_id="q-kis",
        query_type="kis",
        locked=True,
        lock={"snapshot_id": "s"},
        slots=[previous],
    )
    _bind_video_backed_provenance(workspace, query, [slot])
    saved = slot["videoBackedProvenance"]
    assert saved["pixel_sha256"] == "c" * 64
    assert saved["parent_mapped_anchor"] == {
        "video_id": "L21_V001",
        "frame_id": 100,
        "rank": 1,
    }
    assert saved["operator_action"] == "Dùng frame này"


def _mock_redecode(monkeypatch, tmp_path, record: dict) -> None:
    source = tmp_path / "L21_V001.mp4"
    source.touch()
    monkeypatch.setattr(frames, "video_file", lambda video_id, root=None: source)
    monkeypatch.setattr(frames, "video_fps", lambda video_id, map_dir=None: 25.0)
    monkeypatch.setattr(
        frames,
        "decode_frames",
        lambda path, indices, fps, with_images=True: (
            [frames.DecodedFrame(101, 4.04, 4.04, object())],
            True,
        ),
    )
    monkeypatch.setattr(frames, "_attestation_metadata", lambda path, frame: dict(record))


@pytest.mark.parametrize("kind", ["kis", "qa"])
def test_persisted_intermediate_revalidates_after_process_ledger_loss(
    kind: str, monkeypatch, tmp_path
) -> None:
    query = _query(kind)
    record = dict(query.slots[0]["videoBackedProvenance"])
    workspace = ws.Workspace(
        workspace_id=f"ws-restart-{kind}",
        submission_frame_policy=ws.VALIDATED_INTERMEDIATE_KIS_QA,
        queries={query.query_id: query},
    )
    _mock_redecode(monkeypatch, tmp_path, record)
    provenance.DECODE_LEDGER.clear()

    _revalidate_workspace_attestations(workspace)

    assert provenance.DECODE_LEDGER.was_decoded("L21_V001", 101)
    assert ws.query_blockers(query, mapped_only=False) == []


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        ({"pixel_sha256": "f" * 64}, "pixel_sha256"),
        ({"video_id": "L21_V002"}, "wrong video"),
        ({"decoder_ordinal": 102}, "decoder_ordinal"),
    ],
)
def test_tampered_persisted_attestation_fails_closed(
    mutation: dict, message: str, monkeypatch, tmp_path
) -> None:
    persisted = _attestation(**mutation)
    verified = _attestation()
    _mock_redecode(monkeypatch, tmp_path, verified)
    provenance.DECODE_LEDGER.clear()

    rebuilt, problem = frames.revalidate_persisted_attestation("L21_V001", 101, persisted)

    assert rebuilt is None
    assert message in problem
    assert not provenance.DECODE_LEDGER.was_decoded("L21_V001", 101)


def test_missing_source_video_cannot_revalidate_persisted_attestation(monkeypatch) -> None:
    provenance.DECODE_LEDGER.clear()
    monkeypatch.setattr(frames, "video_file", lambda video_id, root=None: None)

    rebuilt, problem = frames.revalidate_persisted_attestation("L21_V001", 101, _attestation())

    assert rebuilt is None
    assert "source video" in problem


def test_trake_decode_binding_fails_closed() -> None:
    with pytest.raises(HTTPException, match="TRAKE"):
        _bind_video_backed_provenance(
            ws.Workspace(workspace_id="ws-trake"), _query("trake"), [_decoded_slot()]
        )


def _snapshot(frame: int, *, kind: str = "kis", video: str = "L21_V001") -> dict:
    return {
        "q1": {
            "type": kind,
            "rows": [{"rank": 1, "video_id": video, "frame_ids": [frame], "answer_text": ""}],
        }
    }


def test_attempt_diff_records_only_frame_replacement() -> None:
    changed = _attempt_diff(_snapshot(100), _snapshot(101))
    assert changed == [
        {
            "query_id": "q1",
            "query_type": "kis",
            "rank": 1,
            "video_id": "L21_V001",
            "from_frame_id": 100,
            "to_frame_id": 101,
        }
    ]


@pytest.mark.parametrize(
    "mutated",
    [_snapshot(101, video="L21_V002"), _snapshot(101, kind="trake")],
)
def test_attempt_diff_refuses_video_or_trake_changes(mutated: dict) -> None:
    with pytest.raises(HTTPException):
        _attempt_diff(deepcopy(_snapshot(100, kind=mutated["q1"]["type"])), mutated)


def test_numbered_attempt_is_immutable_after_first_write() -> None:
    with pytest.raises(HTTPException, match="already exists and is immutable"):
        _assert_attempt_is_new([{"attempt": 1, "zip_sha256": "frozen"}], 1)
    _assert_attempt_is_new([{"attempt": 1}], 2)


def test_final_intermediate_requires_the_explicit_authority_gate(monkeypatch) -> None:
    _assert_final_frame_authority(ws.VALIDATED_INTERMEDIATE_KIS_QA, "final")
    monkeypatch.setattr(ws, "INTERMEDIATE_KIS_QA_FINAL_ALLOWED", False)
    with pytest.raises(HTTPException, match="does not currently have Final authority"):
        _assert_final_frame_authority(ws.VALIDATED_INTERMEDIATE_KIS_QA, "final")
    _assert_final_frame_authority(ws.SAFE_MAPPED_ONLY, "final")
    _assert_final_frame_authority(ws.VALIDATED_INTERMEDIATE_KIS_QA, "test")
