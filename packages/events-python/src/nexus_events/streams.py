# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/src/nexus_events/streams.py
# Responsibility:   Implements streams.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Nazwy strumieni, strumieni martwych wpisów i kluczy deduplikacji z prefiksem środowiska.

Produkcja nie ma prefiksu; `test` i `przedsionek` mają `test:` i `staging:` (zgodnie z ACL
instancji szyny z `apps/services/valkey_acl.py`), więc kod składnika jest we wszystkich
środowiskach taki sam.
"""

KEY_PREFIXES = {"produkcja": "", "test": "test:", "przedsionek": "staging:"}
STREAM_ROOT = "nexus:events:"
DEAD_ROOT = "nexus:events:dead:"
DEDUP_ROOT = "nexus:dedup:"
RETENTION_SECONDS = 7 * 24 * 3600
DEDUP_TTL_SECONDS = 8 * 24 * 3600


class UnknownEnvironmentError(ValueError):
    pass


def key_prefix(environment: str) -> str:
    try:
        return KEY_PREFIXES[environment]
    except KeyError:
        raise UnknownEnvironmentError(
            f"nieznane środowisko: {environment!r}; dozwolone: {', '.join(KEY_PREFIXES)}"
        ) from None


def stream_name(environment: str, owner: str) -> str:
    return f"{key_prefix(environment)}{STREAM_ROOT}{owner}"


def dead_stream_name(environment: str, group: str) -> str:
    return f"{key_prefix(environment)}{DEAD_ROOT}{group}"


def dedup_key(environment: str, group: str, event_id: str) -> str:
    return f"{key_prefix(environment)}{DEDUP_ROOT}{group}:{event_id}"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
