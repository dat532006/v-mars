"""Contract tests for the AIC service layer and the operator API (T1).

Scope note: these are *contract* tests. They prove the wiring — one shared
implementation, hot models, provenance, coverage gating, path allow-listing —
on a synthetic 60-row corpus with a stub tower. They are deliberately **not**
evidence that the pipeline scores 0.5240; that claim rests on the byte-identical
CLI rerun recorded in docs/Reports/Round1/_archive/Plan32GB_Final_Report.md.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.aic import keyframes, official, provenance
from backend.aic.corpus import Corpus, CorpusRow, save_corpus
from backend.aic.fusion import fuse_loaded, rrf, rrf_detailed
from backend.aic.ocr_index import OcrHit, OcrRecord, OcrSourceOccurrence
from backend.aic.provenance import DECODE_LEDGER
from backend.aic.request_embeddings import RequestEmbeddingCache
from backend.aic.search_v2.interfaces import (
    INTERFACE_VERSION,
    RAW_AUTHORITATIVE_STATUSES,
    InterfaceLockError,
)
from backend.aic.search_v2.runtime import (
    CANONICAL_SOURCE_IDENTITY_MISMATCH,
    SearchV2ChannelRequest,
    SearchV2ChannelResult,
    SearchV2ChannelUnavailable,
    SearchV2RetrievedRow,
)
from backend.aic.service import (
    DEFAULT_ARMS,
    AicSearchService,
    ArmSpec,
    SearchV2SidecarOutcome,
    TranslationUnavailable,
    arms_for_chunking_profile,
    configured_default_arms,
    configured_media_info_dir,
    long_query_warning,
)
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


def test_runtime_data_root_overrides_preserve_defaults_and_follow_arm1_objects(
    monkeypatch,
) -> None:
    for name in (
        "AIC_ARM1_CORPUS_ROOT",
        "AIC_ARM2_CORPUS_ROOT",
        "AIC_ARM3_CORPUS_ROOT",
        "AIC_ARM1_OBJECTS_INDEX",
        "AIC_MEDIA_INFO_ROOT",
    ):
        monkeypatch.delenv(name, raising=False)
    assert configured_default_arms() == DEFAULT_ARMS

    monkeypatch.setenv("AIC_ARM1_CORPUS_ROOT", "D:/locked/clip")
    monkeypatch.setenv("AIC_ARM2_CORPUS_ROOT", "D:/locked/so400m")
    monkeypatch.setenv("AIC_ARM3_CORPUS_ROOT", "D:/locked/so400m")
    monkeypatch.setenv("AIC_MEDIA_INFO_ROOT", "D:/locked/media-info")
    arms = {arm.name: arm for arm in configured_default_arms()}

    assert arms["arm1"].corpus_dir == "D:/locked/clip"
    assert arms["arm1"].objects_index == str(Path("D:/locked/clip") / "objects.jsonl")
    assert arms["arm2"].corpus_dir == "D:/locked/so400m"
    assert arms["arm3"].corpus_dir == "D:/locked/so400m"
    assert configured_media_info_dir() == "D:/locked/media-info"


def test_search_fuses_both_arms_and_reports_provenance(service) -> None:
    outcome = service.search(query_vi="nguoi dan", query_en="anchor", k=3, top=10)

    assert not outcome.degraded
    assert outcome.arms_ok == ["arm1", "arm3"]
    assert len(outcome.fused) == 10
    assert outcome.fused[0].arms == ("arm1", "arm3")


def test_per_video_cap_is_opt_in_backfilled_and_leaves_default_unchanged(service) -> None:
    baseline = service.search(query_vi="người dẫn", query_en="anchor", top=10)
    explicit_baseline = service.search(
        query_vi="người dẫn", query_en="anchor", top=10, max_slots_per_video=None
    )
    capped = service.search(query_vi="người dẫn", query_en="anchor", top=10, max_slots_per_video=3)

    assert [item.item for item in explicit_baseline.fused] == [item.item for item in baseline.fused]
    counts: dict[str, int] = {}
    for item in capped.fused:
        counts[item.video_id] = counts.get(item.video_id, 0) + 1
    assert counts and max(counts.values()) <= 3
    assert len(capped.fused) == 6  # all two-video backfill available under this cap
    assert any("NON-STANDARD experiment" in warning for warning in capped.warnings)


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


def test_long_query_warning_uses_actual_tokenizer_budget_not_word_count() -> None:
    encoder = _StubEncoder()
    encoder.max_content_tokens = 8
    encoder.count_tokens = lambda text: 9 if text == "q5 short words" else 7

    warning = long_query_warning("q5", "q5 short words", encoder)

    assert warning is not None
    assert "9 content tokens" in warning
    assert "budget is 8" in warning
    assert long_query_warning("short", "many " * 100, encoder) is None


def test_chunking_profiles_construct_exact_variants_without_promoting_default() -> None:
    expected = {
        "baseline": ["off", "off", "mean"],
        "all_mean": ["mean", "mean", "mean"],
        "max_max_mean": ["max", "max", "mean"],
        "mean_off_mean": ["mean", "off", "mean"],
    }
    original = [arm.query_chunking for arm in DEFAULT_ARMS]

    for profile, modes in expected.items():
        assert [
            arm.query_chunking for arm in arms_for_chunking_profile(list(DEFAULT_ARMS), profile)
        ] == modes

    assert [arm.query_chunking for arm in DEFAULT_ARMS] == original == ["off", "off", "mean"]


def test_frame_context_with_absent_root_is_hermetic(service, tmp_path, monkeypatch) -> None:
    root = tmp_path / "absent-keyframes"
    monkeypatch.setenv(keyframes.KEYFRAME_DIR_ENV, str(root))

    context = service.frame_context("L21_V001", 1250, neighbors=2)

    assert context["exact_match"] is True
    assert context["target"]["frame_id"] == 1250
    assert [n["n"] for n in context["neighbors"]] == [9, 10, 11, 12, 13]
    assert sum(1 for n in context["neighbors"] if n["is_target"]) == 1
    assert context["keyframes_dir_present"] is False
    assert context["target"]["keyframe_available"] is False
    assert context["target"]["keyframe_url"] == ""


def test_frame_context_with_present_root_but_absent_target_is_hermetic(
    service, tmp_path, monkeypatch
) -> None:
    root = tmp_path / "empty-keyframes"
    root.mkdir()
    monkeypatch.setenv(keyframes.KEYFRAME_DIR_ENV, str(root))

    context = service.frame_context("L21_V001", 1250, neighbors=0)

    assert context["keyframes_dir_present"] is True
    assert context["target"]["keyframe_available"] is False
    assert context["target"]["keyframe_url"] == ""


def test_frame_context_with_present_target_uses_the_same_dynamic_root(
    service, tmp_path, monkeypatch
) -> None:
    root = tmp_path / "keyframes"
    target = root / "L21_V001" / "011.jpg"
    target.parent.mkdir(parents=True)
    target.write_bytes(b"controlled fixture")
    monkeypatch.setenv(keyframes.KEYFRAME_DIR_ENV, str(root))

    context = service.frame_context("L21_V001", 1250, neighbors=0)

    assert context["keyframes_dir_present"] is True
    assert context["target"]["keyframe_available"] is True
    assert context["target"]["keyframe_url"] == "/api/aic/keyframe/L21_V001/11"


def test_frame_context_falls_back_to_the_nearest_keyframe(service) -> None:
    context = service.frame_context("L21_V001", 1251, neighbors=1)

    assert context["exact_match"] is False
    assert context["target"]["frame_id"] == 1250


def test_mapped_preview_snaps_timestamp_to_official_row(service) -> None:
    preview = service.mapped_frame_preview("L21_V001", timestamp=10.4, neighbors=2)

    assert preview["official_mapped"] is True
    assert preview["requested_timestamp"] == 10.4
    assert preview["snapped_keyframe_n"] == 11
    assert preview["snapped_frame_idx"] == 1250
    assert preview["snap_delta_seconds"] == 0.4
    assert [row["n"] for row in preview["neighbors"]] == [9, 10, 11, 12, 13]


def test_mapped_preview_accepts_ordinal_and_refuses_ambiguous_locator(service) -> None:
    assert service.mapped_frame_preview("L21_V001", keyframe_n=3)["snapped_frame_idx"] == 1050
    with pytest.raises(ValueError, match="exactly one"):
        service.mapped_frame_preview("L21_V001", timestamp=1, frame_idx=1000)


def test_mapped_preview_estimates_frame_locator_delta_from_official_mapping(service) -> None:
    preview = service.mapped_frame_preview("L21_V001", frame_idx=1260)

    assert preview["requested_timestamp"] == 10.4
    assert preview["snapped_frame_idx"] == 1250
    assert preview["snap_delta_seconds"] == 0.4


def test_within_video_search_scores_every_official_row_not_global_survivors(service) -> None:
    global_frames = {
        int(item.frame_id)
        for item in service.search(query_vi="người dẫn", query_en="anchor", top=5).fused
        if item.video_id == "L21_V001"
    }

    outcome = service.search_within_video(
        video_id="L21_V001",
        query_vi="người dẫn",
        query_en="anchor",
        query_id="query-p1-2-kis",
    )

    assert len(outcome.candidates) == 30
    assert {candidate.row.n for candidate in outcome.candidates} == set(range(1, 31))
    assert all(candidate.row.video_id == "L21_V001" for candidate in outcome.candidates)
    assert [candidate.score for candidate in outcome.candidates] == sorted(
        (candidate.score for candidate in outcome.candidates), reverse=True
    )
    # The last official frame is absent from global top-5 but remains reachable
    # inside the selected video's complete candidate set.
    assert 1725 not in global_frames
    assert any(candidate.row.frame_idx == 1725 for candidate in outcome.candidates)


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


def _phase1c_current_year_row(query_id: str) -> dict:
    path = Path(__file__).parent / "fixtures" / "aic_search_v2_phase1c_intents_v1.jsonl"
    return next(
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if f'"query_id":"{query_id}"' in line and '"fixture_class":"current_year_plan"' in line
    )


def _install_t31_sidecar_runners(service, monkeypatch) -> list[str]:
    calls: list[str] = []

    def visual(request, **_kwargs):
        calls.append(request.channel_id)
        row = SearchV2RetrievedRow(
            video_id="L01_V001",
            frame_idx=100,
            official_n=7,
            rank=1,
            score=1.0,
        )
        return SearchV2ChannelResult(rows=(row,), returned_row_count=1)

    def ocr(request):
        calls.append(request.channel_id)
        assert request.mark_native_call_started() is True
        rows = (
            SearchV2RetrievedRow(
                video_id="L01_V001",
                frame_idx=100,
                official_n=7,
                source_video_id="L01_V001",
                source_n=7,
                rank=1,
                score=0.9,
            ),
            SearchV2RetrievedRow(
                video_id="L01_V001",
                frame_idx=100,
                official_n=7,
                source_video_id="L01_V001",
                source_n=8,
                rank=2,
                score=0.8,
            ),
        )
        return SearchV2ChannelResult(rows=rows, returned_row_count=len(rows))

    monkeypatch.setattr(service, "_search_v2_visual_channel", visual)
    monkeypatch.setattr(service, "_search_v2_ocr_channel", ocr)
    return calls


def test_mapped_preview_endpoint_is_timestamp_first_and_mapped(client) -> None:
    response = client.get("/api/aic/mapped-preview/L21_V001", params={"timestamp": "10.4"})

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["target"]["frame_id"] == 1250
    assert data["official_mapped"] is True
    assert client.get("/api/aic/mapped-preview/L21_V001").status_code == 422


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


def _without_runtime_elapsed(body: dict) -> dict:
    comparable = json.loads(json.dumps(body))
    comparable.pop("elapsed_ms", None)
    for arm in comparable.get("arms", []):
        arm.pop("elapsed_ms", None)
    return comparable


def test_search_v2_absent_and_false_are_the_exact_legacy_off_path(
    client, service, monkeypatch
) -> None:
    def forbidden_sidecar(**kwargs):
        raise AssertionError(f"SearchV2 OFF path executed: {kwargs}")

    arm_inputs: list[tuple[str, str, str]] = []
    original_run_arm = service.run_arm

    def recording_run_arm(arm, **kwargs):
        arm_inputs.append((arm.name, kwargs["query_vi"], kwargs["query_en"]))
        return original_run_arm(arm, **kwargs)

    monkeypatch.setattr(service, "search_v2_sidecar", forbidden_sidecar)
    monkeypatch.setattr(service, "run_arm", recording_run_arm)
    payload = {
        "query_vi": "nguoi dan chuong trinh",
        "query_en": "a news anchor",
        "top": 5,
    }

    absent = client.post("/api/aic/search", json=payload)
    explicit_false = client.post(
        "/api/aic/search",
        json={**payload, "experimental_search_v2": False},
    )

    assert absent.status_code == explicit_false.status_code == 200
    assert _without_runtime_elapsed(absent.json()) == _without_runtime_elapsed(
        explicit_false.json()
    )
    assert arm_inputs[:2] == arm_inputs[2:]
    assert absent.json()["search_v2"] is None
    assert absent.json()["search_v2_phase3"] is None


@pytest.mark.parametrize(
    (
        "query_id",
        "expected_status",
        "expected_visual_calls",
        "expected_ocr_calls",
        "expected_evidence",
    ),
    [
        ("query-p1-12-kis", "complete", 3, 0, 3),
        ("query-p1-16-trake", "complete", 9, 0, 9),
        ("query-p1-17-qa", "complete", 6, 1, 8),
        ("query-p1-22-kis", "partial", 3, 0, 3),
    ],
)
def test_t31_sidecar_outcome_builds_valid_bundle_from_the_single_runtime_result(
    service,
    monkeypatch,
    query_id,
    expected_status,
    expected_visual_calls,
    expected_ocr_calls,
    expected_evidence,
) -> None:
    row = _phase1c_current_year_row(query_id)
    calls = _install_t31_sidecar_runners(service, monkeypatch)

    outcome = service._search_v2_sidecar_outcome(
        query_id=query_id,
        query_type=row["query_type"],
        source_text=row["source_text"],
        source_text_sha256=hashlib.sha256(row["source_text"].encode("utf-8")).hexdigest(),
    )

    assert outcome.record["status"] == expected_status
    assert outcome.bundle is not None
    outcome.bundle.validate()
    assert outcome.bundle.interface_version == INTERFACE_VERSION
    assert outcome.bundle.status == expected_status
    assert outcome.bundle.query.query_id == query_id
    assert len(outcome.bundle.candidates) == 1
    assert len(outcome.bundle.evidence) == expected_evidence
    assert calls.count("ocr_b") == expected_ocr_calls
    assert len(calls) - calls.count("ocr_b") == expected_visual_calls
    assert outcome.record["usage"]["raw_baseline_invocation_count"] == 1
    assert outcome.record["usage"]["supplemental_retrieval_call_count"] == len(calls)
    assert outcome.record["usage"]["per_channel_calls"]["asr"] == 0
    assert outcome.record["asr_runtime_call_count"] == 0
    if query_id == "query-p1-17-qa":
        ocr_source_ns = [
            item.frame.source_n for item in outcome.bundle.evidence if item.channel_id == "ocr_b"
        ]
        assert ocr_source_ns == [7, 8]


def test_t31_public_sidecar_record_is_the_exact_single_runtime_record(service, monkeypatch) -> None:
    import backend.aic.search_v2.runtime as runtime_module
    import backend.aic.service as service_module

    row = _phase1c_current_year_row("query-p1-12-kis")
    calls = _install_t31_sidecar_runners(service, monkeypatch)
    runtime_results = []
    bundle_inputs = []
    real_execute = runtime_module.execute_search_v2_runtime
    real_build = service_module.build_retrieval_bundle_v1

    def capturing_execute(**kwargs):
        result = real_execute(**kwargs)
        runtime_results.append(result)
        return result

    def capturing_build(**kwargs):
        bundle_inputs.append(kwargs)
        return real_build(**kwargs)

    monkeypatch.setattr(runtime_module, "execute_search_v2_runtime", capturing_execute)
    monkeypatch.setattr(service_module, "build_retrieval_bundle_v1", capturing_build)

    record = service.search_v2_sidecar(
        query_id=row["query_id"],
        query_type=row["query_type"],
        source_text=row["source_text"],
    )

    assert len(runtime_results) == 1
    assert len(bundle_inputs) == 1
    assert bundle_inputs[0]["result"] is runtime_results[0]
    assert record == runtime_results[0].to_record()
    assert record["usage"]["raw_baseline_invocation_count"] == 1
    assert record["usage"]["supplemental_retrieval_call_count"] == len(calls) == 3
    assert record["production_order_replaced"] is False
    assert record["early_modality_intersection_used"] is False
    assert record["phase3_fusion_applied"] is False


def test_t31_bundle_digest_is_deterministic(service, monkeypatch) -> None:
    row = _phase1c_current_year_row("query-p1-12-kis")
    calls = _install_t31_sidecar_runners(service, monkeypatch)
    kwargs = {
        "query_id": row["query_id"],
        "query_type": row["query_type"],
        "source_text": row["source_text"],
    }

    first = service._search_v2_sidecar_outcome(**kwargs)
    second = service._search_v2_sidecar_outcome(**kwargs)

    assert first.bundle is not None
    assert second.bundle is not None
    assert first.record == second.record
    assert first.bundle.canonical_digest == second.bundle.canonical_digest
    assert len(calls) == 6


def test_t31_interface_lock_failure_keeps_the_approved_record(service, monkeypatch, caplog) -> None:
    import backend.aic.search_v2.runtime as runtime_module
    import backend.aic.service as service_module

    row = _phase1c_current_year_row("query-p1-12-kis")
    calls = _install_t31_sidecar_runners(service, monkeypatch)
    runtime_results = []
    real_execute = runtime_module.execute_search_v2_runtime

    def capturing_execute(**kwargs):
        result = real_execute(**kwargs)
        runtime_results.append(result)
        return result

    def reject_bundle(**_kwargs):
        raise InterfaceLockError("test-only invalid bundle")

    monkeypatch.setattr(runtime_module, "execute_search_v2_runtime", capturing_execute)
    monkeypatch.setattr(service_module, "build_retrieval_bundle_v1", reject_bundle)

    outcome = service._search_v2_sidecar_outcome(
        query_id=row["query_id"],
        query_type=row["query_type"],
        source_text=row["source_text"],
    )

    assert len(runtime_results) == 1
    assert outcome.record == runtime_results[0].to_record()
    assert outcome.record["status"] == "complete"
    assert outcome.bundle is None
    assert len(calls) == 3
    assert "failed Interface Lock validation" in caplog.text


def test_t31_runtime_raw_authoritative_result_never_builds_a_bundle(service, monkeypatch) -> None:
    import backend.aic.service as service_module

    row = _phase1c_current_year_row("query-p1-12-kis")

    def unavailable_visual(_request, **_kwargs):
        raise SearchV2ChannelUnavailable("test-only required visual unavailable")

    def forbidden_bundle(**_kwargs):
        raise AssertionError("raw-authoritative runtime result reached the bundle builder")

    monkeypatch.setattr(service, "_search_v2_visual_channel", unavailable_visual)
    monkeypatch.setattr(service_module, "build_retrieval_bundle_v1", forbidden_bundle)

    outcome = service._search_v2_sidecar_outcome(
        query_id=row["query_id"],
        query_type=row["query_type"],
        source_text=row["source_text"],
    )

    assert outcome.record["status"] in RAW_AUTHORITATIVE_STATUSES
    assert outcome.record["candidates"] == []
    assert outcome.record["evidence"] == []
    assert outcome.bundle is None


def test_search_v2_flag_on_keeps_legacy_results_and_adds_bounded_sidecar(
    client, service, monkeypatch
) -> None:
    sidecar = {
        "schema_version": 1,
        "runtime_version": "search-v2-phase2b-runtime-v1",
        "status": "complete",
        "source_plan_digest": "1" * 64,
        "execution_plan_digest": "2" * 64,
        "budget_profile_id": "P2A-PROFILE-SAFE-CANDIDATE-V1",
        "budget_profile_digest": "3" * 64,
        "authority_lock_sha": "096f7fa45db919e9c4953ae30c1758c5c7bb0339",
        "authority_fixture_sha256": "4" * 64,
        "authority_manifest_sha256": "5" * 64,
        "authority_manifest_digest": "6" * 64,
        "authority_freeze_digest": "7" * 64,
        "usage": {
            "raw_baseline_invocation_count": 1,
            "supplemental_retrieval_call_count": 3,
            "per_channel_calls": {
                "arm1": 1,
                "arm2": 1,
                "arm3": 1,
                "ocr_b": 0,
                "asr": 0,
            },
            "returned_rows": 3,
            "unique_candidates": 1,
            "evidence_records": 3,
            "evidence_bytes": 100,
            "timeouts": 0,
            "unavailable_channels": {
                "arm1": 0,
                "arm2": 0,
                "arm3": 0,
                "ocr_b": 0,
                "asr": 0,
            },
        },
        "stop_reasons": [],
        "candidates": [],
        "evidence": [],
        "production_order_replaced": False,
        "early_modality_intersection_used": False,
        "phase3_fusion_applied": False,
        "asr_runtime_call_count": 0,
    }
    sidecar_calls: list[dict] = []

    def fake_sidecar_outcome(**kwargs):
        sidecar_calls.append(kwargs)
        return SearchV2SidecarOutcome(record=sidecar, bundle=None)

    monkeypatch.setattr(service, "_search_v2_sidecar_outcome", fake_sidecar_outcome)
    payload = {
        "query_id": "query-p1-1-kis",
        "query_vi": "nguoi dan chuong trinh",
        "query_en": "a news anchor",
        "top": 5,
    }
    canonical_text = "nguoi dan\r\nchuong trinh"
    canonical_sha256 = hashlib.sha256(canonical_text.encode("utf-8")).hexdigest()
    legacy = client.post("/api/aic/search", json=payload)
    enabled = client.post(
        "/api/aic/search",
        json={
            **payload,
            "experimental_search_v2": True,
            "semantic_source": {
                "query_id": payload["query_id"],
                "text": canonical_text,
                "text_sha256": canonical_sha256,
            },
        },
    )

    assert legacy.status_code == enabled.status_code == 200
    enabled_body = enabled.json()
    legacy_body = legacy.json()
    enabled_without_sidecar = dict(enabled_body)
    enabled_without_sidecar["search_v2"] = None
    assert _without_runtime_elapsed(enabled_without_sidecar) == _without_runtime_elapsed(
        legacy_body
    )
    assert len(sidecar_calls) == 1
    call = dict(sidecar_calls[0])
    # The sidecar is handed the request-local embedding cache the legacy arms
    # just filled; it is a per-request object, never process-wide state.
    cache = call.pop("embedding_cache")
    assert isinstance(cache, RequestEmbeddingCache)
    assert cache is not service._search_v2_resolver  # not stashed on the service
    assert call == {
        "query_id": "query-p1-1-kis",
        "query_type": "kis",
        "source_text": canonical_text,
        "source_text_sha256": canonical_sha256,
    }
    assert enabled_body["search_v2"] == sidecar
    assert enabled_body["search_v2_phase3"] is None
    assert enabled_body["results"] == legacy_body["results"]


def test_x4_flag_on_exposes_separate_phase3_record_from_one_sidecar_run(
    client, service, monkeypatch
) -> None:
    row = _phase1c_current_year_row("query-p1-12-kis")
    runtime_calls = _install_t31_sidecar_runners(service, monkeypatch)
    seam_calls = 0
    real_seam = service._search_v2_sidecar_outcome

    def one_seam(**kwargs):
        nonlocal seam_calls
        seam_calls += 1
        return real_seam(**kwargs)

    monkeypatch.setattr(service, "_search_v2_sidecar_outcome", one_seam)
    response = client.post(
        "/api/aic/search",
        json={
            "query_id": row["query_id"],
            "query_type": row["query_type"],
            "query_vi": row["source_text"],
            "query_en": "typed legacy English",
            "top": 5,
            "experimental_search_v2": True,
            "semantic_source": {
                "query_id": row["query_id"],
                "text": row["source_text"],
                "text_sha256": hashlib.sha256(row["source_text"].encode()).hexdigest(),
            },
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert seam_calls == 1
    assert len(runtime_calls) == 3
    assert body["search_v2"]["phase3_fusion_applied"] is False
    phase3 = body["search_v2_phase3"]
    assert phase3 is not None
    assert phase3["x3_policy_id"] == "search-v2-x3-best-source-prefix-k10-v1"
    assert phase3["global_retrieval_duplicated"] is False
    assert phase3["verifier_results"] == []
    assert phase3["verifier_weights"] == {
        "supported": 1.0,
        "abstain": 1.0,
        "contradicted": 1.0,
        "unavailable": 1.0,
    }
    assert phase3["usage"]["rows_scored"] <= 9480


@pytest.mark.parametrize(
    "semantic_source",
    [
        {
            "query_id": "query-p1-1-kis",
            "text": "canonical text",
            "text_sha256": "0" * 64,
        },
        {
            "query_id": "query-p1-2-kis",
            "text": "canonical text",
            "text_sha256": hashlib.sha256(b"canonical text").hexdigest(),
        },
    ],
)
def test_search_v2_semantic_source_hash_and_query_binding_fail_validation(
    client, semantic_source
) -> None:
    response = client.post(
        "/api/aic/search",
        json={
            "query_id": "query-p1-1-kis",
            "query_vi": "display text",
            "query_en": "typed English",
            "experimental_search_v2": True,
            "semantic_source": semantic_source,
        },
    )

    assert response.status_code == 422


def test_known_current_year_source_mismatch_stops_before_fallback_or_native_calls(
    service, monkeypatch
) -> None:
    phase1c_path = Path(__file__).parent / "fixtures" / "aic_search_v2_phase1c_intents_v1.jsonl"
    row = next(
        json.loads(line)
        for line in phase1c_path.read_text(encoding="utf-8").splitlines()
        if '"query_id":"query-p1-6-kis"' in line and '"fixture_class":"current_year_plan"' in line
    )
    flattened = row["source_text"].replace("\r\n", " ")
    native_calls: list[str] = []

    monkeypatch.setattr(
        service,
        "_search_v2_visual_channel",
        lambda request, **_kwargs: native_calls.append(request.channel_id),
    )
    monkeypatch.setattr(
        service,
        "_search_v2_ocr_channel",
        lambda request: native_calls.append(request.channel_id),
    )
    outcome = service.search(
        query_vi=flattened,
        query_en="typed legacy English",
        query_id=row["query_id"],
        query_type=row["query_type"],
        enable_search_v2=True,
        semantic_source_text=flattened,
        semantic_source_sha256=hashlib.sha256(flattened.encode("utf-8")).hexdigest(),
    )

    assert outcome.fused
    assert outcome.search_v2["status"] == "authority_failure"
    assert outcome.search_v2["usage"]["raw_baseline_invocation_count"] == 1
    assert outcome.search_v2["usage"]["supplemental_retrieval_call_count"] == 0
    assert outcome.search_v2["stop_reasons"] == [CANONICAL_SOURCE_IDENTITY_MISMATCH]
    assert service._search_v2_resolver.fallback_call_count == 0
    assert native_calls == []


def test_search_v2_ocr_adapter_reuses_t3_2_and_preserves_source_occurrences(
    service, monkeypatch
) -> None:
    final_row = CorpusRow(0, "L21_V001", 11, 1250, 10.0, 3)
    first = OcrRecord("L21_V001", 7, "chữ trên màn hình", 0.9, 1, final_row)
    second = OcrRecord("L21_V001", 8, "chữ trên màn hình", 0.8, 1, final_row)
    hit = OcrHit(
        record=first,
        score=0.9,
        rank=1,
        occurrences=(
            OcrSourceOccurrence(first, 0.9, 1),
            OcrSourceOccurrence(second, 0.8, 2),
        ),
    )
    search_calls: list[tuple[str, int]] = []

    class StubT32Index:
        def search(self, query_text, config):
            search_calls.append((query_text, config.top_k))
            return [hit]

    monkeypatch.setattr("backend.aic.service.is_text_bearing_query", lambda text: False)
    monkeypatch.setattr("backend.aic.service.ocr_query_text", lambda text: "folded OCR query")
    monkeypatch.setattr(service, "ocr_index", lambda: StubT32Index())
    request = SearchV2ChannelRequest(
        query_id="synthetic-ocr-qa",
        source_plan_digest="1" * 64,
        execution_plan_digest="2" * 64,
        clue_id="sem-001",
        clue_excerpt_sha256="3" * 64,
        capability="ocr",
        channel_id="ocr_b",
        query_vi="dòng chữ trên màn hình",
        query_en="",
        query_en_sha256=None,
        binding_provenance="ORIGINAL_VI_OCR",
        top_k=300,
        timeout_ms=10_000,
    )

    result = service._search_v2_ocr_channel(request)

    assert search_calls == [("folded OCR query", 300)]
    assert request.native_call_started is True
    assert result.returned_row_count == 2
    assert [(row.source_video_id, row.source_n) for row in result.rows] == [
        ("L21_V001", 7),
        ("L21_V001", 8),
    ]
    assert {(row.video_id, row.frame_idx, row.official_n) for row in result.rows} == {
        ("L21_V001", 1250, 11)
    }


def test_search_v2_ocr_adapter_unavailable_precondition_never_marks_native_call(
    service, monkeypatch
) -> None:
    monkeypatch.setattr(
        service,
        "ocr_index",
        lambda: (_ for _ in ()).throw(ValueError("missing OCR index")),
    )
    request = SearchV2ChannelRequest(
        query_id="synthetic-ocr-unavailable-qa",
        source_plan_digest="1" * 64,
        execution_plan_digest="2" * 64,
        clue_id="sem-001",
        clue_excerpt_sha256="3" * 64,
        capability="ocr",
        channel_id="ocr_b",
        query_vi="dòng chữ trên màn hình",
        query_en="",
        query_en_sha256=None,
        binding_provenance="ORIGINAL_VI_OCR",
        top_k=300,
        timeout_ms=10_000,
    )

    with pytest.raises(SearchV2ChannelUnavailable, match="OCR index unavailable"):
        service._search_v2_ocr_channel(request)

    assert request.native_call_started is False


def test_search_v2_authority_load_failure_keeps_raw_baseline_and_makes_zero_calls(
    service, monkeypatch
) -> None:
    import backend.aic.search_v2.english_authority as authority_module

    phase1c_path = Path(__file__).parent / "fixtures" / "aic_search_v2_phase1c_intents_v1.jsonl"
    row = next(
        json.loads(line)
        for line in phase1c_path.read_text(encoding="utf-8").splitlines()
        if '"query_id":"query-p1-1-kis"' in line and '"fixture_class":"current_year_plan"' in line
    )

    def reject_authority():
        raise authority_module.PerClueEnglishAuthorityError("tampered authority")

    monkeypatch.setattr(authority_module, "load_per_clue_english_authority", reject_authority)
    seam = service._search_v2_sidecar_outcome(
        query_id=row["query_id"],
        query_type=row["query_type"],
        source_text=row["source_text"],
    )
    outcome = service.search(
        query_vi=row["source_text"],
        query_en="typed legacy English",
        query_id=row["query_id"],
        enable_search_v2=True,
    )

    assert seam.bundle is None
    assert seam.record["status"] == "authority_failure"
    assert seam.record["candidates"] == []
    assert seam.record["evidence"] == []
    assert outcome.fused
    assert outcome.search_v2["status"] == "authority_failure"
    assert outcome.search_v2["usage"]["raw_baseline_invocation_count"] == 1
    assert outcome.search_v2["usage"]["supplemental_retrieval_call_count"] == 0
    assert outcome.search_v2["candidates"] == []


def test_search_endpoint_exposes_cap_only_when_explicitly_requested(client) -> None:
    baseline = client.post(
        "/api/aic/search",
        json={"query_vi": "người dẫn", "query_en": "anchor", "top": 10},
    ).json()
    capped = client.post(
        "/api/aic/search",
        json={
            "query_vi": "người dẫn",
            "query_en": "anchor",
            "top": 10,
            "max_slots_per_video": 2,
        },
    ).json()

    assert len(baseline["results"]) == 10
    counts: dict[str, int] = {}
    for item in capped["results"]:
        counts[item["video_id"]] = counts.get(item["video_id"], 0) + 1
    assert max(counts.values()) <= 2
    assert any("NON-STANDARD experiment" in warning for warning in capped["warnings"])


def test_search_endpoint_exposes_experimental_chunking_profile(client) -> None:
    response = client.post(
        "/api/aic/search",
        json={
            "query_vi": "mot hai ba bon nam sau bay tam chin",
            "query_en": "one two three four five six seven eight nine",
            "chunking_profile": "all_mean",
            "top": 3,
        },
    )

    assert response.status_code == 200, response.json()
    assert {arm["chunking"] for arm in response.json()["arms"]} == {"mean"}


def test_search_endpoint_refuses_two_chunking_controls(client) -> None:
    response = client.post(
        "/api/aic/search",
        json={"query_en": "x", "chunking": "mean", "chunking_profile": "baseline"},
    )
    assert response.status_code == 422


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


# --------------------------------------------------------------------------- #
# R3-02 — the keyframe image itself (Plan32GB T1: "duyệt 100 ô ảnh")
# --------------------------------------------------------------------------- #


@pytest.fixture
def keyframe_root(tmp_path, monkeypatch):
    """A stand-in for BTC's ~200 GB keyframe archive: one real 1x1 JPEG."""
    root = tmp_path / "keyframes"
    (root / "L21_V001").mkdir(parents=True)
    # Smallest thing that is unambiguously a JPEG on the wire.
    (root / "L21_V001" / "001.jpg").write_bytes(
        bytes.fromhex(
            "ffd8ffe000104a46494600010100000100010000ffdb004300"
            + "08" * 64
            + "ffc9000b080001000101011100ffcc000600101005ffda0008010100003f00d2cf20ffd9"
        )
    )
    # Deployment bootstrap seeds this environment value from the authority
    # manifest; the fixture must override the effective root explicitly.
    monkeypatch.setenv("AIC_KEYFRAME_DIR", str(root))
    return root


