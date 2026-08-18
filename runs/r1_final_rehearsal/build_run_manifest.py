"""Assemble runs/r1_final_rehearsal/run_manifest.json from what actually ran.

Every field here is read back off disk -- argv comes from the stage timer's own
record, hashes are computed from the files themselves. Nothing is typed in by
hand, so the manifest cannot drift from the artifacts it describes.

Re-runnable: later stages (center, review, freeze, pack) call it again and it
picks up whatever exists at that moment.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent.parent
STAGES = ROOT / "stages.jsonl"
OUT = ROOT / "run_manifest.json"

LINEAGE = "0.5240-standalone"


def sha256(path: Path) -> str | None:
    if not path.exists():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path: Path) -> str:
    return str(path.relative_to(REPO)).replace("\\", "/")


def stage_records() -> dict[str, dict]:
    records: dict[str, dict] = {}
    for line in STAGES.read_text(encoding="utf-8").splitlines():
        if line.strip():
            record = json.loads(line)
            records[record["stage"]] = record  # last run of a stage wins
    return records


def arm_block(record: dict, query_file: Path, output: Path) -> dict:
    return {
        "query_file": rel(query_file),
        "query_sha256": sha256(query_file),
        "argv": " ".join(record["argv"]),
        "output_path": rel(output),
        "output_sha256": sha256(output),
        "seconds": record["seconds"],
        "exit_code": record["exit_code"],
        "peak_tree_ws_mb": record["peak_tree_ws_mb"],
    }


def main() -> int:
    stages = stage_records()
    en = ROOT / "queries_en_standalone.jsonl"
    vi = ROOT / "queries_vi_standalone.jsonl"
    src_pack = REPO / "runs" / "a1_rehearsal" / "queries_pack.jsonl"

    manifest = {
        "git_head": subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True, check=True
        ).stdout.strip(),
        "retrieval_lineage": LINEAGE,
        "lineage_note": (
            "arm1/arm2 read an EN-only entry (lexical channel = en); arm3 reads a "
            "VI-only entry. This is the layout the 0.5240 numbers were scored on. "
            "The merged EN+VI pack routes lexical to vi on every arm -- a "
            "configuration that was never scored as a 3-arm fusion."
        ),
        "query_source_pack": rel(src_pack),
        "query_source_pack_sha256": sha256(src_pack),
        "queries": len(en.read_text(encoding="utf-8").strip().splitlines()),
        "arm1": arm_block(stages["arm1"], en, ROOT / "arm1.csv"),
        "arm2": arm_block(stages["arm2"], en, ROOT / "arm2.csv"),
        "arm3": arm_block(stages["arm3"], vi, ROOT / "arm3.csv"),
        "fusion": {
            "argv": " ".join(stages["fusion"]["argv"]),
            "output_path": rel(ROOT / "fused.csv"),
            "output_sha256": sha256(ROOT / "fused.csv"),
            "seconds": stages["fusion"]["seconds"],
            "exit_code": stages["fusion"]["exit_code"],
        },
    }

    # Stages that only exist once the workflow has got that far.
    optional = [
        ("center", "center_in_shot", ROOT / "fused_centered.csv"),
        ("pack", "pack", ROOT / "pack" / "submission.zip"),
    ]
    for key, stage, output in optional:
        record = stages.get(stage)
        if record is None:
            continue
        manifest[key] = {
            "argv": " ".join(record["argv"]),
            "input_path": rel(ROOT / "fused.csv") if key == "center" else None,
            "input_sha256": sha256(ROOT / "fused.csv") if key == "center" else None,
            "output_path": rel(output),
            "output_sha256": sha256(output),
            "seconds": record["seconds"],
            "exit_code": record["exit_code"],
        }
    if (ROOT / "center_report.json").exists():
        manifest.setdefault("center", {})["report_path"] = rel(ROOT / "center_report.json")
        manifest["center"]["report_sha256"] = sha256(ROOT / "center_report.json")

    for key, path in (
        ("reviewed_final", ROOT / "reviewed_FINAL.csv"),
        ("freeze", ROOT / "freeze.json"),
    ):
        if path.exists():
            manifest[key] = {"path": rel(path), "sha256": sha256(path)}

    OUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=1))
    print(f"-> {rel(OUT)}  sha256={sha256(OUT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
