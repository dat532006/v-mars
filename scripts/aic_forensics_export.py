"""Forensic query export that stops lying about how long the queries were (T0.4).

The round-1 forensic CSV caps ``source_text_summary`` and ``search_text_vi`` at
150 characters and ``search_text_en`` at 200. 24 of 25 questions are longer than
150, so every row looked truncated -- and a whole analysis document then built
two competing hypotheses on that appearance and put a fabricated P0 at the top
of the schedule. The cap was only ever in the exporter; production carried the
full string (Dot1fix section 10.3).

This rebuilds the same view with the text at full length and, more usefully,
with the four columns that answer the question the cap made unanswerable:

    vi_chars_total      length of the Vietnamese query BTC shipped
    vi_tokens           what the text tower actually counts
    truncated_by_tower  vi_tokens > the tower's content budget
    en_chars_export     length of the English column *in the source export*
    en_capped           whether that English value sits exactly on the 200 cap

``truncated_by_tower`` is the column that matters: it separates "long" from
"cut", and those are different problems with different fixes. A 495-character
query that fits the tower is fine; a 150-character one that does not is not.

Usage:
    py scripts/aic_forensics_export.py --forensics <round1 csv>
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.aic.console import ensure_utf8_console  # noqa: E402

DEFAULT_BENCHMARK = ROOT / "data" / "eval" / "benchmark_r1.jsonl"
DEFAULT_OUT = ROOT / "runs" / "forensics" / "round1_query_forensics_full.csv"

#: The cap the source export applied to its English column.
EN_CAP = 200

#: Gate from PlanSauDot1 T0.4, as (question number, column, expected value).
GATES = [
    (1, "vi_chars_total", 173),
    (1, "truncated_by_tower", False),
    (23, "vi_tokens", 146),
    (23, "truncated_by_tower", True),
]

#: Columns carried through from the source export, in order. Everything here is
#: review state, not text -- the text columns are replaced by the full ones.
CARRIED = [
    "query_id",
    "type",
    "arm1_status",
    "arm2_status",
    "arm3_status",
    "elapsed_ms",
    "fused_top1",
    "machine_final",
    "human_final",
    "human_moves",
    "reviewed",
    "submission1_value",
    "submission2_value",
    "changed_between_subs",
    "correctness",
    "not_found",
    "problem_class",
    "evidence",
    "confidence",
    "next_action",
]

ADDED = [
    "vi_chars_total",
    "vi_tokens",
    "tower_budget",
    "truncated_by_tower",
    "en_chars_export",
    "en_capped",
    "duplicate_group",
    "duplicate_of",
    "capability",
    "query_vi_full",
]


def load_benchmark(path: Path) -> dict[str, dict]:
    rows = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            rows[row["query_id"]] = row
    return rows


def main() -> int:
    ensure_utf8_console()

    ap = argparse.ArgumentParser(description="Rebuild the round-1 forensic CSV without the cap.")
    ap.add_argument("--forensics", required=True, help="the capped round-1 forensics CSV")
    ap.add_argument("--benchmark", default=str(DEFAULT_BENCHMARK))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args()

    bench = load_benchmark(Path(args.benchmark))
    if not bench:
        raise SystemExit(f"ERROR: no rows in {args.benchmark}")

    with Path(args.forensics).open("r", encoding="utf-8-sig", newline="") as handle:
        source = list(csv.DictReader(handle))

    missing = [r["query_id"] for r in source if r["query_id"] not in bench]
    if missing:
        raise SystemExit(f"ERROR: not in the benchmark: {missing}")

    out_rows = []
    for row in source:
        entry = bench[row["query_id"]]
        tokens = entry.get("tokens") or {}
        en_export = row.get("search_text_en", "") or ""

        merged = {key: row.get(key, "") for key in CARRIED}
        merged.update(
            {
                "vi_chars_total": entry["chars"],
                "vi_tokens": tokens.get("count"),
                "tower_budget": tokens.get("budget"),
                "truncated_by_tower": tokens.get("over"),
                "en_chars_export": len(en_export),
                # The full English is not on this machine -- the competition ran
                # on another box and the export is all that came back. Saying
                # "capped" is what can be honestly claimed; saying en_chars_total
                # would repeat the original mistake in the other direction.
                "en_capped": len(en_export) >= EN_CAP,
                "duplicate_group": entry["duplicate_group"],
                "duplicate_of": ",".join(entry["duplicate_of"]),
                "capability": ",".join(entry["capability"]),
                "query_vi_full": entry["query_vi"],
            }
        )
        out_rows.append(merged)

    out_rows.sort(key=lambda r: bench[r["query_id"]]["n"])

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CARRIED + ADDED)
        writer.writeheader()
        writer.writerows(out_rows)

    by_n = {bench[r["query_id"]]["n"]: r for r in out_rows}
    capped_before = sum(1 for r in source if len(r.get("search_text_vi", "")) == 150)
    over = [n for n, r in by_n.items() if r["truncated_by_tower"]]

    print(f"wrote {out_path}  ({len(out_rows)} rows, {len(CARRIED) + len(ADDED)} columns)")
    print(f"  rows capped at 150 in the source export : {capped_before}/{len(source)}")
    print(f"  actually truncated by the tower         : {len(over)}/{len(source)}  q{over}")
    print()
    print(f"  {'q':>3} {'chars':>6} {'tokens':>7} {'cut':>6}   capability")
    for n in sorted(by_n):
        r = by_n[n]
        print(
            f"  {n:>3} {r['vi_chars_total']:>6} {str(r['vi_tokens']):>7} "
            f"{str(r['truncated_by_tower']):>6}   {r['capability']}"
        )

    problems = []
    for n, column, expected in GATES:
        actual = by_n.get(n, {}).get(column)
        if actual != expected:
            problems.append(f"q{n}.{column} = {actual!r}, expected {expected!r}")

    print()
    if problems:
        print("GATE RED: " + "; ".join(problems))
        return 1
    print("GATE GREEN: q1 173 chars/not cut, q23 146 tokens/cut")
    return 0


if __name__ == "__main__":
    sys.exit(main())
