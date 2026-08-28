"""Request-local exact embedding reuse: scope, key identity and accounting.

The optimization is allowed to remove exactly one thing -- a second forward pass
through the same tower over the same text inside the same route request. These
tests pin that boundary from both sides: what must be reused, and everything
that must stay untouched (logical call counts, provenance, query identity,
retrieval output, and the Search-V2-off path).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

from backend.aic.corpus import Corpus, CorpusRow, save_corpus
from backend.aic.request_embeddings import CACHE_SCOPE, RequestEmbeddingCache, encoder_identity
from backend.aic.service import (
    AicSearchService,
    ArmSpec,
    encode_chunked_query,
    run_query,
)
from backend.api import aic_routes

PHASE1C_FIXTURE = Path(__file__).parent / "fixtures" / "aic_search_v2_phase1c_intents_v1.jsonl"


def _current_year_rows() -> dict[str, dict]:
    rows = [json.loads(line) for line in PHASE1C_FIXTURE.read_text(encoding="utf-8").splitlines()]
    return {row["query_id"]: row for row in rows if row.get("fixture_class") == "current_year_plan"}


class _RecordingEncoder:
    """Deterministic tower that records every exact text it actually encodes."""

    handles_vietnamese = True
    max_content_tokens = 8

    def __init__(
        self,
        *,
        embed_space: str = "openai-clip-vit-b32",
        model_name: str = "stub/clip",
        pretrained: str = "stub-tag",
    ) -> None:
        self.embed_space = embed_space
        self.model_name = model_name
        self.pretrained = pretrained
        self.device = "cpu"
        self.encoded: list[str] = []

    def encode_one(self, text: str) -> np.ndarray:
        self.encoded.append(text)
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        vector = np.array([digest[0] + 1, digest[1] + 1], dtype=np.float32)
        return vector / float(np.linalg.norm(vector))

    def encode(self, texts: list[str]) -> np.ndarray:
        return np.stack([self.encode_one(text) for text in texts])

    def count_tokens(self, text: str) -> int:
        return len(text.split())


class _PassthroughCache(RequestEmbeddingCache):
    """A cache that never reuses -- the control arm for equivalence tests."""

    def encode_chunked_query(self, encoder, vector_text, *, mode, encode):
        self.misses += 1
        self.misses_by_space[str(getattr(encoder, "embed_space", ""))] += 1
        return encode(encoder, vector_text, mode=mode)


# --------------------------------------------------------------------------- #
# key identity
# --------------------------------------------------------------------------- #
def test_identical_input_in_one_request_is_encoded_once() -> None:
    cache = RequestEmbeddingCache()
    encoder = _RecordingEncoder()

    first = cache.encode_chunked_query(
        encoder, "a news anchor", mode="off", encode=encode_chunked_query
    )
    second = cache.encode_chunked_query(
        encoder, "a news anchor", mode="off", encode=encode_chunked_query
    )

    assert encoder.encoded == ["a news anchor"]
    assert cache.hits == 1
    assert cache.misses == 1
    np.testing.assert_array_equal(first, second)


def test_one_character_difference_is_a_cache_miss() -> None:
    cache = RequestEmbeddingCache()
    encoder = _RecordingEncoder()

    cache.encode_chunked_query(encoder, "a news anchor", mode="off", encode=encode_chunked_query)
    cache.encode_chunked_query(encoder, "a news anchoR", mode="off", encode=encode_chunked_query)
    cache.encode_chunked_query(encoder, "a news anchor ", mode="off", encode=encode_chunked_query)

    assert encoder.encoded == ["a news anchor", "a news anchoR", "a news anchor "]
    assert cache.hits == 0
    assert cache.misses == 3


def test_chunking_mode_difference_is_a_cache_miss() -> None:
    cache = RequestEmbeddingCache()
    encoder = _RecordingEncoder()
    text = "one two three four five six seven eight nine ten eleven twelve"

    off = cache.encode_chunked_query(encoder, text, mode="off", encode=encode_chunked_query)
    mean = cache.encode_chunked_query(encoder, text, mode="mean", encode=encode_chunked_query)
    biggest = cache.encode_chunked_query(encoder, text, mode="max", encode=encode_chunked_query)

    assert cache.hits == 0
    assert cache.misses == 3
    # The chunk boundaries differ, so these are genuinely different model inputs.
    assert isinstance(off, np.ndarray)
    assert isinstance(mean, np.ndarray)
    assert isinstance(biggest, list) and len(biggest) > 1
    assert len(encoder.encoded) > 3


def test_a_different_tower_or_embedding_space_is_a_cache_miss() -> None:
    cache = RequestEmbeddingCache()
    clip = _RecordingEncoder(embed_space="openai-clip-vit-b32", model_name="stub/clip")
    siglip = _RecordingEncoder(
        embed_space="siglip2-so400m-patch16-384", model_name="google/siglip2-so400m-patch16-384"
    )

    cache.encode_chunked_query(clip, "a news anchor", mode="off", encode=encode_chunked_query)
    cache.encode_chunked_query(siglip, "a news anchor", mode="off", encode=encode_chunked_query)

    assert clip.encoded == ["a news anchor"]
    assert siglip.encoded == ["a news anchor"]
    assert cache.hits == 0
    assert cache.misses == 2
    assert encoder_identity(clip) != encoder_identity(siglip)


def test_two_instances_of_the_same_tower_class_are_separate_keys() -> None:
    cache = RequestEmbeddingCache()
    first = _RecordingEncoder()
    second = _RecordingEncoder()

    cache.encode_chunked_query(first, "anchor", mode="off", encode=encode_chunked_query)
    cache.encode_chunked_query(second, "anchor", mode="off", encode=encode_chunked_query)

    assert first.encoded == second.encoded == ["anchor"]
    assert cache.misses == 2
    assert cache.hits == 0


def test_cache_key_carries_the_exact_text_not_a_digest() -> None:
    encoder = _RecordingEncoder()
    key = RequestEmbeddingCache.key(encoder, "a news anchor", mode="off")

    assert key[0] == id(encoder)
    assert key[1] == encoder_identity(encoder)
    assert key[2] == "off"
    assert key[3] == "a news anchor"
    assert (
        RequestEmbeddingCache.text_sha256("a news anchor")
        == hashlib.sha256(b"a news anchor").hexdigest()
    )


# --------------------------------------------------------------------------- #
# scope, immutability and failure semantics
# --------------------------------------------------------------------------- #
def test_scope_is_one_request_and_a_new_cache_starts_empty() -> None:
    assert CACHE_SCOPE == "ONE_ROUTE_REQUEST_ONLY"
    encoder = _RecordingEncoder()

    first = RequestEmbeddingCache()
    first.encode_chunked_query(encoder, "anchor", mode="off", encode=encode_chunked_query)
    assert first.entry_count == 1

    second = RequestEmbeddingCache()
    assert second.entry_count == 0
    second.encode_chunked_query(encoder, "anchor", mode="off", encode=encode_chunked_query)

    # The second request paid its own forward pass: nothing crossed the boundary.
    assert encoder.encoded == ["anchor", "anchor"]
    assert second.hits == 0
    assert second.misses == 1


def test_a_failed_encode_never_populates_the_cache() -> None:
    cache = RequestEmbeddingCache()
    encoder = _RecordingEncoder()
    attempts = 0

    def failing(_encoder, _text, *, mode):
        nonlocal attempts
        attempts += 1
        raise RuntimeError("deterministic encode failure")

    for _ in range(3):
        with pytest.raises(RuntimeError, match="deterministic encode failure"):
            cache.encode_chunked_query(encoder, "anchor", mode="off", encode=failing)

    assert attempts == 3
    assert cache.entry_count == 0
    assert cache.hits == 0
    assert cache.misses == 0

    # A later successful encode is stored normally.
    cache.encode_chunked_query(encoder, "anchor", mode="off", encode=encode_chunked_query)
    assert cache.entry_count == 1


def test_a_reused_vector_is_an_independent_writable_copy() -> None:
    cache = RequestEmbeddingCache()
    encoder = _RecordingEncoder()

    first = cache.encode_chunked_query(encoder, "anchor", mode="off", encode=encode_chunked_query)
    second = cache.encode_chunked_query(encoder, "anchor", mode="off", encode=encode_chunked_query)

    assert second.flags.writeable
    assert second is not first
    second[0] = 99.0
    third = cache.encode_chunked_query(encoder, "anchor", mode="off", encode=encode_chunked_query)
    np.testing.assert_array_equal(third, first)


def test_chunked_max_mode_reuses_every_chunk_vector() -> None:
    cache = RequestEmbeddingCache()
    encoder = _RecordingEncoder()
    text = "one two three four five six seven eight nine ten eleven twelve"

    first = cache.encode_chunked_query(encoder, text, mode="max", encode=encode_chunked_query)
    encoded_after_first = list(encoder.encoded)
    second = cache.encode_chunked_query(encoder, text, mode="max", encode=encode_chunked_query)

    assert encoder.encoded == encoded_after_first
    assert isinstance(second, list)
    assert len(second) == len(first)
    for produced, reused in zip(first, second):
        np.testing.assert_array_equal(produced, reused)
        assert reused.flags.writeable


def test_diagnostics_separate_physical_forwards_from_logical_work() -> None:
    cache = RequestEmbeddingCache()
    encoder = _RecordingEncoder()

    for _ in range(3):
        cache.encode_chunked_query(encoder, "anchor", mode="off", encode=encode_chunked_query)

    diagnostics = cache.diagnostics()
    assert diagnostics["cache_scope"] == "ONE_ROUTE_REQUEST_ONLY"
    assert diagnostics["request_local_embedding_cache_hit_count"] == 2
    assert diagnostics["request_local_embedding_cache_miss_count"] == 1
    assert diagnostics["physical_encoder_forward_count"] == 1
    assert diagnostics["hits_by_embed_space"] == {"openai-clip-vit-b32": 2}


# --------------------------------------------------------------------------- #
# retrieval equivalence
# --------------------------------------------------------------------------- #
@pytest.fixture
def tiny_corpus_dir(tmp_path):
    rows = [
        CorpusRow(
            row=index,
            video_id="L21_V001" if index < 30 else "L21_V002",
            n=(index % 30) + 1,
            frame_idx=1000 + (index % 30) * 25,
            pts_time=float(index % 30),
            shot_id=(index % 30) // 3,
        )
        for index in range(60)
    ]
    features = np.zeros((len(rows), 2), dtype=np.float32)
    features[:, 0] = np.linspace(1.0, 0.5, len(rows))
    features[:, 1] = np.linspace(0.5, 1.0, len(rows))
    out = tmp_path / "corpus"
    save_corpus(Corpus(features=features, rows=rows), out)
    return str(out)


@pytest.fixture
def tiny_media_dir(tmp_path):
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


def test_reused_vector_retrieval_matches_a_freshly_encoded_one(
    tiny_corpus_dir, tiny_media_dir
) -> None:
    from backend.aic.corpus import load_corpus
    from backend.aic.densify import NeighborSpans
    from backend.aic.media_info import MediaInfoStore

    corpus = load_corpus(tiny_corpus_dir)
    spans = NeighborSpans.from_corpus(corpus)
    media = MediaInfoStore.load(tiny_media_dir)
    encoder = _RecordingEncoder()
    text = "a news anchor at a desk"

    baseline = run_query("q", text, encoder, corpus, media, spans, lexical_text=text)
    cache = RequestEmbeddingCache()
    seeded = run_query(
        "q", text, encoder, corpus, media, spans, lexical_text=text, embedding_cache=cache
    )
    reused = run_query(
        "q", text, encoder, corpus, media, spans, lexical_text=text, embedding_cache=cache
    )

    assert cache.hits == 1
    assert cache.misses == 1
    assert encoder.encoded == [text, text]  # baseline + the cache's one miss
    for produced, replayed in ((baseline, seeded), (baseline, reused)):
        assert [(slot.video_id, slot.frame_id) for slot in produced] == [
            (slot.video_id, slot.frame_id) for slot in replayed
        ]
        assert [slot.score for slot in produced] == [slot.score for slot in replayed]
        assert [slot.anchor_row for slot in produced] == [slot.anchor_row for slot in replayed]


# --------------------------------------------------------------------------- #
# service wiring: logical work and the OFF path
# --------------------------------------------------------------------------- #
#: The frozen per-clue English binding for the single clue of query-p1-1-kis.
Q1_FROZEN_EN = (
    "The scene features a group of more than five people in a row exercising, "
    "touching their toes with their hands. In the group there was only one person "
    "wearing glasses and three people wearing red hats."
)

CLIP_SPACE = "openai-clip-vit-b32"
SO400M_SPACE = "siglip2-so400m-patch16-384"


@pytest.fixture
def service(tiny_corpus_dir, tiny_media_dir, monkeypatch):
    """A three-arm service shaped like production: one CLIP tower, one so400m."""
    encoders: dict[str, _RecordingEncoder] = {}

    def build(kind, _corpus):
        if kind not in encoders:
            encoders[kind] = (
                _RecordingEncoder(embed_space=CLIP_SPACE, model_name="stub/clip")
                if kind == "clip"
                else _RecordingEncoder(
                    embed_space=SO400M_SPACE, model_name="google/siglip2-so400m-patch16-384"
                )
            )
        return encoders[kind]

    monkeypatch.setattr("backend.aic.service.build_encoder", build)
    arms = (
        ArmSpec(
            name="arm1",
            label="stub EN -> CLIP",
            corpus_dir=tiny_corpus_dir,
            encoder="clip",
            query_source="en",
        ),
        ArmSpec(
            name="arm2",
            label="stub EN -> so400m",
            corpus_dir=tiny_corpus_dir,
            encoder="auto",
            query_source="en",
        ),
        ArmSpec(
            name="arm3",
            label="stub VI -> so400m",
            corpus_dir=tiny_corpus_dir,
            encoder="auto",
            query_source="vi",
            lexical_source="vi",
            query_chunking="mean",
        ),
    )
    svc = AicSearchService(arms=arms, media_dir=tiny_media_dir)
    monkeypatch.setattr(aic_routes, "get_service", lambda: svc)
    svc._test_encoders = encoders
    return svc


def _physical_encodes(service: AicSearchService) -> int:
    return sum(len(encoder.encoded) for encoder in service._test_encoders.values())


def _q1_search_kwargs() -> dict:
    row = _current_year_rows()["query-p1-1-kis"]
    return dict(
        query_vi=row["source_text"],
        # Exactly the frozen English the sidecar will bind for this clue, which
        # is the legacy -> sidecar duplicate the profiling measured.
        query_en=Q1_FROZEN_EN,
        query_id=row["query_id"],
        query_type=row["query_type"],
        enable_search_v2=True,
        semantic_source_text=row["source_text"],
        semantic_source_sha256=hashlib.sha256(row["source_text"].encode("utf-8")).hexdigest(),
    )


def test_search_v2_off_never_constructs_a_request_local_cache(service, monkeypatch) -> None:
    constructed = 0
    real_cache = RequestEmbeddingCache

    class CountingCache(real_cache):
        def __init__(self) -> None:
            nonlocal constructed
            constructed += 1
            super().__init__()

    monkeypatch.setattr("backend.aic.service.RequestEmbeddingCache", CountingCache)
    off = service.search(query_vi="người dẫn", query_en="anchor", top=10)
    explicit_off = service.search(
        query_vi="người dẫn", query_en="anchor", top=10, enable_search_v2=False
    )

    assert constructed == 0
    assert off.search_v2 is None and explicit_off.search_v2 is None
    assert [item.item for item in off.fused] == [item.item for item in explicit_off.fused]


def test_request_local_reuse_lowers_physical_encodes_without_changing_logical_work(
    service, monkeypatch
) -> None:
    kwargs = _q1_search_kwargs()
    caches: list[RequestEmbeddingCache] = []

    class ObservedCache(RequestEmbeddingCache):
        def __init__(self) -> None:
            super().__init__()
            caches.append(self)

    monkeypatch.setattr("backend.aic.service.RequestEmbeddingCache", _PassthroughCache)
    control = service.search(**kwargs)
    control_encodes = _physical_encodes(service)
    assert control.search_v2["status"] == "complete"
    assert control.search_v2["usage"]["supplemental_retrieval_call_count"] == 3

    monkeypatch.undo()
    monkeypatch.setattr(aic_routes, "get_service", lambda: service)
    monkeypatch.setattr("backend.aic.service.RequestEmbeddingCache", ObservedCache)
    for encoder in service._test_encoders.values():
        encoder.encoded.clear()
    reusing = service.search(**kwargs)
    reusing_encodes = _physical_encodes(service)

    # Logical Search V2 work is identical: same status, same call accounting,
    # same candidates and same evidence provenance.
    assert reusing.search_v2["status"] == control.search_v2["status"]
    assert reusing.search_v2["usage"] == control.search_v2["usage"]
    assert reusing.search_v2["candidates"] == control.search_v2["candidates"]
    assert reusing.search_v2["evidence"] == control.search_v2["evidence"]
    assert [item.item for item in reusing.fused] == [item.item for item in control.fused]

    # Physical encoder work is strictly lower. The three Phase 2B channels
    # reuse legacy inputs, then Phase 5 reuses the same exact clue for each of
    # the two admitted videos instead of encoding it once per video.
    assert reusing_encodes < control_encodes
    assert len(caches) == 1
    cache = caches[0]
    assert reusing.search_v2_phase3 is not None
    assert reusing.search_v2_phase3["usage"]["phase5_target_count"] == 2
    assert reusing.search_v2_phase3["usage"]["rows_scored"] == 60
    assert cache.hits == 5  # three Phase 2B hits + two Phase 5 video-target hits
    assert cache.hits_by_space == {CLIP_SPACE: 1, SO400M_SPACE: 4}
    assert cache.misses == 3
    assert cache.misses_by_space == {CLIP_SPACE: 1, SO400M_SPACE: 2}


def test_duplicate_text_queries_keep_distinct_identities_and_get_no_cross_request_reuse(
    service,
) -> None:
    rows = _current_year_rows()
    q8, q14 = rows["query-p1-8-kis"], rows["query-p1-14-kis"]
    assert q8["source_text"] == q14["source_text"]

    def run(row):
        return service.search(
            query_vi=row["source_text"],
            query_en="typed legacy English",
            query_id=row["query_id"],
            query_type=row["query_type"],
            enable_search_v2=True,
            semantic_source_text=row["source_text"],
            semantic_source_sha256=hashlib.sha256(row["source_text"].encode("utf-8")).hexdigest(),
        )

    first = run(q8)
    for encoder in service._test_encoders.values():
        encoder.encoded.clear()
    second = run(q14)

    # Separate requests: the second query pays for its own physical encodes.
    assert _physical_encodes(service) > 0
    # Separate logical identities all the way down.
    assert first.query_id == "query-p1-8-kis"
    assert second.query_id == "query-p1-14-kis"
    assert {item["query_id"] for item in first.search_v2["evidence"]} <= {"query-p1-8-kis"}
    assert {item["query_id"] for item in second.search_v2["evidence"]} <= {"query-p1-14-kis"}
    for outcome, query_id in ((first, "query-p1-8-kis"), (second, "query-p1-14-kis")):
        linked = {
            evidence_id
            for candidate in outcome.search_v2["candidates"]
            for evidence_id in candidate["evidence_ids"]
        }
        by_id = {item["evidence_id"]: item for item in outcome.search_v2["evidence"]}
        assert linked <= set(by_id)
        assert {by_id[evidence_id]["query_id"] for evidence_id in linked} <= {query_id}
    # Identical text, but the plan is bound to the query identity, so the two
    # plans are not interchangeable even though the encoder input would be.
    assert first.search_v2["source_plan_digest"] != second.search_v2["source_plan_digest"]
    # The same amount of logical work, counted independently for each query...
    for field in (
        "supplemental_retrieval_call_count",
        "per_channel_calls",
        "returned_rows",
        "unique_candidates",
        "evidence_records",
    ):
        assert first.search_v2["usage"][field] == second.search_v2["usage"][field]
    # ...over evidence that still carries its own distinct query identity.
    assert first.search_v2["usage"]["evidence_bytes"] != second.search_v2["usage"]["evidence_bytes"]


def test_a_cache_hit_still_runs_admission_accounting_and_its_own_vector_search(
    service, monkeypatch
) -> None:
    import backend.aic.service as service_module

    searches = 0
    real_retrieve = service_module.retrieve_candidates

    def counting_retrieve(*args, **kwargs):
        nonlocal searches
        searches += 1
        return real_retrieve(*args, **kwargs)

    monkeypatch.setattr(service_module, "retrieve_candidates", counting_retrieve)
    outcome = service.search(**_q1_search_kwargs())

    # Three legacy arms plus three supplemental channel invocations: reuse
    # removed encoder forwards, not retrievals.
    assert searches == 6
    assert outcome.search_v2["status"] == "complete"
    assert outcome.search_v2["usage"]["supplemental_retrieval_call_count"] == 3
    assert outcome.search_v2["usage"]["per_channel_calls"] == {
        "arm1": 1,
        "arm2": 1,
        "arm3": 1,
        "ocr_b": 0,
        "asr": 0,
    }
    assert outcome.search_v2["usage"]["raw_baseline_invocation_count"] == 1
    assert len(outcome.search_v2["evidence"]) == outcome.search_v2["usage"]["evidence_records"]


def test_a_direct_sidecar_call_scopes_its_own_cache_to_that_call(service, monkeypatch) -> None:
    caches: list[RequestEmbeddingCache] = []

    class ObservedCache(RequestEmbeddingCache):
        def __init__(self) -> None:
            super().__init__()
            caches.append(self)

    monkeypatch.setattr("backend.aic.service.RequestEmbeddingCache", ObservedCache)
    row = _current_year_rows()["query-p1-1-kis"]
    kwargs = dict(
        query_id=row["query_id"],
        query_type=row["query_type"],
        source_text=row["source_text"],
        source_text_sha256=hashlib.sha256(row["source_text"].encode("utf-8")).hexdigest(),
    )

    first = service.search_v2_sidecar(**kwargs)
    second = service.search_v2_sidecar(**kwargs)

    assert first["status"] == second["status"] == "complete"
    assert first["usage"] == second["usage"]
    # One cache per sidecar call, and the second call started empty rather than
    # inheriting the first call's vectors.
    assert len(caches) == 2
    assert caches[0] is not caches[1]
    assert caches[1].hits == 0
    assert caches[1].misses == caches[0].misses > 0
