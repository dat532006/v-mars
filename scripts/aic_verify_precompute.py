"""Verify a precomputed query-embedding artifact against the live encoder.

Producer-side QA for Plan32GB T2. It answers the only question that matters
about a shipped artifact: *would a machine using these cached vectors get the
same answers as a machine that ran the tower itself?*

Three checks, strongest last:

1. **Vector equivalence** — re-encode the same texts with the live tower and
   compare element-wise. Floating-point re-runs are not guaranteed bit-identical
   across BLAS thread counts, so the gate is a tolerance, reported explicitly.
2. **Retrieval equivalence** — run the full slot pipeline from the cached
   vectors and from freshly encoded ones, and diff the two 100-slot lists per
   query. This is the check that would catch a subtly wrong artifact that still
   looks numerically close.
3. **Score equivalence** — write the cached-vector run as an ``aic_ranked_csv``
   so ``scripts/aic_eval.py`` scores it with the same scorer as everything else.

    py scripts/aic_verify_precompute.py \\
        --artifact data/query_embeddings/so400m_vi_mean \\
        --corpus-dir data/aic_corpus_so400m_reshot \\
        --queries-file data/eval/queries_btc_vi.jsonl \\
        --lexical-field query_vi -o runs/t2_verify/arm3_from_cache.csv

Note on ownership: this script *verifies*; it is not the consumer CLI. Wiring
``--query-embedding-file`` into ``scripts/aic_search.py`` so a 4 GB machine can
run a real submission from cached vectors is Plan4GB U6.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

from backend.aic.corpus import load_corpus  # noqa: E402
from backend.aic.densify import (  # noqa: E402
    MAPPED_ONLY_DENSITY_PLAN,
    NeighborSpans,
    fill_slots_dense,
)
from backend.aic.media_info import DEFAULT_MEDIA_INFO_DIR, MediaInfoStore  # noqa: E402
from backend.aic.query_embeddings import load_query_embeddings  # noqa: E402
from backend.aic.retrieval import retrieve_candidates  # noqa: E402
from backend.aic.scoring import KISAnswer  # noqa: E402
from backend.aic.service import (  # noqa: E402
    CANDIDATE_POOL_SIZE,
    build_encoder,
    encode_chunked_query,
)
from backend.aic.submission import export_answers_aic_ranked_csv  # noqa: E402


def _slots_for(vector, corpus, media, spans, lexical_text):
    candidates = retrieve_candidates(
        vector,
        corpus,
        top_k=CANDIDATE_POOL_SIZE,
        query_text=lexical_text,
        media=media,
        objects=None,
    )
    return fill_slots_dense(candidates, spans, density_plan=MAPPED_ONLY_DENSITY_PLAN)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--artifact", required=True)
    parser.add_argument("--corpus-dir", required=True)
    parser.add_argument("--queries-file", required=True)
    parser.add_argument(
        "--lexical-field",
        default="query_vi",
        help="entry field feeding the BM25 metadata channel during the retrieval diff",
    )
    parser.add_argument("--media-dir", default=str(DEFAULT_MEDIA_INFO_DIR))
    parser.add_argument("-o", "--output", help="write the cached-vector run here")
    parser.add_argument("--atol", type=float, default=1e-5)
    parser.add_argument(
        "--skip-online",
        action="store_true",
        help="artifact self-check only; do not load the tower (what a 4 GB box would do)",
    )
    args = parser.parse_args()

    artifact = load_query_embeddings(args.artifact)
    corpus = load_corpus(args.corpus_dir)
    artifact.require_space(corpus.embed_space)
    artifact.require_source(args.queries_file)

    entries = [
        json.loads(line)
        for line in Path(args.queries_file).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    by_id = {str(e.get("id") or e.get("query_id")): e for e in entries}
    artifact.require_covers(list(by_id))
    print(
        f"[verify] artifact OK: {len(artifact)} x {artifact.dim} in {artifact.embed_space} "
        f"(text_field={artifact.text_field}, chunking={artifact.query_chunking})"
    )

    spans = NeighborSpans.from_corpus(corpus)
    media = MediaInfoStore.load(args.media_dir)

    cached_answers: dict[str, list] = {}
    cached_slots: dict[str, list] = {}
    for qid in artifact.query_ids:
        lexical = (by_id[qid].get(args.lexical_field) or "").strip()
        slots = _slots_for(artifact.vector_for(qid), corpus, media, spans, lexical)
        cached_slots[qid] = [(s.video_id, s.frame_id) for s in slots]
        cached_answers[qid] = [KISAnswer(s.video_id, s.frame_id) for s in slots]

    if args.output:
        export_answers_aic_ranked_csv(cached_answers, args.output)
        print(f"[verify] wrote cached-vector run: {args.output}")

    if args.skip_online:
        print("[verify] --skip-online: no tower loaded, artifact self-check only")
        return 0

    encoder = build_encoder("auto", corpus)
    print(f"[verify] online encoder={type(encoder).__name__}")

    max_abs = 0.0
    min_cos = 1.0
    identical_lists = 0
    for qid in artifact.query_ids:
        text = (by_id[qid].get(artifact.text_field) or "").strip()
        online = encode_chunked_query(encoder, text, mode=artifact.query_chunking)
        if not isinstance(online, np.ndarray):
            raise SystemExit("artifact chunking mode is not single-vector; cannot compare")
        cached = artifact.vector_for(qid)
        max_abs = max(max_abs, float(np.abs(online - cached).max()))
        min_cos = min(min_cos, float(np.dot(online, cached)))

        lexical = (by_id[qid].get(args.lexical_field) or "").strip()
        online_slots = [
            (s.video_id, s.frame_id) for s in _slots_for(online, corpus, media, spans, lexical)
        ]
        identical_lists += online_slots == cached_slots[qid]

    total = len(artifact.query_ids)
    print(f"[verify] max |online - cached| : {max_abs:.3e}   (tolerance {args.atol:.0e})")
    print(f"[verify] min cosine(online, cached): {min_cos:.8f}")
    print(f"[verify] identical 100-slot lists : {identical_lists}/{total}")

    ok = max_abs <= args.atol and identical_lists == total
    print(f"[verify] VERDICT: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
