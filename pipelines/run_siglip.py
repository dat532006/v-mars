"""Extract SigLIP image embeddings for V-MARS keyframes.

Usage:
    py pipelines/run_siglip.py --input data/frames --output data/embeddings/siglip
"""

from __future__ import annotations

import argparse
import json
import logging
import time
from pathlib import Path

import numpy as np
from tqdm import tqdm

try:
    from pipelines.run_openclip import (
        encode_video_records,
        ensure_artifacts_can_be_written,
        load_frame_records,
        resolve_combined_output_paths,
        resolve_device,
        validate_version_suffix,
    )
except ModuleNotFoundError:  # pragma: no cover - direct script execution from pipelines/
    from run_openclip import (  # type: ignore[no-redef]
        encode_video_records,
        ensure_artifacts_can_be_written,
        load_frame_records,
        resolve_combined_output_paths,
        resolve_device,
        validate_version_suffix,
    )

logger = logging.getLogger("vmars.siglip")


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description="Extract SigLIP embeddings for keyframes")
    parser.add_argument("--input", default="data/frames", help="Input frame root directory")
    parser.add_argument("--output", default="data/embeddings/siglip", help="Output directory")
    parser.add_argument("--metadata-dir", default="data/metadata", help="Frame metadata directory")
    parser.add_argument("--model", default="ViT-B-16-SigLIP-256", help="OpenCLIP SigLIP model")
    parser.add_argument("--pretrained", default="webli", help="SigLIP pretrained tag")
    parser.add_argument("--batch-size", type=int, default=8, help="Image batch size")
    parser.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    parser.add_argument("--release-id", default="sample_v001", help="Fallback dataset release id")
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Recompute per-video embeddings and replace existing output artifacts",
    )
    parser.add_argument(
        "--version",
        default="",
        help="Optional artifact version suffix, e.g. v001",
    )
    return parser.parse_args()


def setup_logging() -> None:
    """Configure console logging."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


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
    logger.info("Loading SigLIP model %s (%s) on %s", args.model, args.pretrained, device)
    model, _, preprocess = open_clip.create_model_and_transforms(
        args.model,
        pretrained=args.pretrained,
    )
    model = model.to(device).eval()

    all_embeddings = []
    all_metadata = []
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
