"""Exact Human-Locked per-clue English authority for Search V2.

The checked-out JSON/JSONL files can be materialized with CRLF on Windows even
though the locked Git objects are LF-only.  This loader therefore accepts only
the exact working-copy bytes or the exact pinned Git blob bytes.  It never
normalizes or reserializes authority content to make a mismatched file pass.
"""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
import os
import subprocess
import sys
import threading
import time
from collections import Counter
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeoutError
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from backend.aic.search_v2.query_plan import canonical_json_bytes

AUTHORITY_LOCK_SHA = "096f7fa45db919e9c4953ae30c1758c5c7bb0339"
FREEZE_CANONICAL_DIGEST = "1d479b2581422c69eccbdcd2a712e96e3829c20264bdd50167b43c746e395823"
MANIFEST_CANONICAL_DIGEST = "7e96a4369e6b506c3faff4eec242eb303fcbcc2535d0616ad169ce23a777711a"

HUMAN_APPROVED_MODEL_CANDIDATE = "HUMAN_APPROVED_MODEL_CANDIDATE"
EXACT_HUMAN_OVERRIDE = "EXACT_HUMAN_OVERRIDE"
PINNED_TRANSLATOR_FALLBACK = "PINNED_TRANSLATOR_FALLBACK"

LOCK_PATH = "docs/Plans/AIC_SearchV2_Phase2B_PerClueEnglish_Authority_Lock_2026-08-25.md"
FREEZE_PATH = "docs/Plans/AIC_SearchV2_Phase2B_PerClueEnglish_ExactByte_Freeze_2026-08-25.json"
FIXTURE_PATH = (
    "docs/Plans/"
    "AIC_SearchV2_Phase2B_PerClueEnglish_Fixtures_HUMAN_REVIEWED_CANDIDATE_2026-08-25.jsonl"
)
MANIFEST_PATH = (
    "docs/Plans/"
    "AIC_SearchV2_Phase2B_PerClueEnglish_Manifest_HUMAN_REVIEWED_CANDIDATE_2026-08-25.json"
)


@dataclass(frozen=True)
class LockedArtifactSpec:
    path: str
    git_blob: str
    sha256: str
    byte_count: int


LOCK_SPEC = LockedArtifactSpec(
    LOCK_PATH,
    "73a4ce6ec2fe3bb10e98b6b6b94f23b598898d8e",
    "f7ab35be3758465d7eec2561d3c9f92f234f2cd7ebdc607dbf5db08038a8eefa",
    8278,
)
FREEZE_SPEC = LockedArtifactSpec(
    FREEZE_PATH,
    "e83671d25453f68c0b6f882fc15cf777a72bf731",
    "43db27da19e7b928fcdf266bc8beaba1c947288565c033c44761804a152ba963",
    4824,
)
FIXTURE_SPEC = LockedArtifactSpec(
    FIXTURE_PATH,
    "be13ae1f8005c32dfa70c49a6b73dbe346e1c8d2",
    "a97708c0545295a0677fb9fde30f709d995e28c48c1dfc551e4508d97fa0c3b2",
    289674,
)
MANIFEST_SPEC = LockedArtifactSpec(
    MANIFEST_PATH,
    "1772d2d504d6f038b83cec984e685f3ec76cc502",
    "b7e844b8a6fbc541f665cd61d1ec4f0d0e8dc9c2506ce59b8f8014f929c08908",
    24843,
)
ARTIFACT_SPECS = (LOCK_SPEC, FREEZE_SPEC, FIXTURE_SPEC, MANIFEST_SPEC)

TRANSLATOR_MODEL_ID = "vinai/vinai-translate-vi2en-v2"
TRANSLATOR_MODEL_REVISION = "ae7baa85da07dbe8e23ac26a9f5ef560c17e2138"
TRANSLATOR_SNAPSHOT_DIGEST = "3aba0698089a748ac3762638594a54f54f88edbc4bcb8e13b4a932ced4ee378c"
TRANSLATOR_IDENTITY_DIGEST = "c7c8a7ee08eee6725197d306247f31181dcb8e65d20ef755020eacdc7fce9946"
TRANSLATOR_CONFIG_DIGEST = "8dd4ec4527e94a2e170f50868bcfa65133157f62e582187b0155f5cf09912e48"
PHASE2B_TRANSLATOR_MAX_IN_FLIGHT = 2
PHASE2B_TRANSLATOR_MAX_WAITING_TASKS = 1