def test_keyframe_endpoint_serves_the_image(client, keyframe_root) -> None:
    response = client.get("/api/aic/keyframe/L21_V001/1")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"
    assert response.content.startswith(b"\xff\xd8\xff")


def test_keyframe_endpoint_404s_with_the_archive_path_when_absent(client, keyframe_root) -> None:
    response = client.get("/api/aic/keyframe/L21_V001/999")
    assert response.status_code == 404
    # The operator needs to know *which* file to look for in the download.
    assert "Keyframes/L21_V001/999.jpg" in response.json()["detail"]


def test_keyframe_endpoint_refuses_to_walk_out_of_the_archive(client, keyframe_root) -> None:
    """``video_id`` is a path segment straight off the URL."""
    for bad in ("..", "..%2F..%2Fetc", "L21_V001%2F..%2F..%2Fsecrets", "a.b"):
        response = client.get(f"/api/aic/keyframe/{bad}/1")
        assert response.status_code in (404, 422), bad
        assert b"\xff\xd8\xff" not in response.content, bad
    assert client.get("/api/aic/keyframe/L21_V001/0").status_code == 422


def test_search_results_link_the_image_only_when_it_exists(client, keyframe_root) -> None:
    """`keyframe_available` used to be true for a whole video directory.

    A partial download then told the panel to promise a picture for every frame
    of that video, ninety-nine of which do not exist.
    """
    results = client.post("/api/aic/search", json={"query_en": "a news anchor", "top": 20}).json()[
        "results"
    ]
    assert results, "the tiny corpus should return something to review"

    by_n = {(r["video_id"], r["n"]): r for r in results}
    # Row 0 of the tiny corpus is (L21_V001, n=1) with the top feature value, so
    # it is always in a top-20 — asserting rather than skipping keeps the
    # positive half of this test from quietly disappearing.
    present = by_n[("L21_V001", 1)]
    assert present["keyframe_url"] == "/api/aic/keyframe/L21_V001/1"
    assert present["keyframe_available"] is True
    assert present["keyframe_path"] == "Keyframes/L21_V001/001.jpg"

    for (video_id, n), row in by_n.items():
        if (video_id, n) != ("L21_V001", 1):
            assert row["keyframe_url"] == "", (video_id, n)
            assert row["keyframe_available"] is False, (video_id, n)


