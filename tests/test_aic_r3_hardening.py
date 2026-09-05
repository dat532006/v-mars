"""R3 reliability regressions through isolated application-created workspaces."""

from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from pathlib import Path
from zipfile import ZipFile

import pytest

from backend.aic import provenance, workspace_manifest
from backend.aic import workspace as ws
from backend.api import aic_routes
from tests import test_aic_workspace as fixtures
from tests.test_aic_workspace import (  # noqa: F401 -- shared isolated fixtures
    _expand_temporary_corpus_past_global_top,
    _new_workspace,
    _paste,
    _query_of,
    _search,
)

client = fixtures.client
tiny_corpus_dir = fixtures.tiny_corpus_dir
workspace_root = fixtures.workspace_root


def _binding(client, wid, tmp_path, monkeypatch, count=1, kind="kis"):
    monkeypatch.setattr(aic_routes, "REPO_ROOT", tmp_path.resolve())
    path = tmp_path / f"manifest-{count}-{kind}.jsonl"
    specs = [
        {
            "query_id": f"query-p3-{i}-{kind}",
            "type": kind,
            "source_filename": f"query-p3-{i}-{kind}.txt",
        }
        for i in range(1, count + 1)
    ]
    path.write_text("".join(json.dumps(s) + "\n" for s in specs), encoding="utf-8")
    base = f"/api/aic/workspace/{wid}"
    result = client.post(
        base + "/manifest-binding",
        json={
            "round_id": "R3 REGRESSION",
            "manifest_path": str(path),
            "manifest_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "expected_query_count": count,
            "confirmed": True,
            "revision": client.get(base).json()["revision"],
        },
    )
    assert result.status_code == 200, result.json()
    return path


def _prepare(client, wid, qid, kind="kis"):
    _paste(client, wid, query_id=qid, query_type=kind, btc_source_text=f"Raw {qid}\r\n")
    _search(client, wid, qid)
    response = client.post(
        f"/api/aic/workspace/{wid}/query/{qid}/lock", json={"use_stored_results": True}
    )
    assert response.status_code == 200, response.json()
    return response.json()


def _select(client, base, ranks):
    response = client.post(
        base + "/submission-policy",
        json={
            "policy": {
                "mode": "SELECTED_ONLY",
                "depth": 100,
                "fill_with_machine_fallback": False,
            }
        },
    )
    assert response.status_code == 200, response.json()
    for rank in ranks:
        response = client.post(
            base + "/submission-selection", json={"action": "add", "original_rank": rank}
        )
        assert response.status_code == 200, response.json()


def _review_pack(client, base):
    for route, body in (("/confirm-review", {"confirmed": True}), ("/pack", {"in_pack": True})):
        response = client.post(base + route, json=body)
        assert response.status_code == 200, response.json()


def _pack(client, base, mode="final"):
    response = client.post(base + "/freeze", json={"allow_incomplete": mode == "test"})
    assert response.status_code == 200, response.json()
    frozen = response.json()["freeze"]
    result = client.post(
        base + "/pack",
        json={"expect_reviewed_sha256": frozen["reviewed_sha256"], "package_mode": mode},
    )
    assert result.status_code == 200, result.json()
    submission = result.json()["submission"]
    assert Path(frozen["ranked_csv"]).read_bytes() == Path(submission["ranked_csv"]).read_bytes()
    return frozen, submission


