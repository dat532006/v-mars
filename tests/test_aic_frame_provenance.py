"""Frame provenance is per frame, and the server is the one who attests it.

Round 7 (Codex F-PROV-001 / F-PROV-002). Two holes on the path to
``upload_ready``, both reproduced before these tests were written:

1. ``upload_ready`` was the AND of a *format* validator, a coverage count and a
   manifest identity. None of them ask what a ``frame_id`` refers to — the
   official ZIP validator's whole frame check is "parses as a non-negative
   integer". A 100-query pack with one synthetic id came back ``upload_ready:
   true`` while ``--mapped-only`` rejected the same rows.
2. "the operator decoded this frame" was a single boolean **sent by the client**
   covering a whole answer. Picking one moment of a four-event TRAKE tuple wrote
   all four frames into the provenance log, and a hand-written request or an
   edit to the unsigned JSON sidecar did the same with no UI involved.

Every test here fails on the pre-fix code. The positive cases are here for the
same reason as the negative ones: a gate that rejects everything is not a fixed
gate, it is a broken one.
"""

from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from backend.aic import provenance
from backend.aic.corpus import Corpus, CorpusRow, save_corpus
from backend.aic.provenance import (
    FRAME_DECODED,
    FRAME_MAPPED,
    FRAME_SYNTHETIC,
    DecodeLedger,
    ProvenanceError,
    build_signed_log,
    classify_frame,
    load_signed_log,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
PACKER = REPO_ROOT / "scripts" / "aic_pack_submission.py"

#: Keyframes at 100 and 200; 150 is in-span and NOT a keyframe — the exact shape
#: of both a real A4 decode and a --density guess.
_KEYFRAMES = (100, 200)


@pytest.fixture(autouse=True)
def _isolated_key(tmp_path_factory, monkeypatch):
    """Sign with a per-test key so nothing depends on the machine's key file."""
    monkeypatch.setenv("AIC_PROVENANCE_KEY", "test-key-not-the-real-one")


def _build_corpus(corpus_dir: Path, video_id: str = "V1") -> None:
    rows = [
        CorpusRow(row=i, video_id=video_id, n=i + 1, frame_idx=f, pts_time=f / 25.0, shot_id=i)
        for i, f in enumerate(_KEYFRAMES)
    ]
    features = np.zeros((len(rows), 512), dtype=np.float32)
    save_corpus(Corpus(features=features, rows=rows), corpus_dir)


def _write_ranked(path: Path, frames: list[int], video_id: str = "V1") -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["query_id", "rank", "video_id", "frame_id", "answer_text"])
        for rank, frame in enumerate(frames, start=1):
            writer.writerow(["q101", rank, video_id, frame, ""])


def _manifest(path: Path) -> None:
    path.write_text(json.dumps({"query_id": "q101", "type": "kis"}), encoding="utf-8")


# --------------------------------------------------------------------------- #
# the classifier: one rule, shared by the CLI validator and /export
# --------------------------------------------------------------------------- #


def test_a_keyframe_is_mapped_a_span_id_without_attestation_is_synthetic() -> None:
    mapped = {("V1", 100), ("V1", 200)}
    ranges = {"V1": (100, 200)}

    assert classify_frame("V1", 100, mapped=mapped, ranges=ranges, decoded=set())[0] == FRAME_MAPPED
    kind, detail = classify_frame("V1", 150, mapped=mapped, ranges=ranges, decoded=set())
    assert kind == FRAME_SYNTHETIC
    assert "not in the decoded-frames log" in detail
    kind, _ = classify_frame("V1", 150, mapped=mapped, ranges=ranges, decoded={("V1", 150)})
    assert kind == FRAME_DECODED


def test_an_attested_frame_outside_the_video_span_is_still_synthetic() -> None:
    """Attestation cannot resurrect a frame the video does not have."""
    kind, detail = classify_frame(
        "V1",
        5000,
        mapped={("V1", 100)},
        ranges={"V1": (100, 200)},
        decoded={("V1", 5000)},
    )
    assert kind == FRAME_SYNTHETIC
    assert "[100,200]" in detail


# --------------------------------------------------------------------------- #
# the signed sidecar
# --------------------------------------------------------------------------- #


def test_a_signed_log_round_trips() -> None:
    body = build_signed_log([("V1", 150), ("V1", 120)])
    assert body["version"] == provenance.LOG_VERSION
    # Sorted, so the same picks always produce the same bytes and a diff means
    # something.
    assert body["decoded_frames"] == [["V1", 120], ["V1", 150]]
    assert load_signed_log(body) == {("V1", 120), ("V1", 150)}


def test_an_edited_signed_log_is_refused(tmp_path: Path) -> None:
    """F-PROV-002 negative: 'add a line to the JSON' must stop working."""
    body = build_signed_log([("V1", 150)])
    body["decoded_frames"].append(["V1", 199])  # a frame nobody decoded

    with pytest.raises(ProvenanceError, match="signature does not verify"):
        load_signed_log(body)


