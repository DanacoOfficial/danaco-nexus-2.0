# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/app-contract-python/src/nexus_app_contract/premium/mode.py
# Responsibility:   Implements mode.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Tryb pracy strażnika wyjścia ustawiany zmienną `DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD`."""

import os
from collections.abc import Mapping
from enum import StrEnum

ENVIRONMENT_VARIABLE = "DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD"


class GuardMode(StrEnum):
    OFF = "off"
    WARN = "warn"
    FAIL = "fail"


def mode_from_environment(environment: Mapping[str, str] | None = None) -> GuardMode:
    source = os.environ if environment is None else environment
    value = source.get(ENVIRONMENT_VARIABLE, GuardMode.OFF.value).strip().lower()
    try:
        return GuardMode(value)
    except ValueError:
        allowed = ", ".join(mode.value for mode in GuardMode)
        raise ValueError(
            f"{ENVIRONMENT_VARIABLE}={value!r}: dozwolone wartości to {allowed}"
        ) from None

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
