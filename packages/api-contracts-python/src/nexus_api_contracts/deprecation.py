# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/api-contracts-python/src/nexus_api_contracts/deprecation.py
# Responsibility:   Implements deprecation.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wycofywanie wersji API (overview.md, załącznik „Konwencje API”, sekcja „Wersjonowanie i wycofywanie”): nagłówki `Deprecation`, `Sunset`, `Link` i `410 version-retired`."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime
from typing import Literal

from nexus_api_contracts.problems import ProblemError

Audience = Literal["internal", "browser", "native"]
MINIMUM_DAYS: dict[str, int] = {"internal": 90, "browser": 90, "native": 180}


@dataclass(frozen=True)
class VersionLifecycle:
    deprecated_at: datetime
    sunset_at: datetime
    documentation_url: str
    audience: Audience
    successor: str | None = None

    def __post_init__(self) -> None:
        if self.deprecated_at.tzinfo is None or self.sunset_at.tzinfo is None:
            raise ValueError("daty wycofania muszą mieć strefę czasową")
        if self.sunset_at - self.deprecated_at < timedelta(days=MINIMUM_DAYS[self.audience]):
            raise ValueError(
                f"okres wycofania krótszy niż {MINIMUM_DAYS[self.audience]} dni dla odbiorców {self.audience}"
            )


def deprecation_headers(lifecycle: VersionLifecycle) -> dict[str, str]:
    return {
        "Deprecation": f"@{int(lifecycle.deprecated_at.timestamp())}",
        "Sunset": format_datetime(lifecycle.sunset_at.astimezone(UTC), usegmt=True),
        "Link": f'<{lifecycle.documentation_url}>; rel="deprecation"',
    }


def is_sunset(lifecycle: VersionLifecycle, now: datetime) -> bool:
    return now >= lifecycle.sunset_at


def sunset_error(lifecycle: VersionLifecycle) -> ProblemError:
    extensions = {"successor": lifecycle.successor} if lifecycle.successor else {}
    return ProblemError(
        "version-retired", "Ta wersja API została wycofana. Użyj nowszej wersji.", **extensions
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
