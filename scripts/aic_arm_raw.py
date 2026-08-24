"""Dump each arm's own top-N over the benchmark, before fusion (T2.3).

``aic_bench.py`` scores a fused list. That is the number the competition sees,
but it cannot say *which arm* lost a question: a fused miss looks identical
whether one arm never had the frame or all three ranked it 400th. The T2.3
deliverable is therefore the raw per-arm lists, and this is what produces them.

It also runs the two comparisons lane B owes without touching ``backend/``:

* **corpus** — the same arm against ``data/aic_corpus_so400m_reshot`` and
  against the T1.3 parity re-shot, via a local :func:`dataclasses.replace` on the
  ArmSpec. ``DEFAULT_SO400M_CORPUS_DIR`` is not touched; promoting is lane A's
  call after the numbers land.
* **chunking** — ``--chunking off|mean|max`` per run.

**English is gated, not guessed.** arm1 and arm2 read ``query_source="en"``, and
this machine has no English for the round-1 package and no NMT weights cached.
Rather than let the service fall through to an empty English string and produce
a plausible-looking ranked list built from nothing, a request for an EN arm
without ``--english`` stops with what is missing. A measurement of a query that
was never sent is worse than no measurement.

Usage:
    py scripts/aic_arm_raw.py --arms arm3 --chunking mean --out runs/arm3_mean
    py scripts/aic_arm_raw.py --arms arm3 --corpus-so400m data/aic_corpus_so400m_parity
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import time
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

from backend.aic.media_info import DEFAULT_MEDIA_INFO_DIR  # noqa: E402
from backend.aic.objects import DEFAULT_OBJECTS_INDEX_PATH  # noqa: E402
from backend.aic.ocr_index import (  # noqa: E402
    CANONICAL_OCR_ARTIFACT_SHA256,
    DEFAULT_OCR_ARTIFACT,
    DEFAULT_OCR_MAX_CANDIDATES,
    DEFAULT_OCR_META,
    OcrSearchConfig,
)
from backend.aic.official import sha256_file  # noqa: E402
from backend.aic.service import (  # noqa: E402
    DEFAULT_ARMS,
    QUERY_CHUNKING_PROFILES,
    AicSearchService,
    arms_for_chunking_profile,
)
from scripts.aic_eval_common import (  # noqa: E402
    DirtyTreeError,
    corpus_identity,
    effective_env,
    git_blob_sha256,
    git_state,
    require_clean_tree,
    write_hashes_txt,
)

DEFAULT_BENCHMARK = ROOT / "data" / "eval" / "benchmark_r1.jsonl"


def load_benchmark(path: Path) -> list[dict]:
    rows = [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]
    rows.sort(key=lambda r: r["n"])
    return rows


def load_english(path: Path | None) -> dict[str, str]:
    if path is None:
        return {}
    out: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        text = (row.get("query_en") or row.get("query") or "").strip()
        if text:
            out[row.get("query_id") or row["id"]] = text
    return out


def _run_inputs(args: argparse.Namespace) -> dict[str, Path]:
    """Every file whose bytes can change the ranking this run produces.

    Recorded by hash, not by path. The historical baseline named its inputs by
    path only, which means it can be replayed against different bytes and still
    report the same provenance.
    """
    inputs = {"benchmark": Path(args.benchmark), "script": Path(__file__)}
    if args.english:
        inputs["english"] = Path(args.english)
    if args.experimental_ocr:
        inputs["ocr_artifact"] = Path(args.ocr_artifact)
        inputs["ocr_meta"] = Path(args.ocr_meta)
    if args.objects_index:
        inputs["objects_index"] = Path(args.objects_index)
    return inputs


def directory_identity(path: Path) -> dict:
    """Hash a read-only input tree by relative path and file bytes."""
    if not path.is_dir():
        raise SystemExit(f"ERROR: input directory is missing: {path}")
    digest = hashlib.sha256()
    files = sorted(file for file in path.rglob("*") if file.is_file())
    for file in files:
        relative = file.relative_to(path).as_posix().encode("utf-8")
        digest.update(relative)
        digest.update(b"\0")
        digest.update(bytes.fromhex(sha256_file(file)))
    return {"path": str(path), "files": len(files), "tree_sha256": digest.hexdigest()}


def main() -> int:
    ap = argparse.ArgumentParser(description="Dump per-arm raw top-N over the benchmark.")
    ap.add_argument("--benchmark", default=str(DEFAULT_BENCHMARK))
    ap.add_argument("--arms", default="arm3", help="comma list, e.g. arm1,arm2,arm3")
    ap.add_argument("--chunking", default="-", help="off|mean|max, or '-' to keep each arm's own")
    ap.add_argument(
        "--chunking-profile",
        choices=sorted(QUERY_CHUNKING_PROFILES),
        default=None,
        help="per-arm profile from service.QUERY_CHUNKING_PROFILES (T1.1); "
        "mutually exclusive with --chunking, which sets one mode on every selected arm",
    )
    ap.add_argument("--corpus-so400m", default=None, help="override the so400m corpus dir")
    ap.add_argument("--corpus-clip", default=None, help="override the arm1 CLIP corpus dir")
    ap.add_argument("--media-dir", default=str(DEFAULT_MEDIA_INFO_DIR))
    ap.add_argument("--objects-index", default=str(DEFAULT_OBJECTS_INDEX_PATH))
    ap.add_argument("--english", default=None, help="JSONL supplying query_en per query_id")
    ap.add_argument("--top", type=int, default=100)
    ap.add_argument("--k", type=int, default=3, help="RRF k")
    ap.add_argument("--limit", type=int, default=0, help="0 = all questions")
    ap.add_argument("--out", required=True)
    ap.add_argument("--label", default="")
    ap.add_argument("--no-verify-hash", action="store_true", help="skip corpus hash check")
    ap.add_argument(
        "--experimental-ocr",
        action="store_true",
        help="enable the opt-in Option-B OCR channel on canonical text-bearing queries",
    )
    ap.add_argument("--ocr-artifact", default=str(DEFAULT_OCR_ARTIFACT))
    ap.add_argument("--ocr-meta", default=str(DEFAULT_OCR_META))
    ap.add_argument("--ocr-top-k", type=int, default=300)
    ap.add_argument("--ocr-max-candidates", type=int, default=DEFAULT_OCR_MAX_CANDIDATES)
    ap.add_argument("--ocr-weight", type=float, default=0.10)
    ap.add_argument("--ocr-max-per-video", type=int, default=20, help="0 disables the bound")
    ap.add_argument("--ocr-max-per-shot", type=int, default=2, help="0 disables the bound")
    ap.add_argument("--ocr-target-arm", default="arm2")
    ap.add_argument(
        "--ocr-expected-sha256",
        default=CANONICAL_OCR_ARTIFACT_SHA256,
        help="independent authority pin; changing meta+artifact together must still fail",
    )
    ap.add_argument(
        "--require-clean",
        action="store_true",
        help="refuse to run unless tracked files are unmodified. A baseline that "
        "records git_dirty=true records a commit that cannot reproduce it",
    )
    args = ap.parse_args()

    if args.chunking != "-" and args.chunking_profile:
        raise SystemExit("ERROR: --chunking and --chunking-profile are mutually exclusive")

    if args.require_clean:
        try:
            require_clean_tree()
        except DirtyTreeError as exc:
            raise SystemExit(f"ERROR: {exc}") from None

    names = [n.strip() for n in args.arms.split(",") if n.strip()]
    bench = load_benchmark(Path(args.benchmark))
    if args.limit:
        bench = bench[: args.limit]
    english = load_english(Path(args.english) if args.english else None)

    base_arms = list(DEFAULT_ARMS)
    if args.chunking_profile:
        base_arms = arms_for_chunking_profile(base_arms, args.chunking_profile)

    specs = []
    for spec in base_arms:
        if spec.name not in names:
            continue
        if args.corpus_so400m and "so400m" in spec.corpus_dir:
            spec = replace(spec, corpus_dir=args.corpus_so400m)
        if args.corpus_clip and spec.name == "arm1":
            spec = replace(spec, corpus_dir=args.corpus_clip)
        if spec.use_objects:
            spec = replace(spec, objects_index=args.objects_index)
        if args.chunking != "-":
            spec = replace(spec, query_chunking=args.chunking)
        specs.append(spec)

    unknown = set(names) - {s.name for s in specs}
    if unknown:
        raise SystemExit(f"ERROR: unknown arm(s): {sorted(unknown)}")

    # The English gate. Checked once, up front, against every question -- not
    # per query, where the first 23 would run and the report would carry a
    # silent hole.
    needs_en = [s.name for s in specs if s.query_source == "en"]
    if needs_en:
        missing = [r["query_id"] for r in bench if not english.get(r["query_id"])]
        if missing:
            raise SystemExit(
                f"ERROR: {needs_en} read query_source='en', and {len(missing)}/{len(bench)} "
                f"questions have no English text.\n"
                f"       Pass --english <jsonl with query_id + query_en>.\n"
                f"       No NMT weights are cached on this machine, and letting the service\n"
                f"       translate to an empty string would score a query never sent.\n"
                f"       First missing: {missing[:3]}"
            )

    out_dir = Path(args.out)
    if out_dir.exists():
        raise SystemExit(f"ERROR: output path already exists; refusing overwrite: {out_dir}")
    out_dir.mkdir(parents=True)

    ocr_config = OcrSearchConfig(
        top_k=args.ocr_top_k,
        weight=args.ocr_weight,
        max_candidates=args.ocr_max_candidates,
        max_per_video=args.ocr_max_per_video or None,
        max_per_shot=args.ocr_max_per_shot or None,
        target_arm=args.ocr_target_arm,
        expected_artifact_sha256=args.ocr_expected_sha256,
    )
    service = AicSearchService(
        arms=tuple(specs),
        media_dir=args.media_dir,
        verify_hash=not args.no_verify_hash,
        ocr_artifact_path=args.ocr_artifact,
        ocr_meta_path=args.ocr_meta,
        ocr_config=ocr_config,
    )

    per_arm: dict[str, list[dict]] = {s.name: [] for s in specs}
    fused_rows: list[dict] = []
    failures: list[str] = []
    started = time.perf_counter()

    for index, row in enumerate(bench, start=1):
        qid = row["query_id"]
        t0 = time.perf_counter()
        outcome = service.search(
            query_vi=row["query_vi"],
            query_en=english.get(qid, ""),
            arm_names=[s.name for s in specs],
            k=args.k,
            top=args.top,
            query_id=qid,
            enable_ocr=args.experimental_ocr,
        )
        if outcome.supplemental_degraded:
            failures.append(f"{qid}/ocr: {'; '.join(outcome.warnings)}")
        for arm in outcome.arms:
            if not arm.ok:
                failures.append(f"{qid}/{arm.name}: {arm.error or arm.skipped_reason}")
                continue
            for rank, slot in enumerate(arm.slots, start=1):
                per_arm[arm.name].append(
                    {
                        "query_id": qid,
                        "rank": rank,
                        "video_id": slot.video_id,
                        "frame_id": slot.frame_id,
                        "score": round(float(slot.score), 6),
                        "interpolated": slot.is_interpolated,
                    }
                )
        for rank, item in enumerate(outcome.fused, start=1):
            fused_rows.append(
                {
                    "query_id": qid,
                    "rank": rank,
                    "video_id": item.video_id,
                    "frame_id": item.frame_id,
                    "answer_text": "",
                }
            )
        print(
            f"[{index:>2}/{len(bench)}] {qid:<20} {time.perf_counter() - t0:6.2f}s  "
            f"arms_ok={','.join(outcome.arms_ok) or '-'}"
            + (f"  FAILED={','.join(outcome.arms_failed)}" if outcome.arms_failed else "")
        )

    for name, rows in per_arm.items():
        path = out_dir / f"{name}_raw.jsonl"
        with path.open("w", encoding="utf-8") as handle:
            for r in rows:
                handle.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"wrote {path}  ({len(rows)} rows)")

    ranked_path = out_dir / "ranked.csv"
    with ranked_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=["query_id", "rank", "video_id", "frame_id", "answer_text"]
        )
        writer.writeheader()
        writer.writerows(fused_rows)
    print(f"wrote {ranked_path}  ({len(fused_rows)} rows)")

    git_commit, git_dirty = git_state()
    ocr_identity = service.loaded_ocr_identity()
    input_paths = {name: path for name, path in _run_inputs(args).items() if path.is_file()}
    input_hashes = {name: sha256_file(path) for name, path in input_paths.items()}
    input_blobs = {name: git_blob_sha256(path) for name, path in input_paths.items()}
    meta = {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "git_commit": git_commit,
        "git_dirty": git_dirty,
        "label": args.label,
        "benchmark": str(args.benchmark),
        "questions": len(bench),
        "top": args.top,
        "rrf_k": args.k,
        "chunking_override": None if args.chunking == "-" else args.chunking,
        "chunking_profile": args.chunking_profile,
        "arms": [
            {
                "name": s.name,
                "corpus_dir": s.corpus_dir,
                "encoder": s.encoder,
                "query_source": s.query_source,
                "lexical_source": s.lexical_source,
                "query_chunking": s.query_chunking,
                "use_objects": s.use_objects,
            }
            for s in specs
        ],
        "arm_failures": failures,
        "experimental_ocr": args.experimental_ocr,
        "ocr": (
            {
                "artifact": args.ocr_artifact,
                "meta": args.ocr_meta,
                "score_config": ocr_config.score_config,
                "expected_artifact_sha256": ocr_config.expected_artifact_sha256,
                "loaded_identity": (
                    {
                        "artifact_sha256": ocr_identity.artifact_sha256,
                        "detector_version": ocr_identity.detector_version,
                        "schema_version": ocr_identity.schema_version,
                        "rows": ocr_identity.rows,
                        "nonempty": ocr_identity.nonempty,
                    }
                    if ocr_identity is not None
                    else None
                ),
            }
            if args.experimental_ocr
            else None
        ),
        "elapsed_s": round(time.perf_counter() - started, 1),
        "argv": sys.argv,
        # Effective values, including where nothing was exported: a run that
        # does not say which corpus it diversified against cannot be re-run.
        "env": effective_env(),
        "corpora": {
            spec.corpus_dir: corpus_identity(spec.corpus_dir)
            for spec in {s.corpus_dir: s for s in specs}.values()
            if Path(spec.corpus_dir, "meta.json").exists()
        },
        "media": directory_identity(Path(args.media_dir)),
        # Bytes-as-read and bytes-as-committed. They differ whenever a checkout
        # applies EOL conversion, and only the second is reproducible from the
        # commit this run pins -- recording just the first is what made an
        # earlier baseline unverifiable from its own git_commit.
        "inputs": input_hashes,
        "inputs_blob_sha256": input_blobs,
        "inputs_match_commit": {
            name: (None if input_blobs[name] is None else input_blobs[name] == input_hashes[name])
            for name in input_paths
        },
    }
    (out_dir / "RUN.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"wrote {out_dir / 'RUN.json'}")

    hashes = write_hashes_txt(
        out_dir / "HASHES.txt",
        [out_dir / f"{s.name}_raw.jsonl" for s in specs] + [ranked_path, out_dir / "RUN.json"],
    )
    print(f"wrote {hashes}")

    print()
    if failures:
        print(f"ARM FAILURES: {len(failures)}")
        for f in failures[:10]:
            print(f"  {f}")
        return 1
    print(f"OK — {len(bench)} câu, {len(specs)} arm, {meta['elapsed_s']}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
