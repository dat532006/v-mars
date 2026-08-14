"""B3 follow-up: the additive prior is not enough, so measure rank fusion instead.

``stage1_diag_b3.py --with-vision`` ran the additive sweep and answered its own
question with a NO: ``r1q18 -> L26_V012`` moves 129 -> 14 across the whole weight
range and never enters the two served videos, while ``r1q04`` starts breaking at
weight 2.0 (rank 3 -> 6). That is the signature of a scale mismatch, not of a
weak signal: the metadata channel ranks the target 15/873 on its own, but its
score lives on a range that additive fusion cannot bring alongside a sum of
cosines without also dragging in the videos metadata likes for boilerplate
reasons.

So this script measures the alternative the diagnosis named, plus the
normalisation question it left open. It computes the expensive part -- the DP
over all 873 videos -- **once** per query and reuses it for every fusion
variant, which is why it sweeps far more configurations than the additive script
in less time.

Four things it reports, all on the same run:

1. **Baseline.** Prefilter rank and post-DP rank of the target, so every later
   number has something to be compared against.

2. **RRF.** ``1/(k + rank)`` summed over the vision and metadata channels, for a
   sweep of ``k``. Rank fusion does not care that the two channels have
   different score scales -- that is the whole reason to try it here.

3. **The normalisation hypothesis** from the diagnosis §6.3, which was written
   down as untested: the prefilter is ``sum_j max_i``, so an event whose cosines
   happen to live on a higher absolute scale dominates the sum regardless of
   whether it discriminates. Reported as the per-event spread table, plus the
   target's rank under z-per-event and Borda-per-event normalisation.

4. **The video-length hypothesis**, also untested until now: more keyframes
   means more chances for ``max`` to be high. Reported as the Spearman
   correlation between keyframe count and prefilter score.

Every query with a known target is measured, and the blast radius on the queries
without one is reported separately -- a fusion that fixes r1q18 by shuffling the
served video of the other five is not a fix.

    py runs/stage1_rrf_b3.py
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from backend.aic.lexical import tokenize  # noqa: E402
from backend.aic.media_info import MediaInfoStore  # noqa: E402
from backend.aic.query_lang import query_texts  # noqa: E402
from backend.aic.retrieval import metadata_boost  # noqa: E402

#: Same two-query evaluable set as ``stage1_diag_b3.py``. n=2 is not a
#: benchmark; see B1/B2. Nothing here may be reported as a score.
TARGETS = {"r1q04": "L26_V194", "r1q18": "L26_V012"}

QUERIES = ROOT / "runs/btc_real/queries_trake.jsonl"
MEDIA_DIR = ROOT / "data/media-info-aic25-b1/media-info"
DEFAULT_CORPUS = ROOT / "data/aic_corpus_so400m_reshot"

K_SWEEP = (1, 5, 10, 20, 30, 60, 100)


def ranks_from_scores(names: list[str], scores: np.ndarray) -> dict[str, int]:
    """1-based competition-free rank, best score first."""
    order = np.argsort(-scores, kind="stable")
    return {names[int(i)]: pos + 1 for pos, i in enumerate(order)}


def spearman(a: np.ndarray, b: np.ndarray) -> float:
    ra = np.argsort(np.argsort(a)).astype(float)
    rb = np.argsort(np.argsort(b)).astype(float)
    ra -= ra.mean()
    rb -= rb.mean()
    denom = float(np.sqrt((ra**2).sum() * (rb**2).sum()))
    return float((ra * rb).sum() / denom) if denom else float("nan")


def analyse(
    qid: str,
    entry: dict,
    target: str | None,
    corpus,
    by_video,
    encoder,
    store: MediaInfoStore,
    hedge_videos: int,
) -> dict:
    import aic_trake

    events = list(entry.get("events_en") or entry.get("events_vi") or [])
    n_events = len(events)
    vecs = np.asarray(encoder.encode(events))
    scores_all = corpus.features @ vecs.T

    # ---- per-event max matrix, the thing the prefilter sums over ----------
    names: list[str] = []
    rows_per_video: list[int] = []
    maxes: list[np.ndarray] = []
    for video_id, rows in by_video.items():
        if len(rows) < n_events:
            continue
        idx = [r.row for r in rows]
        names.append(video_id)
        rows_per_video.append(len(rows))
        maxes.append(scores_all[idx, :].max(axis=0))
    m = np.vstack(maxes)  # [n_videos, n_events]
    keyframes = np.asarray(rows_per_video, dtype=float)

    prefilter = m.sum(axis=1)
    pre_rank = ranks_from_scores(names, prefilter)

    # ---- DP: the exact stage-1b score, computed once ----------------------
    ranked = aic_trake.rank_candidate_videos(scores_all, by_video, n_events, len(by_video))
    dp_names = [v for v, _s, _p in ranked]
    dp_rank = {v: i + 1 for i, v in enumerate(dp_names)}

    # ---- metadata channel -------------------------------------------------
    lexical_text = query_texts(entry).lexical_text
    prior = aic_trake.metadata_prior(store, dp_names, lexical_text)
    meta_scores = np.asarray([prior.get(v, 0.0) for v in dp_names])
    meta_rank = ranks_from_scores(dp_names, meta_scores)

    # context_vi is the field the diagnosis found is written but never read.
    context_rank: dict[str, int] | None = None
    context = (entry.get("context_vi") or "").strip()
    if context:
        ctx_tokens = set(tokenize(context))
        ctx_scores = np.asarray([metadata_boost(ctx_tokens, store, v) for v in dp_names])
        context_rank = ranks_from_scores(dp_names, ctx_scores)

    out: dict = {
        "qid": qid,
        "target": target,
        "n_events": n_events,
        "n_videos": len(dp_names),
        "dp_top": dp_names[:hedge_videos],
    }

    if target is not None:
        out["prefilter_rank"] = pre_rank.get(target)
        out["dp_rank"] = dp_rank.get(target)
        out["meta_rank"] = meta_rank.get(target)
        out["context_rank"] = context_rank.get(target) if context_rank else None

        # ---- 2. RRF over (vision DP rank, metadata rank) ------------------
        rrf: dict[int, int] = {}
        rrf_ctx: dict[int, int] = {}
        for k in K_SWEEP:
            fused = np.asarray(
                [1.0 / (k + dp_rank[v]) + 1.0 / (k + meta_rank[v]) for v in dp_names]
            )
            rrf[k] = ranks_from_scores(dp_names, fused).get(target)
            if context_rank:
                fused_c = np.asarray(
                    [
                        1.0 / (k + dp_rank[v])
                        + 1.0 / (k + meta_rank[v])
                        + 1.0 / (k + context_rank[v])
                        for v in dp_names
                    ]
                )
                rrf_ctx[k] = ranks_from_scores(dp_names, fused_c).get(target)
        out["rrf"] = rrf
        out["rrf_ctx"] = rrf_ctx

        # ---- 3. normalisation of the prefilter ----------------------------
        z = (m - m.mean(axis=0)) / np.where(m.std(axis=0) > 0, m.std(axis=0), 1.0)
        out["z_rank"] = ranks_from_scores(names, z.sum(axis=1)).get(target)
        borda = np.vstack([np.argsort(np.argsort(-m[:, j])) for j in range(n_events)]).T
        out["borda_rank"] = ranks_from_scores(names, -borda.sum(axis=1).astype(float)).get(target)
        out["event_spread"] = [
            {
                "event": j,
                "mean": float(m[:, j].mean()),
                "std": float(m[:, j].std()),
                "max": float(m[:, j].max()),
            }
            for j in range(n_events)
        ]

        # ---- 4. length bias -----------------------------------------------
        out["spearman_len_vs_prefilter"] = spearman(keyframes, prefilter)
        ti = names.index(target)
        out["target_keyframes"] = int(keyframes[ti])
        out["target_len_pct"] = float((keyframes < keyframes[ti]).mean() * 100)

    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus-dir", default=str(DEFAULT_CORPUS))
    parser.add_argument("--hedge-videos", type=int, default=2)
    parser.add_argument("--out", default=str(ROOT / "runs/b3_rrf.json"))
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")

    import aic_trake

    from backend.aic.corpus import load_corpus
    from backend.aic.service import build_encoder

    corpus = load_corpus(args.corpus_dir)
    by_video = aic_trake.group_rows_by_video(corpus)
    encoder = build_encoder("auto", corpus)
    store = MediaInfoStore.load(MEDIA_DIR)
    print(f"corpus rows: {len(corpus.rows)}  videos: {len(by_video)}  media-info: {len(store)}")

    entries = {
        json.loads(line)["id"]: json.loads(line)
        for line in QUERIES.open(encoding="utf-8")
        if line.strip()
    }

    results = []
    for qid, entry in entries.items():
        target = TARGETS.get(qid)
        res = analyse(
            qid, entry, target, corpus, by_video, encoder, store, args.hedge_videos
        )
        results.append(res)

        print(f"\n=== {qid} -> {target or '(no known target)'} ===")
        print(f"    served top-{args.hedge_videos} today: {res['dp_top']}")
        if target is None:
            continue
        print(
            f"    baseline    prefilter {res['prefilter_rank']}   DP {res['dp_rank']}   "
            f"metadata {res['meta_rank']}   context_vi {res['context_rank']}"
        )
        served = [k for k, v in res["rrf"].items() if v is not None and v <= args.hedge_videos]
        print(f"    RRF(vision,meta)      {res['rrf']}")
        if res["rrf_ctx"]:
            print(f"    RRF(vision,meta,ctx)  {res['rrf_ctx']}")
        print(
            f"    -> k values that serve the target: {served or 'NONE'}"
        )
        print(
            f"    normalisation  z-per-event {res['z_rank']}   borda-per-event "
            f"{res['borda_rank']}   (baseline prefilter {res['prefilter_rank']})"
        )
        for e in res["event_spread"]:
            print(
                f"        event {e['event']}: mean {e['mean']:.4f}  std {e['std']:.4f}  "
                f"max {e['max']:.4f}"
            )
        print(
            f"    length bias    spearman(keyframes, prefilter) = "
            f"{res['spearman_len_vs_prefilter']:.4f}   target has "
            f"{res['target_keyframes']} keyframes ({res['target_len_pct']:.1f} pct)"
        )

    Path(args.out).write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
