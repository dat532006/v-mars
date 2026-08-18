"""Rehearse the UI submission path: search -> 3 operator packs -> merge -> export.

Runbook §4.0 ("hai-ba nguoi duyet, mot nguoi nop") is marked PENDING_MANUAL: the
merge has unit tests but no run where a *merged* pack actually reached
``/api/aic/export`` and earned a verdict. The CLI path (A1) proves the packer;
it does not touch this one, and the UI path is the one the night runs on.

Three phases, so the middle one can use the real TypeScript merge:

    search   -> runs/a1_rehearsal/ui/searches.json  (one /search per query)
    packs    -> runs/a1_rehearsal/ui/pack_op{1,2,3}.json
    export   -> POST /api/aic/export with the merged pack, print the verdict

Phase ``packs`` writes the three operator files; ``node runs/a1_rehearsal/
merge_packs.mjs`` merges them through frontend/src/aic/packFile.ts; ``export``
reads the merged file back.

Not a repo tool: this is rehearsal evidence, kept next to the artifacts it
produced, in the same spirit as runs/stage1_diag_b3.py.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
OUT_DIR = REPO_ROOT / "runs" / "a1_rehearsal" / "ui"
BASE = "http://127.0.0.1:8010"


def post(path: str, payload: dict, timeout: int = 600) -> dict:
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE}{path}", data=body, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def phase_search(queries_path: Path, manifest_path: Path) -> None:
    manifest = {row["query_id"]: row["type"] for row in load_jsonl(manifest_path)}
    queries = load_jsonl(queries_path)
    out: dict[str, dict] = {}
    started = time.perf_counter()
    for i, query in enumerate(queries, start=1):
        qid = query["id"]
        payload = {
            "query_vi": query.get("query_vi", ""),
            "query_en": query.get("query_en", ""),
            "query_id": qid,
            "query_type": manifest.get(qid, "kis"),
            "arms": ["arm1", "arm2", "arm3"],
            "k": 3,
            "top": 100,
        }
        data = post("/api/aic/search", payload)
        out[qid] = {
            "snapshot_id": data["snapshot_id"],
            "query_type": data["query_type"],
            "degraded": data["degraded"],
            "elapsed_ms": data["elapsed_ms"],
            "arm_elapsed_ms": {arm["name"]: arm["elapsed_ms"] for arm in data["arms"]},
            "results": [
                {"video_id": r["video_id"], "frame_id": r["frame_id"], "frame_ids": r["frame_ids"]}
                for r in data["results"]
            ],
        }
        if i % 20 == 0:
            print(f"  {i}/{len(queries)} searched", flush=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "searches.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    degraded = [qid for qid, v in out.items() if v["degraded"]]
    print(
        f"searched {len(out)} query(ies) in {time.perf_counter() - started:.1f}s, "
        f"degraded={len(degraded)} -> {OUT_DIR / 'searches.json'}"
    )


def phase_packs(answers_path: Path, operators: int) -> None:
    searches = json.loads((OUT_DIR / "searches.json").read_text(encoding="utf-8"))
    typed = {}
    if answers_path.exists():
        import csv

        with answers_path.open(encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                if (row.get("answer") or "").strip():
                    typed[row["query_id"]] = row["answer"].strip()

    buckets: list[list[dict]] = [[] for _ in range(operators)]
    for i, (qid, data) in enumerate(sorted(searches.items())):
        answer_text = typed.get(qid, "") if data["query_type"] == "qa" else ""
        buckets[i % operators].append(
            {
                "queryId": qid,
                "queryType": data["query_type"],
                "snapshotId": data["snapshot_id"],
                "reviewedAt": "2026-08-18T00:00:00.000Z",
                "answers": [
                    {
                        "video_id": r["video_id"],
                        "frame_id": r["frame_id"],
                        "answer_text": answer_text,
                    }
                    for r in data["results"]
                ],
            }
        )
    for n, bucket in enumerate(buckets, start=1):
        path = OUT_DIR / f"pack_op{n}.json"
        path.write_text(
            json.dumps(
                {
                    "kind": "vmars.aic.operator-pack",
                    "version": 1,
                    "exportedAt": "2026-08-18T00:00:00.000Z",
                    "operator": f"op{n}",
                    "queries": bucket,
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        print(f"operator {n}: {len(bucket)} query(ies) -> {path}")


def phase_export(manifest_path: Path, label: str) -> int:
    merged = json.loads((OUT_DIR / "pack_merged.json").read_text(encoding="utf-8"))
    payload = {
        "queries": [
            {
                "query_id": q["queryId"],
                "type": q["queryType"],
                "snapshot_id": q["snapshotId"],
                "answers": q["answers"],
            }
            for q in merged["queries"]
        ],
        "manifest_path": str(manifest_path),
        "require_complete": True,
        "debug_export": False,
        "label": label,
    }
    started = time.perf_counter()
    data = post("/api/aic/export", payload)
    elapsed = time.perf_counter() - started
    (OUT_DIR / "export_response.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    keys = [
        "upload_ready",
        "validator_valid",
        "ranked_valid",
        "coverage_ok",
        "manifest_is_official",
        "provenance_valid",
        "manifest_queries",
        "expected_queries",
        "missing_queries",
        "zip_path",
        "zip_sha256",
        "decoded_frames_count",
        "decoded_frames_refused",
    ]
    print(f"export took {elapsed:.1f}s")
    for key in keys:
        if key in data:
            value = data[key]
            if isinstance(value, list) and len(value) > 5:
                value = f"{len(value)} item(s)"
            print(f"  {key:24s} {value}")
    return 0 if data.get("upload_ready") else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("phase", choices=["search", "packs", "export"])
    parser.add_argument("--queries", default="runs/a1_rehearsal/queries_pack.jsonl")
    parser.add_argument("--manifest", default="runs/a1_rehearsal/query_manifest.jsonl")
    parser.add_argument("--answers", default="runs/a1_rehearsal/qa_review_sheet.csv")
    parser.add_argument("--operators", type=int, default=3)
    parser.add_argument("--label", default="a1_ui_merged")
    args = parser.parse_args()

    if args.phase == "search":
        phase_search(REPO_ROOT / args.queries, REPO_ROOT / args.manifest)
        return 0
    if args.phase == "packs":
        phase_packs(REPO_ROOT / args.answers, args.operators)
        return 0
    return phase_export(Path(args.manifest), args.label)


if __name__ == "__main__":
    raise SystemExit(main())
