"""Build the round-1 benchmark set from BTC's own question package (T2.1).

One line per question, read from the shipped ``query-p1-<n>-<type>.txt`` files
rather than from any export of them: the forensic CSV caps ``search_text_vi`` at
150 characters, and 20 of the 25 questions are longer than that -- building a
benchmark on the capped text would measure retrieval against an input the
competition never used.

Duplicate detection is by SHA256 of the normalized text, not by eyeballing:
round 1 shipped ``query-p1-8-kis`` and ``query-p1-14-kis`` as byte-identical
406-character twins, the operator reviewed both as separate work, and the two
passes produced different answers. Anything that measures per-question accuracy
has to know they are one question.

Usage:
    py scripts/aic_make_benchmark.py --package-dir <dir with query-p1-*.txt>
    py scripts/aic_make_benchmark.py --package-dir <dir> --forensics <csv>
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.aic.console import ensure_utf8_console  # noqa: E402

DEFAULT_OUT = ROOT / "data" / "eval" / "benchmark_r1.jsonl"

QUERY_FILE_RE = re.compile(r"^query-p1-(\d+)-(kis|qa|trake)$", re.IGNORECASE)

#: The one duplicate pair round 1 actually shipped. Asserted, not discovered:
#: a run that finds a *different* duplicate structure is a run against a
#: different question package, and should stop rather than quietly relabel.
EXPECTED_DUPLICATE = {"query-p1-8-kis", "query-p1-14-kis"}
EXPECTED_QUERIES = 25

#: Capability tags. Each is a claim that can be checked against the text, so a
#: reader can disagree with a tag by reading the question -- unlike a taxonomy
#: assigned by feel. ``text_on_screen`` is deliberately the same trigger the OCR
#: channel is specified to use (PlanSauDot1 section 7.4), so the benchmark and
#: the channel cannot drift apart in their idea of which questions need OCR.
CAPABILITY_PATTERNS = {
    # PlanSauDot1 section 7.4 writes this trigger with a bare ``ghi``. Applied
    # mechanically to the real 25 questions that yields 8, not the 7 the plan
    # verified by reading them: the extra one is q13, where ``ghi`` sits inside
    # "dùng máy quay ghi hình" -- to film, not to write. Vietnamese syllable
    # boundaries do not separate the two senses, so word-boundary matching does
    # not fix it either (checked). Requiring ``ghi`` to name something written
    # reproduces the verified set exactly. This matters beyond the tag: the same
    # trigger gates the OCR channel, and firing it on a question with no
    # on-screen text is a chance to lose ground on one of the 18 the channel is
    # supposed to leave alone.
    "text_on_screen": (
        r"tên|chữ|biển|bảng|số|bao nhiêu|hiển thị|địa danh|giá"
        r"|ghi (chữ|dòng|trên biển|trên bảng)"
    ),
    "counting": r"bao nhiêu|mấy|số lượng|đếm|có \d+",
    "multi_scene": r"sau đó|tiếp theo|đầu tiên|cuối cùng|kết thúc|khoảnh khắc|E\d\s*:",
    "person_attribute": r"mặc|áo|quần|mũ|tóc|đeo|cầm",
    "place": r"ở đâu|địa điểm|tỉnh|thành phố|quốc gia|vùng",
}


def normalize(text: str) -> str:
    """NFC + collapsed whitespace, so a trailing newline is not a new question."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text)).strip()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_package(package_dir: Path) -> list[dict]:
    rows = []
    for path in package_dir.glob("query-p1-*.txt"):
        match = QUERY_FILE_RE.match(path.stem)
        if not match:
            continue
        text = normalize(path.read_text(encoding="utf-8-sig"))
        rows.append(
            {
                "query_id": path.stem,
                "n": int(match.group(1)),
                "type": match.group(2).lower(),
                "query_vi": text,
                "chars": len(text),
                "sha256": sha256_text(text),
                "source_file": path.name,
            }
        )
    rows.sort(key=lambda r: r["n"])
    return rows


def group_duplicates(rows: list[dict]) -> None:
    by_hash: dict[str, list[dict]] = {}
    for row in rows:
        by_hash.setdefault(row["sha256"], []).append(row)

    for index, (_, members) in enumerate(
        sorted(by_hash.items(), key=lambda kv: kv[1][0]["n"]), start=1
    ):
        group_id = f"g{index:02d}"
        ids = [m["query_id"] for m in members]
        for member in members:
            member["duplicate_group"] = group_id
            member["duplicate_of"] = [i for i in ids if i != member["query_id"]]


def tag_capabilities(row: dict, over_budget: bool | None) -> list[str]:
    tags = [row["type"]]
    text = row["query_vi"].lower()
    for tag, pattern in CAPABILITY_PATTERNS.items():
        if re.search(pattern, text):
            tags.append(tag)
    if row["duplicate_of"]:
        tags.append("duplicate")
    if over_budget:
        tags.append("long_query")
    return tags


