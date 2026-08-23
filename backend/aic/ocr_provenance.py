"""Versioned OCR provenance contracts for a future retrieval integration.

This module deliberately performs no artifact I/O and is not imported by the
search service.  It only defines the data that a future OCR-enabled run must
bind into its snapshot and immutable machine result.
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping
from typing import Any

OCR_PROVENANCE_VERSION = "aic-ocr-provenance-v1"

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
_EVIDENCE_FIELDS = {
    "ocr_score",
    "ocr_score_contribution",
    "ocr_text",
    "ocr_conf",
    "ocr_n_boxes",
}


class OcrProvenanceError(ValueError):
    """The OCR contract is incomplete, contradictory, or non-canonical."""


def _require_exact_fields(raw: Mapping[str, Any], expected: set[str], label: str) -> None:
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


def canonical_ocr_evidence(raw: Mapping[str, Any]) -> dict[str, Any]:
    """Validate one result's immutable OCR evidence and score contribution."""
    _require_exact_fields(raw, _EVIDENCE_FIELDS, "OCR evidence")
    score = raw["ocr_score"]
    contribution = raw["ocr_score_contribution"]
    confidence = raw["ocr_conf"]
    n_boxes = raw["ocr_n_boxes"]
    text = raw["ocr_text"]
    if isinstance(score, bool) or not isinstance(score, (int, float)):
        raise OcrProvenanceError("ocr_score must be numeric")
    if isinstance(contribution, bool) or not isinstance(contribution, (int, float)):
        raise OcrProvenanceError("ocr_score_contribution must be numeric")
    if not math.isfinite(float(score)) or not 0.0 <= float(score) <= 1.0:
        raise OcrProvenanceError("ocr_score must be finite and within [0, 1]")
    if not math.isfinite(float(contribution)) or float(contribution) < 0.0:
        raise OcrProvenanceError("ocr_score_contribution must be finite and non-negative")
    if confidence is not None and (
        isinstance(confidence, bool)
        or not isinstance(confidence, (int, float))
        or not math.isfinite(float(confidence))
        or not 0.0 <= float(confidence) <= 1.0
    ):
        raise OcrProvenanceError("ocr_conf must be null or finite within [0, 1]")
    if isinstance(n_boxes, bool) or not isinstance(n_boxes, int) or n_boxes < 0:
        raise OcrProvenanceError("ocr_n_boxes must be a non-negative integer")
    if not isinstance(text, str):
        raise OcrProvenanceError("ocr_text must be a string")
    return {
        "ocr_score": float(score),
        "ocr_score_contribution": float(contribution),
        "ocr_text": text,
        "ocr_conf": None if confidence is None else float(confidence),
        "ocr_n_boxes": n_boxes,
    }


def ocr_evidence_fingerprint(raw: Mapping[str, Any] | None) -> tuple[Any, ...] | None:
    """Return a stable tuple suitable for the verified machine-lock key."""
    if raw is None:
        return None
    evidence = canonical_ocr_evidence(raw)
    return tuple(evidence[field] for field in sorted(_EVIDENCE_FIELDS))
