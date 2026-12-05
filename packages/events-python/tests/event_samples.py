# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/tests/event_samples.py
# Responsibility:   Implements event_samples.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Koperty wzorcowe testów szyny."""

from typing import Any

from nexus_events.envelope import build_event

SUBJECT = "6f1d2c3b-4a59-4e8f-9b7a-0c1d2e3f4a5b"
FILE_DATA = {
    "object_id": "48211",
    "node_type": "file",
    "size_bytes": 48211,
    "mime_type": "image/jpeg",
    "parent_id": "3310",
    "etag": "6512ab",
}
FILE_SOURCE = "nexus-cloud/worker"
FILE_TYPE = "cloud.file.created"
FILE_GROUP = "photos.ingest"
DELETION_ID = "3b9d6f0e-1f7c-4c55-a0d2-9c1e7b5a4f21"


def file_event(**overrides: Any) -> dict[str, Any]:
    data = {**FILE_DATA, **overrides.pop("data", {})}
    return build_event(
        overrides.pop("event_type", FILE_TYPE),
        source=overrides.pop("source", FILE_SOURCE),
        subject=SUBJECT,
        data=data,
        **overrides,
    )


def deletion_event(deletion_id: str = DELETION_ID, subject: str = SUBJECT) -> dict[str, Any]:
    return build_event(
        "identity.account.deleted",
        source="nexus-identity/worker",
        subject=subject,
        data={
            "deletion_id": deletion_id,
            "reason": "user",
            "requested_at": "2026-10-03T21:15:04Z",
            "required_consumers": ["cloud"],
            "mailbox_address": None,
            "organization_ids": [],
        },
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
