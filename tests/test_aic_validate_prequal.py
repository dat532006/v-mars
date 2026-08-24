from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from backend.aic.corpus import Corpus, CorpusRow, save_corpus
from scripts.validate_submission import (
    validate_aic_prequal_csv,
    validate_aic_ranked_csv,
)

FIELDNAMES = ["query_id", "rank", "video_id", "frame_id", "answer_text"]
VALIDATOR = Path(__file__).resolve().parent.parent / "scripts" / "validate_submission.py"


def _write(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        writer.writeheader()
        for row in rows:
            writer.writerow({**{field: "" for field in FIELDNAMES}, **row})


def _build_corpus(path: Path) -> None:
    rows = [
        CorpusRow(
            row=0,
            video_id="V1",
            n=1,
            frame_idx=100,
            pts_time=0.0,
            shot_id=0,
        )
    ]
    save_corpus(Corpus(features=np.zeros((1, 512), dtype=np.float32), rows=rows), path)


def test_defaults_only_still_catches_negative_frame_id(tmp_path: Path) -> None:
    submission = tmp_path / "submission.csv"
    _write(
        submission,
        [
            {
                "query_id": "qa1",
                "rank": 1,
                "video_id": "UNKNOWN",
                "frame_id": "-7",
                "answer_text": "",
            },
            {
                "query_id": "kis1",
                "rank": 1,
                "video_id": "UNKNOWN",
                "frame_id": "1,2,3,4",
            },
        ],
    )

    result = validate_aic_ranked_csv(str(submission))

    # Negative ids are intrinsically invalid. Empty QA, unknown video, and KIS
    # cardinality remain dependency-aware checks and require the prequal profile.
    assert result["valid"] is False
    assert any("frame_id must be >= 0" in error["message"] for error in result["errors"])


def test_frame_zero_is_valid(tmp_path: Path) -> None:
    submission = tmp_path / "submission.csv"
    _write(
        submission,
        [{"query_id": "q1", "rank": 1, "video_id": "V1", "frame_id": "0"}],
    )

    result = validate_aic_ranked_csv(str(submission))

    assert result["valid"] is True


def test_rank_zero_has_direct_error(tmp_path: Path) -> None:
    submission = tmp_path / "submission.csv"
    _write(
        submission,
        [{"query_id": "q1", "rank": 0, "video_id": "V1", "frame_id": "0"}],
    )

    result = validate_aic_ranked_csv(str(submission))

    assert result["valid"] is False
    assert any("rank must be >= 1" in error["message"] for error in result["errors"])


def test_duplicate_frame_across_rows_is_warning(tmp_path: Path) -> None:
    submission = tmp_path / "submission.csv"
    _write(
        submission,
        [
            {"query_id": "q1", "rank": 1, "video_id": "V1", "frame_id": "10"},
            {"query_id": "q1", "rank": 2, "video_id": "V1", "frame_id": "10"},
        ],
    )

    result = validate_aic_ranked_csv(str(submission))

    assert result["valid"] is True
    assert any("duplicate (video_id, frame_id)" in warning for warning in result["warnings"])


def test_duplicate_frame_becomes_an_error_under_the_opt_in_gate(tmp_path: Path) -> None:
    """F3: the runbook needs the WARN to be a hard stop before a freeze.

    Default stays a warning — a submission carrying a duplicate slot is still
    well-formed, and the Round 1 fallback path relies on that. But the rehearsal
    shipped 43 of them and the only signal an operator had was counting WARN
    lines by eye, which is how q8's second collision group survived review.
    """
    submission = tmp_path / "submission.csv"
    _write(
        submission,
        [
            {"query_id": "q1", "rank": 1, "video_id": "V1", "frame_id": "10"},
            {"query_id": "q1", "rank": 2, "video_id": "V1", "frame_id": "10"},
        ],
    )

    result = validate_aic_ranked_csv(str(submission), fail_on_duplicate_slots=True)

    assert result["valid"] is False
    assert any("duplicate (video_id, frame_id)" in error["message"] for error in result["errors"])
    # Reported once, in one place: an error here must not also leave a warning
    # behind for a counter somewhere else to double-count.
    assert not any("duplicate (video_id, frame_id)" in warning for warning in result["warnings"])


def test_the_duplicate_gate_reaches_the_prequal_profile(tmp_path: Path) -> None:
    submission = tmp_path / "submission.csv"
    _write(
        submission,
        [
            {"query_id": "q1", "rank": 1, "video_id": "V1", "frame_id": "100"},
            {"query_id": "q1", "rank": 2, "video_id": "V1", "frame_id": "100"},
        ],
    )
    corpus = tmp_path / "corpus"
    _build_corpus(corpus)
    manifest = {"q1": {"type": "kis", "n_events": None}}

    clean = validate_aic_prequal_csv(str(submission), manifest=manifest, corpus_dir=corpus)
    gated = validate_aic_prequal_csv(
        str(submission), manifest=manifest, corpus_dir=corpus, fail_on_duplicate_slots=True
    )

    assert clean["valid"] is True
    assert gated["valid"] is False


def test_a_clean_file_passes_the_duplicate_gate(tmp_path: Path) -> None:
    submission = tmp_path / "submission.csv"
    _write(
        submission,
        [
            {"query_id": "q1", "rank": 1, "video_id": "V1", "frame_id": "10"},
            {"query_id": "q1", "rank": 2, "video_id": "V1", "frame_id": "20"},
        ],
    )

    assert validate_aic_ranked_csv(str(submission), fail_on_duplicate_slots=True)["valid"] is True


def test_duplicate_inside_one_trake_tuple_is_not_warned(tmp_path: Path) -> None:
    submission = tmp_path / "submission.csv"
    _write(
        submission,
        [{"query_id": "t1", "rank": 1, "video_id": "V1", "frame_id": "10,10"}],
    )

    result = validate_aic_ranked_csv(str(submission))

    assert not any("duplicate (video_id, frame_id)" in warning for warning in result["warnings"])


def test_function_rejects_missing_flag_dependencies() -> None:
    with pytest.raises(ValueError, match="corpus_dir"):
        validate_aic_ranked_csv("missing.csv", mapped_only=True)
    with pytest.raises(ValueError, match="expect_slots"):
        validate_aic_ranked_csv("missing.csv", strict_slots=True)


def test_prequal_wrapper_stamps_profile_and_pins_mapped_only(tmp_path: Path) -> None:
    corpus_dir = tmp_path / "corpus"
    _build_corpus(corpus_dir)
    manifest = {"q1": {"type": "kis", "n_events": None}}
    submission = tmp_path / "submission.csv"
    _write(
        submission,
        [{"query_id": "q1", "rank": 1, "video_id": "V1", "frame_id": "101"}],
    )

    result = validate_aic_prequal_csv(
        str(submission),
        manifest=manifest,
        corpus_dir=corpus_dir,
    )

    assert result["profile"] == "prequal"
    assert result["valid"] is False
    assert any("not a mapped keyframe" in error["message"] for error in result["errors"])


@pytest.mark.parametrize(
    "extra_args",
    [
        ["--format", "aic_ranked_csv", "--mapped-only"],
        ["--format", "aic_ranked_csv", "--strict-slots"],
        ["--format", "generic_csv", "--query-manifest", "manifest.jsonl"],
    ],
)
def test_cli_flag_misuse_exits_two(tmp_path: Path, extra_args: list[str]) -> None:
    submission = tmp_path / "submission.csv"
    _write(
        submission,
        [{"query_id": "q1", "rank": 1, "video_id": "V1", "frame_id": "0"}],
    )

    result = subprocess.run(
        [sys.executable, str(VALIDATOR), str(submission), *extra_args],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 2, result.stdout + result.stderr


def test_official_zip_cli_requires_manifest_by_default(tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, str(VALIDATOR), str(tmp_path), "--format", "official_zip"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2
    assert "requires --query-manifest" in result.stderr


def test_official_zip_cli_allows_explicit_format_only_diagnostic(tmp_path: Path) -> None:
    result = subprocess.run(
        [
            sys.executable,
            str(VALIDATOR),
            str(tmp_path),
            "--format",
            "official_zip",
            "--diagnostic-no-manifest",
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    assert "requires --query-manifest" not in result.stderr


def _build_corpus_span(path: Path) -> None:
    """A video whose keyframes span frames 100..200 — two shipped pictures.

    ``_build_corpus`` has a single keyframe, so every other index is outside the
    span and the decoded-frame allowance has nothing to allow. The A4 case needs
    a *gap* between keyframes, because that gap is exactly where the answer
    usually is.
    """
    rows = [
        CorpusRow(row=0, video_id="V1", n=1, frame_idx=100, pts_time=4.0, shot_id=0),
        CorpusRow(row=1, video_id="V1", n=2, frame_idx=200, pts_time=8.0, shot_id=1),
    ]
    save_corpus(Corpus(features=np.zeros((2, 512), dtype=np.float32), rows=rows), path)


def _write_decoded_frames_log(path: Path, pairs: list[tuple[str, int]]) -> None:
    """The ``<ranked_csv>.decoded_frames.json`` sidecar ``/api/aic/export`` writes.

    Signed since F-PROV-002: the validator verifies this file rather than
    believing it, so a fixture that writes the old unsigned shape is testing a
    format the product no longer accepts. The unsigned and edited cases have
    their own tests in ``tests/test_aic_frame_provenance.py``.
    """
    from backend.aic.provenance import build_signed_log

    path.write_text(json.dumps(build_signed_log(pairs)), encoding="utf-8")


def _decoded_frame_result(tmp_path: Path, frame_id: str, **kwargs) -> dict:
    corpus_dir = tmp_path / "corpus"
    _build_corpus_span(corpus_dir)
    submission = tmp_path / "submission.csv"
    _write(submission, [{"query_id": "q1", "rank": 1, "video_id": "V1", "frame_id": frame_id}])
    return validate_aic_prequal_csv(
        str(submission),
        manifest={"q1": {"type": "kis", "n_events": None}},
        corpus_dir=corpus_dir,
        **kwargs,
    )


def test_prequal_still_rejects_a_non_keyframe_id_by_default(tmp_path: Path) -> None:
    """The A4 allowance must be opt-in — the default gate does not move."""
    result = _decoded_frame_result(tmp_path, "150")

    assert result["valid"] is False
    assert result["allow_decoded_frames"] is False
    assert any("not a mapped keyframe" in error["message"] for error in result["errors"])


def test_prequal_accepts_a_decoded_frame_inside_the_video_span(tmp_path: Path) -> None:
    """A4: a frame the operator decoded between two keyframes is submittable.

    Under mapped-only this row was rejected as if it were an interpolated guess,
    which would have made the whole filmstrip unusable for a real submission.
    The row must be *both* inside the span *and* in the decoded-frames log —
    this test proves the accept path when both hold.
    """
    log = tmp_path / "decoded.json"
    _write_decoded_frames_log(log, [("V1", 150)])

    result = _decoded_frame_result(
        tmp_path, "150", allow_decoded_frames=True, decoded_frames_log=log
    )

    assert result["valid"] is True, result["errors"]
    assert result["allow_decoded_frames"] is True
    # Allowed, never silent: the operator can count the rows resting on a decode.
    assert any("decoded (non-keyframe) frame_id" in w for w in result["warnings"])
    assert any("V1:150" in w for w in result["warnings"])


def test_decoded_frame_rows_counts_decodes_not_every_warning(tmp_path: Path) -> None:
    """``decoded_frame_rows`` must not count unrelated warnings.

    ``aic_pack_submission.py`` writes this number into ``pack_verdict.json`` as
    "rows resting on a server-attested decode". It used to be ``len(warnings)``,
    so a mapped-only pack that merely repeated a ``(video_id, frame_id)`` — which
    re-centring on shot midpoints does produce — reported dozens of decoded rows
    while carrying no sidecar at all.
    """
    corpus_dir = tmp_path / "corpus"
    _build_corpus_span(corpus_dir)
    submission = tmp_path / "submission.csv"
    _write(
        submission,
        [
            {"query_id": "q1", "rank": 1, "video_id": "V1", "frame_id": "100"},
            {"query_id": "q1", "rank": 2, "video_id": "V1", "frame_id": "100"},
        ],
    )

    result = validate_aic_ranked_csv(str(submission), corpus_dir=corpus_dir, mapped_only=True)

    assert result["valid"] is True, result["errors"]
    assert any("duplicate (video_id, frame_id)" in w for w in result["warnings"])
    assert result["decoded_frame_rows"] == 0


def test_decoded_frame_rows_counts_the_decoded_row(tmp_path: Path) -> None:
    log = tmp_path / "decoded.json"
    _write_decoded_frames_log(log, [("V1", 150)])

    result = _decoded_frame_result(
        tmp_path, "150", allow_decoded_frames=True, decoded_frames_log=log
    )

    assert result["decoded_frame_rows"] == 1


def test_prequal_rejects_a_span_id_missing_from_the_decoded_log(tmp_path: Path) -> None:
    """The regression this whole mechanism exists for.

    ``--density`` fills slots with an integer strictly between two keyframes
    of the same video (backend/aic/densify.py) — exactly the shape of id the
    span check alone would accept. Frame 150 sits in [100,200] just like the
    accept-path test above, but with an empty log there is no evidence a
    human ever looked at it, so it must still be rejected even though it is
    "inside the span".
    """
    log = tmp_path / "decoded.json"
    _write_decoded_frames_log(log, [])  # nothing was ever decoded and picked

    result = _decoded_frame_result(
        tmp_path, "150", allow_decoded_frames=True, decoded_frames_log=log
    )

    assert result["valid"] is False
    assert any("not in the decoded-frames log" in error["message"] for error in result["errors"])


def test_the_allowance_still_rejects_an_id_outside_the_video(tmp_path: Path) -> None:
    """Past the last keyframe there is no evidence the frame exists at all.

    Frame 5000 is put in the log too, so this isolates the span check: even a
    logged decode cannot resurrect a frame the video doesn't have.
    """
    log = tmp_path / "decoded.json"
    _write_decoded_frames_log(log, [("V1", 5000)])

    result = _decoded_frame_result(
        tmp_path, "5000", allow_decoded_frames=True, decoded_frames_log=log
    )

    assert result["valid"] is False
    assert any("[100,200]" in error["message"] for error in result["errors"])


def test_the_allowance_is_refused_without_mapped_only() -> None:
    # Nothing rejects a non-keyframe id when mapped_only is off, so the flag
    # would read like a safety decision while doing nothing.
    with pytest.raises(ValueError, match="allow_decoded_frames"):
        validate_aic_ranked_csv("missing.csv", allow_decoded_frames=True)


def test_the_allowance_is_refused_without_a_decoded_frames_log(tmp_path: Path) -> None:
    # Without the log this degrades to "accept anything in span", which is
    # indistinguishable from a --density guess — the flag must refuse to run
    # that way rather than silently reopening the hole mapped_only closed.
    corpus_dir = tmp_path / "corpus"
    _build_corpus_span(corpus_dir)
    with pytest.raises(ValueError, match="decoded_frames_log"):
        validate_aic_ranked_csv(
            "missing.csv",
            mapped_only=True,
            corpus_dir=corpus_dir,
            allow_decoded_frames=True,
        )


def test_cli_refuses_allow_decoded_frames_on_its_own(tmp_path: Path) -> None:
    submission = tmp_path / "submission.csv"
    _write(submission, [{"query_id": "q1", "rank": 1, "video_id": "V1", "frame_id": "0"}])

    result = subprocess.run(
        [
            sys.executable,
            str(VALIDATOR),
            str(submission),
            "--format",
            "aic_ranked_csv",
            "--allow-decoded-frames",
        ],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 2, result.stdout + result.stderr


def test_cli_refuses_allow_decoded_frames_without_a_decoded_frames_log(tmp_path: Path) -> None:
    submission = tmp_path / "submission.csv"
    _write(submission, [{"query_id": "q1", "rank": 1, "video_id": "V1", "frame_id": "0"}])

    result = subprocess.run(
        [
            sys.executable,
            str(VALIDATOR),
            str(submission),
            "--format",
            "aic_ranked_csv",
            "--mapped-only",
            "--corpus-dir",
            str(tmp_path / "corpus"),
            "--allow-decoded-frames",
        ],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 2, result.stdout + result.stderr
