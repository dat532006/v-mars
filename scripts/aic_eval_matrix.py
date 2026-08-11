"""Score many runs across the canonical GT *and* every anti-bias GT variant.

The reporting rule this enforces (PR #57 §8, restated in Plan32GB §4): a change
is only accepted unconditionally when it also wins at the **narrow window**
(`w0.4`) variants. A gain that appears only on the canonical keyframe-centred GT
is a bet on BTC's unpublished `[s, e]` width (Q-01), not a system improvement.
Reporting one number per experiment hides exactly that distinction, so this tool
reports the whole row or nothing.

It also emits mean R@1/5/20/50/100, which ``aic_eval.py`` only prints per query.
R@100 is the metric that matters for a human-in-the-loop workflow — it is the
ceiling on what an operator can possibly find in the list.

    py scripts/aic_eval_matrix.py --out runs/t3/matrix.json \\
        baseline=runs/_f_mean.csv nllb4=runs/t3/fused_4arm.csv
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

from backend.aic.groundtruth import GroundTruthStore  # noqa: E402
from backend.aic.scoring import (  # noqa: E402
    RANK_THRESHOLDS,
    KISAnswer,
    KISGroundTruth,
    QAAnswer,
    QAGroundTruth,
    TrakeAnswer,
    TrakeGroundTruth,
    exact_answer_matches,
    rscore_kis,
    rscore_qa,
    rscore_trake,
    score_query,
)
from backend.aic.submission import load_answers_aic_ranked_csv  # noqa: E402

#: Canonical first, then the six anti-bias variants. Narrow-window columns are
#: the ones an accept/reject decision hinges on.
DEFAULT_GTS: list[tuple[str, str]] = [
    ("canonical", "data/eval/aic_ground_truth_btc.jsonl"),
    ("kf w2.0", "data/eval/variants/gt_keyframe_w2.0.jsonl"),
    ("kf w0.4", "data/eval/variants/gt_keyframe_w0.4.jsonl"),
    ("mid w2.0", "data/eval/variants/gt_midpoint_w2.0.jsonl"),
    ("mid w0.4", "data/eval/variants/gt_midpoint_w0.4.jsonl"),
    ("rnd w2.0", "data/eval/variants/gt_random_w2.0.jsonl"),
    ("rnd w0.4", "data/eval/variants/gt_random_w0.4.jsonl"),
]

#: The columns that decide ACCEPT vs CONDITIONAL.
NARROW_COLUMNS = ("kf w0.4", "mid w0.4", "rnd w0.4")


def _rscore(row: dict[str, str], entry) -> float:
    gt = entry.gt
    if isinstance(gt, KISGroundTruth):
        return rscore_kis(KISAnswer(row["video_id"], int(row["frame_id"])), gt)
    if isinstance(gt, QAGroundTruth):
        return rscore_qa(
            QAAnswer(row["video_id"], int(row["frame_id"]), row.get("answer_text", "")),
            gt,
            answer_matcher=exact_answer_matches,
        )
    if isinstance(gt, TrakeGroundTruth):
        return rscore_trake(
            TrakeAnswer(row["video_id"], tuple(int(x) for x in row["frame_id"].split(","))), gt
        )
    raise TypeError(f"unsupported ground truth type: {type(gt)!r}")


def score_run(csv_path: str, gt_path: str) -> dict:
    """Mean Final plus mean R@k over the **full** GT denominator."""
    store = GroundTruthStore.load(gt_path)
    grouped = load_answers_aic_ranked_csv(csv_path)
    unknown = [q for q in grouped if q not in store]
    if unknown:
        raise SystemExit(
            f"{csv_path}: {len(unknown)} query id(s) absent from {gt_path}: {unknown[:5]}"
        )

    results = []
    covered = 0
    for query_id, entry in store.items():
        rows = grouped.get(query_id, [])
        covered += bool(rows)
        results.append(score_query(query_id, entry.query_type, [_rscore(r, entry) for r in rows]))

    total = len(results) or 1
    return {
        "final": round(sum(r.final for r in results) / total, 4),
        "coverage": f"{covered}/{len(results)}",
        "r_at": {
            f"R@{k}": round(sum(r.r_at_k[k] for r in results) / total, 4) for k in RANK_THRESHOLDS
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("runs", nargs="+", help="name=path/to/run.csv")
    parser.add_argument("--out", help="write the full matrix JSON here")
    parser.add_argument(
        "--baseline",
        default="",
        help="name of the run to show deltas against (default: the first one)",
    )
    parser.add_argument("--markdown", action="store_true", help="also print a markdown table")
    parser.add_argument(
        "--allow-missing-gt",
        action="store_true",
        help="report on whatever GT variants exist instead of refusing. The accept "
        "rule needs the narrow-window columns, so a matrix without them cannot "
        "support an ACCEPT — use this only to look at a partial picture knowingly",
    )
    args = parser.parse_args()

    pairs: list[tuple[str, str]] = []
    for spec in args.runs:
        if "=" not in spec:
            parser.error(f"expected name=path, got {spec!r}")
        # rsplit, not split: run labels legitimately contain '=' ("3arm k=3").
        name, path = spec.rsplit("=", 1)
        if not Path(path).exists():
            parser.error(f"{name}: no such run {path}")
        pairs.append((name, path))

    gts = [(label, path) for label, path in DEFAULT_GTS if Path(path).exists()]
    missing_gt = [label for label, path in DEFAULT_GTS if not Path(path).exists()]
    missing_narrow = [label for label in missing_gt if label in NARROW_COLUMNS]
    if missing_narrow and not args.allow_missing_gt:
        # "Reports the whole row or nothing" is this tool's stated rule, and the
        # narrow-window columns are the ones an ACCEPT hinges on. Printing a
        # warning and continuing produced a matrix that *looks* complete and
        # supports a decision the missing columns might have reversed (R3-06).
        print(
            f"[matrix] ERROR: missing narrow-window GT variant(s): {', '.join(missing_narrow)}.\n"
            f"[matrix] Those columns decide ACCEPT vs CONDITIONAL, so a matrix without them "
            f"cannot support a verdict. Generate them, or pass --allow-missing-gt to look "
            f"anyway."
        )
        return 2
    if missing_gt:
        print(f"[matrix] WARNING: missing GT variant(s), skipped: {', '.join(missing_gt)}")
    if not gts:
        print("[matrix] ERROR: no ground-truth file exists; nothing to score against")
        return 2

    matrix: dict[str, dict] = {}
    for name, path in pairs:
        matrix[name] = {"path": path, "by_gt": {}}
        for label, gt_path in gts:
            matrix[name]["by_gt"][label] = score_run(path, gt_path)

    baseline = args.baseline or pairs[0][0]
    labels = [label for label, _ in gts]

    header = f"{'run':<26}" + "".join(f"{label:>11}" for label in labels)
    print(header)
    print("-" * len(header))
    for name, _ in pairs:
        line = f"{name:<26}"
        for label in labels:
            line += f"{matrix[name]['by_gt'][label]['final']:>11.4f}"
        print(line)

    print()
    print(f"{'delta vs ' + baseline:<26}" + "".join(f"{label:>11}" for label in labels))
    print("-" * len(header))
    for name, _ in pairs:
        if name == baseline:
            continue
        line = f"{name:<26}"
        for label in labels:
            delta = (
                matrix[name]["by_gt"][label]["final"] - matrix[baseline]["by_gt"][label]["final"]
            )
            line += f"{delta:>+11.4f}"
        narrow = [
            matrix[name]["by_gt"][c]["final"] - matrix[baseline]["by_gt"][c]["final"]
            for c in NARROW_COLUMNS
            if c in matrix[name]["by_gt"]
        ]
        wide_gain = (
            matrix[name]["by_gt"]["canonical"]["final"]
            > matrix[baseline]["by_gt"]["canonical"]["final"]
        )
        if narrow and min(narrow) < -0.0001:
            verdict = "REJECT (narrow regression)"
        elif narrow and max(narrow) > 0.0001:
            verdict = "ACCEPT (wins narrow)"
        elif wide_gain:
            verdict = "CONDITIONAL (wide only, Q-01 bet)"
        else:
            verdict = "REJECT (no gain)"
        matrix[name]["verdict"] = verdict
        print(f"{line}   {verdict}")

    print()
    print(f"{'mean R@k (canonical)':<26}" + "".join(f"{'R@' + str(k):>9}" for k in RANK_THRESHOLDS))
    print("-" * len(header))
    for name, _ in pairs:
        r = matrix[name]["by_gt"]["canonical"]["r_at"]
        print(f"{name:<26}" + "".join(f"{r['R@' + str(k)]:>9.3f}" for k in RANK_THRESHOLDS))

    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(
            json.dumps({"baseline": baseline, "runs": matrix}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"\n[matrix] wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
