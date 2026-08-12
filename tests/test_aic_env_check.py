"""The competition-morning environment gate (C3).

Two real incidents are encoded here. ``AIC_EXPECTED_QUERIES`` ships as 100 — the
internal query set — while a BTC round is 25–35 questions, so an unchanged shell
makes the export gate refuse the real submission. And ``HF_HOME`` was written
into the runbook as one machine's drive letter, which is correct on exactly that
machine.

The gate therefore has to do two things this file checks: count the manifest
rather than trust the variable, and read every path from the environment. It
also has to keep its severities honest — a missing video download is a WARN
because the submission path works without it, and turning that red would teach
an operator to ignore red.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts import aic_env_check as gate


def _manifest(path: Path, count: int) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(json.dumps({"query_id": f"q{i}", "type": "kis"}) for i in range(count)) + "\n",
        encoding="utf-8",
    )
    return path


def _by_name(checks: list[gate.Check], name: str) -> gate.Check:
    for check in checks:
        if check.name == name:
            return check
    raise AssertionError(f"no check named {name!r} in {[c.name for c in checks]}")


# --------------------------------------------------------------------------- #
# the official ruler
# --------------------------------------------------------------------------- #


def test_a_manifest_whose_line_count_matches_passes(tmp_path: Path, monkeypatch) -> None:
    path = _manifest(tmp_path / "pack.jsonl", 25)
    monkeypatch.setenv("AIC_OFFICIAL_MANIFEST", str(path))
    monkeypatch.setenv("AIC_EXPECTED_QUERIES", "25")
    monkeypatch.delenv("AIC_OFFICIAL_MANIFEST_SHA256", raising=False)

    checks = gate.check_official_ruler()
    assert _by_name(checks, "official ruler").status == gate.OK


def test_the_default_100_against_a_25_query_pack_fails_loudly(tmp_path: Path, monkeypatch) -> None:
    """The exact configuration that would refuse the real submission."""
    path = _manifest(tmp_path / "pack.jsonl", 25)
    monkeypatch.setenv("AIC_OFFICIAL_MANIFEST", str(path))
    monkeypatch.setenv("AIC_EXPECTED_QUERIES", "100")
    monkeypatch.delenv("AIC_OFFICIAL_MANIFEST_SHA256", raising=False)

    check = _by_name(gate.check_official_ruler(), "official ruler")
    assert check.status == gate.FAIL
    assert "25" in check.detail and "100" in check.detail
    # The fix line carries the counted number, so nobody has to count again.
    assert '"25"' in check.fix


def test_a_missing_manifest_fails_rather_than_reporting_zero(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AIC_OFFICIAL_MANIFEST", str(tmp_path / "not-here.jsonl"))
    monkeypatch.setenv("AIC_EXPECTED_QUERIES", "25")

    check = _by_name(gate.check_official_ruler(), "official ruler")
    assert check.status == gate.FAIL
    assert "not found" in check.detail


def test_an_unset_manifest_warns_that_the_internal_set_is_in_use(monkeypatch) -> None:
    monkeypatch.delenv("AIC_OFFICIAL_MANIFEST", raising=False)
    monkeypatch.delenv("AIC_EXPECTED_QUERIES", raising=False)

    check = _by_name(gate.check_official_ruler(), "official ruler source")
    assert check.status == gate.WARN
    assert "internal query set" in check.detail


def test_a_broken_expected_queries_value_is_reported_not_raised(monkeypatch) -> None:
    monkeypatch.setenv("AIC_EXPECTED_QUERIES", "twenty-five")
    check = _by_name(gate.check_official_ruler(), "official ruler")
    assert check.status == gate.FAIL


def test_the_content_pin_is_checked_when_configured(tmp_path: Path, monkeypatch) -> None:
    from backend.aic import official

    path = _manifest(tmp_path / "pack.jsonl", 3)
    monkeypatch.setenv("AIC_OFFICIAL_MANIFEST", str(path))
    monkeypatch.setenv("AIC_EXPECTED_QUERIES", "3")
    monkeypatch.setenv("AIC_OFFICIAL_MANIFEST_SHA256", official.sha256_file(path))
    assert _by_name(gate.check_official_ruler(), "manifest content pin").status == gate.OK

    # Same line count, different bytes — the case path+count cannot see.
    path.write_text(path.read_text(encoding="utf-8").replace("q0", "q9"), encoding="utf-8")
    assert _by_name(gate.check_official_ruler(), "manifest content pin").status == gate.FAIL


# --------------------------------------------------------------------------- #
# the model cache
# --------------------------------------------------------------------------- #


def test_hf_home_unset_is_a_hard_failure(monkeypatch) -> None:
    monkeypatch.delenv("HF_HOME", raising=False)
    check = _by_name(gate.check_model_cache(), "HF_HOME")
    assert check.status == gate.FAIL


def test_hf_home_pointing_at_a_missing_directory_fails(tmp_path: Path, monkeypatch) -> None:
    """The runbook's hard-coded drive letter on a machine that lacks it."""
    monkeypatch.setenv("HF_HOME", str(tmp_path / "D-drive-that-is-not-here"))
    check = _by_name(gate.check_model_cache(), "HF_HOME")
    assert check.status == gate.FAIL
    assert "does not exist" in check.detail