# --------------------------------------------------------------------------- #
# R3-08 — a running search must not make the API unanswerable
# --------------------------------------------------------------------------- #


def test_the_heavy_routes_are_not_declared_on_the_event_loop() -> None:
    """`async def` + synchronous work = the loop is held for the whole request.

    Starlette runs a plain ``def`` handler in a threadpool and an ``async def``
    one directly on the event loop. Retrieval, export and warmup are seconds of
    synchronous NumPy/torch, so as coroutines they blocked every other route —
    including the health and status polls the UI header uses to decide whether
    the API is alive.
    """
    import inspect

    for fn in (
        aic_routes.aic_search,
        aic_routes.aic_export,
        aic_routes.aic_warmup,
        aic_routes.aic_frame,
        aic_routes.aic_health,  # validates corpus bytes on a cache miss
    ):
        assert not inspect.iscoroutinefunction(fn), f"{fn.__name__} would block the event loop"

    for fn in (aic_routes.aic_status,):
        assert inspect.iscoroutinefunction(fn), f"{fn.__name__} is cheap; keep it on the loop"


def test_status_answers_while_a_search_is_still_running(client, monkeypatch) -> None:
    """The behavioural half of the test above."""
    import threading
    import time

    service = aic_routes.get_service()
    original = service.search
    running = threading.Event()

    def slow_search(**kwargs):
        running.set()
        time.sleep(1.0)
        return original(**kwargs)

    monkeypatch.setattr(service, "search", slow_search)

    codes: list[int] = []
    searcher = threading.Thread(
        target=lambda: codes.append(
            client.post("/api/aic/search", json={"query_en": "a news anchor", "top": 5}).status_code
        )
    )
    searcher.start()
    try:
        assert running.wait(timeout=5), "the search never started"
        started = time.perf_counter()
        assert client.get("/api/aic/status").status_code == 200
        waited = time.perf_counter() - started
    finally:
        searcher.join(timeout=15)

    assert codes == [200]
    assert waited < 0.5, f"/status waited {waited:.2f}s behind a 1s search"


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


