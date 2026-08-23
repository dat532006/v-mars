"""Turning BTC's ``query-<id>-<type>.txt`` files into workspace queries.

Two ways a query gets into the Round Workspace, and they must end up at the
same place: an operator pastes the text, or they drop the ``.txt`` files BTC
shipped. This module is the second one. The first needs no parsing at all.

**Nothing here is new parsing.** ``scripts/aic_import_btc_package.py`` already
reads this exact package shape for the offline manifest path, and
``scripts/aic_import_btc_real.py`` owns the event splitter that was validated
against real BTC TRAKE bodies. Both are imported rather than reimplemented — a
second parser for one file format is a second thing to be wrong, and the two
would disagree on the day the format surprises us. What this module adds is the
part an interactive import needs and a batch script does not:

* **per-file verdicts instead of ``SystemExit``.** The CLI importer refuses the
  whole package on the first bad file, which is right for building a manifest.
  An operator dropping 24 files at 2 a.m. needs the other 23 imported and the
  one failure named, so every failure here is a value, not an exception.
* **stricter TRAKE validation.** ``parse_events`` preserves BTC's labels
  verbatim and deliberately does not use them as indices, because the 2025
  sheets really did label two moments ``E2``. For an *import* that becomes the
  tuple width of a submission, that tolerance is the wrong default: a duplicate
  or skipped index means the event list on screen would not be the event list
  BTC wrote, and the operator must see that rather than inherit a silently
  renumbered tuple. So the labels are checked to be ``1..n`` exactly once each,
  and a body that fails is refused with its reason.

Every refusal has a machine-readable ``code`` so the preview table can group
them and the UI never has to match on prose.
"""

from __future__ import annotations

import hashlib
import re
import sys
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:  # pragma: no cover - import bootstrap
    sys.path.insert(0, str(REPO_ROOT))

from scripts.aic_import_btc_real import _collapse, parse_events  # noqa: E402

#: BTC's filename convention, byte-identical to the one the package importer
#: uses: ``query-<id>-<type>.txt`` with ``<id>`` unconstrained. Round 1 alone
#: ships both bare numbers and phase-prefixed ids (``query-p1-5-kis.txt``), so
#: only the trailing ``-<type>.txt`` is structural. Deliberately **not**
#: anchored on ``p1``: a phase-2 package must import without a code change.
NAME_RE = re.compile(r"^(?P<stem>.+?)-(?P<type>kis|qa|trake)\.txt$", re.IGNORECASE)

#: Same ceiling the search request enforces, repeated here so a malformed file
#: is refused at intake rather than at the first search.
MAX_TRAKE_EVENTS = 12

#: Refusal codes. The UI groups the preview table by these, so they are part of
#: the contract with the frontend and are not to be reworded casually.
INVALID_EXTENSION = "INVALID_EXTENSION"
INVALID_FILENAME = "INVALID_FILENAME"
UNKNOWN_QUERY_TYPE = "UNKNOWN_QUERY_TYPE"
EMPTY_QUERY = "EMPTY_QUERY"
MALFORMED_TRAKE = "MALFORMED_TRAKE"
ENCODING_ERROR = "ENCODING_ERROR"
TOO_MANY_EVENTS = "TOO_MANY_EVENTS"


@dataclass(frozen=True)
class ParsedQuery:
    """One query file that parsed cleanly. Not yet in any workspace."""

    filename: str
    query_id: str
    query_type: str
    #: Verbatim file contents, newlines and all. Immutable once saved.
    btc_source_text: str
    #: sha256 of the *bytes on disk*, not of the decoded text — this is the
    #: lineage value that goes into ``AicExportQuery.source_sha256``.
    btc_source_sha256: str
    #: One-line search text. For TRAKE this is the context line (may be empty).
    search_text_vi: str
    #: TRAKE only: the event bodies in order. Empty for KIS/Q&A.
    events: list[str] = field(default_factory=list)

    @property
    def n_events(self) -> int:
        return len(self.events)


@dataclass(frozen=True)
class RejectedQuery:
    """One query file that did not parse. Never silently dropped."""

    filename: str
    code: str
    message: str
    #: Filled in when the filename parsed but the body did not, so the preview
    #: table can still show which query the operator is losing.
    query_id: str = ""
    query_type: str = ""


