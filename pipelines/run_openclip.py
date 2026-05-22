"""Extract OpenCLIP image embeddings for V-MARS keyframes.

Usage:
    py pipelines/run_openclip.py
    py pipelines/run_openclip.py --input data/frames --output data/embeddings/openclip
    py pipelines/run_openclip.py --batch-size 8 --device cpu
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
from PIL import Image, UnidentifiedImageError
from tqdm import tqdm

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
TIMESTAMP_RE = re.compile(r"(?P<timestamp>\d+(?:\.\d+)?)s", re.IGNORECASE)
FRAME_INDEX_RE = re.compile(r"(?:frame|f|thumb)[_-]?(?P<index>\d+)", re.IGNORECASE)

logger = logging.getLogger("vmars.openclip")


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description="Extract OpenCLIP embeddings for keyframes")
    parser.add_argument("--input", default="data/frames", help="Input frame root directory")
    parser.add_argument("--output", default="data/embeddings/openclip", help="Output directory")
    parser.add_argument(
        "--metadata-dir",
        default="data/metadata",
        help="Optional metadata JSON directory from keyframe extraction",
    )
    parser.add_argument("--model", default="ViT-L-14", help="OpenCLIP model name")
    parser.add_argument(
        "--pretrained",
        default="laion2b_s32b_b82k",
        help="OpenCLIP pretrained weights name",
    )
    parser.add_argument("--batch-size", type=int, default=16, help="Image batch size")
    parser.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    parser.add_argument("--release-id", default="sample_v001", help="Fallback dataset release id")
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Recompute per-video embeddings and allow existing output artifacts to be overwritten",
    )
    parser.add_argument(
        "--version",
        default="",
        help=(
            "Optional artifact version suffix, e.g. v002. "
            "Writes all_embeddings_<version>.npy and frame_metadata_<version>.json"
        ),
    )
    return parser.parse_args()


def setup_logging() -> None:
    """Configure console logging."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


def validate_version_suffix(version: str) -> str:
    """Validate an optional filesystem-safe artifact version suffix."""
    if version and not re.fullmatch(r"[A-Za-z0-9_.-]+", version):
        raise ValueError(
            "Version may only contain letters, numbers, underscore, dash, and dot"
        )
    return version


def resolve_combined_output_paths(output_dir: Path, version: str) -> tuple[Path, Path, Path]:
    """Resolve combined embedding, metadata, and manifest paths."""
    suffix = f"_{version}" if version else ""
    return (
        output_dir / f"all_embeddings{suffix}.npy",
        output_dir / f"frame_metadata{suffix}.json",
        output_dir / f"run_manifest{suffix}.json",
    )


def ensure_artifacts_can_be_written(paths: list[Path], overwrite: bool) -> None:
    """Refuse to overwrite existing expensive artifacts unless explicitly allowed."""
    existing = [path for path in paths if path.exists()]
    if not existing or overwrite:
        return

    joined = ", ".join(str(path) for path in existing)
    raise FileExistsError(
        "Refusing to overwrite existing OpenCLIP artifact(s): "
        f"{joined}. Use --overwrite to replace them, or --version vNNN to write a new version."
    )


def resolve_device(device_arg: str) -> str:
    """Resolve torch device from CLI argument."""
    import torch

    if device_arg == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if device_arg == "cuda" and not torch.cuda.is_available():
        logger.warning("CUDA requested but unavailable; falling back to CPU")
        return "cpu"
    return device_arg


def load_metadata_records(metadata_dir: Path, frames_root: Path) -> dict[str, list[dict[str, Any]]]:
    """Load frame records from data/metadata/*_frames.json when available."""
    records_by_video: dict[str, list[dict[str, Any]]] = {}
    if not metadata_dir.exists():
        return records_by_video

    for metadata_path in sorted(metadata_dir.glob("*_frames.json")):
        data = json.loads(metadata_path.read_text(encoding="utf-8"))
        video_id = str(data.get("video_id") or metadata_path.stem.removesuffix("_frames"))
        release_id = str(data.get("release_id") or "sample_v001")
        video_records = []
        for index, frame in enumerate(data.get("frames", [])):
            frame_path = Path(str(frame.get("frame_path", "")))
            if not frame_path.is_absolute():
                frame_path = Path.cwd() / frame_path
            if not frame_path.exists():
                candidate = frames_root / video_id / frame_path.name
                if candidate.exists():
                    frame_path = candidate
            if not frame_path.exists() or frame_path.suffix.lower() not in IMAGE_EXTENSIONS:
                continue

            video_records.append(
                {
                    "frame_id": str(frame.get("frame_id") or f"{video_id}_f{index:04d}"),
                    "video_id": video_id,
                    "timestamp": float(frame.get("timestamp") or 0.0),
                    "frame_path": normalize_data_path(frame_path),
                    "thumbnail_path": frame.get("thumbnail_path"),
                    "release_id": str(frame.get("release_id") or release_id),
                    "_image_path": str(frame_path),
                }
            )

        if video_records:
            records_by_video[video_id] = video_records
    return records_by_video