def test_an_unsigned_v1_log_is_refused() -> None:
    """The old format was a blob any text editor could author. It is not upgraded."""
    with pytest.raises(ProvenanceError, match="unsigned v1 log is not accepted"):
        load_signed_log({"decoded_frames": [["V1", 150]]})


def test_a_log_signed_with_another_key_names_the_mismatch(monkeypatch) -> None:
    body = build_signed_log([("V1", 150)])
    monkeypatch.setenv("AIC_PROVENANCE_KEY", "a-different-installation")

    with pytest.raises(ProvenanceError, match="key_id"):
        load_signed_log(body)


def test_a_stripped_signature_is_refused_rather_than_read_as_empty() -> None:
    """Deleting the signature must not read as 'nothing was decoded'.

    An empty log and an unverifiable log are different facts. Collapsing them
    would make "remove the signature block" a way past a gate that only rejects
    *wrong* provenance.
    """
    body = build_signed_log([("V1", 150)])
    del body["signature"]

    with pytest.raises(ProvenanceError, match="no signature block"):
        load_signed_log(body)


# --------------------------------------------------------------------------- #
# the ledger
# --------------------------------------------------------------------------- #


def test_the_ledger_only_knows_what_was_attested() -> None:
    ledger = DecodeLedger()
    assert ledger.was_decoded("V1", 150) is False
    ledger.attest("V1", 150)
    assert ledger.was_decoded("V1", 150) is True
    assert ledger.was_decoded("V1", 151) is False


def test_the_ledger_evicts_oldest_first_and_never_grants_on_eviction() -> None:
    ledger = DecodeLedger(capacity=2)
    ledger.attest("V1", 1)
    ledger.attest("V1", 2)
    ledger.attest("V1", 3)

    # Eviction can only remove provenance, so the failure direction is a refused
    # frame — never a blessed one.
    assert ledger.was_decoded("V1", 1) is False
    assert ledger.was_decoded("V1", 3) is True


def test_decoding_a_frame_attests_it(monkeypatch, tmp_path) -> None:
    """The attestation happens at the decode, not at export time.

    Proven against the real ``frames.filmstrip`` with its decode stubbed: what
    matters is that the code path which produces pixels is the code path which
    writes the ledger, so no request field can reach it.
    """
    from backend.aic import frames

    class _Frame:
        def __init__(self, idx):
            self.frame_idx = idx
            self.pts_time = idx / 25.0
            self.nominal_time = idx / 25.0
            self.image = object()

    monkeypatch.setattr(
        frames,
        "probe",
        lambda video_id, **kw: {
            "frames": [_Frame(148), _Frame(149), _Frame(150)],
            "center_frame": 149,
            "video_path": "x.mp4",
            "fps": 25.0,
            "fps_source": "map",
            "radius_frames": 1,
            "stride": 1,
            "seek_exact": True,
        },
    )
    monkeypatch.setattr(frames, "encode_jpeg", lambda image, quality=85: b"jpeg")
    frames.DECODE_LEDGER.clear()

    frames.filmstrip("V9", center_frame=149, cache=frames.FrameCache())

    assert frames.DECODE_LEDGER.was_decoded("V9", 150) is True
    assert frames.DECODE_LEDGER.was_decoded("V9", 999) is False
    frames.DECODE_LEDGER.clear()


# --------------------------------------------------------------------------- #
# F-PROV-001: the CLI packer's upload_ready
# --------------------------------------------------------------------------- #


def _pack(
    tmp_path: Path, frames: list[int], *extra: str
) -> tuple[subprocess.CompletedProcess, dict]:
    corpus_dir = tmp_path / "corpus"
    _build_corpus(corpus_dir)
    ranked = tmp_path / "ranked.csv"
    _write_ranked(ranked, frames)
    manifest = tmp_path / "manifest.jsonl"
    _manifest(manifest)
    out_dir = tmp_path / "pack"

    result = subprocess.run(
        [
            sys.executable,
            str(PACKER),
            str(ranked),
            "--manifest",
            str(manifest),
            "--out-dir",
            str(out_dir),
            "--zip",
            str(out_dir / "submission.zip"),
            "--corpus-dir",
            str(corpus_dir),
            *extra,
        ],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        env={
            **_child_env(),
            "AIC_OFFICIAL_MANIFEST": str(manifest),
            "AIC_EXPECTED_QUERIES": "1",
        },
    )
    verdict_path = out_dir / "pack_verdict.json"
    verdict = json.loads(verdict_path.read_text(encoding="utf-8")) if verdict_path.is_file() else {}
    return result, verdict


def _child_env() -> dict:
    import os

    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env["AIC_PROVENANCE_KEY"] = "test-key-not-the-real-one"
    return env