def test_an_empty_cache_warns_and_a_populated_one_passes(tmp_path: Path, monkeypatch) -> None:
    home = tmp_path / "hf"
    (home / "hub").mkdir(parents=True)
    monkeypatch.setenv("HF_HOME", str(home))
    assert _by_name(gate.check_model_cache(), "HF_HOME").status == gate.WARN

    repo = home / "hub" / "models--timm--vit_base_patch32_clip_224.openai"
    repo.mkdir(parents=True)
    (repo / "weights.bin").write_bytes(b"0" * 1024)
    check = _by_name(gate.check_model_cache(), "HF_HOME")
    assert check.status == gate.OK
    assert check.data["repos"] == ["models--timm--vit_base_patch32_clip_224.openai"]


def test_the_gate_does_not_claim_to_have_proven_offline_start(tmp_path: Path, monkeypatch) -> None:
    """It reports the cache; the proof is aic_warm_cache.py --check."""
    home = tmp_path / "hf"
    (home / "hub").mkdir(parents=True)
    monkeypatch.setenv("HF_HOME", str(home))
    check = _by_name(gate.check_model_cache(), "offline proof")
    assert check.status == gate.WARN
    assert "aic_warm_cache.py --check" in check.fix


# --------------------------------------------------------------------------- #
# offline flags, videos, disks
# --------------------------------------------------------------------------- #


def test_offline_flags_pass_only_when_all_three_are_on(monkeypatch) -> None:
    for name in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "AIC_OFFLINE"):
        monkeypatch.delenv(name, raising=False)
    assert _by_name(gate.check_offline_flags(), "offline flags").status == gate.WARN

    for name in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "AIC_OFFLINE"):
        monkeypatch.setenv(name, "1")
    assert _by_name(gate.check_offline_flags(), "offline flags").status == gate.OK

    # "0" is off, not "set".
    monkeypatch.setenv("AIC_OFFLINE", "0")
    assert _by_name(gate.check_offline_flags(), "offline flags").status == gate.WARN


def test_absent_videos_warn_rather_than_fail(tmp_path: Path, monkeypatch) -> None:
    map_dir = tmp_path / "map"
    map_dir.mkdir()
    for vid in ("L21_V001", "L21_V002"):
        (map_dir / f"{vid}.csv").write_text("n,pts_time,fps,frame_idx\n1,0.0,25.0,0\n", "utf-8")
    monkeypatch.setenv(gate.VIDEO_DIR_ENV, str(tmp_path / "videos"))

    check = _by_name(gate.check_videos(map_dir), "videos (frame-exact)")
    assert check.status == gate.WARN
    assert check.data["found"] == 0
    assert "filmstrip" in check.fix


def test_a_missing_corpus_is_a_hard_failure(tmp_path: Path) -> None:
    present = tmp_path / "good"
    present.mkdir()
    (present / "meta.json").write_text("{}", encoding="utf-8")

    checks = gate.check_corpora([present, tmp_path / "gone"])
    assert [c.status for c in checks] == [gate.OK, gate.FAIL]


def test_disk_thresholds_are_reported_per_path(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(gate, "_free_gb", lambda path: 0.5)
    assert gate.check_disks({"runs": tmp_path})[0].status == gate.FAIL
    monkeypatch.setattr(gate, "_free_gb", lambda path: 3.0)
    assert gate.check_disks({"runs": tmp_path})[0].status == gate.WARN
    monkeypatch.setattr(gate, "_free_gb", lambda path: 50.0)
    assert gate.check_disks({"runs": tmp_path})[0].status == gate.OK


# --------------------------------------------------------------------------- #
# exit codes
# --------------------------------------------------------------------------- #


@pytest.fixture()
def _clean_env(monkeypatch, tmp_path: Path):
    path = _manifest(tmp_path / "pack.jsonl", 25)
    monkeypatch.setenv("AIC_OFFICIAL_MANIFEST", str(path))
    monkeypatch.setenv("AIC_EXPECTED_QUERIES", "25")
    monkeypatch.delenv("AIC_OFFICIAL_MANIFEST_SHA256", raising=False)
    home = tmp_path / "hf" / "hub" / "models--x"
    home.mkdir(parents=True)
    (home / "w.bin").write_bytes(b"0")
    monkeypatch.setenv("HF_HOME", str(tmp_path / "hf"))
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "meta.json").write_text("{}", encoding="utf-8")
    monkeypatch.setenv(gate.VIDEO_DIR_ENV, str(tmp_path / "videos"))
    return {"corpus": corpus, "map_dir": tmp_path / "map"}


def test_warnings_alone_exit_zero_but_strict_makes_them_fatal(_clean_env, capsys) -> None:
    argv = ["--corpus-dir", str(_clean_env["corpus"]), "--map-dir", str(_clean_env["map_dir"])]
    assert gate.main(argv) == 0
    assert gate.main([*argv, "--strict"]) == 1


def test_a_failing_check_exits_one(_clean_env, monkeypatch, capsys) -> None:
    monkeypatch.setenv("AIC_EXPECTED_QUERIES", "100")  # against a 25-query manifest
    argv = ["--corpus-dir", str(_clean_env["corpus"]), "--map-dir", str(_clean_env["map_dir"])]
    assert gate.main(argv) == 1


def test_json_output_is_machine_readable(_clean_env, capsys) -> None:
    gate.main(
        [
            "--corpus-dir",
            str(_clean_env["corpus"]),
            "--map-dir",
            str(_clean_env["map_dir"]),
            "--json",
        ]
    )
    payload = json.loads(capsys.readouterr().out)
    assert payload["failures"] == 0
    assert {c["name"] for c in payload["checks"]} >= {"official ruler", "HF_HOME", "offline flags"}
