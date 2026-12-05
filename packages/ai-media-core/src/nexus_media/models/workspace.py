# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/models/workspace.py
# Responsibility:   Implements workspace.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Powiązania zasobów z przestrzeniami Workspace (wyłącznie odwołania, bez kopii)."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, Index, Text
from sqlalchemy.orm import Mapped, mapped_column

from nexus_media.models.base import NOW, SERVICES, Base, quoted

LINK_RESOURCE_TYPES = ("project", "render", "transcript")


class WorkspaceLink(Base):
    __tablename__ = "workspace_links"
    __table_args__ = (
        CheckConstraint(f"service IN ({quoted(SERVICES)})", name="ck_links_service"),
        CheckConstraint(
            f"resource_type IN ({quoted(LINK_RESOURCE_TYPES)})", name="ck_links_resource_type"
        ),
        Index("ix_links_resource", "service", "resource_type", "resource_id"),
    )

    workspace_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    service: Mapped[str] = mapped_column(Text, primary_key=True)
    resource_type: Mapped[str] = mapped_column(Text, primary_key=True)
    resource_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    owner_user_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    attached_at: Mapped[datetime] = mapped_column(server_default=NOW, nullable=False)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
