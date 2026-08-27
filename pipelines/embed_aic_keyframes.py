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
crash (or a spot instance being reclaimed) loses at most the one in-flight video
— never the whole run — and re-running resumes where it stopped.

**Sharding** (``--shard i/N``): videos are partitioned round-robin by their
position in the keyframe map, so N machines (or N sequential rentals) can split
one corpus with no coordination and no overlap. Round-robin rather than
contiguous blocks because video lengths vary by ~3x; interleaving keeps the
shards within a few percent of each other in frame count.

**Memory**: peak host RAM is ``pending_frames × dim × 2 bytes`` for the staging
matrix — 177,321 × 1152 float16 ≈ 390 MB for a full single-shard so400m run, and
proportionally less per shard. (An earlier version of this docstring claimed
memory was "bounded to a single video at a time", which the implementation has
never done; the staging matrix covers the whole pending set so the DataLoader
worker pool can be spawned once instead of per video.)

Ordering is taken from ``KeyframeMap`` — the single source of truth for keyframe
order — never from ``os.listdir``. The image for keyframe ``n`` is
``{keyframes_dir}/{video_id}/{n:03d}.jpg``.

Usage:
    py pipelines/embed_aic_keyframes.py --plan-only            # cost/RAM plan, no model
    py pipelines/embed_aic_keyframes.py --limit-videos 2       # smoke test (G2)
    py pipelines/embed_aic_keyframes.py --shard 0/4            # one of four workers
    py pipelines/embed_aic_keyframes.py                        # full run (resumable)
    py pipelines/embed_aic_keyframes.py --model google/siglip2-so400m-patch14-384
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

# Allow running as a plain script.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.console import ensure_utf8_console  # noqa: E402

# Same reason as scripts/validate_submission.py: this module's argparse help and
# progress lines contain non-ASCII, and a legacy-codepage console (a fresh
# `cmd.exe` on the rented Windows box, `python -X utf8=0`) raises
# UnicodeEncodeError on them — the run dies at --help, before a single image is
# encoded (R14).
ensure_utf8_console()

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


def parse_shard(raw: str) -> tuple[int, int]:
    """Parse ``--shard i/N`` into ``(index, count)``, validating the range."""
    if "/" not in raw:
        raise ValueError(f"--shard must look like i/N, got {raw!r}")
    index_text, count_text = raw.split("/", 1)
    index, count = int(index_text), int(count_text)
    if count < 1:
        raise ValueError(f"--shard count must be >= 1, got {count}")
    if not 0 <= index < count:
        raise ValueError(f"--shard index must be in [0, {count}), got {index}")
    return index, count


def select_shard(videos: list[VideoKeyframes], index: int, count: int) -> list[VideoKeyframes]:
    """Round-robin slice of ``videos`` for shard ``index`` of ``count``.

    Round-robin, not contiguous: batch-1 videos range from ~60 to ~630 keyframes,
    so contiguous blocks would leave one worker running long after the others
    finished — and on rented hardware idle workers are pure cost.
    """
    return videos[index::count]


#: What a finished per-video block must be. ``build_corpus`` re-checks the row
#: count later, but "later" is after the rental has been paid for and released.
EXPECTED_DTYPE = np.dtype(np.float16)


def npy_header(path: Path) -> tuple[tuple[int, ...], np.dtype] | None:
    """``(shape, dtype)`` of a ``.npy`` from its header alone, or None if unreadable.

    Header-only: reading 128 bytes per file keeps a resume check over 873 files
    to well under a second, where loading the arrays would move ~2 GB.
    """
    readers = {
        (1, 0): np.lib.format.read_array_header_1_0,
        (2, 0): np.lib.format.read_array_header_2_0,
    }
    try:
        with path.open("rb") as handle:
            reader = readers.get(np.lib.format.read_magic(handle))
            if reader is None:
                return None
            shape, _fortran, dtype = reader(handle)
    except Exception:  # noqa: BLE001 - any unreadable header means "not finished"
        return None
    return shape, dtype


