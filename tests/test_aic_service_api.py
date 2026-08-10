"""Contract tests for the AIC service layer and the operator API (T1).

Scope note: these are *contract* tests. They prove the wiring — one shared
implementation, hot models, provenance, coverage gating, path allow-listing —
on a synthetic 60-row corpus with a stub tower. They are deliberately **not**
evidence that the pipeline scores 0.5240; that claim rests on the byte-identical
CLI rerun recorded in docs/Reports/Plan32GB_Final_Report.md.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.aic.corpus import Corpus, CorpusRow, save_corpus
from backend.aic.fusion import fuse_loaded, rrf, rrf_detailed
from backend.aic.service import AicSearchService, ArmSpec, TranslationUnavailable
from backend.aic.snapshot import matches_identity, snapshot_id
from backend.api import aic_routes

# --------------------------------------------------------------------------- #
# fusion
# --------------------------------------------------------------------------- #


def test_rrf_matches_the_hand_computed_reciprocal_ranks() -> None:
    a = [("V1", "10"), ("V1", "20"), ("V2", "30")]
    b = [("V2", "30"), ("V1", "10")]

    fused = rrf_detailed([a, b], k=3, top=10, names=["arm1", "arm2"])
    scores = {f.item: round(f.score, 6) for f in fused}

    assert scores[("V1", "10")] == round(1 / 3 + 1 / 4, 6)
    assert scores[("V2", "30")] == round(1 / 5 + 1 / 3, 6)
    assert scores[("V1", "20")] == round(1 / 4, 6)
    # ('V1','10') 0.5833 > ('V2','30') 0.5333 > ('V1','20') 0.25
    assert [f.item for f in fused] == [("V1", "10"), ("V2", "30"), ("V1", "20")]


def test_rrf_ties_break_by_best_rank_in_any_arm() -> None:
    # Both items score 1/3 exactly once, but 'early' was rank0=0 somewhere.
    a = [("V1", "1")]
    b = [("V2", "2")]
    fused = rrf_detailed([a, b], k=3, top=10)
    assert [f.first_seen_rank0 for f in fused] == [0, 0]
    assert rrf([a, b], k=3, top=10) == [f.item for f in fused]


def test_rrf_detailed_records_which_arm_contributed_each_item() -> None:
    fused = rrf_detailed(
        [[("V1", "10")], [("V1", "10"), ("V2", "20")]], k=3, top=10, names=["clip", "so400m"]
    )
    by_item = {f.item: f for f in fused}
    assert by_item[("V1", "10")].arms == ("clip", "so400m")
    assert dict(by_item[("V1", "10")].arm_ranks) == {"clip": 0, "so400m": 0}
    assert by_item[("V2", "20")].arms == ("so400m",)


def test_rrf_rejects_a_name_count_that_does_not_match_the_arms() -> None:
    with pytest.raises(ValueError, match="arm name"):
        rrf_detailed([[], []], names=["only-one"])


def test_fuse_loaded_keeps_a_query_present_in_only_one_arm() -> None:
    fused = fuse_loaded([{"q1": [("V1", "1")]}, {"q2": [("V2", "2")]}])
    assert sorted(fused) == ["q1", "q2"]
    assert [f.item for f in fused["q1"]] == [("V1", "1")]


# --------------------------------------------------------------------------- #
# service
# --------------------------------------------------------------------------- #


class _StubEncoder:
    """Deterministic 2-d tower; scores rows by their first feature column."""

    embed_space = "openai-clip-vit-b32"
    handles_vietnamese = True
    max_content_tokens = 8
    loads = 0

    def __init__(self) -> None:
        type(self).loads += 1
        self.calls = 0

    def encode_one(self, text: str) -> np.ndarray:
        self.calls += 1
        return np.array([1.0, 0.0], dtype=np.float32)

    def encode(self, texts: list[str]) -> np.ndarray:
        self.calls += 1
        return np.stack([self.encode_one(t) for t in texts])

    def count_tokens(self, text: str) -> int:
        return len(text.split())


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


@pytest.fixture
def tiny_media_dir(tmp_path):
    """Two synthetic media-info records for the two videos in the tiny corpus.

    Deliberately **not** ``data/media-info-aic25-b1/media-info``: that is 873
    files of BTC data, gitignored and absent from CI, and a contract test that
    needs the real corpus to run is a contract test nobody can run.
    """
    out = tmp_path / "media-info"
    out.mkdir()
    for index, video_id in enumerate(("L21_V001", "L21_V002"), start=1):
        (out / f"{video_id}.json").write_text(
            json.dumps(
                {
                    "author": "stub channel",
                    "description": f"stub description for {video_id}",
                    "keywords": "['stub']",
                    "length": 600 + index,
                    "publish_date": "01/08/2024",
                    "thumbnail_url": f"https://i.ytimg.com/vi/stub{index}/sddefault.jpg",
                    "title": f"stub title {video_id}",
                    "watch_url": f"https://youtube.com/watch?v=stub{index}",
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
    return str(out)


@pytest.fixture
def service(tiny_corpus_dir, tiny_media_dir, monkeypatch):
    _StubEncoder.loads = 0
    monkeypatch.setattr(aic_routes, "get_service", lambda: svc)
    monkeypatch.setattr("backend.aic.service.build_encoder", lambda kind, corpus: _StubEncoder())
    arms = (
        ArmSpec(name="arm1", label="stub EN", corpus_dir=tiny_corpus_dir, query_source="en"),
        ArmSpec(name="arm3", label="stub VI", corpus_dir=tiny_corpus_dir, query_source="vi"),
    )
    svc = AicSearchService(arms=arms, media_dir=tiny_media_dir)
    return svc


def test_service_loads_each_corpus_and_tower_exactly_once(service) -> None:
    """The hot-model requirement: N searches must not mean N model loads."""
    for _ in range(3):
        service.search(query_vi="mot nguoi dan chuong trinh", query_en="a news anchor")

    assert len(service._corpora) == 1
    # Both arms share a corpus_dir but differ in nothing else, so one tower.
    assert _StubEncoder.loads == 1


def test_search_fuses_both_arms_and_reports_provenance(service) -> None:
    outcome = service.search(query_vi="nguoi dan", query_en="anchor", k=3, top=10)

    assert not outcome.degraded
    assert outcome.arms_ok == ["arm1", "arm3"]
    assert len(outcome.fused) == 10
    assert outcome.fused[0].arms == ("arm1", "arm3")


def test_typed_english_never_touches_the_translator(service) -> None:
    outcome = service.search(query_vi="cau hoi", query_en="typed by the operator")

    assert outcome.translation_source == "typed"
    assert service._nmt is None
    assert outcome.query_en == "typed by the operator"


def test_translation_cache_serves_a_repeat_query_without_nmt(service) -> None:
    service.seed_translations({"con meo": "a cat"})

    outcome = service.search(query_vi="con meo")

    assert outcome.translation_source == "cache"
    assert outcome.query_en == "a cat"
    assert service._nmt is None


def test_missing_translation_degrades_loudly_instead_of_loading_nmt(service) -> None:
    outcome = service.search(query_vi="khong co ban dich")

    assert outcome.translation_source == "unavailable"
    # The raw-VI arm still answers; the English arm is reported as failed.
    assert outcome.arms_ok == ["arm3"]
    assert outcome.degraded is True
    assert any("DEGRADED" in w for w in outcome.warnings)
    assert service._nmt is None


def test_translate_raises_rather_than_silently_paying_11_seconds(service) -> None:
    with pytest.raises(TranslationUnavailable):
        service.translate("chua dich bao gio", allow_nmt=False)


def test_unknown_arm_is_rejected(service) -> None:
    with pytest.raises(ValueError, match="unknown arm"):
        service.search(query_vi="x", query_en="x", arm_names=["arm9"])


def test_arm_spec_rejects_an_invalid_chunking_mode(tiny_corpus_dir) -> None:
    with pytest.raises(ValueError, match="query_chunking"):
        ArmSpec(name="bad", corpus_dir=tiny_corpus_dir, query_chunking="nope")


def test_frame_context_returns_ordered_temporal_neighbours(service) -> None:
    context = service.frame_context("L21_V001", 1250, neighbors=2)

    assert context["exact_match"] is True
    assert context["target"]["frame_id"] == 1250
    assert [n["n"] for n in context["neighbors"]] == [9, 10, 11, 12, 13]
    assert sum(1 for n in context["neighbors"] if n["is_target"]) == 1
    # data/keyframes is absent in this checkout; the flag must say so rather
    # than hand the UI a broken <img> src.
    assert context["target"]["keyframe_available"] is False


def test_frame_context_falls_back_to_the_nearest_keyframe(service) -> None:
    context = service.frame_context("L21_V001", 1251, neighbors=1)

    assert context["exact_match"] is False
    assert context["target"]["frame_id"] == 1250


# --------------------------------------------------------------------------- #
# API
# --------------------------------------------------------------------------- #


@pytest.fixture
def client(service):
    import backend.aic_app as aic_app

    aic_routes.set_service(service)
    with TestClient(aic_app.app) as test_client:
        yield test_client
    aic_routes.set_service(None)


@pytest.fixture(autouse=True)
def _no_startup_warmup(monkeypatch):
    monkeypatch.setenv("AIC_WARMUP", "0")
    import backend.aic_app as aic_app

    monkeypatch.setattr(aic_app, "WARMUP_ON_STARTUP", False)


def test_search_endpoint_returns_ranked_slots_with_arm_contribution(client) -> None:
    response = client.post(
        "/api/aic/search",
        json={"query_vi": "nguoi dan chuong trinh", "query_en": "a news anchor", "top": 5},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["degraded"] is False
    assert [r["rank"] for r in body["results"]] == [1, 2, 3, 4, 5]
    assert body["results"][0]["arms"] == ["arm1", "arm3"]
    assert body["results"][0]["arm_ranks"] == {"arm1": 0, "arm3": 0}
    assert body["results"][0]["pts_time"] is not None
    assert body["translation_source"] == "typed"


def test_search_endpoint_requires_some_query_text(client) -> None:
    assert client.post("/api/aic/search", json={}).status_code == 422


def test_search_endpoint_rejects_top_over_the_official_ceiling(client) -> None:
    response = client.post("/api/aic/search", json={"query_en": "x", "top": 101})
    assert response.status_code == 422


def test_frame_endpoint_rejects_an_arbitrary_corpus_dir(client) -> None:
    response = client.get("/api/aic/frame/L21_V001/1250", params={"corpus_dir": "../../etc"})
    assert response.status_code == 422
    assert "corpus_dir must be one of" in response.json()["detail"]


def test_frame_endpoint_404s_on_an_unknown_video(client) -> None:
    assert client.get("/api/aic/frame/NOPE_V999/1").status_code == 404


def test_status_endpoint_reports_what_is_hot(client) -> None:
    body = client.get("/api/aic/status").json()["data"]
    assert {a["name"] for a in body["arms"]} == {"arm1", "arm3"}
    assert body["verify_hash"] is True


def _export_query(query_id: str, answers: list[dict], query_type: str = "kis", **overrides) -> dict:
    """An /export entry carrying a snapshot the server will accept.

    The snapshot only has to agree with ``(query_id, type)`` — the context half
    is opaque to the server — so tests that are not about identity can mint one
    without running a search first.
    """
    entry = {
        "query_id": query_id,
        "type": query_type,
        "snapshot_id": snapshot_id(query_id=query_id, query_type=query_type, query_en="x"),
        "answers": answers,
    }
    entry.update(overrides)
    return entry


def _manifest(tmp_path, query_ids: list[str], monkeypatch=None):
    """Write a manifest and, when asked, make tmp_path the allowed manifest root.

    ``/api/aic/export`` only accepts manifests under the repository root, so a
    test manifest in tmp_path needs that root repointed — the same restriction
    the negative tests below assert.
    """
    path = tmp_path / "manifest.jsonl"
    path.write_text(
        "\n".join(json.dumps({"query_id": q, "type": "kis"}) for q in query_ids),
        encoding="utf-8",
    )
    if monkeypatch is not None:
        monkeypatch.setattr(aic_routes, "REPO_ROOT", tmp_path.resolve())
    return path


def test_export_round_trip_is_upload_ready_when_complete(client, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    manifest = _manifest(tmp_path, ["q101", "q102"], monkeypatch)

    response = client.post(
        "/api/aic/export",
        json={
            "queries": [
                _export_query(q, [{"video_id": "L21_V001", "frame_id": 1000 + i}])
                for i, q in enumerate(["q101", "q102"])
            ],
            "manifest_path": str(manifest),
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["validator_valid"] is True
    assert body["coverage_ok"] is True
    assert body["upload_ready"] is True
    assert body["files"] == 2
    assert body["missing_queries"] == []
    assert len(body["zip_sha256"]) == 64


def test_export_refuses_upload_ready_on_a_short_pack(client, tmp_path, monkeypatch) -> None:
    """The coverage hole, closed at the UI boundary.

    The named-missing-queries gate is kept separate from the validators so the
    response can say *which* queries are absent; since R04 the official
    validator refuses a short pack as well (see
    ``test_a_short_pack_now_fails_the_official_validator_too``). Under the 2025
    ``Force_Last`` rule a short pack overwrites a good attempt with a broken one.
    """
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    manifest = _manifest(tmp_path, ["q101", "q102"], monkeypatch)

    body = client.post(
        "/api/aic/export",
        json={
            "queries": [_export_query("q101", [{"video_id": "L21_V001", "frame_id": 1000}])],
            "manifest_path": str(manifest),
        },
    ).json()

    assert body["missing_queries"] == ["q102"]
    assert body["coverage_ok"] is False
    assert body["upload_ready"] is False


def test_export_preserves_the_reviewed_order(client, tmp_path, monkeypatch) -> None:
    import zipfile

    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    reordered = [1300, 1000, 1150]

    body = client.post(
        "/api/aic/export",
        json={
            "queries": [
                _export_query("q101", [{"video_id": "L21_V001", "frame_id": f} for f in reordered])
            ],
            "manifest_path": "",
        },
    ).json()

    with zipfile.ZipFile(body["zip_path"]) as archive:
        rows = archive.read("submission/query-101-kis.csv").decode("utf-8").splitlines()
    assert [int(r.split(",")[1]) for r in rows] == reordered


def test_export_rejects_a_manifest_outside_the_repository(client, tmp_path, monkeypatch) -> None:
    """manifest_path is client-supplied; it must not be an arbitrary file read."""
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    outside = tmp_path / "elsewhere.jsonl"
    outside.write_text('{"query_id": "q1", "type": "kis"}', encoding="utf-8")

    response = client.post(
        "/api/aic/export",
        json={
            "queries": [_export_query("q101", [{"video_id": "L21_V001", "frame_id": 1000}])],
            "manifest_path": str(outside),
        },
    )

    assert response.status_code == 422
    assert "inside the repository" in response.json()["detail"]


def test_export_rejects_a_non_jsonl_manifest(client, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    response = client.post(
        "/api/aic/export",
        json={
            "queries": [_export_query("q101", [{"video_id": "L21_V001", "frame_id": 1000}])],
            "manifest_path": "requirements.txt",
        },
    )
    assert response.status_code == 422
    assert ".jsonl" in response.json()["detail"]


def test_export_rejects_a_query_with_no_answers(client, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    response = client.post(
        "/api/aic/export",
        json={"queries": [_export_query("q101", [])]},
    )
    assert response.status_code == 422


# --------------------------------------------------------------------------- #
# R01 — a reviewed ranking belongs to the query it was searched for
# --------------------------------------------------------------------------- #


def test_search_issues_a_snapshot_bound_to_the_query_identity(client) -> None:
    body = client.post(
        "/api/aic/search",
        json={"query_en": "a news anchor", "query_id": "q104", "query_type": "kis", "top": 3},
    ).json()

    assert matches_identity(body["snapshot_id"], "q104", "kis")
    # The same list under a different query id or task type is a different thing.
    assert not matches_identity(body["snapshot_id"], "q105", "kis")
    assert not matches_identity(body["snapshot_id"], "q104", "qa")


def test_search_snapshot_changes_when_anything_about_the_run_changes(client) -> None:
    def snap(**overrides) -> str:
        payload = {"query_en": "a news anchor", "query_id": "q104", "top": 3, "k": 3}
        payload.update(overrides)
        return client.post("/api/aic/search", json=payload).json()["snapshot_id"]

    baseline = snap()
    assert snap() == baseline  # deterministic for an identical run
    assert snap(query_en="a different scene") != baseline
    assert snap(k=5) != baseline
    assert snap(arms=["arm1"]) != baseline
    assert snap(query_id="q105") != baseline


def test_export_refuses_a_ranking_reviewed_under_a_different_query(
    client, tmp_path, monkeypatch
) -> None:
    """The R01 sequence, end to end: review q104, type q105, hit export.

    Before the fix this returned 200 with ``upload_ready: true`` and a
    ``submission/query-105-kis.csv`` holding q104's frames.
    """
    exports = tmp_path / "exports"
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", exports)
    searched = client.post(
        "/api/aic/search",
        json={"query_en": "a news anchor", "query_id": "q104", "query_type": "kis", "top": 3},
    ).json()

    response = client.post(
        "/api/aic/export",
        json={
            "queries": [
                _export_query(
                    "q105",
                    [
                        {"video_id": r["video_id"], "frame_id": r["frame_id"]}
                        for r in searched["results"]
                    ],
                    snapshot_id=searched["snapshot_id"],  # q104's snapshot
                )
            ],
            "manifest_path": "",
        },
    )

    assert response.status_code == 422
    assert "snapshot_id" in response.json()["detail"]
    # Nothing may be left on disk: a half-made export directory is the artifact
    # someone uploads at 2 a.m. because it looked like the newest one.
    assert not exports.exists()


def test_export_refuses_a_snapshot_issued_for_the_other_task_type(
    client, tmp_path, monkeypatch
) -> None:
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    response = client.post(
        "/api/aic/export",
        json={
            "queries": [
                _export_query(
                    "q101",
                    [{"video_id": "L21_V001", "frame_id": 1000}],
                    query_type="qa",
                    snapshot_id=snapshot_id(query_id="q101", query_type="kis"),
                )
            ],
            "manifest_path": "",
        },
    )
    assert response.status_code == 422


def test_export_refuses_a_missing_or_forged_snapshot(client, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    answers = [{"video_id": "L21_V001", "frame_id": 1000}]

    without = client.post(
        "/api/aic/export",
        json={"queries": [{"query_id": "q101", "type": "kis", "answers": answers}]},
    )
    assert without.status_code == 422  # snapshot_id is a required field

    forged = client.post(
        "/api/aic/export",
        json={
            "queries": [
                _export_query("q101", answers, snapshot_id="deadbeefcafe-0000000000000000")
            ],
            "manifest_path": "",
        },
    )
    assert forged.status_code == 422


def test_export_refuses_a_type_that_contradicts_the_manifest(client, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    path = tmp_path / "manifest.jsonl"
    path.write_text(json.dumps({"query_id": "q101", "type": "qa"}) + "\n", encoding="utf-8")
    monkeypatch.setattr(aic_routes, "REPO_ROOT", tmp_path.resolve())

    response = client.post(
        "/api/aic/export",
        json={
            "queries": [_export_query("q101", [{"video_id": "L21_V001", "frame_id": 1000}])],
            "manifest_path": str(path),
        },
    )

    assert response.status_code == 422
    assert "manifest says type" in response.json()["detail"]


# --------------------------------------------------------------------------- #
# NEW-01 / R04 — the export path runs the strict validator, not the lenient one
# --------------------------------------------------------------------------- #


def _qa_manifest(tmp_path, monkeypatch, query_id: str = "q201"):
    path = tmp_path / "manifest.jsonl"
    path.write_text(json.dumps({"query_id": query_id, "type": "qa"}) + "\n", encoding="utf-8")
    monkeypatch.setattr(aic_routes, "REPO_ROOT", tmp_path.resolve())
    return path


def test_export_refuses_an_empty_qa_answer(client, tmp_path, monkeypatch) -> None:
    """NEW-01: this used to return 200 with ``upload_ready: true``."""
    exports = tmp_path / "exports"
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", exports)
    manifest = _qa_manifest(tmp_path, monkeypatch)

    for blank in ("", "   "):
        response = client.post(
            "/api/aic/export",
            json={
                "queries": [
                    _export_query(
                        "q201",
                        [
                            {"video_id": "L21_V001", "frame_id": 1000, "answer_text": blank},
                            {"video_id": "L21_V002", "frame_id": 1050, "answer_text": blank},
                        ],
                        query_type="qa",
                    )
                ],
                "manifest_path": str(manifest),
            },
        )
        assert response.status_code == 422, blank
        assert "empty answer" in json.dumps(response.json())
    assert not exports.exists()


def test_export_accepts_a_filled_qa_answer(client, tmp_path, monkeypatch) -> None:
    import zipfile

    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    manifest = _qa_manifest(tmp_path, monkeypatch)

    body = client.post(
        "/api/aic/export",
        json={
            "queries": [
                _export_query(
                    "q201",
                    [{"video_id": "L21_V001", "frame_id": 1000, "answer_text": "mau xanh"}],
                    query_type="qa",
                )
            ],
            "manifest_path": str(manifest),
        },
    ).json()

    assert body["ranked_valid"] is True
    assert body["validator_valid"] is True
    assert body["upload_ready"] is True
    with zipfile.ZipFile(body["zip_path"]) as archive:
        assert archive.namelist() == ["submission/query-201-qa.csv"]
        assert archive.read("submission/query-201-qa.csv").decode() == "L21_V001,1000,mau xanh\r\n"


def test_a_short_pack_now_fails_the_official_validator_too(client, tmp_path, monkeypatch) -> None:
    """R04: the two validators must not disagree about the same pack."""
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    manifest = _manifest(tmp_path, ["q101", "q102"], monkeypatch)

    body = client.post(
        "/api/aic/export",
        json={
            "queries": [_export_query("q101", [{"video_id": "L21_V001", "frame_id": 1000}])],
            "manifest_path": str(manifest),
        },
    ).json()

    assert body["validator_valid"] is False
    assert any("no file" in e["message"] for e in body["validator_errors"])
    assert body["upload_ready"] is False


# --------------------------------------------------------------------------- #
# R03 — TRAKE reaches the operator, not just the CLI
# --------------------------------------------------------------------------- #


def _trake_manifest(tmp_path, monkeypatch, query_id: str = "q160", n_events: int = 3):
    path = tmp_path / "manifest.jsonl"
    path.write_text(
        json.dumps({"query_id": query_id, "type": "trake", "n_events": n_events}) + "\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(aic_routes, "REPO_ROOT", tmp_path.resolve())
    return path


def test_trake_search_returns_event_tuples(client) -> None:
    body = client.post(
        "/api/aic/search",
        json={
            "query_id": "q160",
            "query_type": "trake",
            "events": ["runner on the blocks", "runner pushes off", "runner crosses the line"],
            "arms": ["arm1"],
            "top": 10,
        },
    ).json()

    assert body["query_type"] == "trake"
    assert matches_identity(body["snapshot_id"], "q160", "trake")
    assert body["results"], "TRAKE search returned no tuples"
    for item in body["results"]:
        assert len(item["frame_ids"]) == 3
        assert item["frame_id"] == item["frame_ids"][0]
    # Every tuple is inside one video and strictly ordered in time.
    for item in body["results"]:
        assert item["frame_ids"] == sorted(item["frame_ids"])


def test_trake_search_rejects_a_degenerate_event_list(client) -> None:
    for events in ([], ["only one moment"]):
        response = client.post(
            "/api/aic/search",
            json={"query_id": "q160", "query_type": "trake", "events": events},
        )
        assert response.status_code == 422, events


def test_events_are_rejected_on_a_kis_query(client) -> None:
    response = client.post(
        "/api/aic/search",
        json={"query_en": "x", "query_type": "kis", "events": ["a", "b"]},
    )
    assert response.status_code == 422


def test_trake_round_trip_produces_a_trake_csv(client, tmp_path, monkeypatch) -> None:
    """E2E for the third task type: search -> review -> export -> ZIP."""
    import zipfile

    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    manifest = _trake_manifest(tmp_path, monkeypatch)
    searched = client.post(
        "/api/aic/search",
        json={
            "query_id": "q160",
            "query_type": "trake",
            "events": ["blocks", "push off", "finish line"],
            "arms": ["arm1"],
            "top": 5,
        },
    ).json()
    # The operator reorders: third tuple promoted to rank 1.
    reviewed = searched["results"]
    reviewed = [reviewed[2], *reviewed[:2], *reviewed[3:]]

    body = client.post(
        "/api/aic/export",
        json={
            "queries": [
                _export_query(
                    "q160",
                    [
                        {
                            "video_id": r["video_id"],
                            "frame_id": r["frame_id"],
                            "frame_ids": r["frame_ids"],
                        }
                        for r in reviewed
                    ],
                    query_type="trake",
                    snapshot_id=searched["snapshot_id"],
                )
            ],
            "manifest_path": str(manifest),
        },
    ).json()

    assert body["upload_ready"] is True
    with zipfile.ZipFile(body["zip_path"]) as archive:
        assert archive.namelist() == ["submission/query-160-trake.csv"]
        rows = [
            line.split(",")
            for line in archive.read("submission/query-160-trake.csv").decode("utf-8").splitlines()
        ]
    assert all(len(row) == 4 for row in rows)  # video_id + 3 event frames
    assert [int(f) for f in rows[0][1:]] == reviewed[0]["frame_ids"]


def test_trake_export_refuses_the_wrong_event_count(client, tmp_path, monkeypatch) -> None:
    exports = tmp_path / "exports"
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", exports)
    manifest = _trake_manifest(tmp_path, monkeypatch, n_events=3)

    response = client.post(
        "/api/aic/export",
        json={
            "queries": [
                _export_query(
                    "q160",
                    [{"video_id": "L21_V001", "frame_id": 1000, "frame_ids": [1000, 1025]}],
                    query_type="trake",
                )
            ],
            "manifest_path": str(manifest),
        },
    )

    assert response.status_code == 422
    assert "requires exactly 3" in response.json()["detail"]
    assert not exports.exists()


def test_trake_export_refuses_rows_of_different_widths(client, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    response = client.post(
        "/api/aic/export",
        json={
            "queries": [
                _export_query(
                    "q160",
                    [
                        {"video_id": "L21_V001", "frame_id": 1, "frame_ids": [1, 2, 3]},
                        {"video_id": "L21_V001", "frame_id": 4, "frame_ids": [4, 5]},
                    ],
                    query_type="trake",
                )
            ],
            "manifest_path": "",
        },
    )
    assert response.status_code == 422


def test_export_rejects_a_query_id_with_no_official_form(client, tmp_path, monkeypatch) -> None:
    """R07: ``safe/../../pwned`` used to write a CSV outside the export root."""
    exports = tmp_path / "exports"
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", exports)
    escaped = tmp_path / "pwned-kis.csv"

    for bad in ("safe/../../pwned", "q104 ", "q-104b", "alpha", "..\\..\\pwned1"):
        response = client.post(
            "/api/aic/export",
            json={
                "queries": [_export_query(bad, [{"video_id": "L21_V001", "frame_id": 1000}])],
                "manifest_path": "",
            },
        )
        assert response.status_code == 422, bad

    assert not exports.exists()
    assert not escaped.exists()


def test_two_exports_in_the_same_second_get_their_own_directories(
    client, tmp_path, monkeypatch
) -> None:
    """R10: they shared a directory, and the first export's returned sha256
    stopped matching the bytes at its own zip_path."""
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    payloads = [
        {
            "queries": [_export_query("q101", [{"video_id": "L21_V001", "frame_id": frame}])],
            "manifest_path": "",
            "label": "same",
        }
        for frame in (1000, 1300)
    ]

    first, second = (client.post("/api/aic/export", json=p).json() for p in payloads)

    assert first["out_dir"] != second["out_dir"]
    assert first["zip_sha256"] != second["zip_sha256"]
    # The evidence rule from runbook §6: hash it, then upload *that* file.
    assert aic_routes._sha256(Path(first["zip_path"])) == first["zip_sha256"]
    assert aic_routes._sha256(Path(second["zip_path"])) == second["zip_sha256"]


def test_export_rejects_the_same_query_twice(client, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    answers = [{"video_id": "L21_V001", "frame_id": 1000}]

    response = client.post(
        "/api/aic/export",
        json={
            "queries": [_export_query("q101", answers), _export_query("q101", answers)],
            "manifest_path": "",
        },
    )

    assert response.status_code == 422
    assert "twice" in response.json()["detail"]


def test_search_bounds_the_cost_of_one_request(client) -> None:
    """R11: 1 MB of query text, k=1e9 and 5000 arm names were all accepted."""
    assert client.post("/api/aic/search", json={"query_en": "x" * 4001}).status_code == 422
    assert client.post("/api/aic/search", json={"query_en": "x", "k": 10**9}).status_code == 422
    assert client.post("/api/aic/search", json={"query_en": "x", "k": 0}).status_code == 422
    assert (
        client.post("/api/aic/search", json={"query_en": "x", "arms": ["arm1"] * 5000}).status_code
        == 422
    )
    assert (
        client.post("/api/aic/search", json={"query_en": "x", "query_id": "q" * 100}).status_code
        == 422
    )


def test_a_repeated_arm_is_run_once(client) -> None:
    body = client.post(
        "/api/aic/search",
        json={"query_en": "a news anchor", "arms": ["arm1", "arm1", "arm3", "arm1"], "top": 3},
    ).json()

    assert [a["name"] for a in body["arms"]] == ["arm1", "arm3"]


def test_require_complete_false_is_the_explicit_subset_escape_hatch(
    client, tmp_path, monkeypatch
) -> None:
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    manifest = _manifest(tmp_path, ["q101", "q102"], monkeypatch)

    body = client.post(
        "/api/aic/export",
        json={
            "queries": [_export_query("q101", [{"video_id": "L21_V001", "frame_id": 1000}])],
            "manifest_path": str(manifest),
            "require_complete": False,
        },
    ).json()

    assert body["validator_valid"] is True
    assert body["missing_queries"] == ["q102"]
    assert any("no file" in w for w in body["validator_warnings"])
