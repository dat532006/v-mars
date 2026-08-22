"""PROBE — is `lexical_source="vector"` really the whole UI/CLI ranking drift?

The working state names it as the root cause from reading
``backend/aic/service.py:819-826`` against ``backend/aic/query_lang.py:73``. That
is a code argument, and a code argument can be wrong about what dominates. This
runs both configurations through the *same* service and scores each against the
CLI ranking that produced every number the team has:

    control    DEFAULT_ARMS as shipped          (arm1/arm2 lexical = English)
    treatment  arm1/arm2 lexical_source="vi"    (arm3 already "vi")

``DEFAULT_ARMS`` is never mutated — the treatment is a ``dataclasses.replace``
tuple handed to a second ``AicSearchService``, which is the same constructor the
API uses.

If the treatment lands on 100/100 agreement with the CLI, the drift is entirely
the lexical channel and nothing else differs between the two paths. If it does
not, something else is in play and the plan must say so.

    py runs/cli_pinned/lexical_drift_probe.py --limit 12
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from collections import defaultdict
from dataclasses import replace
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

from backend.aic.service import DEFAULT_ARMS, AicSearchService  # noqa: E402

OUT = REPO_ROOT / "runs" / "cli_pinned" / "lexical_drift.json"


def cli_ranking(path: Path) -> dict[str, list[tuple[str, int]]]:
    grouped: dict[str, list[tuple[str, int]]] = defaultdict(list)
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            grouped[row["query_id"]].append((row["video_id"], int(row["frame_id"])))
    return dict(grouped)


def fused_pairs(outcome) -> list[tuple[str, int]]:
    return [(item.video_id, int(item.frame_id)) for item in outcome.fused]


def compare(got: list[tuple[str, int]], want: list[tuple[str, int]]) -> dict:
    return {
        "exact_order": got == want,
        "same_set": set(got) == set(want),
        "same_rank1": bool(got and want and got[0] == want[0]),
        "common": len(set(got) & set(want)),
        "top20_same_set": set(got[:20]) == set(want[:20]),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--queries", default="runs/a1_rehearsal/queries_pack.jsonl")
    parser.add_argument("--ranked", default="runs/a1_rehearsal/fused.csv")
    parser.add_argument("--limit", type=int, default=12)
    args = parser.parse_args()

    queries = [
        json.loads(line)
        for line in (REPO_ROOT / args.queries).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ][: args.limit]
    want = cli_ranking(REPO_ROOT / args.ranked)

    treatment_arms = tuple(
        replace(spec, lexical_source="vi") if spec.lexical_source == "vector" else spec
        for spec in DEFAULT_ARMS
    )
    print("control  :", [(s.name, s.lexical_source) for s in DEFAULT_ARMS])
    print("treatment:", [(s.name, s.lexical_source) for s in treatment_arms])

    results: dict[str, dict] = {}
    for label, arms in (("control", DEFAULT_ARMS), ("treatment", treatment_arms)):
        service = AicSearchService(arms=arms)
        service.warmup()
        rows = []
        for query in queries:
            outcome = service.search(
                query_vi=query.get("query_vi", ""),
                query_en=query.get("query_en", ""),
                query_id=query["id"],
                k=3,
                top=100,
            )
            rows.append(
                {"query_id": query["id"], **compare(fused_pairs(outcome), want[query["id"]])}
            )
            print(f"  {label} {query['id']}: {rows[-1]}", flush=True)
        results[label] = {
            "queries": len(rows),
            "exact_order": sum(r["exact_order"] for r in rows),
            "same_set": sum(r["same_set"] for r in rows),
            "same_rank1": sum(r["same_rank1"] for r in rows),
            "top20_same_set": sum(r["top20_same_set"] for r in rows),
            "mean_common_of_100": round(statistics.fmean(r["common"] for r in rows), 1),
            "per_query": rows,
        }
        del service

    summary = {
        label: {k: v for k, v in data.items() if k != "per_query"}
        for label, data in results.items()
    }
    OUT.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))
    print(f"-> {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
