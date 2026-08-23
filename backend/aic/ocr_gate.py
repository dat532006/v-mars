"""Versioned text-bearing-query detector contract for future OCR work.

This detector does not route production retrieval and must not be treated as
OCR integration.  It provides one canonical predicate for benchmark tagging
and a generated frontend consumer used only for review-risk display.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

OCR_TEXT_GATE_CONTRACT_PATH = Path(__file__).with_name("contracts") / "ocr_text_gate_v1.json"


@dataclass(frozen=True)
class OcrTextGateContract:
    schema_version: int
    detector_version: str
    input_authority: str
    normalization: str
    pattern: str
    round1_enabled_query_ids: tuple[str, ...]


@lru_cache(maxsize=1)
def load_ocr_text_gate_contract() -> OcrTextGateContract:
    """Load and validate the repository's canonical detector contract."""
    raw = json.loads(OCR_TEXT_GATE_CONTRACT_PATH.read_text(encoding="utf-8"))
    if raw.get("schema_version") != 1:
        raise ValueError("unsupported OCR text-gate schema_version")
    if raw.get("input_authority") != "normalized_query_vi":
        raise ValueError("OCR text gate must use normalized_query_vi authority")
    if raw.get("normalization") != "unicode_nfc+collapse_whitespace+lowercase":
        raise ValueError("unsupported OCR text-gate normalization contract")
    pattern = str(raw.get("pattern", ""))
    if not pattern:
        raise ValueError("OCR text-gate pattern is empty")
    re.compile(pattern, re.IGNORECASE | re.UNICODE)
    return OcrTextGateContract(
        schema_version=1,
        detector_version=str(raw["detector_version"]),
        input_authority="normalized_query_vi",
        normalization="unicode_nfc+collapse_whitespace+lowercase",
        pattern=pattern,
        round1_enabled_query_ids=tuple(raw["round1_enabled_query_ids"]),
    )


def normalize_query_vi(query_vi: str) -> str:
    """Apply the exact normalization named by detector v1."""
    normalized = unicodedata.normalize("NFC", query_vi)
    return re.sub(r"\s+", " ", normalized).strip().lower()


def is_text_bearing_query(query_vi: str) -> bool:
    """Whether normalized Vietnamese query text activates detector v1."""
    contract = load_ocr_text_gate_contract()
    return re.search(contract.pattern, normalize_query_vi(query_vi), re.IGNORECASE) is not None
