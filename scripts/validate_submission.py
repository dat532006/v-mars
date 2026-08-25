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
from backend.aic.provenance import (  # noqa: E402
    FRAME_DECODED,
    FRAME_MAPPED,
    classify_frame,
)
from backend.aic.submission import query_number  # noqa: E402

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
#: Marker shared by the writer and the counter of the decoded-frame warning, so
#: ``decoded_frame_rows`` cannot drift from the warnings it is meant to count.
#: It used to: ``aic_pack_submission.py`` reported ``len(warnings)``, and every
#: other warning kind (duplicate ``(video_id, frame_id)`` above all) was counted
#: as a row resting on a server-attested decode. A rehearsal pack with no
#: sidecar at all, run with ``allow_decoded_frames=False`` — where a decoded row
#: is structurally impossible — wrote ``decoded_frame_rows: 43`` into
#: ``pack_verdict.json``.
DECODED_FRAME_WARNING = "is a decoded (non-keyframe) frame_id"


def load_query_manifest(
    path: str | Path,
    *,
    allow_unresolved: bool = False,
    authority_path: str | Path | None = None,
) -> dict[str, dict[str, Any]]:
    """Load a JSONL query manifest: one ``{query_id, type, n_events?}`` per line.

    ``type`` is ``kis`` | ``qa`` | ``trake``. ``n_events`` is required for TRAKE
    (the number of event moments = the exact frame count each answer must have).
    A duplicate query_id raises.
    """
    from backend.aic.query_manifest import apply_btc_trake_authority_amendments

    manifest: dict[str, dict[str, Any]] = {}
    path = Path(path)
    loaded_rows: list[tuple[int, dict[str, Any]]] = []
    seen_query_ids: set[str] = set()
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
            if qid in seen_query_ids:
                raise ValueError(f"{path}:{line_no}: duplicate query_id {qid!r}")
            seen_query_ids.add(qid)
            loaded_rows.append((line_no, data))

    effective_rows = apply_btc_trake_authority_amendments(
        [data for _line_no, data in loaded_rows], authority_path=authority_path
    )
    for (line_no, _raw), data in zip(loaded_rows, effective_rows, strict=True):
        qid = str(data["query_id"])
        qtype = str(data["type"])
        if qtype == "trake" and data.get("n_events") is None:
            status = data.get("n_events_status")
            if not allow_unresolved or status != "unresolved":
                raise ValueError(
                    f"{path}:{line_no}: trake query {qid!r} has unresolved n_events; "
                    "official validation must stop until BTC/human resolves it"
                )
        manifest[qid] = {
            "type": qtype,
            "n_events": data.get("n_events"),
            "n_events_status": data.get("n_events_status"),
            "observed_n_events": data.get("observed_n_events"),
            "context_is_event": data.get("context_is_event") is True,
            "source_sha256": data.get("source_sha256"),
            "required_frame_id_count": data.get("required_frame_id_count"),
            "n_events_authority_amendment_id": data.get("n_events_authority_amendment_id"),
            "n_events_authority_source": data.get("n_events_authority_source"),
            "n_events_authority_received_date": data.get("n_events_authority_received_date"),
        }
    return manifest


def _load_corpus_membership(
    corpus_dir: str | Path,
) -> tuple[set[str], set[tuple[str, int]], dict[str, tuple[int, int]]]:
    """``(video_ids, {(video_id, frame_idx)}, {video_id: (min, max) frame_idx})``.

    Used to check submitted video_ids exist, that (under --mapped-only) every
    frame_id is a real keyframe frame index rather than an interpolated integer,
    and — under --allow-decoded-frames — that a non-keyframe index at least
    falls inside the span of frames that video actually has. Imported lazily so
    the basic validator path needs no numpy.
    """
    from backend.aic.corpus import load_corpus
    from backend.aic.provenance import corpus_membership

    corpus = load_corpus(corpus_dir, verify_hash=True)
    videos = {r.video_id for r in corpus.rows}
    mapped, ranges = corpus_membership(corpus)
    return videos, mapped, ranges


def _load_decoded_frames_log(path: str | Path) -> set[tuple[str, int]]:
    """``{(video_id, frame_id)}`` the **server** attested it decoded.

    Written by ``/api/aic/export`` next to the ranked CSV as
    ``<ranked_csv>.decoded_frames.json``. This is the provenance
    ``--allow-decoded-frames`` checks: the video's keyframe span alone cannot
    distinguish a real decode from a ``--density`` guess, because both are a
    bare integer inside that same span.

    F-PROV-002: the sidecar is verified, not read. It used to be a plain JSON
    list, so "make this synthetic frame legitimate" was a text edit — the file
    that decides a safety gate must not be the file anyone can author. The
    signature is checked against this installation's key
    (``backend/aic/provenance``); any failure raises, and the caller turns that
    into a validation **error**, never an empty set.
    """
    from backend.aic.provenance import load_signed_log

    return load_signed_log(json.loads(Path(path).read_text(encoding="utf-8")))


