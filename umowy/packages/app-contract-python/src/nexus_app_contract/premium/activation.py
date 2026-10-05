"""Uruchomienie strażnika przy starcie procesu aplikacji Free."""

from collections.abc import Mapping
from pathlib import Path

from nexus_app_contract.premium.guard import EgressGuard
from nexus_app_contract.premium.httpx_hook import install_httpx_guard
from nexus_app_contract.premium.matcher import load_targets
from nexus_app_contract.premium.mode import GuardMode, mode_from_environment


def activate_egress_guard(
    targets_file: Path, environment: Mapping[str, str] | None = None
) -> EgressGuard | None:
    mode = mode_from_environment(environment)
    if mode is GuardMode.OFF:
        return None
    guard = EgressGuard(load_targets(targets_file), mode)
    install_httpx_guard(guard)
    return guard
