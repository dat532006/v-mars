"""Phase 2B exact-byte English authority and resolver tests."""

from __future__ import annotations

import hashlib
import subprocess
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from functools import lru_cache

import pytest

import backend.aic.search_v2.english_authority as authority_module
from backend.aic.search_v2.english_authority import (
    ARTIFACT_SPECS,
    EXACT_HUMAN_OVERRIDE,
    FIXTURE_PATH,
    HUMAN_APPROVED_MODEL_CANDIDATE,
    PINNED_TRANSLATOR_FALLBACK,
    PerClueEnglishAuthorityError,
    PerClueEnglishResolver,
    PinnedLocalVinaiFallback,
    load_per_clue_english_authority,
)
from backend.aic.search_v2.query_plan import canonical_json_bytes


def _git_artifact_bytes() -> dict[str, bytes]:
    return {
        spec.path: subprocess.run(
            ["git", "cat-file", "blob", spec.git_blob],
            check=True,
            capture_output=True,
        ).stdout
        for spec in ARTIFACT_SPECS
    }


def test_exact_locked_authority_loads_41_human_reviewed_bindings() -> None:
    authority = load_per_clue_english_authority()

    assert len(authority.bindings) == 41
    assert Counter(binding.provenance for binding in authority.bindings.values()) == {
        HUMAN_APPROVED_MODEL_CANDIDATE: 19,
        EXACT_HUMAN_OVERRIDE: 22,
    }


def test_all_current_year_bindings_resolve_without_translator_calls() -> None:
    authority = load_per_clue_english_authority()
    fallback_calls: list[str] = []
    resolver = PerClueEnglishResolver(
        authority,
        fallback_translator=lambda text: fallback_calls.append(text) or "not authorized",
    )

    for binding in authority.bindings.values():
        resolved = resolver.resolve(
            source_plan_digest=binding.source_plan_digest,
            clue_id=binding.clue_id,
            clue_excerpt_sha256=binding.clue_excerpt_sha256,
            clue_text_vi=_clue_text_for_key(binding.key),
        )
        assert resolved == binding

    assert resolver.fallback_call_count == 0
    assert fallback_calls == []


@lru_cache(maxsize=1)
def _fixture_binding_rows() -> tuple[dict, ...]:
    fixture = _git_artifact_bytes()[FIXTURE_PATH]
    return tuple(
        authority_module._json_object(line, name="test fixture row")
        for line in fixture.splitlines()[1:]
    )


def _clue_text_for_key(key: tuple[str, str, str]) -> str:
    for row in _fixture_binding_rows():
        effective = row.get("effective_binding")
        if not isinstance(effective, dict):
            continue
        candidate_key = (
            effective.get("source_plan_digest"),
            effective.get("clue_id"),
            effective.get("clue_excerpt_sha256"),
        )
        if candidate_key == key:
            return str(effective["clue_text_vi"])
    raise AssertionError(f"binding key absent from fixture: {key}")


def test_same_clue_text_in_c013_and_c021_stays_source_plan_bound() -> None:
    rows = [
        authority_module._json_object(line, name="test fixture row")
        for line in _git_artifact_bytes()[FIXTURE_PATH].splitlines()
    ]
    selected = [row for row in rows if row.get("fixture_id") in {"P2B-EN-C013", "P2B-EN-C021"}]
    assert len(selected) == 2
    first, second = (row["effective_binding"] for row in selected)

    assert first["clue_text_vi"] == second["clue_text_vi"]
    assert first["clue_excerpt_sha256"] == second["clue_excerpt_sha256"]
    assert first["source_plan_digest"] != second["source_plan_digest"]
    assert authority_module._binding_key(first) != authority_module._binding_key(second)


