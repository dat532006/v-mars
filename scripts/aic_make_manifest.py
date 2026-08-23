"""Generate an AIC query manifest from BTC-issued ``query-*.txt`` files."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.query_manifest import (  # noqa: E402
    build_query_manifest,
    parse_n_events_overrides,
    write_query_manifest,
)

DEFAULT_OUTPUT = Path("data/eval/manifest_r1.jsonl")


def main() -> int:
    """CLI entry point; source query files are only read, never modified."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query_dir", help="directory containing BTC query-*.txt files")
    parser.add_argument("-o", "--output", default=str(DEFAULT_OUTPUT))
    parser.add_argument(
        "--resolve-n-events",
        action="append",
        default=[],
        metavar="QUERY_ID=N",
        help="record a human/BTC decision for one TRAKE query; repeatable",
    )
    parser.add_argument(
        "--context-is-event",
        action="append",
        default=[],
        metavar="QUERY_ID",
        help="record that the text before E1 is the first TRAKE event; repeatable",
    )
    args = parser.parse_args()

    source = Path(args.query_dir).resolve()
    output = Path(args.output).resolve()
    try:
        output.relative_to(source)
    except ValueError:
        pass
    else:
        parser.error("output must not be inside the immutable query source directory")

    try:
        overrides = parse_n_events_overrides(args.resolve_n_events)
        if len(set(args.context_is_event)) != len(args.context_is_event):
            raise ValueError("duplicate --context-is-event query_id")
        rows = build_query_manifest(
            source,
            n_events_overrides=overrides,
            context_event_query_ids=set(args.context_is_event),
        )
        write_query_manifest(rows, output)
    except (OSError, ValueError) as exc:
        print(f"[aic_make_manifest] ERROR: {exc}", file=sys.stderr)
        return 2

    counts: dict[str, int] = {}
    unresolved: list[str] = []
    for row in rows:
        query_type = str(row["type"])
        counts[query_type] = counts.get(query_type, 0) + 1
        if row.get("n_events_status") == "unresolved":
            unresolved.append(f"{row['query_id']} (observed E labels: {row['observed_n_events']})")
    count_text = ", ".join(f"{key}={value}" for key, value in sorted(counts.items()))
    print(f"[aic_make_manifest] wrote {output} ({len(rows)} queries: {count_text})")
    print(f"[aic_make_manifest] package_sha256={rows[0]['source_package_sha256']}")
    for item in unresolved:
        print(f"[aic_make_manifest] UNRESOLVED: {item}; official validation must fail")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
