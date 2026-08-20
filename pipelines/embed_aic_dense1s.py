from __future__ import annotations

import argparse
import csv
import json
import math
import os
import time
from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image
from transformers import AutoModel, AutoProcessor

from backend.aic.frames import (
    decode_frames,
    index_videos,
    video_fps,
)


MODEL = "google/siglip2-so400m-patch14-384"
EXPECTED_DIM = 1152
EXPECTED_DTYPE = np.dtype(np.float16)

OUT_DIR = Path("data/features_dense1s")
MAP_DIR = Path("data/map-keyframes-dense")
RUN_DIR = Path("runs/dense1s")
PROVENANCE_DIR = RUN_DIR / "provenance"

MANIFEST_PATH = RUN_DIR / "decode_manifest.jsonl"
RUN_META_PATH = RUN_DIR / "run_meta.json"


# ============================================================
# Basic filesystem helpers
# ============================================================

def atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    tmp = path.with_suffix(
        path.suffix + ".tmp"
    )

    tmp.write_text(
        text,
        encoding="utf-8",
    )

    os.replace(tmp, path)


def atomic_save_npy(
    path: Path,
    array: np.ndarray,
) -> None:

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    tmp = path.with_name(
        path.stem + ".tmp.npy"
    )

    np.save(tmp, array)

    os.replace(tmp, path)


# ============================================================
# NPY resume validation
# ============================================================

def npy_header(
    path: Path,
) -> tuple[tuple[int, ...], np.dtype] | None:

    if not path.exists():
        return None

    readers = {
        (1, 0): np.lib.format.read_array_header_1_0,
        (2, 0): np.lib.format.read_array_header_2_0,
        (3, 0): np.lib.format.read_array_header_2_0,
    }

    try:

        with path.open("rb") as f:

            version = np.lib.format.read_magic(f)

            reader = readers.get(version)

            if reader is None:
                return None

            shape, _, dtype = reader(f)

            return shape, np.dtype(dtype)

    except Exception:
        return None


def valid_npy(
    path: Path,
    expected_rows: int,
) -> tuple[bool, str]:

    header = npy_header(path)

    if header is None:
        return False, "missing/unreadable"

    shape, dtype = header

    if len(shape) != 2:
        return False, f"shape={shape}"

    # Report allows +/-1 at video end.
    if abs(shape[0] - expected_rows) > 1:
        return (
            False,
            f"rows={shape[0]} expected={expected_rows}",
        )

    if shape[1] != EXPECTED_DIM:
        return (
            False,
            f"dim={shape[1]} expected={EXPECTED_DIM}",
        )

    if dtype != EXPECTED_DTYPE:
        return (
            False,
            f"dtype={dtype}",
        )

    return True, ""


# ============================================================
# Duration / sampling
# ============================================================

def get_last_pts(
    video_path: Path,
) -> float:

    """
    Timestamp of last decodable frame.

    Important:
    - sampling FPS itself NEVER comes from OpenCV
    - BTC fps comes from video_fps()
    - OpenCV is used here only to locate the final decoded timestamp
    """

    cap = cv2.VideoCapture(
        str(video_path)
    )

    if not cap.isOpened():
        raise RuntimeError(
            f"cannot open video: {video_path}"
        )

    try:

        frame_count = int(
            cap.get(
                cv2.CAP_PROP_FRAME_COUNT
            )
        )

        if frame_count <= 0:
            raise RuntimeError(
                f"invalid frame count: {video_path}"
            )

        target = max(
            0,
            frame_count - 1,
        )

        cap.set(
            cv2.CAP_PROP_POS_FRAMES,
            float(target),
        )

        ok, _ = cap.read()

        if not ok:
            raise RuntimeError(
                f"cannot decode final frame: {video_path}"
            )

        msec = cap.get(
            cv2.CAP_PROP_POS_MSEC
        )

        return float(
            msec / 1000.0
        )

    finally:
        cap.release()


def sampling_grid(
    video_id: str,
    video_path: Path,
):

    fps = video_fps(video_id)

    last_pts = get_last_pts(
        video_path
    )

    seconds = range(
        0,
        math.floor(last_pts) + 1,
    )

    # IMPORTANT:
    # report requires FLOOR, not round.
    indices = [
        math.floor(t * fps)
        for t in seconds
    ]

    return (
        fps,
        last_pts,
        indices,
    )


# ============================================================
# SigLIP2
# ============================================================

