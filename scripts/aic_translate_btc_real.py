"""VI->EN the real BTC 2025 query set through the production NMT path.

BTC issues the prelim questions in Vietnamese only, so every English string the
system ever sees at contest time is machine output. Measuring on hand-written
English is the optimistic bias called out in the plan (§1.4): our own English is
better than ``vinai-translate-vi2en-v2``'s, and the two arms that search on the
English vector would score higher here than they ever can in the round.

So this script writes no English of its own. It explodes the set into one line
per translatable string, shells out to :mod:`scripts.aic_translate_queries` --
the same entry point that produced ``queries_btc_vi2en_vinai.jsonl`` -- and
re-assembles the result. TRAKE events are translated **individually**, because
that is how ``aic_trake.py`` consumes them: one vector per moment, never one
vector for the whole paragraph.

Usage::

    py scripts/aic_translate_btc_real.py \\
        data/eval/queries_btc_real_2025.jsonl \\
        -o data/eval/queries_btc_real_2025_vi2en_vinai.jsonl
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TRANSLATE_CLI = REPO_ROOT / "scripts" / "aic_translate_queries.py"
MODEL_IDS = {"vinai": "vinai/vinai-translate-vi2en-v2", "nllb": "facebook/nllb-200-distilled-600M"}


def read_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def explode(rows: list[dict]) -> list[dict]:
    """One NMT job per string: the query itself, plus each TRAKE moment."""
    jobs: list[dict] = []
    for row in rows:
        jobs.append({"id": row["id"], "query_vi": row["query_vi"], "type": row["type"]})
        if row["type"] != "trake":
            continue
        if row.get("context_vi"):
            jobs.append(
                {"id": f"{row['id']}#ctx", "query_vi": row["context_vi"], "type": "trake_context"}
            )
        for ix, event in enumerate(row.get("events_vi") or [], start=1):
            jobs.append({"id": f"{row['id']}#e{ix}", "query_vi": event, "type": "trake_event"})
    return jobs


def run_translation(jobs: list[dict], model: str, beams: int, device: str) -> dict[str, str]:
    with tempfile.TemporaryDirectory(prefix="btc_real_nmt_") as tmp:
        src = Path(tmp) / "input.jsonl"
        dst = Path(tmp) / "output.jsonl"
        with open(src, "w", encoding="utf-8") as handle:
            for job in jobs:
                handle.write(json.dumps(job, ensure_ascii=False) + "\n")
        cmd = [
            sys.executable,
            str(TRANSLATE_CLI),
            str(src),
            "-o",
            str(dst),
            "--model",
            model,
            "--beams",
            str(beams),
            "--device",
            device,
        ]
        print("[btc_real_nmt] " + " ".join(cmd), flush=True)
        subprocess.run(cmd, check=True, cwd=REPO_ROOT)
        return {row["id"]: row["query_en"] for row in read_jsonl(dst)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Machine-translate the real BTC 2025 query set")
    parser.add_argument("queries_file", help="output of scripts/aic_import_btc_real.py")
    parser.add_argument("-o", "--output", required=True)
    parser.add_argument("--model", choices=sorted(MODEL_IDS), default="vinai")
    parser.add_argument("--beams", type=int, default=5)
    parser.add_argument("--device", default="auto")
    args = parser.parse_args()

    rows = read_jsonl(Path(args.queries_file))
    jobs = explode(rows)
    print(f"[btc_real_nmt] {len(rows)} queries -> {len(jobs)} strings to translate", flush=True)
    english = run_translation(jobs, args.model, args.beams, args.device)

    missing = [job["id"] for job in jobs if not (english.get(job["id"]) or "").strip()]
    if missing:
        raise SystemExit(f"[btc_real_nmt] {len(missing)} string(s) came back empty: {missing[:5]}")

    provenance = {
        "query_source": "btc_real_2025",
        "language_of_record": "vi",
        "english": "machine translation, never hand-written",
        "model": MODEL_IDS[args.model],
        "beams": args.beams,
        "script": "scripts/aic_translate_queries.py",
    }

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as handle:
        for row in rows:
            out = {
                "id": row["id"],
                "type": row["type"],
                "query_vi": row["query_vi"],
                "query_en": english[row["id"]],
            }
            if row["type"] == "trake":
                if row.get("context_vi"):
                    out["context_vi"] = row["context_vi"]
                    out["context_en"] = english[f"{row['id']}#ctx"]
                out["events_vi"] = row["events_vi"]
                out["events_en"] = [
                    english[f"{row['id']}#e{ix}"] for ix in range(1, len(row["events_vi"]) + 1)
                ]
            out["provenance"] = provenance
            handle.write(json.dumps(out, ensure_ascii=False) + "\n")

    trake = [r for r in rows if r["type"] == "trake"]
    events = sum(len(r["events_vi"]) for r in trake)
    print(
        f"[btc_real_nmt] wrote {out_path}: {len(rows)} queries, "
        f"{len(trake)} TRAKE with {events} individually translated moments"
    )


if __name__ == "__main__":
    main()
