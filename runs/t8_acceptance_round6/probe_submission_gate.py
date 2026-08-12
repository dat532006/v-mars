"""Round-6 acceptance probe: attack the submission gate from configurations
nobody has tried, on **both** paths (``/api/aic/export`` and the CLI packer).

This is the check ``Plan32GB_Final_Report.md`` §20.9/§21.9 asks a reviewer to
run instead of believing the sentence "P0 = 0":

    Tự dựng một cấu hình /export và một lệnh CLI packer chưa ai thử.

It is committed rather than thrown away because every round so far has found a
P0 on the path the previous round had just declared clean, so the next round
needs a starting point that is not a blank page. Add cases; do not delete them.

Everything is written under a fresh temp directory — the probe never touches
``runs/`` — and the official configuration is left at its shipped default
(``data/eval/query_manifest_btc.jsonl`` @ 100) rather than monkeypatched, so
what is measured here is what an operator's machine would do.

Run from the repository root::

    $env:PYTHONUTF8="1"; .venv\\Scripts\\python.exe runs\\t8_acceptance_round6\\probe_submission_gate.py
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
os.environ["AIC_WARMUP"] = "0"

from fastapi.testclient import TestClient  # noqa: E402

import backend.aic_app as aic_app  # noqa: E402
from backend.aic.snapshot import snapshot_id  # noqa: E402
from backend.api import aic_routes  # noqa: E402

MANIFEST = "data/eval/query_manifest_btc.jsonl"
QIDS = [json.loads(line)["query_id"] for line in (REPO_ROOT / MANIFEST).open(encoding="utf-8")]

TMP = Path(tempfile.mkdtemp(prefix="aic_probe_r6_"))
EXPORTS = TMP / "exports"
EXPORTS.mkdir()
aic_routes.EXPORT_ROOT = EXPORTS
client = TestClient(aic_app.app)


def entry(query_id: str) -> dict:
    """One /export entry carrying a snapshot the server will accept."""
    return {
        "query_id": query_id,
        "type": "kis",
        "snapshot_id": snapshot_id(query_id=query_id, query_type="kis", query_en="x"),
        "answers": [{"video_id": "L21_V018", "frame_id": 14000 + i} for i in range(3)],
    }


def export(name: str, payload: dict) -> None:
    before = {p.name for p in EXPORTS.iterdir()}
    response = client.post("/api/aic/export", json=payload)
    made = len({p.name for p in EXPORTS.iterdir()} - before)
    if response.status_code != 200:
        detail = response.json().get("detail", "")
        print(f"{name:<4} HTTP {response.status_code}  dirs_created={made}")
        print(f"     detail: {str(detail)[:280]}")
        return
    body = response.json()
    out_dir = Path(body["out_dir"])
    print(
        f"{name:<4} HTTP 200  upload_ready={str(body['upload_ready']).upper():<5} "
        f"official={str(body['manifest_is_official']):<5} "
        f"coverage_ok={str(body['coverage_ok']):<5} debug={str(body['debug_export']):<5}"
    )
    print(
        f"     dir={out_dir.name}  zip={Path(body['zip_path']).name}  "
        f"DO_NOT_UPLOAD.txt={(out_dir / 'DO_NOT_UPLOAD.txt').exists()}"
    )


def pack(name: str, *args: str) -> None:
    """Run scripts/aic_pack_submission.py for real and report what landed."""
    env = dict(os.environ, PYTHONUTF8="1")
    for key in ("AIC_OFFICIAL_MANIFEST", "AIC_EXPECTED_QUERIES"):
        env.pop(key, None)
    argv, overrides = list(args), {}
    while argv and "=" in argv[0] and argv[0].split("=")[0].isupper():
        key, _, value = argv.pop(0).partition("=")
        overrides[key] = value
    env.update(overrides)

    proc = subprocess.run(
        [sys.executable, "scripts/aic_pack_submission.py", *argv],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    print(f"{name:<4} exit={proc.returncode}" + (f"  env={overrides}" if overrides else ""))
    for line in (proc.stdout + proc.stderr).splitlines():
        print(f"     {line}")
    out_dir = Path(argv[argv.index("--out-dir") + 1]) if "--out-dir" in argv else None
    if out_dir is not None and out_dir.exists():
        print(f"     files in {out_dir.name}: {sorted(p.name for p in out_dir.iterdir())}")
    if "--zip" in argv:
        zip_dir = Path(argv[argv.index("--zip") + 1]).parent
        if zip_dir.exists() and zip_dir != out_dir:
            print(f"     files in {zip_dir.name}: {sorted(p.name for p in zip_dir.iterdir())}")


def write_ranked(path: Path, query_ids: list[str]) -> Path:
    rows = ["query_id,rank,video_id,frame_id,answer_text"]
    rows += [f"{q},{r},L21_V018,{14000 + r}," for q in query_ids for r in (1, 2, 3)]
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return path


ranked100 = write_ranked(TMP / "ranked100.csv", QIDS)
ranked1 = write_ranked(TMP / "ranked1.csv", QIDS[:1])
debug_manifest = TMP / "debug_manifest.jsonl"
debug_manifest.write_text(json.dumps({"query_id": QIDS[0], "type": "kis"}) + "\n", encoding="utf-8")

print("### configuration in force (shipped defaults, not monkeypatched)")
print(json.dumps(client.get("/api/aic/config").json(), ensure_ascii=False))
print()

print("### A. /api/aic/export — the everyday UI sequence, every box at its default")
print("###    (export q101 alone, q102 alone, q103 alone, then the assembled pack)")
for qid in QIDS[:3]:
    export("UI1", {"queries": [entry(qid)], "manifest_path": MANIFEST, "label": qid})
export(
    "UI2",
    {"queries": [entry(q) for q in QIDS], "manifest_path": MANIFEST, "label": "pack100"},
)
print()
print("### what is on disk afterwards — R6-01")
for d in sorted(EXPORTS.iterdir()):
    meta = json.loads((d / "export_manifest.json").read_text(encoding="utf-8"))
    zip_file = next(d.glob("*.zip"))
    marker = "DO_NOT_UPLOAD.txt" if (d / "DO_NOT_UPLOAD.txt").exists() else "-"
    ready = (
        meta["validator"]["valid"] and meta["manifest_is_official"] and not meta["missing_queries"]
    )
    print(
        f"  {d.name:<44} {zip_file.name:<34} {zip_file.stat().st_size:>7}B  "
        f"queries={len(meta['queries']):>3}  marker={marker:<17} uploadable={ready}"
    )

print()
print("### B. /api/aic/export — configurations nobody had tried")
export(
    "X1",
    {
        "queries": [entry(QIDS[0])],
        "manifest_path": MANIFEST,
        "require_complete": False,
        "label": "partial-not-debug",
    },
)
export(
    "X2",
    {
        "queries": [entry(QIDS[0])],
        "manifest_path": MANIFEST,
        "require_complete": False,
        "debug_export": True,
        "label": "partial-debug",
    },
)
export(
    "X3",
    {
        "queries": [entry(QIDS[0])],
        "manifest_path": "",
        "require_complete": True,
        "debug_export": True,
    },
)

print()
print("### C. controls — legitimate operator input that must NOT be refused")
for name, path in [
    ("C1", str((REPO_ROOT / MANIFEST).resolve())),
    ("C2", "data/eval/QUERY_MANIFEST_BTC.jsonl"),
    ("C3", "data\\eval\\query_manifest_btc.jsonl"),
    ("C4", "data/eval/../eval/query_manifest_btc.jsonl"),
]:
    export(name, {"queries": [entry(QIDS[0])], "manifest_path": path, "require_complete": False})
    print(f"     ^ manifest_path sent: {path}")

print()
print("### D. scripts/aic_pack_submission.py — command lines nobody had tried")
packs = TMP / "packs"
pack(
    "P1",
    str(ranked100),
    "--manifest",
    MANIFEST,
    "--out-dir",
    str(packs / "p1"),
    "--zip",
    str(packs / "p1" / "submission.zip"),
)
pack(
    "P2",
    str(ranked1),
    "--manifest",
    MANIFEST,
    "--allow-partial",
    "--out-dir",
    str(packs / "p2"),
    "--zip",
    str(packs / "p2" / "submission.zip"),
)
pack(
    "P3",
    str(ranked1),
    "--manifest",
    str(debug_manifest),
    "--debug-pack",
    "--out-dir",
    str(packs / "p3"),
    "--zip",
    str(packs / "p3" / "submission.zip"),
)
pack(
    "P4",
    str(ranked1),
    "--manifest",
    str(debug_manifest),
    "--debug-pack",
    "--out-dir",
    str(packs / "p4"),
)
pack(
    "P5",
    str(ranked1),
    "--manifest",
    MANIFEST,
    "--allow-partial",
    "--out-dir",
    str(packs / "p5_dir"),
    "--zip",
    str(packs / "p5_zip" / "submission.zip"),
)
pack(
    "P6",
    f"AIC_OFFICIAL_MANIFEST={debug_manifest}",
    "AIC_EXPECTED_QUERIES=1",
    str(ranked1),
    "--manifest",
    str(debug_manifest),
    "--out-dir",
    str(packs / "p6"),
    "--zip",
    str(packs / "p6" / "submission.zip"),
)
pack(
    "P7",
    str(ranked1),
    "--manifest",
    str(debug_manifest),
    "--out-dir",
    str(packs / "p7"),
    "--zip",
    str(packs / "p7" / "submission.zip"),
)
pack(
    "P8",
    "AIC_OFFICIAL_MANIFEST=",
    str(ranked100),
    "--manifest",
    MANIFEST,
    "--out-dir",
    str(packs / "p8"),
    "--zip",
    str(packs / "p8" / "submission.zip"),
)

print()
print(f"### scratch tree kept for inspection: {TMP}")