def embed_images(
    images_bgr,
    processor,
    model,
    device: str,
    batch_size: int,
) -> np.ndarray:

    output = []

    for start in range(
        0,
        len(images_bgr),
        batch_size,
    ):

        bgr_batch = images_bgr[
            start:start + batch_size
        ]

        pil_batch = []

        for bgr in bgr_batch:

            rgb = cv2.cvtColor(
                bgr,
                cv2.COLOR_BGR2RGB,
            )

            pil = Image.fromarray(
                rgb
            )

            # Explicit requirement from report.
            pil = pil.resize(
                (384, 384),
                Image.Resampling.BICUBIC,
            )

            pil_batch.append(
                pil
            )

        inputs = processor(
            images=pil_batch,
            return_tensors="pt",
        )

        pixels = inputs[
            "pixel_values"
        ].to(device)

        if device == "cuda":
            pixels = pixels.half()

        with torch.inference_mode():

            feats = (
                model.get_image_features(
                    pixel_values=pixels
                )
            )

            # transformers-version compatibility
            if not torch.is_tensor(feats):

                feats = getattr(
                    feats,
                    "pooler_output",
                    None,
                )

                if feats is None:
                    raise TypeError(
                        "get_image_features returned "
                        "no tensor/pooler_output"
                    )

            feats = feats / feats.norm(
                dim=-1,
                keepdim=True,
            )

        block = (
            feats
            .float()
            .cpu()
            .numpy()
            .astype(np.float16)
        )

        output.append(
            block
        )

    if not output:

        return np.empty(
            (0, EXPECTED_DIM),
            dtype=np.float16,
        )

    return np.concatenate(
        output,
        axis=0,
    )


# ============================================================
# Dense map
# ============================================================

def write_dense_map(
    video_id: str,
    fps: float,
    requested_indices: list[int],
    decoded,
) -> Path:

    path = (
        MAP_DIR /
        f"{video_id}.csv"
    )

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    rows = [
        [
            "n",
            "pts_time",
            "fps",
            "frame_idx",
        ]
    ]

    for n, (
        requested_idx,
        frame,
    ) in enumerate(
        zip(
            requested_indices,
            decoded,
        ),
        start=1,
    ):

        # frame_idx identity MUST be requested BTC-grid identity.
        rows.append(
            [
                n,
                frame.pts_time,
                fps,
                requested_idx,
            ]
        )

    tmp = path.with_suffix(
        ".tmp.csv"
    )

    with tmp.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as f:

        writer = csv.writer(f)
        writer.writerows(rows)

    os.replace(
        tmp,
        path,
    )

    return path


# ============================================================
# Full provenance
# ============================================================

def write_provenance(
    video_id: str,
    fps: float,
    requested_indices: list[int],
    decoded,
) -> Path:

    """
    Preserve BOTH identities required by the report:

    frame_idx          = requested dense identity
    decoded_frame_idx  = actual decoder frame
    """

    path = (
        PROVENANCE_DIR /
        f"{video_id}.jsonl"
    )

    lines = []

    for n, (
        requested_idx,
        frame,
    ) in enumerate(
        zip(
            requested_indices,
            decoded,
        ),
        start=1,
    ):

        row = {
            "video_id": video_id,
            "n": n,
            "shot_id": None,
            "frame_idx": requested_idx,
            "decoded_frame_idx": (
                frame.frame_idx
            ),
            "pts_time": (
                frame.pts_time
            ),
            "nominal_time": (
                frame.nominal_time
            ),
            "fps": fps,
        }

        lines.append(
            json.dumps(
                row,
                ensure_ascii=False,
            )
        )

    atomic_write_text(
        path,
        "\n".join(lines) + "\n",
    )

    return path


# ============================================================
# Manifest
# ============================================================

def load_manifest() -> dict[str, dict]:

    result = {}

    if not MANIFEST_PATH.exists():
        return result

    for line in (
        MANIFEST_PATH
        .read_text(
            encoding="utf-8"
        )
        .splitlines()
    ):

        line = line.strip()

        if not line:
            continue

        try:
            row = json.loads(line)

            result[
                row["video_id"]
            ] = row

        except Exception:
            continue

    return result


def save_manifest(
    manifest: dict[str, dict],
) -> None:

    lines = []

    for video_id in sorted(
        manifest
    ):

        lines.append(
            json.dumps(
                manifest[video_id],
                ensure_ascii=False,
            )
        )

    atomic_write_text(
        MANIFEST_PATH,
        "\n".join(lines) + "\n",
    )


# ============================================================
# Run metadata
# ============================================================

def write_run_meta(
    gpu_name: str,
):

    meta = {
        "model": MODEL,
        "embed_space": (
            "siglip2-so400m-patch14-384"
        ),
        "dim": EXPECTED_DIM,
        "dtype": "float16",
        "sampling": "uniform_1fps",
        "frame_index_rule": (
            "floor(t * btc_fps)"
        ),
        "resize": (
            "PIL bicubic 384x384"
        ),
        "gpu": gpu_name,
    }

    atomic_write_text(
        RUN_META_PATH,
        json.dumps(
            meta,
            ensure_ascii=False,
            indent=2,
        ),
    )


