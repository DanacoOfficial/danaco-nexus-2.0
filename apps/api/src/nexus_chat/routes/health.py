"""`GET /health/live` i `GET /health/ready` (rozstrzygnięcie 10) na porcie usługi, bez tokenu."""

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from nexus_chat.runtime import Runtime
from nexus_chat.service import readiness

router = APIRouter(prefix="/health")


@router.get("/live")
async def live() -> dict[str, str]:
    return {"status": "ok"}


@router.get(
    "/ready",
    response_model=readiness.ReadinessBody,
    responses={503: {"model": readiness.ReadinessBody}},
)
async def ready(request: Request) -> JSONResponse:
    runtime: Runtime = request.app.state.runtime
    checks = await readiness.run_checks(runtime)
    status, body = readiness.build_report(runtime.settings, checks)
    return JSONResponse(body.model_dump(), status_code=status)
