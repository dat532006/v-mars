"""Producer for precomputed query artifacts (Plan32GB T2).

Two artifacts, both aimed at the same problem: the machines that must run the
fusion are not always the machines that can hold a 4.5 GB text tower or pay
~11.5 s/query for NMT.

1. ``--emit embeddings`` — encode every query once into a verified
   ``.npy`` + ``.meta.json`` pair (``backend/aic/query_embeddings.py``). A
   consumer can then search the matching corpus with **no text tower loaded**.
2. ``--emit translations`` — the VI→EN column, in the exact shape the search CLI
   already consumes via ``--query-en-field``.

    # so400m query vectors for the reshot corpus, chunking as arm3 uses it
    py scripts/aic_precompute_queries.py --emit embeddings \\
        --queries-file data/eval/queries_btc_vi.jsonl \\
        --corpus-dir data/aic_corpus_so400m_reshot \\
        --text-field query_vi --query-chunking mean \\
        --out-dir data/query_embeddings/so400m_vi_mean

    # canonical VI->EN column
    py scripts/aic_precompute_queries.py --emit translations \\
        --queries-file data/eval/queries_btc_kis.jsonl \\
        -o runs/precompute/queries_vi2en_vinai.jsonl

⚠️ Translation shape matters, and it is not cosmetic. The runs that produced
0.5040/0.5240 used the **standalone** file (``id``/``query_en``/``type``, no
``query_vi``), which makes the lexical channel fall back to English. Emitting a
merged file that keeps ``query_vi`` changes arm2 from 0.4260 to 0.4240
(docs/Reports/Round1/_archive/tongketfinaltest.md §5.3). ``--keep-vi`` produces the merged shape
and prints that warning; the default reproduces the measured runs.

Ownership: this is the **producer**. The consumer-side
``aic_search.py --query-embedding-file`` flag belongs to Plan4GB U6 and is
intentionally not added here — this script and
``backend/aic/query_embeddings.py`` define the schema it will read.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

from backend.aic.atomic_io import atomic_write_text  # noqa: E402
from backend.aic.corpus import load_corpus  # noqa: E402
from backend.aic.query_embeddings import (  # noqa: E402
    load_query_embeddings,
    save_query_embeddings,
    sha256_file,
    upgrade_v1_meta,
)
from backend.aic.service import (  # noqa: E402
    QUERY_CHUNKING_MODES,
    build_encoder,
    encode_chunked_query,
)
from backend.aic.translate import BACKENDS, resolve_device  # noqa: E402


def read_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def emit_embeddings(args: argparse.Namespace) -> int:
    queries_path = Path(args.queries_file)
    entries = read_jsonl(queries_path)
    if not entries:
        raise SystemExit(f"{queries_path}: no queries")

    query_ids: list[str] = []
    texts: list[str] = []
    missing: list[str] = []
    for line_no, entry in enumerate(entries, start=1):
        qid = entry.get("id") or entry.get("query_id")
        text = (entry.get(args.text_field) or "").strip()
        if not qid:
            raise SystemExit(f"{queries_path}:{line_no}: missing id/query_id")
        if not text:
            missing.append(str(qid))
            continue
        query_ids.append(str(qid))
        texts.append(text)
    if missing:
        # Fail closed: a half-populated artifact is the stale-artifact failure
        # this whole schema exists to prevent.
        raise SystemExit(
            f"{len(missing)} query(ies) have no {args.text_field!r}: "
            f"{', '.join(missing[:5])}{' ...' if len(missing) > 5 else ''}"
        )

    print(f"[precompute] loading corpus {args.corpus_dir} for its embedding space ...")
    corpus = load_corpus(args.corpus_dir, verify_hash=not args.skip_corpus_hash_check)
    encoder = build_encoder(args.encoder, corpus)
    print(
        f"[precompute] encoder={type(encoder).__name__} space={encoder.embed_space} "
        f"chunking={args.query_chunking} · {len(texts)} queries"
    )

    started = time.perf_counter()
    vectors = np.zeros((len(texts), corpus.dim), dtype=np.float32)
    for i, text in enumerate(texts):
        vec = encode_chunked_query(encoder, text, mode=args.query_chunking)
        if not isinstance(vec, np.ndarray):
            # "max" mode yields one vector per chunk and is a *search-time*
            # strategy: the pooling happens against corpus rows, so there is no
            # single query vector to cache. Refuse rather than silently store
            # something that scores differently from the live path.
            raise SystemExit(
                "--query-chunking max produces one vector per chunk and cannot be "
                "precomputed into a single-vector artifact; use off or mean"
            )
        vectors[i] = vec
    elapsed = time.perf_counter() - started

    meta = save_query_embeddings(
        args.out_dir,
        query_ids,
        vectors,
        embed_space=encoder.embed_space,
        model_name=getattr(encoder, "model_name", "") or corpus.model_name,
        text_field=args.text_field,
        query_chunking=args.query_chunking,
        source_file=str(queries_path).replace("\\", "/"),
        source_sha256=sha256_file(queries_path),
        created_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        extra={
            "corpus_dir": str(args.corpus_dir).replace("\\", "/"),
            "encoder_kind": args.encoder,
            "encode_seconds": round(elapsed, 2),
        },
    )

    # Read it straight back through the real loader: an artifact that cannot
    # pass its own gate must not leave this machine.
    verified = load_query_embeddings(args.out_dir)
    verified.require_space(corpus.embed_space)
    verified.require_covers(query_ids)
    verified.require_source(queries_path)

    print(
        f"[precompute] wrote {args.out_dir}: {meta['n_rows']} x {meta['dim']} "
        f"({meta['embed_space']}) in {elapsed:.1f}s ({elapsed / len(texts):.3f}s/query)"
    )
    print(f"[precompute] features_sha256={meta['features_sha256']}")
    print("[precompute] round-trip verify: OK (schema, hash, space, coverage, source)")
    return 0


def emit_translations(args: argparse.Namespace) -> int:
    queries_path = Path(args.queries_file)
    rows = read_jsonl(queries_path)
    missing = [row.get("id") for row in rows if not (row.get("query_vi") or "").strip()]
    if missing:
        raise SystemExit(f"[precompute] {len(missing)} row(s) have no query_vi: {missing[:5]}")

    device = resolve_device(args.device)
    print(
        f"[precompute] {args.model} on {device}, {len(rows)} queries (beams={args.beams}) ...",
        flush=True,
    )
    started = time.perf_counter()
    english = BACKENDS[args.model]([row["query_vi"] for row in rows], device, args.beams)
    elapsed = time.perf_counter() - started

    if args.keep_vi:
        print(
            "[precompute] WARNING: --keep-vi emits the merged shape (query_vi retained). "
            "That routes the lexical/BM25 channel to Vietnamese and measured 0.4240 on "
            "arm2 instead of the 0.4260 behind the 0.5040/0.5240 evidence "
            "(docs/Reports/Round1/_archive/tongketfinaltest.md §5.3).",
            file=sys.stderr,
        )

    out_path = Path(args.output)
    # newline=None (platform translation) reproduces what the original
    # scripts/aic_translate_queries.py writes with a plain open(..., "w"): CRLF
    # on Windows. The committed data/eval/queries_btc_vi2en_vinai.jsonl is CRLF,
    # and this producer is supposed to regenerate that artifact byte for byte —
    # forcing "\n" here changed every line of the diff while leaving the
    # translations character-identical, which is exactly the kind of difference
    # that wastes an hour during a rehearsal.
    with atomic_write_text(out_path, newline=None) as handle:
        for row, text in zip(rows, english):
            out = {"id": row.get("id") or row.get("query_id"), "query_en": text}
            if row.get("type"):
                out["type"] = row["type"]
            if args.keep_vi:
                out["query_vi"] = row["query_vi"]
            handle.write(json.dumps(out, ensure_ascii=False) + "\n")

    print(
        f"[precompute] wrote {out_path} in {elapsed:.1f}s "
        f"({elapsed / max(len(rows), 1):.2f}s/query)"
    )
    print(f"[precompute] sha256={sha256_file(out_path)}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--emit", choices=["embeddings", "translations"], required=True)
    parser.add_argument("--queries-file")
    parser.add_argument("--out-dir", help="embeddings: artifact directory")
    parser.add_argument("-o", "--output", help="translations: output JSONL path")
    parser.add_argument("--corpus-dir", default="data/aic_corpus_so400m_reshot")
    parser.add_argument("--skip-corpus-hash-check", action="store_true")
    parser.add_argument(
        "--encoder", choices=["auto", "clip", "multilingual", "siglip"], default="auto"
    )
    parser.add_argument(
        "--text-field",
        default="query_vi",
        help="entry field to encode (query_vi for the raw-VI arm, query_en for a "
        "translated arm). Recorded in the artifact metadata.",
    )
    parser.add_argument("--query-chunking", choices=QUERY_CHUNKING_MODES, default="off")
    parser.add_argument("--model", choices=sorted(BACKENDS), default="vinai")
    parser.add_argument("--beams", type=int, default=5)
    parser.add_argument("--device", default="auto")
    parser.add_argument(
        "--keep-vi",
        action="store_true",
        help="translations: also keep query_vi (merged shape). Changes the lexical "
        "channel and therefore the score — see the module docstring.",
    )
    parser.add_argument(
        "--upgrade-schema",
        action="store_true",
        help="embeddings: re-stamp an existing artifact in --out-dir for the current "
        "schema (adds bundle_sha256) instead of encoding. Verifies the recorded "
        "features_sha256 AND re-derives the query id mapping from the source query "
        "file first; the matrix is never touched",
    )
    parser.add_argument(
        "--allow-unverified-mapping",
        action="store_true",
        help="--upgrade-schema only: stamp even though the source query file is gone, "
        "so the row->query mapping cannot be re-derived. Recorded in the metadata as "
        "bundle_mapping_verified=false — a v1 mapping nobody checked must not become a "
        "v2 mapping that looks checked",
    )
    args = parser.parse_args()

    if args.emit == "embeddings":
        if not args.out_dir:
            parser.error("--emit embeddings requires --out-dir")
        if args.upgrade_schema:
            meta = upgrade_v1_meta(
                args.out_dir,
                queries_file=args.queries_file,
                allow_unverified_mapping=args.allow_unverified_mapping,
            )
            print(
                f"[precompute] {args.out_dir}: schema_version={meta['schema_version']} "
                f"bundle_sha256={meta['bundle_sha256'][:12]}… "
                f"(upgraded from v{meta.get('bundle_upgraded_from', '?')}, matrix untouched, "
                f"mapping_verified={meta.get('bundle_mapping_verified')})"
            )
            return 0
        if not args.queries_file:
            parser.error("--emit embeddings requires --queries-file")
        return emit_embeddings(args)
    if args.upgrade_schema:
        parser.error("--upgrade-schema only applies to --emit embeddings")
    if args.allow_unverified_mapping:
        parser.error("--allow-unverified-mapping only applies to --upgrade-schema")
    if not args.queries_file:
        parser.error("--emit translations requires --queries-file")
    if not args.output:
        parser.error("--emit translations requires -o/--output")
    return emit_translations(args)


if __name__ == "__main__":
    raise SystemExit(main())
