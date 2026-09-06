"""Decode **real** frames out of the source video — the frame-exact layer (A3).

Everything else in this repo answers with a *keyframe*: one of the 177,321
pictures BTC pre-extracted, spaced a median of 2.16 s apart. The submission
format does not ask for a keyframe, it asks for an original-video frame index,
and TRAKE's answer window is "thường dưới 10 frame" — 0.40 s at 25 fps. Measured
on the shipped grid, the chance that a *mapped* keyframe lands inside a 10-frame
window is 30.8%: a ceiling our own data policy imposes, not one the model
imposes. The only way through it is to open the video.

Two rules this module exists to keep:

1. **fps comes from ``map-keyframes``, never from the container.** Batch 1 mixes
   25.0 / 29.97 / 30.0 / 26.44, and ``cv2``'s ``CAP_PROP_FPS`` is whatever the
   muxer wrote. ``video_fps`` reads the CSV BTC shipped, the same file
   ``keyframe_map.py`` calls the ordinal↔frame_id bridge.
2. **``frame_idx`` is the submittable id and is never recomputed.** We seek to an
   index and read the frame at that index; we do not convert through seconds.
   ``nominal_time`` is offered for display and is labelled as derived — the
   decoder's own ``pts_time`` is reported next to it so a disagreement is
   visible rather than averaged away.

The videos themselves are a 77.3 GB BTC download that is **not** in this
checkout. Every entry point here degrades the same way: it says which file it
looked for and returns nothing, so a caller can never mistake "no video" for
"no match".
"""

from __future__ import annotations

import hashlib
import os
import threading
from collections import OrderedDict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from backend.aic import provenance
from backend.aic.keyframe_map import DEFAULT_MAP_KEYFRAMES_DIR, parse_map_keyframes_csv
from backend.aic.keyframes import VIDEO_ID_RE, keyframe_file
from backend.aic.provenance import DECODE_LEDGER

#: Where the batch-1 videos live once the SSD is attached. Deliberately an env
#: var: the drive letter differs on every machine in the team, and a hard-coded
#: one is how a runbook stops being runnable on the machine that matters.
VIDEO_DIR_ENV = "AIC_VIDEO_DIR"
MAP_KEYFRAMES_DIR_ENV = "AIC_MAP_KEYFRAMES_DIR"
DEFAULT_VIDEO_ROOT = Path("data/videos")

#: Containers BTC has shipped or might ship. Checked in this order.
VIDEO_SUFFIXES = (".mp4", ".mkv", ".webm", ".avi")

# VideoCapture is CPU/disk heavy and FastAPI executes these sync handlers in a
# thread pool.  Bound it here so parallel UI clicks cannot turn into an
# unbounded seek storm over the external video disk.
MAX_CONCURRENT_DECODES = 2
_DECODE_SEMAPHORE = threading.BoundedSemaphore(MAX_CONCURRENT_DECODES)

#: Directory layouts seen in the BTC archives, most specific first. ``{vid}`` is
#: the video id, ``{group}`` its ``L21``-style prefix.
_LAYOUTS = (
    "{vid}",
    "{group}/{vid}",
    "Videos_{group}/video/{vid}",
    "Videos_{group}/{vid}",
    "video/{vid}",
)


class FrameProbeError(RuntimeError):
    """Raised when a decode cannot happen — missing file, unreadable video."""


def video_root(root: Path | str | None = None) -> Path:
    """The configured video root: explicit argument > env > repo default."""
    if root is not None:
        return Path(root)
    env = os.environ.get(VIDEO_DIR_ENV, "").strip()
    return Path(env) if env else DEFAULT_VIDEO_ROOT


def map_keyframes_dir(map_dir: Path | str | None = None) -> Path:
    """The map-keyframes directory. Resolved per call, never bound at import.

    A default argument evaluated at import time cannot be redirected — not by a
    test, and not by a runbook that puts BTC's CSVs on the same drive as the
    videos. Every entry point here takes ``map_dir=None`` and asks this.
    """
    if map_dir is not None:
        return Path(map_dir)
    env = os.environ.get(MAP_KEYFRAMES_DIR_ENV, "").strip()
    return Path(env) if env else DEFAULT_MAP_KEYFRAMES_DIR