def _make_official(monkeypatch, path, count: int) -> None:
    """Tell the server *this* file, at this length, is the competition manifest.

    In production those two facts come from the environment and default to
    ``data/eval/query_manifest_btc.jsonl`` / 100 (asserted below). A test that
    wants a pack to be able to reach ``upload_ready`` has to install its fixture
    manifest deliberately, which is the point: since R4-01 no manifest is
    official merely by being passed in the request.
    """
    monkeypatch.setattr(aic_routes, "OFFICIAL_MANIFEST", path)
    monkeypatch.setattr(aic_routes, "EXPECTED_QUERY_COUNT", count)


def _manifest(tmp_path, query_ids: list[str], monkeypatch=None, *, official=True, name="manifest"):
    """Write a manifest and, when asked, make tmp_path the allowed manifest root.

    ``/api/aic/export`` only accepts manifests under the repository root, so a
    test manifest in tmp_path needs that root repointed — the same restriction
    the negative tests below assert.

    ``official=True`` also installs it as *the* manifest this server measures
    coverage against (R4-01), at its own length. That is what the shipped
    configuration means: ``data/eval/query_manifest_btc.jsonl`` holding exactly
    100 queries. Tests that need a manifest which is **not** the official one —
    the debug manifest of review cases B and D — pass ``official=False`` and get
    a second file the server has never been told to trust.
    """
    path = tmp_path / f"{name}.jsonl"
    path.write_text(
        "\n".join(json.dumps({"query_id": q, "type": "kis"}) for q in query_ids),
        encoding="utf-8",
    )
    if monkeypatch is not None:
        monkeypatch.setattr(aic_routes, "REPO_ROOT", tmp_path.resolve())
        if official:
            _make_official(monkeypatch, path, len(query_ids))
    return path


