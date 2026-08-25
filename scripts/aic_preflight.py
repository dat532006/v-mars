"""Fail-closed contest startup checks for the AIC operator path.

This script is intentionally read-only with one exception: an isolated temporary
directory under ``runs/aic_preflight`` is used for a one-row export/ZIP smoke and
removed immediately. It never opens or mutates a workspace.
"""

from __future__ import annotations

import argparse
import contextlib
import io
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

from backend.aic import official  # noqa: E402
from backend.aic.corpus import production_shot_ratio  # noqa: E402
from backend.aic.query_manifest import (  # noqa: E402
    MANIFEST_SCHEMA,
    REQUIRED_BTC_TRAKE_AUTHORITY_QUERY_IDS,
    apply_btc_trake_authority_amendments,
    build_query_manifest,
)
from backend.aic.scoring import KISAnswer, QAAnswer, TrakeAnswer  # noqa: E402
from backend.aic.service import DEFAULT_SO400M_CORPUS_DIR  # noqa: E402
from backend.aic.submission import export_answers_aic_ranked_csv  # noqa: E402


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
        manifest = apply_btc_trake_authority_amendments(_jsonl(manifest_path))
        current = build_query_manifest(query_dir)
        by_id = {str(row.get("query_id", "")): row for row in manifest}
        current_by_id = {str(row["query_id"]): row for row in current}
        if "" in by_id or len(by_id) != len(manifest):
            raise ValueError("query_id is empty or duplicated")
        diagnostic = [
            query_id
            for query_id, row in by_id.items()
            if row.get("schema") != MANIFEST_SCHEMA or row.get("official_source_of_truth") is False
        ]
        if diagnostic:
            raise ValueError(
                f"diagnostic/non-official manifest rows cannot authorize preflight: {diagnostic[:3]}"
            )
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
                if query_id in REQUIRED_BTC_TRAKE_AUTHORITY_QUERY_IDS:
                    compared_fields = (
                        "n_events",
                        "n_events_status",
                        "required_frame_id_count",
                        "n_events_authority_amendment_id",
                        "n_events_authority_source",
                        "n_events_authority_received_date",
                    )
                    drift = [
                        field for field in compared_fields if row.get(field) != source.get(field)
                    ]
                    if drift:
                        raise ValueError(
                            f"{query_id}: effective BTC authority differs from current source "
                            f"in {drift}"
                        )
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
        trake_width_mismatch: list[str] = []
        for manifest_row in manifest:
            if manifest_row["type"] != "trake":
                continue
            query_id = str(manifest_row["query_id"])
            expected = manifest_row.get("n_events")
            events_en = by_id[query_id].get("events_en")
            actual = len(events_en) if isinstance(events_en, list) else 0
            if not isinstance(expected, int) or actual != expected:
                trake_width_mismatch.append(f"{query_id}: expected {expected}, got {actual}")
        if trake_width_mismatch:
            raise ValueError(
                "TRAKE events_en cardinality differs from official n_events: "
                + "; ".join(trake_width_mismatch[:3])
            )
        return Check("query EN", True, f"{len(required)}/{len(required)} query_en ready")
    except (OSError, ValueError) as exc:
        return Check("query EN", False, str(exc))


def _corpus_checks(
    corpus_dir: Path, keyframe_root: Path
) -> tuple[list[Check], list[tuple[str, int]]]:
    meta_path = corpus_dir / "meta.json"
    rows_path = corpus_dir / "rows.jsonl"
    if not meta_path.is_file() or not rows_path.is_file():
        return [Check("corpus", False, "corpus meta.json/rows.jsonl is missing")], []
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        n_rows = int(meta["n_rows"])
        n_shots = int(meta["n_shots"])
        if n_rows < 1:
            raise ValueError("n_rows must be positive")
        ratio = production_shot_ratio(n_rows, n_shots)
        corpus_check = Check(
            "corpus",
            True,
            f"n_rows={n_rows}, n_shots={n_shots}, ratio={ratio:.4f}",
        )
        videos: set[str] = set()
        frames_by_video: dict[str, list[tuple[int, int]]] = {}
        counted = 0
        for row in _jsonl(rows_path):
            video_id = str(row.get("video_id", ""))
            frame_idx = int(row.get("frame_idx"))
            if not video_id:
                raise ValueError("corpus row has empty video_id")
            videos.add(video_id)
            counted += 1
            frames_by_video.setdefault(video_id, []).append((int(row.get("n")), frame_idx))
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
        for video_id, frames in frames_by_video.items():
            frames.sort()
            # TRAKE requires strictly increasing frame ids. BTC can map two
            # neighbouring ordinals to the same rounded frame index, so use a
            # monotonic mapped subsequence rather than assuming n implies a
            # unique integer frame.
            monotonic: list[tuple[int, int]] = []
            for item in frames:
                if not monotonic or item[1] > monotonic[-1][1]:
                    monotonic.append(item)
            frames_by_video[video_id] = monotonic
        sample = max(frames_by_video.items(), key=lambda item: len(item[1]))
        return [corpus_check, keyframe_check], [
            (sample[0], frame_idx) for _n, frame_idx in sample[1]
        ]
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        return [Check("corpus", False, f"invalid corpus authority: {exc}")], []