def video_file(video_id: str, root: Path | str | None = None) -> Path | None:
    """Path of ``video_id``'s source file, or ``None`` when it is not on disk.

    ``video_id`` reaches this function from a URL path segment in the filmstrip
    route, so it is checked against the same allow-list the keyframe route uses
    and the resolved path is confirmed to sit under the root. Returning ``None``
    rather than raising keeps "is there a video for this row" a cheap question
    the UI can ask once per panel.
    """
    if not VIDEO_ID_RE.match(video_id):
        return None
    base = video_root(root)
    if not base.exists():
        return None
    base = base.resolve()
    group = video_id.split("_", 1)[0]
    for layout in _LAYOUTS:
        stem = layout.format(vid=video_id, group=group)
        for suffix in VIDEO_SUFFIXES:
            candidate = base / f"{stem}{suffix}"
            try:
                resolved = candidate.resolve(strict=True)
                resolved.relative_to(base)
            except (OSError, ValueError):
                continue
            if resolved.is_file():
                return resolved
    # BTC's own zips unpack to names we have not seen yet (``Videos_L21_a/``…).
    # One bounded walk beats guessing another five layouts.
    for suffix in VIDEO_SUFFIXES:
        for candidate in sorted(base.rglob(f"{video_id}{suffix}")):
            try:
                resolved = candidate.resolve(strict=True)
                resolved.relative_to(base)
            except (OSError, ValueError):
                continue
            if resolved.is_file():
                return resolved
    return None


def index_videos(root: Path | str | None = None) -> dict[str, Path]:
    """One walk of the video root → ``{video_id: path}``.

    ``video_file`` falls back to an ``rglob`` when no known layout matches, which
    is fine for a single lookup but quadratic when a caller asks about dozens of
    ids — the environment gate samples 25, and on a miss each one would walk the
    whole 77 GB tree again. Callers with a list use this instead.
    """
    base = video_root(root)
    if not base.exists():
        return {}
    base = base.resolve()
    found: dict[str, Path] = {}
    for path in base.rglob("*"):
        if path.suffix.lower() not in VIDEO_SUFFIXES:
            continue
        try:
            resolved = path.resolve(strict=True)
            resolved.relative_to(base)
        except (OSError, ValueError):
            continue
        if resolved.is_file():
            found.setdefault(path.stem, resolved)
    return found


def video_fps(video_id: str, map_dir: Path | str | None = None) -> float:
    """fps **as BTC recorded it**, from ``map-keyframes/<video_id>.csv``.

    Never ``cv2.CAP_PROP_FPS``: that is the container's claim, and for the NTSC
    videos it comes back 29.969999... — enough to move an index by one over a
    few minutes, which is the whole answer window.
    """
    path = map_keyframes_dir(map_dir) / f"{video_id}.csv"
    if not path.is_file():
        raise FrameProbeError(f"no map-keyframes CSV for {video_id}: {path}")
    return parse_map_keyframes_csv(path, video_id).fps


@dataclass(frozen=True)
class DecodedFrame:
    """One decoded frame. ``frame_idx`` is what goes in the submission."""

    frame_idx: int
    #: Presentation time the *decoder* reports for this frame, in seconds.
    pts_time: float
    #: ``frame_idx / fps`` with the map-keyframes fps — derived, for display.
    #: Kept beside ``pts_time`` instead of replacing it so drift is visible.
    nominal_time: float
    image: object | None = None