def parse_filename(filename: str) -> tuple[str, str]:
    """``(query_id, query_type)`` for one BTC filename.

    ``query_id`` is the **whole stem including the type suffix**
    (``query-p1-2-kis``), matching what ``scripts/aic_import_btc_package.py``
    writes into the manifest. That is not cosmetic: the packer's filename bridge
    resolves a manifest id to BTC's own CSV name by trying ``query_id + ".csv"``
    first, and a 2026 phase-prefixed id cannot be paired by number at all
    (``query_number`` cannot parse it). Choosing any shorter id here would
    reintroduce exactly the mismatch that bridge exists to close.

    Raises :class:`ValueError` with a refusal code prefix rather than guessing.
    """
    name = Path(filename).name
    if not name.lower().endswith(".txt"):
        raise ValueError(f"{INVALID_EXTENSION}: {name!r} is not a .txt file")
    match = NAME_RE.match(name)
    if not match:
        # Two different failures wear the same shape here, and the operator
        # needs to be told which: a file that ends in *some* ``-word.txt`` we do
        # not know, versus a file with no type suffix at all.
        tail = re.search(r"-([A-Za-z0-9_]+)\.txt$", name, re.IGNORECASE)
        if tail:
            raise ValueError(
                f"{UNKNOWN_QUERY_TYPE}: {name!r} ends in -{tail.group(1)}.txt; "
                f"the official types are kis, qa, trake"
            )
        raise ValueError(
            f"{INVALID_FILENAME}: {name!r} does not match query-<id>-<type>.txt — "
            f"refusing to guess a query id or a type"
        )
    stem = match.group("stem")
    qtype = match.group("type").lower()
    if not stem.strip():
        raise ValueError(f"{INVALID_FILENAME}: {name!r} has an empty query id")
    return f"{stem}-{qtype}", qtype


def _decode(raw: bytes) -> str:
    """UTF-8 or nothing.

    A Vietnamese query decoded with a replacement character is not a slightly
    damaged query, it is a different query — and it would travel all the way
    into the search vector looking perfectly normal. There is no lossy fallback
    here on purpose.
    """
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{ENCODING_ERROR}: not valid UTF-8 ({exc})") from None
    return text.lstrip("﻿")


def _parse_trake_events(text: str, *, filename: str) -> tuple[str, list[str]]:
    """``(context, events)`` with the indices checked to be ``1..n``.

    ``parse_events`` keeps BTC's labels as written; this adds the contiguity
    rule an imported tuple needs. Nothing is renumbered: a body whose labels
    are ``E1, E3`` is refused, not quietly turned into a 2-event query, because
    the second reading loses a moment the operator would never be told about.
    """
    context, events, labels = parse_events(text)
    if not events:
        raise ValueError(
            f"{MALFORMED_TRAKE}: {filename!r} has no `E<n>:` event lines — "
            f"a TRAKE query is a sequence of moments"
        )
    if len(events) > MAX_TRAKE_EVENTS:
        raise ValueError(
            f"{TOO_MANY_EVENTS}: {filename!r} declares {len(events)} events, "
            f"over the ceiling of {MAX_TRAKE_EVENTS}"
        )
    numbers = [int(label[1:]) for label in labels]
    expected = list(range(1, len(numbers) + 1))
    if numbers != expected:
        duplicated = sorted({n for n in numbers if numbers.count(n) > 1})
        if duplicated:
            detail = f"labels {','.join(labels)} repeat E{duplicated[0]}"
        else:
            missing = sorted(set(expected) - set(numbers))
            detail = (
                f"labels {','.join(labels)} skip E{missing[0]}"
                if missing
                else f"labels {','.join(labels)} are not in order"
            )
        raise ValueError(
            f"{MALFORMED_TRAKE}: {filename!r} — {detail}. Expected E1…E{len(numbers)} "
            f"exactly once each; nothing is renumbered automatically."
        )
    empty = [labels[i] for i, body in enumerate(events) if not body.strip()]
    if empty:
        raise ValueError(f"{MALFORMED_TRAKE}: {filename!r} — {', '.join(empty)} has no description")
    return context, events


