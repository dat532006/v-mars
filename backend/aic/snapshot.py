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
from collections.abc import Sequence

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
) -> str:
    """Token identifying one search run, bound to the query it was run for."""
    context = _digest(
        {
            "query_id": query_id,
            "query_type": query_type,
            "query_vi": query_vi,
            "query_en": query_en,
            "arms": sorted(arms),
            "k": k,
            "top": top,
            "chunking": chunking,
        }
    )[:CONTEXT_LEN]
    return f"{identity_digest(query_id, query_type)}-{context}"


def matches_identity(snapshot: str, query_id: str, query_type: str) -> bool:
    """True when ``snapshot`` was issued for exactly this ``(query_id, type)``."""
    identity, separator, context = (snapshot or "").partition("-")
    if not separator or len(context) != CONTEXT_LEN:
        return False
    return identity == identity_digest(query_id, query_type)


#: First character of the context half of a **pinned** snapshot id. Not a hex
#: digit on purpose: a ``/search`` context is 20 hex characters, so this one
#: character tells the two apart with no server-side lookup, while keeping the
#: overall shape (and therefore ``matches_identity``) exactly as it was.
PINNED_MARKER = "p"


def pinned_snapshot_id(*, query_id: str, query_type: str, source_sha256: str, top: int = 0) -> str:
    """Token for a ranking **pinned from a file** rather than searched for.

    The context half is bound to the *source artifact*, not to a query text: two
    pins of the same CSV are the same review session, and a pin of a re-run CSV
    is a different one. That is the property ``/export`` needs in order to
    refuse a ranking whose source has changed underneath it.

    ``identity_digest`` is untouched — it is the half ``/export`` recomputes,
    and changing it would invalidate every list an operator is part-way through.
    """
    context = _digest(
        {
            "pinned": True,
            "query_id": query_id,
            "query_type": query_type,
            "source_sha256": source_sha256,
            "top": top,
        }
    )[: CONTEXT_LEN - len(PINNED_MARKER)]
    return f"{identity_digest(query_id, query_type)}-{PINNED_MARKER}{context}"


def is_pinned_snapshot(snapshot: str) -> bool:
    """True when this token was issued by pinning a file, not by ``/search``."""
    _identity, separator, context = (snapshot or "").partition("-")
    return bool(separator) and context.startswith(PINNED_MARKER)
