"""``backend/aic/official.py`` — the manifest-identity rule shared by
``/api/aic/export`` and the CLI packer (R5).

Pure-function unit tests. The HTTP-level and CLI-level regression tests for
the same rule live in ``tests/test_aic_service_api.py`` and
``tests/test_aic_pack_submission.py`` respectively — this file is for the
config parsing and the identity check in isolation, without a server or a
subprocess.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from backend.aic.official import is_official_manifest, load_official_config, sha256_file

# --------------------------------------------------------------------------- #
# load_official_config
# --------------------------------------------------------------------------- #


def test_defaults_match_the_shipped_configuration() -> None:
    config = load_official_config(env={})
    assert config.manifest_path == Path("data/eval/query_manifest_btc.jsonl")
    assert config.expected_queries == 100
    assert config.sha256_pin is None


def test_a_malformed_expected_queries_raises_a_named_runtime_error() -> None:
    """R5-03: before this, a bad ``AIC_EXPECTED_QUERIES`` crashed the whole API
    at import with a bare ``ValueError`` out of ``int()`` — no mention of which
    variable, or what a valid value looks like.
    """
    with pytest.raises(RuntimeError, match="AIC_EXPECTED_QUERIES") as excinfo:
        load_official_config(env={"AIC_EXPECTED_QUERIES": "one hundred"})
    assert "one hundred" in str(excinfo.value)
    assert "100" in str(excinfo.value)  # an example of a valid value


def test_zero_expected_queries_is_rejected() -> None:
    with pytest.raises(RuntimeError, match="AIC_EXPECTED_QUERIES"):
        load_official_config(env={"AIC_EXPECTED_QUERIES": "0"})


def test_a_negative_expected_queries_is_rejected() -> None:
    with pytest.raises(RuntimeError, match="AIC_EXPECTED_QUERIES"):
        load_official_config(env={"AIC_EXPECTED_QUERIES": "-5"})


def test_a_custom_manifest_and_count_are_honoured() -> None:
    config = load_official_config(
        env={"AIC_OFFICIAL_MANIFEST": "data/eval/other.jsonl", "AIC_EXPECTED_QUERIES": "42"}
    )
    assert config.manifest_path == Path("data/eval/other.jsonl")
    assert config.expected_queries == 42


@pytest.mark.parametrize("blank", ["", "   ", "\t"])
def test_a_blank_manifest_variable_falls_back_to_the_default(blank: str) -> None:
    """R6-07: ``AIC_OFFICIAL_MANIFEST=`` used to become ``Path("")`` == ``.``.

    A directory can never equal any pack's manifest *file*, so the gate did not
    get laxer — it got absolute: no submission at all could be official, and the
    packer would refuse a perfectly valid competition pack. One blank line in a
    shell profile was enough. Fail-closed in the wrong direction is still a
    failure on the day.
    """
    config = load_official_config(env={"AIC_OFFICIAL_MANIFEST": blank})

    assert config.manifest_path == Path("data/eval/query_manifest_btc.jsonl")
    assert config.manifest_path != Path("")


@pytest.mark.parametrize("blank", ["", "   "])
def test_a_blank_expected_queries_falls_back_instead_of_aborting_start(blank: str) -> None:
    """Same root cause: blank means "unset", not "configured to nothing".

    Before this, a blank value reached ``int()`` and turned into a config
    RuntimeError at import — i.e. the API refusing to start at all, which during
    a round is the worst available outcome.
    """
    assert load_official_config(env={"AIC_EXPECTED_QUERIES": blank}).expected_queries == 100


def test_sha_pin_unset_by_default() -> None:
    assert load_official_config(env={}).sha256_pin is None


def test_sha_pin_accepted_and_lowercased() -> None:
    config = load_official_config(env={"AIC_OFFICIAL_MANIFEST_SHA256": "A" * 64})
    assert config.sha256_pin == "a" * 64


def test_a_malformed_sha_pin_raises() -> None:
    with pytest.raises(RuntimeError, match="AIC_OFFICIAL_MANIFEST_SHA256"):
        load_official_config(env={"AIC_OFFICIAL_MANIFEST_SHA256": "not-a-hash"})


def test_a_wrong_length_sha_pin_raises() -> None:
    with pytest.raises(RuntimeError, match="AIC_OFFICIAL_MANIFEST_SHA256"):
        load_official_config(env={"AIC_OFFICIAL_MANIFEST_SHA256": "abc123"})


# --------------------------------------------------------------------------- #
# is_official_manifest
# --------------------------------------------------------------------------- #

_OFFICIAL = Path("/repo/data/eval/query_manifest_btc.jsonl")


def test_none_path_is_never_official() -> None:
    assert not is_official_manifest(None, 100, official_path=_OFFICIAL, expected_queries=100)


def test_matching_path_and_count_is_official() -> None:
    assert is_official_manifest(_OFFICIAL, 100, official_path=_OFFICIAL, expected_queries=100)


def test_a_different_path_is_not_official_even_with_the_right_count() -> None:
    """R4-01 case B/D: a byte-identical copy under another name."""
    other = Path("/repo/data/eval/debug_manifest.jsonl")
    assert not is_official_manifest(other, 100, official_path=_OFFICIAL, expected_queries=100)


def test_a_truncated_official_file_is_not_official() -> None:
    assert not is_official_manifest(_OFFICIAL, 99, official_path=_OFFICIAL, expected_queries=100)


def test_no_sha_pin_configured_skips_the_content_check() -> None:
    """The pre-R5-05 behaviour, kept as the default so a deployment that never
    sets AIC_OFFICIAL_MANIFEST_SHA256 sees no change."""
    assert is_official_manifest(
        _OFFICIAL,
        100,
        official_path=_OFFICIAL,
        expected_queries=100,
        sha256_pin=None,
        manifest_sha256="anything-or-nothing",
    )


def test_sha_pin_set_and_matching_is_official() -> None:
    digest = "a" * 64
    assert is_official_manifest(
        _OFFICIAL,
        100,
        official_path=_OFFICIAL,
        expected_queries=100,
        sha256_pin=digest,
        manifest_sha256=digest,
    )


def test_sha_pin_set_and_mismatched_is_not_official() -> None:
    """R5-05: an operator overwriting the official path in place with
    different rows but the same line count would otherwise pass both the path
    and count checks."""
    assert not is_official_manifest(
        _OFFICIAL,
        100,
        official_path=_OFFICIAL,
        expected_queries=100,
        sha256_pin="a" * 64,
        manifest_sha256="b" * 64,
    )


def test_sha256_file_matches_hashlib(tmp_path) -> None:
    import hashlib

    target = tmp_path / "x.jsonl"
    target.write_bytes(b'{"query_id": "q1", "type": "kis"}\n' * 3)
    assert sha256_file(target) == hashlib.sha256(target.read_bytes()).hexdigest()
