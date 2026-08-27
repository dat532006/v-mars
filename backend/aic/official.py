"""What "the official manifest" means, and how to tell a pack matches it (R5).

Review round 4 closed the hole where ``coverage_ok`` was computed against
*whatever manifest the caller supplied* — a one-query pack checked against a
one-query debug manifest satisfied it completely. The fix (``/export``,
``aic_routes.py``) was to require the manifest be a specific configured file
at a specific query count. Round 5 found the same rule missing everywhere
else: the CLI packer (``scripts/aic_pack_submission.py``) that the runbook
tells an operator to fall back to when the UI is down had no such gate at
all, and the check itself only ever looked at a path string and a line count
— an operator overwriting the official file's *content* (same path, same
count, wrong rows) would still pass.

This module is the one place that rule lives, so ``/export`` and the CLI
packer can't drift from each other again. Everything here is either a pure
function or a config loader; nothing here reads mutable global state, which
is what lets ``aic_routes.py`` keep its own module-level ``OFFICIAL_MANIFEST``
/ ``EXPECTED_QUERY_COUNT`` (monkeypatched directly by ~65 existing tests) as
the values it passes in.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class OfficialConfig:
    """The competition's manifest identity, resolved once at process start."""

    #: Absolute path to the one manifest a pack may be judged against.
    manifest_path: Path
    #: How many queries that manifest must contain.
    expected_queries: int
    #: Optional sha256 of the manifest's bytes. ``None`` when unset, which
    #: means identity is (path, count) only — the pre-R5 behaviour, kept as
    #: the default so an operator who never sets this env var sees no change.
    sha256_pin: str | None


#: Name a pack carries **only** when it is upload-ready.
SUBMISSION_ZIP_NAME = "submission.zip"
#: Name for a pack that failed the gate for any reason other than ``--debug-pack``.
NOT_READY_ZIP_NAME = "submission_NOT_READY_DO_NOT_UPLOAD.zip"
#: Name for a pack the operator explicitly asked to be a debug pack.
DEBUG_ZIP_NAME = "submission_DEBUG_DO_NOT_UPLOAD.zip"
#: Sentinel written beside *any* pack that is not upload-ready.
SENTINEL_NAME = "DO_NOT_UPLOAD.txt"


def submission_zip_name(*, upload_ready: bool, debug: bool = False) -> str:
    """The filename a pack has earned (R6-01..R6-05).

    The rule, in one place because round 5 already learned what happens when
    ``/export`` and the CLI packer each keep their own copy: **a zip that is not
    upload-ready does not get the submission name, whatever the reason.**

    Before this, the name came from an *input flag* (``debug_export`` /
    ``--debug-pack``) while ``upload_ready`` was a *verdict* computed from four
    other things — validator, ranked validator, coverage, manifest identity. So
    every way of failing that wasn't "the operator ticked debug" produced a file
    called ``submission.zip`` that must not be submitted: a pack missing 10 of
    100 queries, a pack judged against the wrong manifest, a pack whose rows
    failed the validator. Round 4's own argument for the sentinel — a ZIP on
    disk outlives the JSON that explained it — applies to exactly those cases,
    and was only ever wired to the debug one.

    ``debug`` only chooses *which* refusing name is used, so the operator can
    still tell "I meant this to be a debug pack" from "this pack failed". It
    cannot make an unready pack look ready: a debug pack is never upload-ready,
    which the caller enforces and ``assert`` documents here.
    """
    if upload_ready:
        assert not debug, "a debug pack must never be upload_ready"
        return SUBMISSION_ZIP_NAME
    return DEBUG_ZIP_NAME if debug else NOT_READY_ZIP_NAME


def sentinel_text(reasons: list[str], *, official_path: Path, expected_queries: int) -> str:
    """Body of the ``DO_NOT_UPLOAD.txt`` written next to a non-ready pack.

    Names the failed gates. The previous text only ever described the debug
    case, because that was the only case that wrote it.
    """
    listed = "\n".join(f"  - {reason}" for reason in reasons) or "  - (unspecified)"
    return (
        "This pack is NOT upload-ready. Do not upload the zip next to this file.\n\n"
        "Failed gate(s):\n"
        f"{listed}\n\n"
        f"Official manifest: {official_path.as_posix()} ({expected_queries} queries)\n"
        "The machine-readable verdict is upload_ready in export_manifest.json / "
        "pack_verdict.json in this directory.\n"
    )


