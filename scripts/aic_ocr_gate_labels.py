"""Independent labels for the 7 text-bearing questions, on a sealed protocol.

``scripts/aic_make_silver.py`` keeps its labels in a Python literal
(``LABELS``, lines 55-138). There is no way for a human decision to flow back
into it except by editing code, and no reviewable data diff when someone does.
That is why ``silver_r1.jsonl`` scores only q3, q4 and q12 of the seven, and why
q4's label was grounded on the OCR artifact -- the channel producing the very
evidence it is later asked to be judged by.

This is a separate path, not a change to that one. ``aic_make_silver.py`` is
imported and never modified; ``silver_r1.jsonl`` is never rewritten.

Three files, three owners::

    data/eval/ocr_gate_protocol.json      machine   sealed BEFORE any verdict
    data/eval/ocr_gate_adjudication.jsonl HUMAN     the only hand-edited file
    data/eval/silver_ocr_gate_r1.jsonl    machine   the gate labels

**Independence is enforced, not promised.** The schema rejects ``ocr_expect``,
so ``verify()``'s ``ocr_corroboration`` branch is unreachable; the evidence
allowlist has no OCR entry; a circularity detector rejects a window that equals
what a naive OCR-grounding pass would have produced (q4's exact shape); and the
protocol records the *excluded* artifact's hash, which is what lets a later
reader prove it existed and was not the source.

None of that proves a human did not peek. The residual assurance is procedural:
one named adjudicator, timestamped, on a protocol sealed beforehand. Do not read
it as more than that.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

from backend.aic.official import sha256_file  # noqa: E402
from scripts.aic_eval_common import (  # noqa: E402
    git_state,
    split_by_capability,
)
from scripts.aic_make_silver import fold, verify  # noqa: E402

DEFAULT_BENCHMARK = ROOT / "data" / "eval" / "benchmark_r1.jsonl"
DEFAULT_PROTOCOL = ROOT / "data" / "eval" / "ocr_gate_protocol.json"
DEFAULT_ADJUDICATION = ROOT / "data" / "eval" / "ocr_gate_adjudication.jsonl"
DEFAULT_OUT = ROOT / "data" / "eval" / "silver_ocr_gate_r1.jsonl"
DEFAULT_MAP_DIR = ROOT / "data" / "map-keyframes-aic25-b1" / "map-keyframes"
DEFAULT_KEYFRAME_DIR = ROOT / "data" / "keyframes"
OCR_ARTIFACT = ROOT / "runs" / "ocr" / "ocr_keyframes.jsonl"

VERDICTS = ("GROUNDED", "NOT_IN_CORPUS", "UNRESOLVABLE")
GATE_CONFIDENCE = ("HIGH", "MEDIUM")

#: What a label may cite. ``ocr_jsonl`` is deliberately absent: a label for the
#: OCR gate may not rest on the OCR artifact, however convenient it is.
EVIDENCE_KINDS = ("rank_sheet", "contact_sheet", "keyframe_jpg", "media_info", "map_keyframes")

#: Keys the adjudication schema refuses outright. ``ocr_expect`` is the one that
#: reaches ``verify()``'s ``ocr_corroboration`` branch.
FORBIDDEN_KEYS = ("ocr_expect", "ocr_corroboration")


#: The gate is **exact**: every sealed query must come back GROUNDED. An earlier
#: version took a floor of 5, which let the gate go green while two of the seven
#: were never grounded at all -- a ratio over a denominator nobody agreed to,
#: which is precisely what this file exists to refuse. NOT_IN_CORPUS and
#: UNRESOLVABLE stay honest verdicts and are still reported by name, but they are
#: not passes: a question nobody could ground cannot testify that the OCR channel
#: helped it. Fail-closed -- the gate is green only at 7/7.
def gate_quorum(protocol: dict) -> int:
    """How many GROUNDED labels the gate needs: all of them."""
    return len(protocol["query_ids"])


EXIT_OK, EXIT_GATE_RED, EXIT_BLOCKED = 0, 1, 2


def rel(path: Path | str) -> str:
    """Repo-relative POSIX path, so a seal reads the same on any machine."""
    resolved = Path(path).resolve()
    try:
        return resolved.relative_to(ROOT).as_posix()
    except ValueError:
        return resolved.as_posix()


def load_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    """LF, utf-8, no BOM -- the protocol seals hashes of these bytes."""
    path.parent.mkdir(parents=True, exist_ok=True)
    body = "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n"
    path.write_text(body, encoding="utf-8", newline="\n")


# --------------------------------------------------------------------------- #
# plan
# --------------------------------------------------------------------------- #
def cmd_plan(args: argparse.Namespace) -> int:
    bench = load_jsonl(Path(args.benchmark))
    text_ids, _ = split_by_capability(bench)
    by_id = {row["query_id"]: row for row in bench}
    out_dir = Path(args.out)
    sheets_dir = out_dir / "sheets"
    sheets_dir.mkdir(parents=True, exist_ok=True)

    sheets: dict[str, dict] = {}
    for qid in text_ids:
        jpg = sheets_dir / f"{qid}_rank.jpg"
        index = sheets_dir / f"{qid}_rank.json"
        cmd = [
            sys.executable,
            str(ROOT / "scripts" / "aic_rank_sheet.py"),
            str(args.ranked),
            "--query",
            qid,
            "--top",
            str(args.top),
            "-o",
            str(jpg),
            "--json-out",
            str(index),
        ]
        proc = subprocess.run(
            cmd, capture_output=True, text=True, encoding="utf-8", errors="replace"
        )
        if proc.returncode != 0 or not index.exists():
            print(f"BLOCKED: rank sheet failed for {qid}: {proc.stderr.strip()[:200]}")
            return EXIT_BLOCKED
        sheets[qid] = {
            "jpg": rel(jpg),
            "jpg_sha256": sha256_file(jpg),
            "index": rel(index),
            "index_sha256": sha256_file(index),
            "argv": cmd[1:],
        }
        print(f"  {qid}: {jpg.name}")

    commit, dirty = git_state()
    protocol = {
        "schema_version": 1,
        "sealed_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "seed": args.seed,
        "git_commit": commit,
        "git_dirty": dirty,
        # Derived from the capability tag, never a literal, so the gate cannot
        # drift from the trigger the channel itself is specified to use.
        "query_ids": text_ids,
        "query_source": "benchmark_r1.jsonl capability contains text_on_screen",
        "benchmark_path": rel(args.benchmark),
        "benchmark_sha256": sha256_file(Path(args.benchmark)),
        "ranked_path": rel(args.ranked),
        "ranked_sha256": sha256_file(Path(args.ranked)),
        "sheets": sheets,
        "evidence_kinds": list(EVIDENCE_KINDS),
        # Recording the hash of what must NOT ground these labels is what lets a
        # later reader prove the artifact existed and was not the source.
        "excluded_inputs": [
            {
                "path": rel(OCR_ARTIFACT),
                "sha256": sha256_file(OCR_ARTIFACT) if OCR_ARTIFACT.exists() else None,
                "reason": "the OCR artifact may not ground the OCR gate (LB-04, LB-P101)",
            }
        ],
        "notes": [
            "q4 must be re-grounded WITHOUT LONDON ZOO / ZSL: its silver_r1 label came "
            "from the OCR artifact (aic_make_silver.py:117-135).",
            "q3 must be re-adjudicated: silver_r1 records "
            "'window: FAIL: no mapped keyframe inside 866.9-868.6s' and still ships as LOW.",
        ],
    }
    protocol_path = Path(args.protocol)
    protocol_path.parent.mkdir(parents=True, exist_ok=True)
    protocol_path.write_text(
        json.dumps(protocol, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"wrote {protocol_path}")

    template_path = Path(args.template)
    if template_path.exists() and not args.overwrite:
        print(f"kept existing {template_path} (pass --overwrite to reset it)")
    else:
        write_jsonl(
            template_path,
            [
                {
                    "n": by_id[qid]["n"],
                    "query_id": qid,
                    "verdict": None,
                    "expected_video": None,
                    "preferred_kf": None,
                    "window_kf": None,
                    "confidence": None,
                    "answer_text": "",
                    "evidence": [],
                    "adjudicator": "",
                    "adjudicated_utc": "",
                    "protocol_seed": args.seed,
                    "note": "",
                }
                for qid in protocol["query_ids"]
            ],
        )
        print(f"wrote {template_path}  ({len(text_ids)} rows to adjudicate)")

    print()
    print(f"Sheets are in {sheets_dir}. Fill in {template_path.name}, then run `check`.")
    print("Do NOT open runs/ocr/* while adjudicating -- that is the artifact under test.")
    return EXIT_OK


# --------------------------------------------------------------------------- #
# check
# --------------------------------------------------------------------------- #
#: Folded Vietnamese function words. The >=4-char filter below already drops most
#: of them; these are the ones long enough to survive it and common enough to
#: match nearly any OCR line, which would make the detector fire everywhere.
STOPWORDS_VI = frozenset(
    """
    nhung duoc trong nguoi canh hinh dang cua mau phia tren duoi sau truoc voi
    cac nhieu khac cung lai den vao boi khi luc doan clip video phim quay thay
    mota ghilai nham theo cai nay kia the tuong nhin xuat hien san khong phai
    lam cho tai day mot hai chiec nhan cont thanh cuoi dang gom tren duong
    """.split()
)

#: How many distinct content tokens an OCR line must carry before a lazy pass
#: would have called it a hit. One token is noise; two is a coincidence worth
#: rejecting a label over.
NAIVE_MIN_TOKENS = 2


def _content_tokens(text: str) -> list[str]:
    """Folded content tokens of a query -- what a lazy OCR grep would key on.

    ``fold`` squashes a whole string to bare alphanumerics *including* the
    spaces, which is what makes it right for substring matching and wrong for
    tokenising. So split the raw text into words first, then fold each word.
    """
    import re

    return sorted(
        {
            folded
            for word in re.split(r"\s+", text or "")
            if (folded := fold(word)) and len(folded) >= 4 and folded not in STOPWORDS_VI
        }
    )


def _naive_ocr_window(qid: str, bench_row: dict, adj_row: dict) -> tuple[list[int] | None, str]:
    """The window a lazy OCR-grounding pass would have produced, and how it got it.

    Not a labelling aid -- it exists only to be compared against and rejected.
    Reuses ``fold`` from ``aic_make_silver`` so the matching is the same one the
    original q4 grounding used.

    Returns ``(window, basis)``. ``basis`` is one of ``quoted`` (the query names a
    literal string), ``tokens`` (content-word overlap), ``no_artifact`` (nothing
    to be circular against), ``no_hits`` (a signal was formed and the artifact
    answered nothing, so a lazy pass had nothing to copy), or ``no_query_signal``
    (no signal could be formed at all -- the check did not run).

    The basis is returned rather than folded into ``None`` because those cases
    mean opposite things, and only the last is a failure: a check that did not
    run must never read as a check that passed.

    The quoted-string path alone was dead on the real set: none of the seven
    text-bearing questions quotes a literal, so every call returned ``None`` and
    every label passed a test that never executed. The token path is what makes
    the detector fire on questions phrased as descriptions.
    """
    if not OCR_ARTIFACT.exists():
        return None, "no_artifact"

    query_vi = bench_row.get("query_vi", "")
    quoted = [
        part.strip().lower()
        for part in query_vi.replace("“", '"').replace("”", '"').split('"')[1::2]
        if part.strip()
    ]
    tokens = _content_tokens(query_vi)
    if not quoted and not tokens:
        return None, "no_query_signal"

    # A lazy pass would look inside the video the label already claims, so scope
    # there when the label names one; otherwise fall back to the whole artifact.
    want_video = adj_row.get("expected_video")
    basis = "quoted" if quoted else "tokens"
    folded_quoted = [fold(term) for term in quoted]
    hits: list[int] = []
    with OCR_ARTIFACT.open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            if want_video and row.get("video_id") != want_video:
                continue
            text = fold(row.get("text") or "")
            if not text:
                continue
            if folded_quoted:
                if not any(term in text for term in folded_quoted):
                    continue
            elif sum(1 for tok in tokens if tok in text) < NAIVE_MIN_TOKENS:
                continue
            hits.append(int(row["n"]))
    if not hits:
        return None, "no_hits"
    return [min(hits), max(hits)], basis


def _check_rows(
    rows: list[dict], protocol: dict, bench_by_id: dict
) -> tuple[list[str], list[str], list[str]]:
    """``(blocking, red, notes)``. Blocking means the gate cannot be run.

    ``notes`` carry the things that must be visible without being failures --
    a recorded circularity override above all, which is loud by contract.
    """
    blocking: list[str] = []
    red: list[str] = []
    notes: list[str] = []
    seen = set()
    allowed = set(protocol["query_ids"])

    for row in rows:
        qid = row.get("query_id")
        if qid not in allowed:
            blocking.append(f"{qid}: not one of the sealed {len(allowed)} query ids")
            continue
        if qid in seen:
            # Two rows for one question: whichever the reader believes, `build`
            # would emit both and the denominator would silently grow past the
            # sealed set. Refuse rather than pick.
            blocking.append(f"{qid}: appears more than once in the adjudication file")
            continue
        seen.add(qid)

        # `build` sorts by `n` and copies it into the label, so an `n` that does
        # not belong to this query_id mislabels a row that otherwise looks sound.
        bench_n = bench_by_id[qid].get("n")
        if row.get("n") != bench_n:
            blocking.append(f"{qid}: n={row.get('n')!r} but the benchmark says n={bench_n!r}")

        for key in FORBIDDEN_KEYS:
            if key in row:
                blocking.append(
                    f"{qid}: '{key}' is refused -- it would let OCR ground the OCR gate"
                )

        verdict = row.get("verdict")
        if verdict is None:
            red.append(f"{qid}: not adjudicated yet")
            continue
        if verdict not in VERDICTS:
            blocking.append(f"{qid}: verdict {verdict!r} not in {VERDICTS}")
            continue
        if not row.get("adjudicator") or not row.get("adjudicated_utc"):
            red.append(f"{qid}: needs adjudicator and adjudicated_utc")
        if row.get("protocol_seed") != protocol["seed"]:
            blocking.append(f"{qid}: protocol_seed does not match the sealed protocol")

        for item in row.get("evidence") or []:
            kind = item.get("kind")
            if kind not in EVIDENCE_KINDS:
                blocking.append(f"{qid}: evidence kind {kind!r} is not allowed")
                continue
            path = ROOT / item.get("path", "")
            if not path.is_file():
                blocking.append(f"{qid}: evidence {item.get('path')} does not exist")
            elif not item.get("sha256"):
                # Citing a path without its bytes pins nothing: the file can be
                # regenerated under the same name and the citation still "holds".
                blocking.append(
                    f"{qid}: evidence {item.get('path')} cites no sha256 -- "
                    "a path alone does not pin the bytes that were looked at"
                )
            elif sha256_file(path) != item["sha256"]:
                blocking.append(
                    f"{qid}: evidence {item.get('path')} has changed since it was cited"
                )

        if verdict != "GROUNDED":
            continue

        if not row.get("expected_video"):
            blocking.append(f"{qid}: GROUNDED needs expected_video")
        if row.get("confidence") not in GATE_CONFIDENCE:
            red.append(f"{qid}: GROUNDED needs confidence in {GATE_CONFIDENCE}")
        if not row.get("window_kf"):
            red.append(f"{qid}: GROUNDED needs window_kf (a moment the map actually contains)")
        sheets = [
            item
            for item in row.get("evidence") or []
            if item.get("kind") in ("rank_sheet", "contact_sheet")
        ]
        if not sheets:
            red.append(f"{qid}: GROUNDED needs at least one sheet as evidence")
        elif not any(qid in Path(item.get("path", "")).name for item in sheets):
            # Coverage: a sheet is evidence for the question it was rendered for.
            # Citing another question's sheet is not a look at this one.
            red.append(
                f"{qid}: no cited sheet belongs to this query "
                f"(cited: {[item.get('path') for item in sheets]})"
            )

        override = row.get("circularity_override")
        override_reason = (override or {}).get("reason", "").strip() if override else ""
        naive, basis = _naive_ocr_window(qid, bench_by_id[qid], row)

        # An override is loud by contract, whatever the detector went on to say.
        if override and not override_reason:
            red.append(f"{qid}: circularity_override with no reason is not an override")
        elif override_reason:
            notes.append(
                f"{qid}: circularity_override recorded -- {override_reason} (printed, never silent)"
            )

        if override and not override_reason:
            pass  # already red above; do not also grade the detector on it
        elif basis == "no_query_signal" and not override_reason:
            # No signal could be formed, so there was nothing to compare against.
            # That is not a pass -- it means the test did not run, and the old
            # quoted-only detector was in exactly this state on all seven.
            red.append(
                f"{qid}: circularity check could not run (the query yields no quoted "
                "string and no content token to key on); re-ground it against a sheet "
                "and record circularity_override with a reason"
            )
        elif basis == "no_artifact":
            notes.append(f"{qid}: no OCR artifact present, so circularity is not possible")
        elif basis == "no_hits":
            notes.append(
                f"{qid}: a naive OCR pass finds nothing for this query, so there was "
                "no OCR-derived window to copy"
            )
        elif naive and row.get("window_kf") == naive and not override_reason:
            red.append(
                f"{qid}: window_kf equals what a naive OCR grounding gives ({naive}); "
                "re-ground it or record circularity_override with a reason"
            )
        elif naive and row.get("window_kf") == naive:
            notes.append(f"{qid}: window_kf equals the naive OCR window ({naive}), overridden")
        elif naive:
            notes.append(
                f"{qid}: window_kf differs from the naive OCR window ({naive}, basis={basis})"
            )

    for qid in allowed:
        if qid not in seen:
            red.append(f"{qid}: missing from the adjudication file")
    return blocking, red, notes


def _load_for_check(args: argparse.Namespace) -> tuple[dict, list[dict], dict] | None:
    protocol_path = Path(args.protocol)
    if not protocol_path.exists():
        print(f"BLOCKED: no sealed protocol at {protocol_path}; run `plan` first")
        return None
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    bench_path = ROOT / protocol["benchmark_path"]
    if sha256_file(bench_path) != protocol["benchmark_sha256"]:
        print("BLOCKED: benchmark bytes changed since the protocol was sealed")
        return None
    adj_path = Path(args.adjudication)
    if not adj_path.exists():
        print(f"BLOCKED: no adjudication file at {adj_path}; run `plan` to make a template")
        return None
    bench_by_id = {row["query_id"]: row for row in load_jsonl(bench_path)}
    return protocol, load_jsonl(adj_path), bench_by_id


def cmd_check(args: argparse.Namespace) -> int:
    loaded = _load_for_check(args)
    if loaded is None:
        return EXIT_BLOCKED
    protocol, rows, bench_by_id = loaded
    blocking, red, notes = _check_rows(rows, protocol, bench_by_id)

    quorum = gate_quorum(protocol)
    grounded = [r for r in rows if r.get("verdict") == "GROUNDED"]
    other = [r for r in rows if r.get("verdict") in ("NOT_IN_CORPUS", "UNRESOLVABLE")]
    print(f"sealed queries   {len(protocol['query_ids'])}")
    print(f"GROUNDED         {len(grounded)}/{quorum}")
    for verdict in ("NOT_IN_CORPUS", "UNRESOLVABLE"):
        named = [r["query_id"] for r in other if r.get("verdict") == verdict]
        if named:
            print(f"{verdict:<16} {len(named)}  {named}")
    if len(grounded) < quorum:
        red.append(
            f"gate needs {quorum}/{quorum} GROUNDED, has {len(grounded)} -- "
            "NOT_IN_CORPUS and UNRESOLVABLE are honest verdicts but they are not passes"
        )
    if notes:
        print("\nnotes (visible, not failures):")
        for line in notes:
            print(f"  {line}")
    if blocking:
        print("\nBLOCKED:")
        for line in blocking:
            print(f"  {line}")
        return EXIT_BLOCKED
    if red:
        print("\nnot ready:")
        for line in red:
            print(f"  {line}")
        print("\nGATE RED")
        return EXIT_GATE_RED
    print("\nGATE GREEN")
    return EXIT_OK


# --------------------------------------------------------------------------- #
# build
# --------------------------------------------------------------------------- #
def cmd_build(args: argparse.Namespace) -> int:
    loaded = _load_for_check(args)
    if loaded is None:
        return EXIT_BLOCKED
    protocol, rows, bench_by_id = loaded
    blocking, red, notes = _check_rows(rows, protocol, bench_by_id)
    quorum = gate_quorum(protocol)
    grounded_count = sum(1 for r in rows if r.get("verdict") == "GROUNDED")
    if grounded_count < quorum:
        red.append(f"gate needs {quorum}/{quorum} GROUNDED, has {grounded_count}")
    for line in notes:
        print(f"note: {line}")
    if blocking or red:
        print("refusing to build; run `check` and fix what it names")
        for line in blocking or red:
            print(f"  {line}")
        return EXIT_BLOCKED if blocking else EXIT_GATE_RED

    map_dir = Path(args.map_dir)
    keyframe_dir = Path(args.keyframe_dir)
    out_rows: list[dict] = []
    failures: list[str] = []
    for row in sorted(rows, key=lambda r: r["n"]):
        if row["verdict"] != "GROUNDED":
            continue
        label = {
            "n": row["n"],
            "expected_video": row["expected_video"],
            "preferred_kf": row.get("preferred_kf"),
            "preferred_frame_idx": row.get("preferred_frame_idx"),
            "preferred_time_s": row.get("preferred_time_s"),
            "window_kf": row.get("window_kf"),
            "confidence": row["confidence"],
            "source": f"independent adjudication by {row['adjudicator']} on sealed protocol",
        }
        # A nonexistent ocr_dir, so load_ocr() returns {} and the corroboration
        # branch cannot fire even if a future edit re-adds ocr_expect.
        checks = verify(label, map_dir, keyframe_dir, ROOT / "_no_such_ocr_dir")
        if "ocr_corroboration" in checks:
            print(f"BLOCKED: {row['query_id']}: OCR corroboration leaked into an independent label")
            return EXIT_BLOCKED
        failed = [key for key, value in checks.items() if value.startswith("FAIL")]
        if failed:
            # LB-P105: silver_r1 demotes only labels already in HIGH/MEDIUM, so
            # q3's failing window survived as LOW and is still scored. Here a
            # FAIL is fatal at every tier -- a human has already claimed to have
            # verified this one.
            failures.append(f"{row['query_id']}: {failed} -> {[checks[k] for k in failed]}")
        out_rows.append(
            {
                **label,
                "query_id": row["query_id"],
                "claimed_confidence": row["confidence"],
                "answer_text": row.get("answer_text", ""),
                "verification": checks,
                "provenance": {
                    "adjudicator": row["adjudicator"],
                    "adjudicated_utc": row["adjudicated_utc"],
                    "protocol_seed": protocol["seed"],
                    "evidence": row.get("evidence", []),
                    "circularity_override": row.get("circularity_override"),
                },
                "independence": {
                    "ocr_artifact_read": False,
                    "ocr_corroboration_present": False,
                    "excluded_inputs": protocol["excluded_inputs"],
                },
            }
        )

    if failures:
        print("GATE RED — a human-verified label failed a structural check:")
        for line in failures:
            print(f"  {line}")
        return EXIT_GATE_RED

    not_grounded = [(r["query_id"], r["verdict"]) for r in rows if r.get("verdict") != "GROUNDED"]
    write_jsonl(Path(args.out), out_rows)
    print(f"wrote {args.out}  ({len(out_rows)} scored of {len(protocol['query_ids'])})")
    if not_grounded:
        # Named, never a silent hole in the denominator.
        print("not scored (reported, not hidden):")
        for qid, verdict in not_grounded:
            print(f"  {qid}: {verdict}")
    if len(out_rows) < quorum:
        print(f"\nGATE RED — {len(out_rows)} scored, gate needs exactly {quorum}")
        return EXIT_GATE_RED
    print("\nGATE GREEN")
    return EXIT_OK


#: The trigger PlanSauDot1 section 7.4 writes for the OCR channel. Applied
#: mechanically to the real 25 it fires on 8, not 7 -- q13's ``ghi`` sits inside
#: "dùng máy quay ghi hình", to film rather than to write. Kept here only as the
#: negative test in the fixture, never as the detector.
PLAN_BARE_PATTERN = r"tên|chữ|biển|bảng|số|bao nhiêu|hiển thị|ghi|địa danh|giá"


def cmd_fixture(args: argparse.Namespace) -> int:
    """Write the exact 7/18 contract lane A's detector must reproduce."""
    import re

    bench = load_jsonl(Path(args.benchmark))
    text_ids, control_ids = split_by_capability(bench)
    by_id = {row["query_id"]: row for row in bench}

    bare = re.compile(PLAN_BARE_PATTERN, re.IGNORECASE)
    bare_hits = [row["query_id"] for row in bench if bare.search(row.get("query_vi", ""))]
    extra = [qid for qid in bare_hits if qid not in text_ids]

    commit, dirty = git_state()
    fixture = {
        "schema_version": 1,
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "git_commit": commit,
        "git_dirty": dirty,
        "benchmark_path": rel(args.benchmark),
        "benchmark_sha256": sha256_file(Path(args.benchmark)),
        "detector": {
            "version": "text_on_screen/2026-08-23",
            "owner": "scripts/aic_make_benchmark.py CAPABILITY_PATTERNS['text_on_screen']",
            "input": "normalized query_vi (NFC, collapsed whitespace)",
            "note": "the contract is the resulting id set, not the regex; a detector that "
            "reproduces the set by another means is conforming",
        },
        "enabled": [
            {
                "query_id": qid,
                "n": by_id[qid]["n"],
                "source_sha256": by_id[qid].get("sha256"),
            }
            for qid in text_ids
        ],
        "disabled": [
            {"query_id": qid, "n": by_id[qid]["n"], "source_sha256": by_id[qid].get("sha256")}
            for qid in control_ids
        ],
        "negative_test": {
            "pattern": PLAN_BARE_PATTERN,
            "source": "PlanSauDot1.md section 7.4",
            "matches": len(bare_hits),
            "expected_matches": len(text_ids),
            "false_positives": extra,
            "why": "q13: 'ghi' inside 'dùng máy quay ghi hình' -- to film, not to write. "
            "Vietnamese syllable boundaries do not separate the senses, so word-boundary "
            "matching does not fix it either. A detector that fires on q13 is not conforming.",
        },
        "gate": {
            "enabled": "Video@1 and Moment@1 must rise on these 7",
            "disabled": "the ranking must come back byte-identical on these 18 -- see "
            "data/eval/control_lock_r1.json, verified by scripts/aic_control_lock.py",
        },
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(fixture, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"enabled  {len(text_ids)}: {text_ids}")
    print(f"disabled {len(control_ids)}")
    print(f"bare plan regex fires on {len(bare_hits)}, false positives {extra}")
    print(f"wrote {out}")
    return EXIT_OK if len(text_ids) == 7 and len(control_ids) == 18 else EXIT_GATE_RED


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    plan = sub.add_parser("plan", help="make sheets and seal the protocol")
    plan.add_argument("--ranked", required=True)
    plan.add_argument("--benchmark", default=str(DEFAULT_BENCHMARK))
    plan.add_argument(
        "--seed", type=int, required=True, help="pre-registered, recorded in the seal"
    )
    plan.add_argument("--top", type=int, default=30)
    plan.add_argument("--out", default=str(ROOT / "runs" / "ocr_gate"))
    plan.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    plan.add_argument("--template", default=str(DEFAULT_ADJUDICATION))
    plan.add_argument("--overwrite", action="store_true")
    plan.set_defaults(func=cmd_plan)

    fixture = sub.add_parser("fixture", help="write the 7/18 contract for lane A")
    fixture.add_argument("--benchmark", default=str(DEFAULT_BENCHMARK))
    fixture.add_argument("--out", default=str(ROOT / "data" / "eval" / "ocr_gate_groups_r1.json"))
    fixture.set_defaults(func=cmd_fixture)

    check = sub.add_parser("check", help="validate the adjudication file, fail closed")
    check.add_argument("--adjudication", default=str(DEFAULT_ADJUDICATION))
    check.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    check.set_defaults(func=cmd_check)

    build = sub.add_parser("build", help="write silver_ocr_gate_r1.jsonl")
    build.add_argument("--adjudication", default=str(DEFAULT_ADJUDICATION))
    build.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    build.add_argument("--map-dir", default=str(DEFAULT_MAP_DIR))
    build.add_argument("--keyframe-dir", default=str(DEFAULT_KEYFRAME_DIR))
    build.add_argument("--out", default=str(DEFAULT_OUT))
    build.set_defaults(func=cmd_build)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