class PerClueEnglishAuthorityError(ValueError):
    """The locked authority is missing, mismatched, or structurally invalid."""


class PerClueEnglishBindingUnresolved(ValueError):
    """No exact frozen binding or usable pinned local fallback exists."""


class PerClueEnglishSourceIdentityMismatch(ValueError):
    """A known current-year query was built from the wrong exact source."""


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _validate_exact_bytes(spec: LockedArtifactSpec, data: bytes) -> bytes:
    if len(data) != spec.byte_count or _sha256(data) != spec.sha256:
        raise PerClueEnglishAuthorityError(f"locked artifact byte identity mismatch: {spec.path}")
    return data


def _read_locked_artifact(root: Path, spec: LockedArtifactSpec) -> bytes:
    working_path = root.joinpath(*spec.path.split("/"))
    try:
        working_bytes = working_path.read_bytes()
    except OSError:
        working_bytes = b""
    if len(working_bytes) == spec.byte_count and _sha256(working_bytes) == spec.sha256:
        return working_bytes

    try:
        resolved_blob = (
            subprocess.check_output(
                ["git", "-C", os.fspath(root), "rev-parse", f"HEAD:{spec.path}"],
                stderr=subprocess.DEVNULL,
            )
            .decode("ascii", "strict")
            .strip()
        )
        if resolved_blob != spec.git_blob:
            raise PerClueEnglishAuthorityError(f"locked artifact Git binding mismatch: {spec.path}")
        git_bytes = subprocess.check_output(
            ["git", "-C", os.fspath(root), "cat-file", "blob", spec.git_blob],
            stderr=subprocess.DEVNULL,
        )
    except (OSError, subprocess.CalledProcessError, UnicodeError) as exc:
        raise PerClueEnglishAuthorityError(
            f"exact locked bytes unavailable for {spec.path}"
        ) from exc
    return _validate_exact_bytes(spec, git_bytes)


def _reject_duplicate_keys(items: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in items:
        if key in result:
            raise PerClueEnglishAuthorityError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _json_object(data: bytes, *, name: str) -> dict[str, Any]:
    try:
        value = json.loads(data, object_pairs_hook=_reject_duplicate_keys)
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise PerClueEnglishAuthorityError(f"invalid {name} JSON") from exc
    if not isinstance(value, dict):
        raise PerClueEnglishAuthorityError(f"{name} must be a JSON object")
    return value


def _canonical_digest(record: Mapping[str, Any]) -> str:
    payload = dict(record)
    claimed = payload.pop("canonical_digest", None)
    if not isinstance(claimed, str):
        raise PerClueEnglishAuthorityError("canonical_digest is missing")
    actual = _sha256(canonical_json_bytes(payload))
    if actual != claimed:
        raise PerClueEnglishAuthorityError("canonical_digest mismatch")
    return actual


def _lower_sha256(value: object, *, name: str) -> str:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(char not in "0123456789abcdef" for char in value)
    ):
        raise PerClueEnglishAuthorityError(f"{name} must be lowercase 64-hex")
    return value


def _query_hash(text: object, claimed: object, *, name: str) -> str:
    if not isinstance(text, str) or not text.strip():
        raise PerClueEnglishAuthorityError(f"{name} text must be non-empty")
    digest = _lower_sha256(claimed, name=f"{name} sha256")
    if _sha256(text.encode("utf-8")) != digest:
        raise PerClueEnglishAuthorityError(f"{name} sha256 mismatch")
    return digest


BindingKey = tuple[str, str, str]


