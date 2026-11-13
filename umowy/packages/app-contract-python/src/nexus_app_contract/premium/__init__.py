"""Strażnik wyjścia HTTP aplikacji Free (serwerowa warstwa ochrony „Free bez AI”, dokument „Wspólne dane i synchronizacja”, rozdział „Pięć warstw ochrony”)."""

from nexus_app_contract.premium.activation import activate_egress_guard
from nexus_app_contract.premium.guard import (
    VIOLATIONS_METRIC,
    EgressGuard,
    PremiumEgressViolation,
)
from nexus_app_contract.premium.httpx_hook import install_httpx_guard, uninstall_httpx_guard
from nexus_app_contract.premium.matcher import EgressTargets, load_targets
from nexus_app_contract.premium.mode import ENVIRONMENT_VARIABLE, GuardMode, mode_from_environment

__all__ = [
    "ENVIRONMENT_VARIABLE",
    "VIOLATIONS_METRIC",
    "EgressGuard",
    "EgressTargets",
    "GuardMode",
    "PremiumEgressViolation",
    "activate_egress_guard",
    "install_httpx_guard",
    "load_targets",
    "mode_from_environment",
    "uninstall_httpx_guard",
]
