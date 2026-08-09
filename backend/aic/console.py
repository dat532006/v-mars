"""Console-encoding guard for CLI scripts that print Vietnamese/Unicode text."""

from __future__ import annotations

import sys


def ensure_utf8_console() -> None:
    """Force stdout/stderr to UTF-8, replacing un-encodable characters.

    Windows console streams default to the OS legacy codepage (cp1252 for a
    Vietnamese locale) unless ``PYTHONIOENCODING`` happens to be set. Query
    text, CLIP-selected strings, and Q&A answers are Vietnamese and can carry
    any Unicode codepoint, so a plain ``print()`` of one crashes with
    ``UnicodeEncodeError`` — typically *after* the actual artifact (submission
    CSV, packed zip) has already been written successfully via
    :mod:`backend.aic.atomic_io`. That reads as "the run failed" during a live
    contest when it didn't. Call this once, immediately after imports, in any
    CLI entry point that prints query/answer text.
    """
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
