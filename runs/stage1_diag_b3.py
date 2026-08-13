"""B3: why TRAKE stage 1 loses r1q18, and what the metadata prior does about it.

``runs/stage1_diag.py`` answered *where* the target ranks (r1q18: 150/873 in the
vision prefilter, 129 after the DP, on both event languages). This answers *why*
and measures the candidate fix.

Two things it reports that the older diag does not:

1. **The metadata channel's rank, on its own.** BTC ships ``media-info`` for all
   873 videos and ``retrieval.metadata_boost`` already scores it — KIS uses it,
   TRAKE never calls it. This needs no encoder, so it runs anywhere.

2. **A sweep of ``--stage1-metadata-weight``**, reporting the target's fused
   stage-1 rank at each weight and the smallest weight that would put it inside
   the served hedge (rank <= ``--hedge-videos``). This needs the corpus + text
   tower, so it only runs where those are; it is skipped with a clear message
   otherwise, rather than failing halfway.

Unlike ``stage1_diag.py`` — which hardcodes one machine's absolute path and
therefore cannot run anywhere else — the repo root is derived from this file.

    py runs/stage1_diag_b3.py                    # metadata-only, no encoder
    py runs/stage1_diag_b3.py --with-vision      # full sweep, needs corpus+model
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from backend.aic.lexical import tokenize  # noqa: E402
from backend.aic.media_info import MediaInfoStore  # noqa: E402
from backend.aic.query_lang import query_texts  # noqa: E402
from backend.aic.retrieval import metadata_boost  # noqa: E402

#: The only two BTC TRAKE queries whose video is identified by evidence
#: independent of the engine (a media-info title matching 1/873). Both are
#: MISSes today. n=2 is the whole evaluable set — see B1/B2, there is no TRAKE
#: ground truth, so nothing here may be read as a score.
TARGETS = {"r1q04": "L26_V194", "r1q18": "L26_V012"}

QUERIES = ROOT / "runs/btc_real/queries_trake.jsonl"
MEDIA_DIR = ROOT / "data/media-info-aic25-b1/media-info"
DEFAULT_CORPUS = ROOT / "data/aic_corpus_so400m_reshot"

WEIGHT_SWEEP = (0.0, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0)


def metadata_ranks(store: MediaInfoStore, entry: dict, target: str) -> None:
    """Rank the target by BM25 over media-info, for each candidate text field."""
    fields = {
        "query_vi  (what the fix feeds)": entry.get("query_vi", ""),
        "context_vi (dropped on the floor today)": entry.get("context_vi", ""),
        "events_vi (joined)": " ".join(entry.get("events_vi") or []),
        "events_en (joined) -- WRONG LANGUAGE": " ".join(entry.get("events_en") or []),
    }
    for name, text in fields.items():
        if not text.strip():
            continue
        tokens = set(tokenize(text))
        scored = sorted(
            ((vid, metadata_boost(tokens, store, vid)) for vid in store.infos),
            key=lambda t: -t[1],
        )
        names = [v for v, _ in scored]
        pos = names.index(target) + 1 if target in names else None
        print(f"    [{name}] rank {pos}/{len(names)}   top3={[v for v, _ in scored[:3]]}")


def vision_sweep(entry: dict, target: str, corpus_dir: Path, hedge_videos: int) -> None:
    """Fused stage-1 rank of the target across a sweep of prior weights."""
    import aic_trake
    import numpy as np

    from backend.aic.corpus import load_corpus
    from backend.aic.service import build_encoder

    corpus = load_corpus(str(corpus_dir))
    by_video = aic_trake.group_rows_by_video(corpus)
    encoder = build_encoder("auto", corpus)
    store = MediaInfoStore.load(MEDIA_DIR)

    events = list(entry.get("events_en") or entry.get("events_vi") or [])
    n_events = len(events)
    vecs = np.asarray(encoder.encode(events))
    scores_all = corpus.features @ vecs.T

    lexical_text = query_texts(entry).lexical_text
    prior = aic_trake.metadata_prior(store, by_video.keys(), lexical_text)

    print(f"    prior[{target}] = {prior.get(target, 0.0):.4f}   n_events={n_events}")
    rescued_at = None
    for weight in WEIGHT_SWEEP:
        ranked = aic_trake.rank_candidate_videos(
            scores_all, by_video, n_events, len(by_video), prior=prior, prior_weight=weight
        )
        order = [v for v, _s, _p in ranked]
        pos = order.index(target) + 1 if target in order else None
        served = "SERVED" if pos is not None and pos <= hedge_videos else ""
        print(f"    weight {weight:>5}: stage-1 rank {pos}   top3={order[:3]}   {served}")
        if rescued_at is None and pos is not None and pos <= hedge_videos:
            rescued_at = weight
    if rescued_at is None:
        print(
            f"    -> NO swept weight puts {target} inside the {hedge_videos} served videos. "
            "The additive prior is not sufficient on its own; try rank fusion."
        )
    else:
        print(f"    -> smallest swept weight that serves {target}: {rescued_at}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--with-vision", action="store_true", help="also run the weight sweep")
    parser.add_argument("--corpus-dir", default=str(DEFAULT_CORPUS))
    parser.add_argument("--hedge-videos", type=int, default=2)
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    store = MediaInfoStore.load(MEDIA_DIR)
    print(f"media-info docs: {len(store)}")

    entries = {
        json.loads(line)["id"]: json.loads(line)
        for line in QUERIES.open(encoding="utf-8")
        if line.strip()
    }

    for qid, target in TARGETS.items():
        entry = entries.get(qid)
        if entry is None:
            print(f"\n=== {qid}: NOT IN {QUERIES.name}, skipped ===")
            continue
        info = store.get(target)
        print(f"\n=== {qid} -> {target} ===")
        print(f"  title: {info.title if info else '<no media-info>'}")
        print("  metadata channel alone (no encoder):")
        metadata_ranks(store, entry, target)

        if args.with_vision:
            print("  fused stage-1 (vision + prior):")
            vision_sweep(entry, target, Path(args.corpus_dir), args.hedge_videos)

    if not args.with_vision:
        print(
            "\n[skipped] fused stage-1 sweep needs the corpus features and the SigLIP2 "
            "text tower. Re-run with --with-vision on a machine that has both."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
