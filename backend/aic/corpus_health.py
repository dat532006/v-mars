"""Cached filesystem readiness checks; no encoder, retrieval, or feature-matrix copy."""

from __future__ import annotations

import hashlib
import json
import math
import re
from functools import lru_cache
from pathlib import Path

import numpy as np

from backend.aic.corpus import CORPUS_SCHEMA_VERSION
from backend.aic.official import sha256_file
from backend.aic.service import official_corpus_dir


@lru_cache(maxsize=8)
def _validate(root: str, stamps: tuple) -> int:
    path = Path(root)
    meta = json.loads((path / "meta.json").read_text(encoding="utf-8"))
    if not isinstance(meta, dict) or meta.get("schema_version") != CORPUS_SCHEMA_VERSION:
        raise ValueError("invalid corpus schema_version in meta.json")
    raw = (path / "rows.jsonl").read_bytes()
    if hashlib.sha256(raw).hexdigest() != meta.get("rows_sha256"):
        raise ValueError("rows.jsonl hash differs from meta.json")
    seen = set()
    count = 0
    for line in raw.decode("utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError(f"corpus row {count} must be a JSON object")
        identity = (row["video_id"], row["n"])
        if (
            row["row"] != count
            or identity in seen
            or not re.fullmatch(r"L\d+_V\d+", row["video_id"])
            or row["n"] < 1
            or row["frame_idx"] < 0
            or not math.isfinite(row["pts_time"])
            or row["shot_id"] < 0
        ):
            raise ValueError(f"invalid corpus row identity/structure at row {count}")
        seen.add(identity)
        count += 1
    features = np.load(path / "features.npy", mmap_mode="r", allow_pickle=False)
    try:
        if count == 0 or features.ndim != 2 or features.shape != (count, meta.get("dim")):
            raise ValueError("features.npy shape does not match rows.jsonl/meta.json")
        if meta.get("n_rows") != count:
            raise ValueError("meta.json row count differs from rows.jsonl")
    finally:
        del features
    if sha256_file(path / "features.npy") != meta.get("features_sha256"):
        raise ValueError("features.npy hash differs from meta.json")
    return count


def official_corpus_health() -> dict:
    raw = official_corpus_dir()
    result = {"status": "INVALID", "corpus_dir": raw, "message": "", "rows": 0}
    try:
        if re.fullmatch(r"arm\d+", raw, re.IGNORECASE):
            raise ValueError(
                "AIC_OFFICIAL_CORPUS expects a filesystem corpus root, not an arm name"
            )
        path = Path(raw).resolve()
        stamps = []
        for name in ("rows.jsonl", "meta.json", "features.npy"):
            item = path / name
            if not item.is_file():
                raise ValueError(f"AIC_OFFICIAL_CORPUS missing {name}: {item}")
            stat = item.stat()
            stamps.append((stat.st_size, stat.st_mtime_ns))
        result["rows"] = _validate(str(path), tuple(stamps))
        result.update(status="READY", message="OFFICIAL_CORPUS=READY")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        result["message"] = f"OFFICIAL_CORPUS=INVALID: {exc}"
    return result