# ============================================================
# One video
# ============================================================

def process_video(
    video_id: str,
    video_path: Path,
    processor,
    model,
    device: str,
    batch_size: int,
    manifest: dict[str, dict],
    overwrite: bool,
) -> tuple[dict, bool]:

    fps, last_pts, indices = (
        sampling_grid(
            video_id,
            video_path,
        )
    )

    expected = len(indices)

    npy_path = (
        OUT_DIR /
        f"{video_id}.npy"
    )

    map_path = (
        MAP_DIR /
        f"{video_id}.csv"
    )

    provenance_path = (
        PROVENANCE_DIR /
        f"{video_id}.jsonl"
    )

    if not overwrite:

        npy_ok, why = valid_npy(
            npy_path,
            expected,
        )

        manifest_ok = (
            video_id in manifest
            and manifest[video_id].get(
                "errors"
            ) == 0
        )

        if (
            npy_ok
            and map_path.exists()
            and provenance_path.exists()
            and manifest_ok
        ):

            print(
                f"[dense] SKIP {video_id} "
                f"({expected} rows complete)",
                flush=True,
            )

            return (
                manifest[video_id],
                False,
            )

        if npy_path.exists():
            print(
                f"[dense] RE-ENCODE "
                f"{video_id}: {why}",
                flush=True,
            )

    print(
        f"[dense] START {video_id} "
        f"fps={fps} "
        f"last_pts={last_pts:.3f}s "
        f"expected={expected}",
        flush=True,
    )

    t0 = time.time()

    decoded, seek_exact = (
        decode_frames(
            video_path,
            indices,
            fps=fps,
            with_images=True,
        )
    )

    got = len(decoded)

    # ----------------------------------------
    # Fail-closed count gate
    # ----------------------------------------

    if abs(
        expected - got
    ) > 1:

        row = {
            "video_id": video_id,
            "fps": fps,
            "duration_s": last_pts,
            "expected": expected,
            "got": got,
            "npy_rows": 0,
            "seek_exact": seek_exact,
            "errors": 1,
            "error": (
                "decode count mismatch"
            ),
        }

        manifest[
            video_id
        ] = row

        save_manifest(
            manifest
        )

        raise RuntimeError(
            f"{video_id}: "
            f"expected={expected}, got={got}"
        )

    # Images returned in requested order.
    images = [
        frame.image
        for frame in decoded
    ]

    features = embed_images(
        images,
        processor,
        model,
        device,
        batch_size,
    )

    npy_rows = int(
        features.shape[0]
    )

    if abs(
        expected - npy_rows
    ) > 1:

        row = {
            "video_id": video_id,
            "fps": fps,
            "duration_s": last_pts,
            "expected": expected,
            "got": got,
            "npy_rows": npy_rows,
            "seek_exact": seek_exact,
            "errors": 1,
            "error": (
                "feature count mismatch"
            ),
        }

        manifest[
            video_id
        ] = row

        save_manifest(
            manifest
        )

        raise RuntimeError(
            f"{video_id}: "
            f"expected={expected}, "
            f"npy_rows={npy_rows}"
        )

    if (
        features.ndim != 2
        or features.shape[1]
        != EXPECTED_DIM
    ):

        raise RuntimeError(
            f"{video_id}: "
            f"wrong feature shape "
            f"{features.shape}"
        )

    if (
        features.dtype
        != EXPECTED_DTYPE
    ):

        raise RuntimeError(
            f"{video_id}: "
            f"wrong dtype "
            f"{features.dtype}"
        )

    # ----------------------------------------
    # Save feature checkpoint first
    # ----------------------------------------

    atomic_save_npy(
        npy_path,
        features,
    )

    # ----------------------------------------
    # Save dense map + provenance
    # ----------------------------------------

    write_dense_map(
        video_id,
        fps,
        indices[:got],
        decoded,
    )

    write_provenance(
        video_id,
        fps,
        indices[:got],
        decoded,
    )

    elapsed = (
        time.time() - t0
    )

    row = {
        "video_id": video_id,
        "fps": fps,
        "duration_s": last_pts,
        "expected": expected,
        "got": got,
        "npy_rows": npy_rows,
        "seek_exact": seek_exact,
        "errors": 0,
        "seconds": round(
            elapsed,
            2,
        ),
        "frames_per_second": round(
            npy_rows / elapsed,
            3,
        )
        if elapsed
        else None,
    }

    manifest[
        video_id
    ] = row

    # rewrite manifest atomically;
    # no duplicate rows after resume.
    save_manifest(
        manifest
    )

    print(
        f"[dense] DONE {video_id} "
        f"{npy_rows} frames "
        f"in {elapsed:.1f}s "
        f"({npy_rows / elapsed:.2f} img/s)",
        flush=True,
    )

    return row, True


