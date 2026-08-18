"""PROTOTYPE — does the three-value frame model survive from screen to ZIP?

Not production. This models the review layer the investigation proposes, over
the pinned CLI ranking that ``register_cli_ranking.py`` produced, and measures
the three things the design lives or dies by:

    machine_frame_id            what the measured CLI ranking said
    center_suggested_frame_id   what centring would recommend  (never active)
    approved_frame_id           what a human explicitly chose  (immutable)

Phases, each writing its own artifact so a claim can be re-read later:

    suggest    load center_report.json onto the pinned slots; assert nothing moved
    approve    apply three explicit human decisions; freeze; hash
    export     POST /export and read the frames back out of the official ZIP
    afterward  run centring *after* approval to measure what the old order costs

The last phase is the one that decides the architecture. The current rehearsed
path runs ``aic_center_in_shot`` after the human is finished, so it is not a
question of taste whether that is safe — it is a number, and this measures it.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

OUT = REPO_ROOT / "runs" / "cli_pinned"
BASE = "http://127.0.0.1:8011"
PINNED = OUT / "pinned_payload.json"
CENTER_REPORT = REPO_ROOT / "runs" / "a1_rehearsal" / "center_report.json"
MANIFEST = "runs/a1_rehearsal/query_manifest.jsonl"
QA_SHEET = REPO_ROOT / "runs" / "a1_rehearsal" / "qa_review_sheet.csv"


def post(path: str, payload: dict, timeout: int = 900) -> dict:
    request = urllib.request.Request(
        f"{BASE}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:  # surface the 422 body, not just the code
        return {"_http_error": exc.code, "_body": exc.read().decode("utf-8", "replace")}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_pinned() -> dict:
    return json.loads(PINNED.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- suggest -- #
def phase_suggest() -> int:
    """Attach centring recommendations. Nothing on screen may move."""
    pinned = load_pinned()
    report = json.loads(CENTER_REPORT.read_text(encoding="utf-8"))
    # Identity is (query_id, rank) taken *at load time*, before any human
    # reorder: the suggestion then rides on the slot object itself, so a later
    # drag cannot re-point a recommendation at a different row.
    by_slot = {(m["query_id"], int(m["rank"])): int(m["to"]) for m in report["moves"]}

    ranking_changed = 0
    active_changed = 0
    suggestions = 0
    for query in pinned["queries"]:
        for item in query["results"]:
            before_rank = item["rank"]
            before_frames = list(item["frame_ids"])
            suggestion = by_slot.get((query["query_id"], item["rank"]))
            item["machine_frame_id"] = before_frames[0]
            item["center_suggested_frame_id"] = suggestion
            item["approved_frame_id"] = None
            item["approval_source"] = None
            if suggestion is not None:
                suggestions += 1
            # The measurement: the active answer is still frame_ids/frame_id.
            if item["rank"] != before_rank:
                ranking_changed += 1
            if list(item["frame_ids"]) != before_frames or item["frame_id"] != before_frames[0]:
                active_changed += 1

    verdict = {
        "rows": sum(len(q["results"]) for q in pinned["queries"]),
        "suggestions_loaded": suggestions,
        "center_report_moves": report["moved"],
        "ranking_changed_rows": ranking_changed,
        "active_frame_changed_rows": active_changed,
        "verdict": "PASS"
        if ranking_changed == 0 and active_changed == 0 and suggestions == report["moved"]
        else "FAIL",
    }
    (OUT / "suggest_verdict.json").write_text(
        json.dumps(verdict, indent=1), encoding="utf-8"
    )
    (OUT / "pinned_with_suggestions.json").write_text(
        json.dumps(pinned, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(verdict, indent=1))
    return 0 if verdict["verdict"] == "PASS" else 1


# ---------------------------------------------------------------- approve -- #
def phase_approve() -> int:
    """Three explicit human decisions, then freeze the whole pack."""
    pinned = json.loads((OUT / "pinned_with_suggestions.json").read_text(encoding="utf-8"))
    by_query = {q["query_id"]: q for q in pinned["queries"]}

    # Case A: a slot with a suggestion, human keeps the machine frame.
    # Case B: a slot with a suggestion, human takes it.
    # Case C: a frame no engine proposed — the filmstrip case.
    cases: list[dict] = []
    a = b = None
    for query in pinned["queries"]:
        for item in query["results"]:
            if item["center_suggested_frame_id"] is None:
                continue
            if a is None:
                a = (query["query_id"], item)
            elif b is None and query["query_id"] != a[0]:
                b = (query["query_id"], item)
            if a is not None and b is not None:
                break
        if a is not None and b is not None:
            break
    assert a is not None and b is not None, "need two slots carrying a suggestion"

    a_qid, a_item = a
    a_item["approved_frame_id"] = a_item["machine_frame_id"]
    a_item["approval_source"] = "original"
    cases.append({"case": "A", "query_id": a_qid, **_case_row(a_item)})

    b_qid, b_item = b
    b_item["approved_frame_id"] = b_item["center_suggested_frame_id"]
    b_item["approval_source"] = "center_suggestion"
    cases.append({"case": "B", "query_id": b_qid, **_case_row(b_item)})

    # Case C: pick a manual frame that is *not* the machine frame and not the
    # suggestion. It is deliberately left un-attested here: the point of this
    # case in the export phase is that an unattested manual frame must be
    # refused, which is the guard the whole decoded flow rests on.
    c_qid = next(q for q in by_query if q not in (a_qid, b_qid))
    c_item = by_query[c_qid]["results"][0]
    c_item["approved_frame_id"] = c_item["machine_frame_id"] + 7
    c_item["approval_source"] = "decoded_manual"
    cases.append({"case": "C", "query_id": c_qid, **_case_row(c_item)})

    # Everything not explicitly touched is approved as-is: "keep the machine
    # frame" is a decision too, and a row with no approval must never reach a
    # submission unmarked.
    ledger: list[dict] = []
    for query in pinned["queries"]:
        for item in query["results"]:
            if item["approved_frame_id"] is None:
                item["approved_frame_id"] = item["machine_frame_id"]
                item["approval_source"] = "original"
            ledger.append(
                {
                    "query_id": query["query_id"],
                    "query_type": query["query_type"],
                    "rank": item["rank"],
                    "video_id": item["video_id"],
                    "machine_frame_id": item["machine_frame_id"],
                    "center_suggested_frame_id": item["center_suggested_frame_id"],
                    "approved_frame_id": item["approved_frame_id"],
                    "approval_source": item["approval_source"],
                    "snapshot_id": query["snapshot_id"],
                    "machine_ranking_sha256": pinned["meta"]["source_sha256"],
                }
            )
            item["frame_id"] = item["approved_frame_id"]
            item["frame_ids"] = [item["approved_frame_id"]]

    answers = {}
    with QA_SHEET.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            answers[row["query_id"]] = row["answer"]

    ledger_path = OUT / "approval_ledger.jsonl"
    ledger_path.write_text(
        "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in ledger), encoding="utf-8"
    )

    final = OUT / "reviewed_FINAL.csv"
    with final.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["query_id", "rank", "video_id", "frame_id", "answer_text"])
        for query in pinned["queries"]:
            answer = answers.get(query["query_id"], "") if query["query_type"] == "qa" else ""
            for item in query["results"]:
                writer.writerow(
                    [
                        query["query_id"],
                        item["rank"],
                        item["video_id"],
                        item["approved_frame_id"],
                        answer if item["rank"] == 1 or query["query_type"] == "qa" else "",
                    ]
                )

    frozen = {
        "reviewed_final": final.as_posix(),
        "reviewed_final_sha256": sha256_file(final),
        "approval_ledger": ledger_path.as_posix(),
        "approval_ledger_sha256": sha256_file(ledger_path),
        "machine_ranking_sha256": pinned["meta"]["source_sha256"],
        "rows": len(ledger),
        "by_source": {
            source: sum(1 for e in ledger if e["approval_source"] == source)
            for source in ("original", "center_suggestion", "decoded_manual")
        },
        "cases": cases,
    }
    (OUT / "freeze.json").write_text(json.dumps(frozen, indent=1, ensure_ascii=False), "utf-8")
    (OUT / "approved_payload.json").write_text(
        json.dumps({"pinned": pinned, "answers": answers}, ensure_ascii=False), "utf-8"
    )
    print(json.dumps(frozen, indent=1, ensure_ascii=False))
    return 0


def _case_row(item: dict) -> dict:
    return {
        "rank": item["rank"],
        "video_id": item["video_id"],
        "machine_frame_id": item["machine_frame_id"],
        "center_suggested_frame_id": item["center_suggested_frame_id"],
        "approved_frame_id": item["approved_frame_id"],
        "approval_source": item["approval_source"],
    }


# ----------------------------------------------------------------- export -- #
def phase_export(allow_case_c: bool) -> int:
    """Push the frozen decisions through the real /export and read the ZIP."""
    state = json.loads((OUT / "approved_payload.json").read_text(encoding="utf-8"))
    frozen = json.loads((OUT / "freeze.json").read_text(encoding="utf-8"))
    pinned, answers = state["pinned"], state["answers"]
    case_c = next(c for c in frozen["cases"] if c["case"] == "C")

    queries = []
    for query in pinned["queries"]:
        answer = answers.get(query["query_id"], "") if query["query_type"] == "qa" else ""
        rows = []
        for item in query["results"]:
            frame_id = item["approved_frame_id"]
            if not allow_case_c and query["query_id"] == case_c["query_id"]:
                if item["rank"] == case_c["rank"]:
                    frame_id = item["machine_frame_id"]
            rows.append(
                {
                    "video_id": item["video_id"],
                    "frame_id": frame_id,
                    "frame_ids": [frame_id],
                    "answer_text": answer,
                    # An honest claim: this prototype decoded nothing, so it
                    # claims nothing. Case C therefore *must* be refused when
                    # it is included — that is the test.
                    "picked_frame": False,
                    "picked_frame_ids": [],
                }
            )
        queries.append(
            {
                "query_id": query["query_id"],
                "type": query["query_type"],
                "snapshot_id": query["snapshot_id"],
                "answers": rows,
            }
        )

    label = "cli_pinned_with_case_c" if allow_case_c else "cli_pinned_approved"
    result = post(
        "/api/aic/export",
        {
            "queries": queries,
            "manifest_path": MANIFEST,
            "require_complete": True,
            "debug_export": False,
            "label": label,
        },
    )
    if "_http_error" in result:
        print(json.dumps(result, indent=1)[:2000])
        (OUT / f"export_{label}.json").write_text(json.dumps(result, indent=1), "utf-8")
        return 1

    summary = {
        "label": label,
        "upload_ready": result.get("upload_ready"),
        "zip_sha256": result.get("zip_sha256"),
        "files": result.get("files"),
        "total_rows": result.get("total_rows"),
        "provenance_valid": result.get("provenance_valid"),
        "provenance_counts": result.get("provenance_counts"),
        "provenance_errors": result.get("provenance_errors", [])[:3],
        "decoded_frames_count": result.get("decoded_frames_count"),
        "decoded_frames_refused": result.get("decoded_frames_refused"),
        "coverage_ok": result.get("coverage_ok"),
        "out_dir": result.get("out_dir"),
        "zip_path": result.get("zip_path"),
    }

    # The real acceptance test: read the frames back out of the ZIP the BTC
    # would receive, and compare to the frozen decisions.
    zip_path = Path(result["zip_path"])
    mutated: list[dict] = []
    checked = 0
    if zip_path.exists():
        shipped: dict[tuple[str, int], tuple[str, int]] = {}
        with zipfile.ZipFile(zip_path) as archive:
            for name in archive.namelist():
                with archive.open(name) as handle:
                    text = io.TextIOWrapper(handle, encoding="utf-8-sig", newline="")
                    for rank, row in enumerate(csv.reader(text), start=1):
                        if not row:
                            continue
                        shipped[(name, rank)] = (row[0], int(row[1]))
        order = sorted({name for name, _ in shipped})
        # Map back by (query_id -> filename) using rank order inside the file.
        for query, name in zip(
            sorted(pinned["queries"], key=lambda q: _query_number(q["query_id"])),
            sorted(order, key=_file_number),
            strict=True,
        ):
            for item in query["results"]:
                want_frame = item["approved_frame_id"]
                if not allow_case_c and query["query_id"] == case_c["query_id"]:
                    if item["rank"] == case_c["rank"]:
                        want_frame = item["machine_frame_id"]
                got = shipped.get((name, item["rank"]))
                checked += 1
                if got is None or got[0] != item["video_id"] or got[1] != want_frame:
                    mutated.append(
                        {
                            "query_id": query["query_id"],
                            "file": name,
                            "rank": item["rank"],
                            "approved": [item["video_id"], want_frame],
                            "shipped": list(got) if got else None,
                        }
                    )
    summary["zip_rows_checked"] = checked
    summary["approved_to_zip_mutations"] = len(mutated)
    summary["sample_mutations"] = mutated[:5]
    (OUT / f"export_{label}.json").write_text(
        json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(summary, indent=1, ensure_ascii=False))
    return 0


def _query_number(query_id: str) -> int:
    return int("".join(ch for ch in query_id if ch.isdigit()) or 0)


def _file_number(name: str) -> int:
    return int("".join(ch for ch in Path(name).stem if ch.isdigit()) or 0)


# -------------------------------------------------------------- afterward -- #
def phase_afterward() -> int:
    """What would centring do to a frozen, human-approved file? Measure it."""
    final = OUT / "reviewed_FINAL.csv"
    out = OUT / "reviewed_FINAL_centered.csv"
    report = OUT / "center_after_approval.json"
    proc = subprocess.run(
        [
            "./.venv/Scripts/python.exe",
            "scripts/aic_center_in_shot.py",
            str(final.relative_to(REPO_ROOT)),
            "--manifest",
            MANIFEST,
            "--out",
            str(out.relative_to(REPO_ROOT)),
            "--report",
            str(report.relative_to(REPO_ROOT)),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    print(proc.stdout[-1500:])
    if proc.returncode != 0:
        print(proc.stderr[-1500:], file=sys.stderr)
        return proc.returncode

    data = json.loads(report.read_text(encoding="utf-8"))
    ledger = [
        json.loads(line)
        for line in (OUT / "approval_ledger.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    approved = {(e["query_id"], e["rank"]): e for e in ledger}
    overwritten = [
        {
            "query_id": m["query_id"],
            "rank": int(m["rank"]),
            "approval_source": approved[(m["query_id"], int(m["rank"]))]["approval_source"],
            "approved_frame_id": approved[(m["query_id"], int(m["rank"]))]["approved_frame_id"],
            "rewritten_to": m["to"],
        }
        for m in data["moves"]
        if (m["query_id"], int(m["rank"])) in approved
    ]
    verdict = {
        "rows": data["rows"],
        "approved_frames_overwritten_by_centering": len(overwritten),
        "of_which_human_chose_original": sum(
            1 for o in overwritten if o["approval_source"] == "original"
        ),
        "reviewed_FINAL_sha256_before": sha256_file(final),
        "reviewed_FINAL_centered_sha256": sha256_file(out),
        "sample": overwritten[:5],
    }
    (OUT / "afterward_verdict.json").write_text(
        json.dumps(verdict, indent=1, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(verdict, indent=1, ensure_ascii=False))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("phase", choices=["suggest", "approve", "export", "afterward"])
    parser.add_argument("--with-case-c", action="store_true")
    args = parser.parse_args()
    if args.phase == "suggest":
        return phase_suggest()
    if args.phase == "approve":
        return phase_approve()
    if args.phase == "export":
        return phase_export(args.with_case_c)
    return phase_afterward()


if __name__ == "__main__":
    raise SystemExit(main())