def _decode_frames_unbounded(
    video_path: Path | str,
    indices: list[int],
    *,
    fps: float,
    with_images: bool = True,
) -> tuple[list[DecodedFrame], bool]:
    """Decode the frames at ``indices``. Returns ``(frames, seek_was_exact)``.

    Seeking is verified rather than trusted. ``CAP_PROP_POS_FRAMES`` is a
    request, and for some containers OpenCV lands on the previous keyframe and
    reports that position instead; a probe that silently returned a frame from
    somewhere else would be worse than no probe at all. So: seek, ask where we
    landed, and if it is not where we asked, rewind to 0 and read forward. The
    caller is told which path ran — the slow one is correct, not equivalent.

    Frames are read in one forward pass, not one seek per index, because the
    caller always wants a contiguous-ish window.
    """
    import cv2  # heavy; imported here so the module is importable without it

    wanted = sorted({int(i) for i in indices if int(i) >= 0})
    if not wanted:
        return [], True

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise FrameProbeError(f"cannot open video: {video_path}")
    try:
        start = wanted[0]
        seek_exact = True
        if start > 0:
            cap.set(cv2.CAP_PROP_POS_FRAMES, float(start))
            landed = int(round(cap.get(cv2.CAP_PROP_POS_FRAMES)))
            if landed != start:
                seek_exact = False
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0.0)
                start = 0
        pos = start
        remaining = set(wanted)
        out: list[DecodedFrame] = []
        last = wanted[-1]
        while remaining and pos <= last:
            ok, image = cap.read()
            # POS_MSEC is read *after* ``read()``: measured on a 25 fps file,
            # that is the pts of the frame just returned (frame 7 -> 280 ms),
            # while the value before the call is one frame period behind and
            # would label every frame with its predecessor's timestamp.
            msec = cap.get(cv2.CAP_PROP_POS_MSEC)
            if not ok:
                break
            if pos in remaining:
                remaining.discard(pos)
                out.append(
                    DecodedFrame(
                        frame_idx=pos,
                        pts_time=round(msec / 1000.0, 6),
                        nominal_time=round(pos / fps, 6) if fps else 0.0,
                        image=image if with_images else None,
                    )
                )
            pos += 1
        return out, seek_exact
    finally:
        cap.release()


def decode_frames(
    video_path: Path | str,
    indices: list[int],
    *,
    fps: float,
    with_images: bool = True,
) -> tuple[list[DecodedFrame], bool]:
    """Bounded wrapper around the exact-seek decoder."""
    with _DECODE_SEMAPHORE:
        return _decode_frames_unbounded(video_path, indices, fps=fps, with_images=with_images)


def _attestation_metadata(path: Path, frame: DecodedFrame) -> dict:
    """Cheap stable identity and pixel evidence for one real decoded frame."""
    import cv2

    try:
        stat = path.stat()
        video_size = stat.st_size
        video_mtime = stat.st_mtime_ns
    except FileNotFoundError:
        # A mounted source disappearing after decode must not turn a real pixel
        # into a crash.  It receives a weaker name-only identity and the next
        # image request will fail closed when VideoCapture cannot reopen it.
        video_size = 0
        video_mtime = 0
    identity_material = f"{path.name}:{video_size}:{video_mtime}".encode("utf-8")
    image = frame.image
    try:
        pixel_bytes = image.tobytes() if image is not None else b""
    except AttributeError:
        pixel_bytes = b""
    return {
        "decoded_pts": frame.pts_time,
        "decoded_pts_time": frame.pts_time,
        "nominal_time": frame.nominal_time,
        "source_video": path.stem,
        "video_stable_identity": hashlib.sha256(identity_material).hexdigest(),
        "video_size_bytes": video_size,
        "video_mtime_ns": video_mtime,
        "decoder_backend": "opencv-python",
        "decoder_version": cv2.__version__,
        "pixel_sha256": (hashlib.sha256(pixel_bytes).hexdigest() if pixel_bytes else ""),
        "pixel_shape": list(getattr(image, "shape", ())),
    }