def test_export_round_trip_is_upload_ready_when_complete(client, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    manifest = _manifest(tmp_path, ["q101", "q102"], monkeypatch)

    response = client.post(
        "/api/aic/export",
        json={
            "queries": [
                _export_query(q, [{"video_id": "L21_V001", "frame_id": 1000 + i * 25}])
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


def test_export_writes_a_decoded_frames_log_for_server_attested_rows_only(
    client, tmp_path, monkeypatch
) -> None:
    """A4 provenance: only frames this server really decoded land in the log.

    ``--allow-decoded-frames`` (scripts/validate_submission.py) checks this
    sidecar because the video's keyframe span alone cannot tell a real A4
    decode apart from a --density guess — both are a bare integer between two
    keyframes.

    F-PROV-002 changed what fills it. ``picked_frame`` used to be believed on
    its own; now it is a *request*, and the grant comes from
    ``provenance.DECODE_LEDGER`` — written by backend/aic/frames at the moment
    it turned this video's bytes into pixels. So this test attests the decode
    first, exactly as opening the filmstrip would.
    """
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    manifest = _manifest(tmp_path, ["q101", "q102"], monkeypatch)
    DECODE_LEDGER.clear()
    DECODE_LEDGER.attest("L21_V001", 1326)

    body = client.post(
        "/api/aic/export",
        json={
            "queries": [
                _export_query(
                    "q101",
                    [{"video_id": "L21_V001", "frame_id": 1326, "picked_frame": True}],
                ),
                # Not picked: a keyframe id from the engine, same as any other row.
                _export_query("q102", [{"video_id": "L21_V001", "frame_id": 1025}]),
            ],
            "submission_frame_policy": "VALIDATED_INTERMEDIATE_KIS_QA",
            "manifest_path": str(manifest),
        },
    ).json()

    ranked_csv = Path(body["ranked_csv"])
    log_path = ranked_csv.with_name(ranked_csv.stem + ".decoded_frames.json")
    assert log_path.is_file()
    logged = json.loads(log_path.read_text(encoding="utf-8"))
    assert logged["decoded_frames"] == [["L21_V001", 1326]]
    # Signed, so the file that decides a safety gate is not one anyone can author.
    assert logged["signature"]["alg"] == "HMAC-SHA256"
    assert provenance.load_signed_log(logged) == {("L21_V001", 1326)}

    manifest_json = json.loads((Path(body["out_dir"]) / "export_manifest.json").read_text())
    assert manifest_json["decoded_frames_count"] == 1
    assert manifest_json["decoded_frames_log"] == log_path.name
    assert manifest_json["decoded_frames_refused"] == []
    DECODE_LEDGER.clear()


def test_export_writes_an_empty_decoded_frames_log_when_nothing_was_picked(
    client, tmp_path, monkeypatch
) -> None:
    """The sidecar always exists — its absence must never be mistaken for 'nothing decoded'."""
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    manifest = _manifest(tmp_path, ["q101"], monkeypatch)

    body = client.post(
        "/api/aic/export",
        json={
            "queries": [_export_query("q101", [{"video_id": "L21_V001", "frame_id": 1000}])],
            "manifest_path": str(manifest),
        },
    ).json()

    ranked_csv = Path(body["ranked_csv"])
    log_path = ranked_csv.with_name(ranked_csv.stem + ".decoded_frames.json")
    assert log_path.is_file()
    assert json.loads(log_path.read_text(encoding="utf-8"))["decoded_frames"] == []


def test_export_refuses_provenance_for_a_frame_the_server_never_decoded(
    client, tmp_path, monkeypatch
) -> None:
    """F-PROV-002: a forged request cannot mint provenance.

    ``picked_frame`` arrives from a client. Before this, that was the whole
    mechanism — anything that could POST could name any in-span integer and have
    it written into the decoded-frames log as though a human had looked at it.
    Now the ledger has to agree, and here it does not.
    """
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    manifest = _manifest(tmp_path, ["q101"], monkeypatch)
    DECODE_LEDGER.clear()  # nothing was ever decoded by this process

    body = client.post(
        "/api/aic/export",
        json={
            "queries": [
                _export_query(
                    "q101",
                    [{"video_id": "L21_V001", "frame_id": 1326, "picked_frame": True}],
                )
            ],
            "manifest_path": str(manifest),
        },
    ).json()

    ranked_csv = Path(body["ranked_csv"])
    log_path = ranked_csv.with_name(ranked_csv.stem + ".decoded_frames.json")
    assert json.loads(log_path.read_text(encoding="utf-8"))["decoded_frames"] == []
    assert body["decoded_frames_refused"] == [["L21_V001", 1326]]
    # And the pack it produced is not submittable: 1326 is not a keyframe and
    # has no attestation, so it is synthetic as far as the gate is concerned.
    assert body["provenance_valid"] is False
    assert body["upload_ready"] is False
    assert body["validator_valid"] is True, "the format gate still passes — that was the problem"


def test_picking_one_trake_event_does_not_bless_the_rest_of_the_tuple(
    client, tmp_path, monkeypatch
) -> None:
    """F-PROV-002, the mixed-tuple case that made the old design unsound.

    An operator opens the filmstrip for moment 2 of a 4-moment tuple and picks a
    real decoded frame. The other three are untouched engine keyframes. The old
    code set one boolean for the row and wrote **all four** frames into the
    provenance log — three of them blessed by a decode that never happened.
    """
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    path = tmp_path / "trake_manifest.jsonl"
    path.write_text(
        json.dumps({"query_id": "q101", "type": "trake", "n_events": 4}), encoding="utf-8"
    )
    monkeypatch.setattr(aic_routes, "REPO_ROOT", tmp_path.resolve())
    _make_official(monkeypatch, path, 1)

    DECODE_LEDGER.clear()
    DECODE_LEDGER.attest("L21_V001", 1326)  # only moment 2 was ever decoded

    body = client.post(
        "/api/aic/export",
        json={
            "queries": [
                _export_query(
                    "q101",
                    [
                        {
                            "video_id": "L21_V001",
                            "frame_id": 1000,
                            "frame_ids": [1000, 1326, 1050, 1075],
                            "picked_frame": True,
                            "picked_frame_ids": [1326],
                        }
                    ],
                    query_type="trake",
                )
            ],
            "manifest_path": str(path),
        },
    ).json()

    ranked_csv = Path(body["ranked_csv"])
    logged = json.loads(
        ranked_csv.with_name(ranked_csv.stem + ".decoded_frames.json").read_text(encoding="utf-8")
    )
    # The current R3 contract keeps TRAKE mapped-only, even with a real decode.
    assert logged["decoded_frames"] == []
    assert body["provenance_valid"] is False
    assert body["upload_ready"] is False
    assert body["provenance_counts"] == {"mapped": 3, "decoded": 0, "synthetic": 1}
    DECODE_LEDGER.clear()


def test_a_mixed_trake_tuple_with_an_untouched_synthetic_event_is_not_ready(
    client, tmp_path, monkeypatch
) -> None:
    """One operator-decoded moment does not carry a synthetic one along with it."""
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    path = tmp_path / "trake_manifest.jsonl"
    path.write_text(
        json.dumps({"query_id": "q101", "type": "trake", "n_events": 2}), encoding="utf-8"
    )
    monkeypatch.setattr(aic_routes, "REPO_ROOT", tmp_path.resolve())
    _make_official(monkeypatch, path, 1)

    DECODE_LEDGER.clear()
    DECODE_LEDGER.attest("L21_V001", 1326)

    body = client.post(
        "/api/aic/export",
        json={
            "queries": [
                _export_query(
                    "q101",
                    [
                        {
                            "video_id": "L21_V001",
                            "frame_id": 1326,
                            # 1327: in-span, not a keyframe, never decoded — the
                            # shape --density produces.
                            "frame_ids": [1326, 1327],
                            "picked_frame_ids": [1326],
                        }
                    ],
                    query_type="trake",
                )
            ],
            "manifest_path": str(path),
        },
    ).json()

    assert body["provenance_valid"] is False
    assert body["upload_ready"] is False
    assert any("1327" in e["message"] for e in body["provenance_errors"])
    DECODE_LEDGER.clear()


def test_a_multi_frame_row_may_not_claim_provenance_without_naming_frames(
    client, tmp_path, monkeypatch
) -> None:
    """The ambiguity is refused rather than resolved generously.

    ``picked_frame=true`` on a four-frame row does not say which moment was
    looked at. The old code answered "all of them". There is no safe default, so
    the request is rejected at the edge.
    """
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    manifest = _manifest(tmp_path, ["q101"], monkeypatch)

    response = client.post(
        "/api/aic/export",
        json={
            "queries": [
                _export_query(
                    "q101",
                    [
                        {
                            "video_id": "L21_V001",
                            "frame_id": 1000,
                            "frame_ids": [1000, 1025, 1050, 1075],
                            "picked_frame": True,
                        }
                    ],
                    query_type="trake",
                )
            ],
            "manifest_path": str(manifest),
        },
    )

    assert response.status_code == 422
    assert "picked_frame_ids" in response.text


def test_a_pick_naming_a_frame_that_is_not_in_the_row_is_refused(
    client, tmp_path, monkeypatch
) -> None:
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    manifest = _manifest(tmp_path, ["q101"], monkeypatch)

    response = client.post(
        "/api/aic/export",
        json={
            "queries": [
                _export_query(
                    "q101",
                    [
                        {
                            "video_id": "L21_V001",
                            "frame_id": 1000,
                            "picked_frame_ids": [9999],
                        }
                    ],
                )
            ],
            "manifest_path": str(manifest),
        },
    )

    assert response.status_code == 422
    assert "not frames of this row" in response.text


def test_export_refuses_upload_ready_on_a_synthetic_frame(client, tmp_path, monkeypatch) -> None:
    """F-PROV-001 on the API path: the ranked validator never asked this question.

    ``/export`` did run ``validate_aic_ranked_csv``, but with no ``corpus_dir``,
    no ``mapped_only`` and no decoded log — so ``ranked_valid`` proved the rows
    were *well-formed*, not that the frames exist. A complete, format-valid,
    officially-measured pack of interpolated ids came back upload_ready.
    """
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    manifest = _manifest(tmp_path, ["q101"], monkeypatch)
    DECODE_LEDGER.clear()

    body = client.post(
        "/api/aic/export",
        json={
            # 1012: strictly between keyframes 1000 and 1025 of the same video —
            # what backend/aic/densify.py produces.
            "queries": [_export_query("q101", [{"video_id": "L21_V001", "frame_id": 1012}])],
            "manifest_path": str(manifest),
        },
    ).json()

    assert body["validator_valid"] is True
    assert body["ranked_valid"] is True
    assert body["coverage_ok"] is True
    assert body["manifest_is_official"] is True
    assert body["provenance_valid"] is False
    assert body["upload_ready"] is False
    assert body["provenance_counts"]["synthetic"] == 1
    assert Path(body["zip_path"]).name == "submission_NOT_READY_DO_NOT_UPLOAD.zip"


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
            # Not a coverage test. `require_complete` without a manifest is a
            # contradiction the route refuses (R3-01), and an export that is not
            # measured against the official manifest has to say so since R4-01.
            # Leaving either off would make these assertions pass on the wrong 422.
            "require_complete": False,
            "debug_export": True,
        },
    ).json()

    with zipfile.ZipFile(body["zip_path"]) as archive:
        rows = archive.read("submission/query-101-kis.csv").decode("utf-8").splitlines()
    assert [int(r.split(",")[1]) for r in rows] == reordered


def test_export_rejects_a_2026_query_id_without_btc_query_files(
    client, tmp_path, monkeypatch
) -> None:
    """SoiMat_24Cau_Dem_21_8_2026.md §0: a phase-prefixed 2026 id
    (``query-p1-5-kis``) has no digits-only official number, so the guessed
    ``query-<N>-<type>.csv`` name 422s before a byte is written. This is the
    bug §0 Lối B patches around with ``AIC_BTC_QUERY_FILES`` — this test pins
    the bug still existing when that variable is unset."""
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    monkeypatch.setattr(aic_routes, "BTC_QUERY_FILES_DIR", "")

    response = client.post(
        "/api/aic/export",
        json={
            "queries": [
                _export_query("query-p1-5-kis", [{"video_id": "L21_V001", "frame_id": 1000}])
            ],
            "manifest_path": "",
            "require_complete": False,
            "debug_export": True,
        },
    )

    assert response.status_code == 422
    assert "query-p1-5-kis" in response.json()["detail"]


def test_export_uses_btc_shipped_filenames_when_configured(client, tmp_path, monkeypatch) -> None:
    """§0 Lối B: AIC_BTC_QUERY_FILES makes the packer write BTC's own filename
    (``query-p1-5-kis.csv``) instead of a guess, and makes the validator judge
    the pack against that same shipped set instead of the guessed pattern."""
    import zipfile

    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    query_files = tmp_path / "btc_pkg"
    query_files.mkdir()
    (query_files / "query-p1-5-kis.txt").write_text("mô tả câu hỏi", encoding="utf-8")
    monkeypatch.setattr(aic_routes, "BTC_QUERY_FILES_DIR", str(query_files))
    manifest = _manifest(tmp_path, ["query-p1-5-kis"], monkeypatch)

    response = client.post(
        "/api/aic/export",
        json={
            "queries": [
                _export_query("query-p1-5-kis", [{"video_id": "L21_V001", "frame_id": 1000}])
            ],
            "manifest_path": str(manifest),
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["validator_valid"] is True
    assert body["upload_ready"] is True
    with zipfile.ZipFile(body["zip_path"]) as archive:
        assert archive.namelist() == ["submission/query-p1-5-kis.csv"]


def test_export_rejects_a_manifest_outside_the_repository(client, tmp_path, monkeypatch) -> None:
    """manifest_path is client-supplied; it must not be an arbitrary file read."""
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    # Keep the containment assertion hermetic even when the caller deliberately
    # places pytest's basetemp under the checkout (as the Windows contest gate
    # does to avoid unrelated system-TEMP permission/encoding failures).
    repo = tmp_path / "repo"
    repo.mkdir()
    monkeypatch.setattr(aic_routes, "REPO_ROOT", repo)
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
            # Not a coverage test. `require_complete` without a manifest is a
            # contradiction the route refuses (R3-01), and an export that is not
            # measured against the official manifest has to say so since R4-01.
            # Leaving either off would make these assertions pass on the wrong 422.
            "require_complete": False,
            "debug_export": True,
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
                    # A filled answer on purpose: with a blank one the request
                    # is rejected by the empty-Q&A rule and never reaches the
                    # identity check this test is named after.
                    [{"video_id": "L21_V001", "frame_id": 1000, "answer_text": "hai người"}],
                    query_type="qa",
                    snapshot_id=snapshot_id(query_id="q101", query_type="kis"),
                )
            ],
            "manifest_path": "",
            # Not a coverage test. `require_complete` without a manifest is a
            # contradiction the route refuses (R3-01), and an export that is not
            # measured against the official manifest has to say so since R4-01.
            # Leaving either off would make these assertions pass on the wrong 422.
            "require_complete": False,
            "debug_export": True,
        },
    )
    assert response.status_code == 422
    # Asserting on the reason, not just the code: with a bare `== 422` this test
    # kept passing when the request started being rejected for having no
    # manifest, which proves nothing about the snapshot binding.
    assert "snapshot_id" in response.json()["detail"]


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
            # Not a coverage test. `require_complete` without a manifest is a
            # contradiction the route refuses (R3-01), and an export that is not
            # measured against the official manifest has to say so since R4-01.
            # Leaving either off would make these assertions pass on the wrong 422.
            "require_complete": False,
            "debug_export": True,
        },
    )
    assert forged.status_code == 422


