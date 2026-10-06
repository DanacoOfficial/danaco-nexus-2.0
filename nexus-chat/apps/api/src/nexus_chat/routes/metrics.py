"""`GET /metrics` na porcie wewnętrznym: format Prometheus, bez uwierzytelnienia (poza Caddy)."""

from fastapi import APIRouter, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from nexus_chat.runtime import Runtime

router = APIRouter()


@router.get("/metrics")
async def metrics(request: Request) -> Response:
    runtime: Runtime = request.app.state.runtime
    return Response(generate_latest(runtime.metrics.registry), media_type=CONTENT_TYPE_LATEST)
