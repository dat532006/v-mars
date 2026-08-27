"""Submission export — two adapters over one adapter-agnostic representation
(query_id, ranked list of answers).

- ``aic_ranked_csv`` — the **internal working format**. One row per submitted
  slot with an explicit ``rank`` column (1-indexed) and a header, all queries
  in one file. This is what ``aic_search``/``aic_trake`` emit and what
  ``aic_fuse``/``aic_eval`` consume: the header and the ``query_id``/``rank``
  columns make read-back unambiguous, which the official format cannot do.
- ``aic_official`` — the **upload format**, added 2026-08-08 once the real
  spec was recovered from Codabench comp. 10187 (AIC 2025 Bảng A). One
  headerless CSV *per query* inside a folder named ``submission``, zipped.

Keep the two apart: score and fuse on ``aic_ranked_csv``, convert to
``aic_official`` only as the last step before upload.

Deliberately named ``aic_ranked_csv``, not ``generic_csv`` — the pre-existing
``scripts/validate_submission.py`` / ``backend/services/submission_service.py``
already use ``generic_csv`` for a *different* shape (one row per query, no
rank column) backing the interactive-round single-answer workflow. Reusing
the name across two incompatible schemas would be a standing trap for anyone
wiring up a validator or CLI flag later.

.. warning::
   The official layout below is **AIC 2025**'s, not AIC 2026's. BTC stated the
   task is largely unchanged year over year. Re-verify before the first
   upload: 2026's evaluation platform is unconfirmed as of 2026-08-12 (no AIC
   2026 competition is public on Codabench yet).

   The filename convention ``query-<N>-<type>.csv`` and the mapping from our
   internal ``query_id`` to ``<N>`` are **not a guess** — BTC hands out query
   files named ``query-<N>-<kis|qa|trake>.txt`` and expects the answer file
   back under the same ``<N>`` (confirmed on Codabench comp. 10187's
   submission-guide page, 2025 season). What is unconfirmed is only whether
   2026 keeps this exact convention. See
   ``docs/Competition/aic2026_official_rules_digest.md`` §5.4.
"""

from __future__ import annotations

import csv
import re
import zipfile
from collections.abc import Mapping
from pathlib import Path

from backend.aic.atomic_io import atomic_write_text
from backend.aic.scoring import KISAnswer, QAAnswer, TrakeAnswer

Answer = KISAnswer | QAAnswer | TrakeAnswer

MAX_SLOTS_PER_QUERY = 100

#: Folder name the CSVs must sit in before zipping. Fixed by the rules
#: ("đặt tất cả CSV vào thư mục tên ``submission``, rồi zip cả thư mục đó") —
#: zipping loose CSVs is one of the five errors BTC calls out.
SUBMISSION_DIR_NAME = "submission"

#: Query-type suffixes that make up the official filename.
OFFICIAL_QUERY_TYPES = ("kis", "qa", "trake")

#: Rules cap the Q&A answer string at 100 characters.
MAX_ANSWER_CHARS = 100

#: Fixed timestamp so repeated packs of identical answers are byte-identical
#: and therefore hashable as evidence (repo convention). Zip stores no tz.
_ZIP_TIMESTAMP = (1980, 1, 1, 0, 0, 0)


def _answer_row(rank: int, answer: Answer) -> dict[str, str]:
    if isinstance(answer, KISAnswer):
        return {
            "rank": str(rank),
            "video_id": answer.video_id,
            "frame_id": str(answer.frame_id),
            "answer_text": "",
        }
    if isinstance(answer, QAAnswer):
        return {
            "rank": str(rank),
            "video_id": answer.video_id,
            "frame_id": str(answer.frame_id),
            "answer_text": answer.answer,
        }
    if isinstance(answer, TrakeAnswer):
        return {
            "rank": str(rank),
            "video_id": answer.video_id,
            "frame_id": ",".join(str(f) for f in answer.frame_ids),
            "answer_text": "",
        }
    raise TypeError(f"unsupported answer type: {type(answer)!r}")


def _validate_answers(query_answers: dict[str, list[Answer]]) -> None:
    """Validate the complete payload before creating an output artifact."""
    supported = (KISAnswer, QAAnswer, TrakeAnswer)
    for query_id, answers in query_answers.items():
        if len(answers) > MAX_SLOTS_PER_QUERY:
            raise ValueError(
                f"{query_id}: {len(answers)} answers exceeds the {MAX_SLOTS_PER_QUERY}-slot ceiling"
            )
        for answer in answers:
            if not isinstance(answer, supported):
                raise TypeError(f"unsupported answer type: {type(answer)!r}")


