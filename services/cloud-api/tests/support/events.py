# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/support/events.py
# Responsibility:   Implements events.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Koperta wzorcowa i odczyt strumienia Valkey w testach przekaźnika."""

from typing import Any, cast

import valkey
from nexus_events.envelope import build_event
from nexus_events.streams import stream_name

SUBJECT = "6f1d2c3b-4a59-4e8f-9b7a-0c1d2e3f4a5b"


def provisioned_event(object_id: str = "u-1") -> dict[str, Any]:
    return build_event(
        "cloud.account.provisioned",
        source="nexus-cloud/worker",
        subject=SUBJECT,
        data={"object_id": object_id, "nextcloud_uid": object_id},
    )


def stream_entries(socket: str, environment: str = "test") -> list[Any]:
    with valkey.Valkey(unix_socket_path=socket, decode_responses=True) as client:
        return cast(list[Any], client.xrange(stream_name(environment, "cloud")))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
