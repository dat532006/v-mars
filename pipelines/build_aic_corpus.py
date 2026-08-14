"""Build the AIC 2026 corpus artifact from Tier-0 data (one-time, CPU-only).

Single-batch, reads:
    data/map-keyframes-aic25-b1/map-keyframes/*.csv
    data/clip-features-32-aic25-b1/clip-features-32/*.npy

Multi-batch (``--manifest``), reads a CSV of
``batch_id,map_keyframes_dir,features_dir,media_info_dir,objects_dir`` (see
``data/manifests/aic_batches.csv``) and concatenates every batch into one
corpus (A7 fix — strategy doc R-05: "batch 2 về = thêm một dòng CSV + chạy
lại build, không sửa code"). Video ids are assumed globally unique across
batches; ``concat_corpora`` raises if a video_id collides between two rows.

Writes:
    data/aic_corpus/{features.npy, rows.jsonl, meta.json}

Usage:
    py pipelines/build_aic_corpus.py
    py pipelines/build_aic_corpus.py --features-dir ... --map-dir ... --out ...
    py pipelines/build_aic_corpus.py --manifest data/manifests/aic_batches.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

# Allow running as a plain script (python pipelines/build_aic_corpus.py).
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.corpus import (  # noqa: E402
    DEFAULT_CORPUS_DIR,
    DEFAULT_FEATURES_DIR,
    Corpus,
    build_corpus,
    concat_corpora,
    save_corpus,
)
from backend.aic.keyframe_map import DEFAULT_MAP_KEYFRAMES_DIR, KeyframeMap  # noqa: E402


def load_manifest(path: Path | str) -> list[dict[str, str]]:
    with Path(path).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def build_corpus_from_manifest(
    manifest_rows: list[dict[str, str]],
    *,
    model_name: str = "",
    embed_space: str = "",
) -> Corpus:
    """Build and concatenate one corpus per manifest row.

    ``model_name``/``embed_space`` must reach every ``build_corpus`` call:
    ``concat_corpora`` copies them off the *inputs*, so dropping them here
    stamps a so400m multi-batch corpus as legacy CLIP in meta.json (and picks
    the wrong calibrated shot threshold), which the query tower then silently
    mismatches.
    """
    corpora: list[Corpus] = []
    for row in manifest_rows:
        batch_id = row["batch_id"]
        print(f"[build] batch {batch_id}: loading keyframe map from {row['map_keyframes_dir']} ...")
        kmap = KeyframeMap.load(row["map_keyframes_dir"])
        print(f"[build] batch {batch_id}: {len(kmap)} videos, {kmap.total_keyframes()} keyframes")
        print(f"[build] batch {batch_id}: assembling features from {row['features_dir']} ...")
        corpora.append(
            build_corpus(
                kmap,
                features_dir=row["features_dir"],
                batch_id=batch_id,
                model_name=model_name,
                embed_space=embed_space,
            )
        )
    return concat_corpora(corpora)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build AIC 2026 corpus artifact")
    parser.add_argument("--map-dir", default=str(DEFAULT_MAP_KEYFRAMES_DIR))
    parser.add_argument("--features-dir", default=str(DEFAULT_FEATURES_DIR))
    parser.add_argument("--out", default=str(DEFAULT_CORPUS_DIR))
    parser.add_argument(
        "--manifest", help="CSV of batch_id,map_keyframes_dir,features_dir,... (multi-batch build)"
    )
    parser.add_argument(
        "--embed-space",
        default="",
        help="Encoder space id these features live in (e.g. 'siglip2-base-patch16-224'). "
        "Recorded in meta.json; the query tower must match it. Empty = legacy CLIP corpus.",
    )
    parser.add_argument(
        "--model-name",
        default="",
        help="Full model name/path that produced the features, for provenance.",
    )
    args = parser.parse_args()

    t0 = time.time()
    manifest_rows: list[dict[str, str]] | None = None
    if args.manifest:
        manifest_rows = load_manifest(args.manifest)
        print(f"[build] {len(manifest_rows)} batch(es) from {args.manifest}")
        corpus = build_corpus_from_manifest(
            manifest_rows,
            model_name=args.model_name,
            embed_space=args.embed_space,
        )
    else:
        print(f"[build] loading keyframe map from {args.map_dir} ...")
        kmap = KeyframeMap.load(args.map_dir)
        print(f"[build] {len(kmap)} videos, {kmap.total_keyframes()} keyframes")
        print(f"[build] assembling features from {args.features_dir} ...")
        corpus = build_corpus(
            kmap,
            features_dir=args.features_dir,
            model_name=args.model_name,
            embed_space=args.embed_space,
        )

    meta = save_corpus(corpus, out_dir=args.out)

    # Record which manifest (and its media/objects dirs) produced this corpus, so
    # downstream tools can pick up batch-2 metadata/objects rather than silently
    # ignoring the manifest's extra columns (NEW-4). Written alongside meta.json.
    if manifest_rows is not None:
        provenance = {
            "manifest": str(args.manifest),
            "batches": [{k: row.get(k, "") for k in row} for row in manifest_rows],
        }
        (Path(args.out) / "manifest_used.json").write_text(
            json.dumps(provenance, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    dt = time.time() - t0
    print(f"[build] wrote {args.out}")
    print(f"[build] meta: {meta}")
    print(f"[build] done in {dt:.1f}s")


if __name__ == "__main__":
    main()
