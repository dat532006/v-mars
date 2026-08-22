"""End-to-end proof that the frame-provenance gate decides `upload_ready`.

Round 7 (Codex F-PROV-001 / F-PROV-002). The unit tests in
``tests/test_aic_frame_provenance.py`` cover the classifier, the signed sidecar
and the ledger. This script covers the thing an operator actually runs: the real
``scripts/aic_pack_submission.py`` in a subprocess, against a real corpus on
disk, producing a real ZIP and a real ``pack_verdict.json`` — and it does that
for the six situations the gate exists to separate:

  1. mapped        every frame is a shipped keyframe            -> READY
  2. synthetic     one in-span integer nobody decoded           -> NOT READY
  3. forged        an unsigned sidecar claiming that integer    -> NOT READY
  4. edited        a signed sidecar with a line appended        -> NOT READY
  5. attested      a signed sidecar for a real decode           -> READY
  6. mixed_trake   tuple of (attested decode, untouched guess)  -> NOT READY

Cases 1 and 5 are as important as the negatives: a gate that refuses everything
is not a gate. Case 6 is the F-PROV-002 case — one decoded moment must not bless
the rest of the tuple.

The corpus is two keyframes (100 and 200) of one synthetic video, built in a
temporary directory. Frame 150 is in-span and is not a keyframe, which is the
exact shape of *both* a genuine A4 decode and a ``--density`` interpolation —
that ambiguity is why attestation, not arithmetic, is the deciding evidence.

Nothing here touches the real corpus, the real submission, the network, or the
installation's signing key: it signs with a probe-local key passed by env.

Usage::

    .\\.venv\\Scripts\\python.exe scripts\\aic_provenance_probe.py
    .\\.venv\\Scripts\\python.exe scripts\\aic_provenance_probe.py --out runs/provenance_probe.json

Exit 0 only if all six cases land where they must.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.aic.provenance import build_signed_log  # noqa: E402

PACKER = REPO_ROOT / "scripts" / "aic_pack_submission.py"
KEYFRAMES = (100, 200)
#: In-span, not a keyframe. A decode and a --density guess produce the same id.
GAP_FRAME = 150
OTHER_GAP_FRAME = 175
PROBE_KEY = "aic-provenance-probe-key-not-the-installation-key"


def _build_corpus(corpus_dir: Path, video_id: str = "V1") -> None:
    import numpy as np

    from backend.aic.corpus import Corpus, CorpusRow, save_corpus

    rows = [
        CorpusRow(row=i, video_id=video_id, n=i + 1, frame_idx=f, pts_time=f / 25.0, shot_id=i)
        for i, f in enumerate(KEYFRAMES)
    ]
    save_corpus(
        Corpus(features=np.zeros((len(rows), 512), dtype=np.float32), rows=rows), corpus_dir
    )


def _write_ranked(path: Path, query_id: str, frames: list[list[int]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["query_id", "rank", "video_id", "frame_id", "answer_text"])
        for rank, tuple_frames in enumerate(frames, start=1):
            writer.writerow([query_id, rank, "V1", ",".join(str(f) for f in tuple_frames), ""])


def _write_manifest(path: Path, query_id: str, qtype: str, n_events: int | None = None) -> None:
    entry: dict = {"query_id": query_id, "type": qtype}
    if n_events is not None:
        entry["n_events"] = n_events
    path.write_text(json.dumps(entry) + "\n", encoding="utf-8")


def _child_env(manifest: Path) -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env["AIC_PROVENANCE_KEY"] = PROBE_KEY
    env["AIC_OFFICIAL_MANIFEST"] = str(manifest)
    env["AIC_EXPECTED_QUERIES"] = "1"
    return env


def _run_case(
    work: Path,
    name: str,
    *,
    frames: list[list[int]],
    qtype: str = "kis",
    n_events: int | None = None,
    sidecar: dict | None = None,
    expect_ready: bool,
) -> dict:
    """Pack one submission and report what the gate said about it."""
    case_dir = work / name
    case_dir.mkdir(parents=True)
    corpus_dir = case_dir / "corpus"
    _build_corpus(corpus_dir)

    query_id = "t1" if qtype == "trake" else "q101"
    ranked = case_dir / "ranked.csv"
    _write_ranked(ranked, query_id, frames)
    manifest = case_dir / "manifest.jsonl"
    _write_manifest(manifest, query_id, qtype, n_events)
    out_dir = case_dir / "pack"

    argv = [
        sys.executable,
        str(PACKER),
        str(ranked),
        "--manifest",
        str(manifest),
        "--out-dir",
        str(out_dir),
        "--zip",
        str(out_dir / "submission.zip"),
        "--corpus-dir",
        str(corpus_dir),
    ]
    if sidecar is not None:
        log = case_dir / "decoded.json"
        log.write_text(json.dumps(sidecar, indent=2), encoding="utf-8")
        argv += ["--allow-decoded-frames", "--decoded-frames-log", str(log)]

    t0 = time.monotonic()
    proc = subprocess.run(
        argv, capture_output=True, text=True, cwd=REPO_ROOT, env=_child_env(manifest)
    )
    elapsed = round(time.monotonic() - t0, 2)

    verdict_path = out_dir / "pack_verdict.json"
    verdict = json.loads(verdict_path.read_text(encoding="utf-8")) if verdict_path.is_file() else {}
    upload_ready = bool(verdict.get("upload_ready"))
    zips = sorted(p.name for p in out_dir.glob("*.zip")) if out_dir.is_dir() else []

    return {
        "case": name,
        "expect_upload_ready": expect_ready,
        "upload_ready": upload_ready,
        "ok": upload_ready == expect_ready,
        "returncode": proc.returncode,
        # Everything the OLD gate looked at, so a NOT-READY case can be shown to
        # be refused *by provenance* and not by some unrelated defect.
        "validator_valid": verdict.get("validator_valid"),
        "coverage_ok": verdict.get("coverage_ok"),
        "manifest_is_official": verdict.get("manifest_is_official"),
        "provenance_checked": verdict.get("provenance_checked"),
        "provenance_valid": verdict.get("provenance_valid"),
        "provenance_errors": [e.get("message", "") for e in verdict.get("provenance_errors", [])][
            :3
        ],
        "zip_files": zips,
        "seconds": elapsed,
    }


def run_probe(work: Path) -> list[dict]:
    os.environ["AIC_PROVENANCE_KEY"] = PROBE_KEY  # sign with the same key the child verifies with

    signed_gap = build_signed_log([("V1", GAP_FRAME)])
    edited = build_signed_log([("V1", GAP_FRAME)])
    edited["decoded_frames"].append(["V1", OTHER_GAP_FRAME])  # a frame nobody decoded
    forged = {"decoded_frames": [["V1", GAP_FRAME]]}  # the old unsigned shape, hand-written

    cases = [
        # 1. The good case. Complete against the official manifest, every frame
        #    a shipped keyframe.
        dict(name="mapped", frames=[[KEYFRAMES[0]], [KEYFRAMES[1]]], expect_ready=True),
        # 2. F-PROV-001: identical in every respect the old gate could see.
        dict(name="synthetic", frames=[[KEYFRAMES[0]], [GAP_FRAME]], expect_ready=False),
        # 3. The sidecar is the client's claim, so it must not be believable on
        #    its own. An unsigned file is refused rather than read.
        dict(
            name="forged",
            frames=[[KEYFRAMES[0]], [GAP_FRAME]],
            sidecar=forged,
            expect_ready=False,
        ),
        # 4. Signed, then edited: the signature must break, and a broken
        #    signature must not degrade to "nothing was decoded, carry on".
        dict(
            name="edited",
            frames=[[KEYFRAMES[0]], [OTHER_GAP_FRAME]],
            sidecar=edited,
            expect_ready=False,
        ),
        # 5. The accept path: this frame really was decoded server-side, and the
        #    sidecar the export wrote verifies.
        dict(
            name="attested",
            frames=[[KEYFRAMES[0]], [GAP_FRAME]],
            sidecar=signed_gap,
            expect_ready=True,
        ),
        # 6. F-PROV-002: one decoded moment, one untouched guess, one tuple.
        dict(
            name="mixed_trake",
            frames=[[GAP_FRAME, OTHER_GAP_FRAME]],
            qtype="trake",
            n_events=2,
            sidecar=signed_gap,
            expect_ready=False,
        ),
    ]

    results = []
    for case in cases:
        result = _run_case(work, **case)
        flag = "OK " if result["ok"] else "BAD"
        print(
            f"  [{flag}] {result['case']:<12} upload_ready={str(result['upload_ready']):<5} "
            f"(expected {str(result['expect_upload_ready']):<5}) "
            f"provenance_valid={result['provenance_valid']} "
            f"validator_valid={result['validator_valid']} "
            f"coverage_ok={result['coverage_ok']} {result['seconds']}s"
        )
        if result["provenance_errors"]:
            print(f"        why: {result['provenance_errors'][0]}")
        results.append(result)
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", help="write the full result as JSON here")
    parser.add_argument("--keep", action="store_true", help="keep the temporary work dir")
    args = parser.parse_args(argv)

    work = Path(tempfile.mkdtemp(prefix="aic_prov_probe_"))
    print(f"frame-provenance probe, work dir {work}")
    try:
        results = run_probe(work)
    finally:
        if args.keep:
            print(f"kept {work}")
        else:
            shutil.rmtree(work, ignore_errors=True)

    failed = [r for r in results if not r["ok"]]
    payload = {
        "cases": results,
        "passed": len(results) - len(failed),
        "total": len(results),
        "ok": not failed,
    }
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {out}")

    if failed:
        print(f"FAIL: {len(failed)} of {len(results)} case(s) landed on the wrong side of the gate")
        return 1
    print(f"PASS: all {len(results)} cases landed where they must")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
