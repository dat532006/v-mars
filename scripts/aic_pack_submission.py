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
    runs/pack_01/pack_verdict.json                <- upload_ready + why (R5-01)

.. warning::
   The layout below is the 2025 one and is NOT confirmed for 2026 (no AIC 2026
   competition is public yet). The query_id -> ``<N>`` mapping itself is not a
   guess, though — BTC hands out query files named
   ``query-<N>-<kis|qa|trake>.txt`` and expects the answer back under the same
   ``<N>`` (Codabench comp. 10187 submission guide, 2025 season). What needs
   checking before uploading is whether 2026 keeps this exact convention.
   ``--dry-run`` prints every filename so the mapping can be eyeballed.

R5-01: this used to be the only path to a full 100-query pack that had **no**
official-manifest gate at all — ``/api/aic/export`` refuses a pack judged
against anything but the configured official manifest (R4-01), but the CLI
packer accepted any ``--manifest`` and exited 0. The runbook's own "UI is
down" fallback sends an operator here, straight past the gate that review
round 4 just built. This script now runs the same
``backend.aic.official.is_official_manifest`` check ``/export`` does, refuses
(exit 2, nothing written) unless the manifest is official or ``--debug-pack``
says otherwise, and — when ``--zip`` is given — runs the official validator
itself and writes ``pack_verdict.json`` next to the zip with the same field
names ``/export`` returns, so there is exactly one place to read the verdict
regardless of which path produced the pack.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from backend.aic.console import ensure_utf8_console  # noqa: E402

# See console.ensure_utf8_console's docstring: --dry-run prints every packed
# filename/row, which can include Vietnamese Q&A answer_text.
ensure_utf8_console()