@dataclass(frozen=True)
class ResolvedEnglishBinding:
    source_plan_digest: str
    clue_id: str
    clue_excerpt_sha256: str
    query_en: str
    query_en_sha256: str
    provenance: str
    authority_binding_digest: str | None

    @property
    def key(self) -> BindingKey:
        return (self.source_plan_digest, self.clue_id, self.clue_excerpt_sha256)


@dataclass(frozen=True)
class CurrentYearSourceIdentity:
    query_id: str
    source_plan_digest: str
    source_sha256: str


@dataclass(frozen=True)
class PerClueEnglishAuthority:
    bindings: Mapping[BindingKey, ResolvedEnglishBinding]
    current_year_sources: Mapping[str, CurrentYearSourceIdentity]
    fixture_sha256: str
    manifest_sha256: str
    manifest_canonical_digest: str
    freeze_canonical_digest: str
    authority_lock_sha: str
    translator_snapshot_files: tuple[Mapping[str, Any], ...]
    translator_package_versions: Mapping[str, str]


def _binding_key(binding: Mapping[str, Any]) -> BindingKey:
    return (
        _lower_sha256(binding.get("source_plan_digest"), name="source_plan_digest"),
        str(binding.get("clue_id") or ""),
        _lower_sha256(binding.get("clue_excerpt_sha256"), name="clue_excerpt_sha256"),
    )


def _validate_nested_digest(record: object, *, name: str) -> dict[str, Any]:
    if not isinstance(record, dict):
        raise PerClueEnglishAuthorityError(f"{name} must be an object")
    _canonical_digest(record)
    return record


def _validate_binding_row(
    row: dict[str, Any],
) -> tuple[ResolvedEnglishBinding, CurrentYearSourceIdentity]:
    if row.get("fixture_row_schema_version") != (
        "per-clue-english-human-reviewed-candidate-row-v1"
    ):
        raise PerClueEnglishAuthorityError("unsupported binding row schema")
    _canonical_digest(row)
    effective = _validate_nested_digest(row.get("effective_binding"), name="effective binding")
    model = _validate_nested_digest(row.get("model_candidate_binding"), name="model binding")
    review = _validate_nested_digest(row.get("human_review"), name="human review")
    key = _binding_key(effective)
    if not key[1]:
        raise PerClueEnglishAuthorityError("clue_id must be non-empty")
    review_key = review.get("binding_key")
    if not isinstance(review_key, dict) or _binding_key(review_key) != key:
        raise PerClueEnglishAuthorityError("human review binding key mismatch")
    if _binding_key(model) != key:
        raise PerClueEnglishAuthorityError("model candidate binding key mismatch")
    query_id = effective.get("query_id")
    if not isinstance(query_id, str) or not query_id:
        raise PerClueEnglishAuthorityError("effective query_id must be non-empty")
    source_sha256 = _lower_sha256(effective.get("source_sha256"), name="source_sha256")
    if model.get("query_id") != query_id or model.get("source_sha256") != source_sha256:
        raise PerClueEnglishAuthorityError("model candidate source identity mismatch")
    clue_text = effective.get("clue_text_vi")
    if not isinstance(clue_text, str) or _sha256(clue_text.encode("utf-8")) != key[2]:
        raise PerClueEnglishAuthorityError("clue excerpt identity mismatch")
    query_en = effective.get("query_en")
    query_en_sha256 = _query_hash(
        query_en, effective.get("query_en_sha256"), name="effective query_en"
    )
    if review.get("approved_query_en") != query_en or (
        review.get("approved_query_en_sha256") != query_en_sha256
    ):
        raise PerClueEnglishAuthorityError("human-approved English mismatch")

    decision = review.get("decision")
    override = row.get("human_override")
    if decision == "APPROVE":
        if override is not None or review.get("status") != "APPROVED_MODEL_CANDIDATE":
            raise PerClueEnglishAuthorityError("invalid approved-model binding")
        if effective != model:
            raise PerClueEnglishAuthorityError("approved model binding was rewritten")
        provenance = HUMAN_APPROVED_MODEL_CANDIDATE
        authority_digest = str(effective["canonical_digest"])
    elif decision == "MODIFY":
        override = _validate_nested_digest(override, name="human override")
        if _binding_key(override.get("binding_key", {})) != key:
            raise PerClueEnglishAuthorityError("human override binding key mismatch")
        if override.get("override_query_en") != query_en or (
            override.get("override_query_en_sha256") != query_en_sha256
        ):
            raise PerClueEnglishAuthorityError("effective English does not match override")
        if effective.get("override_authority_digest") != override.get("canonical_digest"):
            raise PerClueEnglishAuthorityError("override authority digest mismatch")
        if effective.get("resolution_source") != "exact_frozen_override":
            raise PerClueEnglishAuthorityError("override resolution source mismatch")
        provenance = EXACT_HUMAN_OVERRIDE
        authority_digest = str(override["canonical_digest"])
    else:
        raise PerClueEnglishAuthorityError("human review decision must be APPROVE or MODIFY")

    return (
        ResolvedEnglishBinding(
            source_plan_digest=key[0],
            clue_id=key[1],
            clue_excerpt_sha256=key[2],
            query_en=str(query_en),
            query_en_sha256=query_en_sha256,
            provenance=provenance,
            authority_binding_digest=authority_digest,
        ),
        CurrentYearSourceIdentity(
            query_id=query_id,
            source_plan_digest=key[0],
            source_sha256=source_sha256,
        ),
    )