def export_answers_aic_ranked_csv(
    query_answers: dict[str, list[Answer]],
    output_path: Path | str,
) -> Path:
    """Write ranked answers for every query to a single CSV: aic_ranked_csv adapter.

    One row per submitted slot: ``query_id, rank, video_id, frame_id, answer_text``.
    ``rank`` is 1-indexed submission order (rank 1 = the answer we believe most).
    Enforces the 100-slot-per-query ceiling (rules 2.2: "tối đa 100 câu trả lời").
    """
    _validate_answers(query_answers)
    output_path = Path(output_path)

    with atomic_write_text(output_path) as handle:
        writer = csv.DictWriter(
            handle, fieldnames=["query_id", "rank", "video_id", "frame_id", "answer_text"]
        )
        writer.writeheader()
        for query_id, answers in query_answers.items():
            for rank, answer in enumerate(answers, start=1):
                row = _answer_row(rank, answer)
                writer.writerow({"query_id": query_id, **row})
    return output_path


# --------------------------------------------------------------------------- #
# aic_official — the upload format
# --------------------------------------------------------------------------- #
def _official_row(answer: Answer) -> list[str]:
    """One official CSV row. No rank column: rank *is* the row position."""
    if isinstance(answer, KISAnswer):
        return [answer.video_id, str(answer.frame_id)]
    if isinstance(answer, QAAnswer):
        return [answer.video_id, str(answer.frame_id), answer.answer]
    if isinstance(answer, TrakeAnswer):
        return [answer.video_id, *(str(f) for f in answer.frame_ids)]
    raise TypeError(f"unsupported answer type: {type(answer)!r}")


#: A query id must reduce to the official ``<N>`` with no ambiguity: an optional
#: short letter prefix, then 1-4 digits, nothing else. Anything looser is a
#: filename bug waiting to happen — ``"q104 "`` used to produce
#: ``query-q104 -kis.csv`` and ``"../../pwned"`` used to write outside the
#: export directory entirely (R07). Both were accepted by every layer.
#:
#: This is a *guess* of BTC's numbering, not the only legal id shape — see
#: :data:`SAFE_QUERY_ID_RE` for the one the API edge actually enforces.
QUERY_ID_RE = re.compile(r"^[A-Za-z]{0,4}([0-9]{1,4})$")

#: What the API edge (``AicExportQuery._canonical_query_id``) accepts, and the
#: only property it actually needs to guarantee: no path separator, no ``..``,
#: no leading dot/dash, no whitespace or control character — the R07 payloads
#: above still fail this. It is deliberately wider than :data:`QUERY_ID_RE`:
#: BTC's 2026 query files carry a phase prefix in the id itself
#: (``query-p1-5-kis``, set by ``scripts/aic_import_btc_package.py`` to the
#: file's own stem — see docs/Reports/Round1/SoiMat_24Cau_Dem_21_8_2026.md §0), which
#: QUERY_ID_RE cannot parse at all. Rejecting that shape at the edge would make
#: it impossible to ever export a 2026-numbered query, official filename or
#: not. What actually decides the filename is unchanged: either an exact match
#: in a caller-supplied ``filenames`` map (BTC's own name, via
#: :func:`export_answers_aic_official`'s ``filenames`` and
#: ``scripts/aic_pack_submission.btc_filenames``) or, failing that,
#: :func:`official_filename` — which still raises for anything QUERY_ID_RE
#: cannot reduce to ``<N>``, so an id this regex lets through but that has no
#: BTC file behind it still fails loudly instead of guessing.
SAFE_QUERY_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$")


def query_number(query_id: str) -> str:
    """The official ``<N>`` for ``query_id`` (``q101`` -> ``101``).

    Raises rather than falling back to the raw id: a query id that cannot be
    mapped has no valid official filename, and inventing one produces a file BTC
    cannot attribute to any query — a silent zero. Leading zeros are dropped, so
    ``q007`` and ``q7`` map to the same ``<N>`` and collide loudly in
    :func:`export_answers_aic_official` instead of yielding two files for one
    query.
    """
    match = QUERY_ID_RE.match(query_id or "")
    if match is None:
        raise ValueError(
            f"query_id {query_id!r} has no official query number: expected an optional "
            f"letter prefix then 1-4 digits (e.g. 'q101', '140')"
        )
    return str(int(match.group(1)))


def official_filename(query_id: str, query_type: str) -> str:
    """Official per-query filename: ``query-<N>-<type>.csv``.

    ``<N>`` comes from :func:`query_number`. This mapping is **unverified
    against BTC** — see the module warning. Pass an explicit ``filenames``
    mapping to ``export_answers_aic_official`` to override it wholesale.
    """
    query_type = query_type.lower()
    if query_type not in OFFICIAL_QUERY_TYPES:
        raise ValueError(f"{query_id}: query type {query_type!r} not one of {OFFICIAL_QUERY_TYPES}")
    return f"query-{query_number(query_id)}-{query_type}.csv"