def test_export_refuses_a_type_that_contradicts_the_manifest(client, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    path = tmp_path / "manifest.jsonl"
    path.write_text(json.dumps({"query_id": "q101", "type": "qa"}) + "\n", encoding="utf-8")
    monkeypatch.setattr(aic_routes, "REPO_ROOT", tmp_path.resolve())
    _make_official(monkeypatch, path, 1)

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
    _make_official(monkeypatch, path, 1)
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


# --------------------------------------------------------------------------- #
# R3-01 — the coverage gate cannot be switched off by emptying the manifest box
# --------------------------------------------------------------------------- #


def test_coverage_gate_refuses_to_run_without_a_manifest(client, tmp_path, monkeypatch) -> None:
    """The UI ships `require complete coverage` ticked and the manifest path in a
    free-text box. Clearing the box used to leave the tick in place while the
    gate it controls became vacuous: `missing` is empty when there is no
    manifest to be missing from, so `coverage_ok` was true for a one-query pack.
    """
    exports = tmp_path / "exports"
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", exports)

    response = client.post(
        "/api/aic/export",
        json={
            "queries": [_export_query("q101", [{"video_id": "L21_V001", "frame_id": 1000}])],
            "manifest_path": "",
            "require_complete": True,
        },
    )

    assert response.status_code == 422
    assert "needs a manifest_path" in response.json()["detail"]
    assert not exports.exists()


# --------------------------------------------------------------------------- #
# R4-01 — the manifest the pack is measured against must be *the* manifest
#
# Round 3 made `coverage_ok` mean "proven complete". Round 4 pointed out that
# it was proven complete *against whatever manifest the request carried*, and
# nothing tied that to the competition's question set. Cases B and D below are
# the reviewer's, reproduced before this was fixed:
#
#   A  1-query pack vs OFFICIAL 100-query manifest -> upload_ready=FALSE  ok
#   B  1-query pack vs DEBUG 1-query manifest      -> upload_ready=TRUE   bug
#   C  1-query pack vs EMPTY manifest              -> upload_ready=FALSE  ok
#   D  B but require_complete=FALSE                -> upload_ready=TRUE   bug
#   E  no manifest + require_complete=true         -> 422                 ok
# --------------------------------------------------------------------------- #


def test_case_b_a_debug_manifest_is_refused_instead_of_blessed(
    client, tmp_path, monkeypatch
) -> None:
    """One query, one manifest entry, everything "covered" — and refused.

    This is the whole R4-01 hole in one request: `missing` is empty because the
    manifest is tiny, so every downstream gate agreed the pack was complete.
    """
    exports = tmp_path / "exports"
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", exports)
    _manifest(tmp_path, [f"q{100 + i}" for i in range(100)], monkeypatch)
    debug = _manifest(tmp_path, ["q101"], monkeypatch, official=False, name="debug_one")

    response = client.post(
        "/api/aic/export",
        json={
            "queries": [_export_query("q101", [{"video_id": "L21_V001", "frame_id": 1000}])],
            "manifest_path": str(debug),
        },
    )

    assert response.status_code == 422
    assert "not being judged against the official manifest" in response.json()["detail"]
    # Refused before the first mkdir — no half-written pack to mistake for the
    # newest good one.
    assert not exports.exists()


def test_case_d_require_complete_false_does_not_rescue_a_debug_manifest(
    client, tmp_path, monkeypatch
) -> None:
    """Case D. `require_complete` never entered into case B, and still does not.

    The old gate only ever asked "is anything missing", which is why unticking
    the box changed nothing: nothing was missing either way.
    """
    exports = tmp_path / "exports"
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", exports)
    _manifest(tmp_path, [f"q{100 + i}" for i in range(100)], monkeypatch)
    debug = _manifest(tmp_path, ["q101"], monkeypatch, official=False, name="debug_one")

    response = client.post(
        "/api/aic/export",
        json={
            "queries": [_export_query("q101", [{"video_id": "L21_V001", "frame_id": 1000}])],
            "manifest_path": str(debug),
            "require_complete": False,
        },
    )

    assert response.status_code == 422
    assert "not being judged against the official manifest" in response.json()["detail"]
    assert not exports.exists()


def test_a_debug_manifest_still_exports_when_asked_but_never_upload_ready(
    client, tmp_path, monkeypatch
) -> None:
    """The opt-in keeps the debugging workflow, minus the false verdict.

    Both validators pass — the rows are fine, that was never the problem — and
    the pack is still not upload-ready, because it was measured with the wrong
    ruler and said so.
    """
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    _manifest(tmp_path, [f"q{100 + i}" for i in range(100)], monkeypatch)
    debug = _manifest(tmp_path, ["q101"], monkeypatch, official=False, name="debug_one")

    body = client.post(
        "/api/aic/export",
        json={
            "queries": [_export_query("q101", [{"video_id": "L21_V001", "frame_id": 1000}])],
            "manifest_path": str(debug),
            "debug_export": True,
        },
    ).json()

    assert body["validator_valid"] is True
    assert body["ranked_valid"] is True
    assert body["missing_queries"] == []
    assert body["manifest_queries"] == 1
    assert body["expected_queries"] == 100
    assert body["manifest_is_official"] is False
    assert body["coverage_ok"] is False
    assert body["upload_ready"] is False


def test_debug_export_forces_not_upload_ready_on_an_otherwise_perfect_pack(
    client, tmp_path, monkeypatch
) -> None:
    """The flag means "nobody intended this to be submitted", not "probably fine".

    Same request as the happy path, one boolean apart.
    """
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    manifest = _manifest(tmp_path, ["q101", "q102"], monkeypatch)
    pack = [
        _export_query(q, [{"video_id": "L21_V001", "frame_id": 1000 + i * 25}])
        for i, q in enumerate(["q101", "q102"])
    ]

    ready = client.post(
        "/api/aic/export",
        json={"queries": pack, "manifest_path": str(manifest)},
    ).json()
    flagged = client.post(
        "/api/aic/export",
        json={"queries": pack, "manifest_path": str(manifest), "debug_export": True},
    ).json()

    assert ready["upload_ready"] is True
    assert flagged["upload_ready"] is False
    assert flagged["debug_export"] is True
    # The bytes are identical; only the verdict differs. The flag is a statement
    # about intent, so it must not quietly change what got written.
    assert flagged["zip_sha256"] == ready["zip_sha256"]


def test_debug_export_gets_a_distinguishable_directory_and_zip_name(
    client, tmp_path, monkeypatch
) -> None:
    """R5-04: a debug pack used to be shaped exactly like a real one on disk —
    same ``ui_export_<stamp>`` directory, same ``submission.zip`` — with only
    ``export_manifest.json`` saying otherwise, a file that does not travel with
    a zip copied out of ``runs/``. The directory and the zip name must say it
    too, and a real (non-debug) export must be unaffected.
    """
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    debug_manifest = _manifest(tmp_path, ["q101"], monkeypatch, official=False, name="debug_one")

    debug_body = client.post(
        "/api/aic/export",
        json={
            "queries": [_export_query("q101", [{"video_id": "L21_V001", "frame_id": 1000}])],
            "manifest_path": str(debug_manifest),
            "require_complete": False,
            "debug_export": True,
        },
    ).json()

    debug_out = Path(debug_body["out_dir"])
    assert debug_out.name.startswith("ui_export_DEBUG_")
    assert Path(debug_body["zip_path"]).name == "submission_DEBUG_DO_NOT_UPLOAD.zip"
    assert (debug_out / "DO_NOT_UPLOAD.txt").exists()

    real_manifest = _manifest(tmp_path, ["q201", "q202"], monkeypatch, name="real")
    real_body = client.post(
        "/api/aic/export",
        json={
            "queries": [
                _export_query(q, [{"video_id": "L21_V001", "frame_id": 1000 + i * 25}])
                for i, q in enumerate(["q201", "q202"])
            ],
            "manifest_path": str(real_manifest),
        },
    ).json()

    real_out = Path(real_body["out_dir"])
    assert real_out.name.startswith("ui_export_")
    assert not real_out.name.startswith("ui_export_DEBUG_")
    assert Path(real_body["zip_path"]).name == "submission.zip"
    assert not (real_out / "DO_NOT_UPLOAD.txt").exists()


def test_an_incomplete_pack_is_not_called_submission_zip_even_without_debug(
    client, tmp_path, monkeypatch
) -> None:
    """R6-01..R6-05: the missing half of the test above.

    ``debug_export`` was the *only* thing that changed the filename, but it is
    one of five inputs to ``upload_ready``. This pack sets no flag at all: it is
    judged against the real official manifest and simply answers 2 of its 3
    queries. Before the fix it came out as ``submission.zip`` with no sentinel —
    indistinguishable on disk from a complete, valid, uploadable pack, and under
    Force_Last uploading it *replaces* a good submission.
    """
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    manifest = _manifest(tmp_path, ["q301", "q302", "q303"], monkeypatch, name="official_three")

    body = client.post(
        "/api/aic/export",
        json={
            "queries": [
                _export_query(q, [{"video_id": "L21_V001", "frame_id": 1000 + i * 25}])
                for i, q in enumerate(["q301", "q302"])  # q303 deliberately absent
            ],
            "manifest_path": str(manifest),
            "require_complete": False,  # the operator unticked the box
            # debug_export left at its default false
        },
    ).json()

    assert body["upload_ready"] is False
    assert body["debug_export"] is False
    assert body["missing_queries"] == ["q303"]

    out = Path(body["out_dir"])
    zip_name = Path(body["zip_path"]).name
    assert zip_name != "submission.zip", "an incomplete pack kept the submission name"
    assert zip_name == "submission_NOT_READY_DO_NOT_UPLOAD.zip"
    assert Path(body["zip_path"]).exists(), "the renamed zip must actually be on disk"
    assert not (out / "submission.zip").exists()
    assert not (out / "submission_PENDING_VERDICT.zip").exists(), "pending name left behind"

    sentinel = out / "DO_NOT_UPLOAD.txt"
    assert sentinel.exists(), "no sentinel beside a non-uploadable pack"
    text = sentinel.read_text(encoding="utf-8")
    assert "q303" in text, "the sentinel does not say which gate failed"


def test_a_content_swapped_official_manifest_is_refused_when_a_sha_pin_is_set(
    client, tmp_path, monkeypatch
) -> None:
    """R5-05: path and query count alone don't see *content*. An official-
    looking manifest overwritten in place with different rows but the same
    line count passes both of those checks — this is what
    ``AIC_OFFICIAL_MANIFEST_SHA256`` closes, and only when it is configured
    (the default stays path+count only, so this must not affect any test
    above that never sets it).
    """
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    manifest = _manifest(tmp_path, ["q101", "q102"], monkeypatch)
    pinned_sha = official.sha256_file(manifest)
    monkeypatch.setattr(aic_routes, "OFFICIAL_MANIFEST_SHA256_PIN", pinned_sha)

    pack = [
        _export_query(q, [{"video_id": "L21_V001", "frame_id": 1000 + i * 25}])
        for i, q in enumerate(["q101", "q102"])
    ]
    still_pinned = client.post(
        "/api/aic/export", json={"queries": pack, "manifest_path": str(manifest)}
    ).json()
    assert still_pinned["upload_ready"] is True  # unedited file matches its own pin

    # Overwrite in place: same path, same query count, different rows.
    manifest.write_text(
        "\n".join(json.dumps({"query_id": q, "type": "kis"}) for q in ["q999", "q998"]),
        encoding="utf-8",
    )
    swapped = client.post(
        "/api/aic/export",
        json={
            "queries": [_export_query("q999", [{"video_id": "L21_V001", "frame_id": 1000}])],
            "manifest_path": str(manifest),
            "require_complete": False,
            "debug_export": True,  # only to get past the 422 and inspect the verdict
        },
    ).json()
    assert swapped["manifest_queries"] == 2  # count still matches
    assert swapped["manifest_is_official"] is False  # but content doesn't


def test_a_truncated_official_manifest_is_not_the_official_manifest(
    client, tmp_path, monkeypatch
) -> None:
    """Right path, wrong contents.

    Path identity alone would bless whatever happens to sit at that filename, so
    the count is checked independently: `head -1 manifest.jsonl > manifest.jsonl`
    is exactly how case B happens by accident rather than on purpose.
    """
    exports = tmp_path / "exports"
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", exports)
    manifest = _manifest(tmp_path, ["q101"], monkeypatch)
    monkeypatch.setattr(aic_routes, "EXPECTED_QUERY_COUNT", 100)

    response = client.post(
        "/api/aic/export",
        json={
            "queries": [_export_query("q101", [{"video_id": "L21_V001", "frame_id": 1000}])],
            "manifest_path": str(manifest),
        },
    )

    assert response.status_code == 422
    assert "1 queries" in response.json()["detail"]
    assert not exports.exists()


def test_a_copy_of_the_official_manifest_under_another_name_is_not_it(
    client, tmp_path, monkeypatch
) -> None:
    """Right contents, wrong path — the other half of the identity check.

    Byte-identical to the official manifest and still refused: an export whose
    provenance is "some file that looked right" cannot be told apart later from
    one whose provenance was the real thing.
    """
    exports = tmp_path / "exports"
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", exports)
    ids = [f"q{100 + i}" for i in range(100)]
    official = _manifest(tmp_path, ids, monkeypatch)
    copy = _manifest(tmp_path, ids, monkeypatch, official=False, name="copy")
    assert copy.read_bytes() == official.read_bytes()

    response = client.post(
        "/api/aic/export",
        json={
            "queries": [
                _export_query(q, [{"video_id": "L21_V001", "frame_id": 1000}]) for q in ids
            ],
            "manifest_path": str(copy),
        },
    )

    assert response.status_code == 422
    assert not exports.exists()


def test_the_shipped_configuration_is_the_btc_manifest_at_one_hundred_queries() -> None:
    """The default nobody passes is the one that matters.

    Every other test in this section installs its own fixture manifest, so
    without this the constants could drift to anything and the suite would stay
    green.
    """
    assert aic_routes.OFFICIAL_MANIFEST.as_posix() == "data/eval/query_manifest_btc.jsonl"
    assert aic_routes.EXPECTED_QUERY_COUNT == 100

    shipped = aic_routes.REPO_ROOT / aic_routes.OFFICIAL_MANIFEST
    lines = [ln for ln in shipped.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) == 100, f"{shipped} holds {len(lines)} queries, not 100"


def test_config_endpoint_reports_the_shipped_manifest_identity(client) -> None:
    """R5-02: the one place the frontend can learn the current official-manifest
    identity, instead of carrying its own compiled-in copy (``exportGate.ts``
    used to hardcode this path — see ``types.ts: AicConfig``).
    """
    response = client.get("/api/aic/config")
    assert response.status_code == 200
    body = response.json()
    assert body["official_manifest"] == "data/eval/query_manifest_btc.jsonl"
    assert body["expected_queries"] == 100
    assert body["official_manifest_sha256_pin"] == ""


def test_config_endpoint_reflects_an_overridden_manifest(client, tmp_path, monkeypatch) -> None:
    """A competition-day override (``AIC_OFFICIAL_MANIFEST`` et al) shows up
    here — this is what a frontend fetch would actually see."""
    override = tmp_path / "other_manifest.jsonl"
    monkeypatch.setattr(aic_routes, "OFFICIAL_MANIFEST", override)
    monkeypatch.setattr(aic_routes, "EXPECTED_QUERY_COUNT", 7)
    monkeypatch.setattr(aic_routes, "OFFICIAL_MANIFEST_SHA256_PIN", "c" * 64)

    body = client.get("/api/aic/config").json()
    assert body["official_manifest"] == override.as_posix()
    assert body["expected_queries"] == 7
    assert body["official_manifest_sha256_pin"] == "c" * 64


def test_config_endpoint_does_not_touch_the_service(client, monkeypatch) -> None:
    """Async and cheap: it must answer even if ``get_service()`` would explode,
    the same reasoning as ``/health`` (R3-08 territory, not just R5-02)."""

    def _boom():
        raise AssertionError("aic_config must not call get_service()")

    monkeypatch.setattr(aic_routes, "get_service", _boom)
    assert client.get("/api/aic/config").status_code == 200


def test_the_export_artifact_records_which_ruler_produced_the_verdict(
    client, tmp_path, monkeypatch
) -> None:
    """`upload_ready` is only as good as the manifest behind it, so store it.

    The response is gone once the tab closes; the ZIP outlives it. Whoever picks
    the folder up later needs the manifest's hash and length next to the verdict.
    """
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    manifest = _manifest(tmp_path, ["q101", "q102"], monkeypatch)

    body = client.post(
        "/api/aic/export",
        json={
            "queries": [
                _export_query(q, [{"video_id": "L21_V001", "frame_id": 1000 + i * 25}])
                for i, q in enumerate(["q101", "q102"])
            ],
            "manifest_path": str(manifest),
        },
    ).json()

    recorded = json.loads(
        (Path(body["out_dir"]) / "export_manifest.json").read_text(encoding="utf-8")
    )
    assert recorded["manifest_is_official"] is True
    assert recorded["expected_queries"] == 2
    assert recorded["debug_export"] is False
    assert recorded["manifest_sha256"] == body["manifest_sha256"]
    assert len(recorded["manifest_sha256"]) == 64
    # ...and it is the hash of the file that was actually read.
    assert recorded["manifest_sha256"] == hashlib.sha256(manifest.read_bytes()).hexdigest()


def test_a_pack_with_no_manifest_is_never_upload_ready(client, tmp_path, monkeypatch) -> None:
    """`require_complete=false` is the debug escape hatch, not a submission path.

    Coverage that was never measured must not read as coverage that passed: the
    export still runs (an operator debugging one query needs it), but nothing
    about it says upload-ready.
    """
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")

    body = client.post(
        "/api/aic/export",
        json={
            "queries": [_export_query("q101", [{"video_id": "L21_V001", "frame_id": 1000}])],
            "manifest_path": "",
            "require_complete": False,
            "debug_export": True,
        },
    ).json()

    assert body["validator_valid"] is True
    assert body["ranked_valid"] is True
    assert body["coverage_ok"] is False
    assert body["upload_ready"] is False
    assert body["manifest_queries"] == 0


def test_export_refuses_a_blank_video_or_a_negative_frame(client, tmp_path, monkeypatch) -> None:
    """The row that reached an upload-ready ZIP: ``,-1``.

    Both halves are caught at the edge now. The official validator's frame test
    was ``cell.lstrip("-").isdigit()``, which reads ``-1`` as ``1``, and it never
    looked at the video field at all — see the companion test in
    tests/test_aic_official_submission.py.
    """
    exports = tmp_path / "exports"
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", exports)

    for answer in (
        {"video_id": "", "frame_id": 1000},
        {"video_id": "   ", "frame_id": 1000},
        {"video_id": "L21_V001.mp4", "frame_id": 1000},
        {"video_id": "L21_V001", "frame_id": -1},
        {"video_id": "L21_V001", "frame_id": 1, "frame_ids": [1, -2]},
    ):
        response = client.post(
            "/api/aic/export",
            json={
                "queries": [_export_query("q101", [answer])],
                "manifest_path": "",
                "require_complete": False,
                "debug_export": True,
            },
        )
        assert response.status_code == 422, answer
    assert not exports.exists()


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
    _make_official(monkeypatch, path, 1)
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


def test_a_fusion_arm_list_does_not_choose_the_trake_tower(client, monkeypatch) -> None:
    """The round profile is three arms; TRAKE runs one, and not ``arms[0]``.

    ``/search`` used to read ``request.arms[0]``, so the round's fusion profile
    silently selected whichever arm came first — arm1, the tower the TRAKE
    measurement rejected (mean Final 0.0448 against arm2's 0.0656, Plan32 §1.3).
    Every TRAKE query an operator ran through the round profile went through the
    losing tower, and nothing on the response said so.

    The default is pinned to arm3 here because this deployment has no arm2; what
    is under test is that a multi-arm list does not get to choose, not which
    name the measurement picked.
    """
    monkeypatch.setattr("backend.aic.service.DEFAULT_TRAKE_ARM", "arm3")

    body = client.post(
        "/api/aic/search",
        json={
            "query_id": "q160",
            "query_type": "trake",
            "events": ["runner on the blocks", "runner pushes off"],
            "arms": ["arm1", "arm3"],
            "top": 5,
        },
    ).json()

    assert [arm["name"] for arm in body["arms"]] == ["arm3"]
    assert any("TRAKE runs one tower" in w for w in body["warnings"]), body["warnings"]

    # A list naming exactly one arm is still an instruction — that is how the
    # diagnostic path pins a tower on purpose.
    pinned = client.post(
        "/api/aic/search",
        json={
            "query_id": "q160",
            "query_type": "trake",
            "events": ["runner on the blocks", "runner pushes off"],
            "arms": ["arm1"],
            "top": 5,
        },
    ).json()

    assert [arm["name"] for arm in pinned["arms"]] == ["arm1"]
    assert not any("TRAKE runs one tower" in w for w in pinned["warnings"])


def test_encoder_loaded_is_false_when_the_weights_never_loaded(
    tiny_corpus_dir, tiny_media_dir, monkeypatch
) -> None:
    """R6-09: the field that read ``true`` on a machine with no model weights.

    Towers load lazily, and ``service.encoder()`` caches the wrapper before
    anything resolves weights — so "is the wrapper in the cache" was true from
    first touch either way. Round 6 measured 3/3 ``encoder_loaded: true`` with
    0/3 arms able to serve. Runbook §1's go/no-go gate and the UI's "N/3 towers
    hot" both read this field.
    """

    class _LazyEncoder:
        """Same shape as the real towers: weights arrive in _ensure_loaded."""

        embed_space = "openai-clip-vit-b32"
        handles_vietnamese = True

        def __init__(self) -> None:
            self._model = None

        def encode_one(self, text):
            raise RuntimeError("no local weights for openai-clip-vit-b32")

    monkeypatch.setattr("backend.aic.service.build_encoder", lambda kind, corpus: _LazyEncoder())
    arms = (ArmSpec(name="arm1", label="stub", corpus_dir=tiny_corpus_dir, query_source="en"),)
    svc = AicSearchService(arms=arms, media_dir=tiny_media_dir)

    errors = svc.warmup()
    assert errors, "warmup should have recorded the failed load"

    arm_status = svc.status()["arms"][0]
    assert arm_status["encoder_loaded"] is False, "green light on a tower that never loaded"
    assert arm_status["load_error"], "the reason must travel with the flag"

    # And the other direction: weights present -> the flag goes true.
    svc._encoders[("auto", tiny_corpus_dir)]._model = object()
    svc.load_errors = {}
    assert svc.status()["arms"][0]["encoder_loaded"] is True


def test_standard_warmup_preloads_the_cached_ocr_runtime_once(monkeypatch) -> None:
    svc = AicSearchService(arms=())
    sentinel = object()
    loads = 0
    monkeypatch.setattr(svc, "media", lambda: object())

    def load_ocr():
        nonlocal loads
        if svc._ocr_index is None:
            loads += 1
            svc._ocr_index = sentinel
        return svc._ocr_index

    monkeypatch.setattr(svc, "ocr_index", load_ocr)

    assert svc.warmup() == {}
    assert svc.warmup() == {}
    assert loads == 1
    assert svc.status()["ocr"]["loaded"] is True
    assert svc.status()["ocr"]["load_error"] == ""


def test_standard_warmup_reports_ocr_initialization_failure(monkeypatch) -> None:
    svc = AicSearchService(arms=())
    monkeypatch.setattr(svc, "media", lambda: object())

    def fail_ocr():
        raise RuntimeError("sealed OCR index unavailable")

    monkeypatch.setattr(svc, "ocr_index", fail_ocr)
    monkeypatch.setattr(aic_routes, "get_service", lambda: svc)

    result = aic_routes.aic_warmup()

    assert result["success"] is False
    assert result["data"]["errors"] == {"ocr": "RuntimeError: sealed OCR index unavailable"}
    assert result["data"]["status"]["ocr"]["loaded"] is False
    assert result["data"]["status"]["ocr"]["load_error"] == (
        "RuntimeError: sealed OCR index unavailable"
    )


def test_trake_defaults_to_the_so400m_arm_not_whichever_arm_is_first(
    tiny_corpus_dir, tiny_media_dir, monkeypatch
) -> None:
    """TRAKE runs one arm, so which arm is the default *is* the TRAKE tower.

    It used to be ``next(iter(self.arms))`` — arm1, the English-only CLIP tower,
    chosen by nothing but dict insertion order. On the 25 real TRAKE queries that
    tower scores 0.0448 against arm2's 0.0656 with no narrow-window regression
    (Plan32 §1.3), so first-in-the-dict was silently costing the whole task type.
    """
    monkeypatch.setattr("backend.aic.service.build_encoder", lambda kind, corpus: _StubEncoder())
    arms = (
        ArmSpec(name="arm1", label="stub EN", corpus_dir=tiny_corpus_dir, query_source="en"),
        ArmSpec(name="arm2", label="stub so400m", corpus_dir=tiny_corpus_dir, query_source="en"),
        ArmSpec(name="arm3", label="stub VI", corpus_dir=tiny_corpus_dir, query_source="vi"),
    )
    svc = AicSearchService(arms=arms, media_dir=tiny_media_dir)

    outcome = svc.trake_search(events=["a runner starts", "a runner finishes"])

    assert outcome.arm == "arm2", "TRAKE fell back to insertion order instead of the measured arm"
    # An explicit request still wins over the default.
    assert svc.trake_search(events=["a", "b"], arm_name="arm1").arm == "arm1"


def test_trake_routes_en_vectors_and_original_vi_metadata(service, monkeypatch) -> None:
    captured: dict = {}

    def fake_run(events, encoder, corpus, by_video, **kwargs):
        captured["events"] = list(events)
        captured["kwargs"] = kwargs
        return []

    monkeypatch.setattr("scripts.aic_trake.run_trake_query", fake_run)
    outcome = service.trake_search(
        events_vi=["con lân xoay người", "dùi chạm kẻng đồng"],
        events_en=["a lion dancer spins", "the mallet hits a bronze gong"],
        arm_name="arm1",
        prior_weight=0.05,
        fusion="additive",
    )

    assert captured["events"] == [
        "a lion dancer spins",
        "the mallet hits a bronze gong",
    ]
    assert captured["kwargs"]["lexical_text"] == "con lân xoay người\ndùi chạm kẻng đồng"
    assert captured["kwargs"]["media"] is service.media()
    assert captured["kwargs"]["prior_weight"] == 0.05
    assert captured["kwargs"]["fusion"] == "additive"
    assert outcome.events == ["con lân xoay người", "dùi chạm kẻng đồng"]
    assert outcome.vector_lang == "en"
    assert outcome.translation_source == "typed"


def test_trake_routes_vi_vectors_for_a_vi_arm(service, monkeypatch) -> None:
    captured: dict = {}

    def fake_run(events, encoder, corpus, by_video, **kwargs):
        captured["events"] = list(events)
        return []

    monkeypatch.setattr("scripts.aic_trake.run_trake_query", fake_run)
    outcome = service.trake_search(
        events_vi=["con lân xoay người", "dùi chạm kẻng đồng"],
        events_en=["a lion dancer spins", "the mallet hits a bronze gong"],
        arm_name="arm3",
    )

    assert captured["events"] == ["con lân xoay người", "dùi chạm kẻng đồng"]
    assert outcome.vector_lang == "vi"
    assert outcome.translation_source == "original"


def test_trake_en_arm_fails_closed_without_en_events_or_translation(client) -> None:
    response = client.post(
        "/api/aic/search",
        json={
            "query_id": "q160",
            "query_type": "trake",
            "events_vi": ["con lân xoay người", "dùi chạm kẻng đồng"],
            "arms": ["arm1"],
        },
    )
    assert response.status_code == 422
    assert "provide events_en or enable NMT" in response.json()["detail"]


def test_trake_falls_back_to_the_first_arm_when_the_default_is_absent(service) -> None:
    """A deployment without arm2 must still serve TRAKE, not raise."""
    assert "arm2" not in service.arms

    assert service.trake_search(events=["a runner starts", "a runner finishes"]).arm == "arm1"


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
            # Not a coverage test. `require_complete` without a manifest is a
            # contradiction the route refuses (R3-01), and an export that is not
            # measured against the official manifest has to say so since R4-01.
            # Leaving either off would make these assertions pass on the wrong 422.
            "require_complete": False,
            "debug_export": True,
        },
    )
    assert response.status_code == 422
    assert "disagree on the event count" in str(response.json()["detail"])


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
                "require_complete": False,
                "debug_export": True,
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
            "require_complete": False,
            "debug_export": True,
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
            # Not a coverage test. `require_complete` without a manifest is a
            # contradiction the route refuses (R3-01), and an export that is not
            # measured against the official manifest has to say so since R4-01.
            # Leaving either off would make these assertions pass on the wrong 422.
            "require_complete": False,
            "debug_export": True,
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


