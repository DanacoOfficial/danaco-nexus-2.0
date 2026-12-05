# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/src/nexus_events/__init__.py
# Responsibility:   Implements __init__.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Biblioteka szyny zdarzeń Nexus (Valkey Streams z outboxem w PostgreSQL)."""

from nexus_events.account_lifecycle import on_deleted, on_export_requested
from nexus_events.config import EventBusSettings
from nexus_events.consumer import Consumer, ConsumerConfig, after_commit
from nexus_events.envelope import build_event
from nexus_events.health import check_bus
from nexus_events.metrics import Metrics
from nexus_events.outbox import Outbox
from nexus_events.relay import OutboxRelay

__all__ = [
    "Consumer",
    "ConsumerConfig",
    "EventBusSettings",
    "Metrics",
    "Outbox",
    "OutboxRelay",
    "after_commit",
    "build_event",
    "check_bus",
    "on_deleted",
    "on_export_requested",
]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