def load_per_clue_english_authority(
    *,
    repo_root: Path | None = None,
    artifact_bytes: Mapping[str, bytes] | None = None,
) -> PerClueEnglishAuthority:
    """Load and fully validate the exact four-artifact Human Lock."""

    root = (repo_root or _repo_root()).resolve()
    payloads: dict[str, bytes] = {}
    for spec in ARTIFACT_SPECS:
        if artifact_bytes is None:
            payloads[spec.path] = _read_locked_artifact(root, spec)
        else:
            try:
                supplied = artifact_bytes[spec.path]
            except KeyError as exc:
                raise PerClueEnglishAuthorityError(f"missing locked artifact: {spec.path}") from exc
            payloads[spec.path] = _validate_exact_bytes(spec, supplied)

    freeze = _json_object(payloads[FREEZE_PATH], name="freeze record")
    if freeze.get("freeze_schema_version") != "per-clue-english-exact-byte-freeze-v1":
        raise PerClueEnglishAuthorityError("unsupported freeze schema")
    if _canonical_digest(freeze) != FREEZE_CANONICAL_DIGEST:
        raise PerClueEnglishAuthorityError("freeze canonical identity mismatch")
    if freeze.get("source_human_review_commit") != ("36ce46648e19506116f9a4fc3cb2ccd826969de4"):
        raise PerClueEnglishAuthorityError("freeze source commit mismatch")

    frozen_artifacts = {
        item.get("path"): item for item in freeze.get("artifacts", []) if isinstance(item, dict)
    }
    for spec in (FIXTURE_SPEC, MANIFEST_SPEC):
        item = frozen_artifacts.get(spec.path)
        if not isinstance(item, dict) or (
            item.get("git_blob") != spec.git_blob
            or item.get("sha256") != spec.sha256
            or item.get("bytes") != spec.byte_count
        ):
            raise PerClueEnglishAuthorityError(f"freeze artifact identity mismatch: {spec.path}")

    manifest = _json_object(payloads[MANIFEST_PATH], name="manifest")
    if manifest.get("schema_version") != 1:
        raise PerClueEnglishAuthorityError("unsupported manifest schema")
    if _canonical_digest(manifest) != MANIFEST_CANONICAL_DIGEST:
        raise PerClueEnglishAuthorityError("manifest canonical identity mismatch")
    expected_manifest = {
        "fixture_record_count": 66,
        "current_year_binding_row_count": 41,
        "current_year_human_approve_count": 19,
        "current_year_human_modify_count": 22,
        "current_year_human_reject_count": 0,
        "current_year_exact_override_count": 22,
        "current_year_translator_fallback_count": 0,
        "human_approval_complete": True,
        "binding_key_uniqueness": "PASS",
        "fixture_git_blob_sha1": FIXTURE_SPEC.git_blob,
        "fixture_sha256": FIXTURE_SPEC.sha256,
        "fixture_bytes": FIXTURE_SPEC.byte_count,
    }
    for name, expected in expected_manifest.items():
        if manifest.get(name) != expected:
            raise PerClueEnglishAuthorityError(f"manifest field mismatch: {name}")

    fixture_bytes = payloads[FIXTURE_PATH]
    if not fixture_bytes.endswith(b"\n") or b"\r\n" in fixture_bytes:
        raise PerClueEnglishAuthorityError("fixture must be exact LF JSONL with final LF")
    lines = fixture_bytes.splitlines()
    if len(lines) != 66:
        raise PerClueEnglishAuthorityError("fixture record count mismatch")
    rows = [_json_object(line, name=f"fixture row {index}") for index, line in enumerate(lines, 1)]
    header = rows[0]
    if header.get("fixture_id") != "P2B-EN-MANIFEST" or (
        header.get("fixture_class") != "manifest_provenance"
    ):
        raise PerClueEnglishAuthorityError("fixture manifest row mismatch")
    _canonical_digest(header)

    bindings: dict[BindingKey, ResolvedEnglishBinding] = {}
    current_year_sources: dict[str, CurrentYearSourceIdentity] = {}
    classes = Counter(row.get("fixture_class") for row in rows)
    if classes != {
        "manifest_provenance": 1,
        "current_year_clue_binding_human_reviewed_candidate": 41,
        "synthetic_translation_contract_case": 24,
    }:
        raise PerClueEnglishAuthorityError("fixture class accounting mismatch")
    for row in rows[1:]:
        if row.get("fixture_class") != "current_year_clue_binding_human_reviewed_candidate":
            continue
        binding, source_identity = _validate_binding_row(row)
        if binding.key in bindings:
            raise PerClueEnglishAuthorityError("duplicate per-clue English binding key")
        bindings[binding.key] = binding
        existing_source = current_year_sources.get(source_identity.query_id)
        if existing_source is not None and existing_source != source_identity:
            raise PerClueEnglishAuthorityError("inconsistent current-year source identity")
        current_year_sources[source_identity.query_id] = source_identity
    provenance_counts = Counter(binding.provenance for binding in bindings.values())
    if provenance_counts != {
        HUMAN_APPROVED_MODEL_CANDIDATE: 19,
        EXACT_HUMAN_OVERRIDE: 22,
    }:
        raise PerClueEnglishAuthorityError("human-review binding accounting mismatch")
    if len(current_year_sources) != 25:
        raise PerClueEnglishAuthorityError("current-year source identity accounting mismatch")

    translator_identity = manifest.get("translator_identity")
    translator_config = manifest.get("translator_config")
    if not isinstance(translator_identity, dict) or not isinstance(translator_config, dict):
        raise PerClueEnglishAuthorityError("translator authority is missing")
    if manifest.get("translator_identity_digest") != TRANSLATOR_IDENTITY_DIGEST or (
        manifest.get("translator_config_digest") != TRANSLATOR_CONFIG_DIGEST
    ):
        raise PerClueEnglishAuthorityError("translator identity/config mismatch")
    snapshot_files = manifest.get("translator_snapshot_files")
    if not isinstance(snapshot_files, list) or _sha256(canonical_json_bytes(snapshot_files)) != (
        TRANSLATOR_SNAPSHOT_DIGEST
    ):
        raise PerClueEnglishAuthorityError("translator snapshot identity mismatch")
    package_versions = translator_identity.get("software_versions")
    if not isinstance(package_versions, dict):
        raise PerClueEnglishAuthorityError("translator package authority is missing")

    return PerClueEnglishAuthority(
        bindings=bindings,
        current_year_sources=current_year_sources,
        fixture_sha256=FIXTURE_SPEC.sha256,
        manifest_sha256=MANIFEST_SPEC.sha256,
        manifest_canonical_digest=MANIFEST_CANONICAL_DIGEST,
        freeze_canonical_digest=FREEZE_CANONICAL_DIGEST,
        authority_lock_sha=AUTHORITY_LOCK_SHA,
        translator_snapshot_files=tuple(snapshot_files),
        translator_package_versions={str(k): str(v) for k, v in package_versions.items()},
    )