def test_e2e_import_identity_reload_freeze_pack(client, tmp_path, monkeypatch):
    wid = _new_workspace(client)
    _binding(client, wid, tmp_path, monkeypatch)
    _expand_temporary_corpus_past_global_top(aic_routes.get_service())
    qid = "query-p3-1-kis"
    view = _prepare(client, wid, qid)
    old = _query_of(view, qid)["slots"][-1]
    assert old["video_id"] == "L21_V001"
    base = f"/api/aic/workspace/{wid}"
    response = client.post(
        base + f"/query/{qid}/import-frame",
        json={"video_id": "L21_V002", "frame_idx": 3975, "destination_rank": 1},
    )
    assert response.status_code == 200, response.json()
    q = _query_of(response.json(), qid)
    slot = q["slots"][0]
    assert slot["video_id"] == slot["approvedVideoId"] == ws.export_video_id(slot) == "L21_V002"
    assert slot["title"] == "stub L21_V002"
    assert slot["keyframe_path"] == "Keyframes/L21_V002/120.jpg"
    assert slot["n"] == 120 and slot["frame_id"] == 3975
    assert slot["machine"] == old["machine"]
    assert slot["score"] == old["score"]
    assert slot["candidate_provenance"]["video_id"] == "L21_V002"
    assert _query_of(client.get(base).json(), qid)["slots"][0] == slot
    _select(client, base + f"/query/{qid}", [slot["originalRank"]])
    _review_pack(client, base + f"/query/{qid}")
    frozen, submission = _pack(client, base)
    assert frozen["selection_snapshot"][qid]["rows"][0]["slot"] == slot
    assert submission["upload_ready"] is True
    with ZipFile(submission["zip_path"]) as archive:
        assert archive.read(f"submission/{qid}.csv").decode().strip() == "L21_V002,3975"


@pytest.mark.parametrize(
    "action",
    [
        "move_first",
        "remove",
        "reorder",
        "fallback",
        "mapped_to_intermediate",
        "empty_then_restore",
        "intermediate_to_mapped",
    ],
)
def test_qa_visual_changes_stale_keep_draft_reconfirm(client, tmp_path, monkeypatch, action):
    wid = _new_workspace(client)
    _binding(client, wid, tmp_path, monkeypatch, kind="qa")
    _expand_temporary_corpus_past_global_top(aic_routes.get_service())
    qid = "query-p3-1-qa"
    _prepare(client, wid, qid, "qa")
    base = f"/api/aic/workspace/{wid}"
    qb = base + f"/query/{qid}"
    _select(client, qb, [1, 2, 3])
    if action == "intermediate_to_mapped":
        client.post(base + "/frame-policy", json={"policy": "VALIDATED_INTERMEDIATE_KIS_QA"})
        slots = deepcopy(_query_of(client.get(base).json(), qid)["slots"])
        slots[0].update(
            approvedFrameId=1001,
            approvedVideoId="L21_V001",
            approvalSource="decoded_manual",
            pickedFrame=True,
            pickedFrameIds=[1001],
        )
        provenance.DECODE_LEDGER.attest(
            "L21_V001",
            1001,
            {
                "decoded_pts_time": 0.04,
                "pixel_sha256": "fixture",
                "video_stable_identity": "fixture-video",
            },
        )
        response = client.put(qb + "/review", json={"slots": slots, "kind": "approval"})
        assert response.status_code == 200, response.json()
    response = client.post(qb + "/answer", json={"answer": "Giữ nguyên đáp án", "confirm": True})
    assert _query_of(response.json(), qid)["qa_status"] == "ok"
    _review_pack(client, qb)
    frozen = client.post(base + "/freeze", json={}).json()["freeze"]
    if action == "empty_then_restore":
        for rank in [1, 2, 3]:
            client.post(
                qb + "/submission-selection", json={"action": "remove", "original_rank": rank}
            )
        for rank in [1, 2, 3]:
            response = client.post(
                qb + "/submission-selection", json={"action": "add", "original_rank": rank}
            )
    elif action == "intermediate_to_mapped":
        slots = deepcopy(_query_of(client.get(base).json(), qid)["slots"])
        slots[0].update(
            approvedFrameId=1000,
            approvedVideoId="L21_V001",
            approvalSource="manual_injection",
            pickedFrame=False,
            pickedFrameIds=[],
        )
        response = client.put(qb + "/review", json={"slots": slots, "kind": "approval"})
    elif action == "fallback":
        response = client.post(
            qb + "/submission-policy",
            json={"policy": {"mode": "TOP_N", "depth": 2, "fill_with_machine_fallback": True}},
        )
    elif action == "mapped_to_intermediate":
        client.post(base + "/frame-policy", json={"policy": "VALIDATED_INTERMEDIATE_KIS_QA"})
        slots = deepcopy(_query_of(client.get(base).json(), qid)["slots"])
        slots[0].update(
            approvedFrameId=1001,
            approvedVideoId="L21_V001",
            approvalSource="decoded_manual",
            pickedFrame=True,
            pickedFrameIds=[1001],
        )
        provenance.DECODE_LEDGER.attest(
            "L21_V001",
            1001,
            {
                "decoded_pts_time": 0.04,
                "pixel_sha256": "fixture",
                "video_stable_identity": "fixture-video",
            },
        )
        response = client.put(qb + "/review", json={"slots": slots, "kind": "approval"})
    else:
        payload = {"action": action, "original_rank": 2}
        if action == "reorder":
            payload["ordered_original_ranks"] = [1, 3, 2]  # rank 1 unchanged, tail still matters
        response = client.post(qb + "/submission-selection", json=payload)
    assert response.status_code == 200, response.json()
    query = _query_of(response.json(), qid)
    assert query["qa_status"] == "stale"
    assert query["answer"] == "Giữ nguyên đáp án"
    assert query["human_review_confirmed"] is False
    assert client.post(base + "/freeze", json={}).status_code == 409
    assert (
        client.post(
            base + "/pack",
            json={"expect_reviewed_sha256": frozen["reviewed_sha256"], "package_mode": "final"},
        ).status_code
        == 409
    )
    response = client.post(
        qb + "/answer",
        json={
            "confirm": True,
            "expect_visual_sha256": query["qa_visual_sha256"],
            "revision": response.json()["revision"],
        },
    )
    assert response.status_code == 200, response.json()
    assert _query_of(response.json(), qid)["qa_status"] == "ok"
    assert _query_of(response.json(), qid)["answer"] == "Giữ nguyên đáp án"