def test_a_mapped_only_pack_is_upload_ready(tmp_path: Path) -> None:
    """The gate must still pass the good case, or it is not a gate."""
    result, verdict = _pack(tmp_path, [100, 200])

    assert result.returncode == 0, result.stdout + result.stderr
    assert verdict["provenance_valid"] is True
    assert verdict["validator_valid"] is True
    assert verdict["coverage_ok"] is True
    assert verdict["upload_ready"] is True
    # The verdict names the bytes it judged.
    assert len(verdict["ranked_sha256"]) == 64


def test_one_synthetic_frame_makes_an_official_complete_pack_non_ready(tmp_path: Path) -> None:
    """F-PROV-001, the headline case.

    Everything the old gate looked at is perfect: official manifest, full
    coverage, format-valid ZIP, not a debug pack. One frame id in one row is an
    in-span integer that is not a shipped keyframe. That used to be
    ``upload_ready: true``.
    """
    result, verdict = _pack(tmp_path, [100, 150])

    assert result.returncode == 0, result.stdout + result.stderr
    assert verdict["validator_valid"] is True, "the official format gate still passes"
    assert verdict["coverage_ok"] is True, "coverage is still complete"
    assert verdict["manifest_is_official"] is True
    assert verdict["provenance_valid"] is False
    assert verdict["upload_ready"] is False
    assert any("not a mapped keyframe" in e["message"] for e in verdict["provenance_errors"])
    # The artifact itself carries the refusal, because a ZIP outlives its JSON.
    assert (tmp_path / "pack" / "submission_NOT_READY_DO_NOT_UPLOAD.zip").is_file()
    assert (tmp_path / "pack" / "DO_NOT_UPLOAD.txt").is_file()


def test_a_signed_sidecar_makes_a_decoded_frame_packable(tmp_path: Path) -> None:
    """The accept path: a frame the server attested, carried in a signed log."""
    log = tmp_path / "ranked.decoded_frames.json"
    log.write_text(json.dumps(build_signed_log([("V1", 150)])), encoding="utf-8")

    result, verdict = _pack(tmp_path, [100, 150], "--allow-decoded-frames")

    assert result.returncode == 0, result.stdout + result.stderr
    assert verdict["provenance_valid"] is True
    assert verdict["upload_ready"] is True
    assert verdict["decoded_frame_rows"] == 1
    assert verdict["allow_decoded_frames"] is True


def test_a_forged_sidecar_cannot_make_a_synthetic_frame_packable(tmp_path: Path) -> None:
    """F-PROV-002 negative, end to end through the packer.

    The unsigned shape the old validator believed. Writing it by hand is exactly
    how an operator (or anything else) would launder a --density id, and it must
    now fail the whole pack rather than the row.
    """
    log = tmp_path / "ranked.decoded_frames.json"
    log.write_text(json.dumps({"decoded_frames": [["V1", 150]]}), encoding="utf-8")

    result, verdict = _pack(tmp_path, [100, 150], "--allow-decoded-frames")

    assert result.returncode == 0, result.stdout + result.stderr
    assert verdict["provenance_valid"] is False
    assert verdict["upload_ready"] is False
    assert any("log" in e["message"] for e in verdict["provenance_errors"])


def test_an_edited_signed_sidecar_cannot_add_a_frame(tmp_path: Path) -> None:
    """Sign a real pick, then append a second frame by hand."""
    body = build_signed_log([("V1", 120)])
    body["decoded_frames"].append(["V1", 150])
    log = tmp_path / "ranked.decoded_frames.json"
    log.write_text(json.dumps(body), encoding="utf-8")

    result, verdict = _pack(tmp_path, [100, 150], "--allow-decoded-frames")

    assert result.returncode == 0, result.stdout + result.stderr
    assert verdict["provenance_valid"] is False
    assert verdict["upload_ready"] is False


def test_an_unreadable_corpus_fails_closed(tmp_path: Path) -> None:
    """An unverifiable pack is not a verified one."""
    ranked = tmp_path / "ranked.csv"
    _write_ranked(ranked, [100])
    manifest = tmp_path / "manifest.jsonl"
    _manifest(manifest)

    result = subprocess.run(
        [
            sys.executable,
            str(PACKER),
            str(ranked),
            "--manifest",
            str(manifest),
            "--out-dir",
            str(tmp_path / "pack"),
            "--corpus-dir",
            str(tmp_path / "nope"),
        ],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        env={
            **_child_env(),
            "AIC_OFFICIAL_MANIFEST": str(manifest),
            "AIC_EXPECTED_QUERIES": "1",
        },
    )

    verdict = json.loads((tmp_path / "pack" / "pack_verdict.json").read_text(encoding="utf-8"))
    assert result.returncode == 0, result.stdout + result.stderr
    assert verdict["provenance_valid"] is False
    assert verdict["upload_ready"] is False
