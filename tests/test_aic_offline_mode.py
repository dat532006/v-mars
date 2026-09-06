from __future__ import annotations

import socket

import pytest

from backend.aic.offline import (
    clear_external_attempts,
    configure_dependency_offline,
    install_offline_network_guard,
    model_load_kwargs,
    network_guard_status,
    offline_cache_failure,
)


def test_offline_configuration_forces_all_installed_ecosystem_flags() -> None:
    env = {
        "AIC_OFFLINE": "1",
        "HF_HUB_OFFLINE": "0",
        "TRANSFORMERS_OFFLINE": "false",
    }
    status = configure_dependency_offline(env)
    assert status["offline_requested"] is True
    assert status["forced_conflicts"] == {
        "HF_HUB_OFFLINE": "0",
        "TRANSFORMERS_OFFLINE": "false",
    }
    assert all(env[name] == "1" for name in status["effective"])
    assert env["HF_HUB_DISABLE_TELEMETRY"] == "1"


def test_offline_model_loads_are_explicitly_local_only() -> None:
    assert model_load_kwargs({"AIC_OFFLINE": "1"}) == {"local_files_only": True}
    assert model_load_kwargs({"AIC_OFFLINE": "0"}) == {}
    assert model_load_kwargs({}) == {}


def test_missing_cache_diagnostic_never_claims_an_online_fallback() -> None:
    message = str(offline_cache_failure("model/revision", FileNotFoundError("not cached")))
    assert "local cache is missing or unusable" in message
    assert "no download or external request was attempted" in message


def test_network_guard_blocks_external_connect_and_records_attempt(monkeypatch) -> None:
    monkeypatch.setenv("AIC_OFFLINE", "1")
    install_offline_network_guard()
    clear_external_attempts()
    sock = socket.socket()
    try:
        with pytest.raises(OSError, match="AIC_OFFLINE=1 blocked"):
            sock.connect(("203.0.113.1", 443))
    finally:
        sock.close()
    status = network_guard_status()
    assert status["active"] is True
    assert status["external_attempt_count"] == 1
    assert status["blocked_hosts"] == ["203.0.113.1"]
    clear_external_attempts()


def test_network_guard_is_transparent_in_online_mode(monkeypatch) -> None:
    monkeypatch.setenv("AIC_OFFLINE", "0")
    install_offline_network_guard()
    clear_external_attempts()
    sock = socket.socket()
    try:
        with pytest.raises(OSError) as caught:
            sock.connect(("127.0.0.1", 0))
        assert "AIC_OFFLINE=1 blocked" not in str(caught.value)
    finally:
        sock.close()
    assert network_guard_status()["external_attempt_count"] == 0
