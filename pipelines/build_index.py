"""Build a FAISS IndexFlatIP index from OpenCLIP embeddings.

Usage:
    py pipelines/build_index.py
    py pipelines/build_index.py --embeddings data/embeddings/openclip/all_embeddings.npy
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import time
from pathlib import Path
from typing import Any

import numpy as np

logger = logging.getLogger("vmars.index")


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description="Build FAISS index for V-MARS embeddings")
    parser.add_argument(
        "--embeddings",
        default="data/embeddings/openclip/all_embeddings.npy",
        help="Combined embeddings .npy path",
    )
    parser.add_argument(
        "--metadata",
        default="data/embeddings/openclip/frame_metadata.json",
        help="Frame metadata JSON path",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Output FAISS index path. Defaults to data/indexes/openclip_sample_v001_<version>.faiss",
    )
    parser.add_argument(
        "--manifest",
        default=None,
        help="Output index manifest path",
    )
    parser.add_argument(
        "--version",
        default="v001",
        help="Index artifact version used when --output is not provided, e.g. v002",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Allow replacing an existing FAISS index or manifest",
    )
    parser.add_argument(
        "--skip-normalize",
        action="store_true",
        help="Do not L2-normalize embeddings before adding to IndexFlatIP",
    )
    return parser.parse_args()


def setup_logging() -> None:
    """Configure console logging."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


def validate_version_suffix(version: str) -> str:
    """Validate a filesystem-safe artifact version suffix."""
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", version):
        raise ValueError(
            "Version may only contain letters, numbers, underscore, dash, and dot"
        )
    return version


def resolve_output_paths(args: argparse.Namespace) -> tuple[Path, Path, str]:
    """Resolve index and manifest output paths from CLI args."""
    version = validate_version_suffix(args.version)
    output_path = (
        Path(args.output)
        if args.output
        else Path(f"data/indexes/openclip_sample_v001_{version}.faiss")
    )
    manifest_path = (
        Path(args.manifest)
        if args.manifest
        else output_path.with_name(f"{output_path.stem}_manifest.json")
    )
    return output_path, manifest_path, version


def ensure_artifacts_can_be_written(paths: list[Path], overwrite: bool) -> None:
    """Refuse to overwrite index artifacts unless explicitly allowed."""
    existing = [path for path in paths if path.exists()]
    if not existing or overwrite:
        return

    joined = ", ".join(str(path) for path in existing)
    raise FileExistsError(
        "Refusing to overwrite existing FAISS artifact(s): "
        f"{joined}. Use --overwrite to replace them, or --version vNNN to write a new version."
    )


def load_metadata(path: Path) -> list[dict[str, Any]]:
    """Load frame metadata JSON."""
    if not path.exists():
        raise FileNotFoundError(f"Metadata file not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError(f"Metadata must be a list: {path}")
    return data


def load_embeddings(path: Path) -> np.ndarray:
    """Load and validate embeddings."""
    if not path.exists():
        raise FileNotFoundError(f"Embeddings file not found: {path}")
    embeddings = np.load(path).astype("float32")
    if embeddings.ndim != 2:
        raise ValueError(f"Embeddings must be 2D, got shape {embeddings.shape}")
    if embeddings.shape[0] == 0:
        raise ValueError("Embeddings array is empty")
    return embeddings


def normalize_rows(embeddings: np.ndarray) -> np.ndarray:
    """L2-normalize rows for cosine similarity via inner product."""
    norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
    zero_rows = np.where(norms.squeeze(-1) == 0)[0]
    if len(zero_rows) > 0:
        raise ValueError(f"Found {len(zero_rows)} zero-vector embeddings")
    return (embeddings / np.maximum(norms, 1e-12)).astype("float32")


def main() -> None:
    """CLI entrypoint."""
    setup_logging()
    args = parse_args()
    start = time.time()

    embeddings_path = Path(args.embeddings)
    metadata_path = Path(args.metadata)
    output_path, manifest_path, version = resolve_output_paths(args)
    ensure_artifacts_can_be_written([output_path, manifest_path], args.overwrite)

    embeddings = load_embeddings(embeddings_path)
    metadata = load_metadata(metadata_path)
    if len(metadata) != embeddings.shape[0]:
        raise ValueError(
            "Metadata length mismatch: "
            f"{len(metadata)} records for {embeddings.shape[0]} embeddings"
        )

    if not args.skip_normalize:
        embeddings = normalize_rows(embeddings)

    import faiss

    index = faiss.IndexFlatIP(embeddings.shape[1])
    index.add(embeddings)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(output_path))

    manifest = {
        "index_type": "IndexFlatIP",
        "version": version,
        "embeddings": str(embeddings_path),
        "metadata": str(metadata_path),
        "output": str(output_path),
        "ntotal": int(index.ntotal),
        "dim": int(index.d),
        "normalized": not args.skip_normalize,
        "elapsed_seconds": round(time.time() - start, 3),
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    logger.info("Built FAISS index: %s", output_path)
    logger.info("Vectors: %d, dim: %d", index.ntotal, index.d)
    logger.info("Manifest: %s", manifest_path)


if __name__ == "__main__":
    main()
