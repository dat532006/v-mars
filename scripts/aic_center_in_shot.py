"""Nudge KIS/Q&A answer frames off shot boundaries, where BTC sees them blurry.

BTC re-extracts every submitted frame and looks at it (training session 4,
16/8/2026, transcript 1:04:48). Two things they said follow from that:

    "cái frame bạn extract ra là cái frame nó bị mờ đi … tức là nó là chuyển
    cảnh giữa hai [cảnh]"                                            (1:05:03)

    "bạn hoàn toàn có thể chọn một cái frame nằm ở chính giữa … mà các bạn không
    chọn, hoặc các bạn chọn ngay ngoài rìa … thì có thể là cái frame nó sẽ không
    được tính"                                                       (1:05:20)

So a frame sitting on a scene transition can be thrown out **even when the
retrieval was right** — the segment is correct and the answer still scores 0.
That is a free loss, and this script is the cheapest way to stop paying it.

    py scripts/aic_center_in_shot.py runs/fused.csv \\
        --manifest data/eval/query_manifest_btc.jsonl \\
        --out runs/fused_centered.csv

Reads an ``aic_ranked_csv``, writes another one. It is a **separate step before
scripts/aic_pack_submission.py**, deliberately not a flag inside it: the packer
binds its provenance verdict to the sha256 of the ranked bytes it was handed
(R7-01), and a packer that rewrote frames mid-run would be validating one set of
bytes and shipping another. Run this first, then pack the output — the
provenance gate then covers the frames that actually ship, because every frame
this writes is itself a mapped BTC keyframe.

Three things it will not do:

- **TRAKE rows are never touched.** Their windows run ~3-10 frames (1:52:19),
  narrower than a shot, so centring could walk an answer straight out of
  ``[sⱼ, eⱼ]``. KIS/Q&A windows are ~4 s to 5 min (1:29:30) — orders of
  magnitude wider than any move made here.
- **Frames that are not mapped keyframes are never touched.** Those come from
  the A4 filmstrip, where a human decoded and picked that exact frame. Second-
  guessing a deliberate human choice is not this script's job.
- **Nothing moves across a shot boundary, and nothing moves far.** The move is
  one keyframe inwards, capped at ``--max-shift`` seconds (default 2 s) against
  a shortest answer window of ~4 s. Aiming at the middle of the shot instead
  looked reasonable and measured catastrophic — see ``DEFAULT_MAX_SHIFT_S``.

.. note::
   ``shot_id`` is **derived by us** (adjacent-keyframe cosine + a time gap, see
   backend/aic/corpus.py), not shipped by BTC. "Shot boundary" is therefore a
   proxy for "scene transition" — a good one, because our boundaries are drawn
   exactly where the picture changes, which is where BTC's blurry frames live,
   but a proxy. ``--report`` exists so the moves can be eyeballed rather than
   trusted, and on runs/btc_real/fused.csv the default settings move 635 of
   8 100 rows, median 0,72 s, capped at 2 s.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from backend.aic.console import ensure_utf8_console  # noqa: E402

# Vietnamese answer_text is copied through and echoed in --dry-run.
ensure_utf8_console()

from scripts.validate_submission import load_query_manifest  # noqa: E402

RANKED_COLUMNS = ["query_id", "rank", "video_id", "frame_id", "answer_text"]


#: Furthest a frame may be nudged, in seconds. BTC's shortest KIS/Q&A answer
#: window is about **4 seconds** (transcript 1:31:14), so any shift has to stay
#: far inside that or centring trades one way of scoring 0 for another.
#:
#: The first version of this script aimed at the *midpoint of the shot* and was
#: measured on runs/btc_real/fused.csv before it went anywhere near a pack:
#: 3 666 of 8 100 rows moved, median 3,68 s, p90 16,3 s, **max 664 s**. Our
#: ``shot_id`` is derived from adjacent-keyframe cosine, so a static scene — a
#: news anchor, a title card — merges into one "shot" minutes long, and its
#: midpoint is nowhere near the frame retrieval actually matched. Aiming at the
#: midpoint is therefore wrong by construction, not merely untuned.
DEFAULT_MAX_SHIFT_S = 2.0


def shot_centers(
    corpus_dir: str | Path, *, max_shift_s: float = DEFAULT_MAX_SHIFT_S
) -> dict[tuple[str, int], int]:
    """``{(video_id, frame_idx): safer frame_idx}`` for boundary keyframes.

    Only the **first and last** keyframe of each shot are remapped, and only to
    the nearest *interior* keyframe of that same shot, and only when that costs
    at most ``max_shift_s`` seconds. Everything else is left where it is.

    That is the smallest move that answers what BTC actually described: a frame
    on a cut is the one that comes out blurry. Stepping one keyframe inwards
    clears the cut; travelling to the middle of the shot clears it too, but can
    also leave the answer window entirely (see ``DEFAULT_MAX_SHIFT_S``).

    Reads ``rows.jsonl`` directly instead of calling ``corpus.load_corpus``,
    which also loads ``features.npy`` — 817 MB for the so400m reshot corpus
    (177 321 x 1152 float32). Packing and validating run on the 4 GB box, where
    that does not fit. Everything this function needs (``video_id``,
    ``frame_idx``, ``pts_time``, ``shot_id``) is in ``rows.jsonl``, and no
    feature vector is touched, so the feature/row alignment check ``load_corpus``
    performs has nothing to protect here. The counts in ``meta.json`` are still
    checked, because a rows file that disagrees with its own manifest is stale
    and would centre frames using someone else's shot grouping.
    """
    corpus_dir = Path(corpus_dir)
    rows_path = corpus_dir / "rows.jsonl"
    if not rows_path.exists():
        raise SystemExit(f"ERROR: no corpus rows at {rows_path}")

    shots: dict[tuple[str, int], list[tuple[float, int]]] = {}
    n_rows = 0
    with rows_path.open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
                key = (row["video_id"], row["shot_id"])
                shots.setdefault(key, []).append((float(row["pts_time"]), int(row["frame_idx"])))
            except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
                raise SystemExit(
                    f"ERROR: {rows_path}:{line_no}: invalid corpus row: {exc}"
                ) from exc
            n_rows += 1

    meta_path = corpus_dir / "meta.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        for field, actual in (("n_rows", n_rows), ("n_shots", len(shots))):
            expected = meta.get(field)
            if expected is not None and int(expected) != actual:
                raise SystemExit(
                    f"ERROR: {corpus_dir} is stale: meta.json says {field}={expected}, "
                    f"rows.jsonl gives {actual}"
                )

    centers: dict[tuple[str, int], int] = {}
    for (video_id, _shot_id), members in shots.items():
        # A shot with 2 or fewer keyframes is all boundary and has no interior
        # to step into.
        if len(members) <= 2:
            continue
        members.sort()
        interior = members[1:-1]
        for pts, frame_idx in members:
            if (pts, frame_idx) in interior:
                continue  # already off the boundary
            shift, target = min(
                ((abs(other_pts - pts), other_frame) for other_pts, other_frame in interior),
                key=lambda c: (c[0], c[1]),
            )
            if shift <= max_shift_s:
                centers[(video_id, frame_idx)] = target
    return centers


def center_rows(
    rows: list[dict[str, str]],
    query_types: dict[str, str],
    centers: dict[tuple[str, int], int],
    max_rank: int | None = None,
) -> tuple[list[dict[str, str]], list[dict]]:
    """Return ``(rewritten rows, moves)``. Row count, order and ranks are kept.

    ``max_rank`` limits the rewrite to the first N slots of each query; ``None``
    (the default) keeps the existing behaviour of centring every eligible row.

    Why the limit is worth having: centring buys one thing — a frame BTC's
    reviewer will not throw out for sitting on a cut — and that is only worth
    paying for where a slot is worth something. Measured on the 20/8 round-1
    run, of the 163 rows it moved **1 was at rank 1** and 13 were inside the
    top 10; the other 150 sat at ranks 11-100 where the R@k tier is already
    heavily discounted. Those 150 moves are also where its cost comes from:
    centring rewrites one row at a time while ``(video_id, frame_id)``
    uniqueness is a property of the whole query, so two rows of one shot
    collapse onto the same middle frame. The same run produced 19 duplicate
    slots, 8 of the groups starting inside the top 10, and a 37-row manual
    review to resolve them. ``--max-rank 5`` keeps essentially all of the
    value and drops essentially all of the cost.
    """
    out: list[dict[str, str]] = []
    moves: list[dict] = []

    for row in rows:
        new_row = dict(row)
        query_id = (row.get("query_id") or "").strip()
        qtype = query_types.get(query_id, "")
        raw_frame = (row.get("frame_id") or "").strip()
        video_id = (row.get("video_id") or "").strip()

        # TRAKE frame_ids are a comma-joined tuple; the guard above is on type,
        # and this one catches a TRAKE row under a manifest that mislabels it.
        if qtype == "trake" or "," in raw_frame:
            out.append(new_row)
            continue

        if max_rank is not None:
            try:
                if int((row.get("rank") or "").strip()) > max_rank:
                    out.append(new_row)
                    continue
            except ValueError:
                # An unreadable rank is validate_submission's error to report,
                # not a licence to rewrite a frame outside the requested band.
                out.append(new_row)
                continue

        try:
            frame_idx = int(raw_frame)
        except ValueError:
            # Not our problem to fix: validate_submission reports it as an error.
            out.append(new_row)
            continue

        center = centers.get((video_id, frame_idx))
        if center is None or center == frame_idx:
            out.append(new_row)
            continue

        new_row["frame_id"] = str(center)
        moves.append(
            {
                "query_id": query_id,
                "rank": row.get("rank", ""),
                "video_id": video_id,
                "from": frame_idx,
                "to": center,
            }
        )
        out.append(new_row)

    return out, moves


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("submission", help="aic_ranked_csv to re-centre")
    parser.add_argument(
        "--manifest",
        required=True,
        help="JSONL query manifest — needed to know which rows are TRAKE (never moved)",
    )
    parser.add_argument(
        "--corpus-dir",
        default="data/aic_corpus_so400m_reshot",
        help="corpus supplying the shot grouping (default: %(default)s). Use the "
        "same corpus the pack is validated against, or a frame this writes may "
        "not be a mapped keyframe there",
    )
    parser.add_argument(
        "--max-shift",
        type=float,
        default=DEFAULT_MAX_SHIFT_S,
        metavar="SECONDS",
        help="never move a frame further than this (default: %(default)s s). BTC's "
        "shortest KIS/Q&A window is ~4 s, so this must stay well under it",
    )
    parser.add_argument(
        "--max-rank",
        type=int,
        metavar="N",
        help="only re-centre the first N slots of each query. Off by default "
        "(every eligible row moves, as before). Centring pays for a frame BTC "
        "will not reject for sitting on a cut, which is only worth buying where "
        "the slot is: on the 20/8 run, 1 of the 163 moved rows was at rank 1 and "
        "13 were in the top 10, while all 19 duplicate-slot collisions it caused "
        "had to be resolved by hand. --max-rank 5 keeps the value and drops the "
        "collisions",
    )
    parser.add_argument("--out", help="output CSV (omit with --dry-run)")
    parser.add_argument("--report", help="write the per-row moves to this JSON file")
    parser.add_argument(
        "--dry-run", action="store_true", help="report what would move, write nothing"
    )
    args = parser.parse_args()

    if not args.dry_run and not args.out:
        parser.error("--out is required unless --dry-run")

    source = Path(args.submission)
    if not source.exists():
        print(f"ERROR: no such file: {source}", file=sys.stderr)
        return 2

    with source.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)
    missing = [c for c in ("query_id", "video_id", "frame_id") if c not in fieldnames]
    if missing:
        print(f"ERROR: {source} has no {', '.join(missing)} column", file=sys.stderr)
        return 2

    query_types = {qid: spec["type"] for qid, spec in load_query_manifest(args.manifest).items()}
    unknown = sorted({(r.get("query_id") or "").strip() for r in rows} - set(query_types))
    if unknown:
        # Defaulting an unknown query to KIS would move TRAKE frames. Refuse.
        print(
            f"ERROR: {len(unknown)} query_id(s) are not in the manifest, so their type "
            f"is unknown: {', '.join(unknown[:5])}{' ...' if len(unknown) > 5 else ''}",
            file=sys.stderr,
        )
        return 2

    if args.max_shift <= 0:
        parser.error("--max-shift must be positive")
    if args.max_rank is not None and args.max_rank < 1:
        parser.error("--max-rank must be at least 1")
    centers = shot_centers(args.corpus_dir, max_shift_s=args.max_shift)
    out_rows, moves = center_rows(rows, query_types, centers, max_rank=args.max_rank)

    trake_rows = sum(
        1 for r in rows if query_types.get((r.get("query_id") or "").strip()) == "trake"
    )
    print(
        f"{len(rows)} row(s): {len(moves)} nudged off a shot boundary "
        f"(<= {args.max_shift}s), {len(rows) - len(moves)} unchanged "
        f"({trake_rows} of them TRAKE, never moved)"
    )
    for move in moves[:10]:
        print(
            f"  {move['query_id']} r{move['rank']} {move['video_id']}: {move['from']} -> {move['to']}"
        )
    if len(moves) > 10:
        print(f"  ... and {len(moves) - 10} more")

    if args.report:
        Path(args.report).write_text(
            json.dumps(
                {
                    "source": str(source),
                    "corpus_dir": args.corpus_dir,
                    "max_shift_s": args.max_shift,
                    "rows": len(rows),
                    "moved": len(moves),
                    "trake_rows_untouched": trake_rows,
                    "moves": moves,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        print(f"wrote report -> {args.report}")

    if args.dry_run:
        return 0

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(out_rows)
    print(f"wrote {len(out_rows)} row(s) -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