def sha256_file(path: Path) -> str:
    """sha256 of a file's bytes, chunked so multi-MB manifests don't load whole."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_official_config(*, env: dict[str, str] | None = None) -> OfficialConfig:
    """Read ``AIC_OFFICIAL_MANIFEST`` / ``AIC_EXPECTED_QUERIES`` /
    ``AIC_OFFICIAL_MANIFEST_SHA256`` from the environment.

    ``manifest_path`` is returned exactly as configured — relative by default
    (``data/eval/query_manifest_btc.jsonl``) — not resolved against any repo
    root here. Callers resolve it themselves (``aic_routes._official_manifest_path``,
    the packer's equivalent) the same way they resolve a request's own
    ``manifest_path``, so the two stay comparable with ``==`` after both sides
    go through one ``.resolve()``.

    Raises ``RuntimeError`` — not a bare ``ValueError`` from ``int()`` — on a
    malformed value, naming the variable, the value read, and what a valid
    one looks like. Before R5-03 a typo here (``AIC_EXPECTED_QUERIES=100 `` in
    a shell profile, a stray word) crashed the whole API at import with a raw
    traceback pointing at an ``int()`` call, and nothing in it said this was a
    config problem rather than a code bug — worst possible moment for that,
    since it happens on the process that would otherwise be answering
    ``/health`` during the competition.
    """
    source = os.environ if env is None else env

    # .strip() or default, not just a dict default: `AIC_OFFICIAL_MANIFEST=`
    # in a shell profile, or a value that is all spaces, sets the variable to
    # "" — and `Path("")` is `.`, the *repo root*, which then resolves to a
    # directory. Every real pack's manifest_path is a file, so no pack can ever
    # equal it: the gate stops calling one manifest official and starts calling
    # none of them official, refusing valid submissions instead of admitting
    # invalid ones (R6-07). The sha256 variable below already handled this
    # exact case with .strip(); this line was the odd one out.
    manifest_raw = source.get("AIC_OFFICIAL_MANIFEST", "").strip()
    manifest_path = Path(manifest_raw or "data/eval/query_manifest_btc.jsonl")

    # Same empty-value rule as the two variables around it: `AIC_EXPECTED_QUERIES=`
    # means "not configured", not "configured to nothing". Without the `or`, an
    # empty value took the int() path and aborted process start with a config
    # error, so one stray line in a shell profile could stop the API answering
    # /health mid-competition (R6-07, same root cause as the manifest above).
    #
    # The "100" fallback is the size of our internal dev query set
    # (data/eval/query_manifest_btc.jsonl), never a contest figure. The 2025
    # Bảng A pack size measured from the real query sheets is 25/30/35, rising
    # per round (docs/Competition/aic2026_official_rules_digest.md §5.2); 2026
    # is unconfirmed. Always set AIC_EXPECTED_QUERIES from the BTC-issued
    # manifest before packing a real submission — see
    # docs/Reports/Round1/AIC_Operator_Runbook.md §2.0.
    count_raw = source.get("AIC_EXPECTED_QUERIES", "").strip() or "100"
    try:
        expected_queries = int(count_raw)
    except ValueError:
        raise RuntimeError(
            f"AIC_EXPECTED_QUERIES must be a positive integer (the official "
            f"query count), got {count_raw!r}. Example: AIC_EXPECTED_QUERIES=100"
        ) from None
    if expected_queries < 1:
        raise RuntimeError(
            f"AIC_EXPECTED_QUERIES must be >= 1, got {expected_queries}. "
            f"A competition manifest with zero queries cannot be the official one."
        )

    sha_raw = source.get("AIC_OFFICIAL_MANIFEST_SHA256", "").strip().lower()
    sha256_pin: str | None = None
    if sha_raw:
        if len(sha_raw) != 64 or any(c not in "0123456789abcdef" for c in sha_raw):
            raise RuntimeError(
                f"AIC_OFFICIAL_MANIFEST_SHA256 must be a 64-character hex sha256 "
                f"digest, got {sha_raw!r} ({len(sha_raw)} chars). Leave it unset "
                f"to skip the content check (path + query count only)."
            )
        sha256_pin = sha_raw

    return OfficialConfig(
        manifest_path=manifest_path,
        expected_queries=expected_queries,
        sha256_pin=sha256_pin,
    )


def is_official_manifest(
    manifest_path: Path | None,
    n_queries: int,
    *,
    official_path: Path,
    expected_queries: int,
    sha256_pin: str | None = None,
    manifest_sha256: str = "",
) -> bool:
    """Is this the manifest the competition is scored against?

    Three independent signals, all required when ``sha256_pin`` is set (two
    when it is not, which is the default — see ``OfficialConfig.sha256_pin``):

    - same path as the configured official manifest (a byte-identical copy
      under another name is not it — R4-01 case B/D)
    - same query count (a truncated official file is not it)
    - same content, *if* a pin is configured (an operator overwriting the
      official path with different rows that happen to total the same count
      would otherwise pass both checks above — R5-05)

    An absent manifest fails on the first check, which is correct: an
    unmeasured pack is not an official one.
    """
    if manifest_path is None:
        return False
    if manifest_path != official_path:
        return False
    if n_queries != expected_queries:
        return False
    if sha256_pin and manifest_sha256 != sha256_pin:
        return False
    return True
