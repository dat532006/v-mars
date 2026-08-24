"""Versioned, canonical OCR provenance and result-evidence contracts.

This module performs no artifact I/O.  The search service authors these
records, the API validates them, and the workspace fingerprints the same
canonical bytes at Machine LOCK and on every later review save.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections.abc import Mapping
from typing import Any

OCR_PROVENANCE_VERSION = "aic-ocr-provenance-v1"
OCR_EVIDENCE_SCHEMA_VERSION = 2

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_PROVENANCE_FIELDS = {
    "ocr_enabled",
    "ocr_gate_reason",
    "ocr_gate_config",
    "ocr_detector_version",
    "ocr_artifact_sha256",
    "ocr_schema_version",
    "ocr_artifact_complete",
    "ocr_score_config",
}
_LEGACY_EVIDENCE_FIELDS = {
    "ocr_score",
    "ocr_score_contribution",
    "ocr_text",
    "ocr_conf",
    "ocr_n_boxes",
}
_EVIDENCE_FIELDS_V2 = {
    "schema_version",
    "candidate_video_id",
    "candidate_frame_idx",
    "visual_score",
    "ocr_score",
    "ocr_score_contribution",
    "ocr_text",
    "ocr_conf",
    "ocr_n_boxes",
    "ocr_provenance_digest",
    "occurrences",
}
_OCCURRENCE_FIELDS = {
    "source_video_id",
    "source_n",
    "resolved_frame_idx",
    "ocr_rank",
    "ocr_score",
    "ocr_score_contribution",
    "ocr_text",
    "ocr_conf",
    "ocr_n_boxes",
    "selected_for_candidate_score",
}


class OcrProvenanceError(ValueError):
    """The OCR contract is incomplete, contradictory, or non-canonical."""


def _require_exact_fields(raw: Mapping[str, Any], expected: set[str], label: str) -> None:
    if not isinstance(raw, Mapping):
        raise OcrProvenanceError(f"{label} must be an object")
    missing = sorted(expected - raw.keys())
    extra = sorted(raw.keys() - expected)
    if missing or extra:
        raise OcrProvenanceError(f"{label} fields mismatch: missing={missing}, extra={extra}")


def _required_string(raw: Mapping[str, Any], field: str) -> str:
    value = raw[field]
    if not isinstance(value, str) or not value.strip():
        raise OcrProvenanceError(f"{field} must be a non-empty string")
    return value


def canonical_ocr_provenance(raw: Mapping[str, Any]) -> dict[str, Any]:
    """Validate and return the canonical snapshot payload for one OCR run."""
    _require_exact_fields(raw, _PROVENANCE_FIELDS, "OCR provenance")
    enabled = raw["ocr_enabled"]
    complete = raw["ocr_artifact_complete"]
    if not isinstance(enabled, bool) or not isinstance(complete, bool):
        raise OcrProvenanceError("ocr_enabled and ocr_artifact_complete must be booleans")

    gate_reason = _required_string(raw, "ocr_gate_reason")
    gate_config = _required_string(raw, "ocr_gate_config")
    detector = raw["ocr_detector_version"]
    artifact_sha = raw["ocr_artifact_sha256"]
    schema_version = raw["ocr_schema_version"]
    score_config = raw["ocr_score_config"]
    if not all(isinstance(value, str) for value in (detector, artifact_sha, score_config)):
        raise OcrProvenanceError("OCR detector, artifact SHA, and score config must be strings")

    if not enabled:
        if detector or artifact_sha or schema_version is not None or complete or score_config:
            raise OcrProvenanceError("gate-off provenance must not claim OCR artifact or scoring")
    else:
        if not detector.strip() or not score_config.strip():
            raise OcrProvenanceError(
                "enabled OCR requires detector and score configuration versions"
            )
        if artifact_sha and not _SHA256_RE.fullmatch(artifact_sha):
            raise OcrProvenanceError("ocr_artifact_sha256 must be 64 lowercase hex characters")
        if schema_version is not None and (
            isinstance(schema_version, bool)
            or not isinstance(schema_version, int)
            or schema_version < 1
        ):
            raise OcrProvenanceError("ocr_schema_version must be a positive integer or null")
        if complete and (not artifact_sha or schema_version is None):
            raise OcrProvenanceError("a complete OCR artifact requires SHA256 and schema version")

    return {
        "contract_version": OCR_PROVENANCE_VERSION,
        "ocr_enabled": enabled,
        "ocr_gate_reason": gate_reason,
        "ocr_gate_config": gate_config,
        "ocr_detector_version": detector,
        "ocr_artifact_sha256": artifact_sha,
        "ocr_schema_version": schema_version,
        "ocr_artifact_complete": complete,
        "ocr_score_config": score_config,
    }


def _finite_number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise OcrProvenanceError(f"{field} must be numeric")
    number = float(value)
    if not math.isfinite(number):
        raise OcrProvenanceError(f"{field} must be finite")
    return number


def _probability(value: Any, field: str) -> float:
    number = _finite_number(value, field)
    if not 0.0 <= number <= 1.0:
        raise OcrProvenanceError(f"{field} must be within [0, 1]")
    return number


def _non_negative_int(value: Any, field: str, *, positive: bool = False) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise OcrProvenanceError(f"{field} must be an integer")
    if value < (1 if positive else 0):
        qualifier = "positive" if positive else "non-negative"
        raise OcrProvenanceError(f"{field} must be a {qualifier} integer")
    return value


def _canonical_legacy_evidence(raw: Mapping[str, Any]) -> dict[str, Any]:
    """Read already-stored v1 workspaces without weakening the v2 writer."""
    _require_exact_fields(raw, _LEGACY_EVIDENCE_FIELDS, "legacy OCR evidence")
    score = _probability(raw["ocr_score"], "ocr_score")
    contribution = _finite_number(raw["ocr_score_contribution"], "ocr_score_contribution")
    if contribution < 0.0:
        raise OcrProvenanceError("ocr_score_contribution must be non-negative")
    confidence = raw["ocr_conf"]
    canonical_conf = None if confidence is None else _probability(confidence, "ocr_conf")
    n_boxes = _non_negative_int(raw["ocr_n_boxes"], "ocr_n_boxes")
    text = raw["ocr_text"]
    if not isinstance(text, str):
        raise OcrProvenanceError("ocr_text must be a string")
    return {
        "ocr_score": score,
        "ocr_score_contribution": contribution,
        "ocr_text": text,
        "ocr_conf": canonical_conf,
        "ocr_n_boxes": n_boxes,
    }


def _canonical_occurrence(raw: Mapping[str, Any]) -> dict[str, Any]:
    _require_exact_fields(raw, _OCCURRENCE_FIELDS, "OCR evidence occurrence")
    source_video_id = _required_string(raw, "source_video_id")
    source_n = _non_negative_int(raw["source_n"], "source_n", positive=True)
    resolved_frame_idx = _non_negative_int(raw["resolved_frame_idx"], "resolved_frame_idx")
    ocr_rank = _non_negative_int(raw["ocr_rank"], "ocr_rank", positive=True)
    score = _probability(raw["ocr_score"], "ocr_score")
    contribution = _finite_number(raw["ocr_score_contribution"], "ocr_score_contribution")
    if contribution < 0.0:
        raise OcrProvenanceError("ocr_score_contribution must be non-negative")
    text = raw["ocr_text"]
    if not isinstance(text, str):
        raise OcrProvenanceError("ocr_text must be a string")
    confidence = raw["ocr_conf"]
    canonical_conf = None if confidence is None else _probability(confidence, "ocr_conf")
    n_boxes = _non_negative_int(raw["ocr_n_boxes"], "ocr_n_boxes")
    selected = raw["selected_for_candidate_score"]
    if not isinstance(selected, bool):
        raise OcrProvenanceError("selected_for_candidate_score must be a boolean")
    if not selected and contribution != 0.0:
        raise OcrProvenanceError("a non-selected OCR occurrence must have zero contribution")
    return {
        "source_video_id": source_video_id,
        "source_n": source_n,
        "resolved_frame_idx": resolved_frame_idx,
        "ocr_rank": ocr_rank,
        "ocr_score": score,
        "ocr_score_contribution": contribution,
        "ocr_text": text,
        "ocr_conf": canonical_conf,
        "ocr_n_boxes": n_boxes,
        "selected_for_candidate_score": selected,
    }


def canonical_ocr_evidence(raw: Mapping[str, Any]) -> dict[str, Any]:
    """Validate one result's immutable evidence, preserving every source hit.

    The legacy five-field shape remains readable for already-locked workspaces.
    New evidence is always schema v2 and separates final candidate identity
    from a deterministically ordered list of source ``(video_id, n)`` records.
    """
    if not isinstance(raw, Mapping):
        raise OcrProvenanceError("OCR evidence must be an object")
    if set(raw) == _LEGACY_EVIDENCE_FIELDS:
        return _canonical_legacy_evidence(raw)

    _require_exact_fields(raw, _EVIDENCE_FIELDS_V2, "OCR evidence")
    if raw["schema_version"] != OCR_EVIDENCE_SCHEMA_VERSION:
        raise OcrProvenanceError(
            f"OCR evidence schema_version must be {OCR_EVIDENCE_SCHEMA_VERSION}"
        )
    candidate_video_id = _required_string(raw, "candidate_video_id")
    candidate_frame_idx = _non_negative_int(raw["candidate_frame_idx"], "candidate_frame_idx")
    visual_score = _finite_number(raw["visual_score"], "visual_score")
    score = _probability(raw["ocr_score"], "ocr_score")
    contribution = _finite_number(raw["ocr_score_contribution"], "ocr_score_contribution")
    if contribution < 0.0:
        raise OcrProvenanceError("ocr_score_contribution must be non-negative")
    text = raw["ocr_text"]
    if not isinstance(text, str):
        raise OcrProvenanceError("ocr_text must be a string")
    confidence = raw["ocr_conf"]
    canonical_conf = None if confidence is None else _probability(confidence, "ocr_conf")
    n_boxes = _non_negative_int(raw["ocr_n_boxes"], "ocr_n_boxes")
    provenance_digest = raw["ocr_provenance_digest"]
    if not isinstance(provenance_digest, str) or not _SHA256_RE.fullmatch(provenance_digest):
        raise OcrProvenanceError("ocr_provenance_digest must be 64 lowercase hex characters")
    raw_occurrences = raw["occurrences"]
    if not isinstance(raw_occurrences, list) or not raw_occurrences:
        raise OcrProvenanceError("OCR evidence occurrences must be a non-empty list")
    occurrences = [_canonical_occurrence(item) for item in raw_occurrences]
    occurrences.sort(
        key=lambda item: (
            item["ocr_rank"],
            item["source_video_id"],
            item["source_n"],
            item["resolved_frame_idx"],
        )
    )
    sources = [(item["source_video_id"], item["source_n"]) for item in occurrences]
    if len(set(sources)) != len(sources):
        raise OcrProvenanceError("duplicate OCR source identity in evidence occurrences")
    if any(
        item["source_video_id"] != candidate_video_id
        or item["resolved_frame_idx"] != candidate_frame_idx
        for item in occurrences
    ):
        raise OcrProvenanceError(
            "OCR source occurrences must resolve to the evidence candidate identity"
        )
    selected = [item for item in occurrences if item["selected_for_candidate_score"]]
    if len(selected) != 1:
        raise OcrProvenanceError("exactly one OCR occurrence must supply the candidate score")
    winner = selected[0]
    if (
        winner["ocr_score"] != score
        or winner["ocr_score_contribution"] != contribution
        or winner["ocr_text"] != text
        or winner["ocr_conf"] != canonical_conf
        or winner["ocr_n_boxes"] != n_boxes
    ):
        raise OcrProvenanceError("aggregate OCR evidence must match the selected source occurrence")
    return {
        "schema_version": OCR_EVIDENCE_SCHEMA_VERSION,
        "candidate_video_id": candidate_video_id,
        "candidate_frame_idx": candidate_frame_idx,
        "visual_score": visual_score,
        "ocr_score": score,
        "ocr_score_contribution": contribution,
        "ocr_text": text,
        "ocr_conf": canonical_conf,
        "ocr_n_boxes": n_boxes,
        "ocr_provenance_digest": provenance_digest,
        "occurrences": occurrences,
    }


def ocr_provenance_digest(raw: Mapping[str, Any]) -> str:
    """SHA256 of the canonical run-level artifact/config provenance."""
    canonical = canonical_ocr_provenance(raw)
    payload = json.dumps(canonical, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def ocr_evidence_fingerprint(raw: Mapping[str, Any] | None) -> str | None:
    """Return a content digest suitable for the verified machine-lock key."""
    if raw is None:
        return None
    evidence = canonical_ocr_evidence(raw)
    payload = json.dumps(evidence, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