def _is_complete(path: Path, n_keyframes: int, expect_dim: int | None) -> tuple[bool, str]:
    """Is this ``.npy`` a finished block for a video with ``n_keyframes`` frames?"""
    if not path.exists():
        return False, "missing"
    header = npy_header(path)
    if header is None:
        return False, "unreadable header (truncated or not a .npy)"
    shape, dtype = header
    if len(shape) != 2:
        return False, f"expected a 2-D block, got shape {shape}"
    if shape[0] != n_keyframes:
        return False, f"{shape[0]} rows but the video has {n_keyframes} keyframes"
    if dtype != EXPECTED_DTYPE:
        return False, f"dtype {dtype} is not {EXPECTED_DTYPE}"
    if expect_dim is not None and shape[1] != expect_dim:
        return False, f"dim {shape[1]} disagrees with the other blocks ({expect_dim})"
    return True, ""


def _pending_videos(
    kmap: KeyframeMap,
    limit_videos: int,
    out_dir: Path,
    overwrite: bool,
    shard: tuple[int, int] = (0, 1),
) -> list[VideoKeyframes]:
    """Videos still needing an ``.npy``.

    Resume used to be ``path.exists()``, which trusts every byte on the disk of
    a machine that was killed mid-write: a half-flushed or wrong-shaped block
    counted as finished, was never re-encoded, and surfaced hours later as a
    corpus-build failure on a different machine with the GPU already released
    (R08). Each candidate is now checked against its *own* keyframe count and
    against the dimension the other blocks agree on.
    """
    videos = shard_videos(kmap, limit_videos, shard)
    if overwrite:
        return videos

    # Reference dim: whatever the existing blocks agree on. The model is not
    # loaded yet at this point, so its hidden size is not available here — but a
    # block that disagrees with all the others is wrong whatever the model is.
    dims: dict[int, int] = {}
    for video in videos:
        header = npy_header(out_dir / f"{video.video_id}.npy")
        if header is not None and len(header[0]) == 2:
            dims[header[0][1]] = dims.get(header[0][1], 0) + 1
    expect_dim = max(dims, key=lambda d: dims[d]) if dims else None

    pending: list[VideoKeyframes] = []
    for video in videos:
        path = out_dir / f"{video.video_id}.npy"
        ok, why = _is_complete(path, len(video), expect_dim)
        if ok:
            continue
        if why != "missing":
            print(f"[embed] re-encoding {video.video_id}: {why}", flush=True)
        pending.append(video)
    return pending


def shard_videos(
    kmap: KeyframeMap, limit_videos: int, shard: tuple[int, int] = (0, 1)
) -> list[VideoKeyframes]:
    """Every video this shard owns, finished or not — the manifest's scope."""
    videos = list(kmap.iter_videos())
    if limit_videos > 0:
        videos = videos[:limit_videos]
    return select_shard(videos, *shard)


#: Records which encoder produced the blocks in an output directory.
RUN_STAMP_NAME = "embed_run.json"


def read_run_stamp(out_dir: Path) -> dict | None:
    path = out_dir / RUN_STAMP_NAME
    if not path.exists():
        return None
    try:
        stamp = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None
    return stamp if isinstance(stamp, dict) else None