def require_current_year_source_identity(
    authority: PerClueEnglishAuthority,
    *,
    query_id: str,
    source_plan_digest: str,
    source_sha256: str,
) -> bool:
    """Validate a known query exactly; return ``False`` for an unseen query id."""

    expected = authority.current_year_sources.get(query_id)
    if expected is None:
        return False
    if source_plan_digest != expected.source_plan_digest or source_sha256 != expected.source_sha256:
        raise PerClueEnglishSourceIdentityMismatch(
            f"canonical semantic source identity mismatch for {query_id}"
        )
    return True


FallbackTranslator = Callable[[str], str]


class PerClueEnglishResolver:
    """Resolve only exact source-bound bindings, then an injected pinned fallback."""

    def __init__(
        self,
        authority: PerClueEnglishAuthority,
        *,
        fallback_translator: FallbackTranslator | None = None,
    ) -> None:
        self.authority = authority
        self.fallback_translator = fallback_translator
        self.fallback_call_count = 0
        self._fallback_count_lock = threading.Lock()

    def resolve(
        self,
        *,
        source_plan_digest: str,
        clue_id: str,
        clue_excerpt_sha256: str,
        clue_text_vi: str,
        deadline_monotonic: float | None = None,
    ) -> ResolvedEnglishBinding:
        key = (
            _lower_sha256(source_plan_digest, name="source_plan_digest"),
            clue_id,
            _lower_sha256(clue_excerpt_sha256, name="clue_excerpt_sha256"),
        )
        if not clue_id or _sha256(clue_text_vi.encode("utf-8")) != key[2]:
            raise PerClueEnglishBindingUnresolved("invalid exact clue source identity")
        frozen = self.authority.bindings.get(key)
        if frozen is not None:
            return frozen
        if self.fallback_translator is None:
            raise PerClueEnglishBindingUnresolved("no exact frozen binding or pinned fallback")
        with self._fallback_count_lock:
            self.fallback_call_count += 1
        try:
            deadline_aware = getattr(self.fallback_translator, "translate_with_deadline", None)
            if callable(deadline_aware):
                english = deadline_aware(
                    clue_text_vi,
                    deadline_monotonic=deadline_monotonic,
                )
            else:
                english = self.fallback_translator(clue_text_vi)
        except Exception as exc:
            raise PerClueEnglishBindingUnresolved("pinned translator fallback failed") from exc
        if not isinstance(english, str) or not english.strip():
            raise PerClueEnglishBindingUnresolved("pinned translator fallback returned no English")
        return ResolvedEnglishBinding(
            source_plan_digest=key[0],
            clue_id=key[1],
            clue_excerpt_sha256=key[2],
            query_en=english,
            query_en_sha256=_sha256(english.encode("utf-8")),
            provenance=PINNED_TRANSLATOR_FALLBACK,
            authority_binding_digest=None,
        )