def test_valid_unseen_binding_uses_only_injected_pinned_fallback() -> None:
    authority = load_per_clue_english_authority()
    calls: list[str] = []
    resolver = PerClueEnglishResolver(
        authority,
        fallback_translator=lambda text: calls.append(text) or "A pinned local translation.",
    )
    clue_vi = "Một manh mối hợp lệ chưa từng xuất hiện."

    resolved = resolver.resolve(
        source_plan_digest="1" * 64,
        clue_id="sem-001",
        clue_excerpt_sha256=hashlib.sha256(clue_vi.encode()).hexdigest(),
        clue_text_vi=clue_vi,
    )

    assert resolved.provenance == PINNED_TRANSLATOR_FALLBACK
    assert resolved.authority_binding_digest is None
    assert calls == [clue_vi]
    assert resolver.fallback_call_count == 1


@pytest.mark.parametrize("artifact_index", range(len(ARTIFACT_SPECS)))
def test_each_locked_artifact_byte_tamper_fails_closed(artifact_index: int) -> None:
    payloads = _git_artifact_bytes()
    spec = ARTIFACT_SPECS[artifact_index]
    tampered = bytearray(payloads[spec.path])
    tampered[len(tampered) // 2] ^= 1
    payloads[spec.path] = bytes(tampered)

    with pytest.raises(PerClueEnglishAuthorityError, match="byte identity mismatch"):
        load_per_clue_english_authority(artifact_bytes=payloads)


def test_missing_locked_artifact_and_duplicate_json_key_fail_closed() -> None:
    payloads = _git_artifact_bytes()
    payloads.pop(ARTIFACT_SPECS[-1].path)
    with pytest.raises(PerClueEnglishAuthorityError, match="missing locked artifact"):
        load_per_clue_english_authority(artifact_bytes=payloads)

    with pytest.raises(PerClueEnglishAuthorityError, match="duplicate JSON key"):
        authority_module._json_object(b'{"binding":1,"binding":2}', name="tampered")


def test_effective_query_hash_and_canonical_digest_tamper_fail_closed() -> None:
    fixture = _git_artifact_bytes()[FIXTURE_PATH]
    row = authority_module._json_object(fixture.splitlines()[1], name="binding")
    row["effective_binding"]["query_en_sha256"] = "0" * 64
    with pytest.raises(PerClueEnglishAuthorityError, match="canonical_digest mismatch"):
        authority_module._validate_binding_row(row)


def test_pinned_fallback_snapshot_lookup_is_exact_revision_and_local_only(
    tmp_path, monkeypatch
) -> None:
    calls: list[tuple[str, dict]] = []

    def fake_snapshot_download(model_id: str, **kwargs) -> str:
        calls.append((model_id, kwargs))
        return str(tmp_path)

    monkeypatch.setattr("huggingface_hub.snapshot_download", fake_snapshot_download)
    authority = replace(
        load_per_clue_english_authority(),
        translator_snapshot_files=(),
    )
    monkeypatch.setattr(
        authority_module,
        "TRANSLATOR_SNAPSHOT_DIGEST",
        hashlib.sha256(canonical_json_bytes([])).hexdigest(),
    )

    assert PinnedLocalVinaiFallback(authority)._snapshot() == tmp_path.resolve()
    assert calls == [
        (
            authority_module.TRANSLATOR_MODEL_ID,
            {
                "revision": authority_module.TRANSLATOR_MODEL_REVISION,
                "local_files_only": True,
            },
        )
    ]


def _resolve_unseen(
    resolver: PerClueEnglishResolver,
    index: int,
    *,
    deadline_monotonic: float,
):
    clue_vi = f"Một manh mối chưa từng xuất hiện số {index}."
    return resolver.resolve(
        source_plan_digest=f"{index + 1:064x}",
        clue_id=f"sem-{index + 1:03d}",
        clue_excerpt_sha256=hashlib.sha256(clue_vi.encode()).hexdigest(),
        clue_text_vi=clue_vi,
        deadline_monotonic=deadline_monotonic,
    )


def test_concurrent_pinned_fallback_serializes_model_load_and_inference(
    tmp_path, monkeypatch
) -> None:
    lock = threading.Lock()
    start = threading.Barrier(2)
    initialization_count = 0
    active = 0
    max_active = 0

    class ProbeFallback(PinnedLocalVinaiFallback):
        def _validate_runtime(self) -> None:
            pass

        def _snapshot(self):
            return tmp_path

    class StubTranslator:
        def __init__(self, **_kwargs) -> None:
            nonlocal initialization_count
            with lock:
                initialization_count += 1

        def translate(self, text: str) -> str:
            nonlocal active, max_active
            with lock:
                active += 1
                max_active = max(max_active, active)
            time.sleep(0.05)
            with lock:
                active -= 1
            return f"translated:{text}"

    monkeypatch.setattr("backend.aic.translate.VinaiTranslator", StubTranslator)
    fallback = ProbeFallback(load_per_clue_english_authority())
    resolver = PerClueEnglishResolver(
        fallback.authority,
        fallback_translator=fallback,
    )

    def resolve(index: int):
        start.wait(timeout=2.0)
        return _resolve_unseen(
            resolver,
            index,
            deadline_monotonic=time.monotonic() + 2.0,
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        resolved = list(pool.map(resolve, range(2)))

    assert initialization_count == 1
    assert max_active == 1
    assert fallback.max_observed_in_flight == 2
    assert fallback.in_flight == 0
    assert resolver.fallback_call_count == 2
    assert {item.provenance for item in resolved} == {PINNED_TRANSLATOR_FALLBACK}
    assert all(item.query_en.startswith("translated:") for item in resolved)


def test_pinned_fallback_wait_is_deadline_bounded_and_has_finite_queue(
    tmp_path, monkeypatch
) -> None:
    entered = threading.Event()
    release = threading.Event()
    translate_calls: list[str] = []

    class ProbeFallback(PinnedLocalVinaiFallback):
        def _validate_runtime(self) -> None:
            pass

        def _snapshot(self):
            return tmp_path

    class BlockingTranslator:
        def __init__(self, **_kwargs) -> None:
            pass

        def translate(self, text: str) -> str:
            translate_calls.append(text)
            entered.set()
            release.wait(2.0)
            return f"translated:{text}"

    monkeypatch.setattr("backend.aic.translate.VinaiTranslator", BlockingTranslator)
    fallback = ProbeFallback(load_per_clue_english_authority())
    resolver = PerClueEnglishResolver(
        fallback.authority,
        fallback_translator=fallback,
    )

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(
            _resolve_unseen,
            resolver,
            10,
            deadline_monotonic=time.monotonic() + 2.0,
        )
        assert entered.wait(1.0)
        queued_started = time.monotonic()
        queued = pool.submit(
            _resolve_unseen,
            resolver,
            11,
            deadline_monotonic=time.monotonic() + 0.08,
        )
        deadline = time.monotonic() + 1.0
        while fallback.in_flight < 2 and time.monotonic() < deadline:
            time.sleep(0.005)
        assert fallback.in_flight == 2

        refused_started = time.monotonic()
        with pytest.raises(
            authority_module.PerClueEnglishBindingUnresolved,
            match="pinned translator fallback failed",
        ):
            _resolve_unseen(
                resolver,
                12,
                deadline_monotonic=time.monotonic() + 1.0,
            )
        assert time.monotonic() - refused_started < 0.1

        with pytest.raises(
            authority_module.PerClueEnglishBindingUnresolved,
            match="pinned translator fallback failed",
        ):
            queued.result(timeout=1.0)
        assert time.monotonic() - queued_started < 0.25
        assert fallback.in_flight == 1
        release.set()
        assert first.result(timeout=1.0).provenance == PINNED_TRANSLATOR_FALLBACK

    assert translate_calls == ["Một manh mối chưa từng xuất hiện số 10."]
    assert fallback.in_flight == 0