def test_equivalent_visual_digest_ignores_carrier_rank_and_decode_timestamp():
    slot = {
        "video_id": "L21_V001",
        "frame_id": 101,
        "approvalSource": "decoded_manual",
        "videoBackedProvenance": {
            "video_stable_identity": "video",
            "pixel_sha256": "pixels",
            "decoded_pts_time": 4.04,
            "selected_at": "before",
        },
    }
    equivalent = deepcopy(slot)
    equivalent.update(originalRank=98, score=999)
    equivalent["videoBackedProvenance"]["selected_at"] = "after"
    assert ws.qa_visual_digest([slot]) == ws.qa_visual_digest([equivalent])
    equivalent["videoBackedProvenance"]["pixel_sha256"] = "different pixels"
    assert ws.qa_visual_digest([slot]) != ws.qa_visual_digest([equivalent])


@pytest.mark.parametrize(
    ("expected", "actual", "valid"), [(12, 12, True), (12, 11, False), (100, 12, False)]
)
def test_manifest_exact_coverage_and_reload(client, tmp_path, monkeypatch, expected, actual, valid):
    wid = _new_workspace(client)
    _binding(client, wid, tmp_path, monkeypatch, expected)
    base = f"/api/aic/workspace/{wid}"
    for i in range(1, actual + 1):
        _paste(client, wid, query_id=f"query-p3-{i}-kis", btc_source_text=f"raw {i}")
    view = client.get(base).json()
    assert view["manifest_status"]["coverage_ok"] is valid
    assert view["manifest_status"]["actual_imported_query_count"] == actual
    assert ws.load(wid).config_snapshot["manifest_binding"] == view["manifest_status"]["binding"]
    if not valid:
        assert client.post(base + "/freeze", json={}).status_code == 409
    duplicate = client.post(
        base + "/query", json={"query_id": "query-p3-1-kis", "query_type": "kis"}
    )
    assert duplicate.status_code == 409


