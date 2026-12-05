# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/account_services.py
# Responsibility:   Implements account_services.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Granica modułu agent wobec rozliczeń i planów konta (księga kredytów należy do nexus-billing)."""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any, Protocol

from nexus_agent.config import Settings


class InsufficientCredits(Exception):
    """Konto wyczerpało dostęp na kolejne zlecenie (kod HTTP 402)."""

    status = 402

    def __init__(self, message: str) -> None:
        super().__init__(message)


class PublicationLimitExceeded(Exception):
    """Plan konta nie pozwala na kolejną publikację strony."""


@dataclass(frozen=True, slots=True)
class PlanLimits:
    """Klasa przechowuje limity planu użytkownika potrzebne agentowi."""

    plan_name: str
    parallel_runs: int


class CreditAccounting(Protocol):
    """Klasa opisuje rozliczanie pracy agenta w kredytach."""

    #: Najmniejsze saldo, przy którym przyjmowane jest nowe zlecenie.
    min_order_balance: int

    def run_cost(self, usage: dict[str, Any] | None, tools: Iterable[str] = ()) -> int: ...

    async def billing_account(self, owner_id: uuid.UUID) -> uuid.UUID: ...

    async def balance(self, account_id: uuid.UUID) -> int: ...

    async def check_before_order(self, account_id: uuid.UUID) -> None: ...

    async def charge(
        self, account_id: uuid.UUID, cost: int, run_id: uuid.UUID, usage: dict[str, Any] | None
    ) -> int:
        """Pomniejsza saldo o koszt zakończonego przebiegu; zwraca saldo po operacji."""

    async def run_cap(self, owner_id: uuid.UUID) -> int: ...

    async def is_guest(self, owner_id: uuid.UUID) -> bool: ...


class PlanPolicy(Protocol):
    """Klasa opisuje limity zależne od planu konta."""

    async def limits(self, owner_id: uuid.UUID) -> PlanLimits: ...

    async def accounts_sharing_run_limit(self, owner_id: uuid.UUID) -> list[uuid.UUID]: ...

    def higher_plan_available(self, parallel_runs: int) -> bool: ...

    async def check_publication(self, owner_id: uuid.UUID, address: str) -> None: ...


class UnmeteredCredits:
    """Klasa opisuje pracę bez rozliczania: koszt zerowy, saldo bez ograniczeń, brak pułapu."""

    min_order_balance = 0

    def run_cost(self, usage: dict[str, Any] | None, tools: Iterable[str] = ()) -> int:
        return 0

    async def billing_account(self, owner_id: uuid.UUID) -> uuid.UUID:
        return owner_id

    async def balance(self, account_id: uuid.UUID) -> int:
        return 2**62

    async def check_before_order(self, account_id: uuid.UUID) -> None:
        return None

    async def charge(
        self, account_id: uuid.UUID, cost: int, run_id: uuid.UUID, usage: dict[str, Any] | None
    ) -> int:
        return await self.balance(account_id)

    async def run_cap(self, owner_id: uuid.UUID) -> int:
        return 0

    async def is_guest(self, owner_id: uuid.UUID) -> bool:
        return False


class ConfiguredPlanPolicy:
    """Klasa zwraca jeden limit przebiegów naraz dla wszystkich kont, z ustawień procesu."""

    def __init__(self, settings: Settings) -> None:
        self._limits = PlanLimits(
            plan_name=settings.plan_name, parallel_runs=settings.parallel_runs_per_account
        )

    async def limits(self, owner_id: uuid.UUID) -> PlanLimits:
        return self._limits

    async def accounts_sharing_run_limit(self, owner_id: uuid.UUID) -> list[uuid.UUID]:
        return [owner_id]

    def higher_plan_available(self, parallel_runs: int) -> bool:
        return False

    async def check_publication(self, owner_id: uuid.UUID, address: str) -> None:
        return None


@dataclass(frozen=True, slots=True)
class AccountServices:
    """Klasa przechowuje dostawców rozliczeń i limitów planu używanych przez silnik, API i serwer
    narzędzi."""

    credits: CreditAccounting
    plans: PlanPolicy


def default_account_services(settings: Settings) -> AccountServices:
    """Funkcja zwraca usługi bez rozliczania kredytów i z jednym limitem przebiegów z ustawień."""
    return AccountServices(credits=UnmeteredCredits(), plans=ConfiguredPlanPolicy(settings))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
