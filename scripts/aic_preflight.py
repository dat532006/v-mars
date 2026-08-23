"""Fail-closed contest startup checks for the AIC operator path.

This script is intentionally read-only with one exception: an isolated temporary
directory under ``runs/aic_preflight`` is used for a one-row export/ZIP smoke and
removed immediately. It never opens or mutates a workspace.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from backend.aic.query_manifest import build_query_manifest  # noqa: E402
from backend.aic.scoring import KISAnswer  # noqa: E402
from backend.aic.service import DEFAULT_SO400M_CORPUS_DIR  # noqa: E402
from backend.aic.submission import (  # noqa: E402
    export_answers_aic_official,
    export_answers_aic_ranked_csv,
)
from scripts.validate_submission import validate_aic_ranked_csv  # noqa: E402


@dataclass(frozen=True)
class Check:
    name: str
    ok: bool
    detail: str


def _jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"line {line_no} is not JSON: {exc.msg}") from exc
        if not isinstance(row, dict):
            raise ValueError(f"line {line_no} is not an object")
        rows.append(row)
    if not rows:
        raise ValueError("file has no JSONL rows")
    return rows


def _manifest_check(query_dir: Path, manifest_path: Path) -> tuple[Check, list[dict]]:
    if not manifest_path.is_file():
        return Check("official manifest", False, "AIC_OFFICIAL_MANIFEST is missing/not a file"), []
    try:
        manifest = _jsonl(manifest_path)
        current = build_query_manifest(query_dir)
        by_id = {str(row.get("query_id", "")): row for row in manifest}
        current_by_id = {str(row["query_id"]): row for row in current}
        if "" in by_id or len(by_id) != len(manifest):
            raise ValueError("query_id is empty or duplicated")
        if set(by_id) != set(current_by_id):
            missing = sorted(set(current_by_id) - set(by_id))
            extra = sorted(set(by_id) - set(current_by_id))
            raise ValueError(f"query id mismatch (missing={missing[:2]}, extra={extra[:2]})")
        for query_id, source in current_by_id.items():
            row = by_id[query_id]
            if row.get("type") != source.get("type"):
                raise ValueError(f"{query_id}: type differs from current BTC package")
            if row.get("source_package_sha256") != source.get("source_package_sha256"):
                raise ValueError(f"{query_id}: manifest package identity does not match BTC files")
            if row.get("type") == "trake":
                resolved = row.get("n_events")
                if not isinstance(resolved, int) or resolved < 1:
                    raise ValueError(f"{query_id}: TRAKE n_events policy is unresolved")
                if row.get("n_events_status") == "unresolved":
                    raise ValueError(f"{query_id}: TRAKE n_events_status is unresolved")
        return Check(
            "official manifest", True, f"{len(manifest)} rows; ids/types/package match"
        ), manifest
    except (OSError, ValueError) as exc:
        return Check("official manifest", False, str(exc)), []


def _queries_en_check(path: Path, manifest: list[dict]) -> Check:
    if not path.is_file():
        return Check("query EN", False, "set --queries-jsonl or AIC_QUERIES_JSONL")
    try:
        rows = _jsonl(path)
        by_id = {str(row.get("id") or row.get("query_id") or ""): row for row in rows}
        required = {str(row["query_id"]): str(row["type"]) for row in manifest}
        if set(by_id) != set(required):
            raise ValueError("translated query ids do not equal the official manifest")
        missing = [
            query_id
            for query_id in required
            if not str(by_id[query_id].get("query_en", "")).strip()
        ]
        if missing:
            raise ValueError(f"{len(missing)} required query_en value(s) are empty: {missing[:3]}")
        trake_missing = [
            query_id
            for query_id, query_type in required.items()
            if query_type == "trake" and not by_id[query_id].get("events_en")
        ]
        if trake_missing:
            raise ValueError(f"TRAKE events_en is empty: {trake_missing[:3]}")
        return Check("query EN", True, f"{len(required)}/{len(required)} query_en ready")
    except (OSError, ValueError) as exc:
        return Check("query EN", False, str(exc))


def _corpus_checks(
    corpus_dir: Path, keyframe_root: Path
) -> tuple[list[Check], tuple[str, int] | None]:
    meta_path = corpus_dir / "meta.json"
    rows_path = corpus_dir / "rows.jsonl"
    if not meta_path.is_file() or not rows_path.is_file():
        return [Check("corpus", False, "corpus meta.json/rows.jsonl is missing")], None
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        n_rows = int(meta["n_rows"])
        n_shots = int(meta["n_shots"])
        if n_rows < 1:
            raise ValueError("n_rows must be positive")
        ratio = n_shots / n_rows
        corpus_check = Check(
            "corpus",
            0.40 <= ratio <= 0.50,
            f"n_rows={n_rows}, n_shots={n_shots}, ratio={ratio:.4f}",
        )
        videos: set[str] = set()
        first: tuple[str, int] | None = None
        counted = 0
        for row in _jsonl(rows_path):
            video_id = str(row.get("video_id", ""))
            frame_idx = int(row.get("frame_idx"))
            if not video_id:
                raise ValueError("corpus row has empty video_id")
            videos.add(video_id)
            counted += 1
            first = first or (video_id, frame_idx)
        if counted != n_rows:
            raise ValueError(f"meta n_rows={n_rows}, rows.jsonl has {counted}")
        if not keyframe_root.is_dir():
            keyframe_check = Check("keyframes", False, "configured keyframe root is missing")
        else:
            missing = [
                video_id for video_id in sorted(videos) if not (keyframe_root / video_id).is_dir()
            ]
            keyframe_check = Check(
                "keyframes",
                not missing,
                f"{len(videos) - len(missing)}/{len(videos)} corpus video directories present"
                + (f"; missing {missing[:3]}" if missing else ""),
            )
        return [corpus_check, keyframe_check], first
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        return [Check("corpus", False, f"invalid corpus authority: {exc}")], None


def _pack_smoke(scratch_root: Path, sample: tuple[str, int] | None) -> Check:
    if sample is None:
        return Check("export/pack smoke", False, "no authoritative corpus row is available")
    scratch_root.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(prefix="smoke-", dir=scratch_root) as tmp:
            root = Path(tmp)
            query_id = "query-preflight-1-kis"
            answers = {query_id: [KISAnswer(sample[0], sample[1])]}
            ranked = export_answers_aic_ranked_csv(answers, root / "reviewed_ranked.csv")
            report = validate_aic_ranked_csv(
                str(ranked), manifest={query_id: {"query_id": query_id, "type": "kis"}}
            )
            if not report.get("valid"):
                raise ValueError(f"ranked validator rejected smoke: {report.get('errors', [])[:1]}")
            archive = root / "submission.zip"
            export_answers_aic_official(
                answers,
                {query_id: "kis"},
                root / "official",
                filenames={query_id: "query-preflight-1-kis.csv"},
                zip_path=archive,
            )
            with zipfile.ZipFile(archive) as package:
                names = package.namelist()
            if names != ["submission/query-preflight-1-kis.csv"]:
                raise ValueError(f"unexpected ZIP members: {names}")
        return Check("export/pack smoke", True, "1 query x 1 mapped row; validator + ZIP PASS")
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        return Check("export/pack smoke", False, str(exc))


def run_preflight(
    *,
    env: Mapping[str, str],
    queries_jsonl: Path,
    corpus_dir: Path,
    keyframe_root: Path,
    scratch_root: Path,
) -> list[Check]:
    raw_query_dir = env.get("AIC_BTC_QUERY_FILES", "").strip()
    query_dir = Path(raw_query_dir) if raw_query_dir else Path()
    if not raw_query_dir or not query_dir.is_dir() or not list(query_dir.glob("query-*.txt")):
        return [Check("BTC query source", False, "AIC_BTC_QUERY_FILES is unset/invalid/empty")]
    checks = [Check("BTC query source", True, "configured directory contains query-*.txt")]

    raw_manifest = env.get("AIC_OFFICIAL_MANIFEST", "").strip()
    if not raw_manifest:
        checks.append(Check("official manifest", False, "AIC_OFFICIAL_MANIFEST is unset"))
        return checks
    manifest_check, manifest = _manifest_check(query_dir, Path(raw_manifest))
    checks.append(manifest_check)
    if not manifest_check.ok:
        return checks

    expected_raw = env.get("AIC_EXPECTED_QUERIES", "").strip()
    if expected_raw:
        try:
            expected = int(expected_raw)
            ok = expected == len(manifest)
        except ValueError:
            expected, ok = -1, False
        checks.append(
            Check("expected count", ok, f"configured={expected_raw}; manifest={len(manifest)}")
        )
    else:
        checks.append(Check("expected count", True, f"derived from manifest: {len(manifest)}"))

    checks.append(_queries_en_check(queries_jsonl, manifest))
    corpus_checks, sample = _corpus_checks(corpus_dir, keyframe_root)
    checks.extend(corpus_checks)
    checks.append(_pack_smoke(scratch_root, sample))
    return checks


def main() -> int:
    parser = argparse.ArgumentParser(description="fail-closed AIC contest preflight")
    parser.add_argument("--queries-jsonl", default=os.environ.get("AIC_QUERIES_JSONL", ""))
    parser.add_argument(
        "--corpus-dir",
        default=os.environ.get("AIC_OFFICIAL_CORPUS", "") or DEFAULT_SO400M_CORPUS_DIR,
    )
    parser.add_argument(
        "--keyframe-dir",
        default=os.environ.get("AIC_KEYFRAME_DIR", "") or "data/keyframes",
    )
    parser.add_argument("--scratch-root", default="runs/aic_preflight")
    args = parser.parse_args()
    checks = run_preflight(
        env=os.environ,
        queries_jsonl=Path(args.queries_jsonl) if args.queries_jsonl else Path(),
        corpus_dir=Path(args.corpus_dir),
        keyframe_root=Path(args.keyframe_dir),
        scratch_root=Path(args.scratch_root),
    )
    print("CHECK | STATUS | DETAIL")
    print("--- | --- | ---")
    for check in checks:
        print(f"{check.name} | {'GREEN' if check.ok else 'RED'} | {check.detail}")
    return 0 if checks and all(check.ok for check in checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
