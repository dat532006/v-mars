"""Where a submitted ``frame_id`` came from, decided per frame and by the server.

Three kinds of integer can appear in a ``frame_id`` cell, and nothing about the
number itself tells them apart:

``mapped``
    One of BTC's 177,321 shipped keyframe indices. Always safe.
``decoded``
    Not a keyframe, but a frame the **server actually decoded** out of the
    source video and handed to the operator (``/api/aic/filmstrip``,
    ``/api/aic/videoframe``). Real, and the only reason the A4 filmstrip is
    usable for a submission at all.
``synthetic``
    ``--density`` arithmetic: an integer interpolated strictly between two
    keyframes of the same video (``backend/aic/densify.py``). Has no shipped
    keyframe, was never looked at, and BTC may reject it (Q-05).

A ``decoded`` and a ``synthetic`` id are both "a bare integer inside that
video's keyframe span", so the span check cannot separate them. Review round 7
(Codex F-PROV-002) showed the previous separator did not work either: it was a
single ``picked_frame`` boolean **sent by the client**, covering a whole answer.
Picking one moment of a four-event TRAKE tuple set that boolean, and
``/api/aic/export`` then wrote all four frames into the provenance log — three
of them untouched. A hand-written request, or an edit to the unsigned JSON
sidecar, did the same thing with no UI involved.

So provenance is not a claim any more. It is an **attestation the server makes
about itself**:

1. ``DECODE_LEDGER.attest`` is called at the exact point ``backend/aic/frames``
   turns a real video file into pixels. Nothing else can put a pair in there —
   in particular no request field and no file on disk.
2. ``/export`` grants ``decoded`` provenance to a frame only when the client
   names *that frame* (``picked_frame_ids``, per frame, not per tuple) **and**
   the ledger says this process decoded it. The intersection is what gets
   written; a forged request intersects to nothing.
3. The sidecar the validator later reads is **signed** (HMAC-SHA256) with a
   per-installation key, so an edited or hand-written log fails verification
   instead of being believed. This stops edits, not an attacker who already has
   the key file — the ledger in step 1, not the signature, is the real gate.

``classify_frame`` lives here rather than in ``scripts/validate_submission`` so
the CLI validator and the API export decide "is this frame legitimate" with one
rule. ``backend/aic/official.py`` has the same shape and the same reason: round
5 found the manifest rule reimplemented per call site and drifting.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import math
import os
import secrets
import threading
from collections import OrderedDict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

REPO_ROOT = Path(__file__).resolve().parents[2]

#: What ``classify_frame`` can return.
FRAME_MAPPED = "mapped"
FRAME_DECODED = "decoded"
FRAME_SYNTHETIC = "synthetic"

#: Sidecar schema version. v1 was the unsigned ``{"decoded_frames": [...]}``
#: blob any text editor could author; it is refused on read, not upgraded.
LOG_VERSION = 2
SIGNATURE_ALG = "HMAC-SHA256"

#: Where the per-installation signing key lives when ``AIC_PROVENANCE_KEY`` is
#: unset. Under ``runs/``, which .gitignore already keeps out of history.
DEFAULT_KEY_PATH = REPO_ROOT / "runs" / ".aic_provenance_key"


class ProvenanceError(Exception):
    """A provenance log could not be trusted. Never downgrade this to a warning."""


# --------------------------------------------------------------------------- #
# per-frame classification — one rule, both call sites
# --------------------------------------------------------------------------- #


def classify_frame(
    video_id: str,
    frame_id: int,
    *,
    mapped: set[tuple[str, int]] | None,
    ranges: Mapping[str, tuple[int, int]],
    decoded: set[tuple[str, int]] | None,
) -> tuple[str, str]:
    """``(class, detail)`` for one submitted ``(video_id, frame_id)``.

    ``decoded=None`` means decoded frames are not being accepted at all (the
    default, fail-closed gate) — everything that is not a keyframe is
    ``synthetic`` and ``detail`` stays empty, which is the message the
    mapped-only validator has always produced.

    ``detail`` is the clause appended to "``V:F`` is not a mapped keyframe
    frame_id"; the wording is load-bearing for the operator, who needs to know
    whether the id is off the end of the video or merely unattested.
    """
    if mapped is not None and (video_id, frame_id) in mapped:
        return FRAME_MAPPED, ""
    lo, hi = ranges.get(video_id, (0, -1))
    in_span = lo <= frame_id <= hi
    if decoded is None:
        return FRAME_SYNTHETIC, ""
    if not in_span:
        return FRAME_SYNTHETIC, f" and is outside that video's frame span [{lo},{hi}]"
    if (video_id, frame_id) in decoded:
        return FRAME_DECODED, ""
    return FRAME_SYNTHETIC, " and is not in the decoded-frames log (never passed through A4)"


def corpus_membership(corpus) -> tuple[set[tuple[str, int]], dict[str, tuple[int, int]]]:
    """``({(video_id, frame_idx)}, {video_id: (min, max)})`` from a loaded corpus.

    Takes an already-loaded ``Corpus`` so the API can reuse the one the search
    service is holding: the export path must not re-read 177,321 rows off disk
    to answer a question the in-memory corpus already answers.
    """
    mapped = {(r.video_id, r.frame_idx) for r in corpus.rows}
    ranges: dict[str, tuple[int, int]] = {}
    for row in corpus.rows:
        lo, hi = ranges.get(row.video_id, (row.frame_idx, row.frame_idx))
        ranges[row.video_id] = (min(lo, row.frame_idx), max(hi, row.frame_idx))
    return mapped, ranges


# --------------------------------------------------------------------------- #
# the ledger: what THIS process really decoded
# --------------------------------------------------------------------------- #


class DecodeLedger:
    """Bounded, thread-safe set of ``(video_id, frame_idx)`` the server decoded.

    Bounded because an operator scrubbing filmstrips all evening would otherwise
    grow it without limit; LRU by insertion, same policy as ``FrameCache``, and
    far larger than one review session's picks. Eviction can only ever *remove*
    provenance, so the failure direction is a refused frame, never a blessed one.
    """

    def __init__(self, capacity: int = 50_000) -> None:
        self.capacity = capacity
        self._items: OrderedDict[tuple[str, int], dict[str, Any]] = OrderedDict()
        self._lock = threading.Lock()

    def attest(
        self, video_id: str, frame_idx: int, metadata: Mapping[str, Any] | None = None
    ) -> None:
        """Record an exact decode plus server-authored reproducibility metadata."""
        with self._lock:
            key = (str(video_id), int(frame_idx))
            record = dict(metadata or {})
            record.update(
                video_id=key[0],
                decoder_ordinal=key[1],
                serialized_frame_id=key[1],
                serialization_rule="DECODER_ORDINAL_N",
                numbering_evidence_class="VIDEO_BACKED_N_OR_N_PLUS_1",
            )
            record.setdefault(
                "decoded_at", datetime.now(timezone.utc).isoformat(timespec="seconds")
            )
            self._items[key] = record
            self._items.move_to_end(key)
            while len(self._items) > self.capacity:
                self._items.popitem(last=False)

    def was_decoded(self, video_id: str, frame_idx: int) -> bool:
        with self._lock:
            return (str(video_id), int(frame_idx)) in self._items

    def snapshot(self) -> set[tuple[str, int]]:
        with self._lock:
            return set(self._items)

    def metadata(self, video_id: str, frame_idx: int) -> dict[str, Any] | None:
        """A copy of the trusted record, never the mutable ledger value."""
        with self._lock:
            value = self._items.get((str(video_id), int(frame_idx)))
            return dict(value) if value is not None else None

    def clear(self) -> None:
        with self._lock:
            self._items.clear()

    def __len__(self) -> int:
        with self._lock:
            return len(self._items)


#: Process-wide ledger. ``backend/aic/frames`` writes to it; ``/export`` reads it.
DECODE_LEDGER = DecodeLedger()


def persisted_attestation_contract_problem(
    persisted: Mapping[str, Any] | None,
    video_id: str,
    frame_idx: int,
) -> str:
    """Return why a stored intermediate claim cannot name this exact frame."""

    if not isinstance(persisted, Mapping) or not persisted:
        return "persisted intermediate provenance is missing"
    expected_video = str(video_id)
    expected_frame = int(frame_idx)
    if str(persisted.get("video_id") or "") != expected_video:
        return "persisted attestation names the wrong video"
    if str(persisted.get("source_video") or "") != expected_video:
        return "persisted attestation source video does not match the submitted video"
    for field in ("decoder_ordinal", "serialized_frame_id"):
        try:
            value = int(persisted.get(field))
        except (TypeError, ValueError):
            return f"persisted attestation has no valid {field}"
        if value != expected_frame:
            return f"persisted attestation {field} does not match frame {expected_frame}"
    if persisted.get("serialization_rule") != "DECODER_ORDINAL_N":
        return "persisted attestation has an unsupported serialization rule"
    for field in ("video_stable_identity", "pixel_sha256"):
        value = str(persisted.get(field) or "")
        if len(value) != 64 or any(char not in "0123456789abcdefABCDEF" for char in value):
            return f"persisted attestation has no valid {field}"
    try:
        pts = float(persisted.get("decoded_pts_time"))
    except (TypeError, ValueError):
        return "persisted attestation has no valid decoded_pts_time"
    if not math.isfinite(pts) or pts < 0:
        return "persisted attestation has an invalid decoded_pts_time"
    shape = persisted.get("pixel_shape")
    if not isinstance(shape, (list, tuple)) or not shape:
        return "persisted attestation has no pixel_shape"
    return ""


def attestation_problem(
    persisted: Mapping[str, Any] | None,
    current: Mapping[str, Any] | None,
    video_id: str,
    frame_idx: int,
) -> str:
    """Compare stored immutable evidence with a current server decode record."""

    problem = persisted_attestation_contract_problem(persisted, video_id, frame_idx)
    if problem:
        return problem
    if not isinstance(current, Mapping) or not current:
        return "the current server has not revalidated this intermediate frame"
    assert persisted is not None
    for field in (
        "video_id",
        "source_video",
        "decoder_ordinal",
        "serialized_frame_id",
        "serialization_rule",
        "video_stable_identity",
        "pixel_sha256",
    ):
        if persisted.get(field) != current.get(field):
            return f"revalidated {field} does not match persisted attestation"
    if list(persisted.get("pixel_shape") or []) != list(current.get("pixel_shape") or []):
        return "revalidated pixel_shape does not match persisted attestation"
    try:
        persisted_pts = float(persisted.get("decoded_pts_time"))
        current_pts = float(current.get("decoded_pts_time"))
    except (TypeError, ValueError):
        return "revalidated decoded_pts_time is invalid"
    if not math.isclose(persisted_pts, current_pts, rel_tol=0.0, abs_tol=1e-6):
        return "revalidated decoded_pts_time does not match persisted attestation"
    return ""


# --------------------------------------------------------------------------- #
# signing the sidecar
# --------------------------------------------------------------------------- #


def _key_material(*, key_path: Path | None = None, env: Mapping[str, str] | None = None) -> bytes:
    """The HMAC key: ``AIC_PROVENANCE_KEY`` if set, else a generated key file.

    The file is created on first use with 32 bytes from ``secrets`` — an
    operator never has to configure anything, and two machines that legitimately
    need to verify each other's logs share the key explicitly through the env
    var rather than by accident.
    """
    environ = os.environ if env is None else env
    configured = environ.get("AIC_PROVENANCE_KEY", "").strip()
    if configured:
        return configured.encode("utf-8")
    path = DEFAULT_KEY_PATH if key_path is None else key_path
    if path.is_file():
        material = path.read_bytes().strip()
        if material:
            return material
    path.parent.mkdir(parents=True, exist_ok=True)
    material = secrets.token_hex(32).encode("ascii")
    path.write_bytes(material)
    return material


def key_id(*, key_path: Path | None = None, env: Mapping[str, str] | None = None) -> str:
    """Short fingerprint of the signing key, so a mismatch names itself."""
    return hashlib.sha256(_key_material(key_path=key_path, env=env)).hexdigest()[:16]


def _canonical(pairs: list[list[Any]]) -> bytes:
    return json.dumps(
        {"version": LOG_VERSION, "decoded_frames": pairs},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")


def build_signed_log(
    pairs: Iterable[tuple[str, int]],
    *,
    key_path: Path | None = None,
    env: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """The signed sidecar body for a set of server-attested frames.

    Sorted so the bytes are a function of the set alone: two exports of the same
    picks produce the same signature, which makes a diff meaningful.
    """
    listed = [[str(v), int(f)] for v, f in sorted({(str(v), int(f)) for v, f in pairs})]
    material = _key_material(key_path=key_path, env=env)
    signature = hmac.new(material, _canonical(listed), hashlib.sha256).hexdigest()
    return {
        "version": LOG_VERSION,
        "decoded_frames": listed,
        "signature": {
            "alg": SIGNATURE_ALG,
            "key_id": hashlib.sha256(material).hexdigest()[:16],
            "value": signature,
        },
    }


def load_signed_log(
    data: Mapping[str, Any],
    *,
    key_path: Path | None = None,
    env: Mapping[str, str] | None = None,
) -> set[tuple[str, int]]:
    """Verify a sidecar and return its pairs, or raise ``ProvenanceError``.

    Every refusal path here is a refusal, never an empty set: an unsigned log and
    a log that legitimately recorded nothing are different facts, and collapsing
    them would let "delete the signature" read as "nothing was decoded" — which
    passes a gate that only rejects *wrong* provenance.
    """
    version = data.get("version")
    if version != LOG_VERSION:
        raise ProvenanceError(
            f"decoded-frames log is version {version!r}, expected {LOG_VERSION}. An "
            f"unsigned v1 log is not accepted — re-export from /api/aic/export to get "
            f"a signed one."
        )
    signature = data.get("signature")
    if not isinstance(signature, Mapping):
        raise ProvenanceError("decoded-frames log has no signature block")
    if signature.get("alg") != SIGNATURE_ALG:
        raise ProvenanceError(f"unsupported signature alg {signature.get('alg')!r}")
    raw_pairs = data.get("decoded_frames", [])
    try:
        listed = [[str(v), int(f)] for v, f in raw_pairs]
    except (TypeError, ValueError) as exc:
        raise ProvenanceError(f"decoded_frames is not a list of [video_id, frame_id]: {exc}")
    material = _key_material(key_path=key_path, env=env)
    expected = hmac.new(material, _canonical(listed), hashlib.sha256).hexdigest()
    got = str(signature.get("value", ""))
    if not hmac.compare_digest(expected, got):
        mine = hashlib.sha256(material).hexdigest()[:16]
        theirs = signature.get("key_id")
        hint = (
            f" (log was signed with key_id {theirs}, this machine has {mine})"
            if theirs != mine
            else " — the file was edited after it was written"
        )
        raise ProvenanceError(f"decoded-frames log signature does not verify{hint}")
    return {(v, f) for v, f in listed}
