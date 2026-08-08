"""Re-embed the AIC keyframes with a multilingual image encoder (GPU, one-time).

Why this exists (Rủi ro #1): the shipped ``clip-features-32`` corpus was encoded
with OpenAI CLIP ViT-B/32, whose text tower does not understand Vietnamese — a
Vietnamese query scores 0.0000. Re-embedding every keyframe with an encoder that
has a native multilingual text tower (SigLIP 2) lets a raw Vietnamese query
search the corpus with **no translation step at all**.

This writes per-video ``{video_id}.npy`` files in the exact layout
``backend/aic/corpus.build_corpus`` reads back:
    - one row per keyframe, in map-keyframes ordinal (``n``) order,
    - float16, L2-normalized,
    - row ``i`` (0-based) == keyframe ``n = i + 1``.

``build_corpus`` re-checks ``block.shape[0] == len(video)`` per video and
re-normalizes after float16→float32, so a miscount fails loudly there rather
than corrupting the frame_id mapping.

**Per-video, incremental, resumable**: each video is encoded and its ``.npy``
written before moving on, and an existing ``.npy`` is skipped on restart. A
crash (or the rented machine rebooting) loses at most the one in-flight video —
never the whole run — and re-running resumes where it stopped. Memory is bounded
to a single video at a time.

Ordering is taken from ``KeyframeMap`` — the single source of truth for keyframe
order — never from ``os.listdir``. The image for keyframe ``n`` is
``{keyframes_dir}/{video_id}/{n:03d}.jpg``.

Usage:
    py pipelines/embed_aic_keyframes.py --limit-videos 2   # smoke test (G2)
    py pipelines/embed_aic_keyframes.py                    # full run (resumable)
    py pipelines/embed_aic_keyframes.py --model google/siglip2-so400m-patch14-384
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np

# Allow running as a plain script.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.keyframe_map import (  # noqa: E402
    DEFAULT_MAP_KEYFRAMES_DIR,
    KeyframeMap,
    VideoKeyframes,
)

DEFAULT_KEYFRAMES_DIR = Path("data/keyframes")
DEFAULT_OUT_DIR = Path("data/embeddings/siglip2_keyframes")
DEFAULT_MODEL = "google/siglip2-base-patch16-224"


def keyframe_image_path(keyframes_dir: Path, video_id: str, n: int) -> Path:
    """Path to the JPEG for keyframe ordinal ``n`` (1-indexed).

    Keyframes are named ``{n:03d}.jpg`` (max 632 keyframes/video in batch 1, so
    3 digits is always enough). Falls back to unpadded / 4-digit names so a
    slightly different extraction convention does not silently drop frames.
    """
    video_dir = keyframes_dir / video_id
    for candidate in (f"{n:03d}.jpg", f"{n:04d}.jpg", f"{n}.jpg", f"{n:03d}.png"):
        path = video_dir / candidate
        if path.exists():
            return path
    raise FileNotFoundError(f"no keyframe image for {video_id} n={n} under {video_dir}")


class _FlatImageDataset:
    """One ordered image list across ALL pending videos, Windows-spawn safe.

    A single flat dataset (not one per video) means the DataLoader's worker pool
    is spawned **once** for the whole run instead of re-spawned per video — on
    Windows ``spawn`` that per-video respawn was the dominant cost (~2× slowdown).
    The HF processor is rebuilt inside each worker (not pickled from the parent).
    ``__getitem__`` returns ``pixel_values`` for one image; row order across the
    flat list is preserved by ``shuffle=False``.
    """

    def __init__(self, paths: list[str], model_name: str) -> None:
        self.paths = paths
        self.model_name = model_name
        self._processor = None

    def __len__(self) -> int:
        return len(self.paths)

    def _ensure_processor(self):
        if self._processor is None:
            from transformers import AutoProcessor

            self._processor = AutoProcessor.from_pretrained(self.model_name)
        return self._processor

    def __getitem__(self, i: int):
        from PIL import Image

        processor = self._ensure_processor()
        with Image.open(self.paths[i]) as image:
            rgb = image.convert("RGB")
            return processor(images=rgb, return_tensors="pt")["pixel_values"][0]


def _collate(batch):
    import torch

    return torch.stack(batch)


def _pending_videos(
    kmap: KeyframeMap, limit_videos: int, out_dir: Path, overwrite: bool
) -> list[VideoKeyframes]:
    """Videos still needing an ``.npy`` (skips already-written ones for resume)."""
    videos = list(kmap.iter_videos())
    if limit_videos > 0:
        videos = videos[:limit_videos]
    if overwrite:
        return videos
    return [v for v in videos if not (out_dir / f"{v.video_id}.npy").exists()]


def _load_model(model_name: str, device: str):
    import torch
    from transformers import AutoModel

    dtype = torch.float16 if device == "cuda" else torch.float32
    model = AutoModel.from_pretrained(model_name, dtype=dtype)
    model.to(device)
    model.eval()
    return model


def _write_video_npy(out_dir: Path, video_id: str, block: np.ndarray) -> None:
    """Atomic-ish per-video write (temp .npy then replace) for crash-safe resume."""
    tmp = out_dir / f"{video_id}.tmp.npy"
    np.save(tmp, block)
    tmp.replace(out_dir / f"{video_id}.npy")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Re-embed AIC keyframes with a multilingual encoder"
    )
    parser.add_argument("--keyframes-dir", default=str(DEFAULT_KEYFRAMES_DIR))
    parser.add_argument("--map-dir", default=str(DEFAULT_MAP_KEYFRAMES_DIR))
    parser.add_argument("--out", default=str(DEFAULT_OUT_DIR))
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--num-workers", type=int, default=6)
    parser.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    parser.add_argument("--limit-videos", type=int, default=0, help="0 = all; >0 for smoke test")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    import torch

    device = args.device
    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"[embed] device={device} model={args.model}", flush=True)
    if device == "cuda":
        print(f"[embed] gpu={torch.cuda.get_device_name(0)}", flush=True)

    keyframes_dir = Path(args.keyframes_dir)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"[embed] loading keyframe map from {args.map_dir} ...", flush=True)
    kmap = KeyframeMap.load(args.map_dir)
    print(f"[embed] {len(kmap)} videos, {kmap.total_keyframes()} keyframes total", flush=True)

    pending = _pending_videos(kmap, args.limit_videos, out_dir, args.overwrite)
    if not pending:
        print("[embed] nothing to do (all target videos already embedded)", flush=True)
        return
    total_frames = sum(len(v) for v in pending)
    print(f"[embed] {len(pending)} videos pending, {total_frames} images to encode", flush=True)

    # Flat ordered path list across all pending videos + contiguous per-video
    # spans, so one worker pool serves the whole run and each video's rows are a
    # known slice of the stream.
    import torch

    flat_paths: list[str] = []
    spans: list[tuple[VideoKeyframes, int, int]] = []  # (video, start, end) into flat_paths
    for video in pending:
        start = len(flat_paths)
        for kf in video.keyframes:
            flat_paths.append(str(keyframe_image_path(keyframes_dir, video.video_id, kf.n)))
        spans.append((video, start, len(flat_paths)))

    model = _load_model(args.model, device)
    dim = int(model.config.vision_config.hidden_size)

    dataset = _FlatImageDataset(flat_paths, args.model)
    loader = torch.utils.data.DataLoader(
        dataset,
        batch_size=args.batch_size,
        num_workers=args.num_workers,
        collate_fn=_collate,
        shuffle=False,  # order preserved: flat row i == flat_paths[i]
        pin_memory=False,  # pinning × many workers can std::bad_alloc on Windows
        persistent_workers=(args.num_workers > 0),  # spawn the pool once, not per video
    )

    features = np.zeros((len(flat_paths), dim), dtype=np.float16)  # ~272MB for 177k×768
    t0 = time.time()
    filled = 0
    next_span = 0  # index into spans of the next video to flush
    with torch.no_grad():
        for pixels in loader:
            pixels = pixels.to(device)
            if device == "cuda":
                pixels = pixels.half()
            feats = model.get_image_features(pixel_values=pixels)
            # Some transformers versions return a ModelOutput whose pooler_output
            # IS the SigLIP image embedding; the text side unwraps identically.
            if not torch.is_tensor(feats):
                feats = getattr(feats, "pooler_output", None)
                if feats is None:
                    raise TypeError("get_image_features returned no tensor / pooler_output")
            feats = feats / feats.norm(dim=-1, keepdim=True)
            block = feats.float().cpu().numpy().astype(np.float16)
            features[filled : filled + block.shape[0]] = block
            filled += block.shape[0]

            # Flush every video whose rows are now fully in `features` — this is
            # the incremental checkpoint: a crash loses only the in-flight video.
            while next_span < len(spans) and spans[next_span][2] <= filled:
                video, start, end = spans[next_span]
                _write_video_npy(out_dir, video.video_id, features[start:end])
                next_span += 1
                dt = time.time() - t0
                rate = filled / dt if dt else 0.0
                eta = (total_frames - filled) / rate if rate else 0.0
                print(
                    f"[embed] {next_span}/{len(spans)} {video.video_id} "
                    f"| {filled}/{total_frames} @ {rate:.1f} img/s | ETA {eta / 60:.1f} min",
                    flush=True,
                )
    print(
        f"[embed] done: {filled} images in {(time.time() - t0) / 60:.1f} min → {out_dir} (dim={dim})",
        flush=True,
    )


if __name__ == "__main__":
    main()
