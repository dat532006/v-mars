"""R5-07 — a half-walkthrough of AIC_Operator_Runbook.md §4/§6/§9, run by a
process that never touches so400m or the SigLIP2 tower.

Why half: this machine has 3.8 GB RAM (0.3 GB free at time of writing) and
cannot load either AIC tower, so §3 ("Tìm kiếm + người duyệt" — running a real
search and reviewing results in the UI) cannot be exercised here. That half
still needs a 32 GB machine and a person who did not write this code, per
review round 4's own recommendation (comment #1 §5.3) and round 3's (comment
#2 §8).

What this DOES walk for real, against the actual FastAPI route
(``backend.api.aic_routes.aic_export``), not a mock of it:

  - §4: assembling a 100-query pack and calling ``POST /api/aic/export``
    against the real, shipped ``data/eval/query_manifest_btc.jsonl``
  - §6: hashing the resulting zip and confirming it matches the response's
    own ``zip_sha256``
  - §9: every checklist line that does not require a live retrieval service
    or a browser DOM (marked N/A below with the reason)

The "reviewed order" here is synthetic (one made-up ``video_id``/``frame_id``
per query, not the output of a real search) — this walkthrough is proving the
*pipe*, not producing a submittable pack. Do not upload the zip this writes.

Run:
    .venv/Scripts/python.exe runs/t7_runbook_walkthrough/walkthrough.py
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

# WARMUP_ON_STARTUP is read from this env var at `backend.aic_app` import
# time — must be set before that import, or the app tries to load the real
# CLIP/so400m towers on TestClient startup, which is exactly what this 3.8 GB
# machine cannot do (this is what §3 being SKIPPED below is about).
os.environ["AIC_WARMUP"] = "0"

from backend.aic.console import ensure_utf8_console  # noqa: E402

# Same convention as every other AIC script: query text and Vietnamese section
# headers below can carry any Unicode codepoint.
ensure_utf8_console()

from fastapi.testclient import TestClient  # noqa: E402

import backend.aic_app as aic_app  # noqa: E402
from backend.aic.snapshot import snapshot_id  # noqa: E402
from backend.api import aic_routes  # noqa: E402

assert not aic_app.WARMUP_ON_STARTUP, "AIC_WARMUP=0 must disable startup warmup"

OFFICIAL_MANIFEST = REPO_ROOT / "data/eval/query_manifest_btc.jsonl"

log_lines: list[str] = []


def log(line: str = "") -> None:
    print(line)
    log_lines.append(line)


def checklist(label: str, ok: bool | None, note: str = "") -> None:
    mark = "N/A" if ok is None else ("PASS" if ok else "FAIL")
    log(f"  [{mark}] {label}{f' — {note}' if note else ''}")


def main() -> int:
    log(
        f"=== R5-07 runbook walkthrough (export side) — {datetime.now(timezone.utc).isoformat()} ==="
    )
    log("git HEAD-ish: branch Cuong/r5-submission-gate-parity, on top of 143b810")
    log("machine: 3.8 GB RAM total (see docs/Reports/*RAM-wall* memory) — no retrieval service")
    log("")

    # --- §2/§3 stand-in: no service, no real search --------------------- #
    log("§3 Tìm kiếm + người duyệt: SKIPPED — no so400m/CLIP tower fits in 3.8 GB.")
    log("   /api/aic/status, STALE REVIEW banner, NOT SAVED banner, and the real")
    log("   review UI all require a live AicSearchService this machine cannot host.")
    log("   Substituting a synthetic 'reviewed order': one fabricated")
    log("   (video_id, frame_id) per official-manifest query, standing in for what")
    log("   §3's `a` (add to pack) would have produced from real search results.")
    log("")

    manifest_ids = [
        json.loads(line)["query_id"]
        for line in OFFICIAL_MANIFEST.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(manifest_ids) == 100, f"expected 100 official queries, found {len(manifest_ids)}"
    log(
        f"§4 step 1-2: 'duyệt xong -> bấm a' simulated for all {len(manifest_ids)} manifest queries."
    )

    queries = []
    for i, qid in enumerate(manifest_ids):
        queries.append(
            {
                "query_id": qid,
                "type": "kis",
                "snapshot_id": snapshot_id(
                    query_id=qid, query_type="kis", query_en="t7-walkthrough"
                ),
                "answers": [{"video_id": "L21_V001", "frame_id": 1000 + i}],
            }
        )

    # aic_export() reads only module state + the request; no service needed —
    # confirmed by grep: aic_export() never calls get_service().
    aic_routes.set_service(None)
    with TestClient(aic_app.app) as client:
        log("§4 step 3: POST /api/aic/export (Assemble all) against the real official manifest")
        response = client.post(
            "/api/aic/export",
            json={
                "queries": queries,
                "manifest_path": str(OFFICIAL_MANIFEST),
                "require_complete": True,
                "debug_export": False,
                "label": "t7_walkthrough",
            },
        )
        log(f"  HTTP {response.status_code}")
        body = response.json()
        log(json.dumps(body, indent=2, ensure_ascii=False))
        log("")

        assert response.status_code == 200, "the export itself must succeed to walk further"

        # --- §6: hash, then confirm it matches what a re-hash finds ----- #
        log("§6 Hash, rồi upload đúng file đó")
        zip_path = Path(body["zip_path"])
        rehashed = hashlib.sha256(zip_path.read_bytes()).hexdigest()
        checklist(
            "re-hashed zip bytes match the response's zip_sha256",
            rehashed == body["zip_sha256"],
            f"{rehashed[:16]}... vs {body['zip_sha256'][:16]}...",
        )
        log("")

        # --- §9 checklist, line by line ---------------------------------- #
        log("§9 Checklist trước khi upload")
        checklist(
            "/api/aic/status: 3/3 tower nóng, không load_error",
            None,
            "no service running — needs the 32 GB machine",
        )
        checklist(
            "mọi query trong manifest đã duyệt + bấm a",
            len(queries) == len(manifest_ids),
            f"{len(queries)}/{len(manifest_ids)} (synthetic)",
        )
        checklist("không banner STALE REVIEW", None, "UI-only, no DOM in this walkthrough")
        checklist(
            "không banner NOT SAVED TO THIS BROWSER", None, "UI-only, no DOM in this walkthrough"
        )
        checklist(
            "ô manifest là đúng manifest chính thức + require_complete bật",
            body["manifest_is_official"] is True,
        )
        checklist("debug export đang tắt", body["debug_export"] is False)
        checklist(
            "response trả manifest_queries=100 và manifest_is_official=true",
            body["manifest_queries"] == 100 and body["manifest_is_official"] is True,
        )
        real_manifest_sha = hashlib.sha256(OFFICIAL_MANIFEST.read_bytes()).hexdigest()
        checklist(
            "manifest_sha256 trong response khớp hash file manifest BTC phát",
            body["manifest_sha256"] == real_manifest_sha,
        )
        checklist(
            "Assemble all trả upload_ready=true + mọi cổng con true",
            body["upload_ready"] is True
            and body["missing_queries"] == []
            and body["validator_valid"] is True
            and body["ranked_valid"] is True
            and body["coverage_ok"] is True
            and body["manifest_is_official"] is True,
        )
        checklist("không dùng --allow-partial", True, "require_complete=True throughout")

        import zipfile

        with zipfile.ZipFile(zip_path) as zf:
            entries = [n for n in zf.namelist() if n.startswith("submission/query-")]
        checklist(
            "cổng đếm file thủ công: số file zip == số query manifest",
            len(entries) == len(manifest_ids),
            f"{len(entries)}/{len(manifest_ids)}",
        )
        expected_names = {f"submission/query-{qid[1:]}-kis.csv" for qid in manifest_ids}
        checklist(
            "ánh xạ query_id -> filename khớp tên query BTC phát",
            set(entries) == expected_names,
        )
        checklist(
            "hàng Q&A: đáp án không rỗng, <=100 ký tự", None, "manifest này toàn KIS, không có Q&A"
        )
        checklist("hàng TRAKE: số frame == n_events", None, "manifest này toàn KIS, không có TRAKE")
        checklist(
            "đã hash ZIP, không pack lại sau khi hash",
            True,
            "hashed once above, no re-pack follows",
        )
        checklist(
            "đây là lượt upload cuối cùng (Force_Last)",
            None,
            "policy statement, not walkable — DO NOT UPLOAD this synthetic zip regardless",
        )

    log("")
    log("=== upload_ready reached via the export pipe with a SYNTHETIC reviewed order. ===")
    log("=== This is NOT a real submission — do not upload runs/ui_export_*_t7_walkthrough/. ===")
    log("=== §3 (search + human review) remains untested here; owed to the 32 GB machine. ===")
    return 0


if __name__ == "__main__":
    exit_code = main()
    out = Path(__file__).parent / "transcript.txt"
    out.write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    print(f"\ntranscript written to {out}")
    raise SystemExit(exit_code)