def parse_query_file(filename: str, raw: bytes) -> ParsedQuery:
    """One file → one query, or :class:`ValueError` carrying a refusal code."""
    query_id, qtype = parse_filename(filename)
    text = _decode(raw)
    if not text.strip():
        raise ValueError(f"{EMPTY_QUERY}: {Path(filename).name!r} is empty")

    digest = hashlib.sha256(raw).hexdigest()
    if qtype == "trake":
        context, events = _parse_trake_events(text, filename=Path(filename).name)
        return ParsedQuery(
            filename=Path(filename).name,
            query_id=query_id,
            query_type=qtype,
            btc_source_text=text,
            btc_source_sha256=digest,
            # May be empty: two of the three real 2026 TRAKE files open with a
            # context line ("Đoạn video múa lân…"), one starts straight at E1.
            search_text_vi=context,
            events=events,
        )
    collapsed = _collapse(text)
    if not collapsed:
        raise ValueError(f"{EMPTY_QUERY}: {Path(filename).name!r} has no query text")
    return ParsedQuery(
        filename=Path(filename).name,
        query_id=query_id,
        query_type=qtype,
        btc_source_text=text,
        btc_source_sha256=digest,
        search_text_vi=collapsed,
    )


def apply_manifest_event_policy(
    query: ParsedQuery, manifest_row: Mapping[str, object] | None
) -> ParsedQuery:
    """Apply an explicit official context-as-event decision to one parsed query.

    The BTC bytes remain immutable. The policy is applied only when the
    manifest row names the same source SHA, so a different file reusing the
    query id cannot inherit a round-specific event decision.
    """
    if not manifest_row or manifest_row.get("context_is_event") is not True:
        return query
    if query.query_type != "trake":
        raise ValueError("MANIFEST_POLICY: context_is_event is only valid for TRAKE")
    source_sha256 = str(manifest_row.get("source_sha256") or "")
    if source_sha256 and source_sha256 != query.btc_source_sha256:
        return query
    context = query.search_text_vi.strip()
    if not context:
        raise ValueError("MANIFEST_POLICY: context_is_event requires non-empty context text")
    expected = manifest_row.get("n_events")
    if not isinstance(expected, int) or expected < 1:
        raise ValueError("MANIFEST_POLICY: context_is_event requires resolved n_events")
    if expected == query.n_events and query.events and query.events[0] == context:
        return query
    if expected != query.n_events + 1:
        raise ValueError(
            "MANIFEST_POLICY: resolved n_events does not equal context + labelled events"
        )
    return replace(query, events=[context, *query.events])


def _code_of(message: str) -> str:
    head = message.split(":", 1)[0]
    return head if head.isupper() and head.replace("_", "").isalpha() else INVALID_FILENAME


def parse_many(files: list[tuple[str, bytes]]) -> tuple[list[ParsedQuery], list[RejectedQuery]]:
    """Parse a whole drop. Every file gets a verdict; none is skipped silently.

    Duplicates *within one drop* are refused here (the later file loses, and is
    named). Duplicates against queries already in the workspace are a different
    question with a different answer — replace, keep, or cancel — and belong to
    the workspace, which is the only thing that knows whether the existing query
    is already locked.
    """
    parsed: list[ParsedQuery] = []
    rejected: list[RejectedQuery] = []
    seen: dict[str, str] = {}
    for filename, raw in files:
        try:
            query = parse_query_file(filename, raw)
        except ValueError as exc:
            message = str(exc)
            rejected.append(
                RejectedQuery(
                    filename=Path(filename).name,
                    code=_code_of(message),
                    message=message.split(": ", 1)[-1] if ": " in message else message,
                )
            )
            continue
        if query.query_id in seen:
            rejected.append(
                RejectedQuery(
                    filename=query.filename,
                    code="DUPLICATE_IN_DROP",
                    message=(
                        f"{seen[query.query_id]!r} in this same drop already claims "
                        f"query id {query.query_id!r}"
                    ),
                    query_id=query.query_id,
                    query_type=query.query_type,
                )
            )
            continue
        seen[query.query_id] = query.filename
        parsed.append(query)
    return parsed, rejected