def count_tokens(rows: list[dict], embed_space: str) -> tuple[dict[str, int], int] | None:
    """Exact content-token counts from the real text tower's tokenizer.

    Word counts are not a stand-in here: the whole reason this column exists is
    that ``warn_long_query`` counted words and therefore under-reported which
    questions the 63-token tower was cutting.
    """
    try:
        from backend.aic.encoder import make_text_encoder

        encoder = make_text_encoder(embed_space, device="cpu")
        budget = int(encoder.max_content_tokens)
        return {r["query_id"]: int(encoder.count_tokens(r["query_vi"])) for r in rows}, budget
    except Exception as exc:  # noqa: BLE001 -- reported, not swallowed
        print(f"[warn] token counts unavailable ({type(exc).__name__}: {exc})")
        print("       lines will carry tokens: null; rerun with the tokenizer available")
        return None


def load_forensics(path: Path) -> dict[str, dict]:
    out = {}
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            out[row["query_id"]] = {
                "reviewed": row.get("reviewed", "").strip().lower() == "true",
                "correctness": row.get("correctness", "").strip(),
                "problem_class": row.get("problem_class", "").strip(),
                "confidence": row.get("confidence", "").strip(),
            }
    return out


def main() -> int:
    ensure_utf8_console()

    ap = argparse.ArgumentParser(
        description="Build data/eval/benchmark_r1.jsonl from BTC's package."
    )
    ap.add_argument(
        "--package-dir", required=True, help="directory holding query-p1-<n>-<type>.txt"
    )
    ap.add_argument("--forensics", default=None, help="round-1 forensics CSV (review status)")
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--embed-space", default="siglip2-so400m-patch14-384")
    ap.add_argument("--no-tokens", action="store_true", help="skip tokenizer load")
    args = ap.parse_args()

    package_dir = Path(args.package_dir)
    if not package_dir.is_dir():
        raise SystemExit(f"ERROR: not a directory: {package_dir}")

    rows = read_package(package_dir)
    if not rows:
        raise SystemExit(f"ERROR: no query-p1-*.txt files under {package_dir}")

    group_duplicates(rows)

    tokens = None
    budget = None
    if not args.no_tokens:
        result = count_tokens(rows, args.embed_space)
        if result:
            tokens, budget = result

    forensics = load_forensics(Path(args.forensics)) if args.forensics else {}

    package_sha = sha256_text("".join(r["sha256"] for r in rows))

    for row in rows:
        n_tokens = tokens.get(row["query_id"]) if tokens else None
        over = None if n_tokens is None else n_tokens > budget
        row["tokens"] = (
            None
            if n_tokens is None
            else {
                "embed_space": args.embed_space,
                "count": n_tokens,
                "budget": budget,
                "over": over,
            }
        )
        row["capability"] = tag_capabilities(row, over)
        row["round1"] = forensics.get(row["query_id"])
        row["source"] = {
            "package_dir": str(package_dir),
            "file": row.pop("source_file"),
            "package_sha256": package_sha,
        }

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_suffix(out_path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    tmp.replace(out_path)

    groups = {r["duplicate_group"] for r in rows}
    dup_groups = {
        g: sorted(r["query_id"] for r in rows if r["duplicate_group"] == g)
        for g in groups
        if sum(1 for r in rows if r["duplicate_group"] == g) > 1
    }

    print(f"wrote {out_path}  ({len(rows)} lines)")
    print(f"  groups        : {len(groups)} ({len(dup_groups)} with duplicates)")
    for g, ids in dup_groups.items():
        print(f"  duplicate {g} : {', '.join(ids)}")
    if tokens:
        over_ids = [r["query_id"] for r in rows if r["tokens"] and r["tokens"]["over"]]
        print(f"  over {budget} tokens: {len(over_ids)}/{len(rows)}")
    for tag in ["text_on_screen", "counting", "multi_scene", "qa", "trake"]:
        hits = [r["n"] for r in rows if tag in r["capability"]]
        print(
            f"  {tag:15}: {len(hits):2d}  q{', q'.join(map(str, hits))}"
            if hits
            else f"  {tag:15}:  0"
        )

    problems = []
    if len(rows) != EXPECTED_QUERIES:
        problems.append(f"{len(rows)} questions, expected {EXPECTED_QUERIES}")
    if len(groups) != EXPECTED_QUERIES - 1:
        problems.append(f"{len(groups)} groups, expected {EXPECTED_QUERIES - 1}")
    if len(dup_groups) != 1:
        problems.append(f"{len(dup_groups)} duplicate groups, expected 1")
    elif set(next(iter(dup_groups.values()))) != EXPECTED_DUPLICATE:
        problems.append(
            f"duplicate pair is {next(iter(dup_groups.values()))}, expected {sorted(EXPECTED_DUPLICATE)}"
        )

    print()
    if problems:
        print("GATE RED: " + "; ".join(problems))
        return 1
    print("GATE GREEN: 25 questions, 24 groups, duplicate pair {q8, q14}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
