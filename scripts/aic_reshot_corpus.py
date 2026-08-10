"""Re-derive per-keyframe shot_id for an existing corpus with a tuned threshold.

Why (H2): shot_id is baked into rows.jsonl at build time from adjacent-keyframe
cosine vs a single ``SHOT_COS_THRESHOLD`` (backend/aic/corpus.py). That 0.80 was
tuned in the OpenAI-CLIP space (dim 512) and inherited *silently* into the
re-embedded SigLIP2-so400m space (dim 1152), whose cosine geometry is different.
Same 177 321 frames, same 873 videos, but CLIP -> 80 760 shots and so400m ->
51 642 shots: the so400m shots are ~1.6x coarser, so the slot builder's
diversify-across-shot dedupe is much harsher on the so400m retriever than on CLIP
for no principled reason.

This tool reads a built corpus, re-runs shot assignment from features.npy with a
chosen ``--cos-threshold`` (features are untouched — only the shot_id column
changes) and writes a NEW corpus dir. The GPU-made original is never modified.
No encoder, no GPU: only features.npy + pts_time are needed.

Usage — sweep to see shot counts for several thresholds (reads only, writes nothing):
    py scripts/aic_reshot_corpus.py --in-dir H:/Datasets/v-mars-out/aic_corpus_siglip2_so400m \
        --sweep 0.70,0.75,0.80,0.85,0.90

Usage — pick a threshold (or a target shot count) and write the re-shotted corpus:
    py scripts/aic_reshot_corpus.py --in-dir H:/.../aic_corpus_siglip2_so400m \
        --out-dir data/aic_corpus_so400m_reshot --cos-threshold 0.85
    py scripts/aic_reshot_corpus.py --in-dir ... --out-dir ... --target-shots 80000
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.corpus import (  # noqa: E402
    SHOT_TIME_GAP_S,
    Corpus,
    CorpusRow,
    _assign_shots,
    load_corpus,
    save_corpus,
)


def _video_segments(rows: list[CorpusRow]) -> list[tuple[int, int]]:
    """Return (start, end) row spans for each contiguous per-video block.

    build_corpus writes all keyframes of a video consecutively, so a change in
    video_id marks a boundary. Assert contiguity (a video must not reappear) so a
    reordered rows file fails loudly rather than corrupting shot grouping.
    """
    spans: list[tuple[int, int]] = []
    seen: set[str] = set()
    start = 0
    for i in range(1, len(rows) + 1):
        if i == len(rows) or rows[i].video_id != rows[start].video_id:
            vid = rows[start].video_id
            if vid in seen:
                raise ValueError(f"video {vid} is not contiguous in rows.jsonl")
            seen.add(vid)
            spans.append((start, i))
            start = i
    return spans


def reassign_shots(
    corpus: Corpus, cos_threshold: float, time_gap_s: float
) -> tuple[list[CorpusRow], int]:
    """Return new rows with recomputed shot_id and the resulting shot count."""
    new_rows: list[CorpusRow] = []
    for start, end in _video_segments(corpus.rows):
        block = corpus.features[start:end]
        pts_times = [corpus.rows[r].pts_time for r in range(start, end)]
        shot_ids = _assign_shots(block, pts_times, cos_threshold, time_gap_s)
        for local_i, r in enumerate(range(start, end)):
            old = corpus.rows[r]
            new_rows.append(
                CorpusRow(
                    row=old.row,
                    video_id=old.video_id,
                    n=old.n,
                    frame_idx=old.frame_idx,
                    pts_time=old.pts_time,
                    shot_id=shot_ids[local_i],
                    batch_id=old.batch_id,
                )
            )
    n_shots = len({(r.video_id, r.shot_id) for r in new_rows})
    return new_rows, n_shots


def _parse_floats(raw: str) -> list[float]:
    return [float(x) for x in raw.split(",") if x.strip()]


def main() -> None:
    ap = argparse.ArgumentParser(description="Re-derive shot_id with a tuned cosine threshold")
    ap.add_argument("--in-dir", required=True, help="existing built corpus dir")
    ap.add_argument("--out-dir", help="destination corpus dir (omit for a read-only sweep)")
    ap.add_argument("--cos-threshold", type=float, help="new adjacent-cosine shot threshold")
    ap.add_argument("--time-gap", type=float, default=SHOT_TIME_GAP_S)
    ap.add_argument(
        "--target-shots", type=int, help="binary-search a threshold to hit ~this many shots"
    )
    ap.add_argument(
        "--sweep", help="comma-separated thresholds to report shot counts for (no write)"
    )
    ap.add_argument(
        "--skip-hash-check",
        action="store_true",
        help="skip the source corpus sha256 verify. Off by default: this reads a corpus "
        "and writes a new one, so an unnoticed corruption in the input propagates. It "
        "was declared `action='store_true', default=True`, which argparse resolves to "
        "True whether or not the flag is passed — the check could not be enabled at all "
        "(R3-06)",
    )
    args = ap.parse_args()

    print(f"[reshot] loading {args.in_dir} ...", flush=True)
    corpus = load_corpus(args.in_dir, verify_hash=not args.skip_hash_check)
    n_frames = len(corpus.rows)
    n_videos = len({r.video_id for r in corpus.rows})
    baseline_shots = len({(r.video_id, r.shot_id) for r in corpus.rows})
    print(
        f"[reshot] {n_frames} frames, {n_videos} videos, dim={corpus.dim}, "
        f"space={corpus.embed_space}; baseline shots (as built) = {baseline_shots}"
    )

    if args.sweep:
        print(f"[reshot] sweep (time_gap={args.time_gap}s):")
        for thr in _parse_floats(args.sweep):
            _, n_shots = reassign_shots(corpus, thr, args.time_gap)
            print(
                f"  cos_threshold={thr:.3f} -> {n_shots} shots ({n_shots / n_frames:.3f} shots/frame)"
            )
        if not args.out_dir:
            return

    if not args.out_dir:
        ap.error("nothing to do: pass --out-dir to write, or --sweep to report")

    threshold = args.cos_threshold
    if args.target_shots is not None:
        lo, hi = 0.50, 0.99
        for _ in range(24):  # binary search; monotone: higher threshold -> more shots
            mid = (lo + hi) / 2
            _, n_shots = reassign_shots(corpus, mid, args.time_gap)
            if n_shots < args.target_shots:
                lo = mid
            else:
                hi = mid
        threshold = round((lo + hi) / 2, 4)
        print(f"[reshot] target {args.target_shots} shots -> chose cos_threshold={threshold}")
    if threshold is None:
        ap.error("pass --cos-threshold or --target-shots to write")

    new_rows, n_shots = reassign_shots(corpus, threshold, args.time_gap)
    print(
        f"[reshot] cos_threshold={threshold}: {baseline_shots} -> {n_shots} shots "
        f"({n_shots / n_frames:.3f} shots/frame). Writing {args.out_dir} ..."
    )
    out = Corpus(
        features=corpus.features,
        rows=new_rows,
        model_name=corpus.model_name,
        embed_space=corpus.embed_space,
    )
    meta = save_corpus(out, args.out_dir)
    print(f"[reshot] wrote {args.out_dir}: n_shots={meta['n_shots']}, dim={meta['dim']}")
    print(f"[reshot] shot re-tune provenance: threshold={threshold}, time_gap={args.time_gap}s")


if __name__ == "__main__":
    main()