from backend.aic import official  # noqa: E402
from backend.aic.scoring import KISAnswer, QAAnswer, TrakeAnswer  # noqa: E402
from backend.aic.submission import (  # noqa: E402
    export_answers_aic_official,
    load_answers_aic_ranked_csv,
    official_filename,
)
from scripts.validate_submission import (  # noqa: E402
    load_query_manifest,
    validate_official_submission,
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


def _official_manifest_path(config: official.OfficialConfig) -> Path:
    """``config.manifest_path`` resolved the same way ``--manifest`` is below."""
    path = config.manifest_path
    return (path if path.is_absolute() else REPO_ROOT / path).resolve()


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
        "uploading it overwrites a complete submission with a shorter one. Does NOT by "
        "itself make the pack debug-only — a partial pack against the official manifest "
        "still needs --debug-pack to bypass upload_ready (it just can't reach it anyway, "
        "since coverage_ok requires nothing missing).",
    )
    parser.add_argument(
        "--debug-pack",
        action="store_true",
        help='"I know this pack is not being judged against the official manifest." '
        "(R5-01, mirrors /api/aic/export's debug_export). Without this flag, packing "
        "against anything but the configured official manifest "
        "(AIC_OFFICIAL_MANIFEST / AIC_EXPECTED_QUERIES, default "
        "data/eval/query_manifest_btc.jsonl @ 100) is refused before a byte is written. "
        "With it, the pack is written but pack_verdict.json's upload_ready is forced "
        "false, and a DO_NOT_UPLOAD.txt lands next to the zip.",
    )
    args = parser.parse_args()

    grouped = load_answers_aic_ranked_csv(args.submission)
    manifest_path = Path(args.manifest).resolve()
    query_types = load_manifest(manifest_path)

    # R5-01: is this the manifest the competition is scored against? Same
    # check /api/aic/export runs (backend/aic/official.py), run here because
    # the runbook's own "UI is down" fallback is this script — the gate must
    # not disappear on that path. Refused before any of the checks below that
    # do touch disk (a half-written runs/pack_* is exactly the kind of
    # artifact that gets uploaded at 2 a.m. because it looked like the newest
    # one).
    config = official.load_official_config()
    official_path = _official_manifest_path(config)
    # R6-08: print the ruler on *every* run, including the ones that pass. The
    # packer reads these env vars per invocation (unlike /export, which reads
    # them once at import), so a stray AIC_OFFICIAL_MANIFEST left in a shell
    # profile silently redefines "official" for this run only. If the ruler is
    # only printed on failure, the run where it matters most — the one that
    # passes against the wrong ruler — is the one that says nothing.
    print(
        f"official ruler: {official_path.as_posix()} @ {config.expected_queries} queries "
        f"(sha pin: {'on' if config.sha256_pin else 'off'})"
    )
    manifest_sha = official.sha256_file(manifest_path)
    manifest_is_official = official.is_official_manifest(
        manifest_path,
        len(query_types),
        official_path=official_path,
        expected_queries=config.expected_queries,
        sha256_pin=config.sha256_pin,
        manifest_sha256=manifest_sha,
    )
    if not manifest_is_official and not args.debug_pack:
        print(
            f"ERROR: this pack is not being judged against the official manifest "
            f"({official_path.as_posix()}, {config.expected_queries} queries): got "
            f"{manifest_path.as_posix()} with {len(query_types)} queries. Coverage "
            f"against a smaller manifest is not coverage — a one-query pack covers a "
            f"one-query manifest completely. Point --manifest at the official manifest, "
            f"or pass --debug-pack to pack a deliberate debug pack (which can never be "
            f"upload-ready).",
            file=sys.stderr,
        )
        return 2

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

    # R5-01: run the same official validator /api/aic/export runs, and write
    # one verdict file with the same field names export_manifest.json uses —
    # one place to read "is this actually uploadable", regardless of which
    # path produced the pack. `_official_members` (inside the validator)
    # accepts either the zip or the out-dir, so this runs even without --zip.
    manifest_spec = load_query_manifest(manifest_path)
    verdict = validate_official_submission(
        str(result), manifest=manifest_spec, allow_partial=args.allow_partial
    )
    # Independent of the validator's own (possibly allow_partial-softened)
    # verdict: coverage_ok means "proven complete", never "nobody objected".
    coverage_ok = bool(query_types) and not unanswered and manifest_is_official
    upload_ready = bool(verdict.get("valid")) and coverage_ok and not args.debug_pack

    # R6-03: parity with /api/aic/export — a zip that did not earn the verdict
    # does not keep the name the operator asked for. Only the refusing direction
    # renames: a valid pack keeps whatever --zip named it, since an operator may
    # have a legitimate reason to name a good pack something else.
    zip_final = Path(args.zip_path) if args.zip_path else None
    if zip_final is not None and not upload_ready:
        renamed = zip_final.parent / official.submission_zip_name(
            upload_ready=False, debug=args.debug_pack
        )
        zip_final = zip_final.rename(renamed)
        print(f"renamed the zip to {zip_final.name}: this pack is not upload-ready")
    zip_sha = official.sha256_file(zip_final) if zip_final is not None else ""

    out_dir = Path(args.out_dir)
    pack_verdict = {
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "out_dir": str(out_dir),
        "zip_path": str(zip_final) if zip_final is not None else "",
        "zip_sha256": zip_sha,
        "manifest_path": str(manifest_path),
        "manifest_sha256": manifest_sha,
        "manifest_queries": len(query_types),
        "manifest_is_official": manifest_is_official,
        "expected_queries": config.expected_queries,
        "official_manifest": official_path.as_posix(),
        "debug_pack": args.debug_pack,
        "missing_queries": unanswered,
        "validator_valid": bool(verdict.get("valid")),
        "validator_errors": verdict.get("errors", []),
        "coverage_ok": coverage_ok,
        "upload_ready": upload_ready,
    }
    # R6-05: beside the zip, which is what this module's own docstring and
    # runbook §7/§12 already promise; the code wrote it to --out-dir instead, so
    # a --zip pointing anywhere else left the verdict in a different directory
    # from the artifact it judges. The docs described the better behaviour, so
    # the code moved rather than the docs. With the usual invocation
    # (--zip inside --out-dir) this is the same path it always was.
    verdict_path = (zip_final.parent if zip_final is not None else out_dir) / "pack_verdict.json"
    verdict_path.write_text(
        json.dumps(pack_verdict, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"verdict: upload_ready={upload_ready} -> {verdict_path}")

    if not upload_ready:
        # R6-02/R6-04: written for every non-ready pack, not only --debug-pack,
        # and next to the out_dir when there is no --zip. The old condition was
        # `args.debug_pack and args.zip_path`, so the two most likely real
        # failures on the day — an incomplete pack, and a pack built without
        # --zip — got no sentinel at all.
        reasons = []
        if args.debug_pack:
            reasons.append("--debug-pack — this pack was never meant to be submitted")
        if not manifest_is_official:
            reasons.append(
                f"manifest is not the official one (got {manifest_path.as_posix()} with "
                f"{len(query_types)} queries)"
            )
        if unanswered:
            reasons.append(
                f"{len(unanswered)} manifest query(ies) have no answers: {unanswered[:5]}"
            )
        if not verdict.get("valid"):
            reasons.append(f"official validator rejected the pack: {verdict.get('errors', [])[:3]}")
        sentinel_dir = zip_final.parent if zip_final is not None else out_dir
        (sentinel_dir / official.SENTINEL_NAME).write_text(
            official.sentinel_text(
                reasons,
                official_path=official_path,
                expected_queries=config.expected_queries,
            ),
            encoding="utf-8",
        )
        print(
            f"WARNING: pack is NOT upload-ready (validator_valid={pack_verdict['validator_valid']} "
            f"coverage_ok={coverage_ok} manifest_is_official={manifest_is_official} "
            f"debug_pack={args.debug_pack})",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
