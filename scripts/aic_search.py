"""Query -> 100-slot submission CSV, end to end, on CPU.

Thin CLI over :mod:`backend.aic.service`, which holds the actual pipeline: text
query -> text encode -> vector search over the Tier-0 corpus -> soft metadata
boost -> tier-filled, shot-deduped, density-aware 100-slot answer list ->
aic_ranked_csv export. The operator API (``backend/api/aic_routes.py``) calls
that same module, so CLI and UI cannot drift apart (T1.1).

Usage (single ad hoc query):
    py scripts/aic_search.py "a news anchor in a television studio" --query-id q1

Usage (batch from a queries file, one JSON object per line with "id"/"query" or
"query_en"/"query_vi"):
    py scripts/aic_search.py --queries-file data/eval/my_queries.jsonl -o submissions/sub.csv

Usage (Q&A: submission with an empty answer_text column + a human review sheet
of the reviewable real-keyframe slots -- see scripts/aic_apply_answers.py to
fold typed answers back in):
    py scripts/aic_search.py --type qa --queries-file data/eval/qa_queries.jsonl \\
        -o submissions/qa.csv --review-out submissions/qa_review.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.console import ensure_utf8_console  # noqa: E402

# See console.ensure_utf8_console's docstring: Windows console streams default
# to a legacy codepage that crashes on Vietnamese query/CLIP text, *after* the
# submission CSV has already been written — call this before any print().
ensure_utf8_console()

from backend.aic.corpus import DEFAULT_CORPUS_DIR, load_corpus  # noqa: E402
from backend.aic.densify import (  # noqa: E402
    MAPPED_ONLY_DENSITY_PLAN,
    NeighborSpans,
    count_interpolated,
)
from backend.aic.media_info import DEFAULT_MEDIA_INFO_DIR, MediaInfoStore  # noqa: E402
from backend.aic.objects import DEFAULT_OBJECTS_INDEX_PATH, ObjectIndex  # noqa: E402
from backend.aic.query_embeddings import (  # noqa: E402
    QueryEmbeddingError,
    load_query_embeddings,
)
from backend.aic.query_lang import query_texts, summarize_query_languages  # noqa: E402
from backend.aic.retrieval import (  # noqa: E402
    DEFAULT_LEXICAL_MODE,
    LEXICAL_MODES,
    METADATA_BOOST_WEIGHT,
    OBJECT_BOOST_WEIGHT,
)
from backend.aic.service import (  # noqa: E402
    CANDIDATE_POOL_SIZE,
    DEFAULT_QUERY_CHUNKING,
    DEFAULT_REVIEW_TOP,
    LONG_QUERY_WORD_WARN,
    QUERY_CHUNKING_MODES,
    REVIEW_FIELDNAMES,
    build_answers,
    build_encoder,
    build_review_rows,
    encode_chunked_query,
    parse_density_plan,
    require_vietnamese_capable,
    run_query,
    run_query_from_vector,
    warn_long_query,
    write_review_csv,
)
from backend.aic.submission import export_answers_aic_ranked_csv  # noqa: E402

# Re-exported so existing importers (tests, other scripts) keep working after
# the logic moved into backend/aic/service.py.
__all__ = [
    "CANDIDATE_POOL_SIZE",
    "DEFAULT_QUERY_CHUNKING",
    "DEFAULT_REVIEW_TOP",
    "LONG_QUERY_WORD_WARN",
    "QUERY_CHUNKING_MODES",
    "REVIEW_FIELDNAMES",
    "build_answers",
    "build_encoder",
    "build_review_rows",
    "encode_chunked_query",
    "main",
    "parse_density_plan",
    "require_vietnamese_capable",
    "run_query",
    "run_query_from_vector",
    "warn_long_query",
    "write_review_csv",
]


def _load_manifest_media_dirs(manifest_path: str) -> list[dict[str, str]]:
    """Read the batch manifest CSV rows (each with a ``media_info_dir`` column)."""
    with open(manifest_path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> None:
    parser = argparse.ArgumentParser(description="AIC text query -> 100-slot submission")
    parser.add_argument("query", nargs="?", help="ad hoc query text")
    parser.add_argument("--query-id", default="q_adhoc")
    parser.add_argument("--queries-file", help="JSONL of {id, query|query_en|query_vi}")
    parser.add_argument("--corpus-dir", default=str(DEFAULT_CORPUS_DIR))
    parser.add_argument(
        "--skip-corpus-hash-check",
        action="store_true",
        help="skip corpus sha256 verification for legacy/ad-hoc inspection only",
    )
    parser.add_argument("--media-dir", default=str(DEFAULT_MEDIA_INFO_DIR))
    parser.add_argument(
        "--manifest",
        help="batch manifest CSV; loads media-info from every batch's "
        "media_info_dir (multi-batch metadata) instead of just --media-dir",
    )
    parser.add_argument("-o", "--output", default="submissions/aic_search_output.csv")
    parser.add_argument("--top", type=int, default=10, help="how many top hits to print per query")
    parser.add_argument(
        "--density-plan",
        default=",".join(str(d) for d in MAPPED_ONLY_DENSITY_PLAN),
        help=(
            "comma-separated per-tier frame density. Default '1,1,1,1,1' submits "
            "only real keyframe frame_ids (mapped-only, safe). Pass e.g. '1,1,1,2,3' "
            "to interpolate extra frame_ids into the cheap tail tiers — but those "
            "ids may not be BTC-valid (Q-05); see docs/Reports/Round1/Problem.md."
        ),
    )
    parser.add_argument(
        "--type",
        choices=["kis", "qa"],
        default="kis",
        help="answer shape: kis = (video_id, frame_id); qa = (video_id, frame_id, answer_text)",
    )
    parser.add_argument(
        "--review-out", help="write a human review sheet (real-keyframe slots only) to this path"
    )
    parser.add_argument(
        "--review-top",
        type=int,
        default=DEFAULT_REVIEW_TOP,
        help="max reviewable rows written per query (default: %(default)s)",
    )
    parser.add_argument(
        "--use-objects",
        action="store_true",
        help="apply the object-detection soft boost from data/aic_corpus/objects.jsonl "
        "(build it first with pipelines/build_aic_objects.py)",
    )
    parser.add_argument("--objects-index", default=str(DEFAULT_OBJECTS_INDEX_PATH))
    parser.add_argument(
        "--skip-objects-hash-check",
        action="store_true",
        help="skip objects.jsonl sha256 verification against its objects.meta.json "
        "sibling (P0-05 residual) -- for legacy/ad-hoc inspection only, same escape "
        "hatch as --skip-corpus-hash-check",
    )
    parser.add_argument(
        "--lexical-mode",
        choices=LEXICAL_MODES,
        default=DEFAULT_LEXICAL_MODE,
        help="metadata boost scorer: 'bm25' (default, IDF-weighted) or 'overlap' "
        "(the original unweighted token fraction, for ablation)",
    )
    parser.add_argument(
        "--boost-weight",
        type=float,
        default=METADATA_BOOST_WEIGHT,
        help=f"weight of the metadata (title/description) soft boost "
        f"(default {METADATA_BOOST_WEIGHT}); 0 disables it. Exposed for the "
        f"P2-05 ablation — the default was never swept against real GT.",
    )
    parser.add_argument(
        "--object-boost-weight",
        type=float,
        default=OBJECT_BOOST_WEIGHT,
        help=f"weight of the object-detection soft boost (default "
        f"{OBJECT_BOOST_WEIGHT}); 0 disables it. Only applies with --use-objects.",
    )
    parser.add_argument(
        "--encoder",
        choices=["auto", "clip", "multilingual", "siglip"],
        default="auto",
        help="query text tower. 'auto' picks the tower matching the corpus's "
        "embed_space (multilingual for the legacy CLIP corpus, so Vietnamese "
        "works out of the box; SigLIP for a re-embedded corpus). 'clip' forces "
        "the English-only OpenAI tower (for reproducing the EN baseline).",
    )
    parser.add_argument(
        "--query-chunking",
        choices=QUERY_CHUNKING_MODES,
        default=DEFAULT_QUERY_CHUNKING,
        help="how to handle a query longer than the tower's token context "
        "(measured: 80/100 BTC queries exceed CLIP's 77 tokens, median 20%% "
        "dropped). 'off' (default) keeps today's silent-truncation behavior. "
        "'mean' splits into sentence chunks and mean-pools their vectors. "
        "'max' splits and max-pools the per-row search score across chunks "
        "(one corpus.search per chunk; metric-consistent with R@k). Only "
        "'clip'/'siglip' encoders support chunking -- see backend/aic/query_chunk.py.",
    )
    parser.add_argument(
        "--translate",
        action="store_true",
        help="Track B: translate Vietnamese-only queries to English with the "
        "local resolver before CLIP encoding (only relevant with --encoder clip).",
    )
    parser.add_argument(
        "--query-en-field",
        default="query_en",
        help="entry field feeding the vector/English channel (default: query_en). "
        "Point at a precomputed machine-translation column (e.g. 'query_en_vinai') "
        "to run Track B from a file with NO NMT loaded, while query_vi still drives "
        "the Vietnamese lexical boost.",
    )
    parser.add_argument(
        "--query-embedding-file",
        help="Plan4GB U6: a precomputed query-embedding artifact (directory, or "
        "its query_embeddings.npy) from scripts/aic_precompute_queries.py -- runs "
        "the whole arm with NO text tower loaded (the SigLIP2-so400m arms cannot "
        "load at all on a 4 GB machine). Batch mode only (--queries-file). "
        "--encoder/--query-chunking are ignored (the vectors are already pooled "
        "however the producer chose); --translate is rejected outright, because "
        "unlike those two it would actually load a model.",
    )
    args = parser.parse_args()

    if not args.query and not args.queries_file:
        parser.error("provide a query string or --queries-file")
    if args.query_embedding_file and not args.queries_file:
        parser.error("--query-embedding-file requires --queries-file (no ad hoc single query)")
    if args.query_embedding_file and args.query:
        parser.error("--query-embedding-file is for batch mode only; drop the ad hoc query string")
    if args.query_embedding_file and args.translate:
        # --encoder and --query-chunking are cheap to ignore: they only pick how a
        # vector would have been made, and the vector already exists. --translate is
        # different in kind -- honouring it loads the NMT model, which is the exact
        # cost this mode exists to avoid (a 4 GB machine cannot pay it). Silently
        # ignoring it would be just as wrong: the operator asked for translation and
        # would get English-channel text that was never translated. So: refuse.
        parser.error(
            "--query-embedding-file already carries pooled vectors; --translate would "
            "load NMT for nothing (use --query-en-field to point at a precomputed "
            "machine-translation column instead)"
        )

    density_plan = parse_density_plan(args.density_plan)
    if any(d > 1 for d in density_plan):
        print(
            f"[aic_search] WARNING: density plan {density_plan} interpolates frame_ids that "
            "have no shipped keyframe; BTC may reject them (Q-05). Use the default "
            "'1,1,1,1,1' for a mapped-only submission."
        )

    print(f"[aic_search] loading corpus from {args.corpus_dir} ...")
    corpus = load_corpus(args.corpus_dir, verify_hash=not args.skip_corpus_hash_check)
    spans = NeighborSpans.from_corpus(corpus)
    if args.manifest:
        media_dirs = [row["media_info_dir"] for row in _load_manifest_media_dirs(args.manifest)]
        print(f"[aic_search] loading media-info from {len(media_dirs)} batch dir(s)")
        media = MediaInfoStore.load(media_dirs)
    else:
        media = MediaInfoStore.load(args.media_dir)
    if media.corrupt_files:
        print(
            f"[aic_search] WARNING: {len(media.corrupt_files)} corrupt media-info file(s) skipped"
        )
    objects = None
    if args.use_objects:
        objects = ObjectIndex.load(args.objects_index, verify_hash=not args.skip_objects_hash_check)
        corpus_videos = {row.video_id for row in corpus.rows}
        covered = len(objects.videos_covered & corpus_videos)
        pct = 100.0 * covered / len(corpus_videos) if corpus_videos else 0.0
        print(
            f"[aic_search] loaded object index: {len(objects)} keyframe rows, "
            f"{covered}/{len(corpus_videos)} corpus videos covered ({pct:.1f}%)"
        )
        # The object boost is dead weight if the index barely overlaps the
        # corpus — a truncated/partial objects download (7/873 videos was the
        # shipped-artifact defect) makes --use-objects a silent no-op rather
        # than an error. Warn loudly instead of pretending the channel is live.
        if pct < 90.0:
            print(
                f"[aic_search] WARNING: object index covers only {pct:.1f}% of corpus videos; "
                "the object boost is inactive for the rest. Rebuild it from a complete "
                "objects-aic25-b* download via pipelines/build_aic_objects.py"
            )
    query_embeddings = None
    encoder = None
    if args.query_embedding_file:
        embedding_dir = Path(args.query_embedding_file)
        if embedding_dir.suffix == ".npy":
            embedding_dir = embedding_dir.parent
        try:
            query_embeddings = load_query_embeddings(embedding_dir)
            query_embeddings.require_space(corpus.embed_space)
        except QueryEmbeddingError as exc:
            print(f"[aic_search] FATAL: precomputed query embeddings rejected: {exc}")
            sys.exit(1)
        print(
            f"[aic_search] query embeddings: {len(query_embeddings)} vector(s) from "
            f"{embedding_dir} space={query_embeddings.embed_space} "
            f"model={query_embeddings.model_name!r} -- NO text tower loaded"
        )
        if args.query_chunking != DEFAULT_QUERY_CHUNKING:
            print(
                f"[aic_search] NOTE: --query-chunking {args.query_chunking!r} is ignored with "
                "--query-embedding-file (producer already pooled: "
                f"query_chunking={query_embeddings.query_chunking!r})"
            )
    else:
        encoder = build_encoder(args.encoder, corpus)
        print(
            f"[aic_search] encoder={type(encoder).__name__} space={encoder.embed_space} "
            f"(handles_vietnamese={getattr(encoder, 'handles_vietnamese', False)})"
        )
    vi_resolver = None
    if args.translate:
        from backend.utils.translation import translate_vi_to_en

        vi_resolver = translate_vi_to_en

    query_answers: dict[str, list] = {}
    review_rows: list[dict] = []
    problems: list[str] = []

    if args.query:
        t0 = time.time()
        warn_long_query(args.query_id, args.query, encoder)
        slots = run_query(
            args.query_id,
            args.query,
            encoder,
            corpus,
            media,
            spans,
            density_plan,
            objects,
            lexical_mode=args.lexical_mode,
            query_chunking=args.query_chunking,
            boost_weight=args.boost_weight,
            object_boost_weight=args.object_boost_weight,
        )
        interpolated = count_interpolated(slots)
        level = "WARNING: " if interpolated else ""
        print(f"[aic_search] {level}slots: {len(slots)} total, {interpolated} interpolated")
        print(f"[aic_search] encoding (CLIP) / boosting (lexical) with: {args.query!r}")
        answers = build_answers(args.type, slots)
        print(f"[aic_search] '{args.query}' -> {len(answers)} slots in {time.time() - t0:.2f}s")
        for s in slots[: args.top]:
            print(f"  {s.video_id} frame={s.frame_id}")
        query_answers[args.query_id] = answers
        if args.review_out:
            review_rows.extend(
                build_review_rows(args.query_id, slots, corpus, media, args.review_top)
            )
    else:
        language_records = []
        vi_query_ids: list[str] = []
        with open(args.queries_file, encoding="utf-8") as handle:
            entries = [json.loads(line) for line in handle if line.strip()]
        if query_embeddings is not None:
            try:
                query_embeddings.require_source(args.queries_file)
                entry_ids = [
                    str(e.get("id") or e.get("query_id"))
                    for e in entries
                    if e.get("id") or e.get("query_id")
                ]
                query_embeddings.require_covers(entry_ids)
            except QueryEmbeddingError as exc:
                print(f"[aic_search] FATAL: precomputed query embeddings rejected: {exc}")
                sys.exit(1)
        # Collect every malformed entry instead of skipping silently, so the run
        # fails closed when it did not cover the whole query set (P1-08). A
        # per-entry ``type`` lets one mixed kis/qa file run in a single command.
        for line_no, entry in enumerate(entries, start=1):
            qid = entry.get("id") or entry.get("query_id")
            selected_texts = query_texts(
                entry, vi_resolver=vi_resolver, en_field=args.query_en_field
            )
            vector_text = selected_texts.vector_text
            lexical_text = selected_texts.lexical_text
            language_records.append(selected_texts)
            if selected_texts.vector_lang == "vi":
                vi_query_ids.append(str(qid or f"line {line_no}"))
                if query_embeddings is None:
                    # Fail fast rather than submit a zero-scoring run (the 0.0000
                    # bug). Skipped for precomputed vectors: require_space above
                    # already proved the tower that produced them handles this
                    # space, and encoder is None here -- asking a None encoder
                    # "handles_vietnamese" would reject a legitimately-covered
                    # raw-VI query.
                    require_vietnamese_capable(encoder, vi_query_ids)
            entry_type = entry.get("type", args.type)
            if not qid:
                problems.append(f"line {line_no}: missing id/query_id")
                continue
            if not vector_text:
                problems.append(f"{qid}: empty query text")
                continue
            if entry_type not in ("kis", "qa"):
                problems.append(f"{qid}: unsupported type {entry_type!r} (use aic_trake for trake)")
                continue
            warn_long_query(str(qid), vector_text, encoder)
            if query_embeddings is not None:
                slots = run_query_from_vector(
                    query_embeddings.vector_for(str(qid)),
                    corpus,
                    media,
                    spans,
                    density_plan,
                    objects,
                    lexical_text=lexical_text,
                    lexical_mode=args.lexical_mode,
                    boost_weight=args.boost_weight,
                    object_boost_weight=args.object_boost_weight,
                )
            else:
                slots = run_query(
                    qid,
                    vector_text,
                    encoder,
                    corpus,
                    media,
                    spans,
                    density_plan,
                    objects,
                    lexical_text=lexical_text,
                    lexical_mode=args.lexical_mode,
                    query_chunking=args.query_chunking,
                    boost_weight=args.boost_weight,
                    object_boost_weight=args.object_boost_weight,
                )
            interpolated = count_interpolated(slots)
            level = "WARNING: " if interpolated else ""
            print(f"[aic_search] {level}slots: {len(slots)} total, {interpolated} interpolated")
            query_answers[qid] = build_answers(entry_type, slots)
            if args.review_out:
                review_rows.extend(build_review_rows(qid, slots, corpus, media, args.review_top))
            print(
                f"[aic_search] {qid} [{entry_type}]: {len(slots)} slots "
                f"(CLIP={vector_text!r}, lexical={lexical_text!r})"
            )
        language_counts = summarize_query_languages(language_records)
        language_summary = ", ".join(
            f"{count} {language}" for language, count in language_counts.items() if count
        )
        print(f"[aic_search] CLIP language: {language_summary or '0 queries'}")
        if vi_query_ids:
            # Reaching here means the encoder handles Vietnamese (an English-only
            # tower would have raised in require_vietnamese_capable), so this is
            # informational, not a warning: raw-VI queries are being encoded by a
            # Vietnamese-capable tower ({encoder}).
            if query_embeddings is not None:
                print(
                    f"[aic_search] {len(vi_query_ids)}/{len(entries)} queries are raw Vietnamese, "
                    f"served from precomputed vectors (space {query_embeddings.embed_space}, "
                    f"model {query_embeddings.model_name!r})"
                )
            else:
                print(
                    f"[aic_search] {len(vi_query_ids)}/{len(entries)} queries encoded from raw "
                    f"Vietnamese by {type(encoder).__name__} (multilingual space "
                    f"{encoder.embed_space})"
                )

        print(
            f"[aic_search] coverage: {len(query_answers)}/{len(entries)} entries produced "
            f"({len(problems)} problem(s))"
        )
        for p in problems[:10]:
            print(f"[aic_search]   PROBLEM: {p}")

    if args.queries_file and problems:
        print(f"[aic_search] FAIL: {len(problems)} entr(ies) not covered")
        sys.exit(1)

    out_path = export_answers_aic_ranked_csv(query_answers, args.output)
    print(f"[aic_search] wrote {out_path} ({len(query_answers)} queries)")

    if args.review_out:
        review_path = write_review_csv(review_rows, args.review_out)
        print(f"[aic_search] wrote review sheet {review_path} ({len(review_rows)} rows)")


if __name__ == "__main__":
    main()