def normalize_data_path(path: Path) -> str:
    """Return a stable data-relative path when possible."""
    try:
        rel = path.resolve().relative_to(Path.cwd().resolve())
        return rel.as_posix()
    except ValueError:
        return path.as_posix()


def parse_timestamp(path: Path) -> float:
    """Infer timestamp from frame filename, defaulting to 0.0."""
    match = TIMESTAMP_RE.search(path.stem)
    if match:
        return float(match.group("timestamp"))
    return 0.0


def parse_frame_id(video_id: str, path: Path, index: int) -> str:
    """Infer frame_id from filename, falling back to video_id_fNNNN."""
    match = FRAME_INDEX_RE.search(path.stem)
    if match:
        return f"{video_id}_f{int(match.group('index')):04d}"
    if path.stem.startswith(video_id):
        return path.stem
    return f"{video_id}_f{index:04d}"


def discover_frame_records(frames_root: Path, release_id: str) -> dict[str, list[dict[str, Any]]]:
    """Discover frame records directly from data/frames when metadata is missing."""
    records_by_video: dict[str, list[dict[str, Any]]] = {}
    if not frames_root.exists():
        raise FileNotFoundError(f"Frame directory not found: {frames_root}")

    for video_dir in sorted(path for path in frames_root.iterdir() if path.is_dir()):
        video_id = video_dir.name
        image_paths = sorted(
            path for path in video_dir.rglob("*") if path.suffix.lower() in IMAGE_EXTENSIONS
        )
        if not image_paths:
            continue
        records_by_video[video_id] = [
            {
                "frame_id": parse_frame_id(video_id, path, index),
                "video_id": video_id,
                "timestamp": parse_timestamp(path),
                "frame_path": normalize_data_path(path),
                "thumbnail_path": None,
                "release_id": release_id,
                "_image_path": str(path),
            }
            for index, path in enumerate(image_paths)
        ]

    if records_by_video:
        return records_by_video

    image_paths = sorted(
        path for path in frames_root.rglob("*") if path.suffix.lower() in IMAGE_EXTENSIONS
    )
    if image_paths:
        video_id = frames_root.name
        records_by_video[video_id] = [
            {
                "frame_id": parse_frame_id(video_id, path, index),
                "video_id": video_id,
                "timestamp": parse_timestamp(path),
                "frame_path": normalize_data_path(path),
                "thumbnail_path": None,
                "release_id": release_id,
                "_image_path": str(path),
            }
            for index, path in enumerate(image_paths)
        ]

    return records_by_video


def load_frame_records(args: argparse.Namespace) -> dict[str, list[dict[str, Any]]]:
    """Load frame records from metadata first, then filesystem fallback."""
    frames_root = Path(args.input)
    metadata_records = load_metadata_records(Path(args.metadata_dir), frames_root)
    if metadata_records:
        logger.info("Loaded frame records from metadata: %d videos", len(metadata_records))
        return metadata_records

    discovered = discover_frame_records(frames_root, args.release_id)
    logger.info("Discovered frame records from filesystem: %d videos", len(discovered))
    return discovered


def load_image(path: str, preprocess: Any) -> Any:
    """Open and preprocess an image for OpenCLIP."""
    with Image.open(path) as image:
        return preprocess(image.convert("RGB"))


