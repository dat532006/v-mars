"""Query -> 100-slot submission CSV, end to end, on CPU.

This is the whole KIS/QA pipeline glued together: text query -> CLIP encode ->
vector search over the Tier-0 corpus -> soft metadata boost -> tier-filled,
shot-deduped, density-aware 100-slot answer list -> aic_ranked_csv export.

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

from backend.aic.atomic_io import atomic_write_text  # noqa: E402
from backend.aic.corpus import DEFAULT_CORPUS_DIR, Corpus, load_corpus  # noqa: E402
from backend.aic.densify import (  # noqa: E402
    MAPPED_ONLY_DENSITY_PLAN,
    NeighborSpans,
    SlotFrame,
    count_interpolated,
    fill_slots_dense,
)
from backend.aic.encoder import (  # noqa: E402
    ClipTextEncoder,
    MultilingualClipTextEncoder,
    SiglipTextEncoder,
    make_text_encoder,
)
from backend.aic.media_info import DEFAULT_MEDIA_INFO_DIR, MediaInfoStore  # noqa: E402
from backend.aic.objects import DEFAULT_OBJECTS_INDEX_PATH, ObjectIndex  # noqa: E402
from backend.aic.query_lang import (  # noqa: E402
    query_texts,
    summarize_query_languages,
)
from backend.aic.retrieval import (  # noqa: E402
    DEFAULT_LEXICAL_MODE,
    LEXICAL_MODES,
    retrieve_candidates,
)
from backend.aic.scoring import KISAnswer, QAAnswer  # noqa: E402
from backend.aic.submission import export_answers_aic_ranked_csv  # noqa: E402

CANDIDATE_POOL_SIZE = 3000  # generous recall pool fed into the slot builder (H4)
DEFAULT_REVIEW_TOP = 30

# CLIP tokenizes to a 77-token context (SigLIP: 64) and truncates the overflow
# *silently* — a long AIC description loses its tail with no error. ~1.3 tokens
# per word, minus 2 special tokens, so ~55 words is the CLIP danger line. Warn so
# a truncated query is visible rather than a mystery low score (encoder trap #2).
LONG_QUERY_WORD_WARN = 55


def warn_long_query(qid: str, text: str) -> None:
    """Print a warning when a query is long enough that CLIP likely truncates it."""
    words = len(text.split())
    if words > LONG_QUERY_WORD_WARN:
        print(
            f"[aic_search] WARNING: {qid} query is {words} words (~>{LONG_QUERY_WORD_WARN}); "
            "CLIP truncates at 77 tokens silently — the tail may be dropped. Consider "
            "shortening or splitting the description."
        )

REVIEW_FIELDNAMES = [
    "query_id",
    "rank",
    "video_id",
    "frame_id",
    "n",
    "pts_time",
    "keyframe_path",
    "youtube_url",
    "title",
    "answer",
]


def parse_density_plan(raw: str) -> tuple[int, ...]:
    """Parse a comma-separated ``--density-plan`` string, e.g. "1,1,1,2,3"."""
    return tuple(int(x) for x in raw.split(","))


def _load_manifest_media_dirs(manifest_path: str) -> list[dict[str, str]]:
    """Read the batch manifest CSV rows (each with a ``media_info_dir`` column)."""
    with open(manifest_path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def run_query(
    query_id: str,
    vector_text: str,
    encoder: ClipTextEncoder,
    corpus,
    media: MediaInfoStore,
    spans: NeighborSpans,
    density_plan: tuple[int, ...] = MAPPED_ONLY_DENSITY_PLAN,
    objects: ObjectIndex | None = None,
    lexical_text: str | None = None,
    lexical_mode: str = DEFAULT_LEXICAL_MODE,
) -> list[SlotFrame]:
    """Encode ``vector_text`` for CLIP search; boost with ``lexical_text``.

    ``lexical_text`` defaults to ``vector_text`` (ad hoc single-string queries),
    but batch entries pass the Vietnamese side so the metadata boost matches
    BTC's Vietnamese metadata (P1-06/NEW-3).
    """
    query_vec = encoder.encode_one(vector_text)
    candidates = retrieve_candidates(
        query_vec,
        corpus,
        top_k=CANDIDATE_POOL_SIZE,
        query_text=lexical_text if lexical_text is not None else vector_text,
        media=media,
        objects=objects,
        lexical_mode=lexical_mode,
    )
    return fill_slots_dense(candidates, spans, density_plan=density_plan)


def build_encoder(kind: str, corpus):
    """Build the query text encoder and reject a corpus/tower space mismatch.

    Searching a corpus with a tower that encodes into a *different* space
    produces plausible-looking but meaningless scores with no crash — the exact
    trap documented in backend/aic/encoder.py, here enforced at the corpus
    boundary. ``kind='auto'`` selects the tower matching ``corpus.embed_space``.
    """
    if kind == "auto":
        encoder = make_text_encoder(corpus.embed_space)
    elif kind == "clip":
        encoder = ClipTextEncoder()
    elif kind == "multilingual":
        encoder = MultilingualClipTextEncoder()
    elif kind == "siglip":
        model_name = corpus.model_name or f"google/{corpus.embed_space}"
        encoder = SiglipTextEncoder(model_name=model_name)
    else:
        raise ValueError(f"unknown encoder kind: {kind!r}")

    if encoder.embed_space != corpus.embed_space:
        raise SystemExit(
            f"[aic_search] FATAL: encoder space {encoder.embed_space!r} != corpus space "
            f"{corpus.embed_space!r}. Searching a corpus with a mismatched text tower yields "
            f"meaningless scores. Use --encoder auto, or re-embed/rebuild so the spaces agree."
        )
    return encoder


def require_vietnamese_capable(encoder, vi_query_ids: list[str]) -> None:
    """Fail loudly if raw-Vietnamese queries are routed to an English-only tower.

    This is the guard that should have stopped the 0.0000 Vietnamese run: an
    English-only CLIP tower silently encodes Vietnamese into the wrong place. If
    any query stayed ``vector_lang=='vi'`` and the tower can't handle it, stop
    rather than submit a zero-scoring run.
    """
    if vi_query_ids and not getattr(encoder, "handles_vietnamese", False):
        raise SystemExit(
            f"[aic_search] FATAL: {len(vi_query_ids)} query(ies) are raw Vietnamese but the "
            f"selected encoder ({type(encoder).__name__}) is English-only. This is the 0.0000 "
            f"failure. Use --encoder auto (multilingual/SigLIP) or --translate. "
            f"First offenders: {', '.join(vi_query_ids[:10])}"
        )


def build_answers(query_type: str, slots: list[SlotFrame]) -> list:
    """Convert generic density-aware slots into the typed Answer for export."""
    if query_type == "qa":
        return [QAAnswer(s.video_id, s.frame_id, "") for s in slots]
    return [KISAnswer(s.video_id, s.frame_id) for s in slots]


def build_review_rows(
    query_id: str,
    slots: list[SlotFrame],
    corpus: Corpus,
    media: MediaInfoStore,
    review_top: int = DEFAULT_REVIEW_TOP,
) -> list[dict]:
    """Build human-review rows for the reviewable slots of one query.

    Only ``offset == 0`` slots (real keyframes, not densify.py interpolated
    frames) have an actual image on disk to look at, so those are the only
    ones offered for review -- everything else gets its answer via fallback
    propagation in ``aic_apply_answers.py``. Rows are drawn from the actual
    submitted slot order, so an (video_id, frame_id) here is always an exact
    match against a row of the real submission CSV.
    """
    rows: list[dict] = []
    for rank, s in enumerate(slots, start=1):
        if len(rows) >= review_top:
            break
        if s.is_interpolated:
            continue
        anchor = corpus.rows[s.anchor_row]
        info = media.get(s.video_id)
        title = info.title if info else ""
        watch_url = info.watch_url if info else ""
        youtube_url = ""
        if watch_url:
            sep = "&" if "?" in watch_url else "?"
            youtube_url = f"{watch_url}{sep}t={int(anchor.pts_time)}s"
        rows.append(
            {
                "query_id": query_id,
                "rank": str(rank),
                "video_id": s.video_id,
                "frame_id": str(s.frame_id),
                "n": str(anchor.n),
                "pts_time": f"{anchor.pts_time:.3f}",
                "keyframe_path": f"Keyframes/{s.video_id}/{anchor.n:03d}.jpg",
                "youtube_url": youtube_url,
                "title": title,
                "answer": "",
            }
        )
    return rows


def write_review_csv(rows: list[dict], out_path: Path | str) -> Path:
    out_path = Path(out_path)
    with atomic_write_text(out_path) as handle:
        writer = csv.DictWriter(handle, fieldnames=REVIEW_FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)
    return out_path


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
            "ids may not be BTC-valid (Q-05); see docs/Reports/Problem.md."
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
        "--lexical-mode",
        choices=LEXICAL_MODES,
        default=DEFAULT_LEXICAL_MODE,
        help="metadata boost scorer: 'bm25' (default, IDF-weighted) or 'overlap' "
        "(the original unweighted token fraction, for ablation)",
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
    args = parser.parse_args()

    if not args.query and not args.queries_file:
        parser.error("provide a query string or --queries-file")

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
        objects = ObjectIndex.load(args.objects_index)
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
        warn_long_query(args.query_id, args.query)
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
                # Fail fast rather than submit a zero-scoring run (the 0.0000 bug).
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
            warn_long_query(str(qid), vector_text)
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
