"""Build deterministic query manifests from BTC-issued query text files."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from pathlib import Path

from backend.aic.atomic_io import atomic_write_text

QUERY_FILE_RE = re.compile(
    r"^query-(?:[A-Za-z0-9]+-)*[A-Za-z0-9]+-(?P<type>kis|qa|trake)\.txt$",
    re.IGNORECASE,
)
EVENT_LABEL_RE = re.compile(r"(?<![\w])E([1-9]\d*)(?![\w])")
MANIFEST_SCHEMA = "aic-query-manifest/v2"
BTC_TRAKE_AUTHORITY_SCHEMA = "btc-trake-authority-amendment-manifest-v1"
DEFAULT_BTC_TRAKE_AUTHORITY_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "eval"
    / "aic_btc_trake_authority_amendments_v1.json"
)
REQUIRED_BTC_TRAKE_AUTHORITY_QUERY_IDS = frozenset({"query-p1-16-trake"})

_AUTHORITY_TOP_LEVEL_FIELDS = frozenset(
    {"schema_version", "authority_schema_version", "amendments", "canonical_digest"}
)
_AUTHORITY_AMENDMENT_FIELDS = frozenset(
    {
        "amendment_id",
        "query_id",
        "task_type",
        "authority_source_type",
        "received_date",
        "question_verbatim",
        "answer_verbatim",
        "source_filename",
        "source_sha256",
        "source_normalized_sha256",
        "observed_event_labels",
        "observed_n_events",
        "prior_current_policy",
        "historical_contest_assumption",
        "authoritative_n_events",
        "required_frame_id_count",
        "scope",
        "non_scope",
        "supersedes",
    }
)
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def normalized_text_sha256(text: str) -> str:
    """SHA-256 after deterministic whitespace normalization."""
    normalized = " ".join(text.split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def package_sha256(files: list[tuple[Path, bytes]]) -> str:
    """Identity of sorted ``filename<TAB>file_sha256`` records."""
    records = [f"{path.name}\t{hashlib.sha256(raw).hexdigest()}" for path, raw in files]
    return hashlib.sha256("\n".join(records).encode("utf-8")).hexdigest()


def _canonical_json_bytes(value: object) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def _reject_duplicate_json_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def _reject_non_finite_json(value: str) -> None:
    raise ValueError(f"non-finite JSON number {value!r} is forbidden")


def _positive_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def _exact_fields(value: Mapping[str, object], expected: frozenset[str], *, where: str) -> None:
    actual = set(value)
    if actual != expected:
        missing = sorted(expected - actual)
        unknown = sorted(actual - expected)
        raise ValueError(f"{where} fields differ (missing={missing}, unknown={unknown})")


def load_btc_trake_authority_amendments(
    path: Path | str = DEFAULT_BTC_TRAKE_AUTHORITY_PATH,
) -> dict[str, dict[str, object]]:
    """Load the canonical, source-bound BTC TRAKE authority artifact.

    The artifact owns cardinality only for explicitly gated current-year query
    identities. It is exact-byte canonical and self-digesting; malformed,
    duplicated, mismatched, or non-canonical content is never treated as a
    best-effort hint.
    """
    authority_path = Path(path)
    try:
        raw = authority_path.read_bytes()
    except OSError as exc:
        raise ValueError(f"BTC_TRAKE_AUTHORITY: cannot read {authority_path}: {exc}") from exc
    if raw.startswith(b"\xef\xbb\xbf"):
        raise ValueError("BTC_TRAKE_AUTHORITY: UTF-8 BOM is forbidden")
    try:
        document = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_reject_duplicate_json_keys,
            parse_constant=_reject_non_finite_json,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise ValueError(f"BTC_TRAKE_AUTHORITY: invalid JSON: {exc}") from exc
    if not isinstance(document, dict):
        raise ValueError("BTC_TRAKE_AUTHORITY: top level must be an object")
    _exact_fields(document, _AUTHORITY_TOP_LEVEL_FIELDS, where="BTC_TRAKE_AUTHORITY")
    if document["schema_version"] != 1:
        raise ValueError("BTC_TRAKE_AUTHORITY: schema_version must be 1")
    if document["authority_schema_version"] != BTC_TRAKE_AUTHORITY_SCHEMA:
        raise ValueError("BTC_TRAKE_AUTHORITY: authority_schema_version is unsupported")
    supplied_digest = document["canonical_digest"]
    if not isinstance(supplied_digest, str) or not _SHA256_RE.fullmatch(supplied_digest):
        raise ValueError("BTC_TRAKE_AUTHORITY: canonical_digest must be lowercase SHA-256")
    authority_core = {key: value for key, value in document.items() if key != "canonical_digest"}
    recomputed_digest = hashlib.sha256(_canonical_json_bytes(authority_core)).hexdigest()
    if supplied_digest != recomputed_digest:
        raise ValueError(
            "BTC_TRAKE_AUTHORITY: canonical_digest mismatch "
            f"(expected {recomputed_digest}, got {supplied_digest})"
        )
    if raw != _canonical_json_bytes(document):
        raise ValueError(
            "BTC_TRAKE_AUTHORITY: artifact bytes must be canonical UTF-8 JSON "
            "without BOM or trailing newline"
        )

    amendments = document["amendments"]
    if not isinstance(amendments, list) or not amendments:
        raise ValueError("BTC_TRAKE_AUTHORITY: amendments must be a non-empty list")
    by_query: dict[str, dict[str, object]] = {}
    amendment_ids: set[str] = set()
    for index, amendment in enumerate(amendments):
        where = f"BTC_TRAKE_AUTHORITY.amendments[{index}]"
        if not isinstance(amendment, dict):
            raise ValueError(f"{where} must be an object")
        _exact_fields(amendment, _AUTHORITY_AMENDMENT_FIELDS, where=where)
        amendment_id = amendment["amendment_id"]
        query_id = amendment["query_id"]
        if not isinstance(amendment_id, str) or not amendment_id:
            raise ValueError(f"{where}.amendment_id must be a non-empty string")
        if amendment_id in amendment_ids:
            raise ValueError(f"BTC_TRAKE_AUTHORITY: duplicate amendment_id {amendment_id!r}")
        amendment_ids.add(amendment_id)
        if not isinstance(query_id, str) or not query_id:
            raise ValueError(f"{where}.query_id must be a non-empty string")
        if query_id in by_query:
            raise ValueError(f"BTC_TRAKE_AUTHORITY: conflicting duplicate query_id {query_id!r}")
        if amendment["task_type"] != "trake":
            raise ValueError(f"{where}.task_type must be 'trake'")
        if amendment["authority_source_type"] != "official_btc_clarification":
            raise ValueError(f"{where}.authority_source_type must be 'official_btc_clarification'")
        for field in ("received_date", "question_verbatim", "answer_verbatim", "scope"):
            if not isinstance(amendment[field], str) or not amendment[field]:
                raise ValueError(f"{where}.{field} must be a non-empty string")
        source_filename = amendment["source_filename"]
        if (
            not isinstance(source_filename, str)
            or Path(source_filename).name != source_filename
            or not source_filename.lower().endswith(".txt")
        ):
            raise ValueError(f"{where}.source_filename must be one .txt basename")
        for field in ("source_sha256", "source_normalized_sha256"):
            value = amendment[field]
            if not isinstance(value, str) or not _SHA256_RE.fullmatch(value):
                raise ValueError(f"{where}.{field} must be lowercase SHA-256")
        labels = amendment["observed_event_labels"]
        if (
            not isinstance(labels, list)
            or not labels
            or labels != [f"E{value}" for value in range(1, len(labels) + 1)]
        ):
            raise ValueError(f"{where}.observed_event_labels must be contiguous from E1")
        for field in (
            "observed_n_events",
            "historical_contest_assumption",
            "authoritative_n_events",
            "required_frame_id_count",
        ):
            if not _positive_int(amendment[field]):
                raise ValueError(f"{where}.{field} must be a positive integer")
        if amendment["observed_n_events"] != len(labels):
            raise ValueError(f"{where}.observed_n_events does not match labels")
        if amendment["authoritative_n_events"] != amendment["required_frame_id_count"]:
            raise ValueError(f"{where}.authoritative_n_events must equal required_frame_id_count")
        if amendment["authoritative_n_events"] != amendment["observed_n_events"]:
            raise ValueError(f"{where}.authoritative_n_events does not match source events")
        if amendment["prior_current_policy"] != "unresolved":
            raise ValueError(f"{where}.prior_current_policy must be 'unresolved'")
        for field in ("non_scope", "supersedes"):
            values = amendment[field]
            if (
                not isinstance(values, list)
                or not values
                or any(not isinstance(value, str) or not value for value in values)
                or len(set(values)) != len(values)
            ):
                raise ValueError(f"{where}.{field} must be unique non-empty strings")
        by_query[query_id] = dict(amendment)
    return by_query


def apply_btc_trake_authority_amendments(
    rows: Sequence[Mapping[str, object]],
    *,
    authority_path: Path | str | None = None,
    explicit_n_events_overrides: Mapping[str, int] | None = None,
    explicit_context_event_query_ids: set[str] | None = None,
) -> list[dict[str, object]]:
    """Return effective manifest rows after the exact current-year overlay.

    The checked-in and run manifests retain historical bytes. The effective
    view supersedes only the exact source-bound q16 row, and a missing or
    invalid authority artifact stops every current path that encounters it.
    """
    effective = [dict(row) for row in rows]
    present = {str(row.get("query_id", "")) for row in effective}
    gated = present & REQUIRED_BTC_TRAKE_AUTHORITY_QUERY_IDS
    if not gated:
        return effective
    amendments = load_btc_trake_authority_amendments(
        DEFAULT_BTC_TRAKE_AUTHORITY_PATH if authority_path is None else authority_path
    )
    missing = sorted(gated - set(amendments))
    if missing:
        raise ValueError(f"BTC_TRAKE_AUTHORITY: required query amendment(s) missing: {missing}")
    explicit_overrides = explicit_n_events_overrides or {}
    explicit_context = explicit_context_event_query_ids or set()
    for row in effective:
        query_id = str(row.get("query_id", ""))
        amendment = amendments.get(query_id)
        if amendment is None or query_id not in gated:
            continue
        expected_n_events = int(amendment["authoritative_n_events"])
        if query_id in explicit_overrides and explicit_overrides[query_id] != expected_n_events:
            raise ValueError(
                f"BTC_TRAKE_AUTHORITY: explicit n_events override for {query_id!r} "
                f"conflicts with authoritative {expected_n_events}"
            )
        if query_id in explicit_context:
            raise ValueError(
                f"BTC_TRAKE_AUTHORITY: context-is-event for {query_id!r} is superseded; "
                "the exact source has three labelled submission events"
            )
        if row.get("type") != amendment["task_type"]:
            raise ValueError(f"BTC_TRAKE_AUTHORITY: {query_id}: task type mismatch")
        identity_fields = (
            "source_filename",
            "source_sha256",
            "source_normalized_sha256",
            "observed_event_labels",
            "observed_n_events",
        )
        mismatched = [field for field in identity_fields if row.get(field) != amendment[field]]
        if mismatched:
            raise ValueError(
                f"BTC_TRAKE_AUTHORITY: {query_id}: source identity mismatch in {mismatched}"
            )
        prior_value = row.get("n_events")
        allowed_prior_values = {
            None,
            int(amendment["historical_contest_assumption"]),
            expected_n_events,
        }
        if prior_value not in allowed_prior_values:
            raise ValueError(
                f"BTC_TRAKE_AUTHORITY: {query_id}: conflicting prior n_events={prior_value!r}"
            )
        row.pop("context_is_event", None)
        row.update(
            {
                "n_events": expected_n_events,
                "n_events_status": "resolved",
                "required_frame_id_count": int(amendment["required_frame_id_count"]),
                "n_events_authority_amendment_id": amendment["amendment_id"],
                "n_events_authority_source": amendment["authority_source_type"],
                "n_events_authority_received_date": amendment["received_date"],
                "historical_contest_assumption": int(amendment["historical_contest_assumption"]),
                "historical_contest_assumption_status": "superseded",
            }
        )
    return effective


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
    authority_path: Path | str | None = None,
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
        authority_path=authority_path,
    )


def build_query_manifest_from_entries(
    entries: Sequence[tuple[Path | str, bytes]],
    *,
    n_events_overrides: dict[str, int] | None = None,
    context_event_query_ids: set[str] | None = None,
    authority_path: Path | str | None = None,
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
    return apply_btc_trake_authority_amendments(
        rows,
        authority_path=authority_path,
        explicit_n_events_overrides=overrides,
        explicit_context_event_query_ids=context_events,
    )


def write_query_manifest(rows: list[dict[str, object]], output: Path | str) -> None:
    """Atomically write deterministic UTF-8 JSONL manifest rows."""
    with atomic_write_text(output) as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