def revalidate_persisted_attestation(
    video_id: str,
    frame_idx: int,
    persisted: dict,
    *,
    root: Path | str | None = None,
    map_dir: Path | str | None = None,
) -> tuple[dict | None, str]:
    """Re-decode one persisted intermediate and rebuild process evidence.

    No request field can create an attestation.  The stored record only tells
    the server which trusted source video and ordinal to reproduce; stable
    video identity, decoder PTS, normalized pixel bytes and shape must all
    match before the current process ledger is rebuilt.
    """

    static_problem = provenance.persisted_attestation_contract_problem(
        persisted, video_id, frame_idx
    )
    if static_problem:
        return None, static_problem
    current = DECODE_LEDGER.metadata(video_id, frame_idx)
    if not provenance.attestation_problem(persisted, current, video_id, frame_idx):
        return current, ""
    path = video_file(video_id, root)
    if path is None:
        return None, f"source video {video_id} is missing under {video_root(root)}"
    try:
        fps = video_fps(video_id, map_dir)
        decoded, _ = decode_frames(path, [int(frame_idx)], fps=fps, with_images=True)
    except (FrameProbeError, OSError) as exc:
        return None, f"could not re-decode {video_id}:{frame_idx}: {exc}"
    frame = next((item for item in decoded if item.frame_idx == int(frame_idx)), None)
    if frame is None or frame.image is None:
        return None, f"source video did not yield exact decoder ordinal {frame_idx}"
    verified = _attestation_metadata(path, frame)
    verified.update(
        video_id=str(video_id),
        decoder_ordinal=int(frame_idx),
        serialized_frame_id=int(frame_idx),
        serialization_rule="DECODER_ORDINAL_N",
        numbering_evidence_class="VIDEO_BACKED_N_OR_N_PLUS_1",
    )
    problem = provenance.attestation_problem(persisted, verified, video_id, frame_idx)
    if problem:
        return None, problem
    rebuilt = dict(persisted)
    rebuilt.update(verified)
    rebuilt["revalidated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rebuilt["revalidation_source"] = "official_source_video_exact_ordinal"
    DECODE_LEDGER.attest(video_id, frame_idx, rebuilt)
    return DECODE_LEDGER.metadata(video_id, frame_idx), ""


def window_indices(center: int, radius_frames: int, stride: int, *, limit: int = 0) -> list[int]:
    """``center ± radius_frames`` at ``stride``, always including ``center``.

    ``limit`` trims from the outside in, so the frames nearest the centre — the
    ones an operator actually judges — are the ones that survive a cap.
    """
    if stride < 1:
        raise ValueError("stride must be >= 1")
    if radius_frames < 0:
        raise ValueError("radius must be >= 0")
    idx = {center}
    step = stride
    while step <= radius_frames:
        idx.add(center - step)
        idx.add(center + step)
        step += stride
    ordered = sorted(i for i in idx if i >= 0)
    if limit and len(ordered) > limit:
        ordered.sort(key=lambda i: (abs(i - center), i))
        ordered = sorted(ordered[:limit])
    return ordered


def probe(
    video_id: str,
    *,
    center_frame: int | None = None,
    center_time: float | None = None,
    radius_seconds: float = 2.0,
    stride: int = 1,
    limit: int = 0,
    root: Path | str | None = None,
    map_dir: Path | str | None = None,
    with_images: bool = True,
) -> dict:
    """Decode a window of real frames around a centre. The A3 entry point.

    Exactly one of ``center_frame`` / ``center_time`` is required. Passing the
    time converts *into* an index using the map-keyframes fps, which is the one
    direction that is safe — going the other way (index from ``pts_time × fps``)
    is what ``keyframe_map`` forbids, and nothing here does it.
    """
    if (center_frame is None) == (center_time is None):
        raise ValueError("give exactly one of center_frame / center_time")
    fps = video_fps(video_id, map_dir)
    if center_frame is None:
        center_frame = int(round(float(center_time) * fps))
    path = video_file(video_id, root)
    if path is None:
        raise FrameProbeError(
            f"no source video for {video_id} under {video_root(root)} — "
            f"set {VIDEO_DIR_ENV} to the drive holding the BTC videos"
        )
    radius_frames = int(round(radius_seconds * fps))
    indices = window_indices(center_frame, radius_frames, stride, limit=limit)
    frames, seek_exact = decode_frames(path, indices, fps=fps, with_images=with_images)
    return {
        "video_id": video_id,
        "video_path": str(path),
        "fps": fps,
        "fps_source": str(map_keyframes_dir(map_dir) / f"{video_id}.csv"),
        "center_frame": center_frame,
        "radius_frames": radius_frames,
        "stride": stride,
        "requested": indices,
        "seek_exact": seek_exact,
        "frames": frames,
    }


# --------------------------------------------------------------------------- #
# Serving decoded frames to the operator UI
# --------------------------------------------------------------------------- #


def encode_jpeg(image, quality: int = 85) -> bytes:
    """Encode one decoded frame as JPEG bytes."""
    import cv2

    ok, buffer = cv2.imencode(".jpg", image, [int(cv2.IMWRITE_JPEG_QUALITY), int(quality)])
    if not ok:
        raise FrameProbeError("cv2 refused to encode the frame as JPEG")
    return bytes(buffer)


class FrameCache:
    """Bounded ``(video_id, frame_idx) -> jpeg bytes`` store, LRU by insertion.

    The filmstrip decodes a whole window in one pass — reopening the video and
    seeking once per thumbnail would turn a 25-frame strip into 25 seeks over a
    file on an external drive. The strip fills this, and the per-frame image
    route reads it back. A miss is not an error: it decodes that one frame.
    """

    def __init__(self, capacity: int = 400) -> None:
        self.capacity = capacity
        self._items: OrderedDict[tuple[str, int], bytes] = OrderedDict()
        self._lock = threading.Lock()

    def get(self, video_id: str, frame_idx: int) -> bytes | None:
        with self._lock:
            key = (video_id, frame_idx)
            if key not in self._items:
                return None
            self._items.move_to_end(key)
            return self._items[key]

    def put(self, video_id: str, frame_idx: int, payload: bytes) -> None:
        with self._lock:
            key = (video_id, frame_idx)
            self._items[key] = payload
            self._items.move_to_end(key)
            while len(self._items) > self.capacity:
                self._items.popitem(last=False)

    def __len__(self) -> int:
        with self._lock:
            return len(self._items)

    def clear(self) -> None:
        with self._lock:
            self._items.clear()


#: Process-wide cache shared by ``/api/aic/filmstrip`` and ``/api/aic/videoframe``.
FRAME_CACHE = FrameCache()


def filmstrip(
    video_id: str,
    *,
    center_frame: int,
    radius_seconds: float = 2.0,
    stride: int = 1,
    limit: int = 25,
    root: Path | str | None = None,
    map_dir: Path | str | None = None,
    cache: FrameCache | None = None,
    quality: int = 85,
) -> dict:
    """A window of real frames, JPEG-encoded into ``cache``, as plain metadata.

    Returns ``available=False`` with a ``reason`` instead of raising when the
    video (or its map-keyframes CSV) is not on this machine. The operator panel
    has to render *something*, and "the 77.3 GB download is not here" is a
    different sentence from "no frames matched" — collapsing them into an error
    is how a UI ends up implying the video was checked.
    """
    store = cache if cache is not None else FRAME_CACHE
    try:
        result = probe(
            video_id,
            center_frame=center_frame,
            radius_seconds=radius_seconds,
            stride=stride,
            limit=limit,
            root=root,
            map_dir=map_dir,
            with_images=True,
        )
    except FrameProbeError as exc:
        return {
            "video_id": video_id,
            "available": False,
            "reason": str(exc),
            "center_frame": center_frame,
            "frames": [],
        }

    rows = []
    for frame in result["frames"]:
        if frame.image is None:
            continue
        store.put(video_id, frame.frame_idx, encode_jpeg(frame.image, quality))
        # F-PROV-002: the only place a frame earns "decoded" provenance is the
        # line that just turned this video's bytes into pixels. Recorded here,
        # not at /export, because /export sees a request and a request can say
        # anything.
        attestation = _attestation_metadata(Path(result["video_path"]), frame)
        DECODE_LEDGER.attest(video_id, frame.frame_idx, attestation)
        rows.append(
            {
                "frame_idx": frame.frame_idx,
                "pts_time": frame.pts_time,
                "nominal_time": frame.nominal_time,
                "image_url": f"/api/aic/videoframe/{video_id}/{frame.frame_idx}",
                "is_center": frame.frame_idx == result["center_frame"],
                "decoder_ordinal": frame.frame_idx,
                "serialized_frame_id": frame.frame_idx,
                "provenance": {
                    key: attestation[key]
                    for key in (
                        "decoded_pts_time",
                        "source_video",
                        "video_stable_identity",
                        "decoder_backend",
                        "decoder_version",
                        "pixel_sha256",
                    )
                },
            }
        )
    return {
        "video_id": video_id,
        "available": bool(rows),
        "reason": "" if rows else "decoded no frames in this window",
        "video_path": result["video_path"],
        "fps": result["fps"],
        "fps_source": result["fps_source"],
        "center_frame": result["center_frame"],
        "radius_frames": result["radius_frames"],
        "stride": result["stride"],
        "seek_exact": result["seek_exact"],
        "frames": rows,
    }


def frame_jpeg(
    video_id: str,
    frame_idx: int,
    *,
    root: Path | str | None = None,
    map_dir: Path | str | None = None,
    cache: FrameCache | None = None,
    quality: int = 85,
) -> bytes:
    """JPEG bytes for one exact frame, from the cache or by decoding it."""
    store = cache if cache is not None else FRAME_CACHE
    hit = store.get(video_id, frame_idx)
    if hit is not None:
        return hit
    result = probe(
        video_id,
        center_frame=frame_idx,
        radius_seconds=0.0,
        root=root,
        map_dir=map_dir,
        with_images=True,
    )
    for frame in result["frames"]:
        if frame.frame_idx == frame_idx and frame.image is not None:
            payload = encode_jpeg(frame.image, quality)
            store.put(video_id, frame_idx, payload)
            # See filmstrip(): provenance is attested at the decode, nowhere else.
            DECODE_LEDGER.attest(
                video_id,
                frame_idx,
                _attestation_metadata(Path(result["video_path"]), frame),
            )
            return payload
    raise FrameProbeError(f"{video_id}: could not decode frame {frame_idx}")


# --------------------------------------------------------------------------- #
# The acceptance gate: does our frame_idx mean what BTC's frame_idx means?
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class ParityResult:
    """One keyframe compared against the frame we decode for its ``frame_idx``.

    ``best_offset == 0`` is the claim being tested, and it is a *relative* test
    on purpose: an absolute distance threshold would depend on JPEG quality and
    on whatever resize BTC used, neither of which we know. Asking "which frame
    in this neighbourhood is closest to BTC's picture" needs no such constant —
    if our index convention were off by one, the winner would be offset ±1.
    """

    video_id: str
    n: int
    frame_idx: int
    fps: float
    best_offset: int
    distances: dict[int, float]
    matched: bool
    note: str = ""

    @property
    def distance(self) -> float:
        return self.distances.get(0, float("nan"))


def keyframe_parity(
    video_id: str,
    n: int,
    *,
    search_radius: int = 5,
    root: Path | str | None = None,
    map_dir: Path | str | None = None,
    keyframes_root: Path | None = None,
) -> ParityResult:
    """Compare BTC's keyframe ``n`` with the frame we decode at its index.

    Raises ``FrameProbeError`` when the video or the keyframe image is absent —
    the caller must report that as *unverified*, never as a pass.
    """
    import cv2
    import numpy as np

    image_path = keyframe_file(video_id, n, keyframes_root)
    if image_path is None:
        # Say where it looked, not just that it failed. The old wording —
        # "not in this checkout" — was true and useless: it named the one place
        # the archive is guaranteed NOT to be, so a machine that had the images
        # on another drive still read as permanently blocked. That is exactly
        # how B4 came to be recorded BLOCKED_EXTERNAL while 26 GB of keyframe
        # zips sat unextracted on D: of the machine running the gate.
        from backend.aic.keyframes import KEYFRAME_DIR_ENV
        from backend.aic.keyframes import keyframes_root as _kf_root

        raise FrameProbeError(
            f"no BTC keyframe image for {video_id} n={n} under {_kf_root(keyframes_root)} "
            f"— point ${KEYFRAME_DIR_ENV} (or --keyframes-root) at the extracted BTC "
            f"keyframe archive. Parity is UNVERIFIED, not passed."
        )
    reference = cv2.imread(str(image_path))
    if reference is None:
        raise FrameProbeError(f"cannot read keyframe image {image_path}")

    csv_path = map_keyframes_dir(map_dir) / f"{video_id}.csv"
    if not csv_path.is_file():
        raise FrameProbeError(f"no map-keyframes CSV for {video_id}: {csv_path}")
    video = parse_map_keyframes_csv(csv_path, video_id)
    frame_idx = video.frame_idx_for_n(n)

    path = video_file(video_id, root)
    if path is None:
        raise FrameProbeError(f"no source video for {video_id} under {video_root(root)}")

    offsets = list(range(-search_radius, search_radius + 1))
    indices = [frame_idx + off for off in offsets if frame_idx + off >= 0]
    frames, _ = decode_frames(path, indices, fps=video.fps, with_images=True)
    if not frames:
        raise FrameProbeError(f"decoded no frames around {video_id} frame {frame_idx}")

    height, width = reference.shape[:2]
    ref_gray = cv2.cvtColor(reference, cv2.COLOR_BGR2GRAY).astype("float32")
    distances: dict[int, float] = {}
    for frame in frames:
        if frame.image is None:
            continue
        resized = cv2.resize(frame.image, (width, height), interpolation=cv2.INTER_AREA)
        gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY).astype("float32")
        distances[frame.frame_idx - frame_idx] = float(np.abs(gray - ref_gray).mean())

    best_offset = min(distances, key=lambda off: distances[off])
    return ParityResult(
        video_id=video_id,
        n=n,
        frame_idx=frame_idx,
        fps=video.fps,
        best_offset=best_offset,
        distances=distances,
        matched=best_offset == 0,
        note=f"reference={image_path}",
    )