def test_export_refuses_two_ranks_answering_with_the_same_frame(
    client, tmp_path, monkeypatch
) -> None:
    """I9. A duplicate slot spends two of a query's 100 guesses on one identity.

    Retrieval never produces this; ``aic_center_in_shot`` does, by mapping each
    row to a safer frame on its own, and the Round 1 rehearsal packed 44 of
    them. The only signal an operator had was counting WARN lines in a
    validator run that happens after the pack already exists.
    """
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    manifest = _manifest(tmp_path, ["q101"], monkeypatch)

    response = client.post(
        "/api/aic/export",
        json={
            "queries": [
                _export_query(
                    "q101",
                    [
                        {"video_id": "L21_V001", "frame_id": 1000},
                        {"video_id": "L21_V001", "frame_id": 1000},
                    ],
                )
            ],
            "manifest_path": str(manifest),
        },
    )

    assert response.status_code == 422
    detail = response.json()["detail"]
    assert "ranks 1 and 2" in detail
    assert "L21_V001:1000" in detail
    assert not (tmp_path / "exports").exists(), "a refused export left an artifact behind"


def test_export_allows_the_same_frame_under_two_different_queries(
    client, tmp_path, monkeypatch
) -> None:
    """Each query is scored on its own slots; sharing across queries is normal."""
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    manifest = _manifest(tmp_path, ["q101", "q102"], monkeypatch)

    response = client.post(
        "/api/aic/export",
        json={
            "queries": [
                _export_query(q, [{"video_id": "L21_V001", "frame_id": 1000}])
                for q in ("q101", "q102")
            ],
            "manifest_path": str(manifest),
        },
    )

    assert response.status_code == 200, response.text
    assert response.json()["upload_ready"] is True


