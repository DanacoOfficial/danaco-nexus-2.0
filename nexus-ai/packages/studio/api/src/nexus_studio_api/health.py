"""Kontrola stanu: trasy poza prefiksem `/api/studio/v1` (Caddy nie wystawia ich na zewnątrz)."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/health/live")
def live() -> dict[str, str]:
    return {"status": "live"}


@router.get("/health/ready")
def ready() -> dict[str, str]:
    return {"status": "ready"}
