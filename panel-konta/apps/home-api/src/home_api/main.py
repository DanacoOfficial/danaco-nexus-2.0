import time

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncEngine

from home_api.config import Settings, get_settings
from home_api.db.engine import create_engine
from home_api.health import create_health_router
from home_api.metrics import HttpMetrics, MetricsMiddleware, create_http_metrics
from home_api.problems import register_problem_handlers
from home_api.request_id import RequestIdMiddleware


def create_app(
    settings: Settings | None = None,
    engine: AsyncEngine | None = None,
    metrics: HttpMetrics | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    engine = engine if engine is not None else create_engine(settings)
    metrics = metrics or create_http_metrics(settings)
    app = FastAPI(title="Nexus Home", version=settings.version, docs_url=None, redoc_url=None)
    app.add_middleware(MetricsMiddleware, metrics=metrics, clock=time.perf_counter)
    app.add_middleware(RequestIdMiddleware)
    register_problem_handlers(app)
    app.include_router(create_health_router(settings, engine))
    app.state.metrics = metrics
    return app
