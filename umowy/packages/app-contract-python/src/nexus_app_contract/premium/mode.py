"""Tryb pracy strażnika wyjścia ustawiany zmienną `NEXUS_PREMIUM_EGRESS_GUARD`."""

import os
from collections.abc import Mapping
from enum import StrEnum

ENVIRONMENT_VARIABLE = "NEXUS_PREMIUM_EGRESS_GUARD"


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