_TYPE_BY_ANSWER = {KISAnswer: "kis", QAAnswer: "qa", TrakeAnswer: "trake"}


def _validate_official(
    query_answers: Mapping[str, list[Answer]],
    query_types: Mapping[str, str],
) -> None:
    """Fail closed on everything the official reader would reject."""
    _validate_answers(dict(query_answers))
    for query_id, answers in query_answers.items():
        if query_id not in query_types:
            raise ValueError(
                f"{query_id}: no query type given (need one of {OFFICIAL_QUERY_TYPES})"
            )
        declared = query_types[query_id].lower()
        if declared not in OFFICIAL_QUERY_TYPES:
            raise ValueError(
                f"{query_id}: query type {declared!r} not one of {OFFICIAL_QUERY_TYPES}"
            )
        for answer in answers:
            actual = _TYPE_BY_ANSWER[type(answer)]
            if actual != declared:
                raise ValueError(
                    f"{query_id}: manifest says {declared!r} but got a {actual!r} answer"
                )
            if answer.video_id.lower().endswith(".mp4"):
                raise ValueError(
                    f"{query_id}: video id {answer.video_id!r} must not carry the .mp4 extension"
                )
            if isinstance(answer, QAAnswer) and not answer.answer.strip():
                # An empty third field parses fine and uploads fine; it just
                # scores 0 on a task the frames were already right for. The
                # internal validator has always caught this
                # (validate_aic_ranked_csv "empty qa answer"); the official
                # export path used to write it out anyway (NEW-01).
                raise ValueError(
                    f"{query_id}: Q&A answer is empty — an empty answer scores 0 even when "
                    f"the frame is correct. Fill the answer box before exporting."
                )
            if isinstance(answer, QAAnswer) and len(answer.answer) > MAX_ANSWER_CHARS:
                raise ValueError(
                    f"{query_id}: answer is {len(answer.answer)} chars, "
                    f"over the {MAX_ANSWER_CHARS}-char ceiling"
                )
            if isinstance(answer, TrakeAnswer) and not answer.frame_ids:
                raise ValueError(f"{query_id}: TRAKE answer has no frames")


def export_answers_aic_official(
    query_answers: Mapping[str, list[Answer]],
    query_types: Mapping[str, str],
    output_dir: Path | str,
    *,
    filenames: Mapping[str, str] | None = None,
    zip_path: Path | str | None = None,
) -> Path:
    """Write the official upload layout: ``<output_dir>/submission/*.csv``.

    One headerless UTF-8 CSV per query, at most 100 rows, rank implied by row
    order. ``query_types`` maps query_id -> ``kis``/``qa``/``trake`` (the shape
    of ``data/eval/query_manifest_btc.jsonl``). Pass ``zip_path`` to also
    produce the zip that actually gets uploaded — the archive contains the
    ``submission/`` folder itself, not loose CSVs.

    Returns the submission directory (or ``zip_path`` when zipping).
    """
    _validate_official(query_answers, query_types)
    submission_dir = Path(output_dir) / SUBMISSION_DIR_NAME
    resolved_dir = submission_dir.resolve()

    written: list[Path] = []
    for query_id, answers in query_answers.items():
        if filenames is not None and query_id in filenames:
            name = filenames[query_id]
        else:
            name = official_filename(query_id, query_types[query_id])
        target = submission_dir / name
        # Containment check. `official_filename` can no longer produce a path
        # component, but `filenames` is caller-supplied and this is the last
        # place before bytes hit the disk (R07).
        try:
            target.resolve().relative_to(resolved_dir)
        except ValueError:
            raise ValueError(
                f"{query_id}: filename {name!r} would write outside {submission_dir}"
            ) from None
        if target in written:
            raise ValueError(f"{query_id}: filename {name!r} collides with an earlier query")
        with atomic_write_text(target) as handle:
            writer = csv.writer(handle)  # QUOTE_MINIMAL: quotes only when needed
            for answer in answers:
                writer.writerow(_official_row(answer))
        written.append(target)

    if zip_path is None:
        return submission_dir

    zip_path = Path(zip_path)
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for target in sorted(written):
            info = zipfile.ZipInfo(f"{SUBMISSION_DIR_NAME}/{target.name}", date_time=_ZIP_TIMESTAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, target.read_bytes())
    return zip_path


def load_answers_aic_ranked_csv(path: Path | str) -> dict[str, list[dict[str, str]]]:
    """Read back an aic_ranked_csv submission, grouped by query_id in rank order."""
    path = Path(path)
    grouped: dict[str, list[dict[str, str]]] = {}
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            grouped.setdefault(row["query_id"], []).append(row)
    for rows in grouped.values():
        rows.sort(key=lambda r: int(r["rank"]))
    return grouped
