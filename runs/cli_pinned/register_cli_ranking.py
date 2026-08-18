"""PROTOTYPE — is a CLI ranked CSV loadable into the review layer without Search?

Not production. Nothing here is wired into a route; it exists to answer one
question with bytes instead of opinion:

    can the backend hand the operator screen a ranking that came from
    ``scripts/aic_search.py`` + ``aic_fuse``, under the contract
    ``AicSearchResponse`` already has, without running retrieval — and does the
    ranking survive that trip **exactly**?

"Exactly" is the whole point. The measured UI/CLI divergence (10/81 same top-20)
means the only ranking with score evidence behind it is the CLI one, so a review
screen fed by anything else is reviewing an unmeasured list. The acceptance bar
is therefore (query_id, rank, video_id, frame_id) identical on all 81x100 rows,
not "high overlap".

Reuses the real ``_result_item`` and the real ``snapshot_id`` so the payload is
the one the UI already knows how to render, and so this measures the actual
seam rather than a convenient stand-in.

    py runs/cli_pinned/register_cli_ranking.py \\
        --ranked runs/a1_rehearsal/fused.csv \\
        --manifest runs/a1_rehearsal/query_manifest.jsonl \\
        --out runs/cli_pinned/pinned_payload.json
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

from backend.aic.service import AicSearchService  # noqa: E402
from backend.aic.snapshot import snapshot_id  # noqa: E402
from backend.api.aic_routes import _result_item  # noqa: E402

#: What the arm list of a pinned ranking says. Deliberately not an arm name: the
#: fused list is not attributable to one arm, and calling it "arm2" would make
#: the snapshot context collide with a real search for the same query.
PINNED_ARM = "cli_pinned"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_ranked(path: Path) -> dict[str, list[dict]]:
    """Group an aic_ranked_csv by query, keeping file order."""
    grouped: dict[str, list[dict]] = defaultdict(list)
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            grouped[(row.get("query_id") or "").strip()].append(row)
    return dict(grouped)


def build(
    service: AicSearchService,
    ranked: Path,
    manifest: Path,
    corpus_dir: str,
) -> tuple[list[dict], dict]:
    source_sha = sha256_file(ranked)
    types = {
        json.loads(line)["query_id"]: json.loads(line)["type"]
        for line in manifest.read_text(encoding="utf-8").splitlines()
        if line.strip()
    }
    grouped = read_ranked(ranked)
    media = service.media()

    payloads: list[dict] = []
    errors: list[str] = []
    for query_id, rows in grouped.items():
        query_type = types.get(query_id)
        if query_type is None:
            errors.append(f"{query_id}: not in manifest")
            continue
        # Rank contiguity is checked here rather than trusted: a CSV is a file
        # anyone can edit, and a gap would silently renumber the submission.
        ranks = [int(r["rank"]) for r in rows]
        if ranks != list(range(1, len(rows) + 1)):
            errors.append(f"{query_id}: ranks are not 1..{len(rows)}")
            continue
        items = []
        for row in rows:
            frame_ids = [int(part) for part in str(row["frame_id"]).split(",") if part != ""]
            items.append(
                _result_item(
                    service,
                    corpus_dir,
                    media,
                    rank=int(row["rank"]),
                    video_id=row["video_id"],
                    frame_ids=frame_ids,
                    score=0.0,
                    arms=[PINNED_ARM],
                    arm_ranks={PINNED_ARM: int(row["rank"]) - 1},
                )
            )
        payloads.append(
            {
                "query_id": query_id,
                "query_type": query_type,
                # The context half of the snapshot is bound to the *source
                # artifact*, not to a query text: two pins of the same CSV are
                # the same review session, a pin of a re-run CSV is not.
                "snapshot_id": snapshot_id(
                    query_id=query_id,
                    query_type=query_type,
                    query_vi=f"{PINNED_ARM}:{source_sha}",
                    arms=[PINNED_ARM],
                    top=len(items),
                ),
                "source": ranked.as_posix(),
                "source_sha256": source_sha,
                "results": [item.model_dump() for item in items],
                "answers_owed": query_type == "qa",
            }
        )

    meta = {
        "source": ranked.as_posix(),
        "source_sha256": source_sha,
        "corpus_dir": corpus_dir,
        "queries": len(payloads),
        "rows": sum(len(p["results"]) for p in payloads),
        "errors": errors,
    }
    return payloads, meta


def verify(payloads: list[dict], ranked: Path) -> dict:
    """(query_id, rank, video_id, frame_id) must survive the trip untouched."""
    grouped = read_ranked(ranked)
    exact_queries = 0
    diff_rows: list[dict] = []
    for payload in payloads:
        rows = grouped[payload["query_id"]]
        same = True
        for row, item in zip(rows, payload["results"], strict=True):
            csv_frames = [int(p) for p in str(row["frame_id"]).split(",") if p != ""]
            if (
                int(row["rank"]) != item["rank"]
                or row["video_id"] != item["video_id"]
                or csv_frames != item["frame_ids"]
            ):
                same = False
                diff_rows.append(
                    {
                        "query_id": payload["query_id"],
                        "csv": [row["rank"], row["video_id"], row["frame_id"]],
                        "payload": [item["rank"], item["video_id"], item["frame_ids"]],
                    }
                )
        exact_queries += int(same)
    return {
        "queries": len(payloads),
        "exact_queries": exact_queries,
        "diff_rows": len(diff_rows),
        "sample_diffs": diff_rows[:10],
        "verdict": "PASS" if exact_queries == len(payloads) and not diff_rows else "FAIL",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ranked", default="runs/a1_rehearsal/fused.csv")
    parser.add_argument("--manifest", default="runs/a1_rehearsal/query_manifest.jsonl")
    parser.add_argument("--corpus-dir", default="data/aic_corpus_so400m_reshot")
    parser.add_argument("--out", default="runs/cli_pinned/pinned_payload.json")
    args = parser.parse_args()

    started = time.perf_counter()
    service = AicSearchService()
    payloads, meta = build(
        service,
        REPO_ROOT / args.ranked,
        REPO_ROOT / args.manifest,
        args.corpus_dir,
    )
    meta["build_seconds"] = round(time.perf_counter() - started, 2)
    report = verify(payloads, REPO_ROOT / args.ranked)
    meta["parity"] = report

    out = REPO_ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps({"meta": meta, "queries": payloads}, ensure_ascii=False),
        encoding="utf-8",
    )
    print(json.dumps(meta, ensure_ascii=False, indent=1))
    print(f"-> {out}")
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
