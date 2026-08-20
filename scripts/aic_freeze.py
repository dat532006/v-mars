"""Freeze the artifacts a submission rests on, and prove later that they held.

Freezing is the moment the answer stops being editable. Everything after it —
packing, validating, the pointer — must be provably about the same bytes a
human approved, and the only way to say that afterwards is to have written the
hashes down before.

    py scripts/aic_freeze.py --out runs/r1/freeze.json \\
        --ranked runs/r1/reviewed_FINAL.csv \\
        --pin runs/r1/approval_ledger.jsonl \\
        --pin runs/r1/collision_sheet.csv \\
        --live runs/r1/run_manifest.json

    py scripts/aic_freeze.py --verify runs/r1/freeze.json

``--ranked`` is the file the pack is built from; its hash is repeated at the top
level as ``reviewed_final_sha256`` because that is the value
``aic_pack_submission.py --expect-ranked-sha256`` consumes. Machine reads it,
not an operator comparing two hex strings on a screen at 2 a.m.

**Why ``--live`` exists (finding F5).** The Round 1 rehearsal's freeze pinned
the hash of ``run_manifest.json``, an append-only log that the *pack* and
*validator* stages then wrote two more entries into. Re-checking the freeze the
next morning reported a mismatch on a file nobody had tampered with, which is
the most expensive kind of false alarm: it looks exactly like a corrupted
submission and it appears at the hour with the least time to investigate. A
freeze may only pin what is finished. Anything still being written is declared
``--live``, recorded by path with a null hash and a reason, and left out of the
integrity check. The final pointer — written last, when nothing writes any
more — is where a live log's hash belongs.

``--verify`` re-hashes every pinned artifact and exits non-zero on the first
mismatch, so "has anything moved since freeze" is one command with an exit code
rather than a reading exercise.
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

ensure_utf8_console()

from backend.aic.official import sha256_file  # noqa: E402

LIVE_NOTE = (
    "deliberately not hashed: this file is still being appended to after the "
    "freeze (F5). Its final hash belongs in FINAL_SUBMISSION_POINTER.json, "
    "which is written last."
)


def _relative(path: Path) -> str:
    """Repo-relative when it can be, absolute otherwise — stable across machines."""
    resolved = path.resolve()
    try:
        return resolved.relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return resolved.as_posix()


def build_freeze(
    *,
    ranked: Path | None,
    pinned: list[Path],
    live: list[Path],
    note: str = "",
) -> dict:
    """The freeze record. Raises ``SystemExit`` rather than freezing something wrong."""
    ordered: list[Path] = []
    if ranked is not None:
        ordered.append(ranked)
    for path in pinned:
        if not any(path.resolve() == seen.resolve() for seen in ordered):
            ordered.append(path)

    live_resolved = {path.resolve() for path in live}
    for path in ordered:
        if not path.is_file():
            raise SystemExit(f"ERROR: refusing to freeze a missing artifact: {path}")
        if path.resolve() in live_resolved:
            # Pinning it and declaring it live are contradictory instructions,
            # and guessing which one was meant is how F5 got shipped the first
            # time.
            raise SystemExit(
                f"ERROR: {path} is both --pin and --live. A file is either finished "
                f"(pin it) or still being written (declare it live); it cannot be both"
            )
    for path in live:
        if not path.is_file():
            raise SystemExit(f"ERROR: --live names a file that does not exist: {path}")

    record: dict = {
        "frozen_at": datetime.now(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z"),
        "ranked_path": _relative(ranked) if ranked is not None else "",
        "reviewed_final_sha256": sha256_file(ranked) if ranked is not None else "",
        "pinned": [{"path": _relative(path), "sha256": sha256_file(path)} for path in ordered],
        "live": [{"path": _relative(path), "sha256": None, "note": LIVE_NOTE} for path in live],
    }
    if note:
        record["note"] = note
    return record


def verify_freeze(freeze_path: Path) -> tuple[list[str], int]:
    """``(problems, checked)`` — re-hash every pinned artifact against disk."""
    record = json.loads(freeze_path.read_text(encoding="utf-8"))
    problems: list[str] = []
    checked = 0
    for entry in record.get("pinned", []):
        path = Path(entry["path"])
        if not path.is_absolute():
            path = REPO_ROOT / path
        if not path.is_file():
            problems.append(f"{entry['path']}: pinned at freeze, missing now")
            continue
        actual = sha256_file(path)
        checked += 1
        if actual != entry.get("sha256"):
            problems.append(f"{entry['path']}: frozen {entry.get('sha256')}, on disk {actual}")
    return problems, checked


def duplicate_slots(path: Path) -> dict | None:
    """``None`` when no query answers twice with one identity, else a summary.

    Identity is ``(video_id, whole frame tuple)``, the same rule
    ``scripts/aic_collision_report.row_identity`` and ``validate_submission``
    apply, so the freeze gate, the report that lists the groups and the
    validator cannot disagree about whether a file is clean.

    **A TRAKE tuple is one identity, not ``n_events`` of them (F10).** Expanding
    it was this gate's own bug: on BTC's 24-query round-1 package it counted
    1137 phantom duplicates -- every TRAKE row sharing an opening moment with
    another -- and refused to freeze a ranking that had nothing wrong with it.
    Worse, it did so on the machine ranking *before* centring, so there was no
    collision review that could have cleared it. The 81-query rehearsal set was
    71 KIS + 10 Q&A and hid this completely.

    A row naming the same frame twice inside its own tuple stays a TRAKE
    cardinality fault for the validator to report; it is not two ranks colliding
    and this gate no longer turns it into one.
    """
    import csv

    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or "query_id" not in reader.fieldnames:
            return None  # not a ranked CSV; nothing for this gate to say
        seen: dict[str, dict[tuple[str, tuple[int, ...]], int]] = {}
        for row in reader:
            query_id = (row.get("query_id") or "").strip()
            video_id = (row.get("video_id") or "").strip()
            if not video_id:
                continue
            frames: list[int] = []
            for part in (row.get("frame_id") or "").split(","):
                part = part.strip()
                if part:
                    try:
                        frames.append(int(part))
                    except ValueError:
                        continue
            if not frames:
                continue
            identity = (video_id, tuple(frames))
            counts = seen.setdefault(query_id, {})
            counts[identity] = counts.get(identity, 0) + 1

    detail: list[str] = []
    count = 0
    groups = 0
    queries = set()
    for query_id, counts in seen.items():
        for (video_id, frames), n in counts.items():
            if n > 1:
                count += n - 1
                groups += 1
                queries.add(query_id)
                shown = ",".join(str(f) for f in frames)
                detail.append(f"{query_id} {video_id}:{shown} x{n}")
    if not count:
        return None
    return {
        "count": count,
        "groups": groups,
        "queries": len(queries),
        "detail": sorted(detail),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", help="where to write the freeze record")
    parser.add_argument(
        "--ranked",
        help="the reviewed ranked CSV the pack is built from. Pinned like any other "
        "artifact, and its hash is also surfaced as reviewed_final_sha256 for "
        "aic_pack_submission.py --expect-ranked-sha256",
    )
    parser.add_argument(
        "--pin",
        action="append",
        default=[],
        metavar="PATH",
        help="repeatable: another finished artifact to hash (ledger, decisions sheet, "
        "collision sheet, Q&A log)",
    )
    parser.add_argument(
        "--live",
        action="append",
        default=[],
        metavar="PATH",
        help="repeatable: a file that is still being appended to. Recorded by path "
        "with a null hash and left out of --verify (F5)",
    )
    parser.add_argument("--note", default="", help="free-text note stored in the record")
    parser.add_argument(
        "--verify",
        metavar="FREEZE_JSON",
        help="re-hash the pinned artifacts of an existing freeze; exit 1 if any moved",
    )
    args = parser.parse_args(argv)

    if args.verify:
        if args.out or args.ranked or args.pin or args.live:
            parser.error("--verify takes no other arguments")
        freeze_path = Path(args.verify)
        if not freeze_path.is_file():
            print(f"ERROR: no such freeze record: {freeze_path}", file=sys.stderr)
            return 2
        problems, checked = verify_freeze(freeze_path)
        for problem in problems:
            print(f"  MUTATED: {problem}")
        if problems:
            print(
                f"FAIL: {len(problems)} of {checked + len(problems)} pinned artifact(s) "
                f"changed since {freeze_path}",
                file=sys.stderr,
            )
            return 1
        print(f"OK: {checked} pinned artifact(s) unchanged since freeze ({freeze_path})")
        return 0

    if not args.out:
        parser.error("--out is required unless --verify is given")
    if not args.ranked and not args.pin:
        parser.error("nothing to freeze: give --ranked and/or at least one --pin")

    # F3: freezing is the moment the answer stops being editable, so it is the
    # last place a wasted slot can still be recovered. A ranking with two ranks
    # on one (video_id, frame_id) has spent two of that query's 100 guesses on
    # one identity; the Round 1 rehearsal froze 43 of them and the operator's
    # only signal was counting WARN lines in a later validator run. Blocked, not
    # warned, and with no flag to wave it through -- there is no reading of a
    # duplicate slot under which submitting it is better than fixing it.
    if args.ranked:
        ranked_path = Path(args.ranked)
        if ranked_path.is_file():
            duplicates = duplicate_slots(ranked_path)
            if duplicates:
                print(
                    f"ERROR: refusing to freeze {ranked_path}: {duplicates['count']} "
                    f"duplicate slot(s) across {duplicates['groups']} collision group(s) in "
                    f"{duplicates['queries']} query(ies), e.g. "
                    f"{'; '.join(duplicates['detail'][:3])}.\n"
                    f"Two ranks answering with one frame spend two of that query's 100 "
                    f"guesses on one identity. List them with\n"
                    f"  py scripts/aic_collision_report.py {ranked_path} --csv collisions.csv\n"
                    f"resolve every group, then freeze. Nothing was written.",
                    file=sys.stderr,
                )
                return 2

    record = build_freeze(
        ranked=Path(args.ranked) if args.ranked else None,
        pinned=[Path(p) for p in args.pin],
        live=[Path(p) for p in args.live],
        note=args.note,
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"froze {len(record['pinned'])} artifact(s) -> {out}")
    for entry in record["pinned"]:
        print(f"  {entry['sha256'][:12]}  {entry['path']}")
    for entry in record["live"]:
        print(f"  (live, not hashed)  {entry['path']}")
    if record["reviewed_final_sha256"]:
        print(f"pack with: --expect-ranked-sha256 {record['reviewed_final_sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
