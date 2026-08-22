"""Real per-stage wall time for the CLI baseline (Viec 5).

``scratchpad/repro.sh`` timed its stages with ``$(echo "$t1 - $t0" | bc)`` and
``bc`` is not installed here, so every stage logged ``0.00 s``. Those numbers
are unusable and this replaces them: ``time.perf_counter`` around a real
``subprocess.run`` of the same commands, writing a JSON any later report can
quote instead of an estimate.

Each number is the *cold* cost of one CLI invocation -- model load included,
because that is what an operator running the script actually waits for. The
hot per-query cost is measured separately through the live service.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"C:/Users/Admin/Code/AI Challenge")
PY = str(ROOT / ".venv/Scripts/python.exe")
OUT = ROOT / "runs/latency"
QUERIES_EN = "data/eval/queries_btc_vi2en_vinai.jsonl"
QUERIES_VI = "data/eval/queries_btc_vi.jsonl"
CLIP_CORPUS = "data/aic_corpus"
SO400M_CORPUS = "data/aic_corpus_so400m_reshot"

STAGES: list[tuple[str, list[str]]] = [
    (
        "arm1_clip_objects",
        [
            "scripts/aic_search.py", "--queries-file", QUERIES_EN,
            "--corpus-dir", CLIP_CORPUS, "--encoder", "clip", "--use-objects",
            "--density-plan", "1,1,1,1,1", "--top", "100",
            "-o", "runs/latency/arm1.csv",
        ],
    ),
    (
        "arm2_so400m_en",
        [
            "scripts/aic_search.py", "--queries-file", QUERIES_EN,
            "--corpus-dir", SO400M_CORPUS, "--encoder", "auto", "--top", "100",
            "-o", "runs/latency/arm2.csv",
        ],
    ),
    (
        "arm3_so400m_vi_mean",
        [
            "scripts/aic_search.py", "--queries-file", QUERIES_VI,
            "--corpus-dir", SO400M_CORPUS, "--encoder", "auto",
            "--query-chunking", "mean", "--top", "100",
            "-o", "runs/latency/arm3_mean.csv",
        ],
    ),
    (
        "fuse_rrf_k3",
        [
            "scripts/aic_fuse.py", "runs/latency/arm1.csv", "runs/latency/arm2.csv",
            "runs/latency/arm3_mean.csv", "--k", "3", "--top", "100",
            "-o", "runs/latency/fused_mean.csv",
        ],
    ),
    (
        "eval",
        [
            "scripts/aic_eval.py", "runs/latency/fused_mean.csv",
            "--gt", "data/eval/aic_ground_truth_btc.jsonl",
        ],
    ),
    (
        "pack_zip",
        [
            "scripts/aic_pack_submission.py", "runs/latency/fused_mean.csv",
            "--manifest", "data/eval/query_manifest_btc.jsonl",
            "--out-dir", "runs/latency/pack", "--zip", "runs/latency/pack/submission.zip",
        ],
    ),
    (
        "validate_zip",
        [
            "scripts/validate_submission.py", "runs/latency/pack/submission.zip",
            "--format", "official_zip",
            "--query-manifest", "data/eval/query_manifest_btc.jsonl",
        ],
    ),
]


def n_queries(path: str) -> int:
    with (ROOT / path).open(encoding="utf-8") as handle:
        return sum(1 for line in handle if line.strip())


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONUTF8="1")
    total_queries = n_queries(QUERIES_EN)
    results = []
    for name, argv in STAGES:
        log = OUT / f"{name}.log"
        t0 = time.perf_counter()
        proc = subprocess.run(
            [PY, *argv], cwd=ROOT, env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace",
        )
        dt = time.perf_counter() - t0
        log.write_text((proc.stdout or "") + (proc.stderr or ""), encoding="utf-8")
        row = {"stage": name, "rc": proc.returncode, "wall_s": round(dt, 2)}
        if name.startswith(("arm", "fuse")):
            row["ms_per_query"] = round(dt * 1000 / total_queries, 1)
        results.append(row)
        print(json.dumps(row), flush=True)
        if proc.returncode != 0:
            print(f"  !! {name} failed, see {log}", flush=True)

    summary = {
        "queries": total_queries,
        "note": "cold CLI wall time per invocation, model load included",
        "stages": results,
        "total_wall_s": round(sum(r["wall_s"] for r in results), 2),
    }
    (OUT / "cli_latency.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))
    return 0 if all(r["rc"] == 0 for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