def strip_internal_fields(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Remove helper-only fields before writing metadata JSON."""
    return [
        {key: value for key, value in record.items() if not key.startswith("_")}
        for record in records
    ]


def encode_video_records(
    video_id: str,
    records: list[dict[str, Any]],
    model: Any,
    preprocess: Any,
    device: str,
    batch_size: int,
    output_dir: Path,
    overwrite: bool,
) -> tuple[np.ndarray, list[dict[str, Any]]]:
    """Encode one video's frame records, or load cached per-video embeddings."""
    video_embedding_path = output_dir / f"{video_id}.npy"
    video_metadata_path = output_dir / f"{video_id}_metadata.json"

    if video_embedding_path.exists() and not overwrite:
        embeddings = np.load(video_embedding_path).astype("float32")
        if video_metadata_path.exists():
            cached_records = json.loads(video_metadata_path.read_text(encoding="utf-8"))
            if len(cached_records) == len(embeddings):
                logger.info("Using cached embeddings for %s: %d frames", video_id, len(embeddings))
                return embeddings, cached_records
        if len(embeddings) == len(records):
            logger.info("Using cached embeddings for %s: %d frames", video_id, len(embeddings))
            return embeddings, strip_internal_fields(records)
        logger.warning("Cached embedding count mismatch for %s; recomputing", video_id)

    import torch

    embeddings_batches: list[np.ndarray] = []
    encoded_records: list[dict[str, Any]] = []

    for start in tqdm(range(0, len(records), batch_size), desc=f"encode {video_id}", leave=False):
        batch_records = records[start : start + batch_size]
        images = []
        valid_records = []
        for record in batch_records:
            try:
                images.append(load_image(record["_image_path"], preprocess))
                valid_records.append(record)
            except (OSError, UnidentifiedImageError) as exc:
                logger.warning("Skipping unreadable image %s: %s", record["_image_path"], exc)

        if not images:
            continue

        image_tensor = torch.stack(images).to(device)
        with torch.no_grad():
            features = model.encode_image(image_tensor)
            features = features / features.norm(dim=-1, keepdim=True).clamp_min(1e-12)

        embeddings_batches.append(features.cpu().numpy().astype("float32"))
        encoded_records.extend(strip_internal_fields(valid_records))

    if not embeddings_batches:
        raise RuntimeError(f"No images encoded for {video_id}")

    embeddings = np.concatenate(embeddings_batches, axis=0).astype("float32")
    np.save(video_embedding_path, embeddings)
    video_metadata_path.write_text(
        json.dumps(encoded_records, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    logger.info("Saved %s: %s", video_embedding_path, embeddings.shape)
    return embeddings, encoded_records


def main() -> None:
    """CLI entrypoint."""
    setup_logging()
    args = parse_args()
    start = time.time()

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    version = validate_version_suffix(args.version)
    combined_path, metadata_path, manifest_path = resolve_combined_output_paths(output_dir, version)
    ensure_artifacts_can_be_written([combined_path, metadata_path, manifest_path], args.overwrite)

    records_by_video = load_frame_records(args)
    total_frames = sum(len(records) for records in records_by_video.values())
    if total_frames == 0:
        raise SystemExit(f"No frames found under {args.input}")

    import open_clip

    device = resolve_device(args.device)
    logger.info("Loading OpenCLIP model %s (%s) on %s", args.model, args.pretrained, device)
    model, _, preprocess = open_clip.create_model_and_transforms(
        args.model,
        pretrained=args.pretrained,
    )
    model = model.to(device).eval()

    all_embeddings = []
    all_metadata: list[dict[str, Any]] = []
    for video_id, records in tqdm(records_by_video.items(), desc="videos"):
        embeddings, metadata = encode_video_records(
            video_id=video_id,
            records=records,
            model=model,
            preprocess=preprocess,
            device=device,
            batch_size=args.batch_size,
            output_dir=output_dir,
            overwrite=args.overwrite,
        )
        all_embeddings.append(embeddings)
        all_metadata.extend(metadata)

    combined = np.concatenate(all_embeddings, axis=0).astype("float32")
    np.save(combined_path, combined)
    metadata_path.write_text(
        json.dumps(all_metadata, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    manifest = {
        "model": args.model,
        "pretrained": args.pretrained,
        "device": device,
        "release_id": args.release_id,
        "input": args.input,
        "metadata_dir": args.metadata_dir,
        "output_dir": str(output_dir),
        "version": version or None,
        "combined_embeddings": str(combined_path),
        "frame_metadata": str(metadata_path),
        "video_count": len(records_by_video),
        "frame_count": len(all_metadata),
        "embedding_shape": list(combined.shape),
        "elapsed_seconds": round(time.time() - start, 3),
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    logger.info("Wrote combined embeddings: %s %s", combined_path, combined.shape)
    logger.info("Wrote frame metadata: %s (%d records)", metadata_path, len(all_metadata))
    logger.info("Wrote run manifest: %s", manifest_path)
    logger.info("Elapsed: %.1fs", time.time() - start)


if __name__ == "__main__":
    main()
