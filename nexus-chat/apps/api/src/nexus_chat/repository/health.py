"""Zapytania kontrolne bazy `nexus_chat`."""

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession


async def ping_database(session: AsyncSession) -> None:
    await session.execute(sa.text("SELECT 1"))