def test_the_duplicate_slot_gate_does_not_reach_trake(client, tmp_path, monkeypatch) -> None:
    """A TRAKE answer's identity is its whole event tuple, and centring never
    touches a TRAKE row, so the collision this gate exists for cannot arise."""
    monkeypatch.setattr(aic_routes, "EXPORT_ROOT", tmp_path / "exports")
    path = tmp_path / "trake.jsonl"
    path.write_text(
        json.dumps({"query_id": "q101", "type": "trake", "n_events": 2}) + "\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(aic_routes, "REPO_ROOT", tmp_path.resolve())
    _make_official(monkeypatch, path, 1)

    response = client.post(
        "/api/aic/export",
        json={
            "queries": [
                _export_query(
                    "q101",
                    [
                        {"video_id": "L21_V001", "frame_id": 1000, "frame_ids": [1000, 1025]},
                        {"video_id": "L21_V001", "frame_id": 1000, "frame_ids": [1000, 1050]},
                    ],
                    query_type="trake",
                )
            ],
            "manifest_path": str(path),
        },
    )

    assert response.status_code == 200, response.text


# --------------------------------------------------------------------------- #
# shot diversity and centring on the operator path
# --------------------------------------------------------------------------- #


@pytest.fixture
def coarse_shot_corpus(tmp_path):
    """The same frame identities as ``tiny_corpus_dir`` under a coarser grouping.

    Not a contrivance — it is the production shape. Arm 1 searches the CLIP
    corpus and arms 2-3 the so400m reshot corpus, while diversity and centring
    are judged against ``AIC_OFFICIAL_CORPUS``: the grouping that decides
    "same shot" is not necessarily the grouping the arm that found the frame
    used. Here every row of L21_V001 is one shot, so a fused list that spends
    its first six slots inside that video is spending six slots on one vote.
    """
    rows = [
        CorpusRow(
            row=i,
            video_id="L21_V001" if i < 30 else "L21_V002",
            n=(i % 30) + 1,
            frame_idx=1000 + (i % 30) * 25,
            pts_time=float(i % 30),
            shot_id=0 if i < 30 else 1,
        )
        for i in range(60)
    ]
    out = tmp_path / "coarse"
    save_corpus(Corpus(features=np.zeros((len(rows), 2), dtype=np.float32), rows=rows), out)
    return str(out)


def test_the_ui_search_spends_its_top_slots_on_distinct_shots(
    client, coarse_shot_corpus, monkeypatch
) -> None:
    """RRF's slice drops the one-frame-per-shot rule each arm paid for.

    Each arm's own 100 slots are already one-frame-per-shot, but RRF merges on
    ``(video_id, frame_id)`` and slices — and that slice carries no such
    guarantee. Measured on ``runs/r1_final_rehearsal``: arm2 and arm3 each spend
    100 distinct shots on 100 slots with 0 wasted, while their fusion wastes a
    median of 4 and puts up to 51 of 100 slots on one video. The CLI buys the
    rule back with ``aic_fuse --diversify``; the UI was the only path that never
    did.
    """
    monkeypatch.setenv("AIC_OFFICIAL_CORPUS", coarse_shot_corpus)

    body = client.post(
        "/api/aic/search",
        json={"query_vi": "nguoi dan", "query_en": "anchor", "top": 40},
    ).json()

    assert [row["video_id"] for row in body["results"][:2]] == ["L21_V001", "L21_V002"]
    # A permutation, never a filter: nothing is dropped for being a duplicate.
    assert len(body["results"]) == 40
    assert len({(row["video_id"], row["frame_id"]) for row in body["results"]}) == 40


def test_the_off_switch_gives_back_the_raw_rrf_order(
    client, coarse_shot_corpus, monkeypatch
) -> None:
    """``AIC_DIVERSIFY=0`` is the "run last week's bytes" escape hatch."""
    monkeypatch.setenv("AIC_OFFICIAL_CORPUS", coarse_shot_corpus)
    monkeypatch.setenv("AIC_DIVERSIFY", "0")

    body = client.post(
        "/api/aic/search",
        json={"query_vi": "nguoi dan", "query_en": "anchor", "top": 40},
    ).json()

    assert [row["video_id"] for row in body["results"][:2]] == ["L21_V001", "L21_V001"]


def test_a_corpus_that_cannot_be_read_warns_instead_of_failing_the_search(
    client, tmp_path, monkeypatch
) -> None:
    """A submission night must not lose its search path to a missing rows file."""
    monkeypatch.setenv("AIC_OFFICIAL_CORPUS", str(tmp_path / "not-a-corpus"))

    body = client.post(
        "/api/aic/search",
        json={"query_vi": "nguoi dan", "query_en": "anchor", "top": 5},
    ).json()

    assert len(body["results"]) == 5
    assert any("shot diversity unavailable" in w for w in body["warnings"]), body["warnings"]
    assert any("centring suggestions unavailable" in w for w in body["warnings"]), body["warnings"]


def test_centring_is_suggested_inside_the_band_and_nowhere_else(
    client, tiny_corpus_dir, monkeypatch
) -> None:
    """The proposal travels with the ranking, and only for the ranks worth it.

    ``--max-rank 5`` is the 20/8 measurement: of 163 rows the CLI's rewrite mode
    moved, 1 was at rank 1 and 13 were in the top 10, while all 19 duplicate-slot
    collisions it caused had to be resolved by hand.
    """
    monkeypatch.setenv("AIC_OFFICIAL_CORPUS", tiny_corpus_dir)

    body = client.post(
        "/api/aic/search",
        json={"query_vi": "nguoi dan", "query_en": "anchor", "top": 20},
    ).json()

    band = [row for row in body["results"][:5] if row["center_suggested_frame_id"] is not None]
    assert band, "no slot inside the band was offered a centre"
    assert all(row["center_suggested_frame_id"] is None for row in body["results"][5:])
    # A suggestion is a real keyframe of the same video, never a bare number.
    for row in band:
        assert row["center_suggested_n"] is not None
        assert row["center_suggested_frame_id"] != row["frame_id"]


def test_a_suggestion_is_never_the_exported_frame_on_its_own(
    client, tiny_corpus_dir, monkeypatch
) -> None:
    """Advisory means advisory: ``frame_id`` still carries what the engine said."""
    monkeypatch.setenv("AIC_OFFICIAL_CORPUS", tiny_corpus_dir)
    monkeypatch.setenv("AIC_DIVERSIFY", "0")
    payload = {"query_vi": "nguoi dan", "query_en": "anchor", "top": 5}

    suggested = client.post("/api/aic/search", json=payload).json()["results"]
    monkeypatch.setenv("AIC_CENTER_MAX_RANK", "0")
    plain = client.post("/api/aic/search", json=payload).json()["results"]

    assert any(row["center_suggested_frame_id"] is not None for row in suggested)
    # Same ranking, same frames — the suggestion sits beside the answer, not in
    # it. Only `approvedFrameId`, written by a human click, can change what is
    # exported.
    assert [row["frame_id"] for row in suggested] == [row["frame_id"] for row in plain]


def test_turning_centring_off_leaves_no_suggestion_behind(
    client, tiny_corpus_dir, monkeypatch
) -> None:
    monkeypatch.setenv("AIC_OFFICIAL_CORPUS", tiny_corpus_dir)
    monkeypatch.setenv("AIC_CENTER_MAX_RANK", "0")

    body = client.post(
        "/api/aic/search",
        json={"query_vi": "nguoi dan", "query_en": "anchor", "top": 5},
    ).json()

    assert all(row["center_suggested_frame_id"] is None for row in body["results"])


def test_the_published_profile_names_the_configuration_that_ran(client, monkeypatch) -> None:
    """Two flags that change every ranking's bytes must be readable, not implied."""
    monkeypatch.setenv("AIC_DIVERSIFY", "0")
    monkeypatch.setenv("AIC_CENTER_MAX_RANK", "9")

    profile = client.get("/api/aic/config").json()["retrieval_profile"]

    assert profile["diversify"] is False
    assert profile["center_max_rank"] == 9


def test_a_typo_in_the_centring_depth_falls_back_instead_of_breaking_search(monkeypatch) -> None:
    """Read on every search, so an unparseable value must not be able to 500."""
    monkeypatch.setenv("AIC_CENTER_MAX_RANK", "five")
    assert aic_routes.center_max_rank() == aic_routes.DEFAULT_CENTER_MAX_RANK

    monkeypatch.setenv("AIC_CENTER_MAX_RANK", "-3")
    assert aic_routes.center_max_rank() == 0
