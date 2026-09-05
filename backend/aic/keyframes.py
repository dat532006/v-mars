"""Where a keyframe JPEG lives, and how the UI asks for it.

One module because three callers need to agree: ``/search`` decides whether a
slot has a picture, ``/frame`` says the same thing about the review panel's
neighbours, and ``/keyframe`` serves the bytes. When those three disagreed the
result was the worst kind of UI — a review screen that says an image exists and
then shows a broken box.

Plan32GB §2.2 is explicit that the operator screen is ``100 ô ảnh``: the engine
puts the answer in the top 100 for 67% of queries but at rank 1 for only 22%, and
what closes that gap is a human recognising the right shot at a glance. Reading
video ids and timestamps is not that. The images themselves are not in this
checkout (``data/keyframes`` is a ~200 GB BTC download), so everything here is
built to degrade honestly: no file, no URL, and the panel says so.

Degrading honestly is not the same as degrading permanently, which is the bug
``AIC_KEYFRAME_DIR`` fixes. The root used to be a hardcoded relative path, so a
machine that *had* the archive — on another drive, where a 200 GB download
actually lives — still had no way to say so, and the parity gate could only ever
answer BLOCKED. It was reporting the constant, not the measurement.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

#: BTC's layout: ``data/keyframes/<video_id>/<n:03d>.jpg``, ``n`` the 1-based
#: map-keyframes ordinal (**not** the frame index).
KEYFRAMES_ROOT = Path("data/keyframes")

#: Same escape hatch ``AIC_VIDEO_DIR`` gives the videos, and for the same reason:
#: the archive is ~200 GB and does not live inside a git checkout. Without this
#: the parity gate could only ever report BLOCKED, because a machine that *has*
#: the images on another drive had no way to say so — which is exactly what
#: happened: the archive sat unextracted on D: while B4 was recorded as
#: BLOCKED_EXTERNAL for "not in this checkout".
KEYFRAME_DIR_ENV = "AIC_KEYFRAME_DIR"


def keyframes_root(root: Path | str | None = None) -> Path:
    """The configured keyframe root: explicit argument > env > repo default.

    Resolved per call, never bound at import, so a test or a runbook can point
    it somewhere else without reloading the module.
    """
    if root is not None:
        return Path(root)
    env = os.environ.get(KEYFRAME_DIR_ENV, "").strip()
    return Path(env) if env else KEYFRAMES_ROOT


#: Video ids as BTC ships them (``L21_V001``). This is the allow-list for a path
#: segment that arrives in a URL, so it is deliberately narrow: no dots, no
#: separators, nothing that can climb out of the keyframe root.
VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")

#: Same fallbacks as the embedding pipeline: a differently zero-padded
#: extraction should not silently look like a missing image.
_NAME_PATTERNS = ("{n:03d}.jpg", "{n:04d}.jpg", "{n}.jpg", "{n:03d}.png")


def keyframe_file(video_id: str, n: int, root: Path | None = None) -> Path | None:
    """The image for keyframe ordinal ``n``, or None when there is not one.

    Returns None rather than raising for a bad id: callers are answering "is
    there a picture for this row", once per row, for a hundred rows.
    """
    if not VIDEO_ID_RE.match(video_id) or n < 1:
        return None
    base = keyframes_root(root).resolve()
    video_dir = (base / video_id).resolve()
    try:
        video_dir.relative_to(base)
    except ValueError:
        return None
    for pattern in _NAME_PATTERNS:
        candidate = (video_dir / pattern.format(n=n)).resolve()
        try:
            candidate.relative_to(base)
        except ValueError:
            continue
        if candidate.is_file():
            return candidate
    return None


def keyframe_url(video_id: str, n: int | None, root: Path | None = None) -> str:
    """The ``/api/aic`` path the UI can put in an ``<img src>``, or ``""``.

    Empty when the image is absent, which is the signal the UI renders a
    placeholder from. Relative to the API base so the frontend's configured
    ``VITE_AIC_API_BASE_URL`` stays the single place the host is written down.
    """
    if n is None or keyframe_file(video_id, n, root) is None:
        return ""
    return f"/api/aic/keyframe/{video_id}/{n}"


def btc_keyframe_path(video_id: str, n: int) -> str:
    """The path this image has *inside BTC's own archive* — for the operator.

    Not a filesystem path on this machine. It is what the review panel shows
    when the image is missing, so someone can find it in the download.
    """
    return f"Keyframes/{video_id}/{n:03d}.jpg"
