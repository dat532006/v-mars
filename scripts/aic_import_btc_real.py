"""Import the real AIC 2025 prelim question sheets (R1/R2/R3) into eval JSONL.

Provenance, because this matters more than the code: the three ``.txt`` files
under ``docs/Competition/btc_queries_2025/`` are the questions BTC actually
issued in the 2025 prelim rounds, copied byte-for-byte from the source the team
obtained. They are **not** to be confused with ``data/eval/queries_btc_kis.jsonl``
(q101-q200), which commit ``38f6414`` describes in its own body as "derived
BTC-style" — i.e. written by us, guessing at BTC's phrasing.

What this script does *not* do is as important as what it does:

* it never rewrites a query. ``raw`` is the verbatim body BTC wrote, typos and
  all (R1-18 and R2-22 both label two different events ``E2``; R2-3 and R2-4 are
  the same paragraph issued twice; R2 spells it "Hảy cho biết"). Those are
  recorded in ``notes``, never silently repaired;
* it never invents a type. The classifier matches an explicit textual marker and
  writes the matched span into ``type_evidence`` so a reviewer can re-check every
  single row without rerunning anything;
* it never coerces the totals. The plan predicted 75 KIS / 6 Q&A / 7 TRAKE; what
  the text actually supports is printed and written as-is, and a mismatch is
  reported rather than smoothed over.

Usage::

    py scripts/aic_import_btc_real.py -o data/eval/queries_btc_real_2025.jsonl
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

DEFAULT_SOURCE_DIR = Path("docs/Competition/btc_queries_2025")
DEFAULT_OUT = Path("data/eval/queries_btc_real_2025.jsonl")

#: Question counts stated in the plan and confirmed by eye on the source sheets.
#: A parser that silently drops or splits a question is the single failure mode
#: that would poison everything downstream, so it is a hard gate, not a print.
EXPECTED_PER_ROUND = {"R1": 23, "R2": 30, "R3": 35}

#: A question head is a number then ``/``. R2 annotates *before* the slash
#: (``25 <Top 1 -> Top 1> /``) and R3 *after* it (``1/ <found>``); both
#: annotations are the team's own review marks on the sheet, kept in ``marker``.
QUESTION_HEAD = re.compile(
    r"(?m)^[ \t]*(?P<num>\d{1,3})[ \t]*(?P<pre><[^>\n]*>)?[ \t]*/[ \t]*(?P<post><[^>\n]*>)?[ \t]*"
)

#: TRAKE moment label, e.g. ``E1:``. BTC's own numbering is not always distinct
#: (see R1-18), so the label text is preserved and never used as an index.
# BTC has shipped both ``E1: text`` and ``E1 text``. The line anchor plus the
# mandatory whitespace/colon after the numeric label keeps this from matching
# words that merely begin with E1 inside prose.
EVENT_HEAD = re.compile(r"(?m)^[ \t]*(?P<label>E\d+)(?:[ \t]*:[ \t]*|[ \t]+)")

#: A whole interrogative word close to a question mark. The proximity bound is
#: what keeps R3-30 out: that KIS paragraph uses bare ``?`` as a placeholder for
#: "ingredient not shown" inside a layer sequence, with no question word near it.
#: The word boundaries matter as much -- without them "ai" matches inside "Hai"
#: and the recorded evidence span points a reviewer at the wrong words.
INTERROGATIVE = re.compile(r"(?is)\b(gì|mấy|nào|bao nhiêu|ai)\b[^.?!\n]{0,40}\?")

#: BTC also asks without a question mark: R2-3/R2-4 end the ask in brackets, and
#: R3-32 phrases it as an order to count. Both still require a typed answer, so
#: both are Q&A under the official three-type split.
ASK_PREFIXES = (
    ("hay_cho_biet", re.compile(r"(?i)h[ãả]y cho biết")),
    ("dem_so_luong", re.compile(r"(?i)đếm số lượng")),
)


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _collapse(text: str) -> str:
    """One-line form of a body: whitespace runs become single spaces.

    This is the *only* normalisation applied, and ``raw`` keeps the original
    line structure next to it, so nothing about provenance is lost.
    """
    return re.sub(r"\s+", " ", text).strip()


def split_questions(text: str, round_name: str) -> list[dict]:
    """Split one sheet into questions, keeping BTC's own numbering."""
    heads = list(QUESTION_HEAD.finditer(text))
    if not heads:
        raise SystemExit(f"[import] {round_name}: no question head matched")

    out: list[dict] = []
    for ix, head in enumerate(heads):
        end = heads[ix + 1].start() if ix + 1 < len(heads) else len(text)
        body = text[head.end() : end].strip()
        marker = head.group("pre") or head.group("post") or ""
        out.append(
            {
                "num": int(head.group("num")),
                "marker": marker,
                "raw": body,
                "line": text.count("\n", 0, head.start()) + 1,
            }
        )

    nums = [q["num"] for q in out]
    if nums != sorted(set(nums)):
        raise SystemExit(
            f"[import] {round_name}: question numbers are not strictly increasing "
            f"-- the splitter matched something inside a body: {nums}"
        )
    empty = [q["num"] for q in out if not q["raw"]]
    if empty:
        raise SystemExit(f"[import] {round_name}: empty body for question(s) {empty}")
    return out


