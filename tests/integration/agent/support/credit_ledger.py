# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/support/credit_ledger.py
# Responsibility:   Implements credit_ledger.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Księga kredytów w pamięci: dostawca ``CreditAccounting`` dla testów silnika."""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from nexus_agent.account_services import InsufficientCredits

INPUT_PER_1K = 1
OUTPUT_PER_1K = 5
MINIMUM_COST = 1
TOOL_COSTS = {"upscale_image": 20, "transcribe_audio": 15, "web_search": 2}


@dataclass(slots=True)
class Movement:
    account_id: uuid.UUID
    change: int
    balance_after: int
    run_id: uuid.UUID | None = None


@dataclass
class InMemoryCreditLedger:
    """Klasa przechowuje saldo kont, cennik jak w billingu i zapis każdej zmiany salda."""

    min_order_balance: int = 1
    balances: dict[uuid.UUID, int] = field(default_factory=dict)
    movements: list[Movement] = field(default_factory=list)
    caps: dict[uuid.UUID, int] = field(default_factory=dict)
    guests: set[uuid.UUID] = field(default_factory=set)
    shared_accounts: dict[uuid.UUID, uuid.UUID] = field(default_factory=dict)

    def grant(self, account_id: uuid.UUID, amount: int) -> None:
        self.balances[account_id] = self.balances.get(account_id, 0) + amount
        self.movements.append(Movement(account_id, amount, self.balances[account_id]))

    def run_cost(self, usage: dict[str, Any] | None, tools: Iterable[str] = ()) -> int:
        data = usage or {}
        tokens_in = int(data.get("input_tokens") or 0) + int(
            data.get("cache_read_input_tokens") or 0
        )
        tokens_out = int(data.get("output_tokens") or 0)
        by_tokens = (tokens_in * INPUT_PER_1K + tokens_out * OUTPUT_PER_1K + 999) // 1000
        return max(by_tokens + sum(TOOL_COSTS.get(name, 0) for name in tools), MINIMUM_COST)

    async def billing_account(self, owner_id: uuid.UUID) -> uuid.UUID:
        return self.shared_accounts.get(owner_id, owner_id)

    async def balance(self, account_id: uuid.UUID) -> int:
        return self.balances.get(account_id, 0)

    async def check_before_order(self, account_id: uuid.UUID) -> None:
        if self.balances.get(account_id, 0) < self.min_order_balance:
            raise InsufficientCredits(
                "Dostęp na tym koncie się wyczerpał. Przedłuż go albo odnów plan."
            )

    async def charge(
        self, account_id: uuid.UUID, cost: int, run_id: uuid.UUID, usage: dict[str, Any] | None
    ) -> int:
        taken = min(cost, self.balances.get(account_id, 0))
        if taken > 0:
            self.balances[account_id] -= taken
            self.movements.append(Movement(account_id, -taken, self.balances[account_id], run_id))
        return self.balances.get(account_id, 0)

    async def run_cap(self, owner_id: uuid.UUID) -> int:
        return self.caps.get(owner_id, 0)

    async def is_guest(self, owner_id: uuid.UUID) -> bool:
        return owner_id in self.guests

    def spent_by_run(self, run_id: uuid.UUID) -> list[int]:
        return [m.change for m in self.movements if m.run_id == run_id]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
