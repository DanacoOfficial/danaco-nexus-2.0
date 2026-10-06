"""Punkt `/metrics` w formacie tekstowym Prometheusa."""

from __future__ import annotations

from fastapi import APIRouter, Request, Response
from nexus_builder_domain.metrics import Metrics
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

router = APIRouter(tags=["metrics"])


@router.get("/metrics")
async def metrics_endpoint(request: Request) -> Response:
    metrics: Metrics = request.app.state.metrics
    return Response(generate_latest(metrics.registry), media_type=CONTENT_TYPE_LATEST)
