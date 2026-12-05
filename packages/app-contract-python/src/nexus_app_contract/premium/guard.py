# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/app-contract-python/src/nexus_app_contract/premium/guard.py
# Responsibility:   Implements guard.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Ocena żądania wychodzącego, licznik naruszeń i wyjątek trybu `fail`."""

import logging
import threading
from collections import Counter
from urllib.parse import urlsplit

from nexus_app_contract.premium.matcher import EgressTargets
from nexus_app_contract.premium.mode import GuardMode

VIOLATIONS_METRIC = "nexus_app_contract_egress_violations_total"
LOGGER = logging.getLogger("nexus_app_contract.premium")


class PremiumEgressViolation(RuntimeError):
    def __init__(self, target_id: str, location: str) -> None:
        super().__init__(
            f"Aplikacja Free nie może wysyłać żądań do usługi Premium {target_id}: {location}"
        )
        self.target_id = target_id
        self.location = location


class EgressGuard:
    def __init__(self, targets: EgressTargets, mode: GuardMode) -> None:
        self.targets = targets
        self.mode = mode
        self._violations: Counter[str] = Counter()
        self._lock = threading.Lock()

    def check(self, url: str) -> None:
        if self.mode is GuardMode.OFF:
            return
        target = self.targets.find(url)
        if target is None:
            return
        parts = urlsplit(url)
        location = f"{parts.hostname}{parts.path}"
        with self._lock:
            self._violations[target.id] += 1
        if self.mode is GuardMode.FAIL:
            raise PremiumEgressViolation(target.id, location)
        LOGGER.warning("żądanie do usługi Premium %s: %s", target.id, location)

    def violations(self, target_id: str | None = None) -> int:
        with self._lock:
            if target_id is None:
                return sum(self._violations.values())
            return self._violations[target_id]

    def metrics_text(self) -> str:
        lines = [
            f"# HELP {VIOLATIONS_METRIC} Żądania aplikacji Free do hostów i tras usług Premium.",
            f"# TYPE {VIOLATIONS_METRIC} counter",
        ]
        with self._lock:
            snapshot = sorted(self._violations.items())
        lines += [f'{VIOLATIONS_METRIC}{{target="{name}"}} {count}' for name, count in snapshot]
        return "\n".join(lines) + "\n"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
