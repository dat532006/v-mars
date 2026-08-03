"""Query -> 100-slot submission CSV, end to end, on CPU.

This is the whole KIS pipeline glued together: text query -> CLIP encode ->
vector search over the Tier-0 corpus -> soft metadata boost -> tier-filled,
shot-deduped 100-slot answer list -> aic_ranked_csv export.

Usage (single ad hoc query):
    py scripts/aic_search.py "a news anchor in a television studio" --query-id q1

Usage (batch from a queries file, one JSON object per line with "id"/"query" or
"query_en"/"query_vi"):
    py scripts/aic_search.py --queries-file data/eval/my_queries.jsonl -o submissions/sub.csv
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.corpus import DEFAULT_CORPUS_DIR, load_corpus  # noqa: E402
from backend.aic.encoder import ClipTextEncoder  # noqa: E402
from backend.aic.media_info import DEFAULT_MEDIA_INFO_DIR, MediaInfoStore  # noqa: E402
from backend.aic.retrieval import retrieve_candidates  # noqa: E402
from backend.aic.scoring import KISAnswer  # noqa: E402
from backend.aic.slots import fill_slots  # noqa: E402
from backend.aic.submission import export_answers_aic_ranked_csv  # noqa: E402

CANDIDATE_POOL_SIZE = 3000  # generous recall pool fed into the slot builder (H4)


def _query_text(entry: dict) -> str:
    return entry.get("query") or entry.get("query_en") or entry.get("query_vi") or ""


def run_query(
    query_id: str,
    query_text: str,
    encoder: ClipTextEncoder,
    corpus,
    media: MediaInfoStore,
) -> list[KISAnswer]:
    query_vec = encoder.encode_one(query_text)
    candidates = retrieve_candidates(
        query_vec, corpus, top_k=CANDIDATE_POOL_SIZE, query_text=query_text, media=media
    )
    slotted = fill_slots(candidates)
    return [KISAnswer(c.video_id, c.frame_id) for c in slotted]


def main() -> None:
    parser = argparse.ArgumentParser(description="AIC text query -> 100-slot submission")
    parser.add_argument("query", nargs="?", help="ad hoc query text")
    parser.add_argument("--query-id", default="q_adhoc")
    parser.add_argument("--queries-file", help="JSONL of {id, query|query_en|query_vi}")
    parser.add_argument("--corpus-dir", default=str(DEFAULT_CORPUS_DIR))
    parser.add_argument("--media-dir", default=str(DEFAULT_MEDIA_INFO_DIR))
    parser.add_argument("-o", "--output", default="submissions/aic_search_output.csv")
    parser.add_argument("--top", type=int, default=10, help="how many top hits to print per query")
    args = parser.parse_args()

    if not args.query and not args.queries_file:
        parser.error("provide a query string or --queries-file")

    print(f"[aic_search] loading corpus from {args.corpus_dir} ...")
    corpus = load_corpus(args.corpus_dir)
    media = MediaInfoStore.load(args.media_dir)
    encoder = ClipTextEncoder()

    query_answers: dict[str, list] = {}

    if args.query:
        t0 = time.time()
        answers = run_query(args.query_id, args.query, encoder, corpus, media)
        print(f"[aic_search] '{args.query}' -> {len(answers)} slots in {time.time() - t0:.2f}s")
        for answer in answers[: args.top]:
            print(f"  {answer.video_id} frame={answer.frame_id}")
        query_answers[args.query_id] = answers
    else:
        with open(args.queries_file, encoding="utf-8") as handle:
            entries = [json.loads(line) for line in handle if line.strip()]
        for entry in entries:
            qid = entry.get("id") or entry.get("query_id")
            text = _query_text(entry)
            if not qid or not text:
                print(f"[aic_search] skipping malformed entry: {entry}")
                continue
            answers = run_query(qid, text, encoder, corpus, media)
            query_answers[qid] = answers
            print(f"[aic_search] {qid}: {len(answers)} slots")

    out_path = export_answers_aic_ranked_csv(query_answers, args.output)
    print(f"[aic_search] wrote {out_path} ({len(query_answers)} queries)")


if __name__ == "__main__":
    main()
