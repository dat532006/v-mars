"""V-MARS Submission Validator — check file format before upload.

Two independent formats, two independent validators:

- ``generic_csv``    interactive-round single-answer format (one row per
                      query_id: video_id, frame_id, timestamp, confidence,
                      method). A duplicate query_id here is a real bug
                      (double submission) and stays an error.
- ``aic_ranked_csv``  AIC 2026 preliminary-round batch format (up to 100
                      ranked rows per query_id: rank, video_id, frame_id,
                      answer_text — see backend/aic/submission.py). Repeated
                      query_id across rows is the *entire point* of this
                      format, not a bug — validation here checks rank
                      contiguity and the 100-slot ceiling instead.
- ``official_zip``    the **upload** artifact: a zip (or the unpacked folder)
                      holding one headerless CSV per query inside a folder
                      named ``submission``. Checks the five failure modes BTC
                      calls out. Produced by scripts/aic_pack_submission.py.

Usage:
    py scripts/validate_submission.py submissions/sub_001.csv
    py scripts/validate_submission.py submissions/sub_001.csv --format generic_csv
    py scripts/validate_submission.py submissions/sub_001.csv --format aic_ranked_csv
    py scripts/validate_submission.py submissions/sub_001.csv --db-path data/vmars.db
    py scripts/validate_submission.py runs/pack_01/submission.zip --format official_zip \\
        --query-manifest data/eval/query_manifest_btc.jsonl
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sqlite3
import sys
import zipfile
from pathlib import Path
from typing import Any

# Run as `py scripts/validate_submission.py` the repo root is not on sys.path,
# so the lazy `from backend.aic.corpus import ...` in _load_corpus_membership
# raised ModuleNotFoundError — caught and reported as "corpus load failed",
# which made --corpus-dir/--prequal permanently INVALID. Same seam every other
# script in this directory already uses.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.console import ensure_utf8_console  # noqa: E402

# See console.ensure_utf8_console's docstring: error/warning messages here can
# quote Vietnamese answer_text, which crashes a legacy-codepage console.
ensure_utf8_console()

REQUIRED_COLUMNS_CSV = {"query_id", "frame_id", "video_id"}
OPTIONAL_COLUMNS_CSV = {"timestamp", "confidence", "answer_text"}


def validate_csv(filepath: str, db_path: str | None = None) -> dict[str, Any]:
    """Validate a generic CSV submission file."""
    errors: list[dict] = []
    warnings: list[str] = []
    path = Path(filepath)

    if not path.exists():
        return {
            "valid": False,
            "errors": [{"row": 0, "field": "", "message": f"File not found: {filepath}"}],
            "warnings": [],
        }

    # Read CSV
    try:
        with path.open(encoding="utf-8") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames is None:
                return {
                    "valid": False,
                    "errors": [{"row": 0, "field": "", "message": "Empty CSV file"}],
                    "warnings": [],
                }

            headers = set(reader.fieldnames)
            missing = REQUIRED_COLUMNS_CSV - headers
            if missing:
                errors.append(
                    {
                        "row": 0,
                        "field": ",".join(missing),
                        "message": f"Missing required columns: {missing}",
                    }
                )
                return {"valid": False, "errors": errors, "warnings": warnings}

            extra = headers - REQUIRED_COLUMNS_CSV - OPTIONAL_COLUMNS_CSV
            if extra:
                warnings.append(f"Extra columns will be ignored: {extra}")

            rows = list(reader)
    except Exception as e:
        return {
            "valid": False,
            "errors": [{"row": 0, "field": "", "message": f"CSV parse error: {e}"}],
            "warnings": [],
        }

    if not rows:
        errors.append({"row": 0, "field": "", "message": "CSV has no data rows"})
        return {"valid": False, "errors": errors, "warnings": warnings}

    # Check for duplicates
    query_ids = [r.get("query_id", "") for r in rows]
    seen = set()
    for i, qid in enumerate(query_ids):
        if qid in seen:
            errors.append(
                {"row": i + 2, "field": "query_id", "message": f"Duplicate query_id: {qid}"}
            )
        seen.add(qid)

    # Check empty fields
    for i, row in enumerate(rows):
        for col in REQUIRED_COLUMNS_CSV:
            if not row.get(col, "").strip():
                errors.append(
                    {"row": i + 2, "field": col, "message": f"Empty required field: {col}"}
                )

    # Validate frame_ids against DB if available
    if db_path and Path(db_path).exists():
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.execute("SELECT frame_id FROM frames")
            valid_frames = {r[0] for r in cursor.fetchall()}
            conn.close()
            for i, row in enumerate(rows):
                fid = row.get("frame_id", "").strip()
                if fid and fid not in valid_frames:
                    errors.append(
                        {"row": i + 2, "field": "frame_id", "message": f"Unknown frame_id: {fid}"}
                    )
        except Exception:
            warnings.append("Could not validate frame_ids against database")

    return {
        "valid": len(errors) == 0,
        "total_rows": len(rows),
        "errors": errors,
        "warnings": warnings,
    }


AIC_RANKED_CSV_REQUIRED_COLUMNS = {"query_id", "rank", "video_id", "frame_id"}
AIC_RANKED_CSV_MAX_SLOTS = 100


def load_query_manifest(path: str | Path) -> dict[str, dict[str, Any]]:
    """Load a JSONL query manifest: one ``{query_id, type, n_events?}`` per line.

    ``type`` is ``kis`` | ``qa`` | ``trake``. ``n_events`` is required for TRAKE
    (the number of event moments = the exact frame count each answer must have).
    A duplicate query_id raises.
    """
    manifest: dict[str, dict[str, Any]] = {}
    path = Path(path)
    with path.open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            data = json.loads(line)
            qid = str(data["query_id"])
            qtype = str(data["type"])
            if qtype not in {"kis", "qa", "trake"}:
                raise ValueError(f"{path}:{line_no}: unknown query type {qtype!r}")
            if qtype == "trake" and data.get("n_events") is None:
                raise ValueError(f"{path}:{line_no}: trake query {qid!r} needs n_events")
            if qid in manifest:
                raise ValueError(f"{path}:{line_no}: duplicate query_id {qid!r}")
            manifest[qid] = {"type": qtype, "n_events": data.get("n_events")}
    return manifest


def _load_corpus_membership(corpus_dir: str | Path) -> tuple[set[str], set[tuple[str, int]]]:
    """Return ``(video_ids, {(video_id, frame_idx)})`` from a built corpus.

    Used to check submitted video_ids exist and (under --mapped-only) that every
    frame_id is a real keyframe frame index rather than an interpolated integer.
    Imported lazily so the basic validator path needs no numpy.
    """
    from backend.aic.corpus import load_corpus

    corpus = load_corpus(corpus_dir, verify_hash=True)
    videos = {r.video_id for r in corpus.rows}
    mapped = {(r.video_id, r.frame_idx) for r in corpus.rows}
    return videos, mapped


def validate_aic_ranked_csv(
    filepath: str,
    *,
    manifest: dict[str, dict[str, Any]] | None = None,
    corpus_dir: str | Path | None = None,
    mapped_only: bool = False,
    expect_slots: int | None = None,
    strict_slots: bool = False,
) -> dict[str, Any]:
    """Validate an aic_ranked_csv submission (AIC 2026 preliminary round).

    Unlike ``validate_csv``, a repeated ``query_id`` is expected — every query
    may have up to 100 ranked rows. Hard invariants (always checked):

    - ``rank`` values for a query are exactly ``1..N`` with no gaps/dupes — a
      non-contiguous rank is an **error**, not a warning (P0-04): the R@k tiering
      reads rank order, a gap silently mis-tiers answers.
    - at most ``AIC_RANKED_CSV_MAX_SLOTS`` (100) rows per query.
    - ``frame_id`` parses as an int, or a comma-separated list of ints (TRAKE).
    - ``video_id`` is non-empty.

    Schema-aware invariants (when ``manifest`` is supplied):

    - every manifest query is present (coverage error if missing).
    - a submitted query_id absent from the manifest is an error.
    - ``qa`` rows carry a non-empty ``answer_text`` (P1-04).
    - ``trake`` rows have exactly ``n_events`` frames; ``kis``/``qa`` exactly one
      (P1-10 — enforced here, not in the scorer).

    Corpus-aware invariants (when ``corpus_dir`` is supplied):

    - every ``video_id`` exists in the corpus.
    - under ``mapped_only``, every ``(video_id, frame_id)`` is a real keyframe
      frame index (P0-06 — interpolated ids are rejected until BTC confirms Q-05).
    """
    path = Path(filepath)
    if mapped_only and corpus_dir is None:
        raise ValueError("mapped_only=True requires corpus_dir")
    if strict_slots and expect_slots is None:
        raise ValueError("strict_slots=True requires expect_slots")
    errors: list[dict] = []
    warnings: list[str] = []

    if not path.exists():
        return {
            "valid": False,
            "errors": [{"row": 0, "field": "", "message": f"File not found: {filepath}"}],
            "warnings": [],
        }

    try:
        with path.open(encoding="utf-8") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames is None:
                return {
                    "valid": False,
                    "errors": [{"row": 0, "field": "", "message": "Empty CSV file"}],
                    "warnings": [],
                }
            headers = set(reader.fieldnames)
            missing = AIC_RANKED_CSV_REQUIRED_COLUMNS - headers
            if missing:
                return {
                    "valid": False,
                    "errors": [
                        {
                            "row": 0,
                            "field": ",".join(missing),
                            "message": f"Missing required columns: {missing}",
                        }
                    ],
                    "warnings": [],
                }
            rows = list(reader)
    except Exception as e:
        return {
            "valid": False,
            "errors": [{"row": 0, "field": "", "message": f"CSV parse error: {e}"}],
            "warnings": [],
        }

    if not rows:
        return {
            "valid": False,
            "errors": [{"row": 0, "field": "", "message": "CSV has no data rows"}],
            "warnings": [],
        }

    corpus_videos: set[str] | None = None
    corpus_mapped: set[tuple[str, int]] | None = None
    if corpus_dir is not None:
        try:
            corpus_videos, corpus_mapped = _load_corpus_membership(corpus_dir)
        except Exception as e:  # noqa: BLE001 - surface any corpus load failure as an error
            errors.append({"row": 0, "field": "corpus", "message": f"corpus load failed: {e}"})

    by_query: dict[str, list[tuple[int, dict]]] = {}
    for i, row in enumerate(rows):
        qid = row.get("query_id", "").strip()
        if not qid:
            errors.append({"row": i + 2, "field": "query_id", "message": "Empty query_id"})
            continue
        video_id = row.get("video_id", "").strip()
        if not video_id:
            errors.append({"row": i + 2, "field": "video_id", "message": "Empty video_id"})
        try:
            rank = int(row.get("rank", ""))
        except (TypeError, ValueError):
            errors.append(
                {"row": i + 2, "field": "rank", "message": f"rank not an int: {row.get('rank')!r}"}
            )
            continue
        frame_id_raw = row.get("frame_id", "").strip()
        if rank < 1:
            errors.append(
                {
                    "row": i + 2,
                    "field": "rank",
                    "message": f"rank must be >= 1, got {rank}",
                }
            )
        frame_ids: list[int] = []
        if frame_id_raw:
            bad_segment = False
            for part in frame_id_raw.split(","):
                try:
                    frame_id = int(part)
                    frame_ids.append(frame_id)
                    if frame_id < 0:
                        errors.append(
                            {
                                "row": i + 2,
                                "field": "frame_id",
                                "message": f"frame_id must be >= 0, got {frame_id}",
                            }
                        )
                except ValueError:
                    errors.append(
                        {
                            "row": i + 2,
                            "field": "frame_id",
                            "message": f"frame_id segment not an int: {part!r}",
                        }
                    )
                    bad_segment = True
                    break
            if not bad_segment:
                _check_type_and_corpus(
                    errors,
                    i + 2,
                    qid,
                    video_id,
                    row,
                    frame_ids,
                    manifest,
                    corpus_videos,
                    corpus_mapped,
                    mapped_only,
                )
        else:
            errors.append({"row": i + 2, "field": "frame_id", "message": "Empty frame_id"})
        by_query.setdefault(qid, []).append((i + 2, row))

    for qid, entries in by_query.items():
        if len(entries) > AIC_RANKED_CSV_MAX_SLOTS:
            errors.append(
                {
                    "row": entries[0][0],
                    "field": "query_id",
                    "message": f"{qid}: {len(entries)} rows exceeds the "
                    f"{AIC_RANKED_CSV_MAX_SLOTS}-slot ceiling",
                }
            )
        ranks_seen: set[int] = set()
        for row_no, row in entries:
            try:
                rank = int(row["rank"])
            except (KeyError, ValueError):
                continue
            if rank in ranks_seen:
                errors.append(
                    {"row": row_no, "field": "rank", "message": f"{qid}: duplicate rank {rank}"}
                )
            ranks_seen.add(rank)
        expected = set(range(1, len(entries) + 1))
        if ranks_seen and ranks_seen != expected and len(entries) <= AIC_RANKED_CSV_MAX_SLOTS:
            errors.append(
                {
                    "row": entries[0][0],
                    "field": "rank",
                    "message": f"{qid}: ranks {sorted(ranks_seen)} are not contiguous 1..N",
                }
            )
        seen_frame_pairs: set[tuple[str, int]] = set()
        for row_no, row in entries:
            video_id = row.get("video_id", "").strip()
            if not video_id:
                continue
            unique_row_frames: set[int] = set()
            for part in row.get("frame_id", "").split(","):
                try:
                    unique_row_frames.add(int(part))
                except ValueError:
                    continue
            for frame_id in sorted(unique_row_frames):
                pair = (video_id, frame_id)
                if pair in seen_frame_pairs:
                    warnings.append(
                        f"{qid}: duplicate (video_id, frame_id) {video_id}:{frame_id} at row {row_no}"
                    )
                seen_frame_pairs.add(pair)

        if expect_slots is not None and len(entries) < expect_slots:
            msg = f"{qid}: {len(entries)} slots < expected {expect_slots}"
            if strict_slots:
                errors.append({"row": entries[0][0], "field": "query_id", "message": msg})
            else:
                warnings.append(msg)

    if manifest is not None:
        for qid in manifest:
            if qid not in by_query:
                errors.append(
                    {
                        "row": 0,
                        "field": "query_id",
                        "message": f"missing query in submission: {qid}",
                    }
                )
        for qid in by_query:
            if qid not in manifest:
                errors.append(
                    {"row": 0, "field": "query_id", "message": f"query not in manifest: {qid}"}
                )

    return {
        "valid": len(errors) == 0,
        "total_rows": len(rows),
        "total_queries": len(by_query),
        "errors": errors,
        "warnings": warnings,
    }


def validate_aic_prequal_csv(
    filepath: str,
    *,
    manifest: dict[str, dict[str, Any]],
    corpus_dir: str | Path,
    expect_slots: int | None = None,
    strict_slots: bool = False,
) -> dict[str, Any]:
    """Validate the fail-closed AIC preliminary-round profile."""
    result = validate_aic_ranked_csv(
        filepath,
        manifest=manifest,
        corpus_dir=corpus_dir,
        mapped_only=True,
        expect_slots=expect_slots,
        strict_slots=strict_slots,
    )
    result["profile"] = "prequal"
    return result


def _check_type_and_corpus(
    errors: list[dict],
    row_no: int,
    qid: str,
    video_id: str,
    row: dict,
    frame_ids: list[int],
    manifest: dict[str, dict[str, Any]] | None,
    corpus_videos: set[str] | None,
    corpus_mapped: set[tuple[str, int]] | None,
    mapped_only: bool,
) -> None:
    """Per-row type/cardinality (manifest) and membership (corpus) checks."""
    if manifest is not None and qid in manifest:
        spec = manifest[qid]
        qtype = spec["type"]
        if qtype == "trake":
            n_events = spec["n_events"]
            if n_events is not None and len(frame_ids) != n_events:
                errors.append(
                    {
                        "row": row_no,
                        "field": "frame_id",
                        "message": f"{qid}: trake row has {len(frame_ids)} frames, "
                        f"expected {n_events}",
                    }
                )
        else:  # kis / qa: exactly one frame
            if len(frame_ids) != 1:
                errors.append(
                    {
                        "row": row_no,
                        "field": "frame_id",
                        "message": f"{qid}: {qtype} row has {len(frame_ids)} frames, expected 1",
                    }
                )
            if qtype == "qa" and not (row.get("answer_text", "") or "").strip():
                errors.append(
                    {"row": row_no, "field": "answer_text", "message": f"{qid}: empty qa answer"}
                )

    if corpus_videos is not None:
        if video_id and video_id not in corpus_videos:
            errors.append(
                {"row": row_no, "field": "video_id", "message": f"unknown video_id: {video_id}"}
            )
        elif mapped_only and corpus_mapped is not None:
            for fid in frame_ids:
                if (video_id, fid) not in corpus_mapped:
                    errors.append(
                        {
                            "row": row_no,
                            "field": "frame_id",
                            "message": f"{video_id}:{fid} is not a mapped keyframe frame_id",
                        }
                    )
                    break


OFFICIAL_NAME_RE = re.compile(r"^query-(.+)-(kis|qa|trake)\.csv$")
OFFICIAL_MAX_ROWS = 100
OFFICIAL_MAX_ANSWER_CHARS = 100
#: First-field values that betray a header row. The official format has none —
#: a header silently becomes a bogus rank-1 answer and burns the top slot.
_HEADER_SMELLS = {"video_id", "video", "query_id", "video_name", "rank"}


def _official_members(path: Path) -> tuple[dict[str, bytes], list[dict]]:
    """Return ``{basename: raw_bytes}`` for the CSVs plus structural errors.

    Accepts either the upload ``.zip`` or the unpacked ``submission/`` folder
    (or its parent), so the same checks run before and after packing.
    """
    errors: list[dict] = []
    members: dict[str, bytes] = {}

    if path.is_dir():
        root = path if path.name == "submission" else path / "submission"
        if not root.is_dir():
            errors.append(
                {"row": 0, "field": "layout", "message": f"no 'submission' folder under {path}"}
            )
            return members, errors
        for child in sorted(root.iterdir()):
            if child.is_file():
                members[child.name] = child.read_bytes()
        return members, errors

    if not zipfile.is_zipfile(path):
        errors.append({"row": 0, "field": "file", "message": f"{path} is not a zip archive"})
        return members, errors

    with zipfile.ZipFile(path) as archive:
        bad = archive.testzip()
        if bad is not None:
            errors.append({"row": 0, "field": "file", "message": f"corrupt zip entry: {bad}"})
            return members, errors
        for info in archive.infolist():
            if info.is_dir():
                continue
            parts = Path(info.filename).parts
            if len(parts) < 2 or parts[0] != "submission":
                # BTC's #2 most common error: zipping the CSVs, not the folder.
                errors.append(
                    {
                        "row": 0,
                        "field": "layout",
                        "message": f"{info.filename!r} is not inside a top-level "
                        "'submission/' folder — zip the folder, not the CSVs",
                    }
                )
                continue
            if len(parts) > 2:
                errors.append(
                    {
                        "row": 0,
                        "field": "layout",
                        "message": f"{info.filename!r} is nested too deep; expected "
                        "submission/<file>.csv",
                    }
                )
                continue
            members[parts[1]] = archive.read(info)
    return members, errors


def validate_official_submission(
    filepath: str,
    manifest: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Validate the official upload layout (AIC 2025 Bảng A rules).

    Checks exactly the five failure modes BTC calls out — Excel instead of CSV,
    missing ``submission`` folder, wrong encoding, unquoted commas in answers,
    wrong TRAKE frame count — plus the row/char ceilings and the no-header rule.
    """
    errors: list[dict] = []
    warnings: list[str] = []
    path = Path(filepath)

    if not path.exists():
        return {
            "valid": False,
            "errors": [{"row": 0, "field": "", "message": f"File not found: {filepath}"}],
            "warnings": [],
            "profile": "official",
        }

    members, errors = _official_members(path)
    if errors:
        return {"valid": False, "errors": errors, "warnings": warnings, "profile": "official"}
    if not members:
        return {
            "valid": False,
            "errors": [{"row": 0, "field": "layout", "message": "no files in submission/"}],
            "warnings": warnings,
            "profile": "official",
        }

    seen_types: dict[str, str] = {}
    total_rows = 0
    for name in sorted(members):
        if name.lower().endswith((".xlsx", ".xls")):
            errors.append(
                {"row": 0, "field": name, "message": "Excel file — the format must be real CSV"}
            )
            continue
        match = OFFICIAL_NAME_RE.match(name)
        if not match:
            errors.append(
                {
                    "row": 0,
                    "field": name,
                    "message": "filename must be query-<N>-{kis,qa,trake}.csv",
                }
            )
            continue
        stem, qtype = match.group(1), match.group(2)
        seen_types[stem] = qtype

        raw = members[name]
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            errors.append({"row": 0, "field": name, "message": f"not valid UTF-8: {exc}"})
            continue
        if text.startswith("﻿"):
            warnings.append(f"{name}: starts with a UTF-8 BOM (Excel's doing) — strip it")
            text = text.lstrip("﻿")

        rows = [row for row in csv.reader(io.StringIO(text, newline="")) if row]
        if not rows:
            errors.append({"row": 0, "field": name, "message": "file has no data rows"})
            continue
        total_rows += len(rows)
        if len(rows) > OFFICIAL_MAX_ROWS:
            errors.append(
                {
                    "row": len(rows),
                    "field": name,
                    "message": f"{len(rows)} rows exceeds the {OFFICIAL_MAX_ROWS}-row ceiling",
                }
            )
        if rows[0] and rows[0][0].strip().lower() in _HEADER_SMELLS:
            errors.append(
                {
                    "row": 1,
                    "field": name,
                    "message": f"first row looks like a header ({rows[0][0]!r}); "
                    "the official format has no header row",
                }
            )

        expected_events = None
        if manifest is not None:
            entry = next(
                (v for k, v in manifest.items() if k.endswith(stem) or stem.endswith(k)), None
            )
            if entry is not None:
                if entry["type"] != qtype:
                    errors.append(
                        {
                            "row": 0,
                            "field": name,
                            "message": f"manifest says type {entry['type']!r}, filename says {qtype!r}",
                        }
                    )
                expected_events = entry.get("n_events")

        for idx, row in enumerate(rows, start=1):
            video = row[0].strip() if row else ""
            if video.lower().endswith(".mp4"):
                errors.append(
                    {"row": idx, "field": name, "message": "video name must not carry .mp4"}
                )
            if qtype == "kis" and len(row) != 2:
                errors.append(
                    {
                        "row": idx,
                        "field": name,
                        "message": f"KIS row needs 2 fields, got {len(row)}",
                    }
                )
            elif qtype == "qa":
                if len(row) != 3:
                    # 4+ fields almost always means an unquoted comma in the answer.
                    errors.append(
                        {
                            "row": idx,
                            "field": name,
                            "message": f"Q&A row needs 3 fields, got {len(row)}"
                            + (" — unquoted comma in the answer?" if len(row) > 3 else ""),
                        }
                    )
                elif len(row[2]) > OFFICIAL_MAX_ANSWER_CHARS:
                    errors.append(
                        {
                            "row": idx,
                            "field": name,
                            "message": f"answer is {len(row[2])} chars, over "
                            f"{OFFICIAL_MAX_ANSWER_CHARS}",
                        }
                    )
            elif qtype == "trake":
                n_frames = len(row) - 1
                if n_frames < 1:
                    errors.append({"row": idx, "field": name, "message": "TRAKE row has no frames"})
                elif expected_events is not None and n_frames != expected_events:
                    errors.append(
                        {
                            "row": idx,
                            "field": name,
                            "message": f"TRAKE row has {n_frames} frames, manifest "
                            f"requires {expected_events}",
                        }
                    )
            for field_idx, cell in enumerate(row[1:], start=1):
                if qtype == "qa" and field_idx == 2:
                    continue
                if not cell.strip().lstrip("-").isdigit():
                    errors.append(
                        {
                            "row": idx,
                            "field": name,
                            "message": f"frame id {cell!r} is not an integer",
                        }
                    )

    if manifest is not None:
        covered = set(seen_types)
        missing = [q for q in manifest if not any(q.endswith(s) or s.endswith(q) for s in covered)]
        if missing:
            warnings.append(
                f"{len(missing)} manifest query id(s) have no file: "
                f"{', '.join(sorted(missing)[:5])}{' ...' if len(missing) > 5 else ''}"
            )

    return {
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "profile": "official",
        "files": len(members),
        "total_rows": total_rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="V-MARS Submission Validator")
    parser.add_argument("file", help="Submission file path")
    parser.add_argument(
        "--format",
        default="generic_csv",
        choices=["generic_csv", "aic_ranked_csv", "official_zip"],
        help="Submission format",
    )
    parser.add_argument(
        "--db-path", default="data/vmars.db", help="Database for frame_id validation"
    )
    parser.add_argument(
        "--query-manifest",
        help="aic_ranked_csv only: JSONL {query_id, type, n_events?} enabling "
        "coverage + per-type (empty-qa / trake-cardinality) checks",
    )
    parser.add_argument(
        "--corpus-dir",
        help="aic_ranked_csv only: built corpus to check video_id membership",
    )
    parser.add_argument(
        "--mapped-only",
        action="store_true",
        help="aic_ranked_csv only (needs --corpus-dir): reject frame_ids that are "
        "not real keyframe frame indices (P0-06 / BTC Q-05)",
    )
    parser.add_argument(
        "--expect-slots",
        type=int,
        help="aic_ranked_csv only: warn (or error with --strict-slots) when a "
        "query has fewer than this many slots",
    )
    parser.add_argument("--strict-slots", action="store_true", help="make --expect-slots an error")
    parser.add_argument(
        "--prequal",
        action="store_true",
        help="fail-closed AIC prequal profile; requires --query-manifest and --corpus-dir",
    )
    args = parser.parse_args()
    aic_only_flags = {
        "--query-manifest": args.query_manifest is not None,
        "--corpus-dir": args.corpus_dir is not None,
        "--mapped-only": args.mapped_only,
        "--expect-slots": args.expect_slots is not None,
        "--strict-slots": args.strict_slots,
        "--prequal": args.prequal,
    }
    if args.format == "generic_csv":
        used = [flag for flag, enabled in aic_only_flags.items() if enabled]
        if used:
            parser.error(f"{', '.join(used)} only valid with --format aic_ranked_csv")
    if args.format == "official_zip":
        used = [
            flag
            for flag, enabled in aic_only_flags.items()
            if enabled and flag != "--query-manifest"
        ]
        if used:
            parser.error(f"{', '.join(used)} not valid with --format official_zip")
    if args.mapped_only and not args.corpus_dir:
        parser.error("--mapped-only requires --corpus-dir")
    if args.strict_slots and args.expect_slots is None:
        parser.error("--strict-slots requires --expect-slots")
    if args.prequal:
        if not args.query_manifest:
            parser.error("--prequal requires --query-manifest")
        if not args.corpus_dir:
            parser.error("--prequal requires --corpus-dir")

    print(f"[validate] Checking: {args.file} (format: {args.format})")
    result: dict[str, Any]
    if args.format == "official_zip":
        manifest = load_query_manifest(args.query_manifest) if args.query_manifest else None
        result = validate_official_submission(args.file, manifest=manifest)
    elif args.format == "aic_ranked_csv":
        manifest = load_query_manifest(args.query_manifest) if args.query_manifest else None
        if args.prequal:
            result = validate_aic_prequal_csv(
                args.file,
                manifest=manifest,
                corpus_dir=args.corpus_dir,
                expect_slots=args.expect_slots,
                strict_slots=args.strict_slots,
            )
        else:
            result = validate_aic_ranked_csv(
                args.file,
                manifest=manifest,
                corpus_dir=args.corpus_dir,
                mapped_only=args.mapped_only,
                expect_slots=args.expect_slots,
                strict_slots=args.strict_slots,
            )
    else:
        result = validate_csv(args.file, db_path=args.db_path)

    if result["valid"]:
        print(f"[validate] OK VALID -- {result.get('total_rows', 0)} rows")
    else:
        print(f"[validate] INVALID -- {len(result['errors'])} errors")
        for err in result["errors"][:10]:
            print(f"  Row {err['row']}: [{err['field']}] {err['message']}")

    if result["warnings"]:
        for w in result["warnings"]:
            print(f"  WARN: {w}")

    # Export result
    print(json.dumps(result, indent=2, ensure_ascii=False))
    sys.exit(0 if result["valid"] else 1)


if __name__ == "__main__":
    main()
