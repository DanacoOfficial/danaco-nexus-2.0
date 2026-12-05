# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/api-contracts-python/src/nexus_api_contracts/native_token_suite.py
# Responsibility:   Implements native_token_suite.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Test zgodności trybu tokenowego BFF (dokument „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”, rozdział „Tryb tokenowy BFF”), uruchamiany przez repozytorium na własnym API.

Repozytorium podaje dwa żądania do trasy chronionej `authenticate()`: z tokenem klienta natywnego
(`azp` = `nexus-home-android`) oraz z tokenem klienta przeglądarkowego (`azp` = `nexus-<id>-web`)
użytym jako Bearer.
"""

from collections.abc import Callable
from dataclasses import dataclass

from nexus_api_contracts.contract_suite import (
    ContractCase,
    ContractResponse,
    problem_violations,
)


@dataclass(frozen=True)
class NativeTokenTarget:
    send: Callable[[ContractCase], ContractResponse]
    native_accepted: ContractCase
    web_client_rejected: ContractCase


def native_token_violations(target: NativeTokenTarget) -> list[str]:
    issues = []
    accepted = target.send(target.native_accepted)
    if not 200 <= accepted.status < 300:
        issues.append(
            f"token klienta natywnego odrzucony: status {accepted.status} zamiast 2xx "
            f"({target.native_accepted.method} {target.native_accepted.path})"
        )
    issues += problem_violations(target, target.web_client_rejected, 401)
    rejected = target.send(target.web_client_rejected)
    document = rejected.body if isinstance(rejected.body, dict) else {}
    if rejected.status == 401 and document.get("reason") != "token_invalid":
        issues.append("odpowiedź 401 na token klienta przeglądarkowego bez reason=token_invalid")
    return issues


def assert_native_token(target: NativeTokenTarget) -> None:
    issues = native_token_violations(target)
    if issues:
        raise AssertionError("naruszenia trybu tokenowego:\n" + "\n".join(issues))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
