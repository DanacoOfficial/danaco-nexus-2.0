# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/api-contracts-python/src/nexus_api_contracts/scopes.py
# Responsibility:   Implements scopes.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zakresy tokenów (overview.md, załącznik „Tokeny użytkownika i oświadczenia planu”): zakres aplikacji, zakresy wąskie i aliasy okresu przejściowego."""

from collections.abc import Iterable

TRANSITIONAL_ALIASES = {
    "nexus.sync": "nexus.one.sync",
    "nexus.browser_policy": "nexus.one.policy",
    "nexus.assistant": "nexus.agent",
}


def internal_scope(service_id: str) -> str:
    return f"nexus.{service_id}.internal"


def audience_for(service_id: str) -> str:
    return f"nexus-{service_id}"


def expand_scopes(granted: Iterable[str]) -> frozenset[str]:
    """Rozwija zakresy: `nexus.<id>` daje `.read` i `.write`, aliasy przejściowe dają nowe nazwy."""
    expanded = set(granted)
    for scope in list(expanded):
        parts = scope.split(".")
        if len(parts) == 2 and parts[0] == "nexus":
            expanded.update({f"{scope}.read", f"{scope}.write"})
        if scope in TRANSITIONAL_ALIASES:
            expanded.add(TRANSITIONAL_ALIASES[scope])
    return frozenset(expanded)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
