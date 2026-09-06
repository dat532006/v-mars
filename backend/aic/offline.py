"""Fail-closed offline policy for the AIC contest process.

This module is deliberately standard-library-only.  ``backend.aic_app`` calls
it before importing the retrieval service, so Hugging Face libraries observe
their offline flags when their module-level constants are initialised.
"""

from __future__ import annotations

import ipaddress
import os
import socket
import threading
from collections.abc import Mapping, MutableMapping
from typing import Any

OFFLINE_ENV = "AIC_OFFLINE"
DEPENDENCY_OFFLINE_FLAGS = (
    "HF_HUB_OFFLINE",
    "TRANSFORMERS_OFFLINE",
    "HF_DATASETS_OFFLINE",
)
_TRUE = {"1", "true", "yes", "on"}
_FALSE = {"", "0", "false", "no", "off"}


def parse_bool(value: object, *, name: str) -> bool:
    if isinstance(value, bool):
        return value
    normalized = str(value or "").strip().lower()
    if normalized in _TRUE:
        return True
    if normalized in _FALSE:
        return False
    raise ValueError(f"{name} must be one of 1/0, true/false, yes/no, on/off")


def offline_requested(environment: Mapping[str, str] | None = None) -> bool:
    values = os.environ if environment is None else environment
    return parse_bool(values.get(OFFLINE_ENV, ""), name=OFFLINE_ENV)


def configure_dependency_offline(
    environment: MutableMapping[str, str] | None = None,
) -> dict[str, Any]:
    """Apply dependency flags before hub/transformer imports.

    A conflicting dependency flag cannot weaken ``AIC_OFFLINE=1``.  It is
    recorded for diagnostics, then forced to ``1``.  Online mode leaves every
    dependency flag untouched, preserving the existing optional online path.
    """

    values = os.environ if environment is None else environment
    requested = offline_requested(values)
    conflicts: dict[str, str] = {}
    if requested:
        for name in DEPENDENCY_OFFLINE_FLAGS:
            previous = values.get(name, "")
            if previous and not parse_bool(previous, name=name):
                conflicts[name] = previous
            values[name] = "1"
        # These do not decide cache lookup, but they close ancillary outbound
        # telemetry paths in the same process.
        values["HF_HUB_DISABLE_TELEMETRY"] = "1"
        values["DO_NOT_TRACK"] = "1"
    return {
        "offline_requested": requested,
        "effective": {
            name: parse_bool(values.get(name, ""), name=name) for name in DEPENDENCY_OFFLINE_FLAGS
        },
        "forced_conflicts": conflicts,
    }


def model_load_kwargs(environment: Mapping[str, str] | None = None) -> dict[str, bool]:
    """Arguments shared by Hugging Face ``from_pretrained`` calls."""

    return {"local_files_only": True} if offline_requested(environment) else {}


def offline_cache_failure(asset: str, exc: BaseException) -> RuntimeError:
    """Replace dependency download wording with the actual offline contract."""

    return RuntimeError(
        f"AIC_OFFLINE=1 local cache is missing or unusable for {asset}; "
        f"no download or external request was attempted ({type(exc).__name__}: {exc})"
    )


_NETWORK_GUARD_LOCK = threading.Lock()
_NETWORK_GUARD_INSTALLED = False
_EXTERNAL_ATTEMPTS: list[str] = []
_ORIGINAL_CONNECT = socket.socket.connect
_ORIGINAL_CREATE_CONNECTION = socket.create_connection


def _loopback_host(host: object) -> bool:
    text = str(host).strip().strip("[]").lower()
    if text in {"localhost", "localhost.localdomain"}:
        return True
    try:
        return ipaddress.ip_address(text).is_loopback
    except ValueError:
        return False


def _address_host(address: object) -> object | None:
    if isinstance(address, tuple) and address:
        return address[0]
    # AF_UNIX/named-pipe addresses are local and do not have a host tuple.
    return None


def _record_block(host: object) -> None:
    with _NETWORK_GUARD_LOCK:
        _EXTERNAL_ATTEMPTS.append(str(host))


def _guarded_connect(sock: socket.socket, address: object) -> Any:
    host = _address_host(address)
    if offline_requested() and host is not None and not _loopback_host(host):
        _record_block(host)
        raise OSError(f"AIC_OFFLINE=1 blocked external network connection to {host}")
    return _ORIGINAL_CONNECT(sock, address)


def _guarded_create_connection(address: object, *args: Any, **kwargs: Any) -> socket.socket:
    host = _address_host(address)
    if offline_requested() and host is not None and not _loopback_host(host):
        _record_block(host)
        raise OSError(f"AIC_OFFLINE=1 blocked external network connection to {host}")
    return _ORIGINAL_CREATE_CONNECTION(address, *args, **kwargs)


def install_offline_network_guard() -> None:
    """Block outbound non-loopback sockets whenever AIC offline mode is active."""

    global _NETWORK_GUARD_INSTALLED
    with _NETWORK_GUARD_LOCK:
        if _NETWORK_GUARD_INSTALLED:
            return
        socket.socket.connect = _guarded_connect  # type: ignore[method-assign]
        socket.create_connection = _guarded_create_connection
        _NETWORK_GUARD_INSTALLED = True


def clear_external_attempts() -> None:
    with _NETWORK_GUARD_LOCK:
        _EXTERNAL_ATTEMPTS.clear()


def network_guard_status() -> dict[str, Any]:
    with _NETWORK_GUARD_LOCK:
        attempts = list(_EXTERNAL_ATTEMPTS)
    return {
        "installed": _NETWORK_GUARD_INSTALLED,
        "active": _NETWORK_GUARD_INSTALLED and offline_requested(),
        "external_attempt_count": len(attempts),
        # Hosts are useful diagnostics and contain no credentials or URLs.
        "blocked_hosts": sorted(set(attempts)),
    }
