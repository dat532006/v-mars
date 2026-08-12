"""Bước 3: decide, per real BTC 2025 query, whether its video is in batch 1.

The status of every one of the 88 questions is a *human* judgement, so the
judgements live here in :data:`DECISIONS` — in version control, next to the rule
that produced them — instead of being typed straight into the output JSONL where
nobody could tell them apart from machine output. Everything else in each row
(engine rank, slot count, title, duration, watch URL) is filled in from the run
artifacts, so a reviewer can re-run this and diff.

**What "found" does and does not mean here.** It requires a channel independent
of the retrieval run: BTC's own ``media-info`` title naming a subject that is
*distinctive* in batch 1 — "panna cotta" (1 title), "củ năng" (1), "chăn dê" (1).
A title that merely fits is not enough: "bánh rán" matches 12 titles and "kho"
matches 41, so a query about either stays ``unsure`` no matter how confident the
engine is. That rule costs two rows (``r1q12``, ``r3q01``) and is the reason the
remaining ones are worth anything.

It does **not** mean anyone has seen the frame. No frame was seen, by anybody, in
this checkout:

* ``data/keyframes`` — BTC's ~200 GB keyframe archive — is not present, so the
  review panel the plan calls for has no images to show;
* the browser pane in this environment does not composite, so ``screenshot``
  times out and a ``<video>`` element does not decode new frames when seeked
  (measured: canvas captures at t=30/150/250 s came back byte-identical).

Every row therefore carries ``visual_verified: false``. Ground truth still needs
a person to open the video and read the timestamp — that is Bước 4, and it is
deliberately left undone rather than faked.

Usage::

    py scripts/aic_btc_real_triage.py -o data/eval/btc_real_triage.jsonl
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

QUERIES = Path("data/eval/queries_btc_real_2025.jsonl")
FUSED = Path("runs/btc_real/fused.csv")
TRAKE = Path("runs/btc_real/trake.csv")
MEDIA_DIR = Path("data/media-info-aic25-b1/media-info")
DEFAULT_OUT = Path("data/eval/btc_real_triage.jsonl")

#: How a status was reached. Recorded per row so no later reader has to guess
#: which evidence a "found" rests on.
EVIDENCE_KINDS = {
    "title+engine",  # a distinctive BTC title AND the engine ranks it first
    "title_only",  # a distinctive BTC title; the engine missed the video
    "inconclusive",  # a named candidate that the evidence does not single out
    "none",  # nothing specific enough to name a candidate
}

#: Per-query judgement. ``video_id`` is the video the evidence points at; for an
#: ``unsure`` row it stays empty even when the sheet has a plausible top-1,
#: because writing one there is how a guess becomes a fact three files later.
#:
#: The distinctive title token that decided each ``found`` is quoted in the note
#: so it can be re-checked with one grep over ``media-info``.
DECISIONS: dict[str, tuple[str, str, str]] = {
    "r1q04": (
        "found",
        "L26_V194",
        "title 'MĂNG TÂY CHIÊN BIA XỐT CÁ NGỪ' is the only battered-and-fried "
        "asparagus dish in batch 1, which is exactly what the four moments "
        "describe (batter into the asparagus bowl, into the oil, out of the "
        "pan, onto the plate). The engine missed this video entirely.",
    ),
    "r1q05": (
        "found",
        "L27_V014",
        "title 'Một ngày làm nông dân chăn dê' — the only goat-herding episode "
        "in batch 1 (the other 'dê' titles are goat *dishes*).",
    ),
    "r1q09": (
        "found",
        "L27_V013",
        "title 'Trăm Năm làng Khóm' — 'khóm' is southern Vietnamese for "
        "pineapple, and the query is a pineapple harvest in the Mekong delta.",
    ),
    "r1q10": (
        "found",
        "L30_V017",
        "title 'Thanh âm diệu kỳ của trống Hang-drum' — the query describes a "
        "round hollow metal instrument played by hand, i.e. a handpan; one "
        "such title in batch 1.",
    ),
    "r1q12": (
        "unsure",
        "",
        "engine rank 1 is L26_V200 'BÁNH RÁN TRÁI CÂY XỐP MỀM TƯƠI NGON', which "
        "fits the banana-and-strawberry decoration — but batch 1 holds **12** "
        "'bánh rán' titles, several of them chocolate variants that fit the "
        "chocolate drizzle equally well (L26_V131, L26_V279). The title is not "
        "distinctive, so this needs a person to look.",
    ),
    "r1q18": (
        "found",
        "L26_V012",
        "title 'CỦ NĂNG OM NẤM CHAY' — 'củ năng' (water chestnut) appears in "
        "exactly one title in batch 1, and the query cuts mushroom, water "
        "chestnut and tofu. The engine missed this video entirely.",
    ),
    "r1q20": (
        "found",
        "L26_V004",
        "title 'PANNA COTTA KEM MUỐI' — the only panna cotta in batch 1.",
    ),
    "r2q18": (
        "found",
        "L30_V040",
        "title 'Mái ấm của những chú mèo hoang' — the only cat-shelter title in "
        "batch 1, and the query is cats in a room.",
    ),
    "r3q01": (
        "unsure",
        "",
        "the strongest engine signal in the whole set — the temporal-order DP "
        "put all 100 slots on L26_V176 'CÁ TRẮM KHO RIỀNG ĐẬM ĐÀ ĐƯA CƠM', a "
        "braised-fish dish, which is what both moments describe. Still only one "
        "channel: 'kho' appears in 41 batch-1 titles, so the metadata does not "
        "single this video out and nothing here is independent of the engine.",
    ),
}

#: Read by the writer for rows not in DECISIONS.
DEFAULT_NOTE = (
    "engine ranking only — no BTC metadata names the query's subject, and no "
    "frame could be inspected in this checkout, so batch-1 membership is "
    "undecided in both directions"
)


def read_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def load_media() -> dict[str, dict]:
    return {
        p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(MEDIA_DIR.glob("*.json"))
    }


def load_ranked(path: Path) -> dict[str, list[tuple[int, str]]]:
    out: dict[str, list[tuple[int, str]]] = {}
    with open(path, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            out.setdefault(row["query_id"], []).append((int(row["rank"]), row["video_id"]))
    return out


def candidates(slots: list[tuple[int, str]], media: dict[str, dict], limit: int = 3) -> list[dict]:
    best: dict[str, int] = {}
    count: dict[str, int] = {}
    for rank, video_id in sorted(slots):
        count[video_id] = count.get(video_id, 0) + 1
        best.setdefault(video_id, rank)
    ordered = sorted(best.items(), key=lambda kv: kv[1])[:limit]
    return [
        {
            "video_id": video_id,
            "engine_best_rank": rank,
            "slots_in_top100": count[video_id],
            "title": media.get(video_id, {}).get("title", ""),
        }
        for video_id, rank in ordered
    ]


def stage_gt(rows: list[dict], queries: dict[str, dict], path: Path) -> int:
    """Write the annotation worksheet for the ``found`` rows — with ``t`` null.

    Null is the point. ``aic_make_gt.py`` rejects a null ``t`` with "still
    awaiting annotation", so this file cannot become a score by accident; it is
    a form for a person to fill in after watching each video, pre-filled with
    everything a machine legitimately knows (video, duration, half-width, and
    for TRAKE the right number of moments in BTC's order).
    """
    lines = []
    for row in rows:
        if row["status"] != "found":
            continue
        query = queries[row["id"]]
        entry: dict = {
            "query_id": row["id"],
            "type": row["type"],
            "video_id": row["video_id"],
            "youtube_duration": row.get("youtube_duration"),
            "t_source": "",
            "_watch": row.get("youtube_url", ""),
            "_evidence": row["evidence"],
        }
        if row["type"] == "trake":
            entry["events"] = [
                {"t": None, "w_frames": 4, "_event_vi": event}
                for event in query.get("events_vi", [])
            ]
        else:
            entry["t"] = None
            entry["w"] = 2.0
            if row["type"] == "qa":
                entry["answers"] = []
        lines.append(json.dumps(entry, ensure_ascii=False))

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Write the BTC-real batch-1 triage file")
    parser.add_argument("-o", "--output", default=str(DEFAULT_OUT))
    parser.add_argument(
        "--stage-gt",
        help="also write an annotation worksheet for the found rows, with every "
        "timestamp null so it fails aic_make_gt until a human fills it in",
    )
    args = parser.parse_args()

    queries = read_jsonl(QUERIES)
    media = load_media()
    ranked = load_ranked(FUSED)
    ranked.update(load_ranked(TRAKE))

    unknown = set(DECISIONS) - {q["id"] for q in queries}
    if unknown:
        raise SystemExit(f"[triage] DECISIONS names queries that do not exist: {sorted(unknown)}")

    rows = []
    for query in queries:
        qid = query["id"]
        slots = ranked.get(qid, [])
        cands = candidates(slots, media)
        status, video_id, note = DECISIONS.get(qid, ("unsure", "", DEFAULT_NOTE))
        if status == "found":
            hit = next((c for c in cands if c["video_id"] == video_id), None)
            kind = "title+engine" if hit is not None else "title_only"
        else:
            kind = "inconclusive" if qid in DECISIONS else "none"

        info = media.get(video_id, {}) if video_id else {}
        row = {
            "id": qid,
            "type": query["type"],
            "status": status,
            "video_id": video_id,
            "evidence_kind": kind,
            "evidence": note,
            "visual_verified": False,
            "visual_block": "no keyframe images in checkout; browser pane does not composite video",
            "engine_candidates": cands,
            "reviewed_against": {
                "fused_run": FUSED.as_posix(),
                "trake_run": TRAKE.as_posix(),
                "metadata": MEDIA_DIR.as_posix(),
            },
        }
        if info:
            row["youtube_url"] = info.get("watch_url", "")
            row["youtube_duration"] = info.get("length")
            row["title"] = info.get("title", "")
        rows.append(row)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    tally: dict[str, dict[str, int]] = {}
    for row in rows:
        tally.setdefault(row["status"], {}).setdefault(row["type"], 0)
        tally[row["status"]][row["type"]] += 1
    print(f"[triage] wrote {out_path}: {len(rows)} queries")
    for status in ("found", "not_in_batch1", "unsure"):
        by_type = tally.get(status, {})
        total = sum(by_type.values())
        detail = ", ".join(f"{t}={n}" for t, n in sorted(by_type.items())) or "-"
        print(f"[triage]   {status:<14} {total:>2}/{len(rows)}  ({detail})")
    print("[triage] visual_verified is False on every row — see the module docstring")

    if args.stage_gt:
        by_id = {q["id"]: q for q in queries}
        staged = stage_gt(rows, by_id, Path(args.stage_gt))
        print(
            f"[triage] staged {staged} un-annotated GT row(s) in {args.stage_gt} "
            "(every t is null — aic_make_gt will refuse it until a person watches)"
        )


if __name__ == "__main__":
    main()