def _pack_smoke(
    scratch_root: Path,
    sample_frames: list[tuple[str, int]],
    *,
    manifest_path: Path,
    manifest: list[dict],
    query_dir: Path,
    corpus_dir: Path,
    official_env: Mapping[str, str],
    expected_ranked_sha256: str | None = None,
) -> Check:
    """Run the canonical CLI packer and inspect its machine-readable verdict."""
    if not sample_frames:
        return Check("export/pack smoke", False, "no authoritative corpus row is available")
    scratch_root.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(prefix="smoke-", dir=scratch_root) as tmp:
            root = Path(tmp)
            answers: dict[str, list[KISAnswer | QAAnswer | TrakeAnswer]] = {}
            for row in manifest:
                query_id = str(row["query_id"])
                query_type = str(row["type"])
                video_id, frame_id = sample_frames[0]
                if query_type == "kis":
                    answer = KISAnswer(video_id, frame_id)
                elif query_type == "qa":
                    answer = QAAnswer(video_id, frame_id, "preflight answer")
                else:
                    n_events = row.get("n_events")
                    if not isinstance(n_events, int) or n_events < 1:
                        raise ValueError(f"{query_id}: TRAKE n_events policy is unresolved")
                    if len(sample_frames) < n_events:
                        raise ValueError(
                            f"{query_id}: corpus sample has {len(sample_frames)} ordered frames, "
                            f"needs {n_events} for TRAKE smoke"
                        )
                    answer = TrakeAnswer(
                        video_id, tuple(frame for _video, frame in sample_frames[:n_events])
                    )
                answers[query_id] = [answer]
            ranked = export_answers_aic_ranked_csv(answers, root / "reviewed_ranked.csv")
            ranked_sha = official.sha256_file(ranked)
            frozen_sha = expected_ranked_sha256 or ranked_sha
            archive = root / "submission.zip"
            out_dir = root / "pack"

            from scripts.aic_pack_submission import main as pack_main

            argv = [
                "aic_pack_submission.py",
                str(ranked),
                "--manifest",
                str(manifest_path),
                "--out-dir",
                str(out_dir),
                "--zip",
                str(archive),
                "--corpus-dir",
                str(corpus_dir),
                "--expect-ranked-sha256",
                frozen_sha,
                "--query-files",
                str(query_dir),
            ]
            pack_env = {
                "AIC_OFFICIAL_MANIFEST": official_env.get(
                    "AIC_OFFICIAL_MANIFEST", str(manifest_path)
                ),
                "AIC_EXPECTED_QUERIES": official_env.get(
                    "AIC_EXPECTED_QUERIES", str(len(manifest))
                ),
                "AIC_OFFICIAL_MANIFEST_SHA256": official_env.get(
                    "AIC_OFFICIAL_MANIFEST_SHA256", ""
                ),
                "AIC_OFFICIAL_CORPUS": str(corpus_dir),
            }
            previous = {key: os.environ.get(key) for key in pack_env}
            original_argv = sys.argv
            stdout, stderr = io.StringIO(), io.StringIO()
            try:
                os.environ.update(pack_env)
                sys.argv = argv
                with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                    try:
                        exit_code = pack_main()
                    except SystemExit as exc:
                        exit_code = int(exc.code) if isinstance(exc.code, int) else 2
                        print(str(exc), file=stderr)
            finally:
                sys.argv = original_argv
                for key, value in previous.items():
                    if value is None:
                        os.environ.pop(key, None)
                    else:
                        os.environ[key] = value
            if exit_code != 0:
                reason = stderr.getvalue().strip().splitlines()
                raise ValueError(
                    f"canonical packer exit {exit_code}: "
                    f"{' | '.join(reason) if reason else 'no detail'}"
                )

            verdict_path = root / "pack_verdict.json"
            if not verdict_path.is_file():
                raise ValueError("canonical packer did not write pack_verdict.json")
            verdict = json.loads(verdict_path.read_text(encoding="utf-8"))
            if not verdict.get("upload_ready"):
                errors = verdict.get("provenance_errors") or verdict.get("validator_errors") or []
                raise ValueError(f"upload_ready=false: {errors[:1]}")
            required = {
                "manifest_is_official": True,
                "coverage_ok": True,
                "validator_valid": True,
                "provenance_checked": True,
                "provenance_valid": True,
                "ranked_sha256": ranked_sha,
                "expect_ranked_sha256": ranked_sha,
            }
            mismatched = {
                key: (expected, verdict.get(key))
                for key, expected in required.items()
                if verdict.get(key) != expected
            }
            if mismatched:
                raise ValueError(f"pack verdict mismatch: {mismatched}")
            if verdict.get("manifest_sha256") != official.sha256_file(manifest_path):
                raise ValueError("pack verdict manifest SHA does not match official manifest bytes")
            with zipfile.ZipFile(archive) as package:
                names = sorted(package.namelist())
            expected_names = sorted(
                f"submission/{Path(str(row['source_filename'])).with_suffix('.csv').name}"
                for row in manifest
            )
            if names != expected_names:
                raise ValueError(
                    f"manifest/pack correspondence failed: {names} != {expected_names}"
                )
        return Check(
            "export/pack smoke",
            True,
            f"upload_ready=true; {len(manifest)} manifest query(s); identity/provenance/"
            "reviewed SHA/ZIP members verified",
        )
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
    corpus_checks, sample_frames = _corpus_checks(corpus_dir, keyframe_root)
    checks.extend(corpus_checks)
    if all(check.ok for check in corpus_checks):
        checks.append(
            _pack_smoke(
                scratch_root,
                sample_frames,
                manifest_path=Path(raw_manifest),
                manifest=manifest,
                query_dir=query_dir,
                corpus_dir=corpus_dir,
                official_env=env,
            )
        )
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
