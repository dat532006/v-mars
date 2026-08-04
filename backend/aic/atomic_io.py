"""Atomic text-file output helpers for AIC artifacts."""

from __future__ import annotations

import os
import tempfile
from contextlib import contextmanager, suppress
from pathlib import Path
from typing import Iterator, TextIO


@contextmanager
def atomic_write_text(
    path: Path | str,
    *,
    encoding: str = "utf-8",
    newline: str | None = "",
) -> Iterator[TextIO]:
    """Yield a same-directory temporary text file and atomically replace ``path``.

    The destination parent is created before the temporary file is opened, so a
    later write failure may leave that directory behind. Callers handling
    untrusted paths must validate the destination *before* invoking this helper.
    Existing destination files are preserved when writing or replacement fails.
    ``newline=''`` is the default so :mod:`csv` controls line endings correctly.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, raw_temp_path = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temp_path = Path(raw_temp_path)
    handle: TextIO | None = None
    try:
        handle = os.fdopen(fd, "w", encoding=encoding, newline=newline)
        fd = -1
        yield handle
        handle.flush()
        os.fsync(handle.fileno())
        handle.close()
        handle = None
        os.replace(temp_path, path)
    except BaseException:
        if handle is not None:
            handle.close()
        elif fd >= 0:
            os.close(fd)
        with suppress(OSError):
            temp_path.unlink()
        raise
