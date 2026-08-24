"""Binding a reviewed ranking to the search that produced it (R01).

The operator screen holds one ranked list at a time and the query id is a free
text box next to it. Before this module there was no link between the two: after
reviewing ``q104`` an operator could type ``q105`` — without searching again —
and export ``submission/query-105-kis.csv`` containing q104's answers, which the
API then reported as ``upload_ready: true``. Under the ``Force_Last`` rule that
is a scored-zero submission produced by two keystrokes.

A **snapshot id** is issued by ``/api/aic/search`` and travels with the ranking
through review and back into ``/api/aic/export``. It has two halves::

    <identity:12>-<context:20>
      identity  sha256(query_id, query_type)      — re-computable by the server
      context   sha256(everything about the run)  — query text, arms, k, top, chunking

The split is what makes the check stateless. ``/export`` receives only
``query_id`` and ``type``, and that is enough to recompute the identity half and
refuse a ranking issued for a different query. The context half never has to be
re-derived server-side; the UI compares it against the live form to know the
list on screen no longer matches the query that would be searched now.

No server-side registry on purpose: a restart of the operator process must not
invalidate rankings an operator has already spent ten minutes reviewing.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import Any

from backend.aic.ocr_provenance import canonical_ocr_provenance

#: Hex characters kept from each half. 12 hex = 48 bits of identity, which is
#: about collision-proofing a typo, not defending against an adversary — the API
#: binds to localhost and the operator is the machine's owner.
IDENTITY_LEN = 12
CONTEXT_LEN = 20


def _digest(payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def identity_digest(query_id: str, query_type: str) -> str:
    """The half of a snapshot id that ``/export`` can recompute for itself."""
    return _digest({"query_id": query_id, "query_type": query_type})[:IDENTITY_LEN]


def snapshot_id(
    *,
    query_id: str,
    query_type: str,
    query_vi: str = "",
    query_en: str = "",
    arms: Sequence[str] = (),
    k: int = 0,
    top: int = 0,
    chunking: str = "",
    ocr_provenance: Mapping[str, Any] | None = None,
) -> str:
    """Token identifying one search run, bound to the query it was run for."""
    payload = {
        "query_id": query_id,
        "query_type": query_type,
        "query_vi": query_vi,
        "query_en": query_en,
        "arms": sorted(arms),
        "k": k,
        "top": top,
        "chunking": chunking,
    }
    # Omission is intentional: every non-OCR call retains its exact legacy
    # snapshot bytes. A future OCR path must opt in with the complete contract.
    if ocr_provenance is not None:
        payload["ocr_provenance"] = canonical_ocr_provenance(ocr_provenance)
    context = _digest(payload)[:CONTEXT_LEN]
    return f"{identity_digest(query_id, query_type)}-{context}"


def matches_identity(snapshot: str, query_id: str, query_type: str) -> bool:
    """True when ``snapshot`` was issued for exactly this ``(query_id, type)``."""
    identity, separator, context = (snapshot or "").partition("-")
    if not separator or len(context) != CONTEXT_LEN:
        return False
    return identity == identity_digest(query_id, query_type)
