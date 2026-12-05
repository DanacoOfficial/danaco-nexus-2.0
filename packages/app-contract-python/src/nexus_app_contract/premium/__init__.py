# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/app-contract-python/src/nexus_app_contract/premium/__init__.py
# Responsibility:   Implements __init__.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Strażnik wyjścia HTTP aplikacji Free (serwerowa warstwa ochrony „Free bez AI”, dokument „Wspólne dane i synchronizacja”, rozdział „Pięć warstw ochrony”)."""

from nexus_app_contract.premium.activation import activate_egress_guard
from nexus_app_contract.premium.guard import (
    VIOLATIONS_METRIC,
    EgressGuard,
    PremiumEgressViolation,
)
from nexus_app_contract.premium.httpx_hook import (
    install_httpx_guard,
    uninstall_httpx_guard,
)
from nexus_app_contract.premium.matcher import EgressTargets, load_targets
from nexus_app_contract.premium.mode import (
    ENVIRONMENT_VARIABLE,
    GuardMode,
    mode_from_environment,
)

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

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
