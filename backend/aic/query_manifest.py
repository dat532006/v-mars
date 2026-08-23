"""Build deterministic query manifests from BTC-issued query text files."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Sequence
from pathlib import Path

from backend.aic.atomic_io import atomic_write_text

QUERY_FILE_RE = re.compile(
    r"^query-(?:[A-Za-z0-9]+-)*[A-Za-z0-9]+-(?P<type>kis|qa|trake)\.txt$",
    re.IGNORECASE,
)
EVENT_LABEL_RE = re.compile(r"(?<![\w])E([1-9]\d*)(?![\w])")
MANIFEST_SCHEMA = "aic-query-manifest/v2"


def normalized_text_sha256(text: str) -> str:
    """SHA-256 after deterministic whitespace normalization."""
    normalized = " ".join(text.split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def package_sha256(files: list[tuple[Path, bytes]]) -> str:
    """Identity of sorted ``filename<TAB>file_sha256`` records."""
    records = [f"{path.name}\t{hashlib.sha256(raw).hexdigest()}" for path, raw in files]
    return hashlib.sha256("\n".join(records).encode("utf-8")).hexdigest()


def parse_n_events_overrides(values: list[str]) -> dict[str, int]:
    """Parse repeated ``QUERY_ID=N`` operator decisions."""
    overrides: dict[str, int] = {}
    for value in values:
        query_id, separator, raw_count = value.rpartition("=")
        if not separator or not query_id:
            raise ValueError(f"invalid --resolve-n-events {value!r}; expected QUERY_ID=N")
        try:
            count = int(raw_count)
        except ValueError:
            raise ValueError(
                f"invalid n_events in {value!r}; expected a positive integer"
            ) from None
        if count < 1:
            raise ValueError(f"invalid n_events in {value!r}; expected a positive integer")
        if query_id in overrides:
            raise ValueError(f"duplicate n_events override for {query_id!r}")
        overrides[query_id] = count
    return overrides


def build_query_manifest(
    query_dir: Path | str,
    *,
    n_events_overrides: dict[str, int] | None = None,
    context_event_query_ids: set[str] | None = None,
) -> list[dict[str, object]]:
    """Read a query package without mutating it and return manifest rows.

    TRAKE label counts are observations, not business decisions. Unless an
    explicit operator override is supplied, ``n_events`` remains null and the
    row is marked unresolved so every official validator fails closed.
    """
    source = Path(query_dir)
    if not source.is_dir():
        raise ValueError(f"query directory does not exist or is not a directory: {source}")
    paths = sorted(source.glob("*.txt"), key=lambda path: path.name.casefold())
    if not paths:
        raise ValueError(f"query directory contains no .txt files: {source}")

    loaded: list[tuple[Path, bytes]] = []
    for path in paths:
        try:
            loaded.append((path, path.read_bytes()))
        except OSError as exc:
            raise ValueError(f"cannot read query file {path}: {exc}") from exc
    return build_query_manifest_from_entries(
        loaded,
        n_events_overrides=n_events_overrides,
        context_event_query_ids=context_event_query_ids,
    )


def build_query_manifest_from_entries(
    entries: Sequence[tuple[Path | str, bytes]],
    *,
    n_events_overrides: dict[str, int] | None = None,
    context_event_query_ids: set[str] | None = None,
) -> list[dict[str, object]]:
    """Canonical manifest rows from already-read package entries.

    ZIP importers use this entrypoint so a count observed in ``E1``/``E2``
    labels cannot accidentally become the official ``n_events`` policy. It is
    the same implementation as :func:`build_query_manifest`, only without a
    requirement to extract the immutable source package to disk first.
    """
    if not entries:
        raise ValueError("query package contains no files")
    loaded = sorted(
        [(Path(path), bytes(raw)) for path, raw in entries],
        key=lambda item: item[0].name.casefold(),
    )
    parsed: list[tuple[Path, str, str, str]] = []
    seen_ids: set[str] = set()
    for path, raw in loaded:
        match = QUERY_FILE_RE.fullmatch(path.name)
        if match is None:
            raise ValueError(
                f"malformed query filename {path.name!r}; expected query-...-{{kis,qa,trake}}.txt"
            )
        query_id = path.stem
        identity = query_id.casefold()
        if identity in seen_ids:
            raise ValueError(f"duplicate query_id {query_id!r}")
        seen_ids.add(identity)
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(f"cannot read UTF-8 query file {path}: {exc}") from exc
        parsed.append((path, query_id, match.group("type").lower(), text))

    package_hash = package_sha256(loaded)
    overrides = n_events_overrides or {}
    context_events = context_event_query_ids or set()
    rows: list[dict[str, object]] = []
    for (path, raw), (_same_path, query_id, query_type, text) in zip(loaded, parsed, strict=True):
        row: dict[str, object] = {
            "schema": MANIFEST_SCHEMA,
            "query_id": query_id,
            "type": query_type,
            "source_filename": path.name,
            "source_sha256": hashlib.sha256(raw).hexdigest(),
            "source_normalized_sha256": normalized_text_sha256(text),
            "source_package_sha256": package_hash,
            "source_package_file_count": len(loaded),
        }
        if query_type == "trake":
            labels = sorted({int(value) for value in EVENT_LABEL_RE.findall(text)})
            if not labels:
                raise ValueError(f"{path.name}: TRAKE query has no E<n> labels")
            if labels != list(range(1, max(labels) + 1)):
                raise ValueError(f"{path.name}: TRAKE labels are not contiguous from E1: {labels}")
            resolved = overrides.get(query_id)
            context_is_event = query_id in context_events
            if context_is_event:
                first_label = EVENT_LABEL_RE.search(text)
                context = text[: first_label.start()].strip() if first_label else ""
                if not context:
                    raise ValueError(
                        f"{path.name}: context-is-event decision requires non-empty text before E1"
                    )
                expected = len(labels) + 1
                if resolved is None:
                    resolved = expected
                elif resolved != expected:
                    raise ValueError(
                        f"{path.name}: n_events override {resolved} conflicts with "
                        f"context + {len(labels)} labelled events ({expected})"
                    )
            row.update(
                {
                    "observed_event_labels": [f"E{value}" for value in labels],
                    "observed_n_events": len(labels),
                    "n_events": resolved,
                    "n_events_status": "resolved" if resolved is not None else "unresolved",
                }
            )
            if context_is_event:
                row["context_is_event"] = True
        elif query_id in overrides:
            raise ValueError(f"n_events override supplied for non-TRAKE query {query_id!r}")
        elif query_id in context_events:
            raise ValueError(f"context-is-event supplied for non-TRAKE query {query_id!r}")
        rows.append(row)

    unknown = sorted(set(overrides) - {str(row["query_id"]) for row in rows})
    if unknown:
        raise ValueError(f"n_events override refers to unknown query_id(s): {unknown}")
    unknown_context = sorted(context_events - {str(row["query_id"]) for row in rows})
    if unknown_context:
        raise ValueError(f"context-is-event refers to unknown query_id(s): {unknown_context}")
    return rows


def write_query_manifest(rows: list[dict[str, object]], output: Path | str) -> None:
    """Atomically write deterministic UTF-8 JSONL manifest rows."""
    with atomic_write_text(output) as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
