"""Shared evidence primitives for the pre-T3.2 handoff: provenance, the 7/18
split, and a canonical ranked-CSV projection.

Three facts kept drifting because each script re-derived them:

1. **Git state.** ``aic_arm_raw.py`` asked ``git status --porcelain`` without
   ``--untracked-files=no``, so a tree holding another lane's run directories
   recorded ``git_dirty=true`` forever -- which is the same as recording
   nothing. ``runs/arm_sweep/fused_reshot_baseline/RUN.json`` carries exactly
   that: ``git_commit=85c2d20``, ``git_dirty=true``, and an ``argv`` naming
   ``--chunking-profile``, an option only committed six minutes later in
   ``a336a73``. The commit it names cannot reproduce it and the dirty flag does
   not say so.

2. **Which questions need OCR.** ``PlanSauDot1.md`` section 7.4 writes the
   trigger with a bare ``ghi``; applied to the real 25 that yields 8, not 7 --
   q13's ``ghi`` sits inside "dùng máy quay ghi hình", to film rather than to
   write. ``aic_make_benchmark.py`` already fixed this and stamped the verdict
   into ``benchmark_r1.jsonl`` as the ``text_on_screen`` capability, and
   ``aic_bench.classify()`` already reads it. Extracting the predicate here
   stops a fourth copy from being written with the bare ``ghi`` again.

3. **What "the same ranking" means in bytes.** ``aic_arm_raw.py`` writes
   ``ranked.csv`` as utf-8-**sig** while ``backend/aic/submission.py`` writes
   plain utf-8, ``csv`` emits CRLF, and ``answer_text`` is filled in later by
   review. Hashing those files directly compares three things that are not the
   ranking. :func:`canonical_ranked_lines` projects away all three.

Lane B owns this file. It imports from ``backend/`` and never modifies it.
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.aic.official import sha256_file  # noqa: E402

#: The capability tag that marks a question as needing on-screen text. Owned by
#: ``scripts/aic_make_benchmark.py``; read here, never re-derived from prose.
TEXT_ON_SCREEN = "text_on_screen"

#: Environment that changes what the operator route returns. Recorded by value,
#: including when unset, because "unset" is a configuration too: a run that does
#: not say which corpus it diversified against cannot be re-run.
TRACKED_ENV = (
    "AIC_DIVERSIFY",
    "AIC_OFFICIAL_CORPUS",
    "AIC_CENTER_MAX_RANK",
    "AIC_MAPPED_ONLY",
)


# --------------------------------------------------------------------------- #
# Provenance
# --------------------------------------------------------------------------- #
def git_state(cwd: Path | None = None) -> tuple[str | None, bool | None]:
    """``(commit, dirty)`` for the tree that is producing an artifact.

    ``dirty`` counts **tracked** modifications only. The question the field
    answers is "does the recorded commit describe the code that produced this",
    and untracked scratch files do not bear on it.

    Returns ``(None, None)`` when git cannot answer, so a caller can record
    "unknown" rather than a confident wrong value.
    """
    root = str(cwd or ROOT)
    try:
        head = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=30,
        )
        status = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=no"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return None, None
    if head.returncode != 0 or status.returncode != 0:
        return None, None
    return head.stdout.strip(), bool(status.stdout.strip())


class DirtyTreeError(RuntimeError):
    """A baseline was asked for from a tree whose tracked files are modified."""


def require_clean_tree(cwd: Path | None = None) -> str:
    """Return HEAD, or raise if the tree is dirty or git cannot answer.

    This is what turns ``git_dirty=false`` from a note into a guarantee. A run
    that fails closed here is worth more than one that records the flag and
    ships anyway -- the historical baseline did the latter and is not replayable.
    """
    commit, dirty = git_state(cwd)
    if commit is None:
        raise DirtyTreeError("git could not report HEAD; refusing to claim a clean baseline")
    if dirty:
        raise DirtyTreeError(
            f"tracked files are modified at {commit[:7]}; commit or stash before a baseline run"
        )
    return commit


def effective_env(environ: dict[str, str] | None = None) -> dict[str, str | None]:
    """Value of every route-affecting variable, ``None`` where unset."""
    env = os.environ if environ is None else environ
    return {name: env.get(name) for name in TRACKED_ENV}


def corpus_identity(corpus_dir: Path | str) -> dict:
    """Identity of the bytes behind a corpus path, re-hashed from disk.

    ``backend/aic/corpus.py`` already verifies ``rows_sha256``/
    ``features_sha256`` fail-closed on load, but ``load_corpus`` discards the
    meta dict, so nothing downstream can record *which* corpus a number came
    from. A path is not an identity: ``data/aic_corpus_so400m_reshot`` and
    ``data/aic_corpus_so400m_parity`` share a ``features_sha256`` and differ
    only in shot grouping (51 642 vs 80 776), and ``data/*`` is gitignored, so
    git pins the string constant and nothing behind it.

    ``rows_sha256_actual`` is measured here rather than copied from
    ``meta.json``; ``meta_matches_bytes`` says whether the two agree.
    """
    corpus_dir = Path(corpus_dir)
    meta_path = corpus_dir / "meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    rows_actual = sha256_file(corpus_dir / "rows.jsonl")
    record = {
        "corpus_dir": corpus_dir.as_posix(),
        "n_rows": meta.get("n_rows"),
        "n_shots": meta.get("n_shots"),
        "n_videos": meta.get("n_videos"),
        "embed_space": meta.get("embed_space"),
        "model_name": meta.get("model_name"),
        "rows_sha256": meta.get("rows_sha256"),
        "features_sha256": meta.get("features_sha256"),
        "rows_sha256_actual": rows_actual,
    }
    record["meta_matches_bytes"] = record["rows_sha256"] == rows_actual

    # meta.json agreeing with its own bytes says the corpus is intact, not that
    # it is the right granularity. A corpus built before its space was calibrated
    # is perfectly self-consistent and still wrong -- which is how a lock came to
    # be taken on the 51 642-shot so400m build after the 0.883 threshold (-> 80 776)
    # had already been committed.
    from backend.aic.corpus import expected_shots_for

    expected = expected_shots_for(record["embed_space"] or "", record["n_rows"] or 0)
    record["expected_shots_calibrated"] = expected
    record["shot_granularity_ok"] = expected is None or record["n_shots"] == expected
    return record


def git_blob_sha256(path: Path | str, *, cwd: Path | None = None) -> str | None:
    """sha256 of the **committed** bytes of ``path`` at HEAD, or ``None``.

    The working-tree hash and the committed hash are different numbers whenever
    a checkout applies EOL conversion, and only the second is a property of the
    commit. Recording just the first produced a baseline whose ``inputs`` could
    not be reproduced from the commit it pinned: the audit found two of three
    inputs matching neither the blob at that commit nor a fresh checkout of it,
    only the one stale working tree the run happened to execute in.

    Recording both makes the discrepancy visible in the artifact instead of
    leaving a later reader to discover it.
    """
    root = str(cwd or ROOT)
    try:
        rel = Path(path).resolve().relative_to(Path(root).resolve()).as_posix()
        blob = subprocess.run(
            ["git", "show", f"HEAD:{rel}"],
            cwd=root,
            capture_output=True,
        )
        if blob.returncode != 0:
            return None
        return hashlib.sha256(blob.stdout).hexdigest()
    except (OSError, ValueError):
        return None


def provenance_record(argv: list[str], *, inputs: dict[str, Path], label: str = "") -> dict:
    """``{git, env, argv, inputs{name: {path, sha256, blob_sha256, bytes}}}``.

    Every input is hashed twice: ``sha256`` over the bytes actually read, and
    ``blob_sha256`` over the committed bytes at HEAD. A run that records its
    inputs by path alone can be replayed against different bytes and report the
    same provenance; a run that records only the working-tree hash cannot be
    reproduced from its own commit when EOL conversion is in play.
    """
    commit, dirty = git_state()
    hashed = {}
    for name, path in inputs.items():
        path = Path(path)
        on_disk = sha256_file(path) if path.is_file() else None
        blob = git_blob_sha256(path) if path.is_file() else None
        hashed[name] = {
            "path": path.as_posix(),
            "sha256": on_disk,
            "blob_sha256": blob,
            "matches_commit": (blob is not None and on_disk == blob),
            "bytes": path.stat().st_size if path.is_file() else None,
        }
    return {
        "label": label,
        "git_commit": commit,
        "git_dirty": dirty,
        "env": effective_env(),
        "argv": list(argv),
        "inputs": hashed,
    }


def write_hashes_txt(
    out_path: Path | str, paths: list[Path | str], *, root: Path | None = None
) -> Path:
    """``sha256sum``-checkable lines, matching ``runs/EVIDENCE_SHA256.txt``.

    BSD-tag form (``<hex> *<path>``) with repo-relative POSIX paths, so
    ``sha256sum -c`` verifies it from the repo root the same way CI's
    ``aic-evidence`` job verifies the evidence tree.
    """
    root = root or ROOT
    out_path = Path(out_path)
    lines = []
    for path in paths:
        path = Path(path)
        rel = path.resolve().relative_to(root.resolve()).as_posix()
        lines.append(f"{sha256_file(path)} *{rel}")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return out_path


# --------------------------------------------------------------------------- #
# The 7 / 18 split
# --------------------------------------------------------------------------- #
def is_text_bearing(bench_row: dict) -> bool:
    """Whether the OCR channel is specified to fire on this question."""
    return TEXT_ON_SCREEN in (bench_row.get("capability") or [])


def split_by_capability(bench_rows: list[dict]) -> tuple[list[str], list[str]]:
    """``(text_bearing_ids, control_ids)`` in benchmark order.

    Derived from the ``capability`` tag, never from a hand-kept list: a literal
    would drift from the tagger the moment either is edited, and the same
    trigger is what gates the channel itself.
    """
    text, control = [], []
    for row in bench_rows:
        (text if is_text_bearing(row) else control).append(row["query_id"])
    return text, control


# --------------------------------------------------------------------------- #
# Canonical ranked projection
# --------------------------------------------------------------------------- #
class RankedFormatError(ValueError):
    """A ranked CSV cannot be canonicalised, so no gate may run on it."""


def _canonical_frame_id(raw: str) -> str:
    """``" 06695 , 6820 "`` -> ``"6695,6820"``.

    TRAKE answers carry every event frame in one cell. Normalising the integers
    absorbs padding and spacing without collapsing the tuple, which is part of
    the answer.
    """
    parts = [part.strip() for part in raw.split(",")]
    parts = [part for part in parts if part]
    if not parts:
        raise RankedFormatError(f"empty frame_id: {raw!r}")
    try:
        return ",".join(str(int(part)) for part in parts)
    except ValueError as exc:
        raise RankedFormatError(f"non-integer frame_id: {raw!r}") from exc


def read_ranked_rows(ranked_csv: Path | str) -> dict[str, list[tuple[int, str, str]]]:
    """``{query_id: [(rank, video_id, canonical_frame_id), …]}``, rank-sorted.

    Read as utf-8-sig so both BOM conventions land the same. ``answer_text`` is
    dropped here -- it is filled in by review and is not a retrieval output.

    Split out from :func:`canonical_ranked_lines` so the production-order
    channel can re-order the rows before they are hashed without re-writing the
    parsing (and re-introducing the BOM asymmetry it exists to absorb).
    """
    ranked_csv = Path(ranked_csv)
    by_query: dict[str, list[tuple[int, str, str]]] = {}
    with ranked_csv.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = {"query_id", "rank", "video_id", "frame_id"} - set(reader.fieldnames or [])
        if missing:
            raise RankedFormatError(f"{ranked_csv} lacks columns {sorted(missing)}")
        for row in reader:
            try:
                rank = int((row["rank"] or "").strip())
            except ValueError as exc:
                raise RankedFormatError(f"non-integer rank: {row['rank']!r}") from exc
            frame = _canonical_frame_id(row["frame_id"] or "")
            by_query.setdefault(row["query_id"], []).append(
                (rank, (row["video_id"] or "").strip(), frame)
            )
    for rows in by_query.values():
        rows.sort(key=lambda item: item[0])
    return by_query


def canonical_lines(
    rows_by_query: dict[str, list[tuple[int, str, str]]], query_ids: list[str]
) -> list[str]:
    """Ordering-bearing lines for ``query_ids``, in the order given.

    Ranks are **not** renumbered: a renumbering pass would silently repair a
    dropped row, which is exactly the regression the gate exists to catch.
    """
    lines: list[str] = []
    for qid in query_ids:
        rows = rows_by_query.get(qid)
        if not rows:
            raise RankedFormatError(f"no rows for {qid}")
        ranks = [item[0] for item in rows]
        if ranks != list(range(1, len(ranks) + 1)):
            raise RankedFormatError(
                f"{qid}: ranks are not 1..{len(ranks)} contiguous (got {ranks[:5]}…)"
            )
        for rank, video_id, frame in rows:
            lines.append(f"{qid}\t{rank}\t{video_id}\t{frame}")
    return lines


def canonical_ranked_lines(ranked_csv: Path | str, query_ids: list[str]) -> list[str]:
    """Read a ranked CSV and canonicalise it in one step."""
    return canonical_lines(read_ranked_rows(ranked_csv), query_ids)


def canonical_sha256(lines: list[str]) -> str:
    """sha256 of the canonical byte stream: LF-joined, utf-8, no BOM."""
    payload = ("\n".join(lines) + "\n").encode("utf-8")
    return hashlib.sha256(payload).hexdigest()