class PinnedLocalVinaiFallback:
    """Bounded serialized adapter over the exact local VinAI snapshot."""

    def __init__(self, authority: PerClueEnglishAuthority) -> None:
        self.authority = authority
        self._translator: Any = None
        self._executor = ThreadPoolExecutor(
            max_workers=1,
            thread_name_prefix="aic-search-v2-vinai",
        )
        self._capacity = threading.BoundedSemaphore(PHASE2B_TRANSLATOR_MAX_IN_FLIGHT)
        self._capacity_lock = threading.Lock()
        self._in_flight = 0
        self._max_observed_in_flight = 0

    def _snapshot(self) -> Path:
        try:
            from huggingface_hub import snapshot_download

            snapshot = Path(
                snapshot_download(
                    TRANSLATOR_MODEL_ID,
                    revision=TRANSLATOR_MODEL_REVISION,
                    local_files_only=True,
                )
            ).resolve()
        except Exception as exc:
            raise PerClueEnglishBindingUnresolved(
                "pinned local model snapshot unavailable"
            ) from exc
        actual_files: list[dict[str, Any]] = []
        for expected in self.authority.translator_snapshot_files:
            relative = expected.get("path")
            if not isinstance(relative, str) or not relative or ".." in Path(relative).parts:
                raise PerClueEnglishBindingUnresolved("invalid pinned snapshot path")
            path = snapshot / relative
            try:
                data = path.read_bytes()
            except OSError as exc:
                raise PerClueEnglishBindingUnresolved(
                    f"pinned translator artifact missing: {relative}"
                ) from exc
            actual_files.append({"bytes": len(data), "path": relative, "sha256": _sha256(data)})
        if _sha256(canonical_json_bytes(actual_files)) != TRANSLATOR_SNAPSHOT_DIGEST:
            raise PerClueEnglishBindingUnresolved("pinned translator snapshot digest mismatch")
        return snapshot

    def _validate_runtime(self) -> None:
        if sys.version.split()[0] != "3.14.2":
            raise PerClueEnglishBindingUnresolved("pinned translator Python version mismatch")
        for package, expected in self.authority.translator_package_versions.items():
            try:
                actual = importlib.metadata.version(package)
            except importlib.metadata.PackageNotFoundError as exc:
                raise PerClueEnglishBindingUnresolved(
                    f"pinned translator package missing: {package}"
                ) from exc
            if actual != expected:
                raise PerClueEnglishBindingUnresolved(
                    f"pinned translator package mismatch: {package}"
                )

    def _translate_serialized(self, clue_text_vi: str) -> str:
        if self._translator is None:
            self._validate_runtime()
            snapshot = self._snapshot()
            from backend.aic.translate import VinaiTranslator

            self._translator = VinaiTranslator(
                device="cpu",
                beams=5,
                model_source=os.fspath(snapshot),
                local_files_only=True,
            )
        return str(self._translator.translate(clue_text_vi))

    def _try_acquire_capacity(self) -> bool:
        if not self._capacity.acquire(blocking=False):
            return False
        with self._capacity_lock:
            self._in_flight += 1
            self._max_observed_in_flight = max(
                self._max_observed_in_flight,
                self._in_flight,
            )
        return True

    def _release_capacity(self) -> None:
        with self._capacity_lock:
            self._in_flight -= 1
            if self._in_flight < 0:
                raise RuntimeError("translator fallback capacity released below zero")
        self._capacity.release()

    @property
    def in_flight(self) -> int:
        with self._capacity_lock:
            return self._in_flight

    @property
    def max_observed_in_flight(self) -> int:
        with self._capacity_lock:
            return self._max_observed_in_flight

    def translate_with_deadline(
        self,
        clue_text_vi: str,
        *,
        deadline_monotonic: float | None,
    ) -> str:
        remaining_s = None if deadline_monotonic is None else deadline_monotonic - time.monotonic()
        if remaining_s is not None and remaining_s <= 0:
            raise PerClueEnglishBindingUnresolved("pinned translator deadline exhausted")
        if not self._try_acquire_capacity():
            raise PerClueEnglishBindingUnresolved("pinned translator capacity exhausted")
        try:
            future = self._executor.submit(self._translate_serialized, clue_text_vi)
        except BaseException:
            self._release_capacity()
            raise
        release_capacity = self._release_capacity
        future.add_done_callback(lambda _future: release_capacity())
        try:
            if remaining_s is None:
                return str(future.result())
            return str(future.result(timeout=remaining_s))
        except FutureTimeoutError as exc:
            future.cancel()
            raise PerClueEnglishBindingUnresolved("pinned translator deadline exhausted") from exc

    def __call__(self, clue_text_vi: str) -> str:
        return self.translate_with_deadline(clue_text_vi, deadline_monotonic=None)
