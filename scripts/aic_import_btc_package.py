"""Import a 2026-shaped BTC query package into eval JSONL + a manifest.

BTC's 2026 packages are shaped nothing like the 2025 sheets
``aic_import_btc_real.py`` reads: instead of three ``.txt`` files (R1/R2/R3)
each holding dozens of questions cut apart by a ``"N/"`` head, each round
ships **one flat ``.txt`` file per query** — confirmed against the round-1
rehearsal package (``THUNGHIEM-bo-de-thi.zip``, 24 entries, no subfolders),
named ``query-<id>-<kis|qa|trake>.txt`` where ``<id>`` is not guaranteed to be
a bare number (round 1's own ids carry a phase prefix and skip numbers:
``query-p1-5-kis.txt``, ``query-p1-25-kis.txt`` with no 3). Reusing
``aic_import_btc_real``'s question-splitting parser here would be wrong on
both counts — there is nothing to split, and the type is not inferred from
wording, it is *given* in the filename.

What this script does *not* do, matching the sibling importer's own rule:

* it never rewrites a query. ``raw`` is the file's content byte-for-byte
  (only the read encoding is decided); ``query_vi`` is a whitespace-collapsed
  view next to it, never a replacement;
* it never invents a type. The suffix on the filename BTC chose is the type;
  an unrecognised suffix is refused rather than guessed at;
* it never coerces a total. There is no known-correct count for a 2026 round
  (see ``docs/Competition/aic2026_official_rules_digest.md`` §5.2 — the count
  rose 25/30/35 across the three 2025 rounds and 2026's own numbers are
  unconfirmed) — this script prints what it parsed, so the operator sets
  ``AIC_EXPECTED_QUERIES`` from a measurement, not a memory.

The manifest this writes is exactly what ``scripts/aic_pack_submission.py
--query-files`` and ``scripts/validate_submission.py --query-files`` expect:
``query_id`` here equals the query file's own stem, so the packer's filename
bridge (``query_id + ".csv"``) lines up with BTC's own filename with no
numeric translation in between — see ``backend/aic/submission.py``'s and
``scripts/validate_submission.py``'s module docstrings for why that number
translation cannot even be made to work for a phase-prefixed id.

Usage::

    py scripts/aic_import_btc_package.py runs/thunghiem_p1/btc_pkg \\
        --out-queries runs/thunghiem_p1/queries.jsonl \\
        --out-manifest runs/thunghiem_p1/manifest.jsonl

    py scripts/aic_import_btc_package.py THUNGHIEM-bo-de-thi.zip \\
        --out-queries runs/thunghiem_p1/queries.jsonl \\
        --out-manifest runs/thunghiem_p1/manifest.jsonl
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path
from typing import Callable

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from backend.aic.console import ensure_utf8_console  # noqa: E402
from backend.aic.query_manifest import (  # noqa: E402
    build_query_manifest_from_entries,
    parse_n_events_overrides,
    write_query_manifest,
)

# See console.ensure_utf8_console's docstring: the per-type audit below prints
# Vietnamese query text, which crashes a legacy-codepage console.
ensure_utf8_console()

# Reused, not reimplemented: this is the same event-splitting logic the 2025
# importer already validated against real BTC TRAKE bodies (E1:/E2:/... heads,
# ``(?m)`` line-anchored so it does not fire on stray "E1:" inside prose).
from scripts.aic_import_btc_real import parse_events  # noqa: E402

#: BTC's filename convention: ``query-<id>-<type>.txt``, ``<id>`` unconstrained
#: (round 1 alone has both bare numbers and phase-prefixed ones). Only the
#: trailing ``-<type>.txt`` is structural; the id is "everything before it".
NAME_RE = re.compile(r"^(?P<stem>.+)-(?P<type>kis|qa|trake)\.txt$")


def _load_entries(source: Path) -> list[tuple[str, bytes]]:
    """``[(filename, raw_bytes), ...]`` for every ``.txt`` in a dir or a zip.

    Both shapes have been seen from BTC directly: the rehearsal round's own
    download button (``/app/rounds/<n>/download/``) serves a flat zip; an
    operator who already unzipped it points here at the directory instead.
    Either way the entries are flat — no subfolders, matching the one real zip
    inspected so far.
    """
    if source.is_dir():
        entries = [
            (p.name, p.read_bytes())
            for p in sorted(source.iterdir())
            if p.is_file() and p.suffix.lower() == ".txt"
        ]
    elif source.is_file() and source.suffix.lower() == ".zip":
        with zipfile.ZipFile(source) as archive:
            entries = [
                (Path(info.filename).name, archive.read(info.filename))
                for info in sorted(archive.infolist(), key=lambda i: i.filename)
                if not info.is_dir() and info.filename.lower().endswith(".txt")
            ]
    else:
        raise SystemExit(f"[import] {source}: expected a directory or a .zip file")
    if not entries:
        raise SystemExit(f"[import] {source}: no .txt query files found")
    return entries


Translator = Callable[[list[str]], list[str]]

DIAGNOSTIC_MANIFEST_SCHEMA = "aic-query-import-diagnostic/v1"


def _attach_translations(rows: list[dict], translator: Translator) -> None:
    """Translate every query and TRAKE event in one model call, fail closed."""
    texts: list[str] = []
    destinations: list[tuple[dict, str, int | None]] = []
    for row in rows:
        texts.append(row["query_vi"])
        destinations.append((row, "query_en", None))
        for index, event in enumerate(row.get("events_vi", [])):
            texts.append(event)
            destinations.append((row, "events_en", index))

    translated = translator(texts)
    if len(translated) != len(texts):
        raise SystemExit(
            f"[import] translator returned {len(translated)} texts for {len(texts)} inputs"
        )
    cleaned = [str(text).strip() for text in translated]
    missing = [index for index, text in enumerate(cleaned) if not text]
    if missing:
        raise SystemExit(f"[import] translator returned empty text at position(s) {missing[:5]}")

    for text, (row, field, index) in zip(cleaned, destinations, strict=True):
        if index is None:
            row[field] = text
        else:
            row.setdefault(field, []).append(text)


def build_rows(
    source: Path,
    *,
    translator: Translator | None = None,
    context_event_query_ids: set[str] | None = None,
) -> list[dict]:
    return _build_rows(
        _load_entries(source),
        translator=translator,
        context_event_query_ids=context_event_query_ids,
    )


def _build_rows(
    entries: list[tuple[str, bytes]],
    *,
    translator: Translator | None = None,
    context_event_query_ids: set[str] | None = None,
) -> list[dict]:
    rows: list[dict] = []
    seen_stems: dict[str, str] = {}
    for filename, raw in entries:
        match = NAME_RE.match(filename)
        if not match:
            raise SystemExit(
                f"[import] {filename}: does not match query-<id>-{{kis,qa,trake}}.txt "
                "-- unrecognised suffix, refusing to guess a type"
            )
        stem = match.group("stem") + "-" + match.group("type")
        qtype = match.group("type")
        if stem in seen_stems:
            raise SystemExit(
                f"[import] two source files both produce id {stem!r}: "
                f"{seen_stems[stem]!r} and {filename!r}"
            )
        seen_stems[stem] = filename

        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise SystemExit(f"[import] {filename}: not valid UTF-8: {exc}") from None
        if text.startswith("﻿"):
            text = text.lstrip("﻿")

        row: dict = {
            "id": stem,
            "type": qtype,
            # T6.1: preserve BTC's Vietnamese byte-for-byte after UTF-8 decode.
            # Retrieval strips at its own boundary; the importer is evidence.
            "query_vi": text,
            "raw": text,
            "source": filename,
            "source_sha256": hashlib.sha256(raw).hexdigest(),
            "provenance": "btc_package_2026",
        }
        if qtype == "trake":
            context, events, labels = parse_events(text)
            if not events:
                raise SystemExit(f"[import] {filename}: TRAKE file has no E<n> event heads")
            row["context_vi"] = context
            row["events_vi"] = events
            row["event_labels"] = labels
            if len(set(labels)) != len(labels):
                row["notes"] = [
                    f"BTC labelled two moments the same ({','.join(labels)}); "
                    "kept verbatim, order is the order on the sheet"
                ]
        rows.append(row)
    context_events = context_event_query_ids or set()
    by_id = {str(row["id"]): row for row in rows}
    unknown = sorted(context_events - set(by_id))
    if unknown:
        raise ValueError(f"context-is-event refers to unknown query_id(s): {unknown}")
    for query_id in sorted(context_events):
        row = by_id[query_id]
        if row["type"] != "trake":
            raise ValueError(f"context-is-event supplied for non-TRAKE query {query_id!r}")
        context = str(row.get("context_vi") or "").strip()
        if not context:
            raise ValueError(f"{query_id}: context-is-event requires non-empty context text")
        row["context_is_event"] = True
        row["events_vi"] = [context, *row["events_vi"]]
    if translator is not None:
        _attach_translations(rows, translator)
        for query_id in context_events:
            by_id[query_id]["context_en"] = by_id[query_id]["events_en"][0]
    return rows


def _diagnostic_manifest(rows: list[dict], problem: str) -> list[dict[str, object]]:
    """Non-official evidence for a package the canonical generator rejects."""
    manifest: list[dict[str, object]] = []
    for row in rows:
        entry: dict[str, object] = {
            "schema": DIAGNOSTIC_MANIFEST_SCHEMA,
            "official_source_of_truth": False,
            "diagnostic_reason": problem,
            "query_id": row["id"],
            "type": row["type"],
            "source_filename": row["source"],
            "source_sha256": row["source_sha256"],
        }
        if row["type"] == "trake":
            entry.update(
                {
                    "observed_event_labels": list(row.get("event_labels", [])),
                    "observed_n_events": len(row.get("event_labels", [])),
                    "n_events": None,
                    "n_events_status": "unresolved",
                }
            )
        manifest.append(entry)
    return manifest


def _translator(model: str, device: str, beams: int) -> Translator:
    """Build the existing local translator only when ``--translate`` is set."""
    from backend.aic.translate import BACKENDS, resolve_device

    resolved = resolve_device(device)
    backend = BACKENDS[model]
    print(f"[import] translating with {model} on {resolved} ...", flush=True)
    return lambda texts: backend(texts, resolved, beams)


def main() -> int:
    parser = argparse.ArgumentParser(description="2026 BTC query package -> eval JSONL + manifest")
    parser.add_argument(
        "source", help="directory of query-<id>-<type>.txt files, or a .zip of them"
    )
    parser.add_argument("--out-queries", required=True, help="id/type/query_vi[/events_vi] JSONL")
    parser.add_argument(
        "--out-manifest",
        required=True,
        help="query_id/type[/n_events] JSONL -- feeds --manifest on "
        "aic_pack_submission.py and validate_submission.py",
    )
    parser.add_argument(
        "--translate",
        action="store_true",
        help="translate query_vi and TRAKE events_vi with the existing local VI->EN model",
    )
    parser.add_argument("--translation-model", choices=("vinai", "nllb"), default="vinai")
    parser.add_argument("--translation-device", default="auto", help="cuda | cpu | auto")
    parser.add_argument("--translation-beams", type=int, default=5)
    parser.add_argument(
        "--resolve-n-events",
        action="append",
        default=[],
        metavar="QUERY_ID=N",
        help="record a human/BTC TRAKE cardinality decision; repeatable",
    )
    parser.add_argument(
        "--context-is-event",
        action="append",
        default=[],
        metavar="QUERY_ID",
        help="record that text before E1 is the first TRAKE event; repeatable",
    )
    args = parser.parse_args()

    translator = (
        _translator(args.translation_model, args.translation_device, args.translation_beams)
        if args.translate
        else None
    )
    source = Path(args.source)
    entries = _load_entries(source)
    overrides = parse_n_events_overrides(args.resolve_n_events)
    context_events = set(args.context_is_event)
    if len(context_events) != len(args.context_is_event):
        raise ValueError("duplicate --context-is-event query_id")
    # The retrieval rows and manifest see the same immutable source bytes. The
    # canonical manifest keeps observed TRAKE labels diagnostic-only: E1..E3 is
    # not permission to decide that BTC's policy n_events is 3.
    rows = _build_rows(
        entries,
        translator=translator,
        context_event_query_ids=context_events,
    )

    out_queries = Path(args.out_queries)
    out_queries.parent.mkdir(parents=True, exist_ok=True)
    with out_queries.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    out_manifest = Path(args.out_manifest)
    try:
        manifest_rows = build_query_manifest_from_entries(
            entries,
            n_events_overrides=overrides,
            context_event_query_ids=context_events,
        )
    except ValueError as exc:
        manifest_rows = _diagnostic_manifest(rows, str(exc))
        print(
            f"[import] canonical manifest refused this package: {exc}; "
            "wrote diagnostic/non-official manifest only",
            file=sys.stderr,
        )
    write_query_manifest(manifest_rows, out_manifest)

    counts: dict[str, int] = {}
    for row in rows:
        counts[row["type"]] = counts.get(row["type"], 0) + 1
    print(f"[import] wrote {out_queries} and {out_manifest} ({len(rows)} queries)")
    print("[import] by type: " + ", ".join(f"{t}={n}" for t, n in sorted(counts.items())))
    print(
        f"[import] set AIC_EXPECTED_QUERIES={len(rows)} for this round -- measured just "
        "now, not a remembered default (AIC_Operator_Runbook.md §2.0)"
    )
    manifest_by_id = {str(row["query_id"]): row for row in manifest_rows}
    for row in rows:
        if row["type"] == "trake":
            policy = manifest_by_id[row["id"]]
            print(
                f"  {row['id']}: observed labels={policy.get('observed_n_events')}; "
                f"operational events={len(row['events_vi'])}; "
                f"official n_events={policy.get('n_events')} "
                f"({policy.get('n_events_status')})"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
