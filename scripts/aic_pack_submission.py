"""Pack an ``aic_ranked_csv`` working file into the official upload zip.

The last step before upload, and the only place the official layout is
produced. Everything upstream (search, fusion, eval) stays on the internal
``aic_ranked_csv`` format, which keeps ranks explicit and is scoreable.

    py scripts/aic_pack_submission.py runs/fused.csv \\
        --manifest data/eval/query_manifest_btc.jsonl \\
        --out-dir runs/pack_01 --zip runs/pack_01/submission.zip

Layout produced (rules of AIC 2025 Bảng A, Codabench comp. 10187):

    runs/pack_01/submission/query-101-kis.csv     <- no header, <=100 rows
    runs/pack_01/submission/query-140-qa.csv
    runs/pack_01/submission.zip                   <- contains submission/...

.. warning::
   Filename convention and the query_id -> ``<N>`` mapping are the 2025 ones
   and are NOT confirmed for 2026. Check the BTC document before uploading;
   ``--dry-run`` prints every filename so the mapping can be eyeballed.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.console import ensure_utf8_console  # noqa: E402

# See console.ensure_utf8_console's docstring: --dry-run prints every packed
# filename/row, which can include Vietnamese Q&A answer_text.
ensure_utf8_console()

from backend.aic.scoring import KISAnswer, QAAnswer, TrakeAnswer  # noqa: E402
from backend.aic.submission import (  # noqa: E402
    export_answers_aic_official,
    load_answers_aic_ranked_csv,
    official_filename,
)


def load_manifest(path: Path) -> dict[str, str]:
    """Read ``{"query_id": ..., "type": ...}`` lines into a query_id -> type map."""
    types: dict[str, str] = {}
    with path.open(encoding="utf-8") as handle:
        for lineno, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise SystemExit(f"{path}:{lineno}: bad JSON: {exc}") from exc
            try:
                types[record["query_id"]] = record["type"]
            except KeyError as exc:
                raise SystemExit(f"{path}:{lineno}: missing key {exc}") from exc
    if not types:
        raise SystemExit(f"{path}: manifest is empty")
    return types


def rows_to_answers(rows: list[dict[str, str]], query_type: str, query_id: str):
    """Rebuild typed answers from aic_ranked_csv rows, in rank order."""
    answers = []
    for row in rows:
        video_id = row["video_id"]
        raw_frame = row["frame_id"]
        if query_type == "trake":
            frames = tuple(int(part) for part in raw_frame.split(",") if part.strip())
            if not frames:
                raise SystemExit(f"{query_id}: TRAKE row has no frame ids")
            answers.append(TrakeAnswer(video_id=video_id, frame_ids=frames))
        elif query_type == "qa":
            answers.append(
                QAAnswer(
                    video_id=video_id,
                    frame_id=int(raw_frame),
                    answer=row.get("answer_text", ""),
                )
            )
        else:
            answers.append(KISAnswer(video_id=video_id, frame_id=int(raw_frame)))
    return answers


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("submission", help="aic_ranked_csv file (from aic_search / aic_fuse)")
    parser.add_argument(
        "--manifest",
        required=True,
        help="JSONL of {query_id, type} — e.g. data/eval/query_manifest_btc.jsonl",
    )
    parser.add_argument("--out-dir", required=True, help="parent of the submission/ folder")
    parser.add_argument("--zip", dest="zip_path", help="also write the upload zip here")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print the planned filenames and row counts, write nothing",
    )
    parser.add_argument(
        "--allow-partial",
        action="store_true",
        help="pack even though some manifest queries have no answers. Off by default: "
        "an incomplete pack used to exit 0 with only a warning, and under Force_Last "
        "uploading it overwrites a complete submission with a shorter one",
    )
    args = parser.parse_args()

    grouped = load_answers_aic_ranked_csv(args.submission)
    query_types = load_manifest(Path(args.manifest))

    missing = sorted(set(grouped) - set(query_types))
    if missing:
        print(
            f"ERROR: {len(missing)} query id(s) in the submission are absent from the "
            f"manifest: {', '.join(missing[:5])}{' ...' if len(missing) > 5 else ''}",
            file=sys.stderr,
        )
        return 2
    unanswered = sorted(set(query_types) - set(grouped))
    if unanswered:
        label = "WARNING" if args.allow_partial else "ERROR"
        print(
            f"{label}: {len(unanswered)} manifest query id(s) have no answers and will "
            f"produce no file: {', '.join(unanswered[:5])}"
            f"{' ...' if len(unanswered) > 5 else ''}",
            file=sys.stderr,
        )
        if not args.allow_partial:
            # R04: this used to warn and return 0, so a 90-of-100 pack looked
            # like a success in every log and every exit code above it.
            print(
                "ERROR: refusing to pack an incomplete submission; pass --allow-partial "
                "if a subset really is intended",
                file=sys.stderr,
            )
            return 2

    query_answers = {
        query_id: rows_to_answers(rows, query_types[query_id].lower(), query_id)
        for query_id, rows in grouped.items()
    }

    if args.dry_run:
        for query_id in sorted(query_answers):
            name = official_filename(query_id, query_types[query_id])
            print(f"{name}\t{len(query_answers[query_id])} rows")
        print(f"\n{len(query_answers)} file(s) would be written under {args.out_dir}/submission/")
        return 0

    try:
        result = export_answers_aic_official(
            query_answers,
            query_types,
            args.out_dir,
            zip_path=args.zip_path,
        )
    except (ValueError, TypeError) as exc:
        # Empty Q&A answer, a query_id with no official number, a filename
        # collision: all real refusals, and an operator at 2 a.m. needs the
        # reason on one line, not a traceback.
        print(f"ERROR: refusing to pack: {exc}", file=sys.stderr)
        return 2
    total = sum(len(v) for v in query_answers.values())
    print(f"wrote {len(query_answers)} file(s), {total} row(s) -> {result}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