def validate_aic_ranked_csv(
    filepath: str,
    *,
    manifest: dict[str, dict[str, Any]] | None = None,
    corpus_dir: str | Path | None = None,
    mapped_only: bool = False,
    allow_decoded_frames: bool = False,
    decoded_frames_log: str | Path | None = None,
    expect_slots: int | None = None,
    strict_slots: bool = False,
    fail_on_duplicate_slots: bool = False,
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
    - under ``allow_decoded_frames`` (only meaningful with ``mapped_only``), an
      id that is **not** a keyframe is accepted when it (a) falls inside that
      video's own span of keyframe indices, *and* (b) is listed in
      ``decoded_frames_log`` as a frame the operator actually decoded and
      looked at (A4, ``/api/aic/export``'s ``<ranked_csv>.decoded_frames.json``
      sidecar). Accepted rows are reported as a warning naming the row.

      The span check alone is not enough to gate this: ``--density`` fills
      slots with an interpolated integer strictly between two keyframes of the
      same video (``backend/aic/densify.py``), which is exactly the shape of
      id the span check accepts. Without the log, ``--allow-decoded-frames``
      would silently readmit every ``--density`` guess — the thing
      ``mapped_only`` exists to hold back until BTC confirms Q-05 — under a
      flag whose name and warning text claim it is only letting through real
      decodes. The log is what actually tells the two apart: a ``--density``
      id is pure arithmetic and never passes through ``framePick.pickFrame``,
      so it never lands in the log. Off by default, so nothing changes for a
      pack that did not use the filmstrip.
    """
    path = Path(filepath)
    if mapped_only and corpus_dir is None:
        raise ValueError("mapped_only=True requires corpus_dir")
    if allow_decoded_frames and not mapped_only:
        # Without mapped_only nothing rejects a non-keyframe id in the first
        # place, so the flag would be a no-op that reads like a safety decision.
        raise ValueError("allow_decoded_frames=True only applies with mapped_only=True")
    if allow_decoded_frames and not decoded_frames_log:
        # Without a log this degrades to "accept any id in the video's
        # keyframe span", which is indistinguishable from a --density guess —
        # see the docstring above. That is not what this flag is for.
        raise ValueError("allow_decoded_frames=True requires decoded_frames_log")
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
    corpus_ranges: dict[str, tuple[int, int]] = {}
    if corpus_dir is not None:
        try:
            corpus_videos, corpus_mapped, corpus_ranges = _load_corpus_membership(corpus_dir)
        except Exception as e:  # noqa: BLE001 - surface any corpus load failure as an error
            errors.append({"row": 0, "field": "corpus", "message": f"corpus load failed: {e}"})

    decoded_frames: set[tuple[str, int]] = set()
    if allow_decoded_frames and decoded_frames_log is not None:
        try:
            decoded_frames = _load_decoded_frames_log(decoded_frames_log)
        except Exception as e:  # noqa: BLE001 - surface any log load failure as an error
            errors.append(
                {
                    "row": 0,
                    "field": "decoded_frames_log",
                    "message": f"decoded frames log load failed: {e}",
                }
            )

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
                    warnings,
                    i + 2,
                    qid,
                    video_id,
                    row,
                    frame_ids,
                    manifest,
                    corpus_videos,
                    corpus_mapped,
                    corpus_ranges,
                    mapped_only,
                    allow_decoded_frames,
                    decoded_frames,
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
        # The identity a slot ships with is (video_id, whole frame tuple).
        #
        # F10: this used to expand a TRAKE tuple and compare each moment on its
        # own, so two rows differing only at moment 4 were reported as one
        # duplicate per shared moment. On BTC's 24-query round-1 package that
        # produced 1137 phantom duplicates out of 1156 reported, and because
        # scripts/aic_freeze.py counted the same way it refused to freeze the
        # submission at all. A TRAKE answer is an ordered sequence: (1612, 5456,
        # 14012, 14632) and (1612, 5456, 14012, 14412) are different answers.
        # KIS/Q&A rows name one frame, so their identity is a 1-tuple and
        # nothing about those two task types changes.
        seen_identities: set[tuple[str, tuple[int, ...]]] = set()
        for row_no, row in entries:
            video_id = row.get("video_id", "").strip()
            if not video_id:
                continue
            row_frames: list[int] = []
            for part in row.get("frame_id", "").split(","):
                try:
                    row_frames.append(int(part))
                except ValueError:
                    continue
            if not row_frames:
                continue
            identity = (video_id, tuple(row_frames))
            if identity in seen_identities:
                # F3: two ranks answering with the same identity spend two of the
                # query's 100 slots on one answer. It is a warning by default
                # because a submission carrying it is still well-formed — but the
                # rehearsal shipped 43 of them and the operator's only signal was
                # counting WARN lines by eye, so the runbook needs a hard stop.
                shown = ",".join(str(f) for f in row_frames)
                message = (
                    f"{qid}: duplicate (video_id, frame_id) {video_id}:{shown} at row {row_no}"
                )
                if fail_on_duplicate_slots:
                    errors.append({"row": row_no, "field": "frame_id", "message": message})
                else:
                    warnings.append(message)
            seen_identities.add(identity)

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
        "decoded_frame_rows": sum(1 for w in warnings if DECODED_FRAME_WARNING in w),
    }


def validate_aic_prequal_csv(
    filepath: str,
    *,
    manifest: dict[str, dict[str, Any]],
    corpus_dir: str | Path,
    allow_decoded_frames: bool = False,
    decoded_frames_log: str | Path | None = None,
    expect_slots: int | None = None,
    strict_slots: bool = False,
    fail_on_duplicate_slots: bool = False,
) -> dict[str, Any]:
    """Validate the fail-closed AIC preliminary-round profile.

    ``allow_decoded_frames`` is the one relaxation, and it is off by default:
    with the A4 filmstrip an operator can now submit a frame index that is real
    but is not one of BTC's keyframes, which the mapped-only rule was written
    before and therefore reads as fabricated. ``decoded_frames_log`` is
    required alongside it — see ``validate_aic_ranked_csv`` for why the video's
    keyframe span alone cannot carry that distinction.
    """
    result = validate_aic_ranked_csv(
        filepath,
        manifest=manifest,
        corpus_dir=corpus_dir,
        mapped_only=True,
        allow_decoded_frames=allow_decoded_frames,
        decoded_frames_log=decoded_frames_log,
        expect_slots=expect_slots,
        strict_slots=strict_slots,
        fail_on_duplicate_slots=fail_on_duplicate_slots,
    )
    result["profile"] = "prequal"
    result["allow_decoded_frames"] = allow_decoded_frames
    return result


def _check_type_and_corpus(
    errors: list[dict],
    warnings: list[str],
    row_no: int,
    qid: str,
    video_id: str,
    row: dict,
    frame_ids: list[int],
    manifest: dict[str, dict[str, Any]] | None,
    corpus_videos: set[str] | None,
    corpus_mapped: set[tuple[str, int]] | None,
    corpus_ranges: dict[str, tuple[int, int]],
    mapped_only: bool,
    allow_decoded_frames: bool = False,
    decoded_frames: set[tuple[str, int]] | None = None,
) -> None:
    """Per-row type/cardinality (manifest) and membership (corpus) checks."""
    if manifest is not None and qid in manifest:
        spec = manifest[qid]
        qtype = spec["type"]
        if qtype == "trake":
            n_events = spec["n_events"]
            if n_events is None:
                errors.append(
                    {
                        "row": row_no,
                        "field": "frame_id",
                        "message": f"{qid}: trake n_events is unresolved; official validation must stop",
                    }
                )
            elif len(frame_ids) != n_events:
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
            # One rule, shared with /api/aic/export: backend/aic/provenance.
            # Both conditions matter, not just span — --density fills slots with
            # an interpolated integer strictly between two keyframes of the same
            # video (backend/aic/densify.py), which is exactly the shape of id
            # the span check alone would accept. The attested log is what tells
            # a --density guess apart from a real A4 decode.
            for fid in frame_ids:
                kind, detail = classify_frame(
                    video_id,
                    fid,
                    mapped=corpus_mapped,
                    ranges=corpus_ranges,
                    decoded=decoded_frames if allow_decoded_frames else None,
                )
                if kind == FRAME_MAPPED:
                    continue
                if kind == FRAME_DECODED:
                    # Never silent: an operator reading the warning list can
                    # count how many rows rest on a decode rather than on a
                    # shipped keyframe.
                    lo, hi = corpus_ranges.get(video_id, (0, -1))
                    warnings.append(
                        f"{qid}: {video_id}:{fid} {DECODED_FRAME_WARNING} "
                        f"inside [{lo},{hi}] at row {row_no}"
                    )
                    continue
                errors.append(
                    {
                        "row": row_no,
                        "field": "frame_id",
                        "message": f"{video_id}:{fid} is not a mapped keyframe frame_id{detail}",
                    }
                )
                break


#: ``.+`` used to sit where ``\d{1,4}`` is now, so ``query-q104 -kis.csv`` — a
#: filename no BTC reader can attribute to a query — validated clean (R07).
OFFICIAL_NAME_RE = re.compile(r"^query-(\d{1,4})-(kis|qa|trake)\.csv$")
#: Fallback used **only** when BTC's own query filenames are supplied via
#: ``--query-files``. At the 16/8/2026 training session BTC said the answer file
#: must mirror the query file's name, and that the name carries a **round
#: prefix** ("năm rồi là `pack1`" — transcript 2:12:06). ``OFFICIAL_NAME_RE`` is
#: anchored at the start, so a prefixed-but-correct name like
#: ``pack1_query-1-kis.csv`` fails it. Rejecting the name BTC themselves handed
#: us is the worse error of the two, so when their names are known they win, and
#: the type/number are read off the tail instead.
LENIENT_NAME_RE = re.compile(r"(\d{1,4})-(kis|qa|trake)\.csv$")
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
            if parts[1] in members:
                # A zip may legally hold two entries with the same name, and the
                # last one silently won here — so a pack could validate on one
                # payload and be extracted as another, depending on which entry
                # BTC's unzip keeps. Whatever they keep, it is not what was
                # checked (R3-06).
                errors.append(
                    {
                        "row": 0,
                        "field": "layout",
                        "message": f"{info.filename!r} appears twice in the archive — "
                        "which copy is scored depends on the unzip tool",
                    }
                )
                continue
            members[parts[1]] = archive.read(info)
    return members, errors


def _manifest_by_number(
    manifest: dict[str, dict[str, Any]], errors: list[dict]
) -> dict[str, tuple[str, dict[str, Any]]]:
    """Index a manifest by its official ``<N>``, reporting ids that cannot map.

    Replaces the substring heuristic this function used to rely on
    (``q.endswith(s) or s.endswith(q)``), under which ``q91`` counted as covered
    by ``query-1-kis.csv`` — a pack missing ten queries warned about one
    (NEW-02). Query id -> filename is a total function
    (``backend.aic.submission.official_filename``); the reverse direction has to
    use exactly the same mapping or the gate is decoration.
    """
    by_number: dict[str, tuple[str, dict[str, Any]]] = {}
    for query_id, spec in manifest.items():
        try:
            number = query_number(query_id)
        except ValueError as exc:
            errors.append({"row": 0, "field": "manifest", "message": str(exc)})
            continue
        if number in by_number:
            errors.append(
                {
                    "row": 0,
                    "field": "manifest",
                    "message": f"manifest ids {by_number[number][0]!r} and {query_id!r} both "
                    f"map to query-{number}-*.csv",
                }
            )
            continue
        by_number[number] = (query_id, spec)
    return by_number


def load_btc_query_files(spec: str) -> dict[str, str]:
    """Expected CSV names, derived from the query files BTC actually ships.

    ``spec`` is a directory (every ``*.txt`` under it) or a glob. Returns
    ``{expected_csv_name: source_query_filename}``.

    This exists because every other name check in this module tests a **guess**:
    ``query-<N>-<type>.csv`` was inferred from the 2025 pack, and
    ``backend.aic.submission.official_filename`` says so in its own docstring.
    BTC's rule, stated at the 16/8/2026 session (transcript 2:11:31), is simply
    that the answer file pairs with the query file by name — so once the query
    files are on disk there is nothing left to infer, and a pack can be checked
    against the real thing instead of against our reconstruction of it.
    """
    path = Path(spec)
    if path.is_dir():
        sources = sorted(p for p in path.iterdir() if p.is_file() and p.suffix.lower() == ".txt")
    else:
        parent = path.parent if str(path.parent) else Path()
        sources = sorted(p for p in parent.glob(path.name) if p.is_file())
    if not sources:
        raise ValueError(
            f"no query files found at {spec!r} (expected a directory of .txt or a glob)"
        )

    expected: dict[str, str] = {}
    for source in sources:
        name = f"{source.stem}.csv"
        if name in expected:
            raise ValueError(
                f"query files {expected[name]!r} and {source.name!r} both want {name!r}"
            )
        expected[name] = source.name
    return expected


def validate_official_submission(
    filepath: str,
    manifest: dict[str, dict[str, Any]] | None = None,
    *,
    allow_partial: bool = False,
    btc_names: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Validate the official upload layout (AIC 2025 Bảng A rules).

    Checks exactly the five failure modes BTC calls out — Excel instead of CSV,
    missing ``submission`` folder, wrong encoding, unquoted commas in answers,
    wrong TRAKE frame count — plus the row/char ceilings, the no-header rule,
    non-empty Q&A answers, and (with a ``manifest``) exact query coverage.

    Coverage is an **error** by default. It used to be a warning, so a 90-of-100
    pack printed ``OK VALID`` and exited 0 (R04); under ``Force_Last`` that
    silently replaces a complete submission with an incomplete one. Pass
    ``allow_partial=True`` to go back to a warning for a deliberate subset pack.

    ``btc_names`` (from :func:`load_btc_query_files`) makes BTC's own filenames
    the authority: the pack must hold exactly that set of names, and a name they
    shipped is never rejected for failing our inferred ``query-<N>-<type>``
    pattern. Without it every name check here is still testing a guess.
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

    if btc_names is not None:
        # Set equality, not "looks plausible". A pack that is missing the file
        # BTC expects scores 0 on that query no matter how good the rows are,
        # and a file they never asked for is unattributable (2:12:06).
        for wanted in sorted(set(btc_names) - set(members)):
            errors.append(
                {
                    "row": 0,
                    "field": "coverage",
                    "message": f"no {wanted!r} in the pack — BTC shipped "
                    f"{btc_names[wanted]!r} and pairs answers to it by name",
                }
            )
        for extra in sorted(set(members) - set(btc_names)):
            errors.append(
                {
                    "row": 0,
                    "field": extra,
                    "message": f"{extra!r} matches no query file BTC shipped — "
                    "the answer filename must mirror the query filename",
                }
            )

    # Two independent ways to bridge a pack's filename back to a manifest
    # query_id, both built when manifest is given:
    #
    # - by number: the legacy path, unchanged from before btc_names existed.
    #   Our internal manifest can use short ids ("q160") while BTC's actual
    #   file carries an arbitrary team/round prefix ("pack1_query-160-trake");
    #   query_number() on both sides is the bridge. _manifest_by_number
    #   reports (as an error) any query_id it cannot parse — correct when
    #   there is no other way to attribute a file, i.e. the non-btc_names
    #   default.
    # - by filename: 2026's own path. Its ids carry a phase prefix and skip
    #   numbers (query-p1-5-kis), which query_number() cannot parse at all
    #   (two numbers separated by non-digits) — so when the *importer* sets
    #   query_id equal to BTC's own file stem, the bridge is just
    #   query_id + ".csv", no number involved.
    #
    # Only built (and only tried) when btc_names is given: without BTC's own
    # filenames on hand there is nothing to check a guessed name against, and
    # the pre-existing numeric-only behaviour must stay exactly as it was.
    if manifest is None:
        expected_by_number: dict[str, tuple[str, dict[str, Any]]] = {}
        expected_by_filename: dict[str, tuple[str, dict[str, Any]]] = {}
    elif btc_names is not None:
        expected_by_filename = {
            f"{query_id}.csv": (query_id, spec) for query_id, spec in manifest.items()
        }
        expected_by_number = {}
        for query_id, spec in manifest.items():
            try:
                number = query_number(query_id)
            except ValueError:
                # Unresolvable by number is not an error here (unlike
                # _manifest_by_number's default behaviour) — under
                # btc_names this id may still resolve by filename, and
                # 2026's own ids never parse as a bare "<N>" at all.
                continue
            expected_by_number.setdefault(number, (query_id, spec))
    else:
        expected_by_filename = {}
        expected_by_number = _manifest_by_number(manifest, errors)
    covered: set[str] = set()
    seen_types: dict[str, str] = {}
    total_rows = 0
    for name in sorted(members):
        if name.lower().endswith((".xlsx", ".xls")):
            errors.append(
                {"row": 0, "field": name, "message": "Excel file — the format must be real CSV"}
            )
            continue
        if btc_names is not None and name not in btc_names:
            # Already reported as unattributable. Pattern-checking it too would
            # add "rename it to query-<N>-<type>.csv" — advice that produces a
            # name BTC still did not ask for.
            continue
        match = OFFICIAL_NAME_RE.match(name)
        if not match and btc_names is not None and name in btc_names:
            # BTC shipped this name. Their pattern beats ours; we only still
            # need the type off the tail to run the per-type row checks.
            match = LENIENT_NAME_RE.search(name)
            if match:
                warnings.append(
                    f"{name}: BTC's name does not match our query-<N>-<type>.csv "
                    "pattern — following BTC's, and reading the type off the tail"
                )
        if not match:
            errors.append(
                {
                    "row": 0,
                    "field": name,
                    "message": "filename must be query-<N>-{kis,qa,trake}.csv"
                    + (
                        f" (BTC shipped {btc_names[name]!r}, and no "
                        "{kis,qa,trake} type could be read off it)"
                        if btc_names is not None and name in btc_names
                        else ""
                    ),
                }
            )
            continue
        qtype = match.group(2)
        number = str(int(match.group(1)))
        if btc_names is None:
            # Normalized so query-007-kis.csv and query-7-kis.csv are recognized as
            # the same query rather than as two.
            if number in seen_types:
                errors.append(
                    {
                        "row": 0,
                        "field": name,
                        "message": f"two files for query {number}: {name} and "
                        f"query-{number}-{seen_types[number]}.csv",
                    }
                )
            seen_types[number] = qtype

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
            found = expected_by_filename.get(name) or expected_by_number.get(number)
            if found is None:
                reason = (
                    f"no manifest query_id packs to {name!r} by name or by number"
                    if btc_names is not None
                    else f"no manifest id maps to query-{number}-*.csv"
                )
                errors.append(
                    {
                        "row": 0,
                        "field": name,
                        "message": f"{name} belongs to no manifest query ({reason}) — an "
                        "unattributable file in the pack",
                    }
                )
            else:
                query_id, entry = found
                # The file exists for this query either way; a wrong type is
                # reported on its own rather than also as missing coverage.
                covered.add(query_id)
                if entry["type"] != qtype:
                    errors.append(
                        {
                            "row": 0,
                            "field": name,
                            "message": f"manifest says type {entry['type']!r} for {query_id}, "
                            f"filename says {qtype!r}",
                        }
                    )
                expected_events = entry.get("n_events")
                if qtype == "trake" and expected_events is None:
                    errors.append(
                        {
                            "row": 0,
                            "field": name,
                            "message": f"{query_id}: trake n_events is unresolved; "
                            "official validation must stop",
                        }
                    )

        for idx, row in enumerate(rows, start=1):
            video = row[0].strip() if row else ""
            if not video:
                # Well-formed CSV that names no video. The internal ranked
                # profile has always rejected it; this one did not look at the
                # first field at all (R3-01).
                errors.append(
                    {
                        "row": idx,
                        "field": name,
                        "message": "empty video name — the row identifies nothing and scores 0",
                    }
                )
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
                elif not row[2].strip():
                    # NEW-01: an empty third field is well-formed CSV that
                    # scores 0 on a question whose frames may be perfect.
                    # validate_aic_ranked_csv has always caught this; the
                    # official profile did not, and the UI export path only ran
                    # the official profile.
                    errors.append(
                        {
                            "row": idx,
                            "field": name,
                            "message": "empty Q&A answer — scores 0 even with the right frame",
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
            trake_frame_ids: list[int] = []
            for field_idx, cell in enumerate(row[1:], start=1):
                if qtype == "qa" and field_idx == 2:
                    continue
                try:
                    frame_id = int(cell.strip())
                except ValueError:
                    errors.append(
                        {
                            "row": idx,
                            "field": name,
                            "message": f"frame id {cell!r} is not an integer",
                        }
                    )
                    continue
                if frame_id < 0:
                    # The old test was `cell.lstrip("-").isdigit()`, which reads
                    # "-1" as the digit string "1" and passed it (R3-01). There
                    # is no negative keyframe index; a negative id is a sentinel
                    # or an arithmetic slip that reached the pack.
                    errors.append(
                        {
                            "row": idx,
                            "field": name,
                            "message": f"frame id {frame_id} is negative — keyframe indices start at 0",
                        }
                    )
                if qtype == "trake":
                    trake_frame_ids.append(frame_id)

            if qtype == "trake" and len(trake_frame_ids) >= 2:
                # Rules 3: "Thứ tự các Frame ID phải tuân theo thứ tự thời gian
                # của các events" — events cannot be reported out of order. The
                # DP path aic_trake.py builds is already strictly increasing, so
                # this only ever fires on a hand-edited row, but a manual fix
                # mid-round is exactly when it happens.
                decreasing_at = next(
                    (
                        i
                        for i in range(1, len(trake_frame_ids))
                        if trake_frame_ids[i] < trake_frame_ids[i - 1]
                    ),
                    None,
                )
                if decreasing_at is not None:
                    errors.append(
                        {
                            "row": idx,
                            "field": name,
                            "message": f"TRAKE frames {trake_frame_ids} are not in temporal "
                            f"order — event {decreasing_at + 1}'s frame "
                            f"{trake_frame_ids[decreasing_at]} comes before event "
                            f"{decreasing_at}'s frame {trake_frame_ids[decreasing_at - 1]}",
                        }
                    )
                for i in range(1, len(trake_frame_ids)):
                    if trake_frame_ids[i] == trake_frame_ids[i - 1]:
                        # Not an error: two events landing on the same keyframe
                        # can genuinely happen (a fast cut, a single-frame
                        # event). Worth flagging, not worth rejecting.
                        warnings.append(
                            f"{name} row {idx}: events {i} and {i + 1} share frame "
                            f"{trake_frame_ids[i]} — same keyframe for two different "
                            "events, worth a second look"
                        )

    missing: list[str] = []
    if manifest is not None:
        if btc_names is not None:
            # `covered` holds resolved query_ids directly. Every manifest id is
            # a fair candidate here — unlike the number-only path below, an id
            # that fails query_number() (2026's own, e.g. "query-p1-5-kis") is
            # not an error by itself under btc_names, so it must still be
            # checked for coverage rather than silently dropped.
            missing_ids = (query_id for query_id in manifest if query_id not in covered)
            missing_key = lambda q: q  # noqa: E731 - query_number() can't parse these ids
        else:
            # Unchanged from before btc_names existed: an id that fails
            # query_number() was already reported as its own error by
            # _manifest_by_number above and must not also show up here — it
            # was never added to expected_by_number, so it never was.
            missing_ids = (
                query_id
                for query_id in (qid for _n, (qid, _spec) in expected_by_number.items())
                if query_id not in covered
            )
            missing_key = lambda q: int(query_number(q))  # noqa: E731
        missing = sorted(missing_ids, key=missing_key)
        if missing:
            message = (
                f"{len(missing)} manifest query id(s) have no file: "
                f"{', '.join(missing[:5])}{' ...' if len(missing) > 5 else ''}"
            )
            if allow_partial:
                warnings.append(message)
            else:
                errors.append({"row": 0, "field": "coverage", "message": message})

    return {
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "profile": "official",
        "files": len(members),
        "total_rows": total_rows,
        "missing_queries": missing,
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
    manifest_mode = parser.add_mutually_exclusive_group()
    manifest_mode.add_argument(
        "--require-manifest",
        action="store_true",
        help="require --query-manifest; official_zip does this by default",
    )
    manifest_mode.add_argument(
        "--diagnostic-no-manifest",
        action="store_true",
        help="official_zip only: run format diagnostics without claiming official validation",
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
        "--allow-decoded-frames",
        action="store_true",
        help="aic_ranked_csv only (needs --mapped-only or --prequal, and "
        "--decoded-frames-log): accept a frame_id that is not a BTC keyframe when it "
        "lies inside that video's own frame span AND is listed in the decoded-frames "
        "log — the A4 filmstrip path, where a human picked a real decoded frame. The "
        "span alone cannot tell that apart from a --density guess, which is why the "
        "log is required. Each accepted row is reported as a warning. Off by default",
    )
    parser.add_argument(
        "--decoded-frames-log",
        help="aic_ranked_csv only (required by --allow-decoded-frames): path to the "
        "<ranked_csv>.decoded_frames.json sidecar /api/aic/export writes, listing the "
        "(video_id, frame_id) pairs an operator actually decoded and picked via A4",
    )
    parser.add_argument(
        "--expect-slots",
        type=int,
        help="aic_ranked_csv only: warn (or error with --strict-slots) when a "
        "query has fewer than this many slots",
    )
    parser.add_argument("--strict-slots", action="store_true", help="make --expect-slots an error")
    parser.add_argument(
        "--fail-on-duplicate-slots",
        action="store_true",
        help="aic_ranked_csv only: turn 'duplicate (video_id, frame_id)' from a "
        "warning into an error. Off by default (the pack is still well-formed "
        "without it), but the F3 centring bug produced 43 of these in the Round 1 "
        "rehearsal and the only signal was counting WARN lines by eye. Use it as "
        "the freeze gate: no duplicate slots, or no pack",
    )
    parser.add_argument(
        "--allow-partial",
        action="store_true",
        help="official_zip only: report manifest queries with no file as a warning "
        "instead of an error. Off by default — a short pack that exits 0 is how an "
        "incomplete submission gets uploaded under Force_Last",
    )
    parser.add_argument(
        "--query-files",
        help="official_zip only: directory (or glob) of the query .txt files BTC "
        "shipped for this round. Makes their filenames the authority — the pack "
        "must hold exactly '<query stem>.csv' for each, whatever prefix they use. "
        "Without this the name check tests our inferred query-<N>-<type> pattern, "
        "which is a guess (transcript 16/8, 2:11:31)",
    )
    parser.add_argument(
        "--prequal",
        action="store_true",
        help="fail-closed AIC prequal profile; requires --query-manifest and --corpus-dir",
    )
    args = parser.parse_args()
    aic_only_flags = {
        "--query-files": args.query_files is not None,
        "--query-manifest": args.query_manifest is not None,
        "--require-manifest": args.require_manifest,
        "--diagnostic-no-manifest": args.diagnostic_no_manifest,
        "--corpus-dir": args.corpus_dir is not None,
        "--mapped-only": args.mapped_only,
        "--allow-decoded-frames": args.allow_decoded_frames,
        "--decoded-frames-log": args.decoded_frames_log is not None,
        "--expect-slots": args.expect_slots is not None,
        "--strict-slots": args.strict_slots,
        "--prequal": args.prequal,
        "--allow-partial": args.allow_partial,
        "--fail-on-duplicate-slots": args.fail_on_duplicate_slots,
    }
    if args.format == "generic_csv":
        used = [flag for flag, enabled in aic_only_flags.items() if enabled]
        if used:
            parser.error(f"{', '.join(used)} only valid with --format aic_ranked_csv")
    if args.format == "official_zip":
        used = [
            flag
            for flag, enabled in aic_only_flags.items()
            if enabled
            and flag
            not in {
                "--query-manifest",
                "--require-manifest",
                "--diagnostic-no-manifest",
                "--allow-partial",
                "--query-files",
            }
        ]
        if used:
            parser.error(f"{', '.join(used)} not valid with --format official_zip")
    else:
        if args.allow_partial:
            parser.error("--allow-partial only valid with --format official_zip")
        if args.query_files:
            parser.error("--query-files only valid with --format official_zip")
        if args.diagnostic_no_manifest:
            parser.error("--diagnostic-no-manifest only valid with --format official_zip")
    if args.mapped_only and not args.corpus_dir:
        parser.error("--mapped-only requires --corpus-dir")
    if args.allow_decoded_frames and not (args.mapped_only or args.prequal):
        parser.error("--allow-decoded-frames requires --mapped-only or --prequal")
    if args.allow_decoded_frames and not args.decoded_frames_log:
        parser.error("--allow-decoded-frames requires --decoded-frames-log")
    if args.strict_slots and args.expect_slots is None:
        parser.error("--strict-slots requires --expect-slots")
    if args.prequal:
        if not args.query_manifest:
            parser.error("--prequal requires --query-manifest")
        if not args.corpus_dir:
            parser.error("--prequal requires --corpus-dir")
    require_manifest = args.require_manifest or (
        args.format == "official_zip" and not args.diagnostic_no_manifest
    )
    if require_manifest and not args.query_manifest:
        parser.error("official validation requires --query-manifest")

    print(f"[validate] Checking: {args.file} (format: {args.format})")
    result: dict[str, Any]
    if args.format == "official_zip":
        try:
            manifest = load_query_manifest(args.query_manifest) if args.query_manifest else None
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            parser.error(str(exc))
        try:
            btc_names = load_btc_query_files(args.query_files) if args.query_files else None
        except ValueError as exc:
            parser.error(str(exc))
        result = validate_official_submission(
            args.file,
            manifest=manifest,
            allow_partial=args.allow_partial,
            btc_names=btc_names,
        )
    elif args.format == "aic_ranked_csv":
        try:
            manifest = load_query_manifest(args.query_manifest) if args.query_manifest else None
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            parser.error(str(exc))
        if args.prequal:
            result = validate_aic_prequal_csv(
                args.file,
                manifest=manifest,
                corpus_dir=args.corpus_dir,
                allow_decoded_frames=args.allow_decoded_frames,
                decoded_frames_log=args.decoded_frames_log,
                expect_slots=args.expect_slots,
                strict_slots=args.strict_slots,
                fail_on_duplicate_slots=args.fail_on_duplicate_slots,
            )
        else:
            result = validate_aic_ranked_csv(
                args.file,
                manifest=manifest,
                corpus_dir=args.corpus_dir,
                mapped_only=args.mapped_only,
                allow_decoded_frames=args.allow_decoded_frames,
                decoded_frames_log=args.decoded_frames_log,
                expect_slots=args.expect_slots,
                strict_slots=args.strict_slots,
                fail_on_duplicate_slots=args.fail_on_duplicate_slots,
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
