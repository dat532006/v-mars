"""B3, third pass: neither additive nor plain RRF served the target, so measure
what is actually left — including the channel nobody reads.

Where the first two passes landed:

* additive prior — ``r1q18`` 129 -> 14 only at weight 2.0, which simultaneously
  breaks ``r1q04`` (3 -> 6). No weight serves the target.
* RRF over (vision, ``query_vi`` metadata) — ``r1q18`` flat at 25-28 for every
  ``k``; ``r1q04`` reaches rank 1 at k=20/30.
* RRF over (vision, ``query_vi``, ``context_vi``) — ``r1q18`` 129 -> **6**, the
  best number any strategy has produced, still outside the 2 served videos.

``context_vi`` doing that much work is the finding worth chasing: it is the
BTC-supplied video-level sentence that ``aic_import_btc_real.py`` writes,
``aic_translate_btc_real.py`` translates, and **no reader anywhere consumes**.
On r1q18 it ranks the target 4/873 on its own.

So this pass measures the variants that follow from that, rather than turning
the weight knob further:

1. ``context_vi`` as the additive prior's text, instead of ``query_vi``.
2. RRF over (vision, ``context_vi``) — two channels, dropping the weaker one.
3. Weighted RRF, vision-heavy, so the visual channel keeps its veto.
4. The hedge depth each variant would need — the honest way to state a
   near-miss, since "rank 6" and "served" are different claims.

And, because n=2 makes overfitting the default outcome rather than a risk, it
reports the **blast radius**: for the five TRAKE queries with no known target,
how many of them change their served top-2 under each variant. A strategy that
rescues r1q18 by reshuffling everything else is not a fix, and this is the only
number in the file that can say so.

    py runs/stage1_fusion_b3.py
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

TARGETS = {"r1q04": "L26_V194", "r1q18": "L26_V012"}

QUERIES = ROOT / "runs/btc_real/queries_trake.jsonl"
MEDIA_DIR = ROOT / "data/media-info-aic25-b1/media-info"
DEFAULT_CORPUS = ROOT / "data/aic_corpus_so400m_reshot"

ADD_WEIGHTS = (0.0, 0.25, 0.5, 1.0, 2.0, 4.0)
K_SWEEP = (10, 20, 30, 60)
VISION_WEIGHTS = (1.0, 2.0, 3.0)


def ranks(names: list[str], scores: np.ndarray) -> dict[str, int]:
    order = np.argsort(-scores, kind="stable")
    return {names[int(i)]: pos + 1 for pos, i in enumerate(order)}


def top_n(names: list[str], scores: np.ndarray, n: int) -> list[str]:
    order = np.argsort(-scores, kind="stable")[:n]
    return [names[int(i)] for i in order]


def channel_scores(store: MediaInfoStore, video_ids: list[str], text: str) -> np.ndarray:
    tokens = set(tokenize(text or ""))
    if not tokens:
        return np.zeros(len(video_ids))
    return np.asarray([metadata_boost(tokens, store, v) for v in video_ids])


def build(qid: str, entry: dict, corpus, by_video, encoder, store: MediaInfoStore) -> dict:
    """Everything downstream needs, computed once: DP scores + channel ranks."""
    import aic_trake

    events = list(entry.get("events_en") or entry.get("events_vi") or [])
    n_events = len(events)
    vecs = np.asarray(encoder.encode(events))
    scores_all = corpus.features @ vecs.T

    ranked = aic_trake.rank_candidate_videos(scores_all, by_video, n_events, len(by_video))
    names = [v for v, _s, _p in ranked]
    dp = np.asarray([s for _v, s, _p in ranked])

    lexical = query_texts(entry).lexical_text
    context = (entry.get("context_vi") or "").strip()
    return {
        "qid": qid,
        "n_events": n_events,
        "names": names,
        "dp": dp,
        "dp_rank": {v: i + 1 for i, v in enumerate(names)},
        "query_scores": channel_scores(store, names, lexical),
        "context_scores": channel_scores(store, names, context),
        "has_context": bool(context),
    }


def variants(b: dict) -> dict[str, np.ndarray]:
    """Every fusion under test, as a score vector over ``b['names']``."""
    names, dp, n_events = b["names"], b["dp"], b["n_events"]
    qr = ranks(names, b["query_scores"])
    cr = ranks(names, b["context_scores"]) if b["has_context"] else None
    dpr = b["dp_rank"]
    out: dict[str, np.ndarray] = {"baseline": dp}

    for w in ADD_WEIGHTS:
        if w:
            out[f"add_query_w{w}"] = dp + n_events * w * b["query_scores"]
            if b["has_context"]:
                out[f"add_context_w{w}"] = dp + n_events * w * b["context_scores"]

    for k in K_SWEEP:
        out[f"rrf_q_k{k}"] = np.asarray([1 / (k + dpr[v]) + 1 / (k + qr[v]) for v in names])
        if cr:
            out[f"rrf_c_k{k}"] = np.asarray([1 / (k + dpr[v]) + 1 / (k + cr[v]) for v in names])
            out[f"rrf_qc_k{k}"] = np.asarray(
                [1 / (k + dpr[v]) + 1 / (k + qr[v]) + 1 / (k + cr[v]) for v in names]
            )
            for wv in VISION_WEIGHTS:
                out[f"rrf_qc_k{k}_v{wv}"] = np.asarray(
                    [wv / (k + dpr[v]) + 1 / (k + qr[v]) + 1 / (k + cr[v]) for v in names]
                )
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus-dir", default=str(DEFAULT_CORPUS))
    parser.add_argument("--hedge-videos", type=int, default=2)
    parser.add_argument("--out", default=str(ROOT / "runs/b3_fusion.json"))
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    import aic_trake

    from backend.aic.corpus import load_corpus
    from backend.aic.service import build_encoder

    corpus = load_corpus(args.corpus_dir)
    by_video = aic_trake.group_rows_by_video(corpus)
    encoder = build_encoder("auto", corpus)
    store = MediaInfoStore.load(MEDIA_DIR)
    print(f"corpus rows: {len(corpus.rows)}  videos: {len(by_video)}")

    entries = {
        json.loads(line)["id"]: json.loads(line)
        for line in QUERIES.open(encoding="utf-8")
        if line.strip()
    }

    built = {
        qid: build(qid, entry, corpus, by_video, encoder, store) for qid, entry in entries.items()
    }
    all_variants = {qid: variants(b) for qid, b in built.items()}

    # Union of variant names: a query without context_vi has fewer.
    variant_names: list[str] = []
    for v in all_variants.values():
        for name in v:
            if name not in variant_names:
                variant_names.append(name)

    baseline_top = {
        qid: top_n(built[qid]["names"], all_variants[qid]["baseline"], args.hedge_videos)
        for qid in built
    }
    untargeted = [q for q in built if q not in TARGETS]

    print(f"\nhedge = top-{args.hedge_videos} videos served")
    header = (
        f"{'variant':24s} {'r1q04':>7s} {'r1q18':>7s} {'served?':>9s} "
        f"{'churn/5':>8s}  needed hedge"
    )
    print(header)
    print("-" * len(header))

    rows = []
    for name in variant_names:
        target_ranks = {}
        for qid, target in TARGETS.items():
            v = all_variants[qid].get(name)
            target_ranks[qid] = ranks(built[qid]["names"], v).get(target) if v is not None else None
        churn = 0
        for qid in untargeted:
            v = all_variants[qid].get(name)
            if v is None:
                continue
            if top_n(built[qid]["names"], v, args.hedge_videos) != baseline_top[qid]:
                churn += 1
        both = [r for r in target_ranks.values() if r is not None]
        served = all(r <= args.hedge_videos for r in both) if len(both) == len(TARGETS) else False
        needed = max(both) if both else None
        rows.append(
            {
                "variant": name,
                "r1q04": target_ranks["r1q04"],
                "r1q18": target_ranks["r1q18"],
                "serves_both": served,
                "churn_untargeted": churn,
                "hedge_needed_for_both": needed,
            }
        )
        print(
            f"{name:24s} {str(target_ranks['r1q04']):>7s} {str(target_ranks['r1q18']):>7s} "
            f"{'YES' if served else 'no':>9s} {churn:>8d}  {needed}"
        )

    best = min((r for r in rows if r["hedge_needed_for_both"]), key=lambda r: r["hedge_needed_for_both"])
    print(
        f"\nbest by hedge depth needed to serve BOTH known targets: {best['variant']} "
        f"(hedge {best['hedge_needed_for_both']}, churn {best['churn_untargeted']}/5)"
    )
    print(
        "churn = how many of the 5 TRAKE queries with NO known target change their\n"
        "served set. It is not a score; it is the blast radius. n=2 targets cannot\n"
        "validate any of these — see B1/B2."
    )
    Path(args.out).write_text(json.dumps(rows, indent=2), encoding="utf-8")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
