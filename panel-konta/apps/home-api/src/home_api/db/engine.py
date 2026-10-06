from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from home_api.config import Settings


def create_engine(settings: Settings) -> AsyncEngine | None:
    if settings.database_url is None:
        return None
    return create_async_engine(settings.database_url, pool_pre_ping=True)