def test_manifest_wrong_hash_duplicate_file_and_unbound_fail_closed(client, tmp_path, monkeypatch):
    wid = _new_workspace(client)
    assert not client.get(f"/api/aic/workspace/{wid}").json()["manifest_status"]["coverage_ok"]
    path = _binding(client, wid, tmp_path, monkeypatch)
    original = path.read_bytes()
    path.write_bytes(original + original)
    status = workspace_manifest.status(ws.load(wid))
    assert not status["authority_valid"] and "SHA-256" in status["errors"][0]
    with pytest.raises(ValueError, match="duplicate"):
        workspace_manifest.read_manifest(path, hashlib.sha256(path.read_bytes()).hexdigest(), 2)
    raw = ws.load(wid).to_dict()
    raw["queries"] = [ws.RoundQuery(query_id="q1", query_type="kis").to_dict()] * 2
    with pytest.raises(ws.WorkspaceCorrupt, match="duplicate"):
        ws.Workspace.from_dict(raw)


def test_notes_are_persisted_but_never_source_search_or_submission(client, tmp_path, monkeypatch):
    wid = _new_workspace(client)
    _binding(client, wid, tmp_path, monkeypatch)
    _expand_temporary_corpus_past_global_top(aic_routes.get_service())
    qid = "query-p3-1-kis"
    before = _query_of(_prepare(client, wid, qid), qid)
    base = f"/api/aic/workspace/{wid}"
    qb = base + f"/query/{qid}"
    _select(client, qb, [1])
    _review_pack(client, qb)
    _, original_pack = _pack(client, base)
    source_bytes = before["btc_source_text"].encode("utf-8")
    notes = {
        "source_note": "BTC text contains 'thành phầm'. Could mean 'thành phẩm' or 'thành phần'.",
        "ambiguity_flag": True,
        "interpretation_note": "EN assumes thành phẩm",
        "revision": client.get(base).json()["revision"],
    }
    response = client.put(qb + "/review-notes", json=notes)
    assert response.status_code == 200, response.json()
    q = _query_of(client.get(base).json(), qid)
    assert q["ambiguity_flag"] and q["source_note"] == notes["source_note"]
    assert q["btc_source_text"].encode("utf-8") == source_bytes
    for key in ("btc_source_sha256", "search_text_vi", "search_text_en", "lock", "search_meta"):
        assert q[key] == before[key]
    _, after_pack = _pack(client, base)
    assert (
        Path(original_pack["ranked_csv"]).read_bytes()
        == Path(after_pack["ranked_csv"]).read_bytes()
    )
    with ZipFile(after_pack["zip_path"]) as archive:
        assert all(
            b"source_note" not in archive.read(name) and b"EN assumes" not in archive.read(name)
            for name in archive.namelist()
        )


@pytest.mark.parametrize("invalid", ["arm2", "missing", "structure"])
def test_official_corpus_health_fails_clearly(client, tiny_corpus_dir, monkeypatch, invalid):
    monkeypatch.setenv("AIC_OFFICIAL_CORPUS", tiny_corpus_dir)
    assert client.get("/api/aic/health").json()["OFFICIAL_CORPUS"] == "READY"
    if invalid == "arm2":
        monkeypatch.setenv("AIC_OFFICIAL_CORPUS", "arm2")
    elif invalid == "missing":
        monkeypatch.setenv("AIC_OFFICIAL_CORPUS", str(Path(tiny_corpus_dir) / "missing"))
    else:
        Path(tiny_corpus_dir, "rows.jsonl").write_text("{}\n", encoding="utf-8")
    response = client.get("/api/aic/health").json()
    assert response["success"] is False and response["OFFICIAL_CORPUS"] == "INVALID"
    assert "OFFICIAL_CORPUS=INVALID" in response["official_corpus"]["message"]