# ============================================================
# Main
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description=(
            "Dense 1-fps SigLIP2 "
            "production encoder"
        )
    )

    parser.add_argument(
        "--batch-size",
        type=int,
        default=8,
    )

    parser.add_argument(
        "--limit-videos",
        type=int,
        default=0,
        help="0 = all local videos",
    )

    parser.add_argument(
        "--video",
        default="",
        help=(
            "process exactly one video id"
        ),
    )

    parser.add_argument(
        "--overwrite",
        action="store_true",
    )

    args = parser.parse_args()

    if not torch.cuda.is_available():
        raise RuntimeError(
            "CUDA required"
        )

    device = "cuda"

    gpu_name = (
        torch.cuda.get_device_name(0)
    )

    print(
        f"[dense] GPU: {gpu_name}",
        flush=True,
    )

    # ----------------------------------------
    # Local videos only
    # ----------------------------------------

    indexed = index_videos()

    if args.video:

        if args.video not in indexed:
            raise RuntimeError(
                f"{args.video} is not local"
            )

        videos = [
            (
                args.video,
                indexed[args.video],
            )
        ]

    else:

        videos = sorted(
            indexed.items()
        )

        if args.limit_videos > 0:
            videos = videos[
                :args.limit_videos
            ]

    print(
        f"[dense] local videos selected: "
        f"{len(videos)}",
        flush=True,
    )

    if not videos:
        raise RuntimeError(
            "no local videos"
        )

    OUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    MAP_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    PROVENANCE_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    RUN_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    manifest = load_manifest()

    # ----------------------------------------
    # Load model once
    # ----------------------------------------

    print(
        f"[dense] loading {MODEL}",
        flush=True,
    )

    processor = (
        AutoProcessor.from_pretrained(
            MODEL
        )
    )

    model = (
        AutoModel.from_pretrained(
            MODEL,
            dtype=torch.float16,
        )
        .to(device)
        .eval()
    )

    dim = int(
        model.config
        .vision_config
        .hidden_size
    )

    if dim != EXPECTED_DIM:
        raise RuntimeError(
            f"model dim={dim}, "
            f"expected={EXPECTED_DIM}"
        )

    write_run_meta(
        gpu_name
    )

    # ----------------------------------------
    # Production loop
    # ----------------------------------------

    global_start = time.time()

    encoded_this_run = 0
    completed = 0
    total_frames_run = 0

    for video_id, video_path in videos:

        row, did_encode = (
            process_video(
                video_id,
                video_path,
                processor,
                model,
                device,
                args.batch_size,
                manifest,
                args.overwrite,
            )
        )

        completed += 1

        if did_encode:

            encoded_this_run += 1

            total_frames_run += int(
                row["npy_rows"]
            )

        # ------------------------------------
        # Required reporting milestones
        # ------------------------------------

        if (
            completed in {
                20,
                200,
                600,
                len(videos),
            }
        ):

            elapsed = (
                time.time()
                - global_start
            )

            rate = (
                total_frames_run
                / elapsed
                if elapsed
                else 0.0
            )

            avg_video = (
                elapsed
                / max(
                    encoded_this_run,
                    1,
                )
            )

            remaining = (
                len(videos)
                - completed
            )

            eta_s = (
                remaining
                * avg_video
            )

            print()
            print(
                "=" * 60
            )

            print(
                f"[MILESTONE] "
                f"{completed}/{len(videos)}"
            )

            print(
                f"encoded_this_run="
                f"{encoded_this_run}"
            )

            print(
                f"frames_this_run="
                f"{total_frames_run}"
            )

            print(
                f"throughput="
                f"{rate:.2f} img/s"
            )

            print(
                f"elapsed="
                f"{elapsed / 60:.1f} min"
            )

            print(
                f"ETA="
                f"{eta_s / 60:.1f} min"
            )

            print(
                "=" * 60
            )
            print()

    total_elapsed = (
        time.time()
        - global_start
    )

    print()
    print(
        "=" * 60
    )

    print(
        "DENSE PRODUCTION RUN COMPLETE"
    )

    print(
        "=" * 60
    )

    print(
        f"selected_videos="
        f"{len(videos)}"
    )

    print(
        f"encoded_this_run="
        f"{encoded_this_run}"
    )

    print(
        f"elapsed="
        f"{total_elapsed / 60:.1f} min"
    )

    print(
        f"manifest="
        f"{MANIFEST_PATH}"
    )


if __name__ == "__main__":
    main()