def parse_events(body: str) -> tuple[str, list[str], list[str]]:
    """``(context, events, labels)`` for a TRAKE body; context may be empty."""
    heads = list(EVENT_HEAD.finditer(body))
    context = _collapse(body[: heads[0].start()]) if heads else ""
    events: list[str] = []
    labels: list[str] = []
    for ix, head in enumerate(heads):
        end = heads[ix + 1].start() if ix + 1 < len(heads) else len(body)
        events.append(_collapse(body[head.end() : end]))
        labels.append(head.group("label"))
    return context, events, labels


def classify(body: str) -> tuple[str, str]:
    """``(type, evidence)`` -- evidence is the literal span that decided it."""
    events = list(EVENT_HEAD.finditer(body))
    if len(events) >= 2:
        return "trake", "event labels " + ",".join(m.group("label") for m in events)

    question = INTERROGATIVE.search(body)
    if question:
        return "qa", question.group(0).strip()
    for name, pattern in ASK_PREFIXES:
        hit = pattern.search(body)
        if hit:
            tail = body[hit.start() : hit.start() + 90].replace("\n", " ")
            return "qa", f"{name}: {tail.strip()}"
    return "kis", ""


def build_rows(source_dir: Path) -> list[dict]:
    rows: list[dict] = []
    for round_name in ("R1", "R2", "R3"):
        path = source_dir / f"{round_name}.txt"
        if not path.exists():
            raise SystemExit(f"[import] missing source sheet {path}")
        text = path.read_text(encoding="utf-8")
        digest = sha256_of(path)
        questions = split_questions(text, round_name)
        if len(questions) != EXPECTED_PER_ROUND[round_name]:
            raise SystemExit(
                f"[import] {round_name}: parsed {len(questions)} questions, "
                f"expected {EXPECTED_PER_ROUND[round_name]}"
            )
        for q in questions:
            qtype, evidence = classify(q["raw"])
            row = {
                "id": f"{round_name.lower()}q{q['num']:02d}",
                "round": round_name,
                "num": q["num"],
                "type": qtype,
                "query_vi": _collapse(q["raw"]),
                "raw": q["raw"],
                "type_evidence": evidence,
                "source": f"{path.as_posix()}#L{q['line']}",
                "source_sha256": digest,
                "provenance": "btc_real_2025",
            }
            if q["marker"]:
                row["sheet_marker"] = q["marker"]
            if qtype == "trake":
                context, events, labels = parse_events(q["raw"])
                row["context_vi"] = context
                row["events_vi"] = events
                row["event_labels"] = labels
                if len(set(labels)) != len(labels):
                    row["notes"] = [
                        f"BTC labelled two moments the same ({','.join(labels)}); "
                        "kept verbatim, order is the order on the sheet"
                    ]
            rows.append(row)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="BTC 2025 prelim sheets -> eval JSONL")
    parser.add_argument("--source-dir", default=str(DEFAULT_SOURCE_DIR))
    parser.add_argument("-o", "--output", default=str(DEFAULT_OUT))
    args = parser.parse_args()

    rows = build_rows(Path(args.source_dir))

    by_text: dict[str, list[str]] = {}
    for row in rows:
        by_text.setdefault(row["query_vi"], []).append(row["id"])
    for ids in by_text.values():
        if len(ids) > 1:
            for row in rows:
                if row["id"] in ids:
                    note = f"identical text issued as {', '.join(ids)} on the sheet"
                    row.setdefault("notes", []).append(note)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    counts: dict[str, int] = {}
    for row in rows:
        counts[row["type"]] = counts.get(row["type"], 0) + 1
    print(f"[import] wrote {out_path} ({len(rows)} questions)")
    print("[import] by type: " + ", ".join(f"{t}={n}" for t, n in sorted(counts.items())))

    print("[import] non-KIS audit (every row a reviewer must re-check by hand):")
    for row in rows:
        if row["type"] == "kis":
            continue
        print(f"  {row['id']:>6}  {row['type']:<5}  {row['type_evidence'][:96]}")

    lengths = sorted(len(row["query_vi"].split()) for row in rows)
    mid = len(lengths) // 2
    median = lengths[mid] if len(lengths) % 2 else (lengths[mid - 1] + lengths[mid]) / 2
    over55 = sum(1 for n in lengths if n > 55)
    print(
        f"[import] length in Vietnamese words: min={lengths[0]}, median={median}, "
        f"max={lengths[-1]}, >55 words: {over55}/{len(lengths)}"
    )

    expected = {"kis": 75, "qa": 6, "trake": 7}
    if counts != expected:
        print(
            "[import] NOTE: the plan predicted "
            + ", ".join(f"{t}={n}" for t, n in sorted(expected.items()))
            + " -- the sheets support the counts above instead. Not coerced; see the audit list.",
            file=sys.stderr,
        )


if __name__ == "__main__":
    main()