def write_run_stamp(out_dir: Path, model: str, dim: int | None = None) -> None:
    stamp = {"model": model}
    if dim is not None:
        stamp["dim"] = dim
    (out_dir / RUN_STAMP_NAME).write_text(
        json.dumps(stamp, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def existing_blocks(out_dir: Path) -> list[Path]:
    return [p for p in out_dir.glob("*.npy") if not p.name.endswith(".tmp.npy")]


def require_compatible_run(out_dir: Path, model: str, *, overwrite: bool, adopt: bool) -> None:
    """Refuse a resume whose encoder disagrees with the blocks already there.

    Resume decided "done" from shape, dtype and the dimension the other blocks
    agree on — none of which says *which model* wrote them. Run the default
    (``siglip2-base-patch16-224``, dim 768) into a directory, then re-run with
    ``--model .../siglip2-so400m-patch14-384`` (dim 1152, the configuration the
    0.5240 evidence used): every existing block still looks complete, nothing is
    re-encoded, the run exits early — and the manifest it writes on the way out
    names so400m. The corpus built from that is 768-dimension base vectors
    labelled so400m, which is the silent-wrong-answer failure
    ``backend/aic/query_embeddings`` exists to prevent, arriving instead through
    a filename (R3-05).
    """
    if overwrite:
        return
    blocks = existing_blocks(out_dir)
    if not blocks:
        return
    stamp = read_run_stamp(out_dir)
    if stamp is None:
        if adopt:
            print(
                f"[embed] adopting {len(blocks)} existing block(s) in {out_dir} as {model}",
                flush=True,
            )
            return
        raise SystemExit(
            f"[embed] {out_dir} holds {len(blocks)} .npy block(s) but no {RUN_STAMP_NAME}, so "
            f"the encoder that produced them is unknown. Resuming would mix embedding spaces "
            f"silently. Re-run with --overwrite to re-encode, or --adopt-existing if you are "
            f"certain they came from {model}."
        )
    if stamp.get("model") != model:
        raise SystemExit(
            f"[embed] {out_dir} was built with --model {stamp.get('model')!r}, this run asks "
            f"for {model!r}. Mixing two encoders in one directory produces a corpus whose "
            f"vectors and whose label disagree. Use a different --out, or --overwrite to "
            f"re-encode the shard from scratch."
        )


def write_output_manifest(out_dir: Path, videos: list[VideoKeyframes], extra: dict) -> Path:
    """Hash every produced ``.npy`` so the download off the rented box is verifiable.

    The whole point of a GPU rental is that the artifacts come back to a machine
    that never saw them being made. Without per-file hashes there is no way to
    tell a truncated transfer from a complete one until the corpus build fails
    hours later.
    """
    entries = []
    for video in videos:
        path = out_dir / f"{video.video_id}.npy"
        if not path.exists():
            continue
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1 << 20), b""):
                digest.update(chunk)
        entries.append(
            {
                "video_id": video.video_id,
                "file": path.name,
                "bytes": path.stat().st_size,
                "keyframes": len(video),
                "sha256": digest.hexdigest(),
            }
        )
    manifest = {
        **extra,
        "n_files": len(entries),
        "total_bytes": sum(e["bytes"] for e in entries),
        "files": entries,
    }
    shard_tag = extra.get("shard", "0/1").replace("/", "of")
    path = out_dir / f"embed_manifest_shard{shard_tag}.json"
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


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
    parser.add_argument(
        "--adopt-existing",
        action="store_true",
        help="accept .npy blocks that predate the run stamp as this --model's output. "
        "Only when you know which encoder wrote them: the whole point of the stamp is "
        "that shape and dtype cannot tell two same-dimension models apart",
    )
    parser.add_argument(
        "--shard",
        default="0/1",
        help="'i/N' — process only shard i of N (round-robin over videos), so several "
        "machines or several spot rentals can split one corpus without coordinating",
    )
    parser.add_argument(
        "--plan-only",
        action="store_true",
        help="print the work plan (videos, frames, staging RAM) and exit without "
        "loading the model — use this to size a rental before paying for it",
    )
    parser.add_argument(
        "--manifest-out",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="write embed_manifest_shard<i>of<N>.json with a sha256 per .npy (default: on)",
    )
    parser.add_argument(
        "--frame-index-mode",
        choices=["btc", "decoded"],
        default="btc",
        help="'btc' (default) uses frame_idx verbatim from map-keyframes CSVs, unchanged "
        "behavior. 'decoded' recomputes it as round(pts_time * fps) — see "
        "backend/aic/keyframe_map.py module docstring and "
        "docs/Reports/Round1/btc_questions_2026-08-16.md P1-1 before flipping this.",
    )
    args = parser.parse_args()

    try:
        shard = parse_shard(args.shard)
    except ValueError as exc:
        parser.error(str(exc))

    keyframes_dir = Path(args.keyframes_dir)
    out_dir = Path(args.out)

    print(f"[embed] loading keyframe map from {args.map_dir} ...", flush=True)
    kmap = KeyframeMap.load(args.map_dir, frame_index_mode=args.frame_index_mode)
    print(f"[embed] {len(kmap)} videos, {kmap.total_keyframes()} keyframes total", flush=True)

    owned = shard_videos(kmap, args.limit_videos, shard)
    pending = _pending_videos(kmap, args.limit_videos, out_dir, args.overwrite, shard)
    total_frames = sum(len(v) for v in pending)
    print(
        f"[embed] shard {args.shard}: {len(pending)}/{len(owned)} videos pending, "
        f"{total_frames} images to encode",
        flush=True,
    )

    if args.plan_only:
        # dim is model-dependent; report both common cases rather than loading
        # weights. No mkdir above this line: --plan-only used to leave an empty
        # output directory behind while printing "nothing written" (R14).
        for name, dim in (("base/768", 768), ("so400m/1152", 1152)):
            staging_mb = total_frames * dim * 2 / (1 << 20)
            print(f"[embed] plan: staging matrix {name} ~{staging_mb:.0f} MiB host RAM")
        print(
            f"[embed] plan: {total_frames} images; at 150 img/s ~{total_frames / 150 / 60:.1f} "
            f"min, at 400 img/s ~{total_frames / 400 / 60:.1f} min"
        )
        print("[embed] plan-only: no model loaded, nothing written")
        return

    out_dir.mkdir(parents=True, exist_ok=True)
    # Before the early return below, not after: the "nothing to do" path is the
    # one that writes a manifest naming this run's model over another model's
    # blocks (R3-05).
    require_compatible_run(out_dir, args.model, overwrite=args.overwrite, adopt=args.adopt_existing)
    write_run_stamp(out_dir, args.model)

    if not pending:
        print("[embed] nothing to do (all target videos already embedded)", flush=True)
        if args.manifest_out:
            # Still write it. This is the run whose output someone is about to
            # download, and a resume that finds nothing to do used to return
            # before producing the very manifest that proves the shard complete.
            manifest_path = write_output_manifest(
                out_dir,
                owned,
                {
                    "model": args.model,
                    "shard": args.shard,
                    "images": 0,
                    "resumed_complete": True,
                },
            )
            print(f"[embed] wrote {manifest_path}", flush=True)
        return

    import torch

    device = args.device
    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"[embed] device={device} model={args.model}", flush=True)
    if device == "cuda":
        print(f"[embed] gpu={torch.cuda.get_device_name(0)}", flush=True)

    # Flat ordered path list across all pending videos + contiguous per-video
    # spans, so one worker pool serves the whole run and each video's rows are a
    # known slice of the stream.
    flat_paths: list[str] = []
    spans: list[tuple[VideoKeyframes, int, int]] = []  # (video, start, end) into flat_paths
    for video in pending:
        start = len(flat_paths)
        for kf in video.keyframes:
            flat_paths.append(str(keyframe_image_path(keyframes_dir, video.video_id, kf.n)))
        spans.append((video, start, len(flat_paths)))

    model = _load_model(args.model, device)
    dim = int(model.config.vision_config.hidden_size)
    # Second, independent check: the stamp compares names, this compares what
    # the blocks on disk actually are. A directory adopted with --adopt-existing
    # (or stamped by an older build) has only this one.
    for path in existing_blocks(out_dir):
        header = npy_header(path)
        if header is not None and len(header[0]) == 2 and header[0][1] != dim:
            raise SystemExit(
                f"[embed] {path.name} is {header[0][1]}-dimension but {args.model} produces "
                f"{dim}. These are different embedding spaces; a corpus built from both "
                f"returns confident nonsense. Use a different --out or --overwrite."
            )
    write_run_stamp(out_dir, args.model, dim)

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
    elapsed = time.time() - t0
    print(
        f"[embed] done: {filled} images in {elapsed / 60:.1f} min -> {out_dir} (dim={dim})",
        flush=True,
    )
    if args.manifest_out:
        manifest_path = write_output_manifest(
            out_dir,
            # Every video this shard owns, not just the ones this process
            # encoded: after a resume the earlier run's files are part of the
            # download too, and a manifest that omits them cannot verify it.
            owned,
            {
                "model": args.model,
                "device": device,
                "dim": dim,
                "shard": args.shard,
                "batch_size": args.batch_size,
                "images": filled,
                "seconds": round(elapsed, 1),
                "images_per_second": round(filled / elapsed, 2) if elapsed else 0.0,
            },
        )
        print(f"[embed] wrote {manifest_path}", flush=True)


if __name__ == "__main__":
    main()